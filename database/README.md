# PostgreSQL/PostGIS cho Landslide-WebGIS

Để bật model LR final 3,5 km trên BE/FE, xem [hướng dẫn import QGIS → PostGIS từng bước](../docs/qgis_postgis_setup.md). Hướng dẫn đó dùng đúng nguồn GIS đã train và kiểm tra fingerprint trước khi cho phép tính điểm.

[`schema.sql`](schema.sql) tạo các bảng nghiệp vụ, ba bảng vector ranh giới `country`, `districts_4_provinces`, `study_area_4_provinces`, bảng địa chất GLiM `lithology_4provinces`, hai bảng nối và các index. [`seed.sql`](seed.sql) nạp dữ liệu mẫu cho môi trường phát triển. Bạn có thể dựng DB bằng pgAdmin theo các bước dưới đây hoặc dùng PowerShell từ gốc repo theo mục 1–3.

## Dựng database bằng pgAdmin 4

1. **Kết nối PostgreSQL.** Trong **Servers**, mở máy chủ local và đăng nhập bằng `postgres`. Nếu chưa có kết nối, chọn **Register → Server…**, đặt tên tùy ý và điền trong tab **Connection**: host `localhost`, port `5432`, maintenance database `postgres`, username `postgres` và mật khẩu trên máy.
2. **Tạo database.** Nhấp phải **Databases → Create → Database…**, nhập `landslide_webgis`, chọn **Owner** là `landslide_owner`, rồi **Save**. Nếu DB đã có, mở DB đó.
3. **Bật PostGIS và PostGIS Raster.** Nhấp phải **landslide_webgis → Query Tool** và chạy khối SQL bên dưới bằng **F5**. Nếu PostgreSQL báo không tìm thấy một trong hai extension, cài gói PostGIS khớp với phiên bản PostgreSQL trên máy chủ rồi chạy lại.

   ```sql
   CREATE EXTENSION IF NOT EXISTS postgis;
   CREATE EXTENSION IF NOT EXISTS postgis_raster;
   SELECT current_database(), current_user, postgis_version();
   SELECT extname, extversion FROM pg_extension
   WHERE extname IN ('postgis', 'postgis_raster')
   ORDER BY extname;
   ```

