# Nghiên cứu và huấn luyện mô hình sạt lở

Thư mục làm việc cho workflow đã thống nhất: chuẩn bị inventory, định vị, tạo mẫu đối chứng, lấy thuộc tính GIS, chia train/valid/test theo nhóm không gian, huấn luyện và đánh giá model.

Phiên bản đầu đánh giá **nhạy cảm sạt lở theo vị trí, chưa có mưa**. Baseline dùng đủ 12 đầu vào GIS; loại đá và lớp phủ mã hóa one-hot, tạo vector ban đầu 37 thành phần. MLP nhỏ được so sánh với các mô hình đơn giản và mô hình cây.

- [Workflow chi tiết](../docs/ml_training_workflow.md)
- [Các bài nghiên cứu gần đây](../docs/research/2026-11-30-recent-landslide-ml.md)
- [Dữ liệu 374 địa điểm dạng bảng dễ đọc](data/raw/sat-lo-nui-tay-bac-2016-2026.md)
- [Dữ liệu JSON để xử lý](data/raw/sat-lo-nui-tay-bac-2016-2026.json)

## Cấu trúc

```text
research/
├── README.md
├── data/
│   ├── raw/          # Bản nguồn; hiện có bộ 374 địa điểm
│   ├── interim/      # Inventory làm việc, định vị và rà soát nhãn
│   └── processed/    # Feature, mẫu đối chứng và split dùng để học
├── src/              # Mã xử lý dữ liệu, train, đánh giá và suy luận
├── configs/          # Cấu hình dữ liệu, lấy mẫu, chia tập và model
├── models/           # Model đã học và bộ tiền xử lý theo phiên bản
└── reports/          # Kết quả validation/test, hình và model card
```

Đã có code pipeline và kiểm thử. Chưa có dataset/model nghiên cứu thật vì inventory chưa có tọa độ đã xác minh. Không có accuracy thật ở giai đoạn này.

## Dữ liệu đầu vào

`data/raw/` chứa ba biểu diễn JSON, JSONL và Markdown của **cùng 374 địa điểm**, không phải ba bộ mẫu độc lập. Các bản này được chép nguyên nội dung từ thư mục môn học; bản nguồn ngoài repo vẫn còn. Khi nghiên cứu trong repo, dùng bản tại `research/data/raw/` làm đầu vào chuẩn của nhánh này.

Các bản ghi có mô tả vị trí, thời gian và nguồn tham khảo, **chưa có tọa độ**. 374 địa điểm chưa đồng nghĩa 374 sự kiện/ô raster độc lập hoặc 374 nhãn dương đã được xác minh đủ dùng.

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

Máy hiện tại đã cài ML vào `.deps/`, dùng Python/GDAL của QGIS 4.2.3. `data/interim/inventory_coordinate_template.csv` là bảng bổ sung tọa độ cho 374 bản ghi; `reports/gis_manifest.json` là kiểm tra GIS thật. Model trong test là mô phỏng trong thư mục tạm, không phải model nghiên cứu đã học.
