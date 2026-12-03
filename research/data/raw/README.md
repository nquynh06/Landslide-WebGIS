# Dữ liệu nguồn

Giữ nguyên nội dung các tệp đầu vào. Bổ sung nguồn theo đợt thu thập và tạo bản mở rộng riêng; việc định vị, xác minh vị trí và thêm nhãn model thực hiện trên bản dẫn xuất ở `../interim/`.

`rainfall/cmorph/` là cache tải có thể tái tạo của lệnh `cmorph_rainfall.py`, được ignore khỏi Git. Các lát `.npz` đã giải mã giữ nguyên ô lưới CMORPH trong vùng nghiên cứu; không phải bản lưu toàn bộ file NetCDF gốc. URL và SHA256 của cả file nguồn đầy đủ lẫn lát cache nằm trong `source_files.csv` của bản processed có mưa. `request.json` và `job.json` ghi phạm vi và các ngày cần lấy.

## Bộ mở rộng hiện tại — 503 bản ghi raw

Ngày 30/11/2026 đã thu thập **134 ứng viên mới**, gộp/giữ ngoài 5 trường hợp có thể trùng, giữ **129 hàng bổ sung**. Kết hợp với 374 hàng gốc thành **503 bản ghi địa điểm theo mô tả**. Chưa có tọa độ, chưa phải 503 vết sạt hoặc mẫu huấn luyện độc lập đã xác minh.

| Tệp | Công dụng |
|---|---|
| [sat-lo-nui-tay-bac-expanded-2026-11-30.json](sat-lo-nui-tay-bac-expanded-2026-11-30.json) | **Bộ raw mở rộng để làm việc tiếp**, 503 bản ghi |
| [Bản JSONL](sat-lo-nui-tay-bac-expanded-2026-11-30.jsonl) | Cùng 503 bản ghi, mỗi dòng một đối tượng |
| [Bảng đọc và tra nguồn](sat-lo-nui-tay-bac-expanded-2026-11-30.md) | Địa điểm, thời gian, ghi nhận và nguồn của từng hàng |
| [Manifest](sat-lo-nui-tay-bac-expanded-2026-11-30.manifest.json) | Số lượng, đầu vào/đầu ra và SHA256, danh sách gộp/giữ ngoài |
| [additions/](additions/README.md) | 134 ứng viên theo tỉnh, trạng thái giữ/gộp/chờ đối chiếu |

| Tỉnh theo phạm vi GIS | Gốc | Bổ sung giữ lại | Tổng raw |
|---|---:|---:|---:|
| Lai Châu | 91 | 33 | 124 |
| Điện Biên | 80 | 43 | 123 |
| Sơn La | 138 | 22 | 160 |
| Yên Bái theo địa giới cũ | 65 | 31 | 96 |
| **Tổng** | **374** | **129** | **503** |

Phần bổ sung dẫn **64 URL nguồn khác nhau**; 106 hàng có lý trình đường, 6 hàng ở cấp tuyến/đoạn dài, 13 hàng cấp thôn/bản và 4 vị trí có tên. Một số lý trình gần nhau vẫn có thể cùng vết trượt/ô GIS; tiếp tục kiểm tra khi định vị. Các hàng chỉ cấp tuyến/bản chưa được dùng tâm hành chính làm tọa độ.

Các nguồn có cờ `opened_page` hoặc `indexed_text`; nhóm sau cần mở kiểm chứng lại trước khi duyệt nhãn. Nhiều hàng dùng chung báo cáo, không coi mỗi URL hay ngày xảy ra là mẫu độc lập. Không đưa danh sách cảnh báo hoặc biến số điểm thống kê gộp thành tọa độ giả. Bộ 374 chỉ được kế thừa, **chưa kiểm toán lại toàn bộ nguồn** trong đợt này. Xem [nhật ký và giới hạn](../../../docs/research/2026-11-30-inventory-expansion.md).

Bộ mở rộng dùng khung năm **2016–2026**, có thêm hai ghi nhận tháng 8 và 9/2016 trước mốc tra cứu 23/11/2016 của bộ cũ; lịch sử một khối trượt có thể được nguồn hồi cứu sớm hơn. Thời gian không rõ ngày được giữ dạng khoảng/hiện trạng, không gán ngày đăng thành ngày xảy ra.

`record_id` của 374 hàng đầu giữ dạng `inventory-0001`…`inventory-0374`, tương ứng bảng interim cũ; hàng mới dùng `supp-<tỉnh>-<số>`. Có thêm `source_batch`, trạng thái nguồn, cờ `location_quality=unresolved`, `eligible_for_primary_model=false`. **Không cộng bản gốc và bản mở rộng**, vì bản mở rộng đã chứa toàn bộ 374 hàng cũ.

Pipeline hiện vẫn mặc định trỏ bộ 374; khi bắt đầu làm tọa độ cho bộ mở rộng, chỉ định đầu vào và tạo bảng interim mới từ `research/`:

```powershell
.\run.ps1 prepare-inventory --input data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.json --output data/interim/inventory_expanded_v1.csv
```

Lệnh hiện tại tạo ID inventory theo thứ tự dòng và lưu `source_stt`; bảng raw mở rộng giữ ID thu thập gốc để đối chiếu. Chưa chạy tạo interim mới hay ghi đè bảng 374 ở bước thu thập này.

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
