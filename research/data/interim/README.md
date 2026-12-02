# Dữ liệu đang xử lý

Lưu bản làm việc được dẫn xuất từ `../raw/`: làm sạch inventory, định vị, kiểm tra trùng và rà soát chất lượng.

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

## Dữ liệu cho classifier theo bán kính riêng

Theo [workflow hiện hành](../../../docs/ml_training_workflow.md), bỏ model B và chỉ giữ classifier A. Nhãn là `label`; `uncertainty_m` xác định vùng trích GIS và cung cấp feature bán kính ứng viên cho mẫu dương. Đây vẫn là mức bất định nguồn, chưa phải sai số đo thực địa hoặc phạm vi ảnh hưởng sạt lở.

Dataset sinh mới đặt `analysis_radius_m = uncertainty_m` cho từng mẫu dương; không dùng cột 5000 kế thừa để lấy GIS cho mọi hàng và không sửa CSV sạch. Đối chứng có `analysis_radius_m` gán theo phân bố dương train, không giả tạo `uncertainty_m` hoặc một nhãn hồi quy mới.

Thử A0 với 47 thống kê vùng và A1 với cùng 47 thống kê cộng bán kính, trên cùng dataset/split để đo cải thiện. Kiểm tra phụ chỉ dùng bán kính giúp phát hiện thiên lệch lấy mẫu/nguồn. Suy luận cần tọa độ và bán kính được cung cấp, không có bước tự đoán bán kính. Đã triển khai `region_experiment.py` và chạy pilot: giữ 260 mẫu dương đủ coverage/phạm vi tập, thêm 260 đối chứng; kết quả và giới hạn ở [workflow](../../../docs/ml_training_workflow.md#10-pilot-đã-chạy-ngày-02122026). CSV sạch vẫn giữ nguyên.
