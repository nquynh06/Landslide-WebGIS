# Mở rộng inventory raw — 30/11/2026

Đã thu thập 134 ứng viên, giữ 129 hàng bổ sung vào 374 hàng gốc thành **503 bản ghi raw**. Mục tiêu thu thập tối thiểu500 đã đạt ở cấp danh mục tường thuật; chưa có tọa độ và chưa xác minh503 ô/vết trượt độc lập. Bộ gốc giữ nguyên byte, chưa được kiểm toán lại toàn bộ nguồn.

## Phạm vi và quy tắc

- Bốn tỉnh theo phạm vi GIS: Lai Châu, Điện Biên, Sơn La và Yên Bái theo địa giới cũ. Dùng năm2016–2026; có hai bản ghi tháng8–9/2016 sớm hơn mốc tra cứu cũ23/11/2016. Khối trượt chậm có thể có lịch sử được hồi cứu từ trước2016.
- Giữ ghi nhận có sạt/trượt/đá rơi đã xảy ra. Không chuyển cảnh báo, số người chết, số nhà hư hỏng hoặc số điểm thống kê gộp thành số địa điểm tùy ý. Có bản ghi công trình/đường, không coi vị trí hứng đất đá là tọa độ khởi phát.
- Đối chiếu tỉnh, tên bản/công trình, tuyến và lý trình với374 hàng cũ. Tìm tương đồng chuỗi chỉ dùng hỗ trợ; khác tên hoặc ngày không đủ chứng minh khác địa điểm.
- Giữ các nguồn theo ID; ngày đăng và thời gian xảy ra tách riêng. Đoạn dài hoặc cấp bản để nguyên mức mô tả; chưa gán tâm xã hoặc tọa độ giả.
- Nhiều mốc gần nhau đã gộp bảo thủ, nhưng kiểm tra bằng văn bản chưa bảo đảm mọi mẫu khác ô250m. Sau khi định vị phải tiếp tục gộp cùng vết trượt/ô và nối nhóm sự kiện.

## Các trường hợp không cộng thêm

| ID | Quyết định | Liên kết |
|---|---|---|
| supp-db-021 | Gộp về đoạnKm7+650–7+800 để không cộng riêng vị trí gần nhau trước khi định vị. | supp-db-020 |
| supp-lc-006 | Mốc Km46 được báo làm tròn, có thể cùng vị trí Km46+700: gộp bảo thủ, không cộng vào tổng mở rộng. | supp-lc-030 |
| supp-lc-018 | Hai mốc34+400 và34+500 liền kề100m: gộp bảo thủ thành một đơn vị trước định vị. | supp-lc-017 |
| supp-yb-012 | Ngã ba Làng Sang trên ĐT175B có thể trùng mốc16+750/17+900 trong cùng nguồn. Chưa đủ căn cứ tách, không cộng tổng mở rộng. | supp-yb-010;supp-yb-011 |
| supp-yb-019 | Mốc289+100/200 cùng vụ2022; có thể nằm trong hành lang Ngã Ba Kim–Mù Cang Chải đã ghi rộng ở STT364. Giữ để hỗ trợ định vị, không cộng tổng mở rộng. | inventory-0364 |

Ngoài các hàng được lưu để truy vết này, đã bỏ qua các mô tả chỉ nơi cư trú của nạn nhân mà chưa xác định nơi bị sạt; Km267 QL32 làm tròn gần Km267+250 đã có; các lý trình đường gần điểm cũ không đủ bằng chứng tách; Km105 cao tốc chỉ có nứt/vỡ taluy; các thống kê hàng trăm điểm không chỉ rõ vị trí. Không lấy thiệt hại ngập nước hay xói lở bờ sông thuần túy làm nhãn trượt sườn dốc.

## Chất lượng nguồn

`opened_page`: đọc được nội dung trang nguồn, gồm phần chú thích ảnh khi ghi rõ địa điểm/thời gian. `indexed_text`: nội dung trang xuất hiện trong chỉ mục tìm kiếm nhưng tải trực tiếp bị lỗi/chặn/timeout. Không giả vờ đã đọc toàn trang cho nhóm này; cần mở lại/corroborate trước khi duyệt nhãn. Không lưu toàn văn bài báo. Một số bài chỉ nêu hiện trạng, không có ngày khởi phát.

