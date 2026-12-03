# Cấu hình thí nghiệm

Lưu cấu hình có thể theo dõi phiên bản: đường dẫn dữ liệu, tập feature, quy tắc lấy mẫu/chia tập, seed, model và phạm vi tuning.

## File bạn dùng để đổi đường dẫn

Mở **[workflow.json](workflow.json)**, sửa đường dẫn rồi nhấp đúp **[../workflow.cmd](../workflow.cmd)**. Menu chạy riêng từng bước, không tự process/ghép mưa/train liên tiếp.

- `runtime`: QGIS Python; `LANDSLIDE_QGIS_PYTHON` được ưu tiên nếu đang đặt.
- `gis`: thư mục raster và AOI.
- `prepare`: nguồn inventory/loại đối chứng, bán kính, coverage và dataset output.
- `rainfall`: bản đã review ngày, cache và output có mưa.
- `train`: dataset đầu vào, thư mục model và báo cáo.
- `predict`: CSV truy vấn, model và CSV kết quả.

Đường dẫn tương đối trong file này **tính từ `research/`**, kể cả file JSON nằm trong `configs/`. Dùng dấu `/` hoặc đường dẫn tuyệt đối như `D:/data/inventory.csv`. Output mới không được trùng artifact đã tồn tại. Các input/output theo bước độc lập; muốn dùng kết quả bước trước thì sửa đường dẫn input của bước sau. Chi tiết và ví dụ: [PIPELINE.md, phần 0](../PIPELINE.md#0-chạy-bằng-một-file-config-và-menu).

## Cấu hình GIS/chia tập và CLI cũ

Những thông tin cần lưu khi triển khai:

- Dataset/run ID, phiên bản inventory và nguồn raster; đường dẫn GIS cấu hình được.
- Quy tắc đủ dùng của vị trí, AOI, NoData và nhãn đối chứng.
- Nhóm không gian/sự kiện, block/buffer và seed; giữ test cuối độc lập.
- Danh mục/thứ tự one-hot và cách xử lý lớp chưa được học.
- Tham số model, tiêu chí validation, cách chọn ngưỡng và điểm dừng.

Không ghi khóa truy cập hoặc bí mật vào cấu hình được commit. Không thay cấu hình test sau khi xem kết quả để chọn phương án tốt hơn.

Đã có `default.json` để chạy pipeline. `gis_dir` tính từ vị trí file config; `block_size_m`, `split_fractions`, `controls` là quy tắc dữ liệu; `training` là tham số model. Block 20 km/buffer 500 m là lựa chọn khởi đầu, chưa được xác nhận phù hợp nghiên cứu. Có thể đổi riêng `training` trên cùng dataset; thay quy tắc dữ liệu phải tạo phiên bản dataset mới. Xem [hướng dẫn](../PIPELINE.md).

**Pipeline hiện hành:** hỗ trợ 47 biến GIS hoặc 48 biến GIS + mưa theo schema. Khi dùng menu, `prepare.radius_m` trong `workflow.json` đặt bán kính; khi gọi trực tiếp `region_experiment.py prepare` có thể dùng `--radius-m`, mặc định dự phòng `ANALYSIS_RADIUS_M=3500`. Phạm vi 500–5000 m; prepare lọc `0 < uncertainty_m < radius` rồi lấy cùng bán kính cho mọi mẫu. `default.json` vẫn cung cấp block/seed/split và đường dẫn dự phòng khi CLI không truyền `--gis-dir`/`--aoi`; menu truyền hai đường dẫn này từ workflow config. Train đọc bán kính từ manifest, predict đọc từ bundle. Model/dataset/reports dùng phiên bản mới, không ghi đè artifact lịch sử.
