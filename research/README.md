# Nghiên cứu và huấn luyện mô hình sạt lở

Thư mục làm việc cho workflow đã thống nhất: chuẩn bị inventory, định vị, tạo mẫu đối chứng, lấy thuộc tính GIS, chia train/valid/test theo nhóm không gian, huấn luyện và đánh giá model.

Phiên bản đầu đánh giá **nhạy cảm sạt lở theo vị trí, chưa có mưa**. Baseline dùng đủ 12 đầu vào GIS; loại đá và lớp phủ mã hóa one-hot, tạo vector ban đầu 37 thành phần. MLP nhỏ được so sánh với các mô hình đơn giản và mô hình cây.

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
│   │   └── inventory_coordinate_template.csv  # 374 bản ghi chờ bổ sung tọa độ
│   └── processed/                    # Nơi lưu dataset sau xử lý; chưa có dataset thật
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
├── models/                           # Nơi lưu artifact sau khi train; chưa có model thật
│   ├── README.md                     # Các artifact của mỗi lần train và cách sử dụng
│   └── .gitignore                    # Không đưa model sinh ra tự động vào Git
└── reports/
    ├── README.md                     # Ý nghĩa báo cáo và cách đọc kết quả
    └── gis_manifest.json             # Kiểm tra GIS thật, số ô hợp lệ và checksum nguồn
```

Các thư mục cục bộ như `.deps/` (thư viện đã cài), `__pycache__/` và `.pytest_cache/` được bỏ qua trong cây trên. Chúng do môi trường chạy tạo ra và không phải dữ liệu nghiên cứu.

Sau khi có tọa độ đã duyệt và chạy pipeline, `data/processed/` sẽ có CSV feature/dataset cùng các file metadata; `models/<run_id>/` có model, preprocessing, schema và kết quả validation; `reports/<run_id>/` có kết quả test. Các đầu ra này **chưa được tạo cho dữ liệu thật**; xem tên file và lệnh tạo trong [PIPELINE.md](PIPELINE.md).

Đã có code pipeline và kiểm thử. Chưa có dataset/model nghiên cứu thật vì inventory chưa có tọa độ đã xác minh. Không có accuracy thật ở giai đoạn này.

## Dữ liệu đầu vào

`data/raw/` hiện có **bộ mở rộng 503 bản ghi**: 374 hàng gốc + 129 hàng bổ sung qua tra cứu nguồn. Dùng file `sat-lo-nui-tay-bac-expanded-2026-11-30.json` khi bắt đầu làm data mới. JSON, JSONL và Markdown là ba biểu diễn của cùng một bộ, không cộng số hàng giữa chúng.

Bộ gốc `sat-lo-nui-tay-bac-2016-2026.*` vẫn giữ nguyên, bản ngoài repo vẫn còn. Không cộng bộ gốc vào bộ mở rộng lần nữa. Tất cả mới có mô tả vị trí, thời gian và nguồn, **chưa có tọa độ đã xác minh**; 503 hàng raw chưa đồng nghĩa 503 sự kiện/ô GIS độc lập hoặc nhãn dương đủ dùng. Chi tiết độ chính xác nguồn, lý trình gần nhau và các trường hợp giữ ngoài ở [README dữ liệu](data/raw/README.md).

12 raster và ba vector GIS giữ tại thư mục `QGIS/ie402/` bên ngoài repo; project QGIS hiện tại là `QGIS/tesst2.qgz`. Tính từ repo, vị trí dữ liệu là `../QGIS/ie402/`. Tài liệu trong `docs/research/` là ghi chú đọc bài báo; thư mục `research/` này chứa công việc làm data và model.

## Thứ tự bắt đầu

1. Đọc inventory trong `data/raw/`, giữ nguyên bản nguồn.
2. Làm sạch, định vị và ghi độ chính xác trong `data/interim/`.
3. Chốt đơn vị mẫu/nhóm không gian, tạo đối chứng và trích GIS; lưu dataset và split vào `data/processed/`.
4. Chạy pipeline trong `src/`, cấu hình ở `configs/`; chỉ fit tiền xử lý trên train.
5. Lưu model/tiền xử lý theo phiên bản ở `models/` và kết quả đánh giá ở `reports/`.

Không tự gán tâm xã thành vị trí sạt lở chính xác hoặc coi nơi chưa có báo cáo là âm chắc chắn. Không dùng test để chọn model/ngưỡng. Danh mục/thứ tự one-hot phải được lưu để pipeline offline và backend sử dụng giống nhau.

## Chạy code pipeline

Đọc [hướng dẫn từng lệnh](PIPELINE.md). Mở PowerShell trong `research/`:

```powershell
.\run.ps1 test -q
.\run.ps1 --help
```

Máy hiện tại đã cài ML vào `.deps/`, dùng Python/GDAL của QGIS 4.2.3. `data/interim/inventory_coordinate_template.csv` vẫn là bảng cũ cho 374 bản ghi, chưa được thay thế. Khi định vị bộ503, dùng `prepare-inventory --input ...` theo [README dữ liệu](data/raw/README.md) để tạo bảng mới. `reports/gis_manifest.json` là kiểm tra GIS thật. Model trong test là mô phỏng trong thư mục tạm, không phải model nghiên cứu đã học.
