# Model và bộ tiền xử lý

Lưu artifact theo phiên bản/run ID. Model lịch sử `fixed5km_v1/model.joblib` là Random Forest với 47 feature GIS trong vùng cố định 5000 m, được chọn bằng validation AP trước khi chấm test. Có `validation.json`, `test.json`, `test_predictions.csv`, `feature_schema.json` và các bundle Dummy/LR/RF. Suy luận bằng `region_experiment.py predict`, chỉ cần tọa độ; tự áp dụng 5 km. Bundle `regional-radius-v1` cũ bị từ chối, không dùng lại model 48 chiều. Artifact `region_radius_v1/` giữ làm lịch sử. Chưa tích hợp WebGIS; [lệnh chạy](../PIPELINE.md) và [giới hạn pilot](../../docs/ml_training_workflow.md).

Với **CLI tại điểm cũ**, mỗi lệnh `train --output models/<run_id>` tạo:

- `model.joblib`: model được chọn, bộ điền thiếu/scale, one-hot, ngưỡng và metadata trong cùng bundle.
- `candidates/*.joblib`: năm ứng viên Dummy/LR/RF/GBDT/MLP.
- `feature_schema.json`: thứ tự 37 thành phần ban đầu, danh mục mã và mã đã xuất hiện trong train.
- `validation.json`: kết quả/chọn model bằng valid, coverage và epoch MLP.
- `configuration.json`, `MODEL_CARD.md`: tham số thực tế và giới hạn. Phiên bản dependency, checksum dữ liệu và GIS nằm trong bundle/schema.

Backend phải nạp cả bundle, không chỉ model. Lớp chưa được học, ngoài AOI hoặc thiếu dữ liệu ngoài quy tắc phải có trạng thái riêng, không tự trả điểm nguy cơ 0.

Các artifact trong thư mục này được ignore khỏi Git theo `.gitignore` cục bộ; README vẫn được theo dõi. Khi có model cần bàn giao qua kho artifact/thư mục dữ liệu riêng và lưu thông tin phiên bản trong báo cáo.

## Bundle mới theo schema v2

Khi bạn tự chạy train, `--output models/<RunId>` chỉ lưu model/schema; `--reports reports/<RunId>` lưu validation/test/predictions riêng. CLI mới dùng `regional-fixed-radius-v2`, đọc bán kính từ dataset/bundle và từ chối các model v1 đang có. Chưa tạo model v2 trong lần sửa code; xem [PIPELINE.md](../PIPELINE.md) để tự chạy.
