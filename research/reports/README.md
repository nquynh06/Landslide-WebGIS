# Báo cáo thí nghiệm

Lưu kết quả theo dataset/run ID; chưa có kết quả huấn luyện thật. `gis_manifest.json` là kiểm tra GIS hiện có: 619.828 ô đủ 12 biến trong 633.743 ô AOI và fingerprint 15 file.

Code hiện tại xuất `reports/<run>/metrics.json` và `predictions.csv` khi chạy evaluation; bảng validation/model card nằm cạnh model trong `models/<run>/`. Xem [lệnh chạy](../PIPELINE.md). Các sản phẩm có thể bổ sung khi làm nghiên cứu đầy đủ:

- `validation_metrics.csv`: kết quả từng model/fold, số mẫu, tỷ lệ nhãn và seed.
- `test_report.md`: phương án đã khóa, metric test, confusion matrix và giới hạn nhãn/không gian.
- `model_card.md`: mục tiêu nhạy cảm tĩnh, dữ liệu, split, cấu hình, ngưỡng, phạm vi dùng và hạn chế.
- Hình learning curve, PR/ROC, phân bố lỗi, kiểm tra theo khu vực và độ ổn định vị trí nếu đủ dữ liệu.

Phân biệt train/validation/test rõ ràng. Mọi metric cần gắn với dataset và cách chọn đối chứng; không coi AUC cao hoặc đầu ra sigmoid là xác suất sạt lở thực tế đã xác minh.

Ghi chú đọc bài báo tiếp tục ở `../../docs/research/`; không trộn bằng chứng từ bài báo với kết quả thực nghiệm của model trong repo.
