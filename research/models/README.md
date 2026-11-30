# Model và bộ tiền xử lý

Lưu artifact huấn luyện theo phiên bản/run ID. Hiện chưa có model đã học.

Mỗi lệnh `train --output models/<run_id>` tạo:

- `model.joblib`: model được chọn, bộ điền thiếu/scale, one-hot, ngưỡng và metadata trong cùng bundle.
- `candidates/*.joblib`: năm ứng viên Dummy/LR/RF/GBDT/MLP.
- `feature_schema.json`: thứ tự 37 thành phần ban đầu, danh mục mã và mã đã xuất hiện trong train.
- `validation.json`: kết quả/chọn model bằng valid, coverage và epoch MLP.
- `configuration.json`, `MODEL_CARD.md`: tham số thực tế và giới hạn. Phiên bản dependency, checksum dữ liệu và GIS nằm trong bundle/schema.

Backend phải nạp cả bundle, không chỉ model. Lớp chưa được học, ngoài AOI hoặc thiếu dữ liệu ngoài quy tắc phải có trạng thái riêng, không tự trả điểm nguy cơ 0.

Các artifact trong thư mục này được ignore khỏi Git theo `.gitignore` cục bộ; README vẫn được theo dõi. Khi có model cần bàn giao qua kho artifact/thư mục dữ liệu riêng và lưu thông tin phiên bản trong báo cáo.