Trong129 hàng giữ lại có95 hàng có ít nhất một nguồn đọc được trang;34 hàng chỉ đối chiếu được nội dung chỉ mục. Các con số này không áp dụng cho374 hàng kế thừa. Có64 URL khác nhau trong phần giữ lại, không phải64 sự kiện hay64 mẫu độc lập.

Nguồn hỗ trợ riêng hai thời điểm/đoạn gần nhau có thể được gộp bảo thủ; điều đó không phủ nhận việc nguồn phân biệt hai lần xảy ra, chỉ tránh khẳng định hai vị trí độc lập khi chưa có tọa độ.

## Nhật ký nguồn của các ứng viên

Mỗi hàng bảng sau liên kết URL với ID trong `research/data/raw/additions/`; một URL có thể hỗ trợ nhiều địa điểm. Chỉ các ID có `collection_status=retained` được ghép vào bộ503.

| ID ứng viên | Nguồn | Cách đối chiếu |
|---|---|---|
| supp-db-001 | [VOV – Thu Thùy/VOV Tây Bắc](https://vov.vn/tin-24h/dien-bien-sat-lo-tren-tuyen-quoc-lo-279-540923.vov) | opened_page |
| supp-db-002 | [TTXVN/VietnamPlus – Xuân Tư](https://www.vietnamplus.vn/dien-bien-sat-lo-gay-ach-tac-giao-thong-tuyen-quoc-lo-279-post407652.vnp) | opened_page |
| supp-db-003, supp-db-004, supp-db-005 | [Nhân Dân – Ngọc Sơn](https://nhandan.vn/mua-lon-keo-dai-khien-nhieu-tuyen-duong-tai-dien-bien-sat-lo-post296842.html) | opened_page |
| supp-db-006, supp-db-007, supp-db-008, supp-db-009, supp-db-010, supp-db-011 | [TTXVN/VietnamPlus](https://www.vietnamplus.vn/mua-lu-gay-ach-tac-cuc-bo-nhieu-tuyen-duong-o-dien-bien-post521532.vnp) | opened_page |
| supp-db-012 | [Ủy ban Dân tộc – thông tin từ UBND huyện Điện Biên](https://bvmt.ubdt.gov.vn/tin-tuc-su-kien/huyen-dien-bien-17-thon-ban-nam-trong-vung-nguy-co-lu-ong-va-sat-lo-dat-da.htm) | opened_page |
| supp-db-013 | [TTXVN/Báo Tin tức – Phan Tuấn Anh](https://baotintuc.vn/cap-thiet-di-doi-nguoi-dan-khoi-khoi-truot-dut-gay-sut-lun-nen-o-tia-dinh-dien-bien-post658005.html) | opened_page |
| supp-db-014 | [Báo Dân tộc và Phát triển (nay chuyên trang VietNamNet)](https://dantocphattrien.vietnamnet.vn/dien-bien-nhieu-tuyen-duong-bi-un-tac-do-sat-lo-dat-10169.html) | opened_page |
| supp-db-015, supp-db-016, supp-db-017, supp-db-018, supp-db-019 | [VOV – báo cáo nhanh thiên tai](https://vov.vn/xa-hoi/mua-lu-gay-nhieu-thiet-hai-tai-dien-bien-877537.vov) | opened_page |
| supp-db-020, supp-db-021 | [Nhân Dân – Lê Lan](https://nhandan.vn/no-luc-thong-tuyen-giao-thong-huyet-mach-qua-bien-gioi-post701489.html) | opened_page |
| supp-db-022, supp-db-023 | [VTV – dẫn TTXVN](https://vtv.vn/xa-hoi/mua-lon-gay-sat-lo-tai-dien-bien-20230804122817682.htm) | opened_page |
| supp-db-024, supp-db-025, supp-db-026 | [Báo Giao thông (nay Báo Xây dựng) – Hà Thắng](https://baoxaydung.vn/nhieu-tuyen-duong-o-dien-bien-bi-sat-lo-ach-tac-do-mua-lon-192240730151147797.htm) | opened_page |
| supp-db-027 | [VOV – Vũ Lợi/VOV Tây Bắc](https://vov.vn/xa-hoi/sat-lo-ach-tac-tren-quoc-lo-12-o-dien-bien-post1115818.vov) | opened_page |
| supp-db-028, supp-db-029 | [VTV – Nguyễn Thu](https://vtv.vn/xa-hoi/dien-bien-nhieu-tuyen-giao-thong-tac-nghen-do-sat-lo-ngap-ung-20240825131248177.htm) | opened_page |
| supp-db-030, supp-db-031 | [Báo Chính phủ – thông tin Công ty Đường bộ 226](https://baochinhphu.vn/sat-lo-hang-loat-tuyen-quoc-lo-tai-dien-bien-lai-chau-lao-cai-bac-kan-thanh-hoa-102240909095801316.htm) | opened_page |
| supp-db-032, supp-db-033, supp-db-034, supp-db-035, supp-db-036 | [Báo Chính phủ – thông tin Công ty Đường bộ 226](https://xaydungchinhsach.chinhphu.vn/lu-quet-sat-lo-o-dien-bien-10-nguoi-chet-mat-tich-nhieu-ban-bi-co-lap-quoc-lo-tinh-lo-te-liet-119250801111713823.htm) | opened_page |
| supp-db-037 | [Báo Chính phủ – báo cáo nhanh UBND tỉnh](https://baochinhphu.vn/pho-thu-tuong-tran-hong-ha-chi-dao-khac-phuc-lu-quet-sat-lo-dat-o-dien-bien-10225080116352177.htm) | opened_page |
| supp-db-038 | [Nhân Dân – thông tin Đồn biên phòng Tây Trang](https://nhandan.vn/mua-lon-gay-nhieu-thiet-hai-tai-dien-bien-post611743.html) | opened_page |
| supp-db-039 | [TTXVN/VietnamPlus – Hải An](https://www.vietnamplus.vn/dien-bien-di-doi-khan-cap-26-ho-dan-truoc-nguy-co-sat-lo-sut-lun-post792720.vnp) | opened_page |
| supp-db-040 | [TTXVN/Báo Tin tức – Xuân Tư](https://baotintuc.vn/xa-hoi/mua-lu-gay-thiet-hai-ve-nha-o-san-xuat-nong-nghiep-tai-dien-bien-20220701094139446.htm) | opened_page |
| supp-db-041, supp-db-042, supp-db-043 | [Thiên nhiên và Môi trường – Thùy Dung, thông tin Công ty Đường bộ 226](https://thiennhienmoitruong.vn/dien-bien-sat-lo-khien-nhieu-tuyen-duong-huyet-mach-bi-ach-tac.html) | opened_page |
| supp-db-044 | [Báo Nhân Dân](https://nhandan.vn/no-luc-thong-tuyen-giao-thong-huyet-mach-qua-bien-gioi-post701489.html) | opened_page |
| supp-lc-001, supp-lc-002 | [Cổng TTĐT Tam Đường / Bình Lư](https://ttvhbinhlu.laichau.gov.vn/Tin-tuc-Su-kien/Mua-lon-keo-dai-gay-sat-lo-lon-tren-quoc-lo-4D-1158.html) | opened_page |
| supp-lc-003 | [VOV](https://amp.vov.vn/tin-24h/lai-chau-thiet-hai-lon-ve-giao-thong-do-mua-lu-642497.vov) | indexed_text |
| supp-lc-004 | [Báo Nhân Dân](https://nhandan.vn/sat-lo-lon-tren-quoc-lo-4h-khien-giao-thong-bi-chia-cat-post298947.html) | indexed_text |
| supp-lc-005 | [Cổng TTĐT Lai Châu](https://laichau.gov.vn/danh-muc/hoat-dong-trong-tinh/tin-cac-so-ban-nganh/lai-chau-thong-tuyen-sau-sat-lo-tren-quoc-lo-4d.html) | indexed_text |
| supp-lc-006, supp-lc-030 | [Báo VnExpress](https://vnexpress.net/nhieu-tuyen-duong-o-lai-chau-ach-tac-vi-sat-lo-3951018.html) | indexed_text |
| supp-lc-007, supp-lc-008 | [Báo Dân trí](https://dantri.com.vn/thoi-su/mua-lon-lam-dat-da-sat-lo-gay-ach-tac-nhieu-tuyen-quoc-lo-20200712184003333.htm) | indexed_text |
| supp-lc-009, supp-lc-010, supp-lc-011 | [Báo Giao thông / Xây dựng](https://baoxaydung.vn/sat-lo-gay-un-tac-giao-thong-cuc-bo-tai-nhieu-tuyen-duong-o-lai-chau-192476142.htm) | indexed_text |
| supp-lc-012 | [TTXVN / Dân tộc và Miền núi](https://dantocmiennui.baotintuc.vn/lai-chau-sat-nui-chia-cat-nhieu-tuyen-duong-giao-thong-post1338310.html) | indexed_text |
| supp-lc-013, supp-lc-014, supp-lc-015, supp-lc-016, supp-lc-017, supp-lc-018 | [TTXVN / Báo Tin tức](https://baotintuc.vn/nhieu-tuyen-giao-thong-o-lai-chau-bi-sat-lo-do-mua-lon-post618476.html) | indexed_text |
| supp-lc-019, supp-lc-020, supp-lc-021, supp-lc-022, supp-lc-023, supp-lc-024 | [Báo Lai Châu](https://baolaichau.vn/thoi-tiet-lai-chau/lai-chau-nhieu-diem-sat-lo-do-mua-lu) | opened_page |
| supp-lc-025, supp-lc-026 | [VOV](https://amp.vov.vn/xa-hoi/tin-24h/nhieu-tuyen-giao-thong-o-lai-chau-bi-sat-lo-do-mua-lon-885142.vov) | indexed_text |
| supp-lc-027 | [VOV](https://vov.vn/xa-hoi/sat-lo-duong-127-chia-cat-huyen-muong-te-voi-nam-nhun-o-lai-chau-post1039156.vov) | opened_page |
| supp-lc-028 | [Báo Lai Châu](https://baolaichau.vn/du-bao-thoi-tiet/sat-lo-ta-luy-am-gay-mat-duong-tai-km6950-tuyen-duong-tinh-131-phong-tho-800092) | opened_page |
| supp-lc-029 | [TTXVN / Báo Tin tức](https://baotintuc.vn/vu-o-to-va-may-xuc-lao-xuong-vuc-sau-o-lai-chau-tim-thay-mot-thi-the-cong-nhan-post1242651.html) | indexed_text |
| supp-lc-030, supp-lc-031, supp-lc-032 | [VTV / Đài PTTH Lai Châu](https://vtv.vn/trong-nuoc/lai-chau-de-phong-nguy-co-sat-lo-rat-cao-20180805175547059.htm) | indexed_text |
| supp-lc-033, supp-lc-034 | [Cổng TTĐT Tỉnh ủy Lai Châu](https://laichau.dcs.vn/hoat-dong-tinh-uy/mua-lon-gay-sat-lo-dat-da-gay-thiet-hai-nghiem-trong-mot-so-noi-tren-dia-ban-tinh-3010.html) | indexed_text |
| supp-lc-035 | [TTXVN / VietnamPlus](https://www.vietnamplus.vn/lai-chau-no-luc-thong-duong-tinh-lo-thon-ban-bi-chia-cat-do-mua-lu-post511023.vnp) | indexed_text |
| supp-sl-001, supp-sl-002, supp-sl-003, supp-sl-004, supp-sl-005, supp-sl-006, supp-sl-007 | [Tạp chí Giao thông vận tải](https://giaothong.tapchixaydung.vn/son-la-khan-truong-khac-phuc-sat-lo-duong-giao-thong-do-mua-lu-183220916103032192.htm) | opened_page |
| supp-sl-008, supp-sl-009, supp-sl-010 | [VOV Tây Bắc / VOVLive](https://vovlive.vn/sat-lo-tac-duong-tren-quoc-lo-37-o-son-la-427479.html) | opened_page |
| supp-sl-011 | [Đài PTTH Sơn La](https://sonlatv.vn/day-nhanh-tien-do-khac-phuc-sat-lo-tuyen-duong-tranh-thanh-pho-son-la-22335.html) | opened_page |
| supp-sl-012 | [Báo Sài Gòn Giải Phóng](https://www.sggp.org.vn/nhieu-tang-da-lon-sat-xuong-trung-2-o-to-tren-quoc-lo-6-post760171.html) | opened_page |
| supp-sl-013 | [Cổng TTĐT Bộ Công an](https://www.mps.gov.vn/bai-viet/son-la-cong-an-xa-dua-san-phu-di-sinh-ho-tro-hoc-sinh-bi-thuong-di-cap-cuu-giua-diem-sat-lo-chia-cat-giao-thong-1764580851) | opened_page |
| supp-sl-014 | [VOV](https://vov.vn/xa-hoi/son-la-cong-bo-tinh-huong-khan-cap-ve-thien-tai-do-mua-lu-gay-anh-huong-lon-post1214064.vov) | opened_page |
| supp-sl-015, supp-sl-016, supp-sl-017 | [VOV](https://vov.vn/xa-hoi/son-la-mua-lon-tac-duong-tai-gan-80-vi-tri-co-diem-den-159-moi-thong-xe-post1120012.vov) | opened_page |
| supp-sl-018 | [VOV](https://vov.vn/xa-hoi/sat-lo-tac-duong-tren-quoc-lo-279d-tu-son-la-di-lai-chau-post1212509.vov) | opened_page |
| supp-sl-019 | [VOV](https://vov.gov.vn/sat-lo-gay-ach-tac-giao-thong-tren-quoc-lo-4g-o-son-la-dtnew-985583?keyDevice=true) | opened_page |
| supp-sl-020 | [Báo Giao thông / Xây dựng](https://baoxaydung.vn/son-la-sat-lo-dat-da-tren-ql12-ach-tac-giao-thong-cuc-bo-192476023.htm) | indexed_text |
| supp-sl-021 | [Đài PTTH Sơn La](https://sonlatv.vn/khac-phuc-sat-lo-tuyen-duong-vo-nguyen-giap-thanh-pho-son-la-24383.html) | opened_page |
| supp-sl-022 | [VOV](https://vov.vn/kinh-te/son-la-go-kho-nham-som-ban-giao-tuyen-duong-ket-noi-quoc-lo-37-voi-quoc-lo-279d-post1307864.vov) | opened_page |
| supp-yb-001, supp-yb-002, supp-yb-003, supp-yb-004, supp-yb-005, supp-yb-006 | [Báo Yên Bái / Báo Lào Cai](https://baolaocai.vn/den-trua-99-yen-bai-thiet-hai-gan-6000-nha-gan-2000-ha-cay-trong-ngap-tren-4500-nha-post417013.html) | opened_page |
| supp-yb-007, supp-yb-008, supp-yb-009, supp-yb-010, supp-yb-011, supp-yb-012 | [Báo Yên Bái / Báo Lào Cai](https://baolaocai.vn/yen-bai-thiet-hai-tren-570-nha-tren-950-ha-cay-trong-va-nhieu-tuyen-giao-thong-post417050.html) | opened_page |
| supp-yb-013, supp-yb-014, supp-yb-015 | [Báo Nhân Dân](https://nhandan.vn/hoan-luu-bao-so-8-gay-thiet-hai-tai-yen-bai-post669617.html) | opened_page |
| supp-yb-016 | [VOV](https://vov.gov.vn/thong-xe-qua-deo-khau-pha-o-yen-bai-sau-sat-lo-dtnew-312959) | opened_page |
| supp-yb-017 | [VOV](https://amp.vov.vn/xa-hoi/tin-24h/hon-60-ngoi-nha-o-yen-bai-bi-thiet-hai-do-hoan-luu-bao-so-8-898455.vov) | indexed_text |
| supp-yb-018 | [Báo Nhân Dân](https://nhandan.vn/sat-ta-luy-duong-gay-tac-duong-tinh-172-tai-yen-bai-post699585.html) | opened_page |
| supp-yb-019 | [VOV](https://vov.vn/xa-hoi/tin-24h/sat-lo-gay-ach-tac-quoc-lo-32-o-yen-bai-post950986.vov) | indexed_text |
| supp-yb-019 | [TTXVN / Báo Tin tức](https://baotintuc.vn/xa-hoi/yen-bai-sat-lo-gay-ach-tac-giao-thong-tren-quoc-lo-32-20220617111405907.htm) | indexed_text |
| supp-yb-020 | [VOV](https://vov.vn/xa-hoi/sat-lo-o-yen-bai-gay-tac-duong-tren-quoc-lo-37-758740.vov) | indexed_text |
| supp-yb-021 | [TTXVN / VietnamPlus](https://www.vietnamplus.vn/sat-taluy-duong-tren-quoc-lo-37-giao-thong-ach-tac-nhieu-gio-post515010.vnp) | indexed_text |
| supp-yb-022 | [Báo Giao thông / Báo Xây dựng](https://baoxaydung.vn/sat-lo-nui-tac-duong-sat-qua-yen-bai-192267333.htm) | indexed_text |
| supp-yb-023 | [TTXVN / VietnamPlus](https://www.vietnamplus.vn/mua-lon-lam-sap-do-nha-dan-o-yen-bai-quoc-lo-70-lai-sat-lo-post517743.amp) | indexed_text |
| supp-yb-024, supp-yb-025, supp-yb-026 | [Báo Dân trí](https://dantri.com.vn/thoi-su/xuat-hien-nhieu-diem-sat-lo-tren-cao-toc-noi-bai-lao-cai-20180914151119327.htm) | opened_page |
| supp-yb-027 | [Báo Nhân Dân](https://nhandan.vn/mot-nguoi-chet-do-sat-lo-nui-tai-yen-bai-post369889.html) | indexed_text |
| supp-yb-028, supp-yb-029, supp-yb-030, supp-yb-031 | [TTXVN / Bnews](https://cms.bnews.vn/xuat-hien-nhieu-diem-sat-lo-taluy-anh-huong-doi-song-nguoi-dan-yen-bai/82895.html) | indexed_text |
| supp-yb-032 | [Báo Tiền Phong](https://tienphong.vn/yen-bai-duong-bi-vui-lap-tu-bao-yagi-den-nay-chua-duoc-khoi-phuc-post1731323.tpo) | opened_page |
| supp-yb-033 | [TTXVN / VietnamPlus](https://www.vietnamplus.vn/yen-bai-mua-to-gay-sat-lo-khien-huyen-tram-tau-bi-co-lap-post725319.vnp) | opened_page |

## Bàn giao và kiểm tra

- File làm việc: [JSON503](../../research/data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.json); [bảng đọc](../../research/data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.md); [manifest](../../research/data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.manifest.json).
- Giữ nguyên ba file nguồn374 và bảng interim374. JSON/JSONL/bảng Markdown mở rộng biểu diễn cùng503 hàng, không cộng lặp.
- Kiểm tra ID duy nhất, STT liên tục1–503, JSON=JSONL, URL có giao thức/hostname, đủ thông tin nguồn của129 hàng mới; SHA256 đầu vào/đầu ra trong manifest.
- Tất cả chưa có tọa độ, `eligible_for_primary_model=false`. Không train, không trích feature hay tự thay nhãn đủ dùng ở đợt thu thập này.

## Công việc tiếp theo

Tra lại các nguồn chỉ mục; định vị các hàng cụ thể trước; ghi bằng chứng và sai số. Phân biệt đá rơi, trượt chậm, trượt taluy và các quá trình khác, xác định nơi khởi phát thay vì nơi bị đất đá tác động. Kiểm tra ô250m, trùng tuyến/lý trình mới–cũ và liên kết sự kiện. Có thể còn ít hơn503 mẫu hợp lệ sau rà soát; mốc500 là mục tiêu raw, không phải bảo đảm cỡ mẫu train.
