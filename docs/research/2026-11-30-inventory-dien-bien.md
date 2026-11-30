# Bổ sung kiểm kê sạt lở Điện Biên — 2026-11-30

Đã đối chiếu 80 hàng Điện Biên (STT 92–171) trong bộ gốc 374 hàng trước khi thu thập. Sau rà soát cuối, tệp bổ sung chứa **44 ứng viên**, giữ **43 đơn vị địa điểm** vào bộ mở rộng; không sửa bộ gốc, không có tọa độ tự suy đoán. Đây là danh mục tường thuật cần kiểm tra không gian, không phải 43 điểm GPS hay 43 vết trượt đo đạc.

## Quy tắc lựa chọn và chống trùng

- Giữ mốc đường hoặc địa điểm được nguồn nêu có sạt, trượt, đá rơi đã xảy ra. Không lấy danh sách cảnh báo, ngập nước đơn thuần hay suy từ số lượng tổng hợp.
- Một địa điểm lặp qua nhiều ngày chỉ có một hàng. Các lần chuyển động của khối Tìa Dình C được gộp; các cung nhỏ thuộc cùng khối không tách.
- Tuyến Vàng Đán–Nà Bủng và đường Nà Nhạn–Nà Pen chỉ giữ một đơn vị tuyến mỗi nơi; không biến số điểm thống kê thành vị trí mới.
- Nguồn phân biệt QL4H Km7+650 và Km7+800 theo hai lần xảy ra; rà soát cuối gộp bảo thủ một đơn vị đoạn150m trước khi có tọa độ để tránh đếm riêng cùng vết trượt/ô GIS. `supp-db-021` có trạng thái `merged`, trỏ `supp-db-020`.
- Bổ sung `supp-db-044` tại QL4H Km102+100, được chú thích ảnh trong cùng bài Nhân Dân ngày16/6/2022 xác nhận có sạt lở; không suy tọa độ từ lý trình.
- Tìa Dình C khác bản Tìa Dình 2 của STT 131; Pa Xa Xá có lịch sử đá rơi được hồi cứu, không đưa 17 thôn bản trong phần cảnh báo thành hàng.
- Các đường nội bản/đường vào bản được giữ ở mức tên đường hoặc bản; không dùng tâm hành chính để định vị. Cần đối chiếu bản đồ tuyến trước khi gán tọa độ.
- Loại các tin lặp ở đèo Tằng Quái Km43+210, đoạn Tây Trang Km108+800–109+300, QL12 Km119+500/Km120+750 và các địa điểm đã có.
- Không nhận QL12 Km263+800 vì mô tả nước kéo đất đá chưa xác nhận cơ chế sạt; không lấy Km33+400 ngập. Không lấy nhóm mốc Km15+717/Km278+800 ngày 25/8/2024 vì quan hệ tuyến/xã trong bài chưa rõ.
- Cò Chạy chỉ một hàng Km183+170; video địa phương ghi Km183+120 cùng ngày không tạo điểm thứ hai.

## Nhật ký nguồn đã mở

Các liên kết sau đã được mở và đọc nội dung hỗ trợ; URL cũ dạng /792720.vnp và một số đường dẫn tái cấu trúc Báo Tin tức báo lỗi nên dùng trang chuẩn tương ứng. Ngày xuất bản trong JSON lấy từ trang nguồn; thời gian sự kiện giữ riêng, kể cả hồi cứu hoặc khoảng ngày.

