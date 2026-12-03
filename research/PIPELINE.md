# Tự chạy pipeline: chuẩn hóa ngày → lọc nguồn → GIS → train → suy luận

Tài liệu này hướng dẫn bạn tự chạy. Việc cập nhật code/tài liệu **không tạo dataset hoặc huấn luyện model mới**. Các thư mục `fixed5km_v1` và `region_radius_v1` đang có là artifact lịch sử; không ghi đè hoặc đổi tên để dùng như phiên bản mới.

**Cách chạy được khuyên dùng:** chỉnh [configs/workflow.json](configs/workflow.json), rồi nhấp đúp **[workflow.cmd](workflow.cmd)** để chọn bước từ menu. Không cần gõ các đường dẫn trong PowerShell. Các lệnh dài bên dưới vẫn dùng được nếu bạn muốn điều khiển từng tham số.

**Trạng thái code:** `prepare` xử lý GIS và chuẩn hóa ngày; `cmorph_rainfall.py` ghép mưa lịch sử; trainer/predict nhận **47 GIS hoặc 48 biến GIS + mưa** theo schema. API dự báo thời tiết chưa tích hợp. Bản GIS reviewed hiện có 190 hàng; bản CMORPH hiện có 186 hàng. Config mặc định trỏ train vào bản CMORPH có sẵn, không chạy lại prepare/ghép mưa trước khi train.

Chạy lần lượt các bước bên dưới. Dừng sau bước 4 nếu bạn chỉ muốn process và kiểm tra dữ liệu; bước 5 là lệnh train riêng do bạn chủ động chạy.

## 0. Chạy bằng một file config và menu

1. Mở `configs/workflow.json` bằng VS Code, sửa các đường dẫn cần dùng rồi lưu.
2. Nhấp đúp `workflow.cmd` trong `research/`. Chọn `1` để xem đường dẫn có/thiếu và output đã tồn tại hay chưa.
3. Chọn đúng một bước: `2` prepare, `3` ghép mưa, `4` train, `5` predict; `0` để thoát. Menu đọc lại config sau mỗi lựa chọn nên có thể sửa file khi menu đang mở.

| Mục trong config | Bạn chỉnh gì |
|---|---|
| `runtime.qgis_python` | Đường dẫn `python-qgis.bat` trên máy. Nếu đã đặt `LANDSLIDE_QGIS_PYTHON`, biến môi trường này được ưu tiên. |
| `gis.directory`, `gis.aoi` | Thư mục raster và tên/đường dẫn AOI dùng cho prepare/predict. |
| `prepare` | CSV inventory, bảng nguồn loại đối chứng, bán kính `radius_m`, coverage và thư mục dataset mới. |
| `rainfall` | Dataset đã review ngày, thư mục mới có mưa, cache, CSV mưa ngày và số luồng tải. |
| `train` | Dataset muốn train, thư mục model và thư mục báo cáo. |
| `predict` | CSV truy vấn, file model và file kết quả. |

