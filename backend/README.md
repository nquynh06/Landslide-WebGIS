# Landslide-WebGIS API

FastAPI cung cấp API cho ranh giới PostGIS, thuộc tính GLiM, metadata ứng dụng và trích xuất raster PostGIS trong vùng cố định 5 km. Model chưa được tích hợp để tính điểm. Mưa và lịch sử sạt lở vẫn là các luồng dữ liệu riêng, chưa có dữ liệu vận hành. Xem [hợp đồng API](../docs/api_specification.md) và [hướng dẫn tích hợp](../docs/integration_contract.md).

## 1. Cài môi trường

Từ thư mục `backend/`, dùng Python 3.11 để cài các thư viện của dự án.

```powershell
python --version
python -m pip install -r requirements.txt
```

Tạo `.env` từ `.env.example` nếu chưa có. Điền `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` theo PostgreSQL trên máy; giữ đúng tên database đang dùng, không dùng mật khẩu trong tài liệu mẫu. `FRONTEND_ORIGINS` khai báo origin frontend được phép gọi API.

Backend đọc raster trực tiếp từ schema PostGIS `raster_data`; không cần `GIS_DATA_ROOT` hay các file GeoTIFF trên máy chạy API. Database phải bật cả `postgis` và `postgis_raster`, có đủ 12 bảng raster lưu trong database (không phải tham chiếu file ngoài), EPSG:32648, pixel 250 m, cùng lưới, và bảng AOI `public.study_area_4_provinces`. Cách bật extension, import dữ liệu và xác minh bảng được ghi ở [README database](../database/README.md).

`POST /api/v1/predictions/features` kiểm tra riêng đường đọc dữ liệu. Điểm dự đoán vẫn tắt: model chưa được huấn luyện, và backend chưa có adapter đối chiếu fingerprint nguồn PostGIS với fingerprint trong model bundle. Không bỏ bước này để tránh dùng sai dữ liệu khi suy luận.

Các biến dưới đây dành cho bước triển khai model về sau:

| Biến | Giá trị |
|---|---|
| `RESEARCH_PYTHON` | Python runtime có joblib, pandas và scikit-learn tương thích với bundle |
| `RESEARCH_MODEL_PATH` | Đường dẫn tới bundle đáng tin cậy `fixed5km_v1/model.joblib` |
| `RESEARCH_ROOT` | Mặc định là thư mục `research/` trong repo; chỉ dùng để xác định đường dẫn model mặc định |
| `PREDICTION_TIMEOUT_SECONDS` | Timeout cho một lần suy luận, mặc định 180 giây |

Model bundle hiện chưa được huấn luyện/commit vào repository và chưa có adapter xác minh fingerprint nguồn PostGIS, vì vậy điểm dự đoán vẫn unavailable. `GET /api/v1/predictions/status` báo riêng trạng thái PostGIS và model. Chỉ nạp bundle do nhóm tạo và tin cậy vì joblib dùng serialization có thể thực thi mã.

## 2. Chạy API và kiểm tra

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Từ một terminal khác:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/boundaries/provinces'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/predictions/status'
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/v1/predictions/features' `
  -ContentType 'application/json' `
  -Body '{"longitude":103.5,"latitude":21.5}'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/study-areas?area_type=province'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/lithology?page_size=5'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/rainfall?data_type=observation'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/alerts/-1'
```

Health trả `{"status":"ok","database":"connected"}` khi truy vấn DB thành công. `/api/v1/predictions/features` là phép thử độc lập: backend truy vấn raster trong PostGIS, lấy vùng tròn 5 km, dùng mask hợp lệ chung và trả 47 feature khi độ phủ đạt ít nhất 90%. `/api/v1/boundaries/provinces` trả GeoJSON bốn tỉnh đã dissolve từ `districts_4_provinces`. `/api/v1/lithology` trả thuộc tính GLiM, không trả geometry. Swagger UI tại [localhost/docs](http://127.0.0.1:8000/docs), ReDoc tại [localhost/redoc](http://127.0.0.1:8000/redoc).

Hiện tại `/api/v1/predictions` trả `503 MODEL_UNAVAILABLE`; không bật điểm số chỉ bằng cách cấu hình model path. Chỉ triển khai scoring sau khi có adapter xác minh fingerprint của raster PostGIS với provenance của model bundle.

Trong `/api/v1/predictions/status`, `gis_configured: true` xác nhận raster PostGIS sẵn sàng; `status: "unavailable"` và `runtime_configured: false` là bình thường cho đến khi model scoring được tích hợp.

Ví dụ kiểm tra model:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/predictions/status'
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/v1/predictions' `
  -ContentType 'application/json' `
  -Body '{"longitude":103.5,"latitude":21.5,"prediction_date":"2026-12-02","province":"Sơn La"}'
```

Kết quả là điểm nhạy cảm tương đối cho vùng bán kính cố định 5 km, không phải xác suất sự kiện hay cảnh báo theo thời gian. Nếu vùng nằm ngoài AOI/thiếu độ phủ, API trả trạng thái không hỗ trợ và không thay điểm thiếu bằng `0`. Mưa/lịch sử sạt lở vẫn để trống nếu DB chưa có dữ liệu.

Nếu health trả `503 DATABASE_UNAVAILABLE`, dùng `psql` thử cùng host, cổng, user và tên DB trong `.env`. Ví dụ với cấu hình local trong file mẫu:

```powershell
psql -h localhost -p 5432 -U postgres -d landslide_webgis -c 'SELECT current_database(), current_user'
```

Lỗi `password authentication failed` cần kiểm tra cặp `DB_USER` và `DB_PASSWORD`. Lỗi `database "landslide_webgis" does not exist` cần tạo DB theo [hướng dẫn database](../database/README.md). Sau khi health trả 200, gọi `/api/v1/study-areas?area_type=province` để kiểm tra cả bảng và dữ liệu mẫu; kết quả mong đợi là bốn tỉnh.

## 3. Kiểm thử

Dựng và seed DB `landslide_webgis_test` theo phần 3 của database README. Từ `backend/` chạy:

```powershell
python -m pytest -q
python -m alembic check
```

Fixtures mở transaction và rollback trên DB kiểm thử. Pytest kiểm tra DB thật, 16 API paths, CORS, validation, model-readiness và phân trang; test tích hợp cần database PostGIS riêng có hậu tố `_test`. `python -m alembic check` dùng DB phát triển đã chạy migration.

## 4. Cấu trúc

| Thư mục | Trách nhiệm |
|---|---|
| `app/core/` | Settings, SQLAlchemy engine và session |
| `app/models/` | ORM ánh xạ bảng PostgreSQL/PostGIS |
| `app/schemas/` | Query, response, validation và phân trang |
| `app/repositories/` | Truy vấn, lọc và sắp xếp |
| `app/services/` | Tra tài nguyên và ghép chi tiết cảnh báo |
| `app/api/v1/endpoints/` | Router cho boundaries, prediction và các API tài nguyên |
| `migrations/`, `tests/` | Alembic và bộ kiểm thử |

Frontend dùng GeoServer WMS trực tiếp; GeoServer cần bật CORS cho `http://localhost:5173`. API không thay GeoServer để truyền raster. Bảng rainfall/landslide_events và các endpoint hiện hữu được giữ lại nhưng có thể trả danh sách rỗng.
