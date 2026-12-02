# Hướng dẫn chạy pipeline

**Cập nhật mục tiêu ngày 02/12/2026:** [workflow hiện hành](../docs/ml_training_workflow.md) bỏ model B, giữ classifier A theo bán kính nguồn riêng của từng điểm. [Inventory sạch](data/interim/inventory_5km_cleaned.csv) có **423 hàng**. Dataset sinh mới đặt `analysis_radius_m = uncertainty_m` cho mẫu dương; cột 5000 kế thừa trong CSV sạch không được dùng ép tất cả về 5 km.

Ứng viên A1 có **48 feature**: 47 thống kê GIS trong vùng riêng và bán kính vùng. So với A0 dùng cùng 47 thống kê nhưng không có cột bán kính, trên cùng mẫu/split/model và validation AP; thêm kiểm tra phụ chỉ dùng bán kính. Đối chứng có bán kính gán theo phân bố dương train. Chỉ kết luận cải thiện sau thí nghiệm. Khi suy luận, cung cấp tọa độ **và bán kính**; không có model dự đoán bán kính.

## CLI vùng đã triển khai và chạy pilot

`region_experiment.py` là CLI riêng cho feature vùng 47/48 chiều. Đã chạy pilot với 260 vùng báo cáo và 260 đối chứng; A1 Logistic Regression được chọn bằng validation AP. [Kết quả và giới hạn](../docs/ml_training_workflow.md#10-pilot-đã-chạy-ngày-02122026) ghi rõ cải thiện nhẹ, test 46 hàng và đối chứng chưa xác nhận âm thật.

Mở PowerShell trong `research/`. Chọn thư mục đầu ra **mới**; các thư mục `region_radius_v1` đã có, không ghi đè:

```powershell
$RegionalPython = 'C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat'
& $RegionalPython region_experiment.py prepare --output data/processed/region_radius_v2
& $RegionalPython region_experiment.py train --dataset data/processed/region_radius_v2 --output models/region_radius_v2
& $RegionalPython region_experiment.py predict --input data/interim/query_regions.csv --model models/region_radius_v1/model.joblib --output reports/query_regions.csv
```

CSV suy luận cần `record_id,longitude,latitude,analysis_radius_m`. Bán kính được cung cấp trong 500–5000 m. Không tự suy ra bán kính và không dùng cột 5000 kế thừa thay cho bán kính nguồn. Trả `score`, `predicted_label`, `prediction_status`, thống kê vùng và coverage; điểm không hợp lệ để trống. Chỉ nạp joblib do mình tạo/tin cậy; phiên bản sklearn và fingerprint GIS phải khớp bundle.

Prepare đọc mặc định inventory sạch và bảng làm việc đầy đủ 503 hàng ngoài repo để loại đối chứng. Có thể chỉ định `--input`, `--known-inventory`, `--coverage` (mặc định 0.9). Bảng nguồn này phải đi kèm khi tái tạo ở máy khác. Script dùng block/seed/split/GIS của `configs/default.json`, bảo vệ footprint thực tế, giữ mỗi lớp 1:1 trong từng tập; lưu dataset, các mẫu loại, manifest và checksum. Model selection chỉ dùng validation; test chấm sau khi ghi quyết định chọn. Pilot mới có Dummy/LR/RF, chưa chạy GBDT/MLP hoặc tích hợp backend/WebGIS.

**Phần từ Môi trường trở xuống mô tả CLI tại điểm cũ** qua `run.ps1`, schema 37 chiều và kiểm tra `point_supported`/`initiation`; không thay thế các lệnh vùng ở trên. Không tự bật cờ duyệt tại điểm. Những đoạn 374 hàng/tọa độ trống là lịch sử, không phải nội dung CSV hiện tại.

## Môi trường

Mở PowerShell trong **`research/`**. Máy hiện tại đã cài; máy khác chạy `setup` một lần:

```powershell
.\run.ps1 setup
.\run.ps1 test -q
.\run.ps1 --help
```

Wrapper dùng Python của QGIS 4.2.3 để có GDAL, numpy, scipy và pandas. Các thư viện ML được khóa phiên bản trong `requirements-qgis.txt`, cài riêng vào `.deps/`, không đổi môi trường backend. Nếu QGIS ở chỗ khác, đặt `$env:LANDSLIDE_QGIS_PYTHON = '...\bin\python-qgis.bat'`. Python hệ thống hiện chưa có GDAL. Lệnh nền tương đương: `& 'C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat' run.py ...`.

`run.ps1` tính đường dẫn lệnh từ `research/`; `gis_dir` tính từ file config. Có thể dùng `run.ps1 --config configs/my_config.json <lệnh> ...`. Mọi lệnh từ chối ghi đè đầu ra đã có; dùng tên phiên bản mới.

## 1. Bổ sung và duyệt tọa độ

**Cập nhật raw ngày 30/11/2026:** đã có [bộ mở rộng 503 hàng](data/raw/README.md), gồm374 gốc +129 bổ sung. Bảng interim374 dưới đây vẫn giữ nguyên. Khi bắt đầu định vị bản mở rộng, chỉ định `--input data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.json` và một đường dẫn `--output` mới; pipeline chưa tự đổi mặc định sang bộ mới. Các hàng mới cũng cần duyệt nguồn/quá trình/vị trí, chưa đủ dùng cho model.

Đã có `data/interim/inventory_coordinate_template.csv`: đủ **374 bản ghi**, giữ mô tả và nguồn, tọa độ trống, trạng thái chưa xác minh. Tạo một bản mới bằng:

```powershell
.\run.ps1 prepare-inventory --output data/interim/inventory_v2.csv
```

Làm việc trên bản sao, giữ nguyên `raw/`. Các trường cần duyệt:

| Cột | Cách điền |
|---|---|
| `record_id` | Mã ổn định, duy nhất |
| `longitude`, `latitude` | Kinh độ/vĩ độ EPSG:4326, số thập phân |
| `location_quality` | Baseline đầu nhận `point_supported`; giữ gần đúng/chưa định vị riêng |
| `uncertainty_m` | Sai số vị trí có căn cứ, mét; không tự điền 0 |
| `site_id`, `event_id` | Cùng địa điểm/sự kiện phải dùng chung mã; phải rà soát trước khi cấp mã cho sự kiện độc lập |
| `process_type`, `location_role` | Baseline nhận `landslide`, `initiation`; không tự coi tọa độ thiệt hại là nơi khởi phát |
| `eligible_for_primary_model` | `true` sau khi kiểm tra bằng chứng, sai số và biến thiên raster trong vùng sai số |
| `label`, `label_source` | Điểm đã xác minh có nhãn 1; cập nhật căn cứ nhãn, giữ nguồn và `review_notes` |

Không tự lấy tâm xã. Nhiều báo cáo trong một ô 250 m phải gộp thành một mẫu; code báo lỗi nếu trùng ô. Xuất riêng điểm đủ dùng thành `data/interim/positives_reviewed.csv`. Pipeline không tự geocode/xác minh nguồn hoặc gộp sự kiện thay người nghiên cứu.

## 2. Lấy thuộc tính GIS

```powershell
.\run.ps1 inspect-gis --output reports/gis_v2.json
.\run.ps1 extract --input data/interim/positives_reviewed.csv --output data/processed/positive_features_v1.csv
```

Đầu ra giữ metadata và thêm **12 feature**, `x/y` theo mét, `cell_id`, `block_id`, `gis_status`. Đọc ô chứa tọa độ, không nội suy mã đá/lớp phủ. Hai khoảng cách dùng raster `_corrected`. Số 0 hợp lệ được giữ, NoData thành thiếu. Ngoài raster/AOI, tọa độ lỗi và dữ liệu thiếu có trạng thái riêng. CRS/kích thước/geotransform của 12 raster phải khớp.

Ba vector được dùng đúng vai trò: AOI xác định vùng, `district.geojson` thêm `gis_province/gis_district`, GLiM GPKG tra `gis_lithology_name` và kiểm tra bảng mã. Metadata không trở thành feature nguy cơ bổ sung. Lưu SHA256 của **15 file**; không sửa project QGIS hoặc nguồn.

Sáu biến đất giữ **giá trị đang lưu trong raster** vì band chưa khai báo đầy đủ đơn vị. Không tự đổi đơn vị hoặc ép clay+sand+silt=100%. Nếu xác minh rồi đổi thang, cần phiên bản schema/dataset/model mới. Chưa dùng mưa.

## 3. Chia vùng rồi lấy mẫu đối chứng

```powershell
.\run.ps1 split --input data/processed/positive_features_v1.csv --output data/processed/positive_split_v1.csv
.\run.ps1 sample-controls --input data/processed/positive_split_v1.csv --regions data/processed/positive_split_v1.csv.regions.json --output data/processed/dataset_v1.csv
```

Gộp block liên quan qua site/event, giữ nguyên nhóm trong một tập. Nhãn không tham gia phân vùng. Các block AOI chưa có điểm dương cũng được phân tập trước khi lấy đối chứng. Không đủ ba nhóm độc lập: báo lỗi, không chia ngẫu nhiên hàng thay thế.

Đối chứng lấy đều theo ô đủ 12 biến trong **từng vùng đã khóa**, không lọc dốc thấp/rubric. Nhãn 0 có `label_source=pseudo_absence_uniform_cell`. Loại ô dương và khoảng cách `buffer_m + uncertainty_m` quanh mọi điểm dương đầu vào. Sự kiện chưa biết/chưa định vị vẫn có thể nằm trong đối chứng; nhãn 0 không đồng nghĩa an toàn chắc chắn. Các lớp phủ, kể cả nước, được giữ nếu đủ dữ liệu; đổi phạm vi phải áp dụng cùng quy tắc cho cả hai nhãn.

Config mặc định: block **20 km**, tỉ lệ nhóm **60/20/20**, âm:dương **1:1**, buffer cộng thêm **500 m**, seed 42. Đây là tham số **khởi đầu khảo sát**, chưa xác nhận phù hợp vùng này. Cần rà soát trên development trước khi khóa nghiên cứu; không chọn bằng điểm test. Chưa có khoảng đệm tự động tách các tập; hai block khác nhau có thể sát nhau. `.summary.json` báo mẫu/nhãn/tỉnh/block và khoảng cách gần nhất giữa các tập. Tỉ lệ số hàng có thể khác tỉ lệ nhóm.

Giữ CSV cùng `.gis.json`, `.regions.json`, `.summary.json` theo phiên bản. CSV có checksum; sửa sau khi lấy mẫu sẽ bị chặn lúc train.

## 4. Train và chọn model bằng valid

```powershell
.\run.ps1 train --input data/processed/dataset_v1.csv --output models/run_v1
```

So sánh cùng dữ liệu: **Dummy, LR, RF, Gradient Boosting, MLP (32,16)**. Median/chuẩn hóa chỉ fit train. One-hot cố định 20 mã đá + 7 mã lớp phủ; cùng 10 biến số thành **37 thành phần**. Không BERT, SMOTE hoặc nhãn rubric.

MLP dừng bằng valid bên ngoài; GBDT tắt chia valid ngẫu nhiên nội bộ. Chọn model bằng **valid average precision**, chọn ngưỡng theo **valid F1**; hòa giữ ứng viên đơn giản xuất hiện trước. Average precision tổng hợp đường precision–recall, không phải diện tích hình thang; phụ thuộc tỉ lệ đối chứng. Test không tham gia fit/chọn model/ngưỡng, chỉ lưu checksum để khóa. Không fit lại trên valid/test. Bản đầu chưa có grid search hoặc spatial cross-validation tự động.

| Đầu ra trong `models/run_v1/` | Ý nghĩa |
|---|---|
| `model.joblib` | Model chọn + tiền xử lý + ngưỡng + quy tắc suy luận |
| `candidates/*.joblib` | Cả năm ứng viên |
| `validation.json` | Bảng so sánh, coverage valid, epoch MLP |
| `feature_schema.json` | Thứ tự 37 thành phần, danh mục train, quy tắc thiếu, provenance và phiên bản |
| `configuration.json` | Tham số thực tế |
| `MODEL_CARD.md` | Phạm vi và giới hạn |

Có thể đổi riêng `training` trong config hoặc thử `train ... --epochs 10`. Không thay quy tắc dữ liệu/lấy mẫu mà giữ dataset cũ. Train lỗi nếu một biến thiếu hoàn toàn hoặc hàng không đạt quy tắc. Valid/test gặp mã chưa học được giữ trạng thái và báo coverage.

## 5. Đánh giá test sau khi chốt

```powershell
.\run.ps1 evaluate --input data/processed/dataset_v1.csv --model models/run_v1/model.joblib --output reports/test_run_v1
```

Chỉ đánh giá `split=test`, kiểm tra trùng development và checksum của nguyên tập test. Xuất `metrics.json`, `predictions.csv`: average precision, ROC-AUC, precision/recall/F1, confusion matrix `[[TN,FP],[FN,TP]]`, coverage và theo tỉnh khi có. AUC/AP là `null` nếu phần được chấm chỉ còn một lớp. Chỉ số tính trên phần test được chấm, phụ thuộc nhãn đối chứng; đọc cùng coverage. Không chọn lại model bằng điểm test.

## 6. Suy luận tọa độ mới / dùng từ backend

CSV tối thiểu: `record_id,longitude,latitude`.

```powershell
.\run.ps1 predict --input data/interim/query_points.csv --model models/run_v1/model.joblib --output reports/query_predictions.csv
```

Đầu ra: `score` 0–1, `predicted_label`, `prediction_status`, feature để kiểm tra. Ngoài AOI, thiếu danh mục, mã lỗi/chưa gặp train hoặc thiếu số nhiều hơn mức từng gặp ở train: **để trống điểm**, không trả 0. Bản đầu chưa có bộ phát hiện tổng quát giá trị số ngoài phân bố train.

Backend có thể dùng cùng hàm trong môi trường GDAL/ML tương thích, thêm `research/src` vào đường dẫn import:

```python
from landslide_research.gis import GIS
from landslide_research.model import load_bundle
from landslide_research.cli import predict_coordinates

bundle = load_bundle('.../models/run_v1/model.joblib')
gis = GIS('.../QGIS/ie402')
result = predict_coordinates(bundle, gis, points_dataframe)
```

Hàm kiểm tra fingerprint GIS trước suy luận. Chỉ nạp joblib mình tạo/tin cậy. Chưa thêm endpoint FastAPI hoặc triển khai model vào backend. Điểm là **nhạy cảm theo vị trí, chưa có mưa**, chưa phải xác suất sạt trong 24 giờ.

## Code nằm ở đâu và đã kiểm tra gì

| File trong `src/landslide_research/` | Vai trò |
|---|---|
| `schema.py` | Hợp đồng 12 feature, bảng mã, preprocessing 37 thành phần |
| `gis.py` | GDAL, CRS, AOI, NoData, đọc raster/vector, fingerprint |
| `data.py` | Inventory, chia vùng, đối chứng, kiểm tra nhóm, checksum |
| `model.py` | Train, chọn model, lưu/nạp, đánh giá, suy luận |
| `cli.py` | Các lệnh, duyệt dữ liệu, nối tọa độ → GIS → model |

Test dùng raster/vector tạo trong thư mục tạm để kiểm tra trọn CLI, split/buffer, preprocessing, năm model, artifact và các trường hợp từ chối. Một test đối chiếu trực tiếp GDAL trên **12 raster thật** và metadata vector; tự skip khi máy khác thiếu QGIS ngoài repo. Model trong test là mô phỏng, không lưu làm model nghiên cứu.

`reports/gis_manifest.json` là kiểm tra nguồn GIS thật; `data/interim/inventory_coordinate_template.csv` là việc cần bổ sung. Còn cần định vị/duyệt inventory và khóa protocol trước khi training/evaluation thật.