**Mọi đường dẫn tương đối trong `workflow.json` đều tính từ `research/`**, không tính từ `configs/` hoặc thư mục đang mở PowerShell. Có thể dùng đường dẫn tuyệt đối. Dùng dấu `/` trong JSON, ví dụ `D:/data/inventory.csv`; nếu dùng `\` phải viết `\\`. JSON không hỗ trợ comment.

Ví dụ chỉ muốn train bộ CMORPH đang có thì chỉnh mục này, sau đó chọn `4` trong menu:

```json
"train": {
  "dataset": "data/processed/r3500_cmorph_v1",
  "output": "models/r3500_cmorph_v1",
  "reports": "reports/r3500_cmorph_v1"
}
```

Các bước có input/output **riêng**, không tự chạy dây chuyền hoặc tự chuyển sang dataset mới nhất. Mặc định prepare xuất `r3500_dates_v2`, ghép mưa vẫn lấy bản **đã review ngày** `r3500_dates_reviewed_v1` và xuất `r3500_cmorph_v2`, còn train đang trỏ bản có sẵn `r3500_cmorph_v1`. Nếu bạn muốn train bản mới sau khi ghép, sửa `train.dataset` sang thư mục mới đó. Sau prepare cần review ngày trước khi chọn nguồn ghép mưa; không prepare đè lên bản reviewed.

Output đã tồn tại sẽ bị chặn trước khi chạy; đổi tên phiên bản trong config khi muốn chạy lại. Cache mưa có thể tái sử dụng. Thông số chia block/seed/tỷ lệ split vẫn nằm trong `configs/default.json`; các đường dẫn khi dùng menu lấy từ `workflow.json`. `prepare.radius_m` chỉ điều khiển prepare; train/predict tiếp tục đọc bán kính từ dataset/model đã lưu.

Predict cần có model sau khi bạn train và CSV truy vấn do bạn chuẩn bị; việc menu check báo thiếu hai input này trước lần train/predict đầu tiên là bình thường. Đợt thêm config chỉ chạy kiểm thử và xem lệnh, không process, tải mưa hoặc train trên inventory thật.

Nếu thích dùng lệnh ngắn, từ `research/` có thể chạy:

```powershell
.\workflow.cmd check
.\workflow.cmd prepare --dry-run
.\workflow.cmd rainfall --dry-run
.\workflow.cmd train --dry-run
```

`--dry-run` chỉ hiện lệnh và đường dẫn đã resolve, không chạy bước xử lý. Bỏ cờ này để chạy đúng bước đã chọn. `run.ps1 test`, `run.ps1 setup` và CLI cũ vẫn giữ nguyên cách dùng.

## 1. Một biến điều khiển lọc nguồn và bán kính GIS

Khi dùng menu, sửa `prepare.radius_m` trong `workflow.json`. Nếu chạy CLI thủ công mà không truyền `--radius-m`, giá trị dự phòng vẫn là biến trong [region_experiment.py](region_experiment.py):

```python
ANALYSIS_RADIUS_M = 3500  # Giá trị hiện tại trong code, đơn vị mét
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

# Ví dụ này dùng ANALYSIS_RADIUS_M = 3500 ở bước 1.
# Dùng phiên bản mới để có các cột ngày; không ghi đè r3500_v1 đang có.
$RunId = 'r3500_dates_v1'
$DataDir = Join-Path 'data/processed' $RunId
$ModelDir = Join-Path 'models' $RunId
$ReportDir = Join-Path 'reports' $RunId

$InventoryPath = Join-Path $PWD.Path 'data/interim/inventory_5km_cleaned.csv'
$KnownInventoryPath = 'D:\KHAI\mon hoc\năm 3\HK1 2025-2026\IE402 (thông tin địa lý 3 chiều)\outputs\20261201-resume\inventory_all503_geolocation_working.csv'
```

`$RunId` chỉ là tên phiên bản, **không đặt bán kính**. Dùng cùng tên cho ba thư mục để dễ đối chiếu; đổi thành `r3500_dates_v2` khi chạy lại. Các lệnh từ chối ghi đè thư mục/file đã tồn tại. Không tạo trước `$DataDir`, `$ModelDir` hay `$ReportDir`; script tự tạo khi cần. Giữ phiên PowerShell này để các bước sau dùng được biến đã đặt; nếu mở cửa sổ mới, chạy lại phần khai báo ở trên.

Máy hiện tại đã có thư viện trong `.deps/`; không cần cài lại. Máy mới cần QGIS Python/GDAL và các thư viện theo `requirements-qgis.txt` (có thể dùng `run.ps1 setup`). Không dùng Python hệ thống nếu thiếu GDAL hoặc thư viện ML.

Có thể kiểm tra đường dẫn trước khi chạy, các dòng sau cần trả `True`:

```powershell
Test-Path -LiteralPath $RegionalPython
Test-Path -LiteralPath $InventoryPath
Test-Path -LiteralPath $KnownInventoryPath
```

## 3. Process data: lọc inventory và tổng hợp GIS

Chạy **riêng bước prepare**, chưa train:

```powershell
& $RegionalPython region_experiment.py prepare `
    --input $InventoryPath `
    --known-inventory $KnownInventoryPath `
    --coverage 0.9 `
    --output $DataDir

if ($LASTEXITCODE -ne 0) { throw 'Prepare lỗi; dừng và xem thông báo, chưa chạy train.' }
```

Prepare sẽ:

1. Đọc CSV nguồn, chuẩn hóa `reported_time`, rồi lọc theo điều kiện bất định ở bước 1; in số hàng giữ/loại và trạng thái ngày trước khi mở GIS.
2. Chia nhóm không gian theo block/seed/tỷ lệ từ `configs/default.json`.
3. Trích 47 thống kê từ 12 raster trong vùng bán kính đã chọn, trên phần giao AOI.
4. Tách vùng giao ranh train/valid/test hoặc có coverage dưới 90% trong phần AOI.
5. Lấy đối chứng 1:1 trong mỗi tập, cùng bán kính GIS; tránh vùng bất định của **toàn bộ nguồn đã biết**, không chỉ các hàng vừa qua ngưỡng lọc.
6. Kiểm tra không có ô AOI dùng chung giữa các tập và xuất dataset/manifest.

`$InventoryPath` là bảng sạch 423 hàng dùng làm nguồn mẫu dương. `$KnownInventoryPath` là bảng gốc 503 hàng dùng để tránh lấy đối chứng gần các vị trí sạt lở đã biết. File này nằm trong thư mục `outputs` của **thư mục môn học**, ngang hàng với repo `Landslide-WebGIS`, không nằm trong `research/`. Lệnh trên truyền rõ đường dẫn để dễ kiểm tra. Nếu chuyển máy, sửa hai biến đường dẫn cho đúng vị trí file.

Nếu bỏ tham số `--known-inventory`, code dùng mặc định cùng bảng đó: `../outputs/20261201-resume/inventory_all503_geolocation_working.csv` tính từ repo, hoặc `../../outputs/20261201-resume/inventory_all503_geolocation_working.csv` tính từ `research/`.

Không tự lọc bớt bảng `--known-inventory` theo ngưỡng train: các sự kiện bị loại khỏi mẫu dương vẫn cần được tránh khi lấy đối chứng. Không thay dữ liệu `raw/`, `interim/` khi chạy prepare.

### Chuẩn hóa ngày được chạy tự động trong prepare

Không cần lệnh riêng. `reported_time` được giữ nguyên; ba file CSV đầu ra có thêm các cột:

| Cột | Ý nghĩa |
|---|---|
| `event_date_start`, `event_date_end` | Mốc lịch `YYYY-MM-DD`, bao gồm cả hai đầu. Theo ngày địa phương Việt Nam; không tự suy ra giờ xảy ra sự kiện. |
| `event_date_precision` | `day`, `range`, `month`, `year` hoặc `unknown`. Biên tháng/năm biểu diễn mức độ biết thời gian, không khẳng định sự kiện xảy ra ở ngày đầu/cuối. |
| `event_date_status` | `ok`, `report_time`, `multiple_dates`, `invalid_date`, `needs_review`, `missing` hoặc `not_assigned_control`. |
| `event_date_daily_eligible` | Chỉ `True` khi đọc được một ngày cụ thể và trạng thái `ok`. Chỉ xác nhận đủ rõ về ngày, chưa xác nhận đủ dữ liệu mưa. |
| `event_date_note` | Lý do yêu cầu rà soát hoặc cách diễn giải thời gian. |

Ví dụ:

| `reported_time` | Kết quả | Đủ rõ về ngày để ghép mưa theo ngày? |
|---|---|---|
| `Khoảng 15 giờ 30 ngày 24/06/2018` | `2018-06-24`, `day`, `ok` | Có |
| `24–25/06/2018` | `2018-06-24` đến `2018-06-25`, `range` | Chưa |
| `Đầu tháng 06/2022` | Biên tháng 06/2022, `month` | Chưa |
| `Ghi nhận ngày 11/07/2019` | Giữ mốc `2019-07-11`, trạng thái `report_time` | Chưa; ngày ghi nhận chưa chắc là ngày khởi phát |
| `Năm 2018 (nguồn ghi 10/1/2018)` | Biên năm 2018, `year`, `needs_review` | Chưa; không tự lấy ngày trong ngoặc |
| `12/07/2020 và 24/07/2020` | `multiple_dates`, không gộp thành một khoảng liên tục | Chưa |

**Bước này không tự loại thêm hàng theo ngày.** Hàng chỉ biết khoảng/tháng/năm vẫn có thể dùng cho mô hình GIS hiện tại. Những hàng thiếu hoặc không đọc được ngày được giữ lại kèm trạng thái; đây là parser theo các mẫu văn bản đã nhận diện, vẫn cần kiểm tra nguồn khi bị đánh dấu.

Đối chứng hiện là đối chứng không gian nên các mốc ngày để trống, trạng thái `not_assigned_control`, `event_date_daily_eligible=False`. Code không sao chép ngày của mẫu dương sang đối chứng.

Dataset đã tạo trước khi thêm code ngày sẽ không tự có cột mới. Nếu muốn có đầy đủ CSV và manifest theo code hiện tại, chạy lại `prepare` vào thư mục phiên bản mới; không sửa trực tiếp `dataset.csv` đã khóa vì sẽ làm sai checksum.

Riêng bản `r3500_dates_reviewed_v1` đã có hiệu chỉnh từ nguồn ngoài parser: 49/95 mẫu dương đủ rõ ngày, so với 45/95 trước rà. Bản interim `data/interim/inventory_5km_dates_reviewed_20261202.csv` có đủ 423 hàng và trường căn cứ để ghép theo ID. `prepare` hiện parse lại thời gian gốc, chưa tự áp dụng các hiệu chỉnh từ bản interim này; dùng trực tiếp các cột ngày của bản reviewed khi ghép mưa. `source_published_date` là ngày đăng, `event_date_candidates` là các cách hiểu/đợt riêng, không dùng hai cột này làm ngày sự kiện mặc định.

## 4. Kiểm tra kết quả process trước khi train

```powershell
$Manifest = Get-Content -LiteralPath (Join-Path $DataDir 'manifest.json') -Raw | ConvertFrom-Json
$Manifest | Select-Object schema, analysis_radius_m, input_positives, after_uncertainty_filter, source_filter_excluded
$Manifest.source_uncertainty_filter
$Manifest.gis_positive_statuses
$Manifest.event_date_normalization | Format-List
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

