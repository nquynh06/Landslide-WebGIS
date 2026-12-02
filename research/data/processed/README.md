# Dataset dùng cho huấn luyện và đánh giá

Lưu các phiên bản dữ liệu đã qua rà soát từ `../interim/`, mẫu đối chứng, thuộc tính GIS và cách chia tập cố định.

## Bản đã đối chiếu ngày với nguồn

`r3500_dates_reviewed_v1/` giữ 190 hàng của `r3500_dates_v1/` (95 dương + 95 đối chứng), bán kính 3500 m và 47 feature GIS. Sau review của người dùng: 69 mẫu dương một ngày và 25 mẫu có khoảng ngày/tháng; một mẫu khối trượt tái diễn `supp-db-013` chỉ giữ cho GIS. Căn cứ và lựa chọn ngày hiện hành nằm trong chính thư mục này; báo cáo/interim trước đó là snapshot lịch sử. Đối chứng gốc vẫn chưa có ngày.

`r3500_cmorph_v1/` là bản dẫn xuất từ reviewed bằng `cmorph_rainfall.py`: 47 GIS + `rain_24h_mm`, giữ cả cặp dương/đối chứng có mưa đầy đủ, không đổi split. Cửa sổ mưa của đối chứng nằm ở `rainfall_date_*`, không sửa ngày sự kiện gốc. Kiểm tra `rainfall_report.json`, `excluded_rows.csv`, `cmorph_daily_regions.csv`, `source_files.csv` và manifest để biết số hàng thực tế. Trainer `region_experiment.py` đã hỗ trợ schema `regional-cmorph-v1`, tự dùng đủ 48 biến; xem [PIPELINE.md](../../PIPELINE.md), phần 9. Chưa chạy train trên inventory có mưa.

Kết quả lần đầu 02/12/2026: **186 hàng, 93 cặp, 48 biến**, train/valid/test 130/20/36. Loại `supp-db-013` và một đối chứng dư theo protocol thời gian; loại `inventory-0307` cùng đối chứng ghép vì thiếu mưa 21–25/05/2026. Các ngày/khoảng tháng khác được giữ. Nguồn reviewed 190 hàng không bị sửa.

Dataset lịch sử `fixed5km_v1/` có 430 vùng (215 báo cáo + 215 đối chứng), mọi vùng đều có bán kính 5000 m. Train/valid/test lần lượt 312/86/32 hàng; coverage tối thiểu 90% trong phần AOI và không chung ô GIS qua ranh tập. Manifest lưu nguồn 503 hàng dùng loại đối chứng, checksum, fingerprint và schema `regional-fixed5km-v1`. `uncertainty_m` giữ làm metadata, không có trong 47 feature. Pilot `region_radius_v1/` là lịch sử bán kính riêng, không dùng cho flow hiện tại. Xem [workflow](../../../docs/ml_training_workflow.md).

CLI tại điểm cũ xuất các bảng CSV feature, positive split, dataset cùng sidecar `.gis.json`, `.regions.json`, `.summary.json`. Các định dạng có thể bổ sung ở bước nghiên cứu đầy đủ:

- `samples.gpkg`: vị trí mẫu dương/đối chứng và nguồn nhãn.
- `features.parquet`: metadata mẫu, 12 thuộc tính GIS và cờ chất lượng.
- `split_manifest.csv`: `sample_id`, `cell_id`, nhóm sự kiện/không gian và train/valid/test.
- `feature_schema.json`: tên/thứ tự/đơn vị feature, mã danh mục và quy tắc thiếu dữ liệu.

Nên đặt mỗi dataset trong thư mục phiên bản riêng. Giữ checksum và nguồn đầu vào, không thay một dataset đã dùng huấn luyện mà không đổi phiên bản.

Nhãn 0 phải phân biệt đối chứng được xác minh với âm giả định. Các ô/bản ghi cùng nhóm được bảo vệ không xuất hiện ở nhiều tập. Giá trị số được scale và giá trị thiếu được điền bằng pipeline chỉ fit trên train; không chuẩn hóa toàn bộ dataset trước khi split.

Đầu vào số/danh mục ban đầu gồm 10 biến số + 20 cột loại đá + 7 cột lớp phủ sau one-hot = 37 thành phần, chưa tính cờ bổ sung. Tệp GeoPackage bị ignore bởi quy tắc GIS hiện có của repo; không coi Git đã chứa đủ dữ liệu nếu chỉ commit bảng manifest.

Các thư mục phiên bản sinh tự động được ignore khỏi Git; cần bàn giao dataset cùng manifest. Schema fixed5km có 47 thống kê số, không thêm bán kính hoặc one-hot 37 chiều của pipeline tại điểm. Không dùng artifact 48 chiều của pilot lịch sử cho flow mới.

## Output mới khi bạn tự chạy prepare v2

CLI `region_experiment.py prepare --output data/processed/<RunId>` sẽ lọc nguồn theo `0 < uncertainty_m < ANALYSIS_RADIUS_M` và xuất `selected_inventory.csv`, `dataset.csv`, `excluded_positives.csv`, `manifest.json`. Ngưỡng nghiêm ngặt và bán kính GIS được lưu trong manifest. Những thư mục `fixed5km_v1`/`region_radius_v1` đang có ở trên là kết quả lịch sử trước hợp đồng này, không phải dữ liệu v2 đã chạy. Đọc [PIPELINE.md](../../PIPELINE.md) trước khi tự tạo phiên bản mới.
