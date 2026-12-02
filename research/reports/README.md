# Báo cáo thí nghiệm

Lưu kết quả theo dataset/run ID. Pilot fixed 5 km lịch sử có metric tại `../models/fixed5km_v1/`, kiểm tra suy luận/guard bán kính trong `fixed5km_v1/`. Test gồm 32 hàng với đối chứng giả định; đây là pilot trên phân vùng đã dùng trước, không phải kiểm định ngoài mới. Artifact `region_radius_v1` giữ lịch sử thí nghiệm bán kính riêng. Xem [workflow](../../docs/ml_training_workflow.md). `gis_manifest.json` kiểm tra 619.828 ô đủ 12 biến trong 633.743 ô AOI và fingerprint 15 file.

Code hiện tại xuất `reports/<run>/metrics.json` và `predictions.csv` khi chạy evaluation; bảng validation/model card nằm cạnh model trong `models/<run>/`. Xem [lệnh chạy](../PIPELINE.md). Các sản phẩm có thể bổ sung khi làm nghiên cứu đầy đủ:

- `validation_metrics.csv`: kết quả từng model/fold, số mẫu, tỷ lệ nhãn và seed.
- `test_report.md`: phương án đã khóa, metric test, confusion matrix và giới hạn nhãn/không gian.
- `model_card.md`: mục tiêu nhạy cảm tĩnh, dữ liệu, split, cấu hình, ngưỡng, phạm vi dùng và hạn chế.
- Hình learning curve, PR/ROC, phân bố lỗi, kiểm tra theo khu vực và độ ổn định vị trí nếu đủ dữ liệu.

Phân biệt train/validation/test rõ ràng. Mọi metric cần gắn với dataset và cách chọn đối chứng; không coi AUC cao hoặc đầu ra sigmoid là xác suất sạt lở thực tế đã xác minh.

Ghi chú đọc bài báo tiếp tục ở `../../docs/research/`; không trộn bằng chứng từ bài báo với kết quả thực nghiệm của model trong repo.

Với CLI v2, `region_experiment.py train --dataset ... --output models/<RunId> --reports reports/<RunId>` lưu `validation.json`, `test.json`, `test_predictions.csv` vào reports, không để cùng bundle. Các file metric trong thư mục models v1 vẫn giữ nguyên làm lịch sử. [Hướng dẫn](../PIPELINE.md).
