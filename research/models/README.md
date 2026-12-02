# Model và bộ tiền xử lý

Lưu artifact huấn luyện theo phiên bản/run ID. Đã có pilot vùng `region_radius_v1/`: `model.joblib` là A1 Logistic Regression (48 feature), được chọn bằng validation AP trước khi chấm test. `validation.json`, `test.json`, `test_predictions.csv`, `feature_schema.json` và các bundle A0/A1/kiểm tra bán kính nằm trong cùng thư mục. Suy luận bằng `region_experiment.py predict` với tọa độ và bán kính được cung cấp; chưa tích hợp backend/WebGIS. [Lệnh chạy](../PIPELINE.md) và [kết quả/giới hạn](../../docs/ml_training_workflow.md#10-pilot-đã-chạy-ngày-02122026).

Với **CLI tại điểm cũ**, mỗi lệnh `train --output models/<run_id>` tạo:

- `model.joblib`: model được chọn, bộ điền thiếu/scale, one-hot, ngưỡng và metadata trong cùng bundle.
- `candidates/*.joblib`: năm ứng viên Dummy/LR/RF/GBDT/MLP.
- `feature_schema.json`: thứ tự 37 thành phần ban đầu, danh mục mã và mã đã xuất hiện trong train.
- `validation.json`: kết quả/chọn model bằng valid, coverage và epoch MLP.
- `configuration.json`, `MODEL_CARD.md`: tham số thực tế và giới hạn. Phiên bản dependency, checksum dữ liệu và GIS nằm trong bundle/schema.

Backend phải nạp cả bundle, không chỉ model. Lớp chưa được học, ngoài AOI hoặc thiếu dữ liệu ngoài quy tắc phải có trạng thái riêng, không tự trả điểm nguy cơ 0.

Các artifact trong thư mục này được ignore khỏi Git theo `.gitignore` cục bộ; README vẫn được theo dõi. Khi có model cần bàn giao qua kho artifact/thư mục dữ liệu riêng và lưu thông tin phiên bản trong báo cáo.