| Hàng bổ sung | Nguồn |
|---|---|
| 001 | [VOV, 16/8/2016](https://vov.vn/tin-24h/dien-bien-sat-lo-tren-tuyen-quoc-lo-279-540923.vov) |
| 002 | [TTXVN/VietnamPlus, 24/9/2016](https://www.vietnamplus.vn/dien-bien-sat-lo-gay-ach-tac-giao-thong-tuyen-quoc-lo-279-post407652.vnp) |
| 003–005 | [Nhân Dân, 30/6/2017](https://nhandan.vn/mua-lon-keo-dai-khien-nhieu-tuyen-duong-tai-dien-bien-sat-lo-post296842.html) |
| 006–011 | [TTXVN/VietnamPlus, 28/8/2018](https://www.vietnamplus.vn/mua-lu-gay-ach-tac-cuc-bo-nhieu-tuyen-duong-o-dien-bien-post521532.vnp) |
| 012 | [Ủy ban Dân tộc, 24/8/2019](https://bvmt.ubdt.gov.vn/tin-tuc-su-kien/huyen-dien-bien-17-thon-ban-nam-trong-vung-nguy-co-lu-ong-va-sat-lo-dat-da.htm) |
| 013 | [TTXVN/Báo Tin tức, 22/6/2019](https://baotintuc.vn/cap-thiet-di-doi-nguoi-dan-khoi-khoi-truot-dut-gay-sut-lun-nen-o-tia-dinh-dien-bien-post658005.html) |
| 014 | [Báo Dân tộc và Phát triển, 20/8/2020](https://dantocphattrien.vietnamnet.vn/dien-bien-nhieu-tuyen-duong-bi-un-tac-do-sat-lo-dat-10169.html) |
| 015–019 | [VOV, 27/7/2021](https://vov.vn/xa-hoi/mua-lu-gay-nhieu-thiet-hai-tai-dien-bien-877537.vov) |
| 020–021 | [Nhân Dân, 16/6/2022](https://nhandan.vn/no-luc-thong-tuyen-giao-thong-huyet-mach-qua-bien-gioi-post701489.html) |
| 044 | [Nhân Dân, chú thích ảnh Km102+100](https://nhandan.vn/no-luc-thong-tuyen-giao-thong-huyet-mach-qua-bien-gioi-post701489.html) |
| 022–023 | [VTV dẫn TTXVN, 4/8/2023](https://vtv.vn/xa-hoi/mua-lon-gay-sat-lo-tai-dien-bien-20230804122817682.htm) |
| 024–026 | [Báo Giao thông/Báo Xây dựng, 30/7/2024](https://baoxaydung.vn/nhieu-tuyen-duong-o-dien-bien-bi-sat-lo-ach-tac-do-mua-lon-192240730151147797.htm) |
| 027 | [VOV, 21/8/2024](https://vov.vn/xa-hoi/sat-lo-ach-tac-tren-quoc-lo-12-o-dien-bien-post1115818.vov) |
| 028–029 | [VTV, 25/8/2024](https://vtv.vn/xa-hoi/dien-bien-nhieu-tuyen-giao-thong-tac-nghen-do-sat-lo-ngap-ung-20240825131248177.htm) |
| 030–031 | [Báo Chính phủ, 9/9/2024](https://baochinhphu.vn/sat-lo-hang-loat-tuyen-quoc-lo-tai-dien-bien-lai-chau-lao-cai-bac-kan-thanh-hoa-102240909095801316.htm) |
| 032–036 | [Báo Chính phủ, 1/8/2025](https://xaydungchinhsach.chinhphu.vn/lu-quet-sat-lo-o-dien-bien-10-nguoi-chet-mat-tich-nhieu-ban-bi-co-lap-quoc-lo-tinh-lo-te-liet-119250801111713823.htm) |
| 037 | [Báo Chính phủ, 1/8/2025](https://baochinhphu.vn/pho-thu-tuong-tran-hong-ha-chi-dao-khac-phuc-lu-quet-sat-lo-dat-o-dien-bien-10225080116352177.htm) |
| 038 | [Nhân Dân, 6/8/2020](https://nhandan.vn/mua-lon-gay-nhieu-thiet-hai-tai-dien-bien-post611743.html) |
| 039 | [TTXVN/VietnamPlus, 27/5/2022](https://www.vietnamplus.vn/dien-bien-di-doi-khan-cap-26-ho-dan-truoc-nguy-co-sat-lo-sut-lun-post792720.vnp) |
| 040 | [TTXVN/Báo Tin tức, 1/7/2022](https://baotintuc.vn/xa-hoi/mua-lu-gay-thiet-hai-ve-nha-o-san-xuat-nong-nghiep-tai-dien-bien-20220701094139446.htm) |
| 041–043 | [Thiên nhiên và Môi trường, 27/8/2024, thông tin đơn vị đường bộ](https://thiennhienmoitruong.vn/dien-bien-sat-lo-khien-nhieu-tuyen-duong-huyet-mach-bi-ach-tac.html) |

## Giới hạn sử dụng

Nhãn mặc định là `reported_landslide_needs_review`. Mốc km không đủ để tự gán kinh/vĩ độ nếu chưa xác định đúng tuyến và phiên bản lý trình. Các tên bản/xã theo nguồn tại thời điểm sự kiện. Bản ghi 012 là đá rơi lịch sử; bản ghi 013 và 039 là chuyển động đất kéo dài/khối trượt, cần giữ đặc trưng này khi phân loại quá trình. Số lượng đơn vị tuyến không tương đương số vết sạt thực tế.

