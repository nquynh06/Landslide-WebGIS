# Cấu hình thí nghiệm

Lưu cấu hình có thể theo dõi phiên bản: đường dẫn dữ liệu, tập feature, quy tắc lấy mẫu/chia tập, seed, model và phạm vi tuning.

Những thông tin cần lưu khi triển khai:

- Dataset/run ID, phiên bản inventory và nguồn raster; đường dẫn GIS cấu hình được.
- Quy tắc đủ dùng của vị trí, AOI, NoData và nhãn đối chứng.
- Nhóm không gian/sự kiện, block/buffer và seed; giữ test cuối độc lập.
- Danh mục/thứ tự one-hot và cách xử lý lớp chưa được học.
- Tham số model, tiêu chí validation, cách chọn ngưỡng và điểm dừng.

Không ghi khóa truy cập hoặc bí mật vào cấu hình được commit. Không thay cấu hình test sau khi xem kết quả để chọn phương án tốt hơn.

Đã có `default.json` để chạy pipeline. `gis_dir` tính từ vị trí file config; `block_size_m`, `split_fractions`, `controls` là quy tắc dữ liệu; `training` là tham số model. Block 20 km/buffer 500 m là lựa chọn khởi đầu, chưa được xác nhận phù hợp nghiên cứu. Có thể đổi riêng `training` trên cùng dataset; thay quy tắc dữ liệu phải tạo phiên bản dataset mới. Xem [hướng dẫn](../PIPELINE.md).
