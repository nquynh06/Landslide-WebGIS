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

**Workflow hiện hành ngày 02/12/2026:** [thiết kế](../../docs/ml_training_workflow.md) bỏ model B. Cần schema/config cho A0 (47 thống kê vùng bán kính riêng) và A1 (cùng thống kê + bán kính, 48 feature), quy tắc bán kính đối chứng, chia tập bảo vệ phạm vi GIS, coverage và suy luận nhận bán kính được cung cấp. Khóa cùng dataset/split khi so tác dụng của feature bán kính; chọn bằng validation AP và giữ test độc lập. `default.json` giữ nguyên; CLI vùng `region_experiment.py` dùng GIS/block/seed/split của file này, `--coverage` mặc định 0.9 và bán kính hỗ trợ 500–5000 m. Dataset manifest và model bundle lưu tham số thực tế. Pilot đã chạy A0/A1 với Dummy/LR/RF; xem [lệnh chạy](../PIPELINE.md).
