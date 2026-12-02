# Nghiên cứu và huấn luyện mô hình sạt lở

Thư mục làm việc cho workflow đã thống nhất: chuẩn bị inventory, định vị, tạo mẫu đối chứng, lấy thuộc tính GIS, chia train/valid/test theo nhóm không gian, huấn luyện và đánh giá model.

**Mục tiêu cập nhật ngày 02/12/2026:** bỏ model B, chỉ giữ **A phân loại nhạy cảm trong vùng bán kính riêng từng điểm**. Khi train, bán kính vùng bằng `uncertainty_m`; model ứng viên nhận 47 thống kê GIS trong vùng đó cộng bán kính vùng, tổng 48 feature. Cần so với baseline cùng 47 thống kê nhưng không nhận trực tiếp cột bán kính để kiểm tra phần cải thiện thực tế.

Dùng [inventory sạch](data/interim/inventory_5km_cleaned.csv) 423 hàng, nhận bán kính nguồn không quá 5 km; đã tách 1 hàng ngoài AOI, 13 hàng thiếu GIS tại tâm và 22 hàng trùng ô. [Biên bản](reports/inventory_cleanup_5km_20261202/verification.json) và [quan hệ đại diện](reports/inventory_cleanup_5km_20261202/duplicate_cell_members.csv) giữ nguồn để truy vết. Cột `analysis_radius_m=5000` có trong CSV là metadata kế thừa; dataset sinh mới đặt lại theo `uncertainty_m` từng mẫu dương, không sửa CSV nguồn.

**Flow hiện hành:** khóa phân vùng → đối chứng có bán kính lấy từ phân bố dương train → tổng hợp GIS theo bán kính từng mẫu → so A0 (47 feature) với A1 (47 feature + bán kính) trên cùng validation → khóa model/ngưỡng → test → WebGIS nhận tọa độ và bán kính được cung cấp. Thêm phép kiểm tra chỉ dùng bán kính để phát hiện model học thiên lệch nguồn/lấy mẫu. Không có bước tự dự đoán bán kính. [Workflow chi tiết](../docs/ml_training_workflow.md) mô tả protocol và cách đánh giá.

Pilot đã cho thấy cải thiện nhẹ với Logistic Regression, chưa đủ kết luận ổn định cho phân vùng khác. Đầu ra là điểm nhạy cảm của vùng được cung cấp; bán kính nguồn là mức bất định định vị, không phải phạm vi đất đá lan tới.

