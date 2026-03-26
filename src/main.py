from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import joblib
import os
import uvicorn

# Khởi tạo ứng dụng FastAPI
app = FastAPI(
    title="Hoàng Tuấn KGS Real Estate Valuation API",
    description="API dự đoán giá nhà/đất nền dựa trên mô hình Random Forest",
    version="1.0.0"
)

# Cấu hình CORS để cho phép Frontend/Backend khác (.NET Core, React, v.v.) gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong production nên giới hạn domain cụ thể
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# LOAD MODELS (Tải các mô hình đã huấn luyện)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, '..', 'models') 

try:
    rf_model = joblib.load(os.path.join(MODEL_DIR, 'rf_model_ver2.pkl'))
    kmeans = joblib.load(os.path.join(MODEL_DIR, 'kmeans_model_ver2.pkl'))
    model_columns = joblib.load(os.path.join(MODEL_DIR, 'model_columns_ver2.pkl'))
    print("✅ Đã load thành công toàn bộ mô hình AI!")
except Exception as e:
    print(f"❌ Lỗi khi load mô hình: {e}")
    print("Vui lòng kiểm tra lại đường dẫn thư mục 'models' và tên các file .pkl")


class HouseData(BaseModel):
    Area: float
    Frontage: float
    Access_Road: float
    Floors: float
    Bedrooms: float
    Bathrooms: float
    Latitude: float
    Longitude: float
    House_direction: str
    Balcony_direction: str
    Legal_status: str
    Furniture_state: str
    City: str
    Property_Type: str


@app.post("/predict")
def predict_price(data: HouseData):
   
    is_house = 1 if data.Property_Type == 'House' else 0
    floors = 0.0 if data.Property_Type == 'Land' else data.Floors
    bedrooms = 0.0 if data.Property_Type == 'Land' else data.Bedrooms
    bathrooms = 0.0 if data.Property_Type == 'Land' else data.Bathrooms
    
    
    furniture_state = 'Not_Applicable' if data.Property_Type == 'Land' else data.Furniture_state
    furniture_mapping = {'Full': 3, 'Basic': 2, 'Not_Specified': 1, 'Not_Applicable': 0}
    furniture_score = furniture_mapping.get(furniture_state, 1) 
    

    legal_mapping = {'Have certificate': 3, 'Sale contract': 2, 'Not_Specified': 1}
    legal_score = legal_mapping.get(data.Legal_status, 1)
    
  
    def group_direction(direction):
        d = str(direction).lower().strip().replace(' ', '').replace('-', '')
        if d in ['south', 'southeast', 'east', 'đông', 'nam', 'đôngnam']: return 'Cool'
        elif d in ['west', 'northwest', 'southwest', 'tây', 'tâybắc', 'tâynam']: return 'Hot'
        elif d in ['north', 'northeast', 'bắc', 'đôngbắc']: return 'Neutral'
        else: return 'Unknown'
        
    house_group = group_direction(data.House_direction)
    balcony_group = group_direction(data.Balcony_direction)


    coords_df = pd.DataFrame([[data.Latitude, data.Longitude]], columns=['Latitude', 'Longitude'])
    cluster = kmeans.predict(coords_df)[0]
    
   
    input_dict = {
        'Area': data.Area,
        'Frontage': data.Frontage,
        'Access Road': data.Access_Road, 
        'Floors': floors,
        'Bedrooms': bedrooms,
        'Bathrooms': bathrooms,
        'Latitude': data.Latitude,
        'Longitude': data.Longitude,
        'is_House': is_house,
        'furniture_score': furniture_score,
        'legal_score': legal_score,
        'Neighborhood_Cluster': cluster,
        
        # Tạo trực tiếp các cột Dummy (One-Hot) cho Hướng
        'balcony_Cool': 1 if balcony_group == 'Cool' else 0,
        'balcony_Hot': 1 if balcony_group == 'Hot' else 0,
        'balcony_Neutral': 1 if balcony_group == 'Neutral' else 0,
        'balcony_Unknown': 1 if balcony_group == 'Unknown' else 0,
        'house_Cool': 1 if house_group == 'Cool' else 0,
        'house_Hot': 1 if house_group == 'Hot' else 0,
        'house_Neutral': 1 if house_group == 'Neutral' else 0,
        'house_Unknown': 1 if house_group == 'Unknown' else 0,
    }
    
    input_df = pd.DataFrame([input_dict])
    
    
    input_final = input_df.reindex(columns=model_columns, fill_value=0)
    
    # Dự đoán (trả về array nên lấy phần tử [0])
    predicted_price = rf_model.predict(input_final)[0]
    
    # Trả về kết quả JSON
    return {
        "status": "success",
        "input_property_type": data.Property_Type,
        "predicted_price_billion_vnd": round(predicted_price, 3),
        "neighborhood_cluster_id": int(cluster)
    }


if __name__ == "__main__":
    print("🚀 Đang khởi động KGS Real Estate API...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)