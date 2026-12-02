# Mã xử lý và huấn luyện

Nơi triển khai pipeline offline theo [workflow đã thống nhất](../../docs/ml_training_workflow.md).

Package `landslide_research/` đã triển khai:

1. Đọc/chuẩn hóa inventory và kiểm tra kết quả định vị.
2. Tạo nhóm, chia không gian và lấy mẫu đối chứng.
3. Trích thuộc tính từ GIS theo cùng một quy tắc cho training và backend.
4. Fit preprocessing trên train, train/tune các model và đánh giá test đã khóa.
5. Lưu bundle suy luận gồm model, preprocessing, schema và metadata.

Đọc đầu vào từ `../data/`, cấu hình từ `../configs/`, ghi model vào `../models/` và báo cáo vào `../reports/`. Không sửa dữ liệu trong `data/raw/`, không cần mở QGIS cho mỗi lần chạy.

`schema.py` định nghĩa feature/one-hot; `gis.py` đọc raster/vector; `data.py` chia vùng/lấy đối chứng; `model.py` train/evaluate/predict; `cli.py` nối các bước. Chạy qua `research/run.ps1`; xem [lệnh và giới hạn](../PIPELINE.md). Test nằm ở `research/tests/`, không cần database backend.

`regions.py` có các hàm tổng hợp vùng và kiểm toán footprint. Entry point `research/region_experiment.py` dùng một `ANALYSIS_RADIUS_M` cho lọc nguồn nghiêm ngặt (`uncertainty_m < radius`) và bán kính lấy GIS, giữ 47 feature. `select_inventory()` trả cả bản được chọn lẫn lý do loại, không sửa input. Train/predict dùng bán kính lưu trong manifest/bundle; CLI mới schema v2 không dùng các artifact v1. Test lọc nguồn trong `tests/test_region_preparation.py` giả lập GIS/fit, không process hay train inventory thật. Xem [PIPELINE.md](../PIPELINE.md) về output data/models/reports riêng.
