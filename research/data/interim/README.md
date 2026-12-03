# Dữ liệu đang xử lý

Lưu bản làm việc được dẫn xuất từ `../raw/`: làm sạch inventory, định vị, kiểm tra trùng và rà soát chất lượng.

`cmorph_daily_regions.csv` do `cmorph_rainfall.py` xuất: lượng mưa từng ngày UTC+7 theo vùng 3500 m, cùng độ phủ 48 bước nửa giờ. Đây là bảng trung gian để lấy trung bình qua khoảng ngày, không phải bản inventory mới. Đối chứng dùng cửa sổ của mẫu dương ghép trong cùng split; ngày sự kiện gốc không bị sửa. Bản sao bảng này và manifest/nhật ký nguồn nằm trong `processed/r3500_cmorph_v1/`.

## Bản bổ sung ngày đã đối chiếu nguồn

[inventory_5km_dates_reviewed_20261202.csv](inventory_5km_dates_reviewed_20261202.csv) giữ 423 hàng và 64 trường của bản sạch, thêm 6 trường ngày và 7 trường căn cứ (77 cột). Mọi ID đều đối chiếu khớp thời gian/địa điểm/mô tả với raw; không có nghĩa toàn bộ nguồn web đã được mở lại. Rà riêng 50 mẫu dương chưa rõ ngày trong bộ cuối và lưu cả ngày đăng/các khả năng chưa chốt. Bản processed đi kèm là `r3500_dates_reviewed_v1`. CSV gốc được giữ nguyên. Xem [nhật ký và giới hạn](../../reports/date_review_20261202/README.md).

Bản này phục vụ bàn giao và ghép ngày theo ID. `prepare` hiện parse lại `reported_time`, chưa tự giữ các hiệu chỉnh theo nguồn; không dùng nó làm đầu vào rồi bỏ qua bước rà ngày. Dùng các cột ngày trong bản reviewed khi bổ sung mưa.

Sản phẩm dự kiến khi thực hiện:

- `inventory.csv`: mã bản ghi/địa điểm/sự kiện, nguồn, loại quá trình và khoảng thời gian.
- `inventory_geocoded.gpkg`: vị trí hoặc vùng vị trí đã tìm được, CRS và trạng thái định vị.
- `geocoding_review.csv`: căn cứ tọa độ, sai số vị trí, đủ dùng hay chưa và lý do.

Giữ liên kết về bản ghi/URL nguồn. Không ghi đè tệp trong `raw/`; không tự điền tọa độ giả. Vị trí chỉ biết cấp xã/huyện và vị trí có bằng chứng tại vết trượt phải được phân biệt.

Tệp GeoPackage hiện bị `.gitignore` của repo loại khỏi Git; nếu dùng, cần bàn giao riêng cùng metadata/phiên bản. Các bảng CSV rà soát có thể được theo dõi trong Git sau khi kiểm tra nội dung.

Đã cập nhật `inventory_coordinate_template.csv` ngày 02/12/2026 từ bộ 503 bản ghi đã tra tọa độ: giữ **459 dòng có bán kính ước lượng ≤5.000 m**, loại **44 dòng >5.000 m** khỏi CSV này. File có đủ **61 trường** gồm 19 trường của mẫu ban đầu và 42 trường tọa độ, căn cứ nguồn, CRS, mức bất định và rà soát. Giữ nguyên mã bản ghi, thời gian, mô tả và nguồn; bổ sung cả các bản ghi của bộ mở rộng.

Nguồn đồng bộ là `outputs/20261201-resume/inventory_all503_geolocation_working.csv` tính từ thư mục workspace, nằm ngoài repo. Bản sao trước sửa, 44 dòng bị loại và biên bản kiểm tra nằm tại `outputs/20261202-research-data-sync/`, ngoài thư mục `research/data`. Các tệp nguồn lịch sử trong `raw/` vẫn giữ nguyên.

459 dòng vẫn là `location_quality=approximate`, `eligible_for_primary_model=False`; ngưỡng lọc 5 km không phải xác nhận đủ điều kiện huấn luyện. Các trường `site_id`/`event_id` chưa chốt và các tọa độ nguồn/candidate không áp dụng được giữ trống; `process_type`/`location_role` chưa xác minh giữ `unknown`. Không tự tạo mã nhóm hay tọa độ nguồn giả để lấp ô trống. Xuất các điểm đã duyệt thành file mới trước khi chạy pipeline. CSV này được theo dõi trong Git; bàn giao kèm checksum và nguồn. Xem [hướng dẫn](../../PIPELINE.md).

