# Model LR final — r3500_cmorph_v1

Chốt ngày 03/12/2026 theo lựa chọn của người dùng: dùng **Logistic Regression**, bán kính **3.500 m**, **48 biến**. Đây là checkpoint LR đã đánh giá, sao chép nguyên byte từ `research/models/r3500_cmorph_v1/lr.joblib`; không train lại hoặc gộp validation/test vào train.

## Các file trong gói

```text
final/
├── README.md
├── .gitignore
├── config.json                 # Chỉnh Python, GIS, input/output dự đoán
├── predict.cmd                 # Double-click để dự đoán bằng LR final
├── predict.ps1                 # Launcher đọc config, chỉ gọi predict
├── verify.py                   # Kiểm tra checksum và bộ hệ số, không train
├── release.json                # Nguồn checkpoint, phiên bản, ngưỡng, checksum
├── requirements-qgis.txt        # Thư viện ML đã dùng với QGIS Python
├── weights/
│   ├── model.joblib             # StandardScaler + LR + ngưỡng + provenance
│   ├── feature_schema.json      # Thứ tự 48 biến, selected=lr, hợp đồng GIS
│   └── coefficients.csv         # Hệ số LR và mean/scale của từng biến
├── code/
│   ├── region_experiment.py     # Snapshot code prepare/train/predict gốc
│   ├── cmorph_rainfall.py       # Snapshot code ghép mưa gốc
│   ├── configs/default.json     # Cấu hình gốc; đường dẫn GIS chỉnh cho vị trí mới
│   └── src/landslide_research/
│       ├── __init__.py
│       ├── cli.py
│       ├── data.py
│       ├── gis.py
│       ├── model.py
│       ├── regions.py
│       └── schema.py
├── provenance/dataset_manifest.json
├── reports/
│   ├── evaluation.json          # Chỉ số LR đã lưu, không phải lần đánh giá mới
│   ├── test_predictions.csv     # 36 dự đoán LR gốc
│   └── verification.json        # Bằng chứng kiểm tra gói và dự đoán lại
└── input/query_template.csv     # Header mẫu; tự bổ sung hàng rồi lưu query.csv
```

## Trọng số và ngưỡng đã chốt

- Pipeline: `StandardScaler` → `LogisticRegression(C=1, solver=lbfgs, max_iter=2000)`.
- Checkpoint được fit trên **130 mẫu train**; validation **20**, test **36**. Scaler cũng chỉ fit trên train.
- Ngưỡng: **0.28839018936678334**, giữ nguyên kết quả tối đa F1 validation của LR. `score >= threshold` → nhãn 1; thấp hơn → nhãn 0.
- Thứ tự biến lấy từ `weights/feature_schema.json`; 47 biến GIS và `rain_24h_mm`.
- Validation AP **0.635124**, F1 **0.740741**. Test AP **0.870007**, ROC-AUC **0.861111**, precision **0.72**, recall **1.0**, F1 **0.837209**; TP=18, FP=7, TN=11, FN=0.

`coefficients.csv` lưu hệ số ứng với **biến đã chuẩn hóa** và `scaler_mean`, `scaler_scale`. Tính `z_j = (x_j - mean_j) / scale_j`, sau đó `logit = intercept_standardized + sum(coefficient_standardized_j * z_j)`, `score = 1 / (1 + exp(-logit))`. Intercept nằm trong `release.json`. Không nhân hệ số chuẩn hóa trực tiếp với giá trị GIS thô; cách dùng chính thức là load cả pipeline trong `model.joblib`.

Pipeline thí nghiệm ban đầu chọn RF bằng AP validation; **LR final là lựa chọn thủ công của người dùng sau khi đã xem kết quả**. Vì vậy test hiện tại là kết quả holdout lịch sử đã được quan sát, không phải một tập đánh giá cuối mới hoàn toàn độc lập với quyết định chọn LR. Không sửa model gốc, các báo cáo cũ hoặc `configs/workflow.json` của research.

## Dự đoán bằng tọa độ và mưa

1. Sao chép `input/query_template.csv` thành `input/query.csv`, thêm ít nhất một hàng với `record_id` duy nhất, kinh độ/vĩ độ WGS84 và `rain_24h_mm` tính bằng mm. Mưa phải hữu hạn và không âm.
2. Chỉnh **`config.json`**. Mọi đường dẫn tương đối tính từ **`research/final/`**. Mặc định dùng GIS hiện tại trong thư mục môn học. Đổi `output` sang tên mới nếu file đã tồn tại.
3. Double-click **`predict.cmd`**. Kết quả mặc định là `output/predictions.csv`, có `score`, `predicted_label` và `prediction_status`.

Launcher chỉ gọi `predict` bằng `weights/model.joblib`. Code tự lấy 47 biến GIS trong hình tròn 3.500 m rồi ghép mưa đầu vào; kiểm tra fingerprint GIS, phiên bản sklearn và độ phủ theo hợp đồng đã train. Điểm ngoài vùng/thiếu GIS/mưa không hợp lệ không được gán nhãn như một mẫu hợp lệ. Chưa tích hợp API mưa dự báo; chất lượng khi thay mưa quan trắc CMORPH bằng mưa dự báo chưa được đánh giá.

`rain_24h_mm` khi train là tổng mưa ngày UTC+7; với mẫu có khoảng ngày bất định, pipeline dùng trung bình các tổng mưa ngày trong khoảng đó. Nhãn 0 là đối chứng không gian (pseudo-absence). Điểm đầu ra chưa được hiệu chuẩn thành xác suất sạt lở thực tế.

## Môi trường và kiểm tra gói

Dùng QGIS Python **3.12.15**, scikit-learn **1.9.1**, joblib **1.6.0**; các phiên bản khác ghi trong `release.json`. Thư viện ML hiện có được dùng từ `research/.deps/`; nếu chuyển gói sang máy khác, cần QGIS/GDAL và cài các gói trong `requirements-qgis.txt` vào `final/.deps/` bằng QGIS Python. Raster GIS, dataset và cache CMORPH không sao chép vào gói; nguồn và checksum nằm trong provenance.

Chạy từ thư mục `research/final/` nếu muốn tự kiểm tra:

```powershell
& 'C:/Program Files/QGIS 4.2.3/bin/python-qgis.bat' -B verify.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\predict.ps1 -Check
```

`verify.py` kiểm tra checkpoint, thứ tự biến, scaler, hệ số và checksum các file đóng băng. `-Check` chỉ in lệnh dự đoán, không xử lý dữ liệu. `config.json` và input/output sử dụng được phép chỉnh, không đưa vào checksum đóng băng.

Kiểm tra lúc đóng gói: hệ số CSV tái tạo đúng điểm của cả 186 hàng dataset; code final trích GIS lại từ tọa độ cho cả 36 hàng test và khớp điểm LR gốc đến sai số số thực (lớn nhất khoảng `7.83e-15`), không đổi nhãn. Chi tiết trong `reports/verification.json`.

`code/` là bản lưu code đang có tại thời điểm đóng gói, không khẳng định là snapshot đúng từng byte tại thời điểm train lịch sử. Riêng bước predict đọc CSV bằng `float_precision='round_trip'` để tránh làm tròn tọa độ khiến các ô đúng rìa hình tròn thay đổi. Cấu hình GIS cũng chỉnh đường dẫn tương đối cho vị trí mới. Phần train trong `region_experiment.py` vẫn chứa các model đối chiếu và quy tắc chọn AP validation gốc; chạy lại train là một thí nghiệm mới, không tự cập nhật LR final. `release.json` ghi checksum source và artifact để truy vết.
