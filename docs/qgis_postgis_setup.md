# Đưa dữ liệu QGIS vào PostGIS và bật model LR final

Code BE/FE đã theo model final: bán kính **3.500 m**, **47 biến GIS + rain_24h_mm**, ngưỡng **0.28839018936678334**. Model nằm tại `backend/models/landslide_lr.joblib`. Không train lại. Các bước dưới đây do bạn thực hiện; việc cập nhật code không tự import GIS vào DB.

**Cập nhật 03/12/2026:** theo yêu cầu tiếp theo, Codex đã nạp đầy đủ các layer vào DB local và kiểm thử thành công. [Báo cáo xác minh](reports/2026-12-03-postgis-import-verification.json). Các bước dưới đây dành cho cài mới hoặc đối chiếu; không import lặp vào các bảng hiện tại.

## 1. Chuẩn bị database

Mở pgAdmin, chọn đúng database trong `backend/.env` (mặc định `landslide_webgis`), mở Query Tool:

```sql
SELECT current_database(), current_user;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_raster;
CREATE SCHEMA IF NOT EXISTS raster_data;
SELECT extname FROM pg_extension WHERE extname IN ('postgis','postgis_raster');
SELECT to_regclass('public.study_area_4_provinces'),
       to_regclass('public.districts_4_provinces');
```

Nếu extension không cài được, cài PostGIS khớp với PostgreSQL bằng Stack Builder. Máy hiện tại có PostgreSQL 18. Nếu hai bảng vector chưa tồn tại, dựng schema theo [database README](../database/README.md). Chỉ chạy `database/schema.sql` trên DB trống; DB đã có schema thì dùng migrations hoặc bỏ qua bước tạo bảng. Không chạy lại schema để ghi đè.

Schema sử dụng các role `landslide_owner`, `landslide_user`; làm phần tạo role trong database README nếu máy chưa có. `seed.sql` chỉ là dữ liệu mẫu, không thay thế raster/ranh giới thật và không cần cho suy luận.

## 2. Import ranh giới bằng QGIS

File nguồn chính xác trên máy:
`QGIS/ie402/study_area_4_provinces.geojson` ở thư mục môn học, cạnh thư mục repo. File có **38 Polygon**, CRS **EPSG:4326**, thuộc bốn tỉnh `Lai Chau`, `Dien Bien`, `Son La`, `Yen Bai`.

1. Trong QGIS, kéo file này vào bản đồ.
2. Trong Browser, nhấp phải PostgreSQL → New Connection. Nhập host, port, database, user theo `backend/.env`, rồi Test Connection và OK.
3. Mở Database → DB Manager, chọn kết nối PostgreSQL → schema `public` → Import Layer/File.
4. Chọn layer nguồn trên, đặt bảng mới **`import_study_area`**, primary key **`id`**, geometry column **`geom`**, target CRS **EPSG:4326**. Giữ nguyên tên trường và chữ hoa/thường. Bật spatial index. Không chọn ghi đè bảng hiện có.
5. Kiểm tra bảng staging có 38 dòng rồi mở Query Tool trong pgAdmin:

Tham khảo giao diện [DB Manager của QGIS](https://docs.qgis.org/3.44/en/docs/user_manual/plugins/plugins_db_manager.html).

```sql
SELECT count(*), array_agg(DISTINCT ST_SRID(geom))
FROM public.import_study_area;
SELECT count(*) FROM public.study_area_4_provinces;
SELECT count(*) FROM public.districts_4_provinces;
```

Nếu hai bảng đích đang rỗng, chạy:

```sql
BEGIN;

INSERT INTO public.study_area_4_provinces
    (id, geom, "OBJECTID", f_code, "Province", "District", "Pop_2009", "Code_re")
SELECT id, ST_Force2D(geom)::geometry(Polygon,4326),
       "OBJECTID", f_code, "Province", "District", "Pop_2009", "Code_re"
FROM public.import_study_area
WHERE NOT EXISTS (SELECT 1 FROM public.study_area_4_provinces);

INSERT INTO public.districts_4_provinces
    (id, geom, "OBJECTID", f_code, "Province", "District", "Pop_2009", "Code_re")
SELECT id, ST_Transform(ST_Force2D(geom),32648)::geometry(Polygon,32648),
       "OBJECTID", f_code, "Province", "District", "Pop_2009", "Code_re"
FROM public.import_study_area
WHERE NOT EXISTS (SELECT 1 FROM public.districts_4_provinces);

COMMIT;

SELECT "Province", count(*)
FROM public.districts_4_provinces
GROUP BY "Province" ORDER BY "Province";
```

AOI ở EPSG:4326 dùng kiểm tra vùng dự đoán; bản sao EPSG:32648 trong `districts_4_provinces` giúp FE tải ranh giới bốn tỉnh. Nếu bảng đích đã có dữ liệu, dừng và đối chiếu nguồn, không append thêm hay xóa bảng. GLiM vector có thể import sau cho API danh mục; model chỉ cần raster lithology trong bước 3.

## 3. Import 12 raster bằng raster2pgsql

Dùng đúng 12 file đã train; không resample, clip lại, đổi NoData hoặc dùng lớp render/export khác. Giữ EPSG:32648, pixel 250 m. Dữ liệu pixel phải nằm trong DB; không dùng tùy chọn `-R` (out-of-db) hoặc `-P` (padding thay đổi extent).

Các tùy chọn loader được mô tả trong [tài liệu PostGIS](https://www.postgis.net/docs/manual-3.2/using_raster_dataman.html).

Mở PowerShell tại thư mục gốc `Landslide-WebGIS`:

```powershell
$OriginalRasterRoot = (Resolve-Path '../QGIS/ie402').Path
$RasterRoot = Join-Path $env:TEMP ('landslide_rasters_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $RasterRoot | Out-Null
Get-ChildItem -LiteralPath $OriginalRasterRoot -Filter '*.tif' -File | Copy-Item -Destination $RasterRoot
$Raster2pgsql = 'C:/Program Files/PostgreSQL/18/bin/raster2pgsql.exe'
$Psql = 'C:/Program Files/PostgreSQL/18/bin/psql.exe'
$DbHost = 'localhost'
$DbPort = 5432
$DbName = 'landslide_webgis'
$DbUser = 'postgres'
```

Đổi host/cổng/tên DB/user nếu khác `backend/.env`. Không ghi mật khẩu vào script. Dùng cơ chế nhập mật khẩu của psql hoặc pgpass.

`raster2pgsql` trên Windows có thể không đọc được đường dẫn có dấu tiếng Việt. Đoạn trên tạo bản sao ở thư mục tạm ASCII trước khi nạp; nguồn GIS gốc được giữ nguyên. Nếu đường dẫn TEMP cũng có dấu, chọn một thư mục tạm mới chỉ có ký tự ASCII.

Các cặp bảng/file cần import:

| Bảng trong raster_data | File trong QGIS/ie402 |
|---|---|
| elevation | dem_4provinces_utm48_250m.tif |
| slope | slope_4provinces_utm48_250m.tif |
| distance_roads | distance_roads_250m_corrected.tif |
| distance_rivers | distance_rivers_250m_corrected.tif |
| clay | SoilGrids_clay_15-30cm_utm48_250m_v3.tif |
| sand | SoilGrids_sand_15-30cm_utm48_250m.tif |
| silt | SoilGrids_silt_15-30cm_utm48_250m.tif |
| soc | SoilGrids_soc_15-30cm_utm48_250m.tif |
| bdod | SoilGrids_bdod_15-30cm_utm48_250m.tif |
| cfvo | SoilGrids_cfvo_15-30cm_utm48_250m.tif |
| lithology | GLiM_4provinces_utm48_250m.tif |
| landcover | worldcover_4provinces_utm48_250m.tif |

Ví dụ **một bảng**, chạy khi bảng chưa tồn tại:

```powershell
& $Raster2pgsql -s 32648 -I -C -M -t 256x256 "$RasterRoot/dem_4provinces_utm48_250m.tif" raster_data.elevation |
  & $Psql -X -v ON_ERROR_STOP=1 -h $DbHost -p $DbPort -U $DbUser -d $DbName
if ($LASTEXITCODE -ne 0) { throw 'Import chưa thành công; đọc lỗi trước khi chạy bảng tiếp theo.' }
```

Lặp lại với 11 cặp còn lại trong bảng. Có thể cần nhập mật khẩu cho mỗi lần chạy. Không dùng `-d` của raster2pgsql để drop bảng, không append lại cùng raster. Các tile toàn NoData có thể được công cụ bỏ qua; BE vẫn tính độ phủ trên lưới chung.

## 4. Quyền truy cập và kiểm tra

Trong pgAdmin:

```sql
GRANT USAGE ON SCHEMA raster_data TO landslide_user;
GRANT SELECT ON ALL TABLES IN SCHEMA raster_data TO landslide_user;
GRANT SELECT ON public.study_area_4_provinces, public.districts_4_provinces TO landslide_user;

SELECT r_table_name, srid, scale_x, scale_y, num_bands, same_alignment, out_db
FROM raster_columns
WHERE r_table_schema='raster_data'
ORDER BY r_table_name;
```

Mong đợi đủ 12 tên bảng trên, SRID 32648, scale_x=250, scale_y=-250, một band, same_alignment=true, out_db={f}. Bảng thêm ngoài 12 bảng này không ảnh hưởng, nhưng không được có tile chồng lặp trong mỗi bảng bắt buộc.

## 5. Chạy BE/FE và thử dự đoán

Xem [backend README](../backend/README.md) để cài Python và chạy API. Máy hiện tại đã cấu hình `RESEARCH_PYTHON` dùng QGIS Python và thư viện ML trong `backend/.deps`; model không cần thư mục research khi chạy.

Từ terminal khác, tại `frontend/`:

```powershell
npm ci
npm run dev
```

Kiểm tra API:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/boundaries/provinces'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/predictions/status'
```

Chỉ khi model, runtime và GIS đều hợp lệ thì status là `ready`. BE so sánh toàn bộ pixel/grid/AOI với fingerprint của nguồn đã train; metadata đúng chưa đủ. Việc kiểm tra toàn bộ 12 raster có thể mất thời gian.

```powershell
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/v1/predictions' `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"longitude":103.5,"latitude":21.5,"prediction_date":"2026-12-03","province":"Son La","rain_24h_mm":25.5}'
```

25.5 mm ở ví dụ chỉ để thử luồng; thay bằng lượng mưa thật khi sử dụng. FE: mở http://127.0.0.1:5173, chọn tỉnh → chọn điểm → ngày của dữ liệu mưa → nhập tổng mưa ngày UTC+7 (mm) → đánh giá. Sau khi import, bấm **Kiểm tra lại model / GIS** hoặc tải lại trang.

## 6. Nếu chưa chạy được

| Biểu hiện | Kiểm tra |
|---|---|
| Health 503 DATABASE_UNAVAILABLE | Host, cổng, DB, user, mật khẩu trong backend/.env |
| Bản đồ không có bốn tỉnh | districts_4_provinces phải có geometry EPSG:32648 và trường Province |
| model_configured=false | Đủ 5 file trong backend/models, model checksum đúng |
| runtime_configured=false | Python ML có đúng sklearn 1.9.1 và các gói requirements-model.txt |
| gis_configured=false | Đủ raster/AOI, pixel/grid/source đúng, không padding hay tile lặp |
| 422 | Đủ tọa độ, ngày và rain_24h_mm là số hữu hạn >=0; không truyền chuỗi/boolean |
| outside_aoi / insufficient_coverage | Chọn điểm khác trong vùng đủ dữ liệu; API trả null thay vì bịa điểm 0 |

API mưa chưa được gọi. Sau này provider mưa chỉ cần cấp giá trị `rain_24h_mm` theo hợp đồng đang có. Điểm LR chưa được hiệu chuẩn thành xác suất sự kiện và không phải cảnh báo chính thức.

## Kiểm thử tùy chọn

Test API/model không cần import raster thật. Các test catalog/database cũ cần DB riêng tên kết thúc bằng `_test`, đã chạy schema và seed theo database README. Không dùng DB vận hành làm DB test.
