-- Tạo bảng mới khớp với cấu trúc file V3 (Đã chuẩn hóa tên cột)
CREATE TABLE housing_data (
    id SERIAL PRIMARY KEY,              -- ID tự tăng
    address TEXT,                       -- Address
    area FLOAT,                         -- Area
    frontage FLOAT,                     -- Frontage
    access_road FLOAT,                  -- Access Road -> access_road
    house_direction TEXT,               -- House direction -> house_direction
    balcony_direction TEXT,             -- Balcony direction -> balcony_direction
    floors FLOAT,                       -- Floors
    bedrooms FLOAT,                     -- Bedrooms
    bathrooms FLOAT,                    -- Bathrooms
    legal_status TEXT,                  -- Legal status -> legal_status
    furniture_state TEXT,               -- Furniture state -> furniture_state
    price FLOAT,                        -- Price
    latitude FLOAT,                     -- Latitude
    longitude FLOAT,                    -- Longitude
    city TEXT,                          -- City
    property_type TEXT,                 -- Property_Type -> property_type
    log_price FLOAT,                    -- log_price
    location_cluster FLOAT              -- location_cluster
);