# Landslide-WebGIS API

FastAPI đọc 12 raster PostGIS, trích 47 biến GIS trong vùng **3.500 m**, ghép **rain_24h_mm**, rồi chạy model **Logistic Regression final**. Bundle đã đặt tại `models/landslide_lr.joblib`; không train lại. Mưa có thể nhập tay hoặc tự lấy dự báo ngày từ Open-Meteo / ECMWF IFS; xem [hướng dẫn mưa dự báo](../docs/rainfall_setup.md).

**Chưa import dữ liệu QGIS thì GIS sẽ unavailable.** Làm theo [hướng dẫn QGIS → PostGIS](../docs/qgis_postgis_setup.md). Backend không mở GeoTIFF khi phục vụ yêu cầu; chỉ đọc raster trong DB và fingerprint trong `models/`.

Máy hiện tại đã được import ngày 03/12/2026: 12 raster, 4 vector và 16 layer danh mục thật; model báo ready. [Kết quả xác minh](../docs/reports/2026-12-03-postgis-import-verification.json) ghi 60 test BE qua và 36 điểm PostGIS khớp LR gốc. Không chạy lại lệnh tạo bảng/import vào các bảng đã có dữ liệu.

## Cài môi trường mới

Dùng Python **3.12**. Từ `backend/`:

```powershell
python -m venv .venv
& .venv/Scripts/python.exe -m pip install -r requirements.txt -r requirements-model.txt
```

Tạo `.env` từ `.env.example` nếu chưa có; điền đúng kết nối PostgreSQL và `FRONTEND_ORIGINS`. Giữ `RESEARCH_MODEL_PATH` trống để dùng bundle trong `backend/models`. Worker cần cả thư viện ML và `osgeo/GDAL` để chiếu tọa độ đúng như lúc train. Trên Windows đặt `RESEARCH_PYTHON` tới QGIS Python; chỉ để trống khi Python của API đã có đủ ML và GDAL. Cài pip hai requirements chưa tự cung cấp GDAL trên Windows. Không cần thư mục research khi triển khai API.

| Biến | Ý nghĩa |
|---|---|
| RESEARCH_MODEL_PATH | Tùy chọn; bundle LR đáng tin cậy, metadata cùng thư mục |
| RESEARCH_PYTHON | Python chứa đúng bộ thư viện ML và osgeo/GDAL; máy hiện tại dùng QGIS Python |
| PREDICTION_TIMEOUT_SECONDS | Timeout mỗi lần gọi worker, mặc định 180 giây |
| DB_COMMAND_TIMEOUT_SECONDS | Timeout mỗi truy vấn DB, mặc định 30 giây |
| RAINFALL_PROVIDER | `open_meteo` hoặc trống; dự báo hôm nay và hai ngày tới, UTC+7 |
| RAINFALL_API_KEY | Không dùng với Open-Meteo phi thương mại; để trống |

`requirements-model.txt` cố định các phiên bản của release; đặc biệt sklearn **1.9.1**. Chỉ nạp bundle do nhóm tạo và tin cậy. `RESEARCH_ROOT` được giữ để tương thích cấu hình cũ, không còn xác định model mặc định.

Với QGIS Python, cài các gói ML vào `backend/.deps` từ thư mục `backend/` nếu máy mới chưa có:

```powershell
& 'C:/Program Files/QGIS 4.2.3/bin/python-qgis.bat' -m pip install --target .deps -r requirements-model.txt
```

GDAL chỉ chiếu điểm WGS84 → EPSG:32648; các pixel/feature vẫn đọc từ PostGIS. Cách này tránh sai lệch số thực giữa GDAL và PostGIS làm đổi ô nằm đúng rìa hình tròn 3,5 km.

## Chạy trên máy hiện tại

Môi trường kiểm thử đã được cài trong `.venv312`, dùng Python đi kèm QGIS. Trong `backend/` chạy:

```powershell
& .venv312/Scripts/python.exe -c "import os,runpy; dll=os.add_dll_directory('C:/Program Files/QGIS 4.2.3/bin'); runpy.run_module('uvicorn',run_name='__main__')" app.main:app --host 127.0.0.1 --port 8000
```

