# Dự đoán các vùng theo ngày và tỉnh

Thiết kế đã được người dùng duyệt ngày 04/12/2026.

- Chọn một tỉnh hoặc cả bốn tỉnh, ngày dự báo và tối đa 20 kết quả cho tổng phạm vi chọn.
- Quét tâm vùng trên lưới 7.000 m trong ranh giới thật của tỉnh và AOI. Dùng đúng bộ trích xuất 47 biến GIS trong bán kính 3.500 m và model LR hiện có, kết hợp mưa dự báo riêng cho từng tâm vùng.
- Xếp giảm dần theo điểm model, giữ các tâm cách nhau ít nhất 7.000 m. Đây là xếp hạng tập tâm lưới đã quét, không khẳng định cực đại trên mọi pixel.
- Chỉ hỗ trợ ngày trong cửa sổ mưa sẵn có: hôm nay và hai ngày tiếp theo, UTC+7. Thiếu mưa/model không trả điểm giả. Vùng không đủ độ phủ GIS được bỏ qua và báo số lượng.
- Icon định vị giọt nước cho cả điểm thủ công và kết quả; bấm điểm hiện popup tọa độ, tỉnh/huyện, điểm model, mưa và thống kê vùng GIS. Vòng tròn highlight bán kính 3,5 km cho điểm đang chọn.
- Điểm thủ công hiện tỉnh/huyện theo truy vấn ranh giới thật, không lấy tên tỉnh đang chọn làm địa chỉ.
- Giữ chức năng đánh giá thủ công. Không thay đổi model, dữ liệu train, schema DB hoặc các thay đổi chưa commit của người dùng.

## Phương án

Người dùng chọn quét theo lưới: phù hợp vòng phân tích 3,5 km và giới hạn số kết quả. Quét dày toàn raster được cân nhắc nhưng chi phí lớn hơn cho chức năng tương tác.

## Quyết định triển khai

Dùng React/Cesium và FastAPI/PostGIS hiện có, không thêm dependency. Gom dự báo mưa nhiều vị trí theo API Open-Meteo (https://open-meteo.com/en/docs); gom chạy model và phép chiếu để giảm số tiến trình. Hiển thị trạng thái tải, lỗi và dữ liệu rỗng; vô hiệu kết quả cũ khi đổi bộ lọc.
