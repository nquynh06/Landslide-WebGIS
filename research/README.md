# Nghiên cứu và huấn luyện mô hình sạt lở

Thư mục làm việc cho workflow đã thống nhất: chuẩn bị inventory, định vị, tạo mẫu đối chứng, lấy thuộc tính GIS, chia train/valid/test theo nhóm không gian, huấn luyện và đánh giá model.

**Mục tiêu hiện hành ngày 02/12/2026:** một classifier đánh giá **vùng bán kính cố định 5 km** quanh tọa độ. Mọi mẫu dương, đối chứng và truy vấn đều tổng hợp GIS trong cùng bán kính 5000 m; model nhận **47 feature GIS**, không nhận `uncertainty_m` hoặc bán kính như feature. Bỏ model B và bỏ yêu cầu người dùng nhập bán kính.

Dùng [inventory sạch](data/interim/inventory_5km_cleaned.csv) 423 hàng, nhận bất định nguồn không quá 5 km. `uncertainty_m` giữ làm metadata chất lượng nguồn và dùng vùng loại đối chứng. Dataset/model mới là `fixed5km_v1`, schema `regional-fixed5km-v1`; pilot `region_radius_v1` dùng bán kính riêng được giữ nguyên làm lịch sử và không tương thích với flow hiện hành.

**Flow:** khóa phân vùng → tạo đối chứng 5 km → tổng hợp 12 lớp GIS trong vòng 5 km → 47 feature → train/validation chọn classifier và ngưỡng → test → suy luận từ tọa độ, tự áp dụng vùng 5 km. Ngoài AOI cắt theo ranh và báo diện tích còn lại; thiếu coverage trả trạng thái. [Workflow chi tiết](../docs/ml_training_workflow.md).

Đã tạo dataset mới: 215 vùng báo cáo + 215 đối chứng; loại 190 vùng giao ranh phân tập và 18 vùng thiếu coverage từ 423 điểm nguồn. Train/valid/test lần lượt 156+156, 43+43, 16+16. Kiểm toán không có ô AOI dùng chung giữa các tập. Chạy qua `region_experiment.py` prepare/train/predict; [hướng dẫn](PIPELINE.md) ghi lệnh và artifact. Tích hợp backend/WebGIS là bước sau.

- [Workflow chi tiết](../docs/ml_training_workflow.md)
- [Các bài nghiên cứu gần đây](../docs/research/2026-11-30-recent-landslide-ml.md)
- [Bộ raw mở rộng: 503 bản ghi có nguồn](data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.md)
- [JSON mở rộng để xử lý](data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.json)
- [Bản gốc 374 địa điểm để đối chiếu](data/raw/sat-lo-nui-tay-bac-2016-2026.md)
- [Nhật ký thu thập và kiểm tra trùng](../docs/research/2026-11-30-inventory-expansion.md)

## Cấu trúc thư mục và các file hiện tại

Bản kiểm kê tại máy ngày **02/12/2026**: **3,088 file** và **331 thư mục con**, gồm cả file ẩn, cache, dữ liệu/model bị Git ignore và thư viện cục bộ. Cây chính liệt kê toàn bộ file ngoài `.deps/`; toàn bộ **2,991 file** trong `.deps/` nằm trong mục mở rộng ngay bên dưới. Đây là ảnh chụp hiện trạng, số lượng có thể thay đổi khi cài thư viện hoặc chạy chương trình.

```text
research/
├── .deps/  # Thư viện cục bộ; cây đầy đủ ở mục mở rộng bên dưới
├── .pytest_cache/  # Cache pytest, không phải dữ liệu nghiên cứu
│   ├── v/
│   │   └── cache/
│   │       ├── lastfailed
│   │       └── nodeids
│   ├── .gitignore
│   ├── CACHEDIR.TAG
│   └── README.md
├── configs/  # Cấu hình và hướng dẫn thí nghiệm
│   ├── default.json  # Đường dẫn GIS, block, tỷ lệ split, seed và tham số model
│   └── README.md
├── data/  # Nguồn, bảng trung gian và dataset đã xử lý
│   ├── interim/  # Bảng tọa độ, bản làm sạch và hồ sơ định vị
│   │   ├── pilot_200/  # Hồ sơ pilot định vị 200 bản ghi trước đó
│   │   │   ├── build_inventory.py
│   │   │   ├── earth_lookup_evidence.json
│   │   │   ├── inventory_first200_google_earth_reviewed.csv
│   │   │   └── review_summary.json
│   │   ├── bao_cao_phuong_phap_tim_kiem_toa_do.md  # Phương pháp tìm tọa độ và giới hạn của bán kính nguồn
│   │   ├── inventory_5km_cleaned.csv  # CSV sạch: 423 hàng, 64 cột
│   │   ├── inventory_coordinate_template.csv  # CSV nguồn làm việc: 459 hàng, 61 cột
│   │   └── README.md
│   ├── processed/  # Dataset theo phiên bản; file sinh tự động được ignore khỏi Git
│   │   ├── fixed5km_v1/  # Dataset hiện hành: 430 vùng, mọi bán kính bằng 5000 m
│   │   │   ├── dataset.csv  # Metadata, nhãn, feature và split đã khóa
│   │   │   ├── excluded_positives.csv  # Các vùng báo cáo bị loại khi trích GIS/chia tập
│   │   │   ├── manifest.json  # Nguồn, tham số, phân tập, checksum và kiểm toán footprint
│   │   │   ├── query_check.csv
│   │   │   └── radius_guard_check.csv
│   │   ├── region_radius_v1/  # Lịch sử: 520 vùng, thí nghiệm bán kính riêng
│   │   │   ├── dataset.csv  # Metadata, nhãn, feature và split đã khóa
│   │   │   ├── excluded_positives.csv  # Các vùng báo cáo bị loại khi trích GIS/chia tập
│   │   │   ├── manifest.json  # Nguồn, tham số, phân tập, checksum và kiểm toán footprint
│   │   │   └── prediction_check_input.csv
│   │   └── README.md
│   └── raw/  # Dữ liệu nguồn gốc, giữ nguyên để truy vết
│       ├── additions/  # Các bản ghi bổ sung theo từng tỉnh
│       │   ├── 2026-11-30-dien-bien.json
│       │   ├── 2026-11-30-lai-chau.json
│       │   ├── 2026-11-30-son-la.json
│       │   ├── 2026-11-30-yen-bai.json
│       │   └── README.md
│       ├── README.md
│       ├── sat-lo-nui-tay-bac-2016-2026.json
│       ├── sat-lo-nui-tay-bac-2016-2026.jsonl
│       ├── sat-lo-nui-tay-bac-2016-2026.md
│       ├── sat-lo-nui-tay-bac-expanded-2026-11-30.json
│       ├── sat-lo-nui-tay-bac-expanded-2026-11-30.jsonl
│       ├── sat-lo-nui-tay-bac-expanded-2026-11-30.manifest.json
│       └── sat-lo-nui-tay-bac-expanded-2026-11-30.md
├── models/  # Bundle model, schema và kết quả validation/test
│   ├── fixed5km_v1/  # Pilot hiện hành: model 5 km, 47 feature
│   │   ├── dummy.joblib
│   │   ├── feature_schema.json  # Tên/thứ tự feature và hợp đồng suy luận
│   │   ├── lr.joblib
│   │   ├── model.joblib  # Random Forest được chọn bằng validation AP
│   │   ├── rf.joblib
│   │   ├── test.json  # Kết quả test của các ứng viên
│   │   ├── test_predictions.csv  # Điểm dự đoán trên test
│   │   └── validation.json  # Kết quả validation và quyết định chọn trước test
│   ├── region_radius_v1/  # Lịch sử: model theo bán kính riêng và phép so A0/A1
│   │   ├── A0_dummy.joblib
│   │   ├── A0_lr.joblib
│   │   ├── A0_rf.joblib
│   │   ├── A1_dummy.joblib
│   │   ├── A1_lr.joblib
│   │   ├── A1_rf.joblib
│   │   ├── feature_schema.json  # Tên/thứ tự feature và hợp đồng suy luận
│   │   ├── model.joblib  # Lịch sử: A1 Logistic Regression, 48 feature
│   │   ├── radius_only_rf.joblib
│   │   ├── test.json  # Kết quả test của các ứng viên
│   │   ├── test_predictions.csv  # Điểm dự đoán trên test
│   │   └── validation.json  # Kết quả validation và quyết định chọn trước test
│   ├── .gitignore
│   └── README.md
├── reports/  # Kiểm toán dữ liệu, GIS và kiểm tra suy luận
│   ├── fixed5km_v1/  # Kiểm tra suy luận và guard bán kính cố định
│   │   ├── query_check.csv
│   │   └── radius_guard_check.csv
│   ├── inventory_cleanup_5km_20261202/  # Biên bản làm sạch 459 thành 423 hàng
│   │   ├── duplicate_cell_members.csv  # 39 thành viên của 17 nhóm chung ô
│   │   ├── excluded_rows.csv  # 36 hàng tách ra kèm lý do
│   │   ├── gis_audit.csv  # Kiểm tra GIS cho toàn bộ 459 hàng
│   │   ├── source_inventory.csv  # Bản sao nguyên byte của CSV nguồn trước khi lọc
│   │   └── verification.json  # Số lượng, quy tắc và checksum làm sạch
│   ├── region_radius_v1/  # Lịch sử: kiểm tra suy luận model bán kính riêng
│   │   ├── prediction_check.csv
│   │   ├── prediction_check_output.csv
│   │   └── verification.json
│   ├── gis_manifest.json  # Kiểm tra grid, NoData, mã lớp và fingerprint nguồn GIS
│   └── README.md
├── src/  # Mã nguồn package nghiên cứu
│   ├── landslide_research/  # Package GIS, dữ liệu, model và CLI
│   │   ├── __pycache__/  # Cache bytecode Python
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── cli.cpython-312.pyc
│   │   │   ├── data.cpython-312.pyc
│   │   │   ├── gis.cpython-312.pyc
│   │   │   ├── model.cpython-312.pyc
│   │   │   └── schema.cpython-312.pyc
│   │   ├── __init__.py  # Khai báo package
│   │   ├── cli.py  # Các lệnh CLI pipeline tại điểm
│   │   ├── data.py  # Inventory, chia tập và đối chứng của pipeline tại điểm
│   │   ├── gis.py  # Đọc raster/vector, CRS, AOI và fingerprint GIS
│   │   ├── model.py  # Train/evaluate/predict tại điểm và các hàm metric
│   │   ├── regions.py  # 47 thống kê vùng, cấp vùng theo split và kiểm tra footprint
│   │   └── schema.py  # Hợp đồng feature/one-hot của pipeline tại điểm cũ
│   └── README.md
├── tests/  # Kiểm thử pipeline tại điểm và vùng
│   ├── __pycache__/  # Cache bytecode Python
│   │   ├── test_pipeline.cpython-312-pytest-9.2.0.pyc
│   │   └── test_pipeline.cpython-312.pyc
│   └── test_pipeline.py  # Kiểm thử GIS, chia tập, train-only, vùng và guard schema
├── .gitignore  # Quy tắc bỏ qua thư viện, cache và artifact sinh tự động
├── clean_inventory_5km.py  # Làm sạch inventory và lưu biên bản đối chiếu
├── PIPELINE.md  # Lệnh chạy vùng 5 km và hướng dẫn pipeline tại điểm cũ
├── README.md  # Tổng quan và bản kiểm kê toàn bộ thư mục này
├── region_experiment.py  # CLI prepare/train/predict vùng cố định 5 km
├── requirements-qgis.txt  # Phiên bản thư viện ML/kiểm thử dùng cùng Python QGIS
├── run.ps1  # Wrapper PowerShell cho pipeline tại điểm và kiểm thử
└── run.py  # Điểm vào pipeline tại điểm; nạp src và .deps
```

<details>
<summary>Cây đầy đủ .deps/ — 2,991 file thư viện cục bộ (bấm để mở)</summary>

Các file này phục vụ môi trường Python/ML, không phải inventory hay kết quả nghiên cứu. Danh sách dưới đây bao gồm từng file và thư mục đang tồn tại, không rút gọn bằng dấu ba chấm.

