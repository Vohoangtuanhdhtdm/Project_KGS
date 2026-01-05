import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import numpy as np
import joblib
from geopy.distance import geodesic
import re

# --- 1. KHỞI TẠO API ---
app = FastAPI(
    title="KGS Real Estate Valuation API",
    description="API định giá bất động sản sử dụng mô hình XGBoost + Spatial Features",
    version="1.0"
)

# Cấu hình CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong production nên limit domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 2. LOAD MÔ HÌNH ---
try:
    model = joblib.load('models/house_price_pipeline_v1.pkl')
    print("✅ Đã load mô hình thành công!")
except Exception as e:
    print(f"❌ Lỗi load mô hình: {e}")
    model = None

# --- 3. ĐỊNH NGHĨA DATA MODELS (Pydantic) ---
class HouseInput(BaseModel):
    area: float
    frontage: float = 0
    access_road: float = 0
    floors: int = 0
    bedrooms: int = 0
    bathrooms: int = 0
    legal_status: str = ""
    furniture_state: str = "Basic"
    house_direction: str = "Unknown"
    city_normalized: str = "Ha Noi"
    lat: float
    long: float

class RawTextInput(BaseModel):
    raw_text: str

# --- 4. HÀM LOGIC (Spatial & NLP) ---
AMENITIES = {
    "center_hn": (21.028511, 105.852577),
    "center_hcm": (10.772545, 106.698246),
    "mall_hn": (21.007676, 105.792822),
    "mall_hcm": (10.795058, 106.721868),
    "hospital_hn": (21.004128, 105.842799),
    "hospital_hcm": (10.756475, 106.659695)
}

def calculate_spatial_features(lat, long, city):
    suffix = "_hn" if city == "Ha Noi" else "_hcm"
    try:
        d_center = geodesic((lat, long), AMENITIES[f"center{suffix}"]).km
        d_mall = geodesic((lat, long), AMENITIES[f"mall{suffix}"]).km
        d_hospital = geodesic((lat, long), AMENITIES[f"hospital{suffix}"]).km
        return d_center, d_mall, d_hospital
    except KeyError:
        # Fallback nếu city không phải HN/HCM (tránh lỗi crash)
        return 10.0, 10.0, 10.0 

