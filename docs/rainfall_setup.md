# Mưa dự báo Open-Meteo cho dự đoán sạt lở

## 1. Cài và cấu hình

Không cài thêm ứng dụng thời tiết, không cần API key cho endpoint Open-Meteo phi thương mại đang dùng. BE gọi HTTPS ra Internet bằng `httpx`, đã có trong `backend/requirements.txt`. Máy hiện tại đã có dependency này. Máy mới cài dependencies theo [README backend](../backend/README.md).

Trong `backend/.env`, có thể đặt:

```dotenv
RAINFALL_PROVIDER=open_meteo
RAINFALL_API_KEY=
```

Giá trị provider trống cũng dùng Open-Meteo để tương thích `.env` cũ. Không cần sửa DB, import mưa hoặc nhập API key. Tên provider khác chưa được hỗ trợ và sẽ báo không lấy được mưa.

## 2. Khởi động trên máy hiện tại

Sau khi cập nhật code, dừng BE cũ bằng **Ctrl+C**, mở PowerShell ở thư mục gốc repo:

```powershell
Set-Location backend
& .venv312/Scripts/python.exe -c "import os,runpy; dll=os.add_dll_directory('C:/Program Files/QGIS 4.2.3/bin'); runpy.run_module('uvicorn',run_name='__main__')" app.main:app --host 127.0.0.1 --port 8000
```

Terminal khác từ thư mục gốc:

```powershell
Set-Location frontend
npm run dev
```

Mở [FE](http://127.0.0.1:5173), nhấn **Ctrl+Shift+R**. Terrain server/GeoServer là các dịch vụ bản đồ riêng, không cần để API mưa hoạt động. Nếu các dịch vụ đã được bật, dùng lại tiến trình đang chạy, không bật thêm bản trùng cổng.

## 3. Sử dụng trên FE

1. Giữ **Nguồn lượng mưa → Mưa dự báo · Open-Meteo** (mặc định).
2. Chọn tỉnh và bấm bản đồ để chọn điểm. FE tự yêu cầu BE lấy mưa cho điểm/ngày hiện tại.
3. Ngày mặc định là **hôm nay theo UTC+7**; có thể chọn thêm ngày mai hoặc ngày kia.
4. Chờ ô **Tổng mưa 24 giờ (mm)** được điền tự động, rồi bấm **ĐÁNH GIÁ ĐIỂM ĐÃ CHỌN** khi model/GIS sẵn sàng.
5. Ô kết quả ghi **“Sử dụng lượng mưa dự báo cho hôm nay (…)”**, số mm, nguồn Open-Meteo / ECMWF IFS và thời điểm lấy dữ liệu. Với ngày khác sẽ ghi đúng ngày đó.

Đổi điểm, ngày hoặc nguồn mưa sẽ xóa kết quả cũ và bỏ phản hồi tải mưa đã lỗi thời. Chế độ **Nhập lượng mưa thủ công** giữ cách dùng trước đây và cho phép ngày ngoài khoảng dự báo. Khi đó kết quả ghi “nhập thủ công”, không ghi là mưa dự báo.

API lỗi/thiếu dữ liệu: dùng **Thử lấy mưa lại** hoặc chuyển nhập tay với số liệu bạn có. Không tự thay dữ liệu thiếu bằng 0. **0 mm hợp lệ** chỉ khi API hoặc người dùng thực sự cung cấp 0.

## 4. Kiểm tra API

Từ PowerShell, lấy ngày Việt Nam, rồi gọi BE:

```powershell
$rainDay = [DateTime]::UtcNow.AddHours(7).ToString('yyyy-MM-dd')
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/rainfall/forecast?longitude=103.5&latitude=21.5&prediction_date=$rainDay"
```

Kết quả có `rain_24h_mm`, `prediction_date`, `source=open_meteo_forecast`, `weather_model=ecmwf_ifs`, khoảng thời gian và `fetched_at`. Swagger tại [API docs](http://127.0.0.1:8000/docs).

Để dự đoán bằng mưa tự động, POST `/api/v1/predictions`:

```json
{
  "longitude": 103.5,
  "latitude": 21.5,
  "prediction_date": "2026-12-03",
  "province": "Son La",
  "rainfall_source": "open_meteo_forecast"
}
```

Thay ngày ví dụ bằng hôm nay/ngày mai/ngày kia. **Bỏ `rain_24h_mm` ở chế độ dự báo**: BE tự lấy giá trị và dùng nó cho model. Truyền đồng thời số mưa thủ công sẽ bị từ chối 422. Chế độ nhập tay dùng `rainfall_source=manual` (hoặc bỏ trường source để tương thích cũ) và bắt buộc có `rain_24h_mm` hữu hạn, không âm.

## 5. Ý nghĩa và giới hạn dữ liệu

- Biến lấy từ Open-Meteo là `daily.precipitation_sum`, đơn vị **mm**, model thời tiết cố định **ECMWF IFS**. Đây là tổng giáng thủy dự báo (gồm mưa và tuyết quy đổi), không phải xác suất mưa `%`.
- Khoảng ngày là **00:00 ngày chọn đến 00:00 ngày kế tiếp, UTC+7**. Với hôm nay, giá trị mô tả **cả ngày**, bao gồm các giờ chưa xảy ra; không phải chỉ lượng đã mưa từ sáng đến hiện tại hoặc cửa sổ 24 giờ lùi.
- BE cache trong bộ nhớ theo điểm/ngày Việt Nam, tối đa 128 khóa, làm mới theo các khoảng 30 phút. `fetched_at` là thời điểm tải dữ liệu, không phải giờ khởi tạo model thời tiết. BE restart thì cache mất.
- Mưa API là giá trị ô lưới dự báo gần điểm yêu cầu; response ghi cả tọa độ ô lưới và `spatial_aggregation=forecast_grid_cell`. Không tuyên bố đây là trung bình diện tích vùng 3,5 km.
- Model LR giữ nguyên: đã train bằng CMORPH trung bình diện tích vùng 3,5 km. Chất lượng khi thay bằng mưa dự báo chưa được đánh giá; score vẫn là điểm model chưa hiệu chuẩn thành xác suất sự kiện thực tế. Dòng nguồn mưa trên kết quả giúp nhận biết đầu vào này.
- Forecast không được ghi giả thành quan trắc vào bảng `rainfall_records`, không tự tạo cảnh báo và không thay bộ model.

Tham khảo [Open-Meteo Forecast API](https://open-meteo.com/en/docs), [điều kiện phi thương mại](https://open-meteo.com/en/pricing). Nguồn/chu kỳ dự báo là dịch vụ bên ngoài, cần Internet trên máy chạy BE.