```text
research/.deps/
├── __pycache__/
│   ├── py.cpython-312.pyc
│   └── threadpoolctl.cpython-312.pyc
├── _pytest/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── _argcomplete.cpython-312.pyc
│   │   ├── _version.cpython-312.pyc
│   │   ├── approx.cpython-312.pyc
│   │   ├── cacheprovider.cpython-312.pyc
│   │   ├── capture.cpython-312.pyc
│   │   ├── compat.cpython-312.pyc
│   │   ├── debugging.cpython-312.pyc
│   │   ├── deprecated.cpython-312.pyc
│   │   ├── doctest.cpython-312.pyc
│   │   ├── faulthandler.cpython-312.pyc
│   │   ├── fixtures.cpython-312.pyc
│   │   ├── freeze_support.cpython-312.pyc
│   │   ├── helpconfig.cpython-312.pyc
│   │   ├── hookspec.cpython-312.pyc
│   │   ├── junitxml.cpython-312.pyc
│   │   ├── legacypath.cpython-312.pyc
│   │   ├── logging.cpython-312.pyc
│   │   ├── main.cpython-312.pyc
│   │   ├── monkeypatch.cpython-312.pyc
│   │   ├── nodeid.cpython-312.pyc
│   │   ├── nodes.cpython-312.pyc
│   │   ├── outcomes.cpython-312.pyc
│   │   ├── pastebin.cpython-312.pyc
│   │   ├── pathlib.cpython-312.pyc
│   │   ├── pytester.cpython-312.pyc
│   │   ├── pytester_assertions.cpython-312.pyc
│   │   ├── python.cpython-312.pyc
│   │   ├── raises.cpython-312.pyc
│   │   ├── recwarn.cpython-312.pyc
│   │   ├── reports.cpython-312.pyc
│   │   ├── runner.cpython-312.pyc
│   │   ├── scope.cpython-312.pyc
│   │   ├── setuponly.cpython-312.pyc
│   │   ├── setupplan.cpython-312.pyc
│   │   ├── skipping.cpython-312.pyc
│   │   ├── stash.cpython-312.pyc
│   │   ├── stepwise.cpython-312.pyc
│   │   ├── subtests.cpython-312.pyc
│   │   ├── terminal.cpython-312.pyc
│   │   ├── terminalprogress.cpython-312-pytest-9.2.0.pyc
│   │   ├── terminalprogress.cpython-312.pyc
│   │   ├── threadexception.cpython-312.pyc
│   │   ├── timing.cpython-312.pyc
│   │   ├── tmpdir.cpython-312.pyc
│   │   ├── tracemalloc.cpython-312.pyc
│   │   ├── unittest.cpython-312.pyc
│   │   ├── unraisableexception.cpython-312.pyc
│   │   ├── warning_types.cpython-312.pyc
│   │   └── warnings.cpython-312.pyc
│   ├── _code/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── code.cpython-312.pyc
│   │   │   └── source.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── code.py
│   │   └── source.py
│   ├── _io/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── pprint.cpython-312.pyc
│   │   │   ├── saferepr.cpython-312.pyc
│   │   │   ├── terminalwriter.cpython-312.pyc
│   │   │   └── wcwidth.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── pprint.py
│   │   ├── saferepr.py
│   │   ├── terminalwriter.py
│   │   └── wcwidth.py
│   ├── _py/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── error.cpython-312.pyc
│   │   │   └── path.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── error.py
│   │   └── path.py
│   ├── assertion/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _compare_any.cpython-312.pyc
│   │   │   ├── _compare_mapping.cpython-312.pyc
│   │   │   ├── _compare_sequence.cpython-312.pyc
│   │   │   ├── _compare_set.cpython-312.pyc
│   │   │   ├── _guards.cpython-312.pyc
│   │   │   ├── _typing.cpython-312.pyc
│   │   │   ├── compare_text.cpython-312.pyc
│   │   │   ├── highlight.cpython-312.pyc
│   │   │   ├── rewrite.cpython-312.pyc
│   │   │   ├── truncate.cpython-312.pyc
│   │   │   └── util.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── _compare_any.py
│   │   ├── _compare_mapping.py
│   │   ├── _compare_sequence.py
│   │   ├── _compare_set.py
│   │   ├── _guards.py
│   │   ├── _typing.py
│   │   ├── compare_text.py
│   │   ├── highlight.py
│   │   ├── rewrite.py
│   │   ├── truncate.py
│   │   └── util.py
│   ├── config/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── argparsing.cpython-312.pyc
│   │   │   ├── exceptions.cpython-312.pyc
│   │   │   └── findpaths.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── argparsing.py
│   │   ├── exceptions.py
│   │   └── findpaths.py
│   ├── mark/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── expression.cpython-312.pyc
│   │   │   └── structures.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── expression.py
│   │   └── structures.py
│   ├── __init__.py
│   ├── _argcomplete.py
│   ├── _version.py
│   ├── approx.py
│   ├── cacheprovider.py
│   ├── capture.py
│   ├── compat.py
│   ├── debugging.py
│   ├── deprecated.py
│   ├── doctest.py
│   ├── faulthandler.py
│   ├── fixtures.py
│   ├── freeze_support.py
│   ├── helpconfig.py
│   ├── hookspec.py
│   ├── junitxml.py
│   ├── legacypath.py
│   ├── logging.py
│   ├── main.py
│   ├── monkeypatch.py
│   ├── nodeid.py
│   ├── nodes.py
│   ├── outcomes.py
│   ├── pastebin.py
│   ├── pathlib.py
│   ├── py.typed
│   ├── pytester.py
│   ├── pytester_assertions.py
│   ├── python.py
│   ├── raises.py
│   ├── recwarn.py
│   ├── reports.py
│   ├── runner.py
│   ├── scope.py
│   ├── setuponly.py
│   ├── setupplan.py
│   ├── skipping.py
│   ├── stash.py
│   ├── stepwise.py
│   ├── subtests.py
│   ├── terminal.py
│   ├── terminalprogress.py
│   ├── threadexception.py
│   ├── timing.py
│   ├── tmpdir.py
│   ├── tracemalloc.py
│   ├── unittest.py
│   ├── unraisableexception.py
│   ├── warning_types.py
│   └── warnings.py
├── bin/
│   ├── py.test.exe
│   ├── pygmentize.exe
│   └── pytest.exe
├── cloudpickle/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── cloudpickle.cpython-312.pyc
│   │   └── cloudpickle_fast.cpython-312.pyc
│   ├── __init__.py
│   ├── cloudpickle.py
│   └── cloudpickle_fast.py
├── cloudpickle-3.1.3.dist-info/
│   ├── licenses/
│   │   └── LICENSE
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   └── WHEEL
├── colorama/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── ansi.cpython-312.pyc
│   │   ├── ansitowin32.cpython-312.pyc
│   │   ├── initialise.cpython-312.pyc
│   │   ├── win32.cpython-312.pyc
│   │   └── winterm.cpython-312.pyc
│   ├── tests/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── ansi_test.cpython-312.pyc
│   │   │   ├── ansitowin32_test.cpython-312.pyc
│   │   │   ├── initialise_test.cpython-312.pyc
│   │   │   ├── isatty_test.cpython-312.pyc
│   │   │   ├── utils.cpython-312.pyc
│   │   │   └── winterm_test.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── ansi_test.py
│   │   ├── ansitowin32_test.py
│   │   ├── initialise_test.py
│   │   ├── isatty_test.py
│   │   ├── utils.py
│   │   └── winterm_test.py
│   ├── __init__.py
│   ├── ansi.py
│   ├── ansitowin32.py
│   ├── initialise.py
│   ├── win32.py
│   └── winterm.py
├── colorama-0.4.6.dist-info/
│   ├── licenses/
│   │   └── LICENSE.txt
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   └── WHEEL
├── iniconfig/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── _parse.cpython-312.pyc
│   │   ├── _version.cpython-312.pyc
│   │   └── exceptions.cpython-312.pyc
│   ├── __init__.py
│   ├── _parse.py
│   ├── _version.py
│   ├── exceptions.py
│   └── py.typed
├── iniconfig-2.3.1.dist-info/
│   ├── licenses/
│   │   └── LICENSE
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   ├── top_level.txt
│   └── WHEEL
├── joblib/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── _cloudpickle_wrapper.cpython-312.pyc
│   │   ├── _dask.cpython-312.pyc
│   │   ├── _memmapping_reducer.cpython-312.pyc
│   │   ├── _multiprocessing_helpers.cpython-312.pyc
│   │   ├── _parallel_backends.cpython-312.pyc
│   │   ├── _store_backends.cpython-312.pyc
│   │   ├── _utils.cpython-312.pyc
│   │   ├── backports.cpython-312.pyc
│   │   ├── compressor.cpython-312.pyc
│   │   ├── disk.cpython-312.pyc
│   │   ├── executor.cpython-312.pyc
│   │   ├── func_inspect.cpython-312.pyc
│   │   ├── hashing.cpython-312.pyc
│   │   ├── logger.cpython-312.pyc
│   │   ├── memory.cpython-312.pyc
│   │   ├── numpy_pickle.cpython-312.pyc
│   │   ├── numpy_pickle_compat.cpython-312.pyc
│   │   ├── numpy_pickle_utils.cpython-312.pyc
│   │   ├── parallel.cpython-312.pyc
│   │   ├── pool.cpython-312.pyc
│   │   └── testing.cpython-312.pyc
│   ├── externals/
│   │   ├── __pycache__/
│   │   │   └── __init__.cpython-312.pyc
│   │   ├── loky/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _base.cpython-312.pyc
│   │   │   │   ├── cloudpickle_wrapper.cpython-312.pyc
│   │   │   │   ├── initializers.cpython-312.pyc
│   │   │   │   ├── process_executor.cpython-312.pyc
│   │   │   │   └── reusable_executor.cpython-312.pyc
│   │   │   ├── backend/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _posix_reduction.cpython-312.pyc
│   │   │   │   │   ├── _win_reduction.cpython-312.pyc
│   │   │   │   │   ├── context.cpython-312.pyc
│   │   │   │   │   ├── fork_exec.cpython-312.pyc
│   │   │   │   │   ├── popen_loky_posix.cpython-312.pyc
│   │   │   │   │   ├── popen_loky_win32.cpython-312.pyc
│   │   │   │   │   ├── process.cpython-312.pyc
│   │   │   │   │   ├── queues.cpython-312.pyc
│   │   │   │   │   ├── reduction.cpython-312.pyc
│   │   │   │   │   ├── resource_tracker.cpython-312.pyc
│   │   │   │   │   ├── spawn.cpython-312.pyc
│   │   │   │   │   ├── stdlib_py314_resource_tracker.cpython-312.pyc
│   │   │   │   │   ├── synchronize.cpython-312.pyc
│   │   │   │   │   └── utils.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _posix_reduction.py
│   │   │   │   ├── _win_reduction.py
│   │   │   │   ├── context.py
│   │   │   │   ├── fork_exec.py
│   │   │   │   ├── popen_loky_posix.py
│   │   │   │   ├── popen_loky_win32.py
│   │   │   │   ├── process.py
│   │   │   │   ├── queues.py
│   │   │   │   ├── reduction.py
│   │   │   │   ├── resource_tracker.py
│   │   │   │   ├── spawn.py
│   │   │   │   ├── stdlib_py314_resource_tracker.py
│   │   │   │   ├── synchronize.py
│   │   │   │   └── utils.py
│   │   │   ├── __init__.py
│   │   │   ├── _base.py
│   │   │   ├── cloudpickle_wrapper.py
│   │   │   ├── initializers.py
│   │   │   ├── process_executor.py
│   │   │   └── reusable_executor.py
│   │   └── __init__.py
│   ├── test/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── common.cpython-312.pyc
│   │   │   ├── test_backports.cpython-312.pyc
│   │   │   ├── test_cloudpickle_wrapper.cpython-312.pyc
│   │   │   ├── test_config.cpython-312.pyc
│   │   │   ├── test_dask.cpython-312.pyc
│   │   │   ├── test_disk.cpython-312.pyc
│   │   │   ├── test_func_inspect.cpython-312.pyc
│   │   │   ├── test_func_inspect_special_encoding.cpython-312.pyc
│   │   │   ├── test_hashing.cpython-312.pyc
│   │   │   ├── test_init.cpython-312.pyc
│   │   │   ├── test_logger.cpython-312.pyc
│   │   │   ├── test_memmapping.cpython-312.pyc
│   │   │   ├── test_memory.cpython-312.pyc
│   │   │   ├── test_memory_async.cpython-312.pyc
│   │   │   ├── test_missing_multiprocessing.cpython-312.pyc
│   │   │   ├── test_module.cpython-312.pyc
│   │   │   ├── test_numpy_pickle.cpython-312.pyc
│   │   │   ├── test_numpy_pickle_compat.cpython-312.pyc
│   │   │   ├── test_numpy_pickle_utils.cpython-312.pyc
│   │   │   ├── test_parallel.cpython-312.pyc
│   │   │   ├── test_store_backends.cpython-312.pyc
│   │   │   ├── test_testing.cpython-312.pyc
│   │   │   ├── test_utils.cpython-312.pyc
│   │   │   └── testutils.cpython-312.pyc
│   │   ├── data/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── create_numpy_pickle.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── create_numpy_pickle.py
│   │   │   ├── joblib_0.10.0_compressed_pickle_py27_np16.gz
│   │   │   ├── joblib_0.10.0_compressed_pickle_py27_np17.gz
│   │   │   ├── joblib_0.10.0_compressed_pickle_py33_np18.gz
│   │   │   ├── joblib_0.10.0_compressed_pickle_py34_np19.gz
│   │   │   ├── joblib_0.10.0_compressed_pickle_py35_np19.gz
│   │   │   ├── joblib_0.10.0_pickle_py27_np17.pkl
│   │   │   ├── joblib_0.10.0_pickle_py27_np17.pkl.bz2
│   │   │   ├── joblib_0.10.0_pickle_py27_np17.pkl.gzip
│   │   │   ├── joblib_0.10.0_pickle_py27_np17.pkl.lzma
│   │   │   ├── joblib_0.10.0_pickle_py27_np17.pkl.xz
│   │   │   ├── joblib_0.10.0_pickle_py33_np18.pkl
│   │   │   ├── joblib_0.10.0_pickle_py33_np18.pkl.bz2
│   │   │   ├── joblib_0.10.0_pickle_py33_np18.pkl.gzip
│   │   │   ├── joblib_0.10.0_pickle_py33_np18.pkl.lzma
│   │   │   ├── joblib_0.10.0_pickle_py33_np18.pkl.xz
│   │   │   ├── joblib_0.10.0_pickle_py34_np19.pkl
│   │   │   ├── joblib_0.10.0_pickle_py34_np19.pkl.bz2
│   │   │   ├── joblib_0.10.0_pickle_py34_np19.pkl.gzip
│   │   │   ├── joblib_0.10.0_pickle_py34_np19.pkl.lzma
│   │   │   ├── joblib_0.10.0_pickle_py34_np19.pkl.xz
│   │   │   ├── joblib_0.10.0_pickle_py35_np19.pkl
│   │   │   ├── joblib_0.10.0_pickle_py35_np19.pkl.bz2
│   │   │   ├── joblib_0.10.0_pickle_py35_np19.pkl.gzip
│   │   │   ├── joblib_0.10.0_pickle_py35_np19.pkl.lzma
│   │   │   ├── joblib_0.10.0_pickle_py35_np19.pkl.xz
│   │   │   ├── joblib_0.11.0_compressed_pickle_py36_np111.gz
│   │   │   ├── joblib_0.11.0_pickle_py36_np111.pkl
│   │   │   ├── joblib_0.11.0_pickle_py36_np111.pkl.bz2
│   │   │   ├── joblib_0.11.0_pickle_py36_np111.pkl.gzip
│   │   │   ├── joblib_0.11.0_pickle_py36_np111.pkl.lzma
│   │   │   ├── joblib_0.11.0_pickle_py36_np111.pkl.xz
│   │   │   ├── joblib_0.8.4_compressed_pickle_py27_np17.gz
│   │   │   ├── joblib_0.9.2_compressed_pickle_py27_np16.gz
│   │   │   ├── joblib_0.9.2_compressed_pickle_py27_np17.gz
│   │   │   ├── joblib_0.9.2_compressed_pickle_py34_np19.gz
│   │   │   ├── joblib_0.9.2_compressed_pickle_py35_np19.gz
│   │   │   ├── joblib_0.9.2_pickle_py27_np16.pkl
│   │   │   ├── joblib_0.9.2_pickle_py27_np16.pkl_01.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np16.pkl_02.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np16.pkl_03.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np16.pkl_04.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np17.pkl
│   │   │   ├── joblib_0.9.2_pickle_py27_np17.pkl_01.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np17.pkl_02.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np17.pkl_03.npy
│   │   │   ├── joblib_0.9.2_pickle_py27_np17.pkl_04.npy
│   │   │   ├── joblib_0.9.2_pickle_py33_np18.pkl
│   │   │   ├── joblib_0.9.2_pickle_py33_np18.pkl_01.npy
│   │   │   ├── joblib_0.9.2_pickle_py33_np18.pkl_02.npy
│   │   │   ├── joblib_0.9.2_pickle_py33_np18.pkl_03.npy
│   │   │   ├── joblib_0.9.2_pickle_py33_np18.pkl_04.npy
│   │   │   ├── joblib_0.9.2_pickle_py34_np19.pkl
│   │   │   ├── joblib_0.9.2_pickle_py34_np19.pkl_01.npy
│   │   │   ├── joblib_0.9.2_pickle_py34_np19.pkl_02.npy
│   │   │   ├── joblib_0.9.2_pickle_py34_np19.pkl_03.npy
│   │   │   ├── joblib_0.9.2_pickle_py34_np19.pkl_04.npy
│   │   │   ├── joblib_0.9.2_pickle_py35_np19.pkl
│   │   │   ├── joblib_0.9.2_pickle_py35_np19.pkl_01.npy
│   │   │   ├── joblib_0.9.2_pickle_py35_np19.pkl_02.npy
│   │   │   ├── joblib_0.9.2_pickle_py35_np19.pkl_03.npy
│   │   │   ├── joblib_0.9.2_pickle_py35_np19.pkl_04.npy
│   │   │   ├── joblib_0.9.4.dev0_compressed_cache_size_pickle_py35_np19.gz
│   │   │   ├── joblib_0.9.4.dev0_compressed_cache_size_pickle_py35_np19.gz_01.npy.z
│   │   │   ├── joblib_0.9.4.dev0_compressed_cache_size_pickle_py35_np19.gz_02.npy.z
│   │   │   └── joblib_0.9.4.dev0_compressed_cache_size_pickle_py35_np19.gz_03.npy.z
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── test_backports.py
│   │   ├── test_cloudpickle_wrapper.py
│   │   ├── test_config.py
│   │   ├── test_dask.py
│   │   ├── test_disk.py
│   │   ├── test_func_inspect.py
│   │   ├── test_func_inspect_special_encoding.py
│   │   ├── test_hashing.py
│   │   ├── test_init.py
│   │   ├── test_logger.py
│   │   ├── test_memmapping.py
│   │   ├── test_memory.py
│   │   ├── test_memory_async.py
│   │   ├── test_missing_multiprocessing.py
│   │   ├── test_module.py
│   │   ├── test_numpy_pickle.py
│   │   ├── test_numpy_pickle_compat.py
│   │   ├── test_numpy_pickle_utils.py
│   │   ├── test_parallel.py
│   │   ├── test_store_backends.py
│   │   ├── test_testing.py
│   │   ├── test_utils.py
│   │   └── testutils.py
│   ├── __init__.py
│   ├── _cloudpickle_wrapper.py
│   ├── _dask.py
│   ├── _memmapping_reducer.py
│   ├── _multiprocessing_helpers.py
│   ├── _parallel_backends.py
│   ├── _store_backends.py
│   ├── _utils.py
│   ├── backports.py
│   ├── compressor.py
│   ├── disk.py
│   ├── executor.py
│   ├── func_inspect.py
│   ├── hashing.py
│   ├── logger.py
│   ├── memory.py
│   ├── numpy_pickle.py
│   ├── numpy_pickle_compat.py
│   ├── numpy_pickle_utils.py
│   ├── parallel.py
│   ├── pool.py
│   └── testing.py
├── joblib-1.6.0.dist-info/
│   ├── licenses/
│   │   └── LICENSE.txt
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   ├── top_level.txt
│   └── WHEEL
├── packaging/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── _elffile.cpython-312.pyc
│   │   ├── _manylinux.cpython-312.pyc
│   │   ├── _musllinux.cpython-312.pyc
│   │   ├── _parser.cpython-312.pyc
│   │   ├── _ranges.cpython-312.pyc
│   │   ├── _structures.cpython-312.pyc
│   │   ├── _tokenizer.cpython-312.pyc
│   │   ├── dependency_groups.cpython-312.pyc
│   │   ├── direct_url.cpython-312.pyc
│   │   ├── errors.cpython-312.pyc
│   │   ├── markers.cpython-312.pyc
│   │   ├── metadata.cpython-312.pyc
│   │   ├── pylock.cpython-312.pyc
│   │   ├── ranges.cpython-312.pyc
│   │   ├── requirements.cpython-312.pyc
│   │   ├── specifiers.cpython-312.pyc
│   │   ├── tags.cpython-312.pyc
│   │   ├── utils.cpython-312.pyc
│   │   └── version.cpython-312.pyc
│   ├── licenses/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   └── _spdx.cpython-312.pyc
│   │   ├── __init__.py
│   │   └── _spdx.py
│   ├── __init__.py
│   ├── _elffile.py
│   ├── _manylinux.py
│   ├── _musllinux.py
│   ├── _parser.py
│   ├── _ranges.py
│   ├── _structures.py
│   ├── _tokenizer.py
│   ├── dependency_groups.py
│   ├── direct_url.py
│   ├── errors.py
│   ├── markers.py
│   ├── metadata.py
│   ├── py.typed
│   ├── pylock.py
│   ├── ranges.py
│   ├── requirements.py
│   ├── specifiers.py
│   ├── tags.py
│   ├── utils.py
│   └── version.py
├── packaging-26.4.dist-info/
│   ├── licenses/
│   │   ├── LICENSE
│   │   ├── LICENSE.APACHE
│   │   └── LICENSE.BSD
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   └── WHEEL
├── pluggy/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── _caller.cpython-312.pyc
│   │   ├── _callers.cpython-312.pyc
│   │   ├── _compat.cpython-312.pyc
│   │   ├── _config.cpython-312.pyc
│   │   ├── _decorators.cpython-312.pyc
│   │   ├── _execution.cpython-312.pyc
│   │   ├── _hooks.cpython-312.pyc
│   │   ├── _impl.cpython-312.pyc
│   │   ├── _manager.cpython-312.pyc
│   │   ├── _result.cpython-312.pyc
│   │   ├── _tracing.cpython-312.pyc
│   │   └── _warnings.cpython-312.pyc
│   ├── __init__.py
│   ├── _caller.py
│   ├── _callers.py
│   ├── _compat.py
│   ├── _config.py
│   ├── _decorators.py
│   ├── _execution.py
│   ├── _hooks.py
│   ├── _impl.py
│   ├── _manager.py
│   ├── _result.py
│   ├── _tracing.py
│   ├── _warnings.py
│   └── py.typed
├── pluggy-1.7.0.dist-info/
│   ├── licenses/
│   │   └── LICENSE
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   ├── top_level.txt
│   └── WHEEL
├── pygments/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── __main__.cpython-312.pyc
│   │   ├── cmdline.cpython-312.pyc
│   │   ├── console.cpython-312.pyc
│   │   ├── filter.cpython-312.pyc
│   │   ├── formatter.cpython-312.pyc
│   │   ├── lexer.cpython-312.pyc
│   │   ├── modeline.cpython-312.pyc
│   │   ├── plugin.cpython-312.pyc
│   │   ├── regexopt.cpython-312.pyc
│   │   ├── scanner.cpython-312.pyc
│   │   ├── sphinxext.cpython-312.pyc
│   │   ├── style.cpython-312.pyc
│   │   ├── token.cpython-312.pyc
│   │   ├── unistring.cpython-312.pyc
│   │   └── util.cpython-312.pyc
│   ├── filters/
│   │   ├── __pycache__/
│   │   │   └── __init__.cpython-312.pyc
│   │   └── __init__.py
│   ├── formatters/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _mapping.cpython-312.pyc
│   │   │   ├── bbcode.cpython-312.pyc
│   │   │   ├── groff.cpython-312.pyc
│   │   │   ├── html.cpython-312.pyc
│   │   │   ├── img.cpython-312.pyc
│   │   │   ├── irc.cpython-312.pyc
│   │   │   ├── latex.cpython-312.pyc
│   │   │   ├── other.cpython-312.pyc
│   │   │   ├── pangomarkup.cpython-312.pyc
│   │   │   ├── rtf.cpython-312.pyc
│   │   │   ├── svg.cpython-312.pyc
│   │   │   ├── terminal.cpython-312.pyc
│   │   │   └── terminal256.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── _mapping.py
│   │   ├── bbcode.py
│   │   ├── groff.py
│   │   ├── html.py
│   │   ├── img.py
│   │   ├── irc.py
│   │   ├── latex.py
│   │   ├── other.py
│   │   ├── pangomarkup.py
│   │   ├── rtf.py
│   │   ├── svg.py
│   │   ├── terminal.py
│   │   └── terminal256.py
│   ├── lexers/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _ada_builtins.cpython-312.pyc
│   │   │   ├── _asy_builtins.cpython-312.pyc
│   │   │   ├── _cl_builtins.cpython-312.pyc
│   │   │   ├── _cocoa_builtins.cpython-312.pyc
│   │   │   ├── _csound_builtins.cpython-312.pyc
│   │   │   ├── _css_builtins.cpython-312.pyc
│   │   │   ├── _googlesql_builtins.cpython-312.pyc
│   │   │   ├── _julia_builtins.cpython-312.pyc
│   │   │   ├── _lasso_builtins.cpython-312.pyc
│   │   │   ├── _lilypond_builtins.cpython-312.pyc
│   │   │   ├── _lua_builtins.cpython-312.pyc
│   │   │   ├── _luau_builtins.cpython-312.pyc
│   │   │   ├── _mapping.cpython-312.pyc
│   │   │   ├── _mql_builtins.cpython-312.pyc
│   │   │   ├── _mysql_builtins.cpython-312.pyc
│   │   │   ├── _openedge_builtins.cpython-312.pyc
│   │   │   ├── _php_builtins.cpython-312.pyc
│   │   │   ├── _postgres_builtins.cpython-312.pyc
│   │   │   ├── _qlik_builtins.cpython-312.pyc
│   │   │   ├── _scheme_builtins.cpython-312.pyc
│   │   │   ├── _scilab_builtins.cpython-312.pyc
│   │   │   ├── _sourcemod_builtins.cpython-312.pyc
│   │   │   ├── _sql_builtins.cpython-312.pyc
│   │   │   ├── _stan_builtins.cpython-312.pyc
│   │   │   ├── _stata_builtins.cpython-312.pyc
│   │   │   ├── _tsql_builtins.cpython-312.pyc
│   │   │   ├── _usd_builtins.cpython-312.pyc
│   │   │   ├── _vbscript_builtins.cpython-312.pyc
│   │   │   ├── _vim_builtins.cpython-312.pyc
│   │   │   ├── actionscript.cpython-312.pyc
│   │   │   ├── ada.cpython-312.pyc
│   │   │   ├── agile.cpython-312.pyc
│   │   │   ├── algebra.cpython-312.pyc
│   │   │   ├── ambient.cpython-312.pyc
│   │   │   ├── amdgpu.cpython-312.pyc
│   │   │   ├── ampl.cpython-312.pyc
│   │   │   ├── apdlexer.cpython-312.pyc
│   │   │   ├── apl.cpython-312.pyc
│   │   │   ├── archetype.cpython-312.pyc
│   │   │   ├── arrow.cpython-312.pyc
│   │   │   ├── arturo.cpython-312.pyc
│   │   │   ├── asc.cpython-312.pyc
│   │   │   ├── asm.cpython-312.pyc
│   │   │   ├── asn1.cpython-312.pyc
│   │   │   ├── automation.cpython-312.pyc
│   │   │   ├── bare.cpython-312.pyc
│   │   │   ├── basic.cpython-312.pyc
│   │   │   ├── bdd.cpython-312.pyc
│   │   │   ├── berry.cpython-312.pyc
│   │   │   ├── bibtex.cpython-312.pyc
│   │   │   ├── bitbake.cpython-312.pyc
│   │   │   ├── blueprint.cpython-312.pyc
│   │   │   ├── boa.cpython-312.pyc
│   │   │   ├── bqn.cpython-312.pyc
│   │   │   ├── business.cpython-312.pyc
│   │   │   ├── c_cpp.cpython-312.pyc
│   │   │   ├── c_like.cpython-312.pyc
│   │   │   ├── capnproto.cpython-312.pyc
│   │   │   ├── carbon.cpython-312.pyc
│   │   │   ├── cddl.cpython-312.pyc
│   │   │   ├── cel.cpython-312.pyc
│   │   │   ├── chapel.cpython-312.pyc
│   │   │   ├── clean.cpython-312.pyc
│   │   │   ├── codeql.cpython-312.pyc
│   │   │   ├── comal.cpython-312.pyc
│   │   │   ├── compiled.cpython-312.pyc
│   │   │   ├── configs.cpython-312.pyc
│   │   │   ├── console.cpython-312.pyc
│   │   │   ├── cplint.cpython-312.pyc
│   │   │   ├── crystal.cpython-312.pyc
│   │   │   ├── csound.cpython-312.pyc
│   │   │   ├── css.cpython-312.pyc
│   │   │   ├── d.cpython-312.pyc
│   │   │   ├── dalvik.cpython-312.pyc
│   │   │   ├── data.cpython-312.pyc
│   │   │   ├── dax.cpython-312.pyc
│   │   │   ├── devicetree.cpython-312.pyc
│   │   │   ├── diff.cpython-312.pyc
│   │   │   ├── dns.cpython-312.pyc
│   │   │   ├── dotnet.cpython-312.pyc
│   │   │   ├── dsls.cpython-312.pyc
│   │   │   ├── dylan.cpython-312.pyc
│   │   │   ├── ecl.cpython-312.pyc
│   │   │   ├── eiffel.cpython-312.pyc
│   │   │   ├── elm.cpython-312.pyc
│   │   │   ├── elpi.cpython-312.pyc
│   │   │   ├── email.cpython-312.pyc
│   │   │   ├── erlang.cpython-312.pyc
│   │   │   ├── esoteric.cpython-312.pyc
│   │   │   ├── ezhil.cpython-312.pyc
│   │   │   ├── factor.cpython-312.pyc
│   │   │   ├── fantom.cpython-312.pyc
│   │   │   ├── felix.cpython-312.pyc
│   │   │   ├── fift.cpython-312.pyc
│   │   │   ├── floscript.cpython-312.pyc
│   │   │   ├── forth.cpython-312.pyc
│   │   │   ├── fortran.cpython-312.pyc
│   │   │   ├── foxpro.cpython-312.pyc
│   │   │   ├── freefem.cpython-312.pyc
│   │   │   ├── func.cpython-312.pyc
│   │   │   ├── functional.cpython-312.pyc
│   │   │   ├── futhark.cpython-312.pyc
│   │   │   ├── gcodelexer.cpython-312.pyc
│   │   │   ├── gdscript.cpython-312.pyc
│   │   │   ├── gleam.cpython-312.pyc
│   │   │   ├── go.cpython-312.pyc
│   │   │   ├── grammar_notation.cpython-312.pyc
│   │   │   ├── graph.cpython-312.pyc
│   │   │   ├── graphics.cpython-312.pyc
│   │   │   ├── graphql.cpython-312.pyc
│   │   │   ├── graphviz.cpython-312.pyc
│   │   │   ├── gsql.cpython-312.pyc
│   │   │   ├── hare.cpython-312.pyc
│   │   │   ├── haskell.cpython-312.pyc
│   │   │   ├── haxe.cpython-312.pyc
│   │   │   ├── hdl.cpython-312.pyc
│   │   │   ├── hexdump.cpython-312.pyc
│   │   │   ├── html.cpython-312.pyc
│   │   │   ├── idl.cpython-312.pyc
│   │   │   ├── igor.cpython-312.pyc
│   │   │   ├── inferno.cpython-312.pyc
│   │   │   ├── installers.cpython-312.pyc
│   │   │   ├── int_fiction.cpython-312.pyc
│   │   │   ├── iolang.cpython-312.pyc
│   │   │   ├── j.cpython-312.pyc
│   │   │   ├── javascript.cpython-312.pyc
│   │   │   ├── jmespath.cpython-312.pyc
│   │   │   ├── jslt.cpython-312.pyc
│   │   │   ├── json5.cpython-312.pyc
│   │   │   ├── jsonnet.cpython-312.pyc
│   │   │   ├── jsx.cpython-312.pyc
│   │   │   ├── julia.cpython-312.pyc
│   │   │   ├── jvm.cpython-312.pyc
│   │   │   ├── kuin.cpython-312.pyc
│   │   │   ├── kusto.cpython-312.pyc
│   │   │   ├── ldap.cpython-312.pyc
│   │   │   ├── lean.cpython-312.pyc
│   │   │   ├── lilypond.cpython-312.pyc
│   │   │   ├── lisp.cpython-312.pyc
│   │   │   ├── macaulay2.cpython-312.pyc
│   │   │   ├── make.cpython-312.pyc
│   │   │   ├── maple.cpython-312.pyc
│   │   │   ├── markup.cpython-312.pyc
│   │   │   ├── math.cpython-312.pyc
│   │   │   ├── matlab.cpython-312.pyc
│   │   │   ├── maxima.cpython-312.pyc
│   │   │   ├── meson.cpython-312.pyc
│   │   │   ├── mime.cpython-312.pyc
│   │   │   ├── minecraft.cpython-312.pyc
│   │   │   ├── mips.cpython-312.pyc
│   │   │   ├── ml.cpython-312.pyc
│   │   │   ├── modeling.cpython-312.pyc
│   │   │   ├── modula2.cpython-312.pyc
│   │   │   ├── mojo.cpython-312.pyc
│   │   │   ├── monte.cpython-312.pyc
│   │   │   ├── mosel.cpython-312.pyc
│   │   │   ├── ncl.cpython-312.pyc
│   │   │   ├── nimrod.cpython-312.pyc
│   │   │   ├── nit.cpython-312.pyc
│   │   │   ├── nix.cpython-312.pyc
│   │   │   ├── numbair.cpython-312.pyc
│   │   │   ├── oberon.cpython-312.pyc
│   │   │   ├── objective.cpython-312.pyc
│   │   │   ├── ooc.cpython-312.pyc
│   │   │   ├── openscad.cpython-312.pyc
│   │   │   ├── other.cpython-312.pyc
│   │   │   ├── parasail.cpython-312.pyc
│   │   │   ├── parsers.cpython-312.pyc
│   │   │   ├── pascal.cpython-312.pyc
│   │   │   ├── pawn.cpython-312.pyc
│   │   │   ├── pddl.cpython-312.pyc
│   │   │   ├── perl.cpython-312.pyc
│   │   │   ├── phix.cpython-312.pyc
│   │   │   ├── php.cpython-312.pyc
│   │   │   ├── pointless.cpython-312.pyc
│   │   │   ├── pony.cpython-312.pyc
│   │   │   ├── praat.cpython-312.pyc
│   │   │   ├── procfile.cpython-312.pyc
│   │   │   ├── prolog.cpython-312.pyc
│   │   │   ├── promql.cpython-312.pyc
│   │   │   ├── prql.cpython-312.pyc
│   │   │   ├── ptx.cpython-312.pyc
│   │   │   ├── purescript.cpython-312.pyc
│   │   │   ├── python.cpython-312.pyc
│   │   │   ├── q.cpython-312.pyc
│   │   │   ├── qlik.cpython-312.pyc
│   │   │   ├── qvt.cpython-312.pyc
│   │   │   ├── r.cpython-312.pyc
│   │   │   ├── rdf.cpython-312.pyc
│   │   │   ├── rebol.cpython-312.pyc
│   │   │   ├── rego.cpython-312.pyc
│   │   │   ├── rell.cpython-312.pyc
│   │   │   ├── resource.cpython-312.pyc
│   │   │   ├── ride.cpython-312.pyc
│   │   │   ├── rita.cpython-312.pyc
│   │   │   ├── rnc.cpython-312.pyc
│   │   │   ├── roboconf.cpython-312.pyc
│   │   │   ├── robotframework.cpython-312.pyc
│   │   │   ├── ruby.cpython-312.pyc
│   │   │   ├── rust.cpython-312.pyc
│   │   │   ├── sas.cpython-312.pyc
│   │   │   ├── savi.cpython-312.pyc
│   │   │   ├── scdoc.cpython-312.pyc
│   │   │   ├── scripting.cpython-312.pyc
│   │   │   ├── sgf.cpython-312.pyc
│   │   │   ├── shell.cpython-312.pyc
│   │   │   ├── sieve.cpython-312.pyc
│   │   │   ├── slash.cpython-312.pyc
│   │   │   ├── smalltalk.cpython-312.pyc
│   │   │   ├── smithy.cpython-312.pyc
│   │   │   ├── smv.cpython-312.pyc
│   │   │   ├── snobol.cpython-312.pyc
│   │   │   ├── solidity.cpython-312.pyc
│   │   │   ├── soong.cpython-312.pyc
│   │   │   ├── sophia.cpython-312.pyc
│   │   │   ├── special.cpython-312.pyc
│   │   │   ├── spice.cpython-312.pyc
│   │   │   ├── sql.cpython-312.pyc
│   │   │   ├── srcinfo.cpython-312.pyc
│   │   │   ├── stata.cpython-312.pyc
│   │   │   ├── supercollider.cpython-312.pyc
│   │   │   ├── tablegen.cpython-312.pyc
│   │   │   ├── tact.cpython-312.pyc
│   │   │   ├── tal.cpython-312.pyc
│   │   │   ├── tcl.cpython-312.pyc
│   │   │   ├── teal.cpython-312.pyc
│   │   │   ├── templates.cpython-312.pyc
│   │   │   ├── teraterm.cpython-312.pyc
│   │   │   ├── testing.cpython-312.pyc
│   │   │   ├── text.cpython-312.pyc
│   │   │   ├── textedit.cpython-312.pyc
│   │   │   ├── textfmts.cpython-312.pyc
│   │   │   ├── theorem.cpython-312.pyc
│   │   │   ├── thingsdb.cpython-312.pyc
│   │   │   ├── tlb.cpython-312.pyc
│   │   │   ├── tls.cpython-312.pyc
│   │   │   ├── tnt.cpython-312.pyc
│   │   │   ├── trafficscript.cpython-312.pyc
│   │   │   ├── typoscript.cpython-312.pyc
│   │   │   ├── typst.cpython-312.pyc
│   │   │   ├── ul4.cpython-312.pyc
│   │   │   ├── unicon.cpython-312.pyc
│   │   │   ├── urbi.cpython-312.pyc
│   │   │   ├── usd.cpython-312.pyc
│   │   │   ├── varnish.cpython-312.pyc
│   │   │   ├── verification.cpython-312.pyc
│   │   │   ├── verifpal.cpython-312.pyc
│   │   │   ├── vip.cpython-312.pyc
│   │   │   ├── vyper.cpython-312.pyc
│   │   │   ├── web.cpython-312.pyc
│   │   │   ├── webassembly.cpython-312.pyc
│   │   │   ├── webidl.cpython-312.pyc
│   │   │   ├── webmisc.cpython-312.pyc
│   │   │   ├── wgsl.cpython-312.pyc
│   │   │   ├── whiley.cpython-312.pyc
│   │   │   ├── wowtoc.cpython-312.pyc
│   │   │   ├── wren.cpython-312.pyc
│   │   │   ├── x10.cpython-312.pyc
│   │   │   ├── xorg.cpython-312.pyc
│   │   │   ├── yang.cpython-312.pyc
│   │   │   ├── yara.cpython-312.pyc
│   │   │   └── zig.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── _ada_builtins.py
│   │   ├── _asy_builtins.py
│   │   ├── _cl_builtins.py
│   │   ├── _cocoa_builtins.py
│   │   ├── _csound_builtins.py
│   │   ├── _css_builtins.py
│   │   ├── _googlesql_builtins.py
│   │   ├── _julia_builtins.py
│   │   ├── _lasso_builtins.py
│   │   ├── _lilypond_builtins.py
│   │   ├── _lua_builtins.py
│   │   ├── _luau_builtins.py
│   │   ├── _mapping.py
│   │   ├── _mql_builtins.py
│   │   ├── _mysql_builtins.py
│   │   ├── _openedge_builtins.py
│   │   ├── _php_builtins.py
│   │   ├── _postgres_builtins.py
│   │   ├── _qlik_builtins.py
│   │   ├── _scheme_builtins.py
│   │   ├── _scilab_builtins.py
│   │   ├── _sourcemod_builtins.py
│   │   ├── _sql_builtins.py
│   │   ├── _stan_builtins.py
│   │   ├── _stata_builtins.py
│   │   ├── _tsql_builtins.py
│   │   ├── _usd_builtins.py
│   │   ├── _vbscript_builtins.py
│   │   ├── _vim_builtins.py
│   │   ├── actionscript.py
│   │   ├── ada.py
│   │   ├── agile.py
│   │   ├── algebra.py
│   │   ├── ambient.py
│   │   ├── amdgpu.py
│   │   ├── ampl.py
│   │   ├── apdlexer.py
│   │   ├── apl.py
│   │   ├── archetype.py
│   │   ├── arrow.py
│   │   ├── arturo.py
│   │   ├── asc.py
│   │   ├── asm.py
│   │   ├── asn1.py
│   │   ├── automation.py
│   │   ├── bare.py
│   │   ├── basic.py
│   │   ├── bdd.py
│   │   ├── berry.py
│   │   ├── bibtex.py
│   │   ├── bitbake.py
│   │   ├── blueprint.py
│   │   ├── boa.py
│   │   ├── bqn.py
│   │   ├── business.py
│   │   ├── c_cpp.py
│   │   ├── c_like.py
│   │   ├── capnproto.py
│   │   ├── carbon.py
│   │   ├── cddl.py
│   │   ├── cel.py
│   │   ├── chapel.py
│   │   ├── clean.py
│   │   ├── codeql.py
│   │   ├── comal.py
│   │   ├── compiled.py
│   │   ├── configs.py
│   │   ├── console.py
│   │   ├── cplint.py
│   │   ├── crystal.py
│   │   ├── csound.py
│   │   ├── css.py
│   │   ├── d.py
│   │   ├── dalvik.py
│   │   ├── data.py
│   │   ├── dax.py
│   │   ├── devicetree.py
│   │   ├── diff.py
│   │   ├── dns.py
│   │   ├── dotnet.py
│   │   ├── dsls.py
│   │   ├── dylan.py
│   │   ├── ecl.py
│   │   ├── eiffel.py
│   │   ├── elm.py
│   │   ├── elpi.py
│   │   ├── email.py
│   │   ├── erlang.py
│   │   ├── esoteric.py
│   │   ├── ezhil.py
│   │   ├── factor.py
│   │   ├── fantom.py
│   │   ├── felix.py
│   │   ├── fift.py
│   │   ├── floscript.py
│   │   ├── forth.py
│   │   ├── fortran.py
│   │   ├── foxpro.py
│   │   ├── freefem.py
│   │   ├── func.py
│   │   ├── functional.py
│   │   ├── futhark.py
│   │   ├── gcodelexer.py
│   │   ├── gdscript.py
│   │   ├── gleam.py
│   │   ├── go.py
│   │   ├── grammar_notation.py
│   │   ├── graph.py
│   │   ├── graphics.py
│   │   ├── graphql.py
│   │   ├── graphviz.py
│   │   ├── gsql.py
│   │   ├── hare.py
│   │   ├── haskell.py
│   │   ├── haxe.py
│   │   ├── hdl.py
│   │   ├── hexdump.py
│   │   ├── html.py
│   │   ├── idl.py
│   │   ├── igor.py
│   │   ├── inferno.py
│   │   ├── installers.py
│   │   ├── int_fiction.py
│   │   ├── iolang.py
│   │   ├── j.py
│   │   ├── javascript.py
│   │   ├── jmespath.py
│   │   ├── jslt.py
│   │   ├── json5.py
│   │   ├── jsonnet.py
│   │   ├── jsx.py
│   │   ├── julia.py
│   │   ├── jvm.py
│   │   ├── kuin.py
│   │   ├── kusto.py
│   │   ├── ldap.py
│   │   ├── lean.py
│   │   ├── lilypond.py
│   │   ├── lisp.py
│   │   ├── macaulay2.py
│   │   ├── make.py
│   │   ├── maple.py
│   │   ├── markup.py
│   │   ├── math.py
│   │   ├── matlab.py
│   │   ├── maxima.py
│   │   ├── meson.py
│   │   ├── mime.py
│   │   ├── minecraft.py
│   │   ├── mips.py
│   │   ├── ml.py
│   │   ├── modeling.py
│   │   ├── modula2.py
│   │   ├── mojo.py
│   │   ├── monte.py
│   │   ├── mosel.py
│   │   ├── ncl.py
│   │   ├── nimrod.py
│   │   ├── nit.py
│   │   ├── nix.py
│   │   ├── numbair.py
│   │   ├── oberon.py
│   │   ├── objective.py
│   │   ├── ooc.py
│   │   ├── openscad.py
│   │   ├── other.py
│   │   ├── parasail.py
│   │   ├── parsers.py
│   │   ├── pascal.py
│   │   ├── pawn.py
│   │   ├── pddl.py
│   │   ├── perl.py
│   │   ├── phix.py
│   │   ├── php.py
│   │   ├── pointless.py
│   │   ├── pony.py
│   │   ├── praat.py
│   │   ├── procfile.py
│   │   ├── prolog.py
│   │   ├── promql.py
│   │   ├── prql.py
│   │   ├── ptx.py
│   │   ├── purescript.py
│   │   ├── python.py
│   │   ├── q.py
│   │   ├── qlik.py
│   │   ├── qvt.py
│   │   ├── r.py
│   │   ├── rdf.py
│   │   ├── rebol.py
│   │   ├── rego.py
│   │   ├── rell.py
│   │   ├── resource.py
│   │   ├── ride.py
│   │   ├── rita.py
│   │   ├── rnc.py
│   │   ├── roboconf.py
│   │   ├── robotframework.py
│   │   ├── ruby.py
│   │   ├── rust.py
│   │   ├── sas.py
│   │   ├── savi.py
│   │   ├── scdoc.py
│   │   ├── scripting.py
│   │   ├── sgf.py
│   │   ├── shell.py
│   │   ├── sieve.py
│   │   ├── slash.py
│   │   ├── smalltalk.py
│   │   ├── smithy.py
│   │   ├── smv.py
│   │   ├── snobol.py
│   │   ├── solidity.py
│   │   ├── soong.py
│   │   ├── sophia.py
│   │   ├── special.py
│   │   ├── spice.py
│   │   ├── sql.py
│   │   ├── srcinfo.py
│   │   ├── stata.py
│   │   ├── supercollider.py
│   │   ├── tablegen.py
│   │   ├── tact.py
│   │   ├── tal.py
│   │   ├── tcl.py
│   │   ├── teal.py
│   │   ├── templates.py
│   │   ├── teraterm.py
│   │   ├── testing.py
│   │   ├── text.py
│   │   ├── textedit.py
│   │   ├── textfmts.py
│   │   ├── theorem.py
│   │   ├── thingsdb.py
│   │   ├── tlb.py
│   │   ├── tls.py
│   │   ├── tnt.py
│   │   ├── trafficscript.py
│   │   ├── typoscript.py
│   │   ├── typst.py
│   │   ├── ul4.py
│   │   ├── unicon.py
│   │   ├── urbi.py
│   │   ├── usd.py
│   │   ├── varnish.py
│   │   ├── verification.py
│   │   ├── verifpal.py
│   │   ├── vip.py
│   │   ├── vyper.py
│   │   ├── web.py
│   │   ├── webassembly.py
│   │   ├── webidl.py
│   │   ├── webmisc.py
│   │   ├── wgsl.py
│   │   ├── whiley.py
│   │   ├── wowtoc.py
│   │   ├── wren.py
│   │   ├── x10.py
│   │   ├── xorg.py
│   │   ├── yang.py
│   │   ├── yara.py
│   │   └── zig.py
│   ├── styles/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _mapping.cpython-312.pyc
│   │   │   ├── abap.cpython-312.pyc
│   │   │   ├── algol.cpython-312.pyc
│   │   │   ├── algol_nu.cpython-312.pyc
│   │   │   ├── arduino.cpython-312.pyc
│   │   │   ├── autumn.cpython-312.pyc
│   │   │   ├── borland.cpython-312.pyc
│   │   │   ├── bw.cpython-312.pyc
│   │   │   ├── coffee.cpython-312.pyc
│   │   │   ├── colorful.cpython-312.pyc
│   │   │   ├── default.cpython-312.pyc
│   │   │   ├── dracula.cpython-312.pyc
│   │   │   ├── emacs.cpython-312.pyc
│   │   │   ├── friendly.cpython-312.pyc
│   │   │   ├── friendly_grayscale.cpython-312.pyc
│   │   │   ├── fruity.cpython-312.pyc
│   │   │   ├── gh_dark.cpython-312.pyc
│   │   │   ├── gruvbox.cpython-312.pyc
│   │   │   ├── igor.cpython-312.pyc
│   │   │   ├── inkpot.cpython-312.pyc
│   │   │   ├── lightbulb.cpython-312.pyc
│   │   │   ├── lilypond.cpython-312.pyc
│   │   │   ├── lovelace.cpython-312.pyc
│   │   │   ├── manni.cpython-312.pyc
│   │   │   ├── material.cpython-312.pyc
│   │   │   ├── monokai.cpython-312.pyc
│   │   │   ├── murphy.cpython-312.pyc
│   │   │   ├── native.cpython-312.pyc
│   │   │   ├── night_owl.cpython-312.pyc
│   │   │   ├── nord.cpython-312.pyc
│   │   │   ├── onedark.cpython-312.pyc
│   │   │   ├── paraiso_dark.cpython-312.pyc
│   │   │   ├── paraiso_light.cpython-312.pyc
│   │   │   ├── pastie.cpython-312.pyc
│   │   │   ├── perldoc.cpython-312.pyc
│   │   │   ├── rainbow_dash.cpython-312.pyc
│   │   │   ├── rrt.cpython-312.pyc
│   │   │   ├── sas.cpython-312.pyc
│   │   │   ├── solarized.cpython-312.pyc
│   │   │   ├── staroffice.cpython-312.pyc
│   │   │   ├── stata_dark.cpython-312.pyc
│   │   │   ├── stata_light.cpython-312.pyc
│   │   │   ├── tango.cpython-312.pyc
│   │   │   ├── trac.cpython-312.pyc
│   │   │   ├── vim.cpython-312.pyc
│   │   │   ├── vs.cpython-312.pyc
│   │   │   ├── xcode.cpython-312.pyc
│   │   │   └── zenburn.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── _mapping.py
│   │   ├── abap.py
│   │   ├── algol.py
│   │   ├── algol_nu.py
│   │   ├── arduino.py
│   │   ├── autumn.py
│   │   ├── borland.py
│   │   ├── bw.py
│   │   ├── coffee.py
│   │   ├── colorful.py
│   │   ├── default.py
│   │   ├── dracula.py
│   │   ├── emacs.py
│   │   ├── friendly.py
│   │   ├── friendly_grayscale.py
│   │   ├── fruity.py
│   │   ├── gh_dark.py
│   │   ├── gruvbox.py
│   │   ├── igor.py
│   │   ├── inkpot.py
│   │   ├── lightbulb.py
│   │   ├── lilypond.py
│   │   ├── lovelace.py
│   │   ├── manni.py
│   │   ├── material.py
│   │   ├── monokai.py
│   │   ├── murphy.py
│   │   ├── native.py
│   │   ├── night_owl.py
│   │   ├── nord.py
│   │   ├── onedark.py
│   │   ├── paraiso_dark.py
│   │   ├── paraiso_light.py
│   │   ├── pastie.py
│   │   ├── perldoc.py
│   │   ├── rainbow_dash.py
│   │   ├── rrt.py
│   │   ├── sas.py
│   │   ├── solarized.py
│   │   ├── staroffice.py
│   │   ├── stata_dark.py
│   │   ├── stata_light.py
│   │   ├── tango.py
│   │   ├── trac.py
│   │   ├── vim.py
│   │   ├── vs.py
│   │   ├── xcode.py
│   │   └── zenburn.py
│   ├── __init__.py
│   ├── __main__.py
│   ├── cmdline.py
│   ├── console.py
│   ├── filter.py
│   ├── formatter.py
│   ├── lexer.py
│   ├── modeline.py
│   ├── plugin.py
│   ├── regexopt.py
│   ├── scanner.py
│   ├── sphinxext.py
│   ├── style.py
│   ├── token.py
│   ├── unistring.py
│   └── util.py
├── pygments-2.21.0.dist-info/
│   ├── licenses/
│   │   ├── AUTHORS
│   │   └── LICENSE
│   ├── entry_points.txt
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   └── WHEEL
├── pytest/
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   └── __main__.cpython-312.pyc
│   ├── __init__.py
│   ├── __main__.py
│   └── py.typed
├── pytest-9.2.0.dist-info/
│   ├── licenses/
│   │   └── LICENSE
│   ├── entry_points.txt
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   ├── top_level.txt
│   └── WHEEL
├── scikit_learn-1.9.1.dist-info/
│   ├── licenses/
│   │   └── COPYING
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   └── WHEEL
├── sklearn/
│   ├── .libs/
│   │   ├── msvcp140.dll
│   │   └── vcomp140.dll
│   ├── __check_build/
│   │   ├── __pycache__/
│   │   │   └── __init__.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── _check_build.cp312-win_amd64.lib
│   │   ├── _check_build.cp312-win_amd64.pyd
│   │   ├── _check_build.pyx
│   │   └── meson.build
│   ├── __pycache__/
│   │   ├── __init__.cpython-312.pyc
│   │   ├── _config.cpython-312.pyc
│   │   ├── _distributor_init.cpython-312.pyc
│   │   ├── _min_dependencies.cpython-312.pyc
│   │   ├── base.cpython-312.pyc
│   │   ├── calibration.cpython-312.pyc
│   │   ├── conftest.cpython-312.pyc
│   │   ├── discriminant_analysis.cpython-312.pyc
│   │   ├── dummy.cpython-312.pyc
│   │   ├── exceptions.cpython-312.pyc
│   │   ├── isotonic.cpython-312.pyc
│   │   ├── kernel_approximation.cpython-312.pyc
│   │   ├── kernel_ridge.cpython-312.pyc
│   │   ├── multiclass.cpython-312.pyc
│   │   ├── multioutput.cpython-312.pyc
│   │   ├── naive_bayes.cpython-312.pyc
│   │   ├── pipeline.cpython-312.pyc
│   │   └── random_projection.cpython-312.pyc
│   ├── _build_utils/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── tempita.cpython-312.pyc
│   │   │   └── version.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── tempita.py
│   │   └── version.py
│   ├── _loss/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── link.cpython-312.pyc
│   │   │   └── loss.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_link.cpython-312.pyc
│   │   │   │   └── test_loss.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_link.py
│   │   │   └── test_loss.py
│   │   ├── __init__.py
│   │   ├── _loss.cp312-win_amd64.lib
│   │   ├── _loss.cp312-win_amd64.pyd
│   │   ├── _loss.pxd
│   │   ├── _loss.pyx.tp
│   │   ├── link.py
│   │   ├── loss.py
│   │   └── meson.build
│   ├── callback/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _callback_context.cpython-312.pyc
│   │   │   ├── _callback_support.cpython-312.pyc
│   │   │   ├── _progressbar.cpython-312.pyc
│   │   │   ├── _scoring_monitor.cpython-312.pyc
│   │   │   └── _transport.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _utils.cpython-312.pyc
│   │   │   │   ├── conftest.cpython-312.pyc
│   │   │   │   ├── test_callback_context.cpython-312.pyc
│   │   │   │   ├── test_callback_support.cpython-312.pyc
│   │   │   │   ├── test_pickle.cpython-312.pyc
│   │   │   │   ├── test_progressbar.cpython-312.pyc
│   │   │   │   └── test_scoring_monitor.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── _utils.py
│   │   │   ├── conftest.py
│   │   │   ├── test_callback_context.py
│   │   │   ├── test_callback_support.py
│   │   │   ├── test_pickle.py
│   │   │   ├── test_progressbar.py
│   │   │   └── test_scoring_monitor.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _callback_context.py
│   │   ├── _callback_support.py
│   │   ├── _progressbar.py
│   │   ├── _scoring_monitor.py
│   │   └── _transport.py
│   ├── cluster/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _affinity_propagation.cpython-312.pyc
│   │   │   ├── _agglomerative.cpython-312.pyc
│   │   │   ├── _bicluster.cpython-312.pyc
│   │   │   ├── _birch.cpython-312.pyc
│   │   │   ├── _bisect_k_means.cpython-312.pyc
│   │   │   ├── _dbscan.cpython-312.pyc
│   │   │   ├── _feature_agglomeration.cpython-312.pyc
│   │   │   ├── _kmeans.cpython-312.pyc
│   │   │   ├── _mean_shift.cpython-312.pyc
│   │   │   ├── _optics.cpython-312.pyc
│   │   │   └── _spectral.cpython-312.pyc
│   │   ├── _hdbscan/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── hdbscan.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   └── test_reachibility.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   └── test_reachibility.py
│   │   │   ├── __init__.py
│   │   │   ├── _linkage.cp312-win_amd64.lib
│   │   │   ├── _linkage.cp312-win_amd64.pyd
│   │   │   ├── _linkage.pyx
│   │   │   ├── _reachability.cp312-win_amd64.lib
│   │   │   ├── _reachability.cp312-win_amd64.pyd
│   │   │   ├── _reachability.pyx
│   │   │   ├── _tree.cp312-win_amd64.lib
│   │   │   ├── _tree.cp312-win_amd64.pyd
│   │   │   ├── _tree.pxd
│   │   │   ├── _tree.pyx
│   │   │   ├── hdbscan.py
│   │   │   └── meson.build
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── common.cpython-312.pyc
│   │   │   │   ├── test_affinity_propagation.cpython-312.pyc
│   │   │   │   ├── test_bicluster.cpython-312.pyc
│   │   │   │   ├── test_birch.cpython-312.pyc
│   │   │   │   ├── test_bisect_k_means.cpython-312.pyc
│   │   │   │   ├── test_dbscan.cpython-312.pyc
│   │   │   │   ├── test_feature_agglomeration.cpython-312.pyc
│   │   │   │   ├── test_hdbscan.cpython-312.pyc
│   │   │   │   ├── test_hierarchical.cpython-312.pyc
│   │   │   │   ├── test_k_means.cpython-312.pyc
│   │   │   │   ├── test_mean_shift.cpython-312.pyc
│   │   │   │   ├── test_optics.cpython-312.pyc
│   │   │   │   └── test_spectral.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── common.py
│   │   │   ├── test_affinity_propagation.py
│   │   │   ├── test_bicluster.py
│   │   │   ├── test_birch.py
│   │   │   ├── test_bisect_k_means.py
│   │   │   ├── test_dbscan.py
│   │   │   ├── test_feature_agglomeration.py
│   │   │   ├── test_hdbscan.py
│   │   │   ├── test_hierarchical.py
│   │   │   ├── test_k_means.py
│   │   │   ├── test_mean_shift.py
│   │   │   ├── test_optics.py
│   │   │   └── test_spectral.py
│   │   ├── __init__.py
│   │   ├── _affinity_propagation.py
│   │   ├── _agglomerative.py
│   │   ├── _bicluster.py
│   │   ├── _birch.py
│   │   ├── _bisect_k_means.py
│   │   ├── _dbscan.py
│   │   ├── _dbscan_inner.cp312-win_amd64.lib
│   │   ├── _dbscan_inner.cp312-win_amd64.pyd
│   │   ├── _dbscan_inner.pyx
│   │   ├── _feature_agglomeration.py
│   │   ├── _hierarchical_fast.cp312-win_amd64.lib
│   │   ├── _hierarchical_fast.cp312-win_amd64.pyd
│   │   ├── _hierarchical_fast.pxd
│   │   ├── _hierarchical_fast.pyx
│   │   ├── _k_means_common.cp312-win_amd64.lib
│   │   ├── _k_means_common.cp312-win_amd64.pyd
│   │   ├── _k_means_common.pxd
│   │   ├── _k_means_common.pyx
│   │   ├── _k_means_elkan.cp312-win_amd64.lib
│   │   ├── _k_means_elkan.cp312-win_amd64.pyd
│   │   ├── _k_means_elkan.pyx
│   │   ├── _k_means_lloyd.cp312-win_amd64.lib
│   │   ├── _k_means_lloyd.cp312-win_amd64.pyd
│   │   ├── _k_means_lloyd.pyx
│   │   ├── _k_means_minibatch.cp312-win_amd64.lib
│   │   ├── _k_means_minibatch.cp312-win_amd64.pyd
│   │   ├── _k_means_minibatch.pyx
│   │   ├── _kmeans.py
│   │   ├── _mean_shift.py
│   │   ├── _optics.py
│   │   ├── _spectral.py
│   │   └── meson.build
│   ├── compose/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _column_transformer.cpython-312.pyc
│   │   │   └── _target.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_column_transformer.cpython-312.pyc
│   │   │   │   └── test_target.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_column_transformer.py
│   │   │   └── test_target.py
│   │   ├── __init__.py
│   │   ├── _column_transformer.py
│   │   └── _target.py
│   ├── covariance/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _elliptic_envelope.cpython-312.pyc
│   │   │   ├── _empirical_covariance.cpython-312.pyc
│   │   │   ├── _graph_lasso.cpython-312.pyc
│   │   │   ├── _robust_covariance.cpython-312.pyc
│   │   │   └── _shrunk_covariance.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_covariance.cpython-312.pyc
│   │   │   │   ├── test_elliptic_envelope.cpython-312.pyc
│   │   │   │   ├── test_graphical_lasso.cpython-312.pyc
│   │   │   │   └── test_robust_covariance.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_covariance.py
│   │   │   ├── test_elliptic_envelope.py
│   │   │   ├── test_graphical_lasso.py
│   │   │   └── test_robust_covariance.py
│   │   ├── __init__.py
│   │   ├── _elliptic_envelope.py
│   │   ├── _empirical_covariance.py
│   │   ├── _graph_lasso.py
│   │   ├── _robust_covariance.py
│   │   └── _shrunk_covariance.py
│   ├── cross_decomposition/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   └── _pls.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── test_pls.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   └── test_pls.py
│   │   ├── __init__.py
│   │   └── _pls.py
│   ├── datasets/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _arff_parser.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _california_housing.cpython-312.pyc
│   │   │   ├── _covtype.cpython-312.pyc
│   │   │   ├── _kddcup99.cpython-312.pyc
│   │   │   ├── _lfw.cpython-312.pyc
│   │   │   ├── _olivetti_faces.cpython-312.pyc
│   │   │   ├── _openml.cpython-312.pyc
│   │   │   ├── _rcv1.cpython-312.pyc
│   │   │   ├── _samples_generator.cpython-312.pyc
│   │   │   ├── _species_distributions.cpython-312.pyc
│   │   │   ├── _svmlight_format_io.cpython-312.pyc
│   │   │   └── _twenty_newsgroups.cpython-312.pyc
│   │   ├── data/
│   │   │   ├── __pycache__/
│   │   │   │   └── __init__.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── breast_cancer.csv
│   │   │   ├── diabetes_data_raw.csv.gz
│   │   │   ├── diabetes_target.csv.gz
│   │   │   ├── digits.csv.gz
│   │   │   ├── iris.csv
│   │   │   ├── linnerud_exercise.csv
│   │   │   ├── linnerud_physiological.csv
│   │   │   └── wine_data.csv
│   │   ├── descr/
│   │   │   ├── __pycache__/
│   │   │   │   └── __init__.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── breast_cancer.rst
│   │   │   ├── california_housing.rst
│   │   │   ├── covtype.rst
│   │   │   ├── diabetes.rst
│   │   │   ├── digits.rst
│   │   │   ├── iris.rst
│   │   │   ├── kddcup99.rst
│   │   │   ├── lfw.rst
│   │   │   ├── linnerud.rst
│   │   │   ├── olivetti_faces.rst
│   │   │   ├── rcv1.rst
│   │   │   ├── species_distributions.rst
│   │   │   ├── twenty_newsgroups.rst
│   │   │   └── wine_data.rst
│   │   ├── images/
│   │   │   ├── __pycache__/
│   │   │   │   └── __init__.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── china.jpg
│   │   │   ├── flower.jpg
│   │   │   └── README.txt
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_20news.cpython-312.pyc
│   │   │   │   ├── test_arff_parser.cpython-312.pyc
│   │   │   │   ├── test_base.cpython-312.pyc
│   │   │   │   ├── test_california_housing.cpython-312.pyc
│   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   ├── test_covtype.cpython-312.pyc
│   │   │   │   ├── test_kddcup99.cpython-312.pyc
│   │   │   │   ├── test_lfw.cpython-312.pyc
│   │   │   │   ├── test_olivetti_faces.cpython-312.pyc
│   │   │   │   ├── test_openml.cpython-312.pyc
│   │   │   │   ├── test_rcv1.cpython-312.pyc
│   │   │   │   ├── test_samples_generator.cpython-312.pyc
│   │   │   │   └── test_svmlight_format.cpython-312.pyc
│   │   │   ├── data/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   ├── openml/
│   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   ├── id_1/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-1.json.gz
│   │   │   │   │   │   └── data-v1-dl-1.arff.gz
│   │   │   │   │   ├── id_1119/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-1119.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-1119.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-adult-census-l-2-dv-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-adult-census-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-1119.json.gz
│   │   │   │   │   │   └── data-v1-dl-54002.arff.gz
│   │   │   │   │   ├── id_1590/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-1590.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-1590.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-1590.json.gz
│   │   │   │   │   │   └── data-v1-dl-1595261.arff.gz
│   │   │   │   │   ├── id_2/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-2.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-2.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-anneal-l-2-dv-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-anneal-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-2.json.gz
│   │   │   │   │   │   └── data-v1-dl-1666876.arff.gz
│   │   │   │   │   ├── id_292/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-292.json.gz
│   │   │   │   │   │   ├── api-v1-jd-40981.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-292.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-40981.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-australian-l-2-dv-1-s-dact.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-australian-l-2-dv-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-australian-l-2-s-act-.json.gz
│   │   │   │   │   │   └── data-v1-dl-49822.arff.gz
│   │   │   │   │   ├── id_3/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-3.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-3.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-3.json.gz
│   │   │   │   │   │   └── data-v1-dl-3.arff.gz
│   │   │   │   │   ├── id_40589/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-40589.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-40589.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-emotions-l-2-dv-3.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-emotions-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-40589.json.gz
│   │   │   │   │   │   └── data-v1-dl-4644182.arff.gz
│   │   │   │   │   ├── id_40675/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-40675.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-40675.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-glass2-l-2-dv-1-s-dact.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-glass2-l-2-dv-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-glass2-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-40675.json.gz
│   │   │   │   │   │   └── data-v1-dl-4965250.arff.gz
│   │   │   │   │   ├── id_40945/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-40945.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-40945.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-40945.json.gz
│   │   │   │   │   │   └── data-v1-dl-16826755.arff.gz
│   │   │   │   │   ├── id_40966/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-40966.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-40966.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-miceprotein-l-2-dv-4.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-miceprotein-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-40966.json.gz
│   │   │   │   │   │   └── data-v1-dl-17928620.arff.gz
│   │   │   │   │   ├── id_42074/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-42074.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-42074.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-42074.json.gz
│   │   │   │   │   │   └── data-v1-dl-21552912.arff.gz
│   │   │   │   │   ├── id_42585/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-42585.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-42585.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-42585.json.gz
│   │   │   │   │   │   └── data-v1-dl-21854866.arff.gz
│   │   │   │   │   ├── id_561/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-561.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-561.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-cpu-l-2-dv-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-cpu-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-561.json.gz
│   │   │   │   │   │   └── data-v1-dl-52739.arff.gz
│   │   │   │   │   ├── id_61/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-61.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-61.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-iris-l-2-dv-1.json.gz
│   │   │   │   │   │   ├── api-v1-jdl-dn-iris-l-2-s-act-.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-61.json.gz
│   │   │   │   │   │   └── data-v1-dl-61.arff.gz
│   │   │   │   │   ├── id_62/
│   │   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── __init__.py
│   │   │   │   │   │   ├── api-v1-jd-62.json.gz
│   │   │   │   │   │   ├── api-v1-jdf-62.json.gz
│   │   │   │   │   │   ├── api-v1-jdq-62.json.gz
│   │   │   │   │   │   └── data-v1-dl-52352.arff.gz
│   │   │   │   │   └── __init__.py
│   │   │   │   ├── __init__.py
│   │   │   │   ├── svmlight_classification.txt
│   │   │   │   ├── svmlight_invalid.txt
│   │   │   │   ├── svmlight_invalid_order.txt
│   │   │   │   └── svmlight_multilabel.txt
│   │   │   ├── __init__.py
│   │   │   ├── test_20news.py
│   │   │   ├── test_arff_parser.py
│   │   │   ├── test_base.py
│   │   │   ├── test_california_housing.py
│   │   │   ├── test_common.py
│   │   │   ├── test_covtype.py
│   │   │   ├── test_kddcup99.py
│   │   │   ├── test_lfw.py
│   │   │   ├── test_olivetti_faces.py
│   │   │   ├── test_openml.py
│   │   │   ├── test_rcv1.py
│   │   │   ├── test_samples_generator.py
│   │   │   └── test_svmlight_format.py
│   │   ├── __init__.py
│   │   ├── _arff_parser.py
│   │   ├── _base.py
│   │   ├── _california_housing.py
│   │   ├── _covtype.py
│   │   ├── _kddcup99.py
│   │   ├── _lfw.py
│   │   ├── _olivetti_faces.py
│   │   ├── _openml.py
│   │   ├── _rcv1.py
│   │   ├── _samples_generator.py
│   │   ├── _species_distributions.py
│   │   ├── _svmlight_format_fast.cp312-win_amd64.lib
│   │   ├── _svmlight_format_fast.cp312-win_amd64.pyd
│   │   ├── _svmlight_format_fast.pyx
│   │   ├── _svmlight_format_io.py
│   │   ├── _twenty_newsgroups.py
│   │   └── meson.build
│   ├── decomposition/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _dict_learning.cpython-312.pyc
│   │   │   ├── _factor_analysis.cpython-312.pyc
│   │   │   ├── _fastica.cpython-312.pyc
│   │   │   ├── _incremental_pca.cpython-312.pyc
│   │   │   ├── _kernel_pca.cpython-312.pyc
│   │   │   ├── _lda.cpython-312.pyc
│   │   │   ├── _nmf.cpython-312.pyc
│   │   │   ├── _pca.cpython-312.pyc
│   │   │   ├── _sparse_pca.cpython-312.pyc
│   │   │   └── _truncated_svd.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_dict_learning.cpython-312.pyc
│   │   │   │   ├── test_factor_analysis.cpython-312.pyc
│   │   │   │   ├── test_fastica.cpython-312.pyc
│   │   │   │   ├── test_incremental_pca.cpython-312.pyc
│   │   │   │   ├── test_kernel_pca.cpython-312.pyc
│   │   │   │   ├── test_nmf.cpython-312.pyc
│   │   │   │   ├── test_online_lda.cpython-312.pyc
│   │   │   │   ├── test_pca.cpython-312.pyc
│   │   │   │   ├── test_sparse_pca.cpython-312.pyc
│   │   │   │   └── test_truncated_svd.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_dict_learning.py
│   │   │   ├── test_factor_analysis.py
│   │   │   ├── test_fastica.py
│   │   │   ├── test_incremental_pca.py
│   │   │   ├── test_kernel_pca.py
│   │   │   ├── test_nmf.py
│   │   │   ├── test_online_lda.py
│   │   │   ├── test_pca.py
│   │   │   ├── test_sparse_pca.py
│   │   │   └── test_truncated_svd.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _cdnmf_fast.cp312-win_amd64.lib
│   │   ├── _cdnmf_fast.cp312-win_amd64.pyd
│   │   ├── _cdnmf_fast.pyx
│   │   ├── _dict_learning.py
│   │   ├── _factor_analysis.py
│   │   ├── _fastica.py
│   │   ├── _incremental_pca.py
│   │   ├── _kernel_pca.py
│   │   ├── _lda.py
│   │   ├── _nmf.py
│   │   ├── _online_lda_fast.cp312-win_amd64.lib
│   │   ├── _online_lda_fast.cp312-win_amd64.pyd
│   │   ├── _online_lda_fast.pyx
│   │   ├── _pca.py
│   │   ├── _sparse_pca.py
│   │   ├── _truncated_svd.py
│   │   └── meson.build
│   ├── ensemble/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _bagging.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _bootstrap.cpython-312.pyc
│   │   │   ├── _forest.cpython-312.pyc
│   │   │   ├── _gb.cpython-312.pyc
│   │   │   ├── _iforest.cpython-312.pyc
│   │   │   ├── _stacking.cpython-312.pyc
│   │   │   ├── _voting.cpython-312.pyc
│   │   │   └── _weight_boosting.cpython-312.pyc
│   │   ├── _hist_gradient_boosting/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── binning.cpython-312.pyc
│   │   │   │   ├── gradient_boosting.cpython-312.pyc
│   │   │   │   ├── grower.cpython-312.pyc
│   │   │   │   ├── predictor.cpython-312.pyc
│   │   │   │   └── utils.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── test_binning.cpython-312.pyc
│   │   │   │   │   ├── test_compare_lightgbm.cpython-312.pyc
│   │   │   │   │   ├── test_gradient_boosting.cpython-312.pyc
│   │   │   │   │   ├── test_grower.cpython-312.pyc
│   │   │   │   │   ├── test_histogram.cpython-312.pyc
│   │   │   │   │   ├── test_monotonic_constraints.cpython-312.pyc
│   │   │   │   │   ├── test_predictor.cpython-312.pyc
│   │   │   │   │   ├── test_splitting.cpython-312.pyc
│   │   │   │   │   └── test_warm_start.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── test_binning.py
│   │   │   │   ├── test_compare_lightgbm.py
│   │   │   │   ├── test_gradient_boosting.py
│   │   │   │   ├── test_grower.py
│   │   │   │   ├── test_histogram.py
│   │   │   │   ├── test_monotonic_constraints.py
│   │   │   │   ├── test_predictor.py
│   │   │   │   ├── test_splitting.py
│   │   │   │   └── test_warm_start.py
│   │   │   ├── __init__.py
│   │   │   ├── _binning.cp312-win_amd64.lib
│   │   │   ├── _binning.cp312-win_amd64.pyd
│   │   │   ├── _binning.pyx
│   │   │   ├── _gradient_boosting.cp312-win_amd64.lib
│   │   │   ├── _gradient_boosting.cp312-win_amd64.pyd
│   │   │   ├── _gradient_boosting.pyx
│   │   │   ├── _predictor.cp312-win_amd64.lib
│   │   │   ├── _predictor.cp312-win_amd64.pyd
│   │   │   ├── _predictor.pyx
│   │   │   ├── binning.py
│   │   │   ├── common.cp312-win_amd64.lib
│   │   │   ├── common.cp312-win_amd64.pyd
│   │   │   ├── common.pxd
│   │   │   ├── common.pyx
│   │   │   ├── gradient_boosting.py
│   │   │   ├── grower.py
│   │   │   ├── histogram.cp312-win_amd64.lib
│   │   │   ├── histogram.cp312-win_amd64.pyd
│   │   │   ├── histogram.pyx
│   │   │   ├── meson.build
│   │   │   ├── predictor.py
│   │   │   ├── splitting.cp312-win_amd64.lib
│   │   │   ├── splitting.cp312-win_amd64.pyd
│   │   │   ├── splitting.pyx
│   │   │   └── utils.py
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_bagging.cpython-312.pyc
│   │   │   │   ├── test_base.cpython-312.pyc
│   │   │   │   ├── test_bootstrap.cpython-312.pyc
│   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   ├── test_forest.cpython-312.pyc
│   │   │   │   ├── test_gradient_boosting.cpython-312.pyc
│   │   │   │   ├── test_iforest.cpython-312.pyc
│   │   │   │   ├── test_stacking.cpython-312.pyc
│   │   │   │   ├── test_voting.cpython-312.pyc
│   │   │   │   └── test_weight_boosting.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_bagging.py
│   │   │   ├── test_base.py
│   │   │   ├── test_bootstrap.py
│   │   │   ├── test_common.py
│   │   │   ├── test_forest.py
│   │   │   ├── test_gradient_boosting.py
│   │   │   ├── test_iforest.py
│   │   │   ├── test_stacking.py
│   │   │   ├── test_voting.py
│   │   │   └── test_weight_boosting.py
│   │   ├── __init__.py
│   │   ├── _bagging.py
│   │   ├── _base.py
│   │   ├── _bootstrap.py
│   │   ├── _forest.py
│   │   ├── _gb.py
│   │   ├── _gradient_boosting.cp312-win_amd64.lib
│   │   ├── _gradient_boosting.cp312-win_amd64.pyd
│   │   ├── _gradient_boosting.pyx
│   │   ├── _iforest.py
│   │   ├── _stacking.py
│   │   ├── _voting.py
│   │   ├── _weight_boosting.py
│   │   └── meson.build
│   ├── experimental/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── enable_halving_search_cv.cpython-312.pyc
│   │   │   ├── enable_hist_gradient_boosting.cpython-312.pyc
│   │   │   └── enable_iterative_imputer.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_enable_hist_gradient_boosting.cpython-312.pyc
│   │   │   │   ├── test_enable_iterative_imputer.cpython-312.pyc
│   │   │   │   └── test_enable_successive_halving.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_enable_hist_gradient_boosting.py
│   │   │   ├── test_enable_iterative_imputer.py
│   │   │   └── test_enable_successive_halving.py
│   │   ├── __init__.py
│   │   ├── enable_halving_search_cv.py
│   │   ├── enable_hist_gradient_boosting.py
│   │   └── enable_iterative_imputer.py
│   ├── externals/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _arff.cpython-312.pyc
│   │   │   ├── _array_api_compat_vendor.cpython-312.pyc
│   │   │   └── conftest.cpython-312.pyc
│   │   ├── _numpydoc/
│   │   │   ├── __pycache__/
│   │   │   │   └── docscrape.cpython-312.pyc
│   │   │   └── docscrape.py
│   │   ├── _packaging/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _structures.cpython-312.pyc
│   │   │   │   └── version.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── _structures.py
│   │   │   └── version.py
│   │   ├── _scipy/
│   │   │   ├── __pycache__/
│   │   │   │   └── __init__.cpython-312.pyc
│   │   │   ├── sparse/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   ├── csgraph/
│   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   │   └── _laplacian.cpython-312.pyc
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   └── _laplacian.py
│   │   │   │   └── __init__.py
│   │   │   └── __init__.py
│   │   ├── array_api_compat/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── _internal.cpython-312.pyc
│   │   │   ├── common/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _aliases.cpython-312.pyc
│   │   │   │   │   ├── _fft.cpython-312.pyc
│   │   │   │   │   ├── _helpers.cpython-312.pyc
│   │   │   │   │   ├── _linalg.cpython-312.pyc
│   │   │   │   │   └── _typing.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _aliases.py
│   │   │   │   ├── _fft.py
│   │   │   │   ├── _helpers.py
│   │   │   │   ├── _linalg.py
│   │   │   │   └── _typing.py
│   │   │   ├── cupy/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _aliases.cpython-312.pyc
│   │   │   │   │   ├── _info.cpython-312.pyc
│   │   │   │   │   ├── _typing.cpython-312.pyc
│   │   │   │   │   ├── fft.cpython-312.pyc
│   │   │   │   │   └── linalg.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _aliases.py
│   │   │   │   ├── _info.py
│   │   │   │   ├── _typing.py
│   │   │   │   ├── fft.py
│   │   │   │   └── linalg.py
│   │   │   ├── dask/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   └── __init__.cpython-312.pyc
│   │   │   │   ├── array/
│   │   │   │   │   ├── __pycache__/
│   │   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   │   ├── _aliases.cpython-312.pyc
│   │   │   │   │   │   ├── _info.cpython-312.pyc
│   │   │   │   │   │   ├── fft.cpython-312.pyc
│   │   │   │   │   │   └── linalg.cpython-312.pyc
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── _aliases.py
│   │   │   │   │   ├── _info.py
│   │   │   │   │   ├── fft.py
│   │   │   │   │   └── linalg.py
│   │   │   │   └── __init__.py
│   │   │   ├── numpy/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _aliases.cpython-312.pyc
│   │   │   │   │   ├── _info.cpython-312.pyc
│   │   │   │   │   ├── _typing.cpython-312.pyc
│   │   │   │   │   ├── fft.cpython-312.pyc
│   │   │   │   │   └── linalg.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _aliases.py
│   │   │   │   ├── _info.py
│   │   │   │   ├── _typing.py
│   │   │   │   ├── fft.py
│   │   │   │   └── linalg.py
│   │   │   ├── torch/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _aliases.cpython-312.pyc
│   │   │   │   │   ├── _info.cpython-312.pyc
│   │   │   │   │   ├── _typing.cpython-312.pyc
│   │   │   │   │   ├── fft.cpython-312.pyc
│   │   │   │   │   └── linalg.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _aliases.py
│   │   │   │   ├── _info.py
│   │   │   │   ├── _typing.py
│   │   │   │   ├── fft.py
│   │   │   │   └── linalg.py
│   │   │   ├── __init__.py
│   │   │   ├── _internal.py
│   │   │   ├── LICENSE
│   │   │   ├── py.typed
│   │   │   └── README.md
│   │   ├── array_api_extra/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _at.cpython-312.pyc
│   │   │   │   ├── _creation.cpython-312.pyc
│   │   │   │   ├── _elementwise.cpython-312.pyc
│   │   │   │   ├── _indexing.cpython-312.pyc
│   │   │   │   ├── _lazy.cpython-312.pyc
│   │   │   │   ├── _linalg.cpython-312.pyc
│   │   │   │   ├── _manipulation.cpython-312.pyc
│   │   │   │   ├── _searching.cpython-312.pyc
│   │   │   │   ├── _set.cpython-312.pyc
│   │   │   │   ├── _sorting.cpython-312.pyc
│   │   │   │   └── _statistical.cpython-312.pyc
│   │   │   ├── _agnostic/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _creation.cpython-312.pyc
│   │   │   │   │   ├── _elementwise.cpython-312.pyc
│   │   │   │   │   ├── _indexing.cpython-312.pyc
│   │   │   │   │   ├── _inspection.cpython-312.pyc
│   │   │   │   │   ├── _linalg.cpython-312.pyc
│   │   │   │   │   ├── _manipulation.cpython-312.pyc
│   │   │   │   │   ├── _searching.cpython-312.pyc
│   │   │   │   │   ├── _set.cpython-312.pyc
│   │   │   │   │   ├── _sorting.cpython-312.pyc
│   │   │   │   │   └── _statistical.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _creation.py
│   │   │   │   ├── _elementwise.py
│   │   │   │   ├── _indexing.py
│   │   │   │   ├── _inspection.py
│   │   │   │   ├── _linalg.py
│   │   │   │   ├── _manipulation.py
│   │   │   │   ├── _searching.py
│   │   │   │   ├── _set.py
│   │   │   │   ├── _sorting.py
│   │   │   │   └── _statistical.py
│   │   │   ├── _lib/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── _backends.cpython-312.pyc
│   │   │   │   │   ├── _compat.cpython-312.pyc
│   │   │   │   │   ├── _helpers.cpython-312.pyc
│   │   │   │   │   ├── _testing.cpython-312.pyc
│   │   │   │   │   └── _typing.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _backends.py
│   │   │   │   ├── _compat.py
│   │   │   │   ├── _compat.pyi
│   │   │   │   ├── _helpers.py
│   │   │   │   ├── _testing.py
│   │   │   │   ├── _typing.py
│   │   │   │   └── _typing.pyi
│   │   │   ├── testing/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   └── _testing.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   └── _testing.py
│   │   │   ├── __init__.py
│   │   │   ├── _at.py
│   │   │   ├── _creation.py
│   │   │   ├── _elementwise.py
│   │   │   ├── _indexing.py
│   │   │   ├── _lazy.py
│   │   │   ├── _linalg.py
│   │   │   ├── _manipulation.py
│   │   │   ├── _searching.py
│   │   │   ├── _set.py
│   │   │   ├── _sorting.py
│   │   │   ├── _statistical.py
│   │   │   ├── LICENSE
│   │   │   ├── py.typed
│   │   │   └── README.md
│   │   ├── __init__.py
│   │   ├── _arff.py
│   │   ├── _array_api_compat_vendor.py
│   │   ├── conftest.py
│   │   └── README
│   ├── feature_extraction/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _dict_vectorizer.cpython-312.pyc
│   │   │   ├── _hash.cpython-312.pyc
│   │   │   ├── _stop_words.cpython-312.pyc
│   │   │   ├── image.cpython-312.pyc
│   │   │   └── text.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_dict_vectorizer.cpython-312.pyc
│   │   │   │   ├── test_feature_hasher.cpython-312.pyc
│   │   │   │   ├── test_image.cpython-312.pyc
│   │   │   │   └── test_text.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_dict_vectorizer.py
│   │   │   ├── test_feature_hasher.py
│   │   │   ├── test_image.py
│   │   │   └── test_text.py
│   │   ├── __init__.py
│   │   ├── _dict_vectorizer.py
│   │   ├── _hash.py
│   │   ├── _hashing_fast.cp312-win_amd64.lib
│   │   ├── _hashing_fast.cp312-win_amd64.pyd
│   │   ├── _hashing_fast.pyx
│   │   ├── _stop_words.py
│   │   ├── image.py
│   │   ├── meson.build
│   │   └── text.py
│   ├── feature_selection/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _from_model.cpython-312.pyc
│   │   │   ├── _mutual_info.cpython-312.pyc
│   │   │   ├── _rfe.cpython-312.pyc
│   │   │   ├── _sequential.cpython-312.pyc
│   │   │   ├── _univariate_selection.cpython-312.pyc
│   │   │   └── _variance_threshold.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_base.cpython-312.pyc
│   │   │   │   ├── test_chi2.cpython-312.pyc
│   │   │   │   ├── test_feature_select.cpython-312.pyc
│   │   │   │   ├── test_from_model.cpython-312.pyc
│   │   │   │   ├── test_mutual_info.cpython-312.pyc
│   │   │   │   ├── test_rfe.cpython-312.pyc
│   │   │   │   ├── test_sequential.cpython-312.pyc
│   │   │   │   └── test_variance_threshold.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_base.py
│   │   │   ├── test_chi2.py
│   │   │   ├── test_feature_select.py
│   │   │   ├── test_from_model.py
│   │   │   ├── test_mutual_info.py
│   │   │   ├── test_rfe.py
│   │   │   ├── test_sequential.py
│   │   │   └── test_variance_threshold.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _from_model.py
│   │   ├── _mutual_info.py
│   │   ├── _rfe.py
│   │   ├── _sequential.py
│   │   ├── _univariate_selection.py
│   │   └── _variance_threshold.py
│   ├── frozen/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   └── _frozen.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── test_frozen.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   └── test_frozen.py
│   │   ├── __init__.py
│   │   └── _frozen.py
│   ├── gaussian_process/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _gpc.cpython-312.pyc
│   │   │   ├── _gpr.cpython-312.pyc
│   │   │   └── kernels.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _mini_sequence_kernel.cpython-312.pyc
│   │   │   │   ├── test_gpc.cpython-312.pyc
│   │   │   │   ├── test_gpr.cpython-312.pyc
│   │   │   │   └── test_kernels.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── _mini_sequence_kernel.py
│   │   │   ├── test_gpc.py
│   │   │   ├── test_gpr.py
│   │   │   └── test_kernels.py
│   │   ├── __init__.py
│   │   ├── _gpc.py
│   │   ├── _gpr.py
│   │   └── kernels.py
│   ├── impute/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _iterative.cpython-312.pyc
│   │   │   └── _knn.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_base.cpython-312.pyc
│   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   ├── test_impute.cpython-312.pyc
│   │   │   │   └── test_knn.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_base.py
│   │   │   ├── test_common.py
│   │   │   ├── test_impute.py
│   │   │   └── test_knn.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _iterative.py
│   │   └── _knn.py
│   ├── inspection/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _partial_dependence.cpython-312.pyc
│   │   │   ├── _pd_utils.cpython-312.pyc
│   │   │   └── _permutation_importance.cpython-312.pyc
│   │   ├── _plot/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── decision_boundary.cpython-312.pyc
│   │   │   │   └── partial_dependence.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── test_boundary_decision_display.cpython-312.pyc
│   │   │   │   │   └── test_plot_partial_dependence.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── test_boundary_decision_display.py
│   │   │   │   └── test_plot_partial_dependence.py
│   │   │   ├── __init__.py
│   │   │   ├── decision_boundary.py
│   │   │   └── partial_dependence.py
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_partial_dependence.cpython-312.pyc
│   │   │   │   ├── test_pd_utils.cpython-312.pyc
│   │   │   │   └── test_permutation_importance.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_partial_dependence.py
│   │   │   ├── test_pd_utils.py
│   │   │   └── test_permutation_importance.py
│   │   ├── __init__.py
│   │   ├── _partial_dependence.py
│   │   ├── _pd_utils.py
│   │   └── _permutation_importance.py
│   ├── linear_model/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _bayes.cpython-312.pyc
│   │   │   ├── _coordinate_descent.cpython-312.pyc
│   │   │   ├── _huber.cpython-312.pyc
│   │   │   ├── _least_angle.cpython-312.pyc
│   │   │   ├── _linear_loss.cpython-312.pyc
│   │   │   ├── _logistic.cpython-312.pyc
│   │   │   ├── _omp.cpython-312.pyc
│   │   │   ├── _passive_aggressive.cpython-312.pyc
│   │   │   ├── _perceptron.cpython-312.pyc
│   │   │   ├── _quantile.cpython-312.pyc
│   │   │   ├── _ransac.cpython-312.pyc
│   │   │   ├── _ridge.cpython-312.pyc
│   │   │   ├── _sag.cpython-312.pyc
│   │   │   ├── _stochastic_gradient.cpython-312.pyc
│   │   │   └── _theil_sen.cpython-312.pyc
│   │   ├── _glm/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _newton_solver.cpython-312.pyc
│   │   │   │   └── glm.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   └── test_glm.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   └── test_glm.py
│   │   │   ├── __init__.py
│   │   │   ├── _newton_solver.py
│   │   │   └── glm.py
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_base.cpython-312.pyc
│   │   │   │   ├── test_bayes.cpython-312.pyc
│   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   ├── test_coordinate_descent.cpython-312.pyc
│   │   │   │   ├── test_huber.cpython-312.pyc
│   │   │   │   ├── test_least_angle.cpython-312.pyc
│   │   │   │   ├── test_linear_loss.cpython-312.pyc
│   │   │   │   ├── test_logistic.cpython-312.pyc
│   │   │   │   ├── test_omp.cpython-312.pyc
│   │   │   │   ├── test_passive_aggressive.cpython-312.pyc
│   │   │   │   ├── test_perceptron.cpython-312.pyc
│   │   │   │   ├── test_quantile.cpython-312.pyc
│   │   │   │   ├── test_ransac.cpython-312.pyc
│   │   │   │   ├── test_ridge.cpython-312.pyc
│   │   │   │   ├── test_sag.cpython-312.pyc
│   │   │   │   ├── test_sgd.cpython-312.pyc
│   │   │   │   ├── test_sparse_coordinate_descent.cpython-312.pyc
│   │   │   │   └── test_theil_sen.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_base.py
│   │   │   ├── test_bayes.py
│   │   │   ├── test_common.py
│   │   │   ├── test_coordinate_descent.py
│   │   │   ├── test_huber.py
│   │   │   ├── test_least_angle.py
│   │   │   ├── test_linear_loss.py
│   │   │   ├── test_logistic.py
│   │   │   ├── test_omp.py
│   │   │   ├── test_passive_aggressive.py
│   │   │   ├── test_perceptron.py
│   │   │   ├── test_quantile.py
│   │   │   ├── test_ransac.py
│   │   │   ├── test_ridge.py
│   │   │   ├── test_sag.py
│   │   │   ├── test_sgd.py
│   │   │   ├── test_sparse_coordinate_descent.py
│   │   │   └── test_theil_sen.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _bayes.py
│   │   ├── _cd_fast.cp312-win_amd64.lib
│   │   ├── _cd_fast.cp312-win_amd64.pyd
│   │   ├── _cd_fast.pyx
│   │   ├── _coordinate_descent.py
│   │   ├── _huber.py
│   │   ├── _least_angle.py
│   │   ├── _linear_loss.py
│   │   ├── _logistic.py
│   │   ├── _omp.py
│   │   ├── _passive_aggressive.py
│   │   ├── _perceptron.py
│   │   ├── _quantile.py
│   │   ├── _ransac.py
│   │   ├── _ridge.py
│   │   ├── _sag.py
│   │   ├── _sag_fast.cp312-win_amd64.lib
│   │   ├── _sag_fast.cp312-win_amd64.pyd
│   │   ├── _sag_fast.pyx.tp
│   │   ├── _sgd_fast.cp312-win_amd64.lib
│   │   ├── _sgd_fast.cp312-win_amd64.pyd
│   │   ├── _sgd_fast.pyx.tp
│   │   ├── _stochastic_gradient.py
│   │   ├── _theil_sen.py
│   │   └── meson.build
│   ├── manifold/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _classical_mds.cpython-312.pyc
│   │   │   ├── _isomap.cpython-312.pyc
│   │   │   ├── _locally_linear.cpython-312.pyc
│   │   │   ├── _mds.cpython-312.pyc
│   │   │   ├── _spectral_embedding.cpython-312.pyc
│   │   │   └── _t_sne.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_classical_mds.cpython-312.pyc
│   │   │   │   ├── test_isomap.cpython-312.pyc
│   │   │   │   ├── test_locally_linear.cpython-312.pyc
│   │   │   │   ├── test_mds.cpython-312.pyc
│   │   │   │   ├── test_spectral_embedding.cpython-312.pyc
│   │   │   │   └── test_t_sne.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_classical_mds.py
│   │   │   ├── test_isomap.py
│   │   │   ├── test_locally_linear.py
│   │   │   ├── test_mds.py
│   │   │   ├── test_spectral_embedding.py
│   │   │   └── test_t_sne.py
│   │   ├── __init__.py
│   │   ├── _barnes_hut_tsne.cp312-win_amd64.lib
│   │   ├── _barnes_hut_tsne.cp312-win_amd64.pyd
│   │   ├── _barnes_hut_tsne.pyx
│   │   ├── _classical_mds.py
│   │   ├── _isomap.py
│   │   ├── _locally_linear.py
│   │   ├── _mds.py
│   │   ├── _spectral_embedding.py
│   │   ├── _t_sne.py
│   │   ├── _utils.cp312-win_amd64.lib
│   │   ├── _utils.cp312-win_amd64.pyd
│   │   ├── _utils.pyx
│   │   └── meson.build
│   ├── metrics/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _classification.cpython-312.pyc
│   │   │   ├── _ranking.cpython-312.pyc
│   │   │   ├── _regression.cpython-312.pyc
│   │   │   ├── _scorer.cpython-312.pyc
│   │   │   └── pairwise.cpython-312.pyc
│   │   ├── _pairwise_distances_reduction/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── _dispatcher.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── _argkmin.cp312-win_amd64.lib
│   │   │   ├── _argkmin.cp312-win_amd64.pyd
│   │   │   ├── _argkmin.pxd.tp
│   │   │   ├── _argkmin.pyx.tp
│   │   │   ├── _argkmin_classmode.cp312-win_amd64.lib
│   │   │   ├── _argkmin_classmode.cp312-win_amd64.pyd
│   │   │   ├── _argkmin_classmode.pyx.tp
│   │   │   ├── _base.cp312-win_amd64.lib
│   │   │   ├── _base.cp312-win_amd64.pyd
│   │   │   ├── _base.pxd.tp
│   │   │   ├── _base.pyx.tp
│   │   │   ├── _classmode.pxd
│   │   │   ├── _datasets_pair.cp312-win_amd64.lib
│   │   │   ├── _datasets_pair.cp312-win_amd64.pyd
│   │   │   ├── _datasets_pair.pxd.tp
│   │   │   ├── _datasets_pair.pyx.tp
│   │   │   ├── _dispatcher.py
│   │   │   ├── _middle_term_computer.cp312-win_amd64.lib
│   │   │   ├── _middle_term_computer.cp312-win_amd64.pyd
│   │   │   ├── _middle_term_computer.pxd.tp
│   │   │   ├── _middle_term_computer.pyx.tp
│   │   │   ├── _radius_neighbors.cp312-win_amd64.lib
│   │   │   ├── _radius_neighbors.cp312-win_amd64.pyd
│   │   │   ├── _radius_neighbors.pxd.tp
│   │   │   ├── _radius_neighbors.pyx.tp
│   │   │   ├── _radius_neighbors_classmode.cp312-win_amd64.lib
│   │   │   ├── _radius_neighbors_classmode.cp312-win_amd64.pyd
│   │   │   ├── _radius_neighbors_classmode.pyx.tp
│   │   │   └── meson.build
│   │   ├── _plot/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── confusion_matrix.cpython-312.pyc
│   │   │   │   ├── det_curve.cpython-312.pyc
│   │   │   │   ├── precision_recall_curve.cpython-312.pyc
│   │   │   │   ├── regression.cpython-312.pyc
│   │   │   │   └── roc_curve.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── test_common_curve_display.cpython-312.pyc
│   │   │   │   │   ├── test_confusion_matrix_display.cpython-312.pyc
│   │   │   │   │   ├── test_det_curve_display.cpython-312.pyc
│   │   │   │   │   ├── test_precision_recall_display.cpython-312.pyc
│   │   │   │   │   ├── test_predict_error_display.cpython-312.pyc
│   │   │   │   │   └── test_roc_curve_display.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── test_common_curve_display.py
│   │   │   │   ├── test_confusion_matrix_display.py
│   │   │   │   ├── test_det_curve_display.py
│   │   │   │   ├── test_precision_recall_display.py
│   │   │   │   ├── test_predict_error_display.py
│   │   │   │   └── test_roc_curve_display.py
│   │   │   ├── __init__.py
│   │   │   ├── confusion_matrix.py
│   │   │   ├── det_curve.py
│   │   │   ├── precision_recall_curve.py
│   │   │   ├── regression.py
│   │   │   └── roc_curve.py
│   │   ├── cluster/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── _bicluster.cpython-312.pyc
│   │   │   │   ├── _supervised.cpython-312.pyc
│   │   │   │   └── _unsupervised.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── test_bicluster.cpython-312.pyc
│   │   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   │   ├── test_supervised.cpython-312.pyc
│   │   │   │   │   └── test_unsupervised.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── test_bicluster.py
│   │   │   │   ├── test_common.py
│   │   │   │   ├── test_supervised.py
│   │   │   │   └── test_unsupervised.py
│   │   │   ├── __init__.py
│   │   │   ├── _bicluster.py
│   │   │   ├── _expected_mutual_info_fast.cp312-win_amd64.lib
│   │   │   ├── _expected_mutual_info_fast.cp312-win_amd64.pyd
│   │   │   ├── _expected_mutual_info_fast.pyx
│   │   │   ├── _supervised.py
│   │   │   ├── _unsupervised.py
│   │   │   └── meson.build
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_classification.cpython-312.pyc
│   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   ├── test_dist_metrics.cpython-312.pyc
│   │   │   │   ├── test_pairwise.cpython-312.pyc
│   │   │   │   ├── test_pairwise_distances_reduction.cpython-312.pyc
│   │   │   │   ├── test_ranking.cpython-312.pyc
│   │   │   │   ├── test_regression.cpython-312.pyc
│   │   │   │   └── test_score_objects.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_classification.py
│   │   │   ├── test_common.py
│   │   │   ├── test_dist_metrics.py
│   │   │   ├── test_pairwise.py
│   │   │   ├── test_pairwise_distances_reduction.py
│   │   │   ├── test_ranking.py
│   │   │   ├── test_regression.py
│   │   │   └── test_score_objects.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _classification.py
│   │   ├── _dist_metrics.cp312-win_amd64.lib
│   │   ├── _dist_metrics.cp312-win_amd64.pyd
│   │   ├── _dist_metrics.pxd
│   │   ├── _dist_metrics.pxd.tp
│   │   ├── _dist_metrics.pyx.tp
│   │   ├── _pairwise_fast.cp312-win_amd64.lib
│   │   ├── _pairwise_fast.cp312-win_amd64.pyd
│   │   ├── _pairwise_fast.pyx
│   │   ├── _ranking.py
│   │   ├── _regression.py
│   │   ├── _scorer.py
│   │   ├── meson.build
│   │   └── pairwise.py
│   ├── mixture/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _bayesian_mixture.cpython-312.pyc
│   │   │   └── _gaussian_mixture.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_bayesian_mixture.cpython-312.pyc
│   │   │   │   ├── test_gaussian_mixture.cpython-312.pyc
│   │   │   │   └── test_mixture.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_bayesian_mixture.py
│   │   │   ├── test_gaussian_mixture.py
│   │   │   └── test_mixture.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _bayesian_mixture.py
│   │   └── _gaussian_mixture.py
│   ├── model_selection/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _classification_threshold.cpython-312.pyc
│   │   │   ├── _plot.cpython-312.pyc
│   │   │   ├── _search.cpython-312.pyc
│   │   │   ├── _search_successive_halving.cpython-312.pyc
│   │   │   ├── _split.cpython-312.pyc
│   │   │   └── _validation.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── common.cpython-312.pyc
│   │   │   │   ├── test_classification_threshold.cpython-312.pyc
│   │   │   │   ├── test_plot.cpython-312.pyc
│   │   │   │   ├── test_search.cpython-312.pyc
│   │   │   │   ├── test_split.cpython-312.pyc
│   │   │   │   ├── test_successive_halving.cpython-312.pyc
│   │   │   │   └── test_validation.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── common.py
│   │   │   ├── test_classification_threshold.py
│   │   │   ├── test_plot.py
│   │   │   ├── test_search.py
│   │   │   ├── test_split.py
│   │   │   ├── test_successive_halving.py
│   │   │   └── test_validation.py
│   │   ├── __init__.py
│   │   ├── _classification_threshold.py
│   │   ├── _plot.py
│   │   ├── _search.py
│   │   ├── _search_successive_halving.py
│   │   ├── _split.py
│   │   └── _validation.py
│   ├── neighbors/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _classification.cpython-312.pyc
│   │   │   ├── _graph.cpython-312.pyc
│   │   │   ├── _kde.cpython-312.pyc
│   │   │   ├── _lof.cpython-312.pyc
│   │   │   ├── _nca.cpython-312.pyc
│   │   │   ├── _nearest_centroid.cpython-312.pyc
│   │   │   ├── _regression.cpython-312.pyc
│   │   │   └── _unsupervised.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_ball_tree.cpython-312.pyc
│   │   │   │   ├── test_graph.cpython-312.pyc
│   │   │   │   ├── test_kd_tree.cpython-312.pyc
│   │   │   │   ├── test_kde.cpython-312.pyc
│   │   │   │   ├── test_lof.cpython-312.pyc
│   │   │   │   ├── test_nca.cpython-312.pyc
│   │   │   │   ├── test_nearest_centroid.cpython-312.pyc
│   │   │   │   ├── test_neighbors.cpython-312.pyc
│   │   │   │   ├── test_neighbors_pipeline.cpython-312.pyc
│   │   │   │   ├── test_neighbors_tree.cpython-312.pyc
│   │   │   │   └── test_quad_tree.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_ball_tree.py
│   │   │   ├── test_graph.py
│   │   │   ├── test_kd_tree.py
│   │   │   ├── test_kde.py
│   │   │   ├── test_lof.py
│   │   │   ├── test_nca.py
│   │   │   ├── test_nearest_centroid.py
│   │   │   ├── test_neighbors.py
│   │   │   ├── test_neighbors_pipeline.py
│   │   │   ├── test_neighbors_tree.py
│   │   │   └── test_quad_tree.py
│   │   ├── __init__.py
│   │   ├── _ball_tree.cp312-win_amd64.lib
│   │   ├── _ball_tree.cp312-win_amd64.pyd
│   │   ├── _ball_tree.pyx.tp
│   │   ├── _base.py
│   │   ├── _binary_tree.pxi.tp
│   │   ├── _classification.py
│   │   ├── _graph.py
│   │   ├── _kd_tree.cp312-win_amd64.lib
│   │   ├── _kd_tree.cp312-win_amd64.pyd
│   │   ├── _kd_tree.pyx.tp
│   │   ├── _kde.py
│   │   ├── _lof.py
│   │   ├── _nca.py
│   │   ├── _nearest_centroid.py
│   │   ├── _partition_nodes.cp312-win_amd64.lib
│   │   ├── _partition_nodes.cp312-win_amd64.pyd
│   │   ├── _partition_nodes.pxd
│   │   ├── _partition_nodes.pyx
│   │   ├── _quad_tree.cp312-win_amd64.lib
│   │   ├── _quad_tree.cp312-win_amd64.pyd
│   │   ├── _quad_tree.pxd
│   │   ├── _quad_tree.pyx
│   │   ├── _regression.py
│   │   ├── _unsupervised.py
│   │   └── meson.build
│   ├── neural_network/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _multilayer_perceptron.cpython-312.pyc
│   │   │   ├── _rbm.cpython-312.pyc
│   │   │   └── _stochastic_optimizers.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_base.cpython-312.pyc
│   │   │   │   ├── test_mlp.cpython-312.pyc
│   │   │   │   ├── test_rbm.cpython-312.pyc
│   │   │   │   └── test_stochastic_optimizers.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_base.py
│   │   │   ├── test_mlp.py
│   │   │   ├── test_rbm.py
│   │   │   └── test_stochastic_optimizers.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _multilayer_perceptron.py
│   │   ├── _rbm.py
│   │   └── _stochastic_optimizers.py
│   ├── preprocessing/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _data.cpython-312.pyc
│   │   │   ├── _discretization.cpython-312.pyc
│   │   │   ├── _encoders.cpython-312.pyc
│   │   │   ├── _function_transformer.cpython-312.pyc
│   │   │   ├── _label.cpython-312.pyc
│   │   │   ├── _polynomial.cpython-312.pyc
│   │   │   └── _target_encoder.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_common.cpython-312.pyc
│   │   │   │   ├── test_data.cpython-312.pyc
│   │   │   │   ├── test_discretization.cpython-312.pyc
│   │   │   │   ├── test_encoders.cpython-312.pyc
│   │   │   │   ├── test_function_transformer.cpython-312.pyc
│   │   │   │   ├── test_label.cpython-312.pyc
│   │   │   │   ├── test_polynomial.cpython-312.pyc
│   │   │   │   └── test_target_encoder.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_common.py
│   │   │   ├── test_data.py
│   │   │   ├── test_discretization.py
│   │   │   ├── test_encoders.py
│   │   │   ├── test_function_transformer.py
│   │   │   ├── test_label.py
│   │   │   ├── test_polynomial.py
│   │   │   └── test_target_encoder.py
│   │   ├── __init__.py
│   │   ├── _csr_polynomial_expansion.cp312-win_amd64.lib
│   │   ├── _csr_polynomial_expansion.cp312-win_amd64.pyd
│   │   ├── _csr_polynomial_expansion.pyx
│   │   ├── _data.py
│   │   ├── _discretization.py
│   │   ├── _encoders.py
│   │   ├── _function_transformer.py
│   │   ├── _label.py
│   │   ├── _polynomial.py
│   │   ├── _target_encoder.py
│   │   ├── _target_encoder_fast.cp312-win_amd64.lib
│   │   ├── _target_encoder_fast.cp312-win_amd64.pyd
│   │   ├── _target_encoder_fast.pyx
│   │   └── meson.build
│   ├── semi_supervised/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _label_propagation.cpython-312.pyc
│   │   │   └── _self_training.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_label_propagation.cpython-312.pyc
│   │   │   │   └── test_self_training.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_label_propagation.py
│   │   │   └── test_self_training.py
│   │   ├── __init__.py
│   │   ├── _label_propagation.py
│   │   └── _self_training.py
│   ├── svm/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _base.cpython-312.pyc
│   │   │   ├── _bounds.cpython-312.pyc
│   │   │   └── _classes.cpython-312.pyc
│   │   ├── src/
│   │   │   ├── liblinear/
│   │   │   │   ├── _cython_blas_helpers.h
│   │   │   │   ├── COPYRIGHT
│   │   │   │   ├── liblinear_helper.c
│   │   │   │   ├── linear.cpp
│   │   │   │   ├── linear.h
│   │   │   │   ├── tron.cpp
│   │   │   │   └── tron.h
│   │   │   ├── libsvm/
│   │   │   │   ├── _svm_cython_blas_helpers.h
│   │   │   │   ├── LIBSVM_CHANGES
│   │   │   │   ├── libsvm_helper.c
│   │   │   │   ├── libsvm_sparse_helper.c
│   │   │   │   ├── libsvm_template.cpp
│   │   │   │   ├── svm.cpp
│   │   │   │   └── svm.h
│   │   │   └── newrand/
│   │   │       └── newrand.h
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_bounds.cpython-312.pyc
│   │   │   │   ├── test_sparse.cpython-312.pyc
│   │   │   │   └── test_svm.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_bounds.py
│   │   │   ├── test_sparse.py
│   │   │   └── test_svm.py
│   │   ├── __init__.py
│   │   ├── _base.py
│   │   ├── _bounds.py
│   │   ├── _classes.py
│   │   ├── _liblinear.cp312-win_amd64.lib
│   │   ├── _liblinear.cp312-win_amd64.pyd
│   │   ├── _liblinear.pxi
│   │   ├── _liblinear.pyx
│   │   ├── _libsvm.cp312-win_amd64.lib
│   │   ├── _libsvm.cp312-win_amd64.pyd
│   │   ├── _libsvm.pxi
│   │   ├── _libsvm.pyx
│   │   ├── _libsvm_sparse.cp312-win_amd64.lib
│   │   ├── _libsvm_sparse.cp312-win_amd64.pyd
│   │   ├── _libsvm_sparse.pyx
│   │   ├── _newrand.cp312-win_amd64.lib
│   │   ├── _newrand.cp312-win_amd64.pyd
│   │   ├── _newrand.pyx
│   │   └── meson.build
│   ├── tests/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── metadata_routing_common.cpython-312.pyc
│   │   │   ├── test_base.cpython-312.pyc
│   │   │   ├── test_build.cpython-312.pyc
│   │   │   ├── test_calibration.cpython-312.pyc
│   │   │   ├── test_check_build.cpython-312.pyc
│   │   │   ├── test_common.cpython-312.pyc
│   │   │   ├── test_config.cpython-312.pyc
│   │   │   ├── test_discriminant_analysis.cpython-312.pyc
│   │   │   ├── test_docstring_parameters.cpython-312.pyc
│   │   │   ├── test_docstring_parameters_consistency.cpython-312.pyc
│   │   │   ├── test_docstrings.cpython-312.pyc
│   │   │   ├── test_dummy.cpython-312.pyc
│   │   │   ├── test_init.cpython-312.pyc
│   │   │   ├── test_isotonic.cpython-312.pyc
│   │   │   ├── test_kernel_approximation.cpython-312.pyc
│   │   │   ├── test_kernel_ridge.cpython-312.pyc
│   │   │   ├── test_metadata_routing.cpython-312.pyc
│   │   │   ├── test_metaestimators.cpython-312.pyc
│   │   │   ├── test_metaestimators_metadata_routing.cpython-312.pyc
│   │   │   ├── test_min_dependencies_consistency.cpython-312.pyc
│   │   │   ├── test_multiclass.cpython-312.pyc
│   │   │   ├── test_multioutput.cpython-312.pyc
│   │   │   ├── test_naive_bayes.cpython-312.pyc
│   │   │   ├── test_pipeline.cpython-312.pyc
│   │   │   ├── test_public_functions.cpython-312.pyc
│   │   │   └── test_random_projection.cpython-312.pyc
│   │   ├── __init__.py
│   │   ├── metadata_routing_common.py
│   │   ├── test_base.py
│   │   ├── test_build.py
│   │   ├── test_calibration.py
│   │   ├── test_check_build.py
│   │   ├── test_common.py
│   │   ├── test_config.py
│   │   ├── test_discriminant_analysis.py
│   │   ├── test_docstring_parameters.py
│   │   ├── test_docstring_parameters_consistency.py
│   │   ├── test_docstrings.py
│   │   ├── test_dummy.py
│   │   ├── test_init.py
│   │   ├── test_isotonic.py
│   │   ├── test_kernel_approximation.py
│   │   ├── test_kernel_ridge.py
│   │   ├── test_metadata_routing.py
│   │   ├── test_metaestimators.py
│   │   ├── test_metaestimators_metadata_routing.py
│   │   ├── test_min_dependencies_consistency.py
│   │   ├── test_multiclass.py
│   │   ├── test_multioutput.py
│   │   ├── test_naive_bayes.py
│   │   ├── test_pipeline.py
│   │   ├── test_public_functions.py
│   │   └── test_random_projection.py
│   ├── tree/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _classes.cpython-312.pyc
│   │   │   ├── _export.cpython-312.pyc
│   │   │   └── _reingold_tilford.cpython-312.pyc
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_export.cpython-312.pyc
│   │   │   │   ├── test_fenwick.cpython-312.pyc
│   │   │   │   ├── test_monotonic_tree.cpython-312.pyc
│   │   │   │   ├── test_reingold_tilford.cpython-312.pyc
│   │   │   │   ├── test_split.cpython-312.pyc
│   │   │   │   ├── test_swap.cpython-312.pyc
│   │   │   │   └── test_tree.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_export.py
│   │   │   ├── test_fenwick.py
│   │   │   ├── test_monotonic_tree.py
│   │   │   ├── test_reingold_tilford.py
│   │   │   ├── test_split.py
│   │   │   ├── test_swap.py
│   │   │   └── test_tree.py
│   │   ├── __init__.py
│   │   ├── _classes.py
│   │   ├── _criterion.cp312-win_amd64.lib
│   │   ├── _criterion.cp312-win_amd64.pyd
│   │   ├── _criterion.pxd
│   │   ├── _criterion.pyx
│   │   ├── _export.py
│   │   ├── _partitioner.cp312-win_amd64.lib
│   │   ├── _partitioner.cp312-win_amd64.pyd
│   │   ├── _partitioner.pxd
│   │   ├── _partitioner.pyx
│   │   ├── _reingold_tilford.py
│   │   ├── _splitter.cp312-win_amd64.lib
│   │   ├── _splitter.cp312-win_amd64.pyd
│   │   ├── _splitter.pxd
│   │   ├── _splitter.pyx
│   │   ├── _tree.cp312-win_amd64.lib
│   │   ├── _tree.cp312-win_amd64.pyd
│   │   ├── _tree.pxd
│   │   ├── _tree.pyx
│   │   ├── _utils.cp312-win_amd64.lib
│   │   ├── _utils.cp312-win_amd64.pyd
│   │   ├── _utils.pxd
│   │   ├── _utils.pyx
│   │   └── meson.build
│   ├── utils/
│   │   ├── __pycache__/
│   │   │   ├── __init__.cpython-312.pyc
│   │   │   ├── _arpack.cpython-312.pyc
│   │   │   ├── _array_api.cpython-312.pyc
│   │   │   ├── _available_if.cpython-312.pyc
│   │   │   ├── _bunch.cpython-312.pyc
│   │   │   ├── _chunking.cpython-312.pyc
│   │   │   ├── _dataframe.cpython-312.pyc
│   │   │   ├── _encode.cpython-312.pyc
│   │   │   ├── _indexing.cpython-312.pyc
│   │   │   ├── _mask.cpython-312.pyc
│   │   │   ├── _metadata_requests.cpython-312.pyc
│   │   │   ├── _missing.cpython-312.pyc
│   │   │   ├── _mocking.cpython-312.pyc
│   │   │   ├── _optional_dependencies.cpython-312.pyc
│   │   │   ├── _param_validation.cpython-312.pyc
│   │   │   ├── _plotting.cpython-312.pyc
│   │   │   ├── _pprint.cpython-312.pyc
│   │   │   ├── _response.cpython-312.pyc
│   │   │   ├── _set_output.cpython-312.pyc
│   │   │   ├── _show_versions.cpython-312.pyc
│   │   │   ├── _sparse.cpython-312.pyc
│   │   │   ├── _tags.cpython-312.pyc
│   │   │   ├── _testing.cpython-312.pyc
│   │   │   ├── _unique.cpython-312.pyc
│   │   │   ├── _user_interface.cpython-312.pyc
│   │   │   ├── class_weight.cpython-312.pyc
│   │   │   ├── deprecation.cpython-312.pyc
│   │   │   ├── discovery.cpython-312.pyc
│   │   │   ├── estimator_checks.cpython-312.pyc
│   │   │   ├── extmath.cpython-312.pyc
│   │   │   ├── fixes.cpython-312.pyc
│   │   │   ├── graph.cpython-312.pyc
│   │   │   ├── metadata_routing.cpython-312.pyc
│   │   │   ├── metaestimators.cpython-312.pyc
│   │   │   ├── multiclass.cpython-312.pyc
│   │   │   ├── optimize.cpython-312.pyc
│   │   │   ├── parallel.cpython-312.pyc
│   │   │   ├── random.cpython-312.pyc
│   │   │   ├── sparsefuncs.cpython-312.pyc
│   │   │   ├── stats.cpython-312.pyc
│   │   │   └── validation.cpython-312.pyc
│   │   ├── _repr_html/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── base.cpython-312.pyc
│   │   │   │   ├── common.cpython-312.pyc
│   │   │   │   ├── estimator.cpython-312.pyc
│   │   │   │   ├── features.cpython-312.pyc
│   │   │   │   ├── fitted_attributes.cpython-312.pyc
│   │   │   │   └── params.cpython-312.pyc
│   │   │   ├── tests/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   │   ├── test_attributes.cpython-312.pyc
│   │   │   │   │   ├── test_estimator.cpython-312.pyc
│   │   │   │   │   ├── test_features.cpython-312.pyc
│   │   │   │   │   ├── test_js.cpython-312.pyc
│   │   │   │   │   └── test_params.cpython-312.pyc
│   │   │   │   ├── __init__.py
│   │   │   │   ├── test_attributes.py
│   │   │   │   ├── test_estimator.py
│   │   │   │   ├── test_features.py
│   │   │   │   ├── test_js.py
│   │   │   │   └── test_params.py
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── common.py
│   │   │   ├── estimator.css
│   │   │   ├── estimator.js
│   │   │   ├── estimator.py
│   │   │   ├── features.css
│   │   │   ├── features.py
│   │   │   ├── fitted_attributes.py
│   │   │   ├── params.css
│   │   │   └── params.py
│   │   ├── _test_common/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   └── instance_generator.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   └── instance_generator.py
│   │   ├── src/
│   │   │   ├── MurmurHash3.cpp
│   │   │   └── MurmurHash3.h
│   │   ├── tests/
│   │   │   ├── __pycache__/
│   │   │   │   ├── __init__.cpython-312.pyc
│   │   │   │   ├── test_arpack.cpython-312.pyc
│   │   │   │   ├── test_array_api.cpython-312.pyc
│   │   │   │   ├── test_arrayfuncs.cpython-312.pyc
│   │   │   │   ├── test_bitset.cpython-312.pyc
│   │   │   │   ├── test_bunch.cpython-312.pyc
│   │   │   │   ├── test_chunking.cpython-312.pyc
│   │   │   │   ├── test_class_weight.cpython-312.pyc
│   │   │   │   ├── test_cython_blas.cpython-312.pyc
│   │   │   │   ├── test_dataframe.cpython-312.pyc
│   │   │   │   ├── test_deprecation.cpython-312.pyc
│   │   │   │   ├── test_encode.cpython-312.pyc
│   │   │   │   ├── test_estimator_checks.cpython-312.pyc
│   │   │   │   ├── test_extmath.cpython-312.pyc
│   │   │   │   ├── test_fast_dict.cpython-312.pyc
│   │   │   │   ├── test_fixes.cpython-312.pyc
│   │   │   │   ├── test_graph.cpython-312.pyc
│   │   │   │   ├── test_indexing.cpython-312.pyc
│   │   │   │   ├── test_mask.cpython-312.pyc
│   │   │   │   ├── test_metaestimators.cpython-312.pyc
│   │   │   │   ├── test_missing.cpython-312.pyc
│   │   │   │   ├── test_mocking.cpython-312.pyc
│   │   │   │   ├── test_multiclass.cpython-312.pyc
│   │   │   │   ├── test_murmurhash.cpython-312.pyc
│   │   │   │   ├── test_optimize.cpython-312.pyc
│   │   │   │   ├── test_parallel.cpython-312.pyc
│   │   │   │   ├── test_param_validation.cpython-312.pyc
│   │   │   │   ├── test_plotting.cpython-312.pyc
│   │   │   │   ├── test_pprint.cpython-312.pyc
│   │   │   │   ├── test_random.cpython-312.pyc
│   │   │   │   ├── test_response.cpython-312.pyc
│   │   │   │   ├── test_seq_dataset.cpython-312.pyc
│   │   │   │   ├── test_set_output.cpython-312.pyc
│   │   │   │   ├── test_shortest_path.cpython-312.pyc
│   │   │   │   ├── test_show_versions.cpython-312.pyc
│   │   │   │   ├── test_sorting.cpython-312.pyc
│   │   │   │   ├── test_sparse.cpython-312.pyc
│   │   │   │   ├── test_sparsefuncs.cpython-312.pyc
│   │   │   │   ├── test_stats.cpython-312.pyc
│   │   │   │   ├── test_tags.cpython-312.pyc
│   │   │   │   ├── test_testing.cpython-312.pyc
│   │   │   │   ├── test_typedefs.cpython-312.pyc
│   │   │   │   ├── test_unique.cpython-312.pyc
│   │   │   │   ├── test_user_interface.cpython-312.pyc
│   │   │   │   ├── test_validation.cpython-312.pyc
│   │   │   │   └── test_weight_vector.cpython-312.pyc
│   │   │   ├── __init__.py
│   │   │   ├── test_arpack.py
│   │   │   ├── test_array_api.py
│   │   │   ├── test_arrayfuncs.py
│   │   │   ├── test_bitset.py
│   │   │   ├── test_bunch.py
│   │   │   ├── test_chunking.py
│   │   │   ├── test_class_weight.py
│   │   │   ├── test_cython_blas.py
│   │   │   ├── test_dataframe.py
│   │   │   ├── test_deprecation.py
│   │   │   ├── test_encode.py
│   │   │   ├── test_estimator_checks.py
│   │   │   ├── test_extmath.py
│   │   │   ├── test_fast_dict.py
│   │   │   ├── test_fixes.py
│   │   │   ├── test_graph.py
│   │   │   ├── test_indexing.py
│   │   │   ├── test_mask.py
│   │   │   ├── test_metaestimators.py
│   │   │   ├── test_missing.py
│   │   │   ├── test_mocking.py
│   │   │   ├── test_multiclass.py
│   │   │   ├── test_murmurhash.py
│   │   │   ├── test_optimize.py
│   │   │   ├── test_parallel.py
│   │   │   ├── test_param_validation.py
│   │   │   ├── test_plotting.py
│   │   │   ├── test_pprint.py
│   │   │   ├── test_random.py
│   │   │   ├── test_response.py
│   │   │   ├── test_seq_dataset.py
│   │   │   ├── test_set_output.py
│   │   │   ├── test_shortest_path.py
│   │   │   ├── test_show_versions.py
│   │   │   ├── test_sorting.py
│   │   │   ├── test_sparse.py
│   │   │   ├── test_sparsefuncs.py
│   │   │   ├── test_stats.py
│   │   │   ├── test_tags.py
│   │   │   ├── test_testing.py
│   │   │   ├── test_typedefs.py
│   │   │   ├── test_unique.py
│   │   │   ├── test_user_interface.py
│   │   │   ├── test_validation.py
│   │   │   └── test_weight_vector.py
│   │   ├── __init__.py
│   │   ├── _arpack.py
│   │   ├── _array_api.py
│   │   ├── _available_if.py
│   │   ├── _bitset.cp312-win_amd64.lib
│   │   ├── _bitset.cp312-win_amd64.pyd
│   │   ├── _bitset.pxd
│   │   ├── _bitset.pyx
│   │   ├── _blas_int.pxi.in
│   │   ├── _bunch.py
│   │   ├── _chunking.py
│   │   ├── _cython_blas.cp312-win_amd64.lib
│   │   ├── _cython_blas.cp312-win_amd64.pyd
│   │   ├── _cython_blas.pxd
│   │   ├── _cython_blas.pyx
│   │   ├── _dataframe.py
│   │   ├── _encode.py
│   │   ├── _fast_dict.cp312-win_amd64.lib
│   │   ├── _fast_dict.cp312-win_amd64.pyd
│   │   ├── _fast_dict.pxd
│   │   ├── _fast_dict.pyx
│   │   ├── _heap.cp312-win_amd64.lib
│   │   ├── _heap.cp312-win_amd64.pyd
│   │   ├── _heap.pxd
│   │   ├── _heap.pyx
│   │   ├── _indexing.py
│   │   ├── _isfinite.cp312-win_amd64.lib
│   │   ├── _isfinite.cp312-win_amd64.pyd
│   │   ├── _isfinite.pyx
│   │   ├── _mask.py
│   │   ├── _metadata_requests.py
│   │   ├── _missing.py
│   │   ├── _mocking.py
│   │   ├── _openmp_helpers.cp312-win_amd64.lib
│   │   ├── _openmp_helpers.cp312-win_amd64.pyd
│   │   ├── _openmp_helpers.pxd
│   │   ├── _openmp_helpers.pyx
│   │   ├── _optional_dependencies.py
│   │   ├── _param_validation.py
│   │   ├── _plotting.py
│   │   ├── _pprint.py
│   │   ├── _random.cp312-win_amd64.lib
│   │   ├── _random.cp312-win_amd64.pyd
│   │   ├── _random.pxd
│   │   ├── _random.pyx
│   │   ├── _response.py
│   │   ├── _seq_dataset.cp312-win_amd64.lib
│   │   ├── _seq_dataset.cp312-win_amd64.pyd
│   │   ├── _seq_dataset.pxd.tp
│   │   ├── _seq_dataset.pyx.tp
│   │   ├── _set_output.py
│   │   ├── _show_versions.py
│   │   ├── _sorting.cp312-win_amd64.lib
│   │   ├── _sorting.cp312-win_amd64.pyd
│   │   ├── _sorting.pxd
│   │   ├── _sorting.pyx
│   │   ├── _sparse.py
│   │   ├── _tags.py
│   │   ├── _testing.py
│   │   ├── _typedefs.cp312-win_amd64.lib
│   │   ├── _typedefs.cp312-win_amd64.pyd
│   │   ├── _typedefs.pxd
│   │   ├── _typedefs.pyx
│   │   ├── _unique.py
│   │   ├── _user_interface.py
│   │   ├── _vector_sentinel.cp312-win_amd64.lib
│   │   ├── _vector_sentinel.cp312-win_amd64.pyd
│   │   ├── _vector_sentinel.pxd
│   │   ├── _vector_sentinel.pyx
│   │   ├── _weight_vector.cp312-win_amd64.lib
│   │   ├── _weight_vector.cp312-win_amd64.pyd
│   │   ├── _weight_vector.pxd.tp
│   │   ├── _weight_vector.pyx.tp
│   │   ├── arrayfuncs.cp312-win_amd64.lib
│   │   ├── arrayfuncs.cp312-win_amd64.pyd
│   │   ├── arrayfuncs.pyx
│   │   ├── class_weight.py
│   │   ├── deprecation.py
│   │   ├── discovery.py
│   │   ├── estimator_checks.py
│   │   ├── extmath.py
│   │   ├── fixes.py
│   │   ├── graph.py
│   │   ├── meson.build
│   │   ├── metadata_routing.py
│   │   ├── metaestimators.py
│   │   ├── multiclass.py
│   │   ├── murmurhash.cp312-win_amd64.lib
│   │   ├── murmurhash.cp312-win_amd64.pyd
│   │   ├── murmurhash.pxd
│   │   ├── murmurhash.pyx
│   │   ├── optimize.py
│   │   ├── parallel.py
│   │   ├── random.py
│   │   ├── sparsefuncs.py
│   │   ├── sparsefuncs_fast.cp312-win_amd64.lib
│   │   ├── sparsefuncs_fast.cp312-win_amd64.pyd
│   │   ├── sparsefuncs_fast.pyx
│   │   ├── stats.py
│   │   └── validation.py
│   ├── __init__.py
│   ├── _config.py
│   ├── _cyutility.cp312-win_amd64.lib
│   ├── _cyutility.cp312-win_amd64.pyd
│   ├── _distributor_init.py
│   ├── _isotonic.cp312-win_amd64.lib
│   ├── _isotonic.cp312-win_amd64.pyd
│   ├── _isotonic.pyx
│   ├── _min_dependencies.py
│   ├── base.py
│   ├── calibration.py
│   ├── conftest.py
│   ├── discriminant_analysis.py
│   ├── dummy.py
│   ├── exceptions.py
│   ├── isotonic.py
│   ├── kernel_approximation.py
│   ├── kernel_ridge.py
│   ├── meson.build
│   ├── multiclass.py
│   ├── multioutput.py
│   ├── naive_bayes.py
│   ├── pipeline.py
│   └── random_projection.py
├── threadpoolctl-3.8.0.dist-info/
│   ├── licenses/
│   │   └── LICENSE
│   ├── INSTALLER
│   ├── METADATA
│   ├── RECORD
│   ├── REQUESTED
│   └── WHEEL
├── py.py
└── threadpoolctl.py
```

