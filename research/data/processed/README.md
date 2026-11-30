# Dataset dùng cho huấn luyện và đánh giá

Lưu các phiên bản dữ liệu đã qua rà soát từ `../interim/`, mẫu đối chứng, thuộc tính GIS và cách chia tập cố định.

Code hiện tại xuất các bảng CSV feature, positive split, dataset cùng sidecar `.gis.json`, `.regions.json`, `.summary.json`. Chưa tạo dataset thật vì chưa có điểm dương đã định vị. Các định dạng có thể bổ sung ở bước nghiên cứu đầy đủ:

- `samples.gpkg`: vị trí mẫu dương/đối chứng và nguồn nhãn.
- `features.parquet`: metadata mẫu, 12 thuộc tính GIS và cờ chất lượng.
- `split_manifest.csv`: `sample_id`, `cell_id`, nhóm sự kiện/không gian và train/valid/test.
- `feature_schema.json`: tên/thứ tự/đơn vị feature, mã danh mục và quy tắc thiếu dữ liệu.

Nên đặt mỗi dataset trong thư mục phiên bản riêng. Giữ checksum và nguồn đầu vào, không thay một dataset đã dùng huấn luyện mà không đổi phiên bản.

Nhãn 0 phải phân biệt đối chứng được xác minh với âm giả định. Các ô/bản ghi cùng nhóm được bảo vệ không xuất hiện ở nhiều tập. Giá trị số được scale và giá trị thiếu được điền bằng pipeline chỉ fit trên train; không chuẩn hóa toàn bộ dataset trước khi split.

Đầu vào số/danh mục ban đầu gồm 10 biến số + 20 cột loại đá + 7 cột lớp phủ sau one-hot = 37 thành phần, chưa tính cờ bổ sung. Tệp GeoPackage bị ignore bởi quy tắc GIS hiện có của repo; không coi Git đã chứa đủ dữ liệu nếu chỉ commit bảng manifest.

Hiện thư mục chưa có dataset training hoặc split đã tạo.