def parse_real_estate_text(text):
    text = text.lower() # Chuyển về chữ thường
    data = {}

    # 1. DIỆN TÍCH (Area)
    # Tìm số + m2. Ví dụ: "50m2", "50 m2"
    area_match = re.search(r'(\d+(\.\d+)?)\s*(m2|m|mét|vuông)', text)
    if area_match:
        data['area'] = float(area_match.group(1))

    # 2. SỐ TẦNG (Floors)
    # Tìm số + tầng/lầu. Ví dụ: "4 tầng", "3 lầu"
    floor_match = re.search(r'(\d+)\s*(tầng|lầu|tấm)', text)
    if floor_match:
        data['floors'] = int(floor_match.group(1))
    
    # 3. MẶT TIỀN (Frontage)
    # Tìm từ khóa + số + m. Ví dụ: "mt 4.5m", "mặt tiền 4m"
    frontage_match = re.search(r'(mt|mặt tiền|ngang|rộng)\s*[:.]?\s*(\d+(\.\d+)?)\s*(m|mét)', text)
    if frontage_match:
        data['frontage'] = float(frontage_match.group(2))

    # 4. ĐƯỜNG VÀO (Access Road) - ĐÃ FIX BUG "NGÕ 105" 🛠️
    # Logic mới: 
    # - Tìm từ khóa (ngõ, đường, hẻm, trước nhà)
    # - Chấp nhận một vài chữ ở giữa (ví dụ: "đường TRƯỚC NHÀ")
    # - Bắt buộc phải có chữ 'm' hoặc 'mét' sau con số để tránh nhầm số nhà
    road_match = re.search(r'(ngõ|đường|hẻm|trước nhà).*?(\d+(\.\d+)?)\s*(m|mét)', text)
    if road_match:
        road_width = float(road_match.group(2))
        # Logic phụ: Nếu ngõ > 30m thì khả năng cao là bắt nhầm số nhà hoặc khoảng cách (vd: cách đường 100m)
        if road_width < 30: 
            data['access_road'] = road_width

    # 5. PHÁP LÝ
    if 'sổ đỏ' in text or 'sổ hồng' in text:
        data['legal_status'] = "Have certificate"
    elif 'vi bằng' in text or 'giấy tay' in text or 'chờ sổ' in text:
        data['legal_status'] = "Sale contract"

    # 6. NỘI THẤT
    if 'full' in text or 'đầy đủ' in text or 'tặng' in text or 'xách vali' in text:
        data['furniture_state'] = "Full"
    elif 'thô' in text or 'cơ bản' in text or 'nhà nát' in text or 'cấp 4' in text:
        data['furniture_state'] = "Basic"
    
    # 7. PHÒNG NGỦ (Bedrooms) 🛏️
    # Bắt: "3pn", "3 ngủ", "3 phòng ngủ"
    bed_match = re.search(r'(\d+)\s*(pn|ngủ|phòng ngủ)', text)
    if bed_match:
        data['bedrooms'] = int(bed_match.group(1))

    # 8. VỆ SINH (Bathrooms) 🛁
    # Bắt: "3wc", "3vs", "3 vệ sinh", "3 toilet"
    bath_match = re.search(r'(\d+)\s*(wc|vs|vệ sinh|toilet)', text)
    if bath_match:
        data['bathrooms'] = int(bath_match.group(1))

    # 9. HƯỚNG NHÀ (Direction) 🧭
    # Bắt: "hướng đông nam", "hướng ĐN", "hướng nam"...
    # Cần map về chuẩn Model đã học: 'Đông - Nam', 'Tây - Bắc', 'Đông', 'Tây', 'Nam', 'Bắc'
    
    direction_map = {
        'đông nam': 'Đông - Nam', 'đn': 'Đông - Nam',
        'tây nam': 'Tây - Nam', 'tn': 'Tây - Nam',
        'đông bắc': 'Đông - Bắc', 'đb': 'Đông - Bắc',
        'tây bắc': 'Tây - Bắc', 'tb': 'Tây - Bắc',
        'đông': 'Đông',
        'tây': 'Tây',
        'nam': 'Nam',
        'bắc': 'Bắc'
    }
    
    # Regex tìm từ khóa (Ưu tiên tìm từ ghép trước để tránh nhầm: tìm 'đông nam' trước khi tìm 'đông')
    dir_match = re.search(r'hướng\s*(đông nam|tây nam|đông bắc|tây bắc|đông|tây|nam|bắc|đn|tn|đb|tb)', text)
    if dir_match:
        found_dir = dir_match.group(1)
        data['house_direction'] = direction_map.get(found_dir, "Unknown")

    # ---------------------------

    # 10. THÀNH PHỐ
    if any(k in text for k in ['hà nội', 'hn', 'ha noi']):
        city = "Ha Noi"
    elif any(k in text for k in ['hồ chí minh', 'hcm', 'sài gòn', 'tphcm']):
        city = "Ho Chi Minh"
    else:
        city = "Ha Noi"

    # TRẢ VỀ KẾT QUẢ
    # Logic phụ: Nếu không tìm thấy số phòng, ước lượng dựa trên số tầng (VD: mỗi tầng 1 phòng)
    estimated_rooms = data.get('floors')
    
    return {
        "area": data.get('area'),
        "frontage": data.get('frontage'),
        "access_road": data.get('access_road'),
        "floors": data.get('floors'),
        "bedrooms": data.get('bedrooms', estimated_rooms), # Nếu không tìm thấy thì lấy mặc định theo tầng
        "bathrooms": data.get('bathrooms', estimated_rooms),
        "legal_status": data.get('legal_status', "Have certificate"),
        "furniture_state": data.get('furniture_state', "Basic"),
        "house_direction": data.get('house_direction', "Unknown"),
        "city_normalized": city
    }

# --- 5. API ENDPOINTS ---
@app.get("/")
def home():
    return {"message": "KGS Real Estate API is running!"}

@app.post("/parse")
def parse_text(item: RawTextInput):
    extracted_data = parse_real_estate_text(item.raw_text)
    return extracted_data

@app.post("/predict")
def predict_price(item: HouseInput):
    if not model:
        raise HTTPException(status_code=500, detail="Mô hình chưa được load.")

    # 1. Tính toán Feature không gian
    d_center, d_mall, d_hospital = calculate_spatial_features(item.lat, item.long, item.city_normalized)

    # 2. Xử lý 'Giá hàng xóm' (Spatial Lag giả định cho API)
    neighbor_price = 120.0 if item.city_normalized == "Ha Noi" else 100.0

    # 3. Tạo DataFrame input
    input_df = pd.DataFrame([{
        'area': item.area,
        'frontage': item.frontage,
        'access_road': item.access_road,
        'floors': item.floors,
        'bedrooms': item.bedrooms,
        'bathrooms': item.bathrooms,
        'legal_status': item.legal_status,
        'furniture_state': item.furniture_state,
        'house_direction': item.house_direction,
        'balcony_direction': 'Unknown',
        'city_normalized': item.city_normalized,
        'dist_to_center_km': d_center,
        'dist_to_mall_km': d_mall,
        'dist_to_hospital_km': d_hospital,
        'neighbor_avg_price_m2': neighbor_price
    }])

    # 4. Dự đoán
    try:
        predicted_price_billion = model.predict(input_df)[0]
        predicted_price_billion = max(float(predicted_price_billion), 0.0)
        
        return {
            "predicted_price_billion": round(predicted_price_billion, 3),
            "price_per_m2_million": round((predicted_price_billion * 1000) / item.area, 2),
            "spatial_info": {
                "dist_center_km": round(d_center, 2),
                "dist_mall_km": round(d_mall, 2)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi dự đoán: {str(e)}")

# --- CHẠY SERVER ---
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)