4. **Chạy schema rồi nạp seed.** Kiểm tra kết quả bước 3 hiển thị đúng database và cả hai extension. Trên DB trống, trong **cùng tab Query Tool**, dùng **Open File** (`Ctrl+O`) mở `database/schema.sql` rồi nhấn **F5** để chạy toàn bộ file. Khi tab **Messages** báo thành công, mở `database/seed.sql` và chạy tương tự. [Hướng dẫn Query Tool của pgAdmin](https://www.pgadmin.org/docs/pgadmin4/latest/query_tool_toolbar.html)
5. **Kiểm tra dữ liệu.** Chạy truy vấn sau trong Query Tool. Tab **Data Output** phải có bốn tỉnh Lai Châu, Điện Biên, Sơn La và Yên Bái.

   ```sql
   SELECT name FROM study_areas WHERE area_type = 'province' ORDER BY name;
   ```

Để chạy Pytest, lặp lại bước 3–5 với tên DB `landslide_webgis_test`. Sau đó cấu hình backend theo [README backend](../backend/README.md).

Lớp GeoPackage GLiM có 100 polygon `MULTIPOLYGON`, CRS `EPSG:32648`. Import lớp `GLiM_4provinces_utm48` từ QGIS vào `public.lithology_4provinces`, dùng `geom` làm geometry column, ánh xạ khóa `fid` nguồn thành khóa chính `id`, và giữ các trường thuộc tính (bao gồm đúng tên `Litho`, `IDENTITY_`, `Shape_Length` và `Shape_Area`). Trên DB đang dùng, import lớp trước rồi chạy migration `0004`; migration sẽ nhận diện bảng đã có, kiểm tra cột/geometry/khóa, tạo index và cấp quyền đọc.

## PostGIS Raster cho backend

Backend lấy feature từ raster PostGIS; các file GeoTIFF chỉ là dữ liệu nguồn để import, không phải runtime dependency của API. Bật `postgis_raster` như bước 3 ở trên, rồi tạo schema riêng:

```powershell
psql -X -v ON_ERROR_STOP=1 -U postgres -d landslide_webgis -c 'CREATE SCHEMA IF NOT EXISTS raster_data'
```

Import đủ 12 GeoTIFF nguồn dưới đây vào đúng các tên bảng. Thay `$RasterRoot` bằng thư mục dữ liệu trên máy. Cần cài PostGIS cho đúng phiên bản PostgreSQL và có `raster2pgsql` cùng `psql` trong `PATH` (thường ở thư mục `bin` của PostgreSQL); cấu hình xác thực PostgreSQL cục bộ (ví dụ `%APPDATA%\postgresql\pgpass.conf`) thay vì ghi mật khẩu vào lệnh hoặc tài liệu.

| Bảng PostGIS | File nguồn |
|---|---|
| `elevation` | `dem_4provinces_utm48_250m.tif` |
| `slope` | `slope_4provinces_utm48_250m.tif` |
| `distance_roads` | `distance_roads_250m_corrected.tif` |
| `distance_rivers` | `distance_rivers_250m_corrected.tif` |
| `clay` | `SoilGrids_clay_15-30cm_utm48_250m_v3.tif` |
| `sand` | `SoilGrids_sand_15-30cm_utm48_250m.tif` |
| `silt` | `SoilGrids_silt_15-30cm_utm48_250m.tif` |
| `soc` | `SoilGrids_soc_15-30cm_utm48_250m.tif` |
| `bdod` | `SoilGrids_bdod_15-30cm_utm48_250m.tif` |
| `cfvo` | `SoilGrids_cfvo_15-30cm_utm48_250m.tif` |
| `lithology` | `GLiM_4provinces_utm48_250m.tif` |
| `landcover` | `worldcover_4provinces_utm48_250m.tif` |

Ví dụ import một bảng từ PowerShell:

```powershell
$RasterRoot = 'C:\GISData\ds402'
raster2pgsql -s 32648 -I -C -M -t 256x256 `
  "$RasterRoot\dem_4provinces_utm48_250m.tif" raster_data.elevation |
  psql -X -v ON_ERROR_STOP=1 -h localhost -p 5432 -U postgres -d landslide_webgis
```

Lặp lại lệnh cho các cặp bảng/file trong bảng trên, thay tên file và tên bảng đích. Chỉ import khi các bảng đích chưa tồn tại; không dùng tùy chọn drop khi dữ liệu đã có. Nếu API kết nối bằng role `landslide_user`, cấp quyền đọc:

```powershell
psql -X -v ON_ERROR_STOP=1 -U postgres -d landslide_webgis -c 'GRANT USAGE ON SCHEMA raster_data TO landslide_user' -c 'GRANT SELECT ON ALL TABLES IN SCHEMA raster_data TO landslide_user'
```

Đảm bảo `public.study_area_4_provinces` đã được nạp geometry AOI ở EPSG:4326; `schema.sql` chỉ tạo bảng rỗng nếu chưa import dữ liệu ranh giới. Kiểm tra bảng AOI:

```sql
SELECT count(*) AS geometry_count, array_agg(DISTINCT ST_SRID(geom)) AS srids
FROM public.study_area_4_provinces
WHERE geom IS NOT NULL;
```

Sau đó xác minh đủ bảng raster, CRS, độ phân giải, cùng lưới và dữ liệu nằm trong database:

```sql
SELECT r_table_name, srid, scale_x, scale_y, num_bands, same_alignment, out_db
FROM raster_columns
WHERE r_table_schema = 'raster_data'
ORDER BY r_table_name;
```

Mong đợi 12 dòng, `srid = 32648`, `scale_x = 250`, `scale_y = -250`, `same_alignment = true`, `out_db = {f}`. Bảng AOI `public.study_area_4_provinces` cũng phải có geometry. Sau đó cấu hình backend kết nối đúng database và gọi `POST /api/v1/predictions/features` theo [README backend](../backend/README.md). Không cần thêm thư viện raster Python; phép trích xuất dùng PostGIS Raster SQL.

## 1. Tạo role và database

Đặt thông tin kết nối cho phiên PowerShell. Đổi cổng nếu PostgreSQL trên máy dùng cổng khác.

```powershell
$env:PGHOST = '127.0.0.1'
$env:PGPORT = '5432'
$env:PGCLIENTENCODING = 'UTF8'
```

Trước khi tạo database, kết nối vào DB quản trị `postgres` để kiểm tra máy chủ có gói PostGIS và DB dự án đã tồn tại hay chưa.

```powershell
psql -X -U postgres -d postgres -c "SELECT name, default_version FROM pg_available_extensions WHERE name IN ('postgis', 'postgis_raster') ORDER BY name" -c "SELECT datname FROM pg_database WHERE datname = 'landslide_webgis'"
```

Nếu truy vấn extension không liệt kê đủ `postgis` và `postgis_raster`, cài gói PostGIS khớp với phiên bản PostgreSQL trên Windows rồi chạy lại. Nếu truy vấn database trả 0 dòng, tạo DB bằng lệnh `createdb` bên dưới. Với DB đã có, bỏ qua lệnh `createdb`.

Trên PostgreSQL mới, tạo hai role một lần. `--pwprompt` yêu cầu nhập mật khẩu cho role mới. Schema cấp quyền đọc cho `landslide_user`, nên role này cần tồn tại cả khi dùng `postgres` để chạy API trên máy cá nhân.

```powershell
createuser -U postgres --login --pwprompt landslide_owner
createuser -U postgres --login --pwprompt landslide_user
createdb -U postgres -O landslide_owner landslide_webgis
psql -X -v ON_ERROR_STOP=1 -U postgres -d landslide_webgis -c 'CREATE EXTENSION IF NOT EXISTS postgis' -c 'CREATE EXTENSION IF NOT EXISTS postgis_raster' -c 'GRANT USAGE, CREATE ON SCHEMA public TO landslide_owner' -c 'GRANT USAGE ON SCHEMA public TO landslide_user'
```

Trong `backend/.env`, đặt `DB_NAME=landslide_webgis`. Nếu chạy local bằng `DB_USER=postgres` như file mẫu, điền mật khẩu của `postgres`. Để API chạy với quyền chỉ đọc, dùng `DB_USER=landslide_user` và mật khẩu tương ứng. [Mẫu cấu hình](../backend/.env.example)

## 2. Tạo bảng và nạp dữ liệu mẫu

Trên database trống đã bật PostGIS và PostGIS Raster, chạy:

```powershell
psql -X -v ON_ERROR_STOP=1 -U landslide_owner -d landslide_webgis -f database/schema.sql
psql -X -v ON_ERROR_STOP=1 -U landslide_owner -d landslide_webgis -f database/seed.sql
psql -X -v ON_ERROR_STOP=1 -U landslide_user -d landslide_webgis -c "SELECT name FROM study_areas WHERE area_type = 'province' ORDER BY name"
```

Truy vấn cuối trả về Lai Châu, Điện Biên, Sơn La và Yên Bái. Có thể chạy lại seed để kiểm tra các lệnh INSERT đều báo `INSERT 0 0`.

Nếu quản lý database bằng Alembic, dùng role `landslide_owner` qua `DB_USER` và `DB_PASSWORD` trong terminal chạy migration, hoặc cấu hình riêng `MIGRATION_DATABASE_URL`. Trên DB trống ở bước 1, chạy `python -m alembic upgrade head` từ `backend/` thay cho lệnh chạy `schema.sql`, sau đó chạy `seed.sql`. Với DB đã dựng từ SQL baseline, stamp revision `0001`, rồi chạy `python -m alembic upgrade head`; migration `0002` sẽ tạo hoặc kiểm tra hai bảng ranh giới đã import từ QGIS. Với DB đã dựng từ phiên bản `schema.sql` mới nhất, chỉ stamp `head` sau khi đã đối chiếu schema với các revision. [Hướng dẫn backend](../backend/README.md)

## 3. Database kiểm thử

Tạo DB riêng rồi dùng lại hai file SQL. Các role ở bước 1 dùng chung cho cả hai DB.

```powershell
createdb -U postgres -O landslide_owner landslide_webgis_test
psql -X -v ON_ERROR_STOP=1 -U postgres -d landslide_webgis_test -c 'CREATE EXTENSION IF NOT EXISTS postgis' -c 'GRANT USAGE, CREATE ON SCHEMA public TO landslide_owner' -c 'GRANT USAGE ON SCHEMA public TO landslide_user'
psql -X -v ON_ERROR_STOP=1 -U landslide_owner -d landslide_webgis_test -f database/schema.sql
psql -X -v ON_ERROR_STOP=1 -U landslide_owner -d landslide_webgis_test -f database/seed.sql
```

Pytest mặc định dùng database `<DB_NAME>_test`. Dùng role `landslide_owner` qua `DB_USER` và `DB_PASSWORD` trong terminal chạy test, hoặc cấu hình riêng `TEST_DATABASE_URL` trỏ tới `landslide_webgis_test` bằng role này. Chạy `python -m pytest -q` từ thư mục `backend/`.
