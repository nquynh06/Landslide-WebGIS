# Dữ liệu nguồn

Giữ nguyên nội dung các tệp đầu vào. Việc làm sạch, định vị và thêm nhãn thực hiện trên bản dẫn xuất ở `../interim/`.

## Bộ 374 địa điểm sạt lở

| Tệp | Cách sử dụng |
|---|---|
| [sat-lo-nui-tay-bac-2016-2026.json](sat-lo-nui-tay-bac-2016-2026.json) | Đầu vào chính cho chương trình; một mảng 374 bản ghi |
| [sat-lo-nui-tay-bac-2016-2026.jsonl](sat-lo-nui-tay-bac-2016-2026.jsonl) | Cùng dữ liệu; mỗi dòng là một bản ghi JSON |
| [sat-lo-nui-tay-bac-2016-2026.md](sat-lo-nui-tay-bac-2016-2026.md) | Bảng để đọc và kiểm tra nguồn thủ công |

Phạm vi tra cứu ghi trong bộ nguồn: 23/11/2016–23/11/2026. Phân bố theo tên tỉnh trong dữ liệu: Lai Châu 91, Điện Biên 80, Sơn La 138, Yên Bái theo địa giới cũ 65.

Các trường hiện có: `stt`, `tinh`, `thoi_gian`, `dia_diem`, `dien_bien`, `nguon` (tên nguồn và URL). **Chưa có tọa độ hoặc nhãn xác minh vị trí.** STT không được giả định là duy nhất giữa các tỉnh; khi làm inventory cần tạo `record_id` riêng.

Mỗi bản ghi là một địa điểm, có thể chứa nhiều ngày xảy ra. Nguồn công khai có thể không bao phủ đều toàn vùng; không dùng danh sách như kiểm kê đầy đủ mọi sạt lở.

Ba tệp được chép từ thư mục môn học vào ngày 30/11/2026, giữ nguyên byte. Đây là các biểu diễn của một bộ dữ liệu; không ghép nối chúng để tăng số mẫu. Nguồn tham khảo của từng địa điểm nằm ngay trong bản ghi/bảng.

Dữ liệu GIS vẫn ở `QGIS/ie402/` ngoài repo, không chép vào thư mục này. Tính từ repo dùng `../QGIS/ie402/`; khi triển khai cần cấu hình đường dẫn, không ghi cứng đường dẫn máy cá nhân.