Đường dẫn DLL ở trên dành riêng cho QGIS Python trên máy hiện tại. `.env` đã trỏ `RESEARCH_PYTHON` tới QGIS Python; thư viện inference nằm trong `backend/.deps` (không commit). Với Python 3.12 thông thường và `.venv` đã cài hai requirements, lệnh đơn giản là:

```powershell
& .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Swagger: http://127.0.0.1:8000/docs. Chạy FE từ `frontend/` bằng `npm ci` rồi `npm run dev`.

## Hợp đồng dự đoán

- `GET /api/v1/predictions/status`: kiểm tra checksum model, runtime sklearn, raster/grid/pixel/AOI và tile chồng lặp. `status=ready` khi cả ba cờ cấu hình đều true. Chưa import GIS thì trả `unavailable` kèm phần thiếu.
- `POST /api/v1/predictions/features`: chỉ trích **47 biến GIS**, không cần mưa và không tính score. Bán kính 3500 m; điểm và tâm ô chứa điểm phải thuộc AOI; độ phủ hợp lệ chung ít nhất 90%.
- `POST /api/v1/predictions`: trích GIS và chạy full LR pipeline cùng mưa đầu vào.
- `GET /api/v1/rainfall/forecast?longitude=103.5&latitude=21.5&prediction_date=YYYY-MM-DD`: mưa dự báo ngày, không cần DB; cache theo điểm/ngày trong các khoảng 30 phút.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/predictions/status'
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/v1/predictions' `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"longitude":103.5,"latitude":21.5,"prediction_date":"2026-12-03","province":"Son La","rain_24h_mm":25.5}'
```

Mưa nhập tay là tổng mưa ngày UTC+7 tính bằng mm; bắt buộc hữu hạn, không âm, chấp nhận 0. Giữ `rainfall_source=manual` (mặc định) để dùng hợp đồng cũ. Với `rainfall_source=open_meteo_forecast`, bỏ `rain_24h_mm`: BE tự lấy tổng mưa ngày được chọn và trả `rainfall_forecast` kèm provenance. Hỗ trợ hôm nay và hai ngày kế tiếp theo UTC+7. Ngày khác trả 422; upstream lỗi/thiếu dữ liệu trả `503 RAINFALL_UNAVAILABLE`, không thay bằng 0. Kết quả không lưu thành bản ghi quan trắc.

Kết quả gồm `score`, `predicted_label`, `threshold`, `gis_coverage`, `analysis_radius_m=3500`, `rain_24h_mm`, `prediction_scope=susceptibility_with_input_rainfall`. Ngưỡng giữ nguyên **0.28839018936678334**; score chưa hiệu chuẩn thành xác suất sạt lở thực tế.

Ngoài AOI/thiếu độ phủ: score và nhãn null. Thiếu model/runtime/GIS tương thích: `503 MODEL_UNAVAILABLE`. Thiếu raster ở endpoint features: `503 RASTER_DATA_UNAVAILABLE`. Đầu vào không hợp lệ: 422. Không lưu prediction vào DB hoặc tạo cảnh báo.

Fingerprint so sánh toàn bộ mosaic của 12 raster mỗi lần kiểm tra/dự đoán để phát hiện pixel bị thay, không chỉ đọc metadata. Điều này có thể tốn thời gian; chưa cache khi chưa có cơ chế phiên bản dữ liệu bất biến.

## Kiểm thử

```powershell
python -m pytest -q
```

Bộ test catalog/database cần DB PostGIS riêng có hậu tố `_test`, được dựng bằng schema/seed theo [database README](../database/README.md). Fixtures rollback sau mỗi test. Test model có thể đối chiếu 36 dự đoán LR gốc nếu dataset research cục bộ có sẵn. Test PostGIS tổng hợp chỉ chạy truy vấn SELECT và không import GIS.

Các endpoint boundaries, GLiM, rainfall, events, alerts và GeoServer WMS giữ hợp đồng hiện có. Dữ liệu mưa trong danh mục chưa được tự động đưa vào model.
