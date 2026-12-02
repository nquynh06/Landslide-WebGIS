# Tự chạy pipeline: lọc nguồn → xử lý GIS → train → suy luận

Tài liệu này hướng dẫn bạn tự chạy. Việc cập nhật code/tài liệu **không tạo dataset hoặc huấn luyện model mới**. Các thư mục `fixed5km_v1` và `region_radius_v1` đang có là artifact lịch sử; không ghi đè hoặc đổi tên để dùng như phiên bản mới.

## 1. Một biến điều khiển lọc nguồn và bán kính GIS

Mở [region_experiment.py](region_experiment.py), sửa duy nhất biến:

```python
ANALYSIS_RADIUS_M = 3500  # ví dụ; file hiện mặc định vẫn là 5000
```

Giá trị này có hai tác dụng khi chạy **prepare**:

1. Chỉ giữ hàng có **`0 < uncertainty_m < ANALYSIS_RADIUS_M`**. Đây là nhỏ hơn nghiêm ngặt: 3500 loại cả hàng đúng 3500 m; 5000 loại cả hàng đúng 5000 m. Giá trị trống, không phải số, không hữu hạn hoặc không dương bị loại kèm lý do.
2. Tổng hợp GIS trong vòng tròn có bán kính đúng giá trị đó cho mọi mẫu dương và đối chứng. Bán kính không được thêm thành feature; model vẫn có 47 thống kê GIS.

Không cần đổi tên `REGION_SCHEMA`; code mới dùng schema chung `regional-fixed-radius-v2` và lưu bán kính trong manifest/bundle. Phạm vi hỗ trợ hiện tại 500–5000 m, phải là số hữu hạn. `uncertainty_m` của nguồn được giữ nguyên, không ghi đè bằng bán kính GIS.

Ví dụ với CSV sạch 423 hàng hiện có: đặt 3500 sẽ giữ **177 hàng trước bước GIS**, đặt 5000 sẽ giữ **341 hàng trước bước GIS**. Sau đó có thể giảm tiếp vì coverage/giao ranh; đây không phải số mẫu cuối cùng. Những con số này mô tả CSV hiện có, không phải một lần prepare mới đã chạy.

**Train đọc bán kính từ manifest của dataset; predict đọc từ bundle model**, không dùng giá trị biến đang sửa trong file. Vì vậy bạn có thể đổi biến để chuẩn bị bộ khác mà không làm model đã lưu đọc GIS sai bán kính.

## 2. Mở môi trường và đặt tên phiên bản đầu ra

Mở PowerShell trong `research/`:

```powershell
Set-Location -LiteralPath 'D:\KHAI\mon hoc\năm 3\HK1 2025-2026\IE402 (thông tin địa lý 3 chiều)\Landslide-WebGIS\research'

$RegionalPython = if ($env:LANDSLIDE_QGIS_PYTHON) {
    $env:LANDSLIDE_QGIS_PYTHON
} else {
    'C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat'
}

# Ví dụ này giả định bạn đã sửa ANALYSIS_RADIUS_M = 3500 ở bước 1.
$RunId = 'r3000_v1'
$DataDir = Join-Path 'data/processed' $RunId
$ModelDir = Join-Path 'models' $RunId
$ReportDir = Join-Path 'reports' $RunId
```

`$RunId` chỉ là tên phiên bản, **không đặt bán kính**. Dùng cùng tên cho ba thư mục để dễ đối chiếu; đổi thành `r3500_v2` khi chạy lại. Các lệnh từ chối ghi đè thư mục/file đã tồn tại. Không tạo trước `$DataDir`, `$ModelDir` hay `$ReportDir`; script tự tạo khi cần.

Máy hiện tại đã có thư viện trong `.deps/`; không cần cài lại. Máy mới cần QGIS Python/GDAL và các thư viện theo `requirements-qgis.txt` (có thể dùng `run.ps1 setup`). Không dùng Python hệ thống nếu thiếu GDAL hoặc thư viện ML.

## 3. Process data: lọc inventory và tổng hợp GIS

Chạy **riêng bước prepare**, chưa train:

```powershell
& $RegionalPython region_experiment.py prepare `
    --input data/interim/inventory_5km_cleaned.csv `
    --coverage 0.9 `
    --output $DataDir

if ($LASTEXITCODE -ne 0) { throw 'Prepare lỗi; dừng và xem thông báo, chưa chạy train.' }
```

Prepare sẽ:

1. Đọc CSV nguồn, lọc thực sự theo điều kiện bất định ở bước 1; in số hàng giữ/loại trước khi mở GIS.
2. Chia nhóm không gian theo block/seed/tỷ lệ từ `configs/default.json`.
3. Trích 47 thống kê từ 12 raster trong vùng bán kính đã chọn, trên phần giao AOI.
4. Tách vùng giao ranh train/valid/test hoặc có coverage dưới 90% trong phần AOI.
5. Lấy đối chứng 1:1 trong mỗi tập, cùng bán kính GIS; tránh vùng bất định của **toàn bộ nguồn đã biết**, không chỉ các hàng vừa qua ngưỡng lọc.
6. Kiểm tra không có ô AOI dùng chung giữa các tập và xuất dataset/manifest.

Mặc định bảng nguồn dùng loại đối chứng là `../outputs/20261201-resume/inventory_all503_geolocation_working.csv` tính từ repo, tức nằm ngoài repo, trong thư mục môn học. Tính từ `research/` là `../../outputs/20261201-resume/inventory_all503_geolocation_working.csv`. Nếu chuyển máy hoặc dùng bản khác, thêm:

```powershell
# Thêm tham số này vào chính lệnh prepare, dùng đường dẫn tới bảng có đủ vị trí/bất định.
# --known-inventory 'D:\duong-dan\inventory_all503_geolocation_working.csv'
```

Không tự lọc bớt bảng `--known-inventory` theo ngưỡng train: các sự kiện bị loại khỏi mẫu dương vẫn cần được tránh khi lấy đối chứng. Không thay dữ liệu `raw/`, `interim/` khi chạy prepare.

## 4. Kiểm tra kết quả process trước khi train

```powershell
$Manifest = Get-Content -LiteralPath (Join-Path $DataDir 'manifest.json') -Raw | ConvertFrom-Json
$Manifest | Select-Object schema, analysis_radius_m, input_positives, after_uncertainty_filter, source_filter_excluded
$Manifest.source_uncertainty_filter
$Manifest.gis_positive_statuses
$Manifest.summary.counts | Format-Table
$Manifest.cross_split_shared_aoi_cells
```

Mở thêm `selected_inventory.csv` để kiểm tra các hàng qua ngưỡng nguồn, và `excluded_positives.csv` để xem lý do loại. File loại phân biệt:

| `exclusion_stage` / `region_status` | Ý nghĩa |
|---|---|
| `source_uncertainty` / `uncertainty_at_or_above_analysis_radius` | Bất định nguồn bằng hoặc lớn hơn ngưỡng |
| `source_uncertainty` / `invalid_source_uncertainty` | Bất định trống, lỗi, không hữu hạn hoặc không dương |
| `regional_gis` / `crosses_split_boundary` | Vùng GIS dùng sang phần phân cho tập khác |
| `regional_gis` / `insufficient_coverage` | Không đủ ô GIS hợp lệ theo ngưỡng coverage |
| `regional_gis` / `outside_aoi` hoặc `invalid_coordinate` | Tọa độ ngoài vùng hoặc lỗi |

Nếu sau lọc không đủ ba tập, thiếu một lớp hoặc không lấy đủ đối chứng, script báo lỗi và không chia hàng ngẫu nhiên thay thế. Điều chỉnh protocol có chủ đích, dùng phiên bản mới; không sửa dataset đã khóa hoặc hạ tiêu chí chỉ để tăng số lượng. Sau khi đã nhìn kết quả test, không dùng test để chọn ngưỡng nguồn, coverage hoặc cách chia tốt hơn.

## 5. Train model và chấm test theo dataset đã khóa

Chỉ chạy bước này khi bạn đã kiểm tra xong process:

```powershell
& $RegionalPython region_experiment.py train `
    --dataset $DataDir `
    --output $ModelDir `
    --reports $ReportDir

if ($LASTEXITCODE -ne 0) { throw 'Train lỗi; xem thông báo trước khi chạy bước tiếp theo.' }
```

- `--dataset`: thư mục có `dataset.csv` và `manifest.json` đã tạo ở bước 3.
- `--output`: thư mục chỉ lưu model/bundle/schema.
- `--reports`: thư mục riêng để lưu validation, test và dự đoán test; phải khác `--output` và chưa tồn tại.

Lệnh kiểm tra schema, checksum, bán kính và điều kiện lọc đã lưu trong manifest; không lấy lại `ANALYSIS_RADIUS_M` hiện tại. Sau đó so Dummy, Logistic Regression, Random Forest; preprocessing chỉ fit train. Chọn model bằng validation AP, ngưỡng bằng validation F1, ghi lựa chọn rồi mới chấm tập test. Vì lệnh train đã chấm test sau khi khóa, **không cần một lệnh evaluate riêng**. AP không phải accuracy hoặc xác suất sạt thực tế; đọc cùng confusion matrix và kích thước mẫu.

```powershell
Get-Content -LiteralPath (Join-Path $ReportDir 'validation.json') -Raw
Get-Content -LiteralPath (Join-Path $ReportDir 'test.json') -Raw
```

Các model/dataset cũ `regional-fixed5km-v1` và `regional-radius-v1` không đáp ứng hợp đồng lọc mới; CLI mới từ chối dùng chúng. Nếu muốn chạy quy tắc mới, cần bạn tự prepare/train ra phiên bản mới; không đổi tên schema trong artifact cũ để vượt kiểm tra.

## 6. Thư mục output sau khi bạn tự chạy

Các thư mục `r3500_v1` dưới đây là **ví dụ đầu ra dự kiến**, chưa được tạo trong lần sửa code này:

```text
research/
├── data/processed/r3500_v1/
│   ├── selected_inventory.csv       # Qua lọc nguồn, trước lọc GIS/chia tập
│   ├── dataset.csv                  # Mẫu dương + đối chứng, 47 feature và split
│   ├── excluded_positives.csv        # Tất cả hàng nguồn bị loại, kèm giai đoạn/lý do
│   └── manifest.json                # Bán kính, quy tắc <, counts, checksum và GIS
├── models/r3500_v1/
│   ├── model.joblib                 # Model được chọn bằng validation
│   ├── dummy.joblib
│   ├── lr.joblib
│   ├── rf.joblib
│   └── feature_schema.json
└── reports/r3500_v1/
    ├── validation.json
    ├── test.json
    ├── test_predictions.csv
    └── query_predictions.csv        # Chỉ xuất sau bước predict bên dưới
```

Đầu ra sinh tự động đang được ignore khỏi Git theo quy tắc hiện có. Khi chuyển máy, bàn giao đủ dataset/manifest, model/schema và reports cùng nguồn GIS có fingerprint khớp. Giữ các thư mục lịch sử hiện tại để truy vết; hướng dẫn này không di chuyển hoặc xóa chúng.

## 7. Suy luận sau khi có model

Tự tạo `data/interim/query_points.csv` với các cột tối thiểu:

```csv
record_id,longitude,latitude
query-001,103.5,22.0
```

Rồi chạy:

```powershell
& $RegionalPython region_experiment.py predict `
    --input data/interim/query_points.csv `
    --model (Join-Path $ModelDir 'model.joblib') `
    --output (Join-Path $ReportDir 'query_predictions.csv')
```

Predict lấy bán kính và coverage từ model đã lưu. Nếu model học vùng 3500 m, truy vấn cũng dùng 3500 m kể cả sau đó bạn đổi biến trong code thành 5000. Nếu CSV có `analysis_radius_m`, giá trị phải khớp bán kính model. Đầu vào lỗi/ngoài AOI/thiếu GIS không trả điểm, có `prediction_status`; schema/sklearn/fingerprint GIS sai thì dừng. Chỉ nạp joblib do mình tạo hoặc tin cậy. Chưa có endpoint backend/WebGIS trong phạm vi này.

## 8. Kiểm thử logic lọc mà không prepare/train dữ liệu thật

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
& $RegionalPython -B run.py test -q -k test_region_preparation -p no:cacheprovider
```

Nhóm test này kiểm tra ngưỡng nghiêm ngặt, dữ liệu bất định lỗi, đầu vào không bị sửa, bán kính được lưu/đọc đúng và vị trí reports. Các phần fit/GIS ở test được giả lập; không gọi prepare hoặc train trên inventory thật, không tạo dataset/model trong các thư mục nghiên cứu.

CLI tại điểm cũ qua `run.ps1` vẫn có schema 37 chiều và các kiểm tra duyệt tại điểm; không dùng lẫn với `region_experiment.py` ở trên.