</details>

Đã có `data/processed/fixed5km_v1/` (dataset 430 hàng và manifest), `models/fixed5km_v1/` (bundle và metric validation/test) và `reports/fixed5km_v1/` (kiểm tra suy luận offline). Đây là pilot theo nhãn vùng báo cáo/đối chứng; xem [lệnh chạy và giới hạn](PIPELINE.md).

Bộ kiểm thử hiện có 17 test đã pass, gồm tổng hợp vùng, coverage, footprint và fit preprocessing chỉ trên train. Mẫu nguồn/sự kiện chưa xác minh đầy đủ, nên metric pilot chưa phải xác suất sạt thực tế.

## Dữ liệu đầu vào

`data/raw/` hiện có **bộ mở rộng 503 bản ghi**: 374 hàng gốc + 129 hàng bổ sung qua tra cứu nguồn. Dùng file `sat-lo-nui-tay-bac-expanded-2026-11-30.json` khi bắt đầu làm data mới. JSON, JSONL và Markdown là ba biểu diễn của cùng một bộ, không cộng số hàng giữa chúng.

Bộ gốc `sat-lo-nui-tay-bac-2016-2026.*` vẫn giữ nguyên, bản ngoài repo vẫn còn. Không cộng bộ gốc vào bộ mở rộng lần nữa. Tất cả mới có mô tả vị trí, thời gian và nguồn, **chưa có tọa độ đã xác minh**; 503 hàng raw chưa đồng nghĩa 503 sự kiện/ô GIS độc lập hoặc nhãn dương đủ dùng. Chi tiết độ chính xác nguồn, lý trình gần nhau và các trường hợp giữ ngoài ở [README dữ liệu](data/raw/README.md).

