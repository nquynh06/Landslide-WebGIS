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

`regions.py` triển khai riêng thống kê vùng bán kính nguồn (47 feature), cấp vùng theo split, đối chứng tránh 503 nguồn đã biết và kiểm toán footprint không chung ô. Entry point `research/region_experiment.py` cung cấp prepare/train/predict vùng, so A0/A1 trên cùng dataset và nhận bán kính được cung cấp khi suy luận. Schema vùng không thay hợp đồng 37 chiều của CLI tại điểm. Chưa có model B hoặc tích hợp backend/WebGIS.
