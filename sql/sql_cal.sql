

-- 2. Tạo cột hình học (geom) từ dữ liệu đã có
ALTER TABLE housing_data ADD COLUMN IF NOT EXISTS geom geometry(Point, 4326);

UPDATE housing_data
SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) -- Chú ý: longitude trước
WHERE longitude IS NOT NULL AND latitude IS NOT NULL;

CREATE INDEX idx_housing_geom ON housing_data USING GIST (geom);

-- 3. Tạo 4 cột khoảng cách
ALTER TABLE housing_data 
ADD COLUMN IF NOT EXISTS dist_to_main_road_km FLOAT,
ADD COLUMN IF NOT EXISTS dist_to_school_km FLOAT,
ADD COLUMN IF NOT EXISTS dist_to_market_km FLOAT,
ADD COLUMN IF NOT EXISTS dist_to_park_water_km FLOAT;

-- 4. TÍNH TOÁN (Chạy từng cái hoặc bôi đen chạy hết)

-- Giao thông 
UPDATE housing_data h
SET dist_to_main_road_km = (
    SELECT ST_Distance(
        ST_Transform(h.geom, 3857), -- Chuyển nhà sang hệ 3857
        r.way                       -- Đường đã ở hệ 3857 sẵn
    ) / 1000
    FROM planet_osm_line r
    WHERE r.highway IN ('trunk', 'primary', 'secondary', 'tertiary') 
    ORDER BY ST_Transform(h.geom, 3857) <-> r.way -- Tìm cái gần nhất theo hệ 3857
    LIMIT 1
);

-- Giáo dục
UPDATE housing_data h
SET dist_to_school_km = (
    SELECT ST_Distance(ST_Transform(h.geom, 3857), s.way) / 1000
    FROM planet_osm_point s
    WHERE s.amenity IN ('school', 'university', 'college', 'kindergarten')
    ORDER BY ST_Transform(h.geom, 3857) <-> s.way
    LIMIT 1
);

-- Thương mại
UPDATE housing_data h
SET dist_to_market_km = (
    SELECT ST_Distance(ST_Transform(h.geom, 3857), m.way) / 1000
    FROM planet_osm_point m
    WHERE m.amenity = 'marketplace' OR m.shop = 'supermarket'
    ORDER BY ST_Transform(h.geom, 3857) <-> m.way
    LIMIT 1
);

-- Môi trường
UPDATE housing_data h
SET dist_to_park_water_km = (
    SELECT ST_Distance(ST_Transform(h.geom, 3857), p.way) / 1000
    FROM planet_osm_polygon p
    WHERE p.leisure IN ('park', 'garden', 'nature_reserve') 
       OR p.natural IN ('water', 'bay') OR p.landuse = 'reservoir'
    ORDER BY ST_Transform(h.geom, 3857) <-> p.way
    LIMIT 1
);


/*KIỂM TRA*/

SELECT address, city, 
       dist_to_main_road_km, 
       dist_to_school_km, 
       dist_to_market_km,
       dist_to_park_water_km
FROM housing_data
WHERE dist_to_school_km IS NOT NULL
LIMIT 10;