Kiểm tra thêm ngày trên bảng qua lọc nguồn:

```powershell
$Selected = Import-Csv -LiteralPath (Join-Path $DataDir 'selected_inventory.csv') -Encoding UTF8

# Thống kê theo trạng thái ngày.
$Selected | Group-Object event_date_status | Select-Object Name, Count

# Xem các hàng chưa đủ rõ về ngày để ghép mưa theo ngày.
$Selected | Where-Object { $_.event_date_daily_eligible -ne 'True' } |
    Select-Object record_id, reported_time, event_date_start, event_date_end,
        event_date_precision, event_date_status, event_date_note | Format-Table -Wrap
```

`Import-Csv` đọc `True`/`False` thành chuỗi nên phải so sánh như trên. `selected_inventory.csv` là bảng trước lọc GIS; `dataset.csv` mới là bảng cuối có mẫu dương qua GIS và đối chứng. Số `event_date_normalization.selected_daily_eligible` trong manifest đếm trên bảng qua lọc nguồn, không phải số mẫu cuối cùng và không bao gồm đối chứng.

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

Với `$RunId = 'r3500_dates_v1'`, các bước bạn tự chạy sẽ tạo cấu trúc dưới đây. Bước `prepare` chỉ tạo nhánh `data/processed`; bước `train` mới tạo nhánh `models` và `reports`:

```text
research/
├── data/processed/r3500_dates_v1/
│   ├── selected_inventory.csv       # Qua lọc nguồn; có reported_time và 6 cột ngày
│   ├── dataset.csv                  # Mẫu dương + đối chứng, 47 GIS, ngày và split
│   ├── excluded_positives.csv        # Hàng bị loại theo nguồn/GIS, có thông tin ngày
│   └── manifest.json                # Bán kính, quy tắc <, thống kê ngày, checksum, GIS
├── models/r3500_dates_v1/
│   ├── model.joblib                 # Model được chọn bằng validation
│   ├── dummy.joblib
│   ├── lr.joblib
│   ├── rf.joblib
│   └── feature_schema.json
└── reports/r3500_dates_v1/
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

Nhóm test này kiểm tra ngưỡng nghiêm ngặt, dữ liệu bất định lỗi, đầu vào không bị sửa, bán kính được lưu/đọc đúng, vị trí reports và chuẩn hóa ngày. Test ngày có khoảng qua tháng/năm, năm nhuận, ngày báo cáo, nhiều sự kiện, ngày không hợp lệ và kiểm tra các cột được xuất bởi prepare với dữ liệu tạm. Các phần fit/GIS ở test được giả lập; không prepare hoặc train trên inventory thật, không tạo dataset/model trong các thư mục nghiên cứu.

CLI tại điểm cũ qua `run.ps1` vẫn có schema 37 chiều và các kiểm tra duyệt tại điểm; không dùng lẫn với `region_experiment.py` ở trên.

## 9. Bổ sung mưa CMORPH sau khi process và review ngày

Đã có lệnh riêng `cmorph_rainfall.py`, chạy bằng QGIS Python; dùng các thư viện có sẵn trong QGIS, không cần setup thêm. Không chạy lại `prepare` trên bản reviewed vì sẽ parse lại ngày từ `reported_time` và mất lựa chọn ngày đã review.

Chạy từ `research/`, sau khi đặt `$RegionalPython` như phần đầu:

```powershell
& $RegionalPython -B cmorph_rainfall.py `
    --input data/processed/r3500_dates_reviewed_v1 `
    --output data/processed/r3500_cmorph_v1 `
    --cache data/raw/rainfall/cmorph `
    --daily data/interim/cmorph_daily_regions.csv `
    --workers 4
```