12 raster và ba vector GIS giữ tại thư mục `QGIS/ie402/` bên ngoài repo; project QGIS hiện tại là `QGIS/tesst2.qgz`. Tính từ repo, vị trí dữ liệu là `../QGIS/ie402/`. Tài liệu trong `docs/research/` là ghi chú đọc bài báo; thư mục `research/` này chứa công việc làm data và model.

## Thứ tự bắt đầu

1. Dùng inventory sạch 423 hàng, giữ nguyên nguồn và `uncertainty_m` như metadata.
2. Tổng hợp 12 lớp GIS trong vòng 5000 m cho mọi mẫu; dùng schema 47 feature.
3. Khóa phân vùng, kiểm tra footprint, lấy đối chứng cũng có bán kính 5000 m; lưu dataset/manifest theo phiên bản mới.
4. Chọn classifier bằng validation AP và ngưỡng bằng validation F1; không fit hoặc chọn bằng test.
5. Đánh giá, lưu bundle fixed5km và suy luận offline từ tọa độ; tích hợp WebGIS sau.

Không tự gán tâm xã thành vị trí sạt lở chính xác hoặc coi nơi chưa có báo cáo là âm chắc chắn. Không dùng test để chọn model/ngưỡng. Tên, thứ tự và cách tổng hợp feature phải được lưu trong schema để pipeline offline và backend sử dụng giống nhau; 27 tỷ lệ đá/lớp phủ của flow mới đã là cột số.

## Chạy code pipeline

Đọc [hướng dẫn từng lệnh](PIPELINE.md). Mở PowerShell trong `research/`:

```powershell
.\run.ps1 test -q
.\run.ps1 --help
```

Máy hiện tại đã cài ML vào `.deps/`, dùng Python/GDAL của QGIS 4.2.3. `inventory_coordinate_template.csv` hiện có 459 hàng; `inventory_5km_cleaned.csv` có 423 hàng. `prepare-inventory` là lệnh khởi tạo lịch sử, không dùng để thay thế các bảng đã làm sạch. `reports/gis_manifest.json` là kiểm tra GIS thật. Model trong test là mô phỏng trong thư mục tạm, không phải model pilot thực đã lưu riêng. CLI vùng dùng `region_experiment.py`, không đi qua các lệnh tại điểm của `run.ps1`.