Đã triển khai CLI vùng riêng `region_experiment.py` (prepare/train/predict), tổng hợp GIS, schema 47/48 chiều, lấy đối chứng và kiểm tra footprint. Pilot giữ 260 mẫu báo cáo + 260 đối chứng; A1 Logistic Regression được chọn trước test. Valid AP A0/A1 là 0,6398/0,6538; test AP là 0,8453/0,8679. RF chưa cải thiện trên test. [Chi tiết pilot](../docs/ml_training_workflow.md#10-pilot-đã-chạy-ngày-02122026) ghi rõ test 46 hàng và giới hạn đối chứng. CLI tại điểm 37 chiều vẫn giữ riêng; chưa tích hợp WebGIS hoặc chạy GBDT/MLP cho vùng.

- [Workflow chi tiết](../docs/ml_training_workflow.md)
- [Các bài nghiên cứu gần đây](../docs/research/2026-11-30-recent-landslide-ml.md)
- [Bộ raw mở rộng: 503 bản ghi có nguồn](data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.md)
- [JSON mở rộng để xử lý](data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.json)
- [Bản gốc 374 địa điểm để đối chiếu](data/raw/sat-lo-nui-tay-bac-2016-2026.md)
- [Nhật ký thu thập và kiểm tra trùng](../docs/research/2026-11-30-inventory-expansion.md)

## Cấu trúc thư mục và các file hiện tại

```text
research/
├── README.md                         # Tổng quan, cấu trúc và thứ tự làm việc
├── PIPELINE.md                       # Hướng dẫn chạy từng lệnh và giới hạn hiện tại
├── run.ps1                           # Chạy pipeline bằng Python của QGIS trên Windows
├── run.py                            # Điểm vào Python; nạp src/.deps, chạy CLI hoặc test
├── requirements-qgis.txt             # Phiên bản thư viện ML và kiểm thử cần cài
├── .gitignore                        # Bỏ qua thư viện cục bộ và đầu ra sinh tự động
├── configs/
│   ├── README.md                     # Giải thích cấu hình thí nghiệm
│   └── default.json                  # Đường dẫn GIS, block, split, đối chứng, seed, model
├── data/
│   ├── raw/                          # Dữ liệu nguồn, giữ nguyên nội dung
│   │   ├── README.md                 # Bộ mở rộng 503 hàng, bộ gốc và quy tắc sử dụng
│   │   ├── sat-lo-nui-tay-bac-2016-2026.json   # Toàn bộ bản ghi trong một mảng JSON
│   │   ├── sat-lo-nui-tay-bac-2016-2026.jsonl  # Mỗi dòng là một bản ghi JSON
│   │   ├── sat-lo-nui-tay-bac-2016-2026.md     # Bảng gốc 374 hàng
│   │   ├── sat-lo-nui-tay-bac-expanded-2026-11-30.json           # Raw mở rộng 503 hàng
│   │   ├── sat-lo-nui-tay-bac-expanded-2026-11-30.jsonl          # Cùng dữ liệu, mỗi dòng một hàng
│   │   ├── sat-lo-nui-tay-bac-expanded-2026-11-30.md             # Bảng đọc và nguồn từng hàng
│   │   ├── sat-lo-nui-tay-bac-expanded-2026-11-30.manifest.json  # Thống kê, checksum, gộp/chờ đối chiếu
│   │   └── additions/                # Dữ liệu thu thập bổ sung, chưa có tọa độ
│   │       ├── README.md             # Quy tắc giữ/gộp/chờ đối chiếu
│   │       ├── 2026-11-30-lai-chau.json   # 35 ứng viên, giữ 33
│   │       ├── 2026-11-30-dien-bien.json  # 44 ứng viên, giữ 43
│   │       ├── 2026-11-30-son-la.json     # 22 ứng viên, giữ 22
│   │       └── 2026-11-30-yen-bai.json    # 33 ứng viên, giữ 31
│   ├── interim/                      # Dữ liệu đang bổ sung và rà soát
│   │   ├── README.md                 # Quy tắc định vị và duyệt chất lượng
│   │   └── inventory_coordinate_template.csv  # 459 bản ghi có tọa độ ước lượng ≤5 km
│   └── processed/                    # Dataset vùng và manifest đã tạo
│       └── README.md                 # Quy tắc lưu feature, đối chứng và split cố định
├── src/
│   ├── README.md                     # Vai trò của các module xử lý
│   └── landslide_research/
│       ├── __init__.py               # Khai báo package và phiên bản code
│       ├── schema.py                 # 12 feature, tên raster, mã danh mục, vector 37 chiều
│       ├── gis.py                    # Đọc GIS, đổi CRS, kiểm tra AOI/NoData, trích feature
│       ├── data.py                   # Inventory, chia vùng, lấy đối chứng, chống trùng tập
│       ├── model.py                  # Train, chọn bằng valid, evaluation, lưu/nạp và predict
│       └── cli.py                    # Các lệnh và hàm nối tọa độ → GIS → model
├── tests/
│   └── test_pipeline.py              # Kiểm thử pipeline, dữ liệu mô phỏng và GIS thật
├── models/                           # Có model pilot vùng region_radius_v1
│   ├── README.md                     # Các artifact của mỗi lần train và cách sử dụng
│   └── .gitignore                    # Không đưa model sinh ra tự động vào Git
└── reports/
    ├── README.md                     # Ý nghĩa báo cáo và cách đọc kết quả
    └── gis_manifest.json             # Kiểm tra GIS thật, số ô hợp lệ và checksum nguồn
```

Các thư mục cục bộ như `.deps/` (thư viện đã cài), `__pycache__/` và `.pytest_cache/` được bỏ qua trong cây trên. Chúng do môi trường chạy tạo ra và không phải dữ liệu nghiên cứu.

Đã có `data/processed/region_radius_v1/` (dataset 520 hàng và manifest), `models/region_radius_v1/` (bundle và metric validation/test) và `reports/region_radius_v1/` (kiểm tra suy luận offline). Đây là pilot theo nhãn vùng báo cáo/đối chứng; xem [lệnh chạy và giới hạn](PIPELINE.md).

Bộ kiểm thử hiện có 15 test đã pass, gồm tổng hợp theo bán kính, coverage, footprint và fit preprocessing chỉ trên train. Mẫu nguồn/sự kiện chưa xác minh đầy đủ, nên metric pilot chưa phải xác suất sạt thực tế.

## Dữ liệu đầu vào

`data/raw/` hiện có **bộ mở rộng 503 bản ghi**: 374 hàng gốc + 129 hàng bổ sung qua tra cứu nguồn. Dùng file `sat-lo-nui-tay-bac-expanded-2026-11-30.json` khi bắt đầu làm data mới. JSON, JSONL và Markdown là ba biểu diễn của cùng một bộ, không cộng số hàng giữa chúng.

Bộ gốc `sat-lo-nui-tay-bac-2016-2026.*` vẫn giữ nguyên, bản ngoài repo vẫn còn. Không cộng bộ gốc vào bộ mở rộng lần nữa. Tất cả mới có mô tả vị trí, thời gian và nguồn, **chưa có tọa độ đã xác minh**; 503 hàng raw chưa đồng nghĩa 503 sự kiện/ô GIS độc lập hoặc nhãn dương đủ dùng. Chi tiết độ chính xác nguồn, lý trình gần nhau và các trường hợp giữ ngoài ở [README dữ liệu](data/raw/README.md).

12 raster và ba vector GIS giữ tại thư mục `QGIS/ie402/` bên ngoài repo; project QGIS hiện tại là `QGIS/tesst2.qgz`. Tính từ repo, vị trí dữ liệu là `../QGIS/ie402/`. Tài liệu trong `docs/research/` là ghi chú đọc bài báo; thư mục `research/` này chứa công việc làm data và model.

## Thứ tự bắt đầu

1. Dùng inventory sạch 423 hàng; giữ raw, nguồn và `uncertainty_m` để truy vết.
2. Trích thử GIS theo bán kính nguồn từng hàng, chốt schema/coverage.
3. Khóa phân vùng, bảo vệ phạm vi trích GIS giữa các tập, lấy đối chứng có bán kính phù hợp rồi lưu dataset/split.
4. So sánh A0 không có feature bán kính với A1 có feature bán kính trên cùng dữ liệu và validation; kiểm tra phụ chỉ dùng bán kính.
5. Khóa phương án, đánh giá test, lưu bundle/schema/metric rồi tích hợp tọa độ + bán kính vào WebGIS.

Không tự gán tâm xã thành vị trí sạt lở chính xác hoặc coi nơi chưa có báo cáo là âm chắc chắn. Không dùng test để chọn model/ngưỡng. Tên, thứ tự và cách tổng hợp feature phải được lưu trong schema để pipeline offline và backend sử dụng giống nhau; 27 tỷ lệ đá/lớp phủ của flow mới đã là cột số.

## Chạy code pipeline

Đọc [hướng dẫn từng lệnh](PIPELINE.md). Mở PowerShell trong `research/`:

```powershell
.\run.ps1 test -q
.\run.ps1 --help
```

Máy hiện tại đã cài ML vào `.deps/`, dùng Python/GDAL của QGIS 4.2.3. `inventory_coordinate_template.csv` hiện có 459 hàng; `inventory_5km_cleaned.csv` có 423 hàng. `prepare-inventory` là lệnh khởi tạo lịch sử, không dùng để thay thế các bảng đã làm sạch. `reports/gis_manifest.json` là kiểm tra GIS thật. Model trong test là mô phỏng trong thư mục tạm, không phải model pilot thực đã lưu riêng. CLI vùng dùng `region_experiment.py`, không đi qua các lệnh tại điểm của `run.ps1`.
