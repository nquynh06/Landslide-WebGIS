# Phương pháp GIS và Rubric - bản nháp ngày 30/11/2026

## Phạm vi đã thực hiện

Theo yêu cầu sử dụng toàn bộ dữ liệu hiện có, đã phân tích đủ 12 raster và 3 vector trong `QGIS/ie402`, đồng thời ghi nhận bộ 374 địa điểm sạt lở, TIFF mưa và project `QGIS/tesst2.qgz` hiện tại. Các đường dẫn này tương đối từ thư mục môn học, phía trên repo.

Kết quả và căn cứ: [Rubric nháp](rubric_and_weights.md), [nguồn địa hình/khoảng cách/mưa](research/2026-11-30-rubric-primary-sources.md), [nguồn đất/địa chất/lớp phủ](research/2026-11-30-soil-geology-landcover-sources.md). Đây là phân tích và bản nháp phương pháp; chưa tạo raster điểm hoặc LSI chính thức.

## Quy trình đã chạy

1. Đọc metadata, geotransform, NoData và pixel đầu vào bằng GDAL/OGR. Không ghi lại raster/vector hoặc project QGIS.
2. Dùng DEM `dem_4provinces_utm48_250m.tif` làm lưới tham chiếu EPSG:32648, 1233 × 1004; geotransform `(202053.5372, 250, 0, 2526140.8162, 0, -250)`.
3. Chuyển hình học ranh giới sang CRS tham chiếu trong bộ nhớ, raster hóa theo tâm pixel, không dùng all-touched. Mask có 633.743 ô; chưa loại mặt nước. Mỗi ô có diện tích 0,0625 km².
4. Loại NoData theo từng band trước thống kê: WorldCover là 0, 11 raster còn lại là -9999. Tính min/trung vị/max, số pixel theo mã và thống kê riêng từng tỉnh; không coi vùng thiếu là điểm thấp.
5. Tính 30 khoảng phân vị mô tả của sáu biến đất, gồm p0/p20/p40/p60/p80/p100; lớp cuối bao gồm giá trị cực đại. Các phân vị không phải thang điểm nguy cơ. Giữ nguyên giá trị lưu, chỉ trình bày phép đổi đơn vị SoilGrids có điều kiện.
6. Tính Pearson mô tả của 10 biến liên tục trên 619.828 ô cùng hợp lệ; không tính tương quan số học từ ID GLiM/WorldCover và không dùng kết quả này như kiểm định nhân quả/độc lập.
7. Đếm pixel trong 25 lớp địa hình/khoảng cách ứng viên, kiểm tra tính bao phủ và ngưỡng nửa kín. Tách mốc tham khảo tài liệu, cách điều chỉnh dự án và điểm kịch bản; chưa dùng chúng làm raster điểm chính thức.

## Tái lập

Chạy từ thư mục môn học bằng môi trường Python của QGIS:

```text
python-qgis.bat Landslide-WebGIS/qgis/processing/analyze_rubric_inputs.py
```

Kết quả: `outputs/20261130-landslide-rubric/input_analysis.json`, `province_statistics.csv`, `soil_descriptive_quantiles.csv`. Môi trường đã chạy: GDAL 3.13.3, Python 3.12.15, NumPy 2.4.6. Checksum đầu vào được lưu trong JSON.

Thư mục đầu ra còn chứa `draft_rules.json`, `all_data_roles.csv`, `draft_rubric_classes.csv`, workbook 12 sheet và báo cáo PDF. Các script trong `_build` tái lập bảng lớp và sản phẩm từ kết quả phân tích; đây là dữ liệu khảo sát cố định, không tự cập nhật khi sửa khoảng lớp trong Excel. Muốn đổi ngưỡng phải sửa cấu hình, chạy lại bước đếm và dựng sản phẩm.

## Nguyên tắc cho bước tiếp theo

- Giữ project QGIS hiện tại. Chỉ cập nhật đường dẫn lớp nếu cần, không yêu cầu tạo project khác hoặc xử lý lại toàn bộ dữ liệu đã bàn giao.
- Giữ đủ sáu thuộc tính đất; clay/sand/silt nằm trong cùng khối texture, cùng SOC/BDOD/CFVO dùng một ngân sách trọng số nhóm đất. Không cộng sáu trọng số đầy đủ như sáu nguồn bằng chứng độc lập.
- Ranh giới dùng cho phạm vi/tổng hợp, vector GLiM dùng tra mã, bộ địa điểm dùng chuẩn bị đối chiếu; không chấm điểm các tệp hỗ trợ thêm lần nữa.
- Chỉ Reclassify sau khi hoàn thiện căn cứ điểm và trọng số. Raster điểm phải giữ lưới tham chiếu và mask đã thống nhất; điểm nguyên dùng Int16, NoData -9999, không dùng Byte với NoData âm.
- Tách bản đồ nhạy cảm nền và mưa kích hoạt theo thời gian, theo README. TIFF mưa hiện có toàn 0 mm/h tại một thời điểm chưa đủ để đặt ngưỡng; không xem dữ liệu thiếu là mưa bằng 0.
