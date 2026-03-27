from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import joblib
import json
import pandas as pd
import os
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="KGS Real Estate Valuation API",
    description="API định giá bất động sản tích hợp MLOps",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cho phép mọi Frontend gọi tới (Khi lên thực tế sẽ thay bằng domain thật)
    allow_credentials=True,
    allow_methods=["*"],  # Cho phép mọi method (POST, GET...)
    allow_headers=["*"],
)

# 1. KHAI BÁO ĐƯỜNG DẪN TỚI THƯ MỤC MODELS CỦA BẠN
MODEL_PATH = "d:/Project_KGS/models/KGS_version3.pkl"
DICT_PATH = "d:/Project_KGS/models/KGS_version3_neighborhood_dict.json"

# 2. NẠP MÔ HÌNH VÀ TỪ ĐIỂN VÀO RAM KHI KHỞI ĐỘNG SERVER
try:
    if not os.path.exists(MODEL_PATH) or not os.path.exists(DICT_PATH):
        raise FileNotFoundError("Không tìm thấy file model hoặc json. Hãy kiểm tra lại đường dẫn!")
        
    model_pipeline = joblib.load(MODEL_PATH)
    
    with open(DICT_PATH, "r", encoding="utf-8") as f:
        neighborhood_cache = json.load(f)
        
    print("✅ Đã nạp thành công Model và Từ điển JSON vào RAM!")
except Exception as e:
    print(f"❌ Lỗi khởi tạo: {e}")

# 3. ĐỊNH NGHĨA CẤU TRÚC DỮ LIỆU ĐẦU VÀO (JSON payload từ React gửi lên)
class HouseRequest(BaseModel):
    city: str = Field(..., example="Hồ Chí Minh")
    district: str = Field(..., example="Gò Vấp")
    ward: str = Field(..., example="Phường 11")
    
    area: float = Field(..., example=54.0)
    frontage: float = Field(..., example=4.0)
    accessRoad: float = Field(..., example=3.5)
    floors: float = Field(..., example=2.0)
    bedrooms: float = Field(..., example=2.0)
    bathrooms: float = Field(..., example=3.0)
    houseDirection: str = Field(..., example="Tây - Nam")
    legalStatus: str = Field(..., example="Have certificate")
    furnitureState: str = Field(..., example="Full")
    propertyType: str = Field(..., example="House")

# 4. LOGIC FALLBACK 4 CẤP ĐỘ (Rớt mạng an toàn)
def get_neighborhood_index(city: str, district: str, ward: str) -> float:
    ward_key = f"{city}_{district}_{ward}"
    district_key = f"{city}_{district}"

    if ward_key in neighborhood_cache.get("wards", {}):
        return neighborhood_cache["wards"][ward_key]
    elif district_key in neighborhood_cache.get("districts", {}):
        return neighborhood_cache["districts"][district_key]
    elif city in neighborhood_cache.get("cities", {}):
        return neighborhood_cache["cities"][city]
    else:
        return neighborhood_cache.get("global_mean", 0.0)

# 5. ENDPOINT DỰ ĐOÁN CHÍNH
@app.post("/predict")
async def predict_price(house: HouseRequest):
    try:
        # A. Tính toán Neighborhood_Value_Index
        nh_index = get_neighborhood_index(house.city, house.district, house.ward)
        
        # B. Map dữ liệu từ API thành DataFrame với tên cột chuẩn xác 100% như lúc Train
        input_data = pd.DataFrame([{
            "Area": house.area,
            "Frontage": house.frontage,
            "Access Road": house.accessRoad,
            "Floors": house.floors,
            "Bedrooms": house.bedrooms,
            "Bathrooms": house.bathrooms,
            "Neighborhood_Value_Index": nh_index,
            "City": house.city,
            "House direction": house.houseDirection,
            "Legal status": house.legalStatus,
            "Furniture state": house.furnitureState,
            "Property_Type": house.propertyType
        }])

        # C. Thực hiện dự đoán
        prediction = model_pipeline.predict(input_data)
        predicted_price = float(prediction[0])

        # D. Trả kết quả về cho Frontend
        return {
            "status": "success",
            "data": {
                "predicted_price_billion_vnd": round(predicted_price, 2),
                "applied_neighborhood_index": round(nh_index, 2)
            },
            "message": "Định giá thành công"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")