Lệnh kiểm tra checksum nguồn rồi ghép các mẫu dương có một ngày hoặc khoảng ngày đóng với đối chứng trong **cùng split**, một-một, seed cố định. Đối chứng giữ nguyên `event_date_*` để trống; các cột `rainfall_date_start/end`, `rainfall_pair_id`, `rainfall_date_method` lưu cửa sổ mưa được gán. `supp-db-013` và đối chứng dư không đi vào tập mưa nhưng có trong bảng loại. Không đổi tọa độ, bán kính hoặc split của hàng được giữ.

Nguồn là CMORPH V1.0 ADJ 8 km/30 phút từ [GDEX d502002](https://gdex.ucar.edu/datasets/d502002/), DOI `10.5065/0EFN-KZ90`. Tải file giờ qua OSDF/mirror GDEX, đọc hai bước thời gian từ metadata, áp dụng scale/missing value và trích **nguyên ô lưới gốc** giao vùng nghiên cứu. Cache chỉ lưu lát `.npz` đã giải mã, không giữ toàn cầu trên đĩa; checksum file nguồn đầy đủ và checksum lát lưu trong nhật ký. Lượt tải toàn bộ có thể vài GB, cache nhỏ hơn nhiều. THREDDS NCSS đã được thử nhưng phản hồi quá chậm khi lấy nhiều giờ; không đổi sang sản phẩm mưa khác để lấp ngày thiếu.

Mỗi hình tròn 3500 m lấy trung bình mưa theo diện tích giao với ô CMORPH, tính trong UTM48. Tổng hợp 48 bước nửa giờ thành ngày **UTC+7, 00:00–24:00**: cường độ `mm/giờ` nhân 0,5 giờ rồi cộng. Nếu ngày có bất kỳ bước/ô giao bị thiếu thì ngày đó để thiếu, không điền 0 hay chia lại trọng số bỏ ô thiếu. `rain_24h_mm` là tổng ngày nếu biết một ngày; nếu là khoảng ngày/tháng thì là trung bình các tổng ngày trong khoảng, tính cả hai đầu. Đây là nhãn thời gian bất định, không khẳng định ngày khởi phát chính xác.

Chỉ giữ **cả cặp dương–đối chứng đầy đủ mưa** trong `dataset.csv`; cặp thiếu vẫn lưu bảng kiểm tra. Các cột `rainfall_days_expected/complete`, `rainfall_time_coverage` ghi số ngày đầy đủ trên số ngày kỳ vọng; độ phủ nửa giờ chi tiết nằm trong bảng ngày.

```text
data/raw/rainfall/cmorph/subset_<request-hash>/
    request.json, job.json, CMORPH_*.npz
data/interim/cmorph_daily_regions.csv
data/processed/r3500_cmorph_v1/
    dataset.csv                 # GIS gốc + rain_24h_mm + metadata mưa
    paired_candidates.csv       # Mọi cặp trước kiểm tra đủ mưa
    excluded_rows.csv           # Mẫu thời gian lỗi/dư đối chứng/cặp thiếu mưa
    cmorph_daily_regions.csv    # Mưa từng ngày tại từng vùng + độ phủ nửa giờ
    source_files.csv            # URL, checksum nguồn/cache, lỗi tải từng giờ
    rainfall_report.json       # Số cặp giữ/loại và phân bố split/nhãn
    manifest.json, README.md
```

Nếu mạng ngắt trước khi có thư mục output, chạy lại cùng lệnh để dùng cache và tải các giờ còn thiếu. Nếu output đã tồn tại, chọn **RunId mới và đường dẫn `--daily` mới**; lệnh từ chối ghi đè. Đọc `rainfall_report.json` và `source_files.csv` trước khi dùng, nhất là thời điểm mới mà nguồn chưa có dữ liệu.

Schema mưa là `regional-cmorph-v1`, có **48 biến: 47 GIS + `rain_24h_mm`**. `region_experiment.py train` tự chọn đúng danh sách và thứ tự feature từ hai schema được hỗ trợ; bộ GIS `regional-fixed-radius-v2` vẫn dùng 47 biến. Với bộ CMORPH, coverage/quy tắc lọc được đọc từ manifest GIS cha, kiểm tra khớp bán kính/fingerprint/nguồn. Cột mưa phải hữu hạn và không âm; thiếu cột hoặc thiếu giá trị thì dừng trước khi fit, không điền 0. Schema và danh sách đủ 48 biến được lưu vào mọi bundle và `feature_schema.json`.

Sau khi kiểm tra báo cáo mưa, **bạn tự chạy train** từ `research/`:

```powershell
& $RegionalPython -B region_experiment.py train `
    --dataset data/processed/r3500_cmorph_v1 `
    --output models/r3500_cmorph_v1 `
    --reports reports/r3500_cmorph_v1
```

Lệnh vẫn fit Dummy/Logistic Regression/Random Forest chỉ trên train, chọn model và ngưỡng bằng validation rồi mới chấm test. Dùng thư mục model/reports mới nếu đã tồn tại. Đợt cập nhật trainer chỉ kiểm thử dữ liệu tạm và kiểm tra chỉ đọc trên dataset thật, **chưa chạy train trên inventory**.

Model 48 biến cũng được `predict` hỗ trợ. CSV truy vấn phải có lượng mưa cho đúng vùng và kỳ 24 giờ, ví dụ:

```csv
record_id,longitude,latitude,rain_24h_mm
query-001,103.5,22.0,50
```

```powershell
& $RegionalPython -B region_experiment.py predict `
    --input data/interim/query_rain.csv `
    --model models/r3500_cmorph_v1/model.joblib `
    --output reports/r3500_cmorph_v1/query_predictions.csv
```

Thiếu cột `rain_24h_mm` sẽ báo lỗi; giá trị trống/âm/vô hạn ở từng hàng trả `prediction_status=invalid_rainfall` và không có điểm dự đoán. Mưa 0 là hợp lệ. Predict trích lại GIS theo bán kính/coverage của model và lấy mưa từ CSV, không tự gọi API thời tiết. Model GIS 47 biến vẫn chỉ cần tọa độ như phần 7. Mưa đầu vào ứng dụng phải có cùng đơn vị, không gian và cửa sổ thời gian; cần kiểm tra theo thời gian và độ lệch giữa CMORPH quan sát với mưa API dự báo. Các cờ `user_reviewed_report_date_assumption` vẫn được giữ để có thể đánh giá riêng các ngày báo cáo dùng làm ngày sự kiện.

Lần chạy đầu ngày 02/12/2026 đã xuất 186 hàng (93 cặp), train/valid/test = 130/20/36. Nguồn có 3.696/3.816 file giờ cần thiết; 120 file thiếu ứng với cửa sổ của `inventory-0307` ngày 21–25/05/2026 nên cả cặp này bị loại, không điền 0. Mẫu khối trượt tái diễn và đối chứng dư nằm trong bảng loại riêng. Các file nguồn reviewed, mọi ô dữ liệu gốc của hàng giữ/loại, split và checksum output đã đối chiếu khớp. Số hàng trên là kết quả của nguồn hiện có; khi bổ sung nguồn/chạy phiên bản mới cần đọc báo cáo mới thay vì mặc định luôn có 186 hàng.

Kiểm tra các phép tính bằng dữ liệu tạm, không tải mạng:

```powershell
& $RegionalPython -B run.py test -q -k cmorph_rainfall -p no:cacheprovider
```
