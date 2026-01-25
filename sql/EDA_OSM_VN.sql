-- 1. Khám phá bảng planet_osm_point (Các địa điểm dạng Điểm)

SELECT amenity, COUNT(*) as so_luong
FROM planet_osm_point
WHERE amenity IS NOT NULL
GROUP BY amenity
ORDER BY so_luong DESC
LIMIT 20;

/* Kết Quả:
Danh sách như cafe, restaurant, school, bank, pharmacy... 
Điều này giúp quyết định nên lấy school hay university để tính khoảng cách.
*/

-- 2. Khám phá bảng planet_osm_line (Các đối tượng dạng Đường)
SELECT highway, COUNT(*) as so_luong
FROM planet_osm_line
WHERE highway IS NOT NULL
GROUP BY highway
ORDER BY so_luong DESC
LIMIT 20;

/* Kết Quả:
Danh sách các residential (đường dân sinh), tertiary, secondary, primary, trunk (đường trục chính).
Và khi tính khoảng cách đến đường lớn, chúng ta thường chỉ quan tâm đến nhóm trunk, primary, secondary.
*/

-- 3. Khám phá bảng planet_osm_polygon (Các đối tượng dạng Vùng)
SELECT leisure, COUNT(*) as so_luong
FROM planet_osm_polygon
WHERE leisure IS NOT NULL
GROUP BY leisure
ORDER BY so_luong DESC
LIMIT 20;

/* Kết Quả:
Danh sách các park, garden, pitch (sân bóng), swimming_pool.
*/

--> Câu hỏi: "Có những loại hình mặt nước (natural/water) nào?"

SELECT "natural", COUNT(*) as so_luong
FROM planet_osm_polygon
WHERE "natural" IS NOT NULL
GROUP BY "natural"
ORDER BY so_luong DESC;

/* Kết Quả:
water, wood (rừng), sand.
*/

-- 4. Khám phá bảng planet_osm_roads (Bảng phụ trợ)
SELECT highway, COUNT(*)
FROM planet_osm_roads
GROUP BY highway
ORDER BY count DESC;