Báo cáo phương pháp và các giới hạn: [Cách tìm kiếm tọa độ](bao_cao_phuong_phap_tim_kiem_toa_do.md).

## Bản làm việc cho mục tiêu bán kính 5 km

Ngày 02/12/2026, người dùng xác định mục tiêu dự đoán theo vùng bán kính 5 km và chấp nhận tọa độ có bán kính ước lượng làm việc không quá 5 km. Bản để tiếp tục research là [inventory_5km_cleaned.csv](inventory_5km_cleaned.csv), gồm **423 hàng, 64 cột**. CSV nguồn 459 hàng và toàn bộ raw được giữ nguyên.

Quy tắc làm sạch: nhận `0 < uncertainty_m <= 5000`, yêu cầu điểm nằm trong AOI và có đủ 12 biến GIS; sau đó giữ một đại diện cho mỗi ô raster 250 m. Ưu tiên hàng có `uncertainty_m` nhỏ hơn, dùng thứ tự nguồn khi bằng nhau. Không thay đổi tọa độ hoặc tự điền biến thiếu. Kết quả tách **1 hàng ngoài vùng**, **13 hàng thiếu biến số**, **22 hàng trùng ô**; 17 nhóm gồm 39 hàng chung ô được lưu đầy đủ trong bảng quan hệ đại diện. Chung ô chỉ là quy tắc đơn vị lấy mẫu, không kết luận các hàng là cùng sự kiện.

61 trường nguồn được bảo toàn. Ba cột bổ sung là `analysis_radius_m=5000`, `regional_location_accepted=True` và `sampling_cell_id`. Cờ chấp nhận vùng thể hiện đạt tiêu chí làm việc và kiểm tra làm sạch, không phải kiểm định độc lập rằng mọi sự kiện thực tế nằm trong bán kính này. Các cờ `location_quality`, `eligible_for_primary_model`, thông tin quá trình và mã địa điểm/sự kiện vẫn giữ giá trị nguồn; đây là hợp đồng của pipeline tại điểm cũ. Ba hàng lớp phủ nước còn đủ GIS được giữ vì không thuộc ba nhóm loại đã yêu cầu.

Các tệp đối chiếu trong [reports/inventory_cleanup_5km_20261202/](../../reports/inventory_cleanup_5km_20261202/):

- `source_inventory.csv`: bản sao nguyên byte của CSV nguồn.
- `excluded_rows.csv`: 36 hàng tách ra, kèm lý do, biến thiếu và mã đại diện khi có.
- `duplicate_cell_members.csv`: toàn bộ 39 thành viên của 17 nhóm chung ô.
- `gis_audit.csv`: kiểm tra GIS và quyết định làm sạch cho toàn bộ 459 hàng.
- `verification.json`: số lượng, checksum, quy tắc chọn đại diện và fingerprint GIS.

Các CSV sinh mới và báo cáo đang được `.gitignore` loại khỏi Git theo quy tắc hiện có; cần bàn giao kèm các tệp này khi chuyển dữ liệu sang máy khác. Code tái tạo: [clean_inventory_5km.py](../../clean_inventory_5km.py).

## Dữ liệu cho classifier vùng cố định 5 km

[Workflow hiện hành](../../../docs/ml_training_workflow.md) dùng một classifier với 47 feature GIS trong vòng **5000 m** cho cả mẫu dương, đối chứng và suy luận. Không có model B, không dùng bán kính nguồn như feature hoặc để thay đổi phạm vi trích. `uncertainty_m` giữ nguyên làm metadata và dùng giới hạn vị trí khi loại đối chứng; `analysis_radius_m=5000` trong CSV sạch phù hợp flow này.

Dataset mới `fixed5km_v1` giữ 215 mẫu dương đủ coverage/phạm vi phân tập, thêm 215 đối chứng cùng bán kính 5000 m. CSV sạch 423 hàng không bị sửa; 190/18 vùng bị tách thêm do giao ranh/coverage được lưu trong dataset mới. Pilot bán kính riêng `region_radius_v1` giữ làm lịch sử, không dùng làm model 5 km.

## Bước prepare theo ngưỡng mới

CSV sạch này vẫn giữ nguyên 423 hàng. Khi bạn tự chạy CLI v2, code lọc trong bộ nhớ theo `0 < uncertainty_m < ANALYSIS_RADIUS_M`, không sửa inventory. Danh sách qua ngưỡng và hàng loại nằm trong output processed theo RunId mới. Mặc định 5000 sẽ không nhận hàng đúng 5000; đặt 3500 không nhận hàng đúng 3500. Xem [hướng dẫn tự chạy](../../PIPELINE.md).
