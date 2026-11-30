# Dữ liệu đang xử lý

Lưu bản làm việc được dẫn xuất từ `../raw/`: làm sạch inventory, định vị, kiểm tra trùng và rà soát chất lượng.

Sản phẩm dự kiến khi thực hiện:

- `inventory.csv`: mã bản ghi/địa điểm/sự kiện, nguồn, loại quá trình và khoảng thời gian.
- `inventory_geocoded.gpkg`: vị trí hoặc vùng vị trí đã tìm được, CRS và trạng thái định vị.
- `geocoding_review.csv`: căn cứ tọa độ, sai số vị trí, đủ dùng hay chưa và lý do.

Giữ liên kết về bản ghi/URL nguồn. Không ghi đè tệp trong `raw/`; không tự điền tọa độ giả. Vị trí chỉ biết cấp xã/huyện và vị trí có bằng chứng tại vết trượt phải được phân biệt.

Tệp GeoPackage hiện bị `.gitignore` của repo loại khỏi Git; nếu dùng, cần bàn giao riêng cùng metadata/phiên bản. Các bảng CSV rà soát có thể được theo dõi trong Git sau khi kiểm tra nội dung.

Đã tạo `inventory_coordinate_template.csv` từ đủ 374 bản ghi nguồn. Tọa độ để trống, trạng thái `unresolved`, cờ đủ dùng `false`; chưa định vị hay tự xác minh nhãn. Xuất các điểm đã duyệt thành file mới trước khi chạy pipeline. CSV dẫn xuất hiện được ignore cục bộ để tránh commit nhầm; bàn giao kèm checksum/nguồn hoặc thay quy tắc Git khi đã rà soát. Xem [hướng dẫn](../../PIPELINE.md).
