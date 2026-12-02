# Báo cáo phương pháp tìm kiếm và bổ sung tọa độ inventory sạt lở

Ngày cập nhật: **02/12/2026**. Tệp được bổ sung: [inventory_coordinate_template.csv](inventory_coordinate_template.csv).

## 1. Dữ liệu đầu vào và kết quả đồng bộ

Inventory có mô tả sự kiện, địa danh, thời gian và đường dẫn nguồn. Phần lớn nguồn không cung cấp trực tiếp kinh độ, vĩ độ của vết sạt, nên cần tra địa danh và ghi riêng mức bất định của tọa độ tham chiếu.

| Nội dung | Kết quả |
|---|---:|
| Bộ inventory dùng để tra cứu | 503 bản ghi |
| CSV nghiên cứu trước khi đồng bộ | 374 dòng, 19 trường |
| CSV sau khi bổ sung và lọc | **459 dòng, 61 trường** |
| Bán kính ước lượng dưới 5.000 m | 368 dòng |
| Bán kính đúng 5.000 m | 91 dòng |
| Bán kính trên 5.000 m đã loại khỏi CSV | **44 dòng** |
| Dòng còn thiếu kinh độ hoặc vĩ độ | 0 |

Trong 459 dòng, có **343 dòng từ CSV cũ** và **116 dòng của bộ mở rộng**. Trong 44 dòng bị loại, 31 dòng từng có trong CSV cũ và 13 dòng thuộc bộ mở rộng. Mã `record_id` và `source_stt` được giữ nguyên, không đánh số lại sau khi lọc.

Nguồn đồng bộ là [bảng làm việc 503 bản ghi](../../../../outputs/20261201-resume/inventory_all503_geolocation_working.csv). Bảng 503 và các tài liệu raw lịch sử được giữ để truy vết; CSV hiện tại là bản đã lọc.

## 2. Đọc nguồn và xác định đối tượng cần tìm

Mỗi bản ghi được xem xét theo địa danh, xã/huyện/tỉnh tại thời điểm sự kiện, tên đường, cọc kilômét và khoảng thời gian báo cáo. Khi nguồn chỉ nêu nơi cư trú của nạn nhân, không tự coi nơi cư trú là điểm sạt. Một tin có nhiều vị trí sạt cũng không mặc nhiên trở thành nhiều điểm độc lập đã xác minh.

Việc đối chiếu được thực hiện theo `record_id`, đồng thời kiểm tra bảy trường gốc: mã bản ghi, số thứ tự nguồn, tỉnh, thời gian, mô tả địa điểm, diễn biến và danh sách nguồn. Không nối hai bảng bằng vị trí dòng vì danh sách đã qua lọc và mở rộng.

## 3. Tra cứu bằng Google Maps và Google Earth

- Tìm tên bản/thôn, xã, đường và công trình có thể nhận diện như trường học, trạm y tế, cầu hoặc trụ sở. Dùng thêm tên huyện/tỉnh để hạn chế kết quả trùng tên.
- Đối chiếu loại đối tượng. Ví dụ, kết quả **Đỉnh Chu Va 12** là núi, không được dùng thay bản Chu Va 12; trụ sở xã hiện tại cũng có thể khác trụ sở trước sáp nhập.
- Khi có điểm địa danh phù hợp, lưu tọa độ và liên kết tham chiếu. Phân biệt tọa độ điểm với tọa độ tâm khung nhìn của bản đồ; không tự xem tâm màn hình là vị trí sạt.
- Ở những lượt có xem ảnh Earth, thông tin ảnh và nhận xét được ghi theo từng dòng. Không phải toàn bộ 503 bản ghi đều đã được kiểm tra ảnh trước/sau sự kiện, và quan sát nhà hoặc đường trên ảnh không đủ xác nhận một vết sạt.
- Dùng chỉ đường Maps để kiểm tra độ dài đoạn nối giữa các mốc. Chế độ ô tô có thể đi vòng do đường bị đóng hoặc khó đi; khoảng cách đi vòng không được dùng như chiều dài tim tuyến gốc. Một số lượt dùng chế độ đi bộ để đối chiếu đường trực tiếp, chỉ phục vụ kiểm tra hình tuyến.

Các trường lưu vết gồm `google_maps_url`, `google_earth_url`, `google_earth_query`, `map_imagery_display`, `map_visual_note`, `matched_place` và `coordinate_method`.

## 4. Đối chiếu danh mục địa danh, hồ sơ đường và GIS

### Địa danh và hệ tọa độ

Danh mục địa danh của Bộ TN&MT năm 2013 được dùng khi có tên và tọa độ bản, cầu hoặc đối tượng phù hợp. Tên có hậu tố A/B, trong/ngoài, số 1/2/3 hoặc đã sáp nhập được giữ như các khả năng cần đối chiếu, không chọn tùy ý một tên gần giống.

Tọa độ địa lý VN-2000 trong danh mục được chuyển **EPSG:4756 → EPSG:4326**, không coi trực tiếp số độ–phút–giây là WGS84. Khi sử dụng tọa độ phẳng của hồ sơ dự án, chỉ chuyển sau khi xác định hệ chiếu và kinh tuyến trục; ví dụ hồ sơ có đủ căn cứ sử dụng EPSG:9208. Phép đo khoảng cách và vòng bao dùng **UTM 48N, EPSG:32648**.

### Lý trình đường

Với các bản ghi dạng KmX+YYY, trước hết tìm mốc đầu tuyến, nút giao hoặc cầu có lý trình trong nguồn. Hình tuyến OSM được dùng để đo dọc đường, thay vì đo đường thẳng giữa hai đầu. Các đoạn đứt dữ liệu, tuyến cũ/mới, đường đi chung và chênh lệch lý trình phải được ghi nhận.

Nếu chưa khóa được cọc km nhưng xác định được hành lang, tọa độ có thể là tâm vùng tìm kiếm bao đoạn đường đó. Một số vòng bao được tính cho toàn đoạn đường trong xã hoặc toàn xã. Tâm vòng bao có thể nằm ngoài tim đường và **không phải tọa độ cọc km hay vết sạt**.

### Ranh hành chính

Ranh GADM 4.1 và lớp tỉnh/huyện lịch sử hỗ trợ kiểm tra địa bàn và phát hiện điểm khác tỉnh, huyện hoặc xã. Ranh này được tổng quát hóa và có trước đợt sáp nhập 2025; không dùng riêng ranh cũ để khẳng định một địa chỉ xã mới là sai. Các xung đột được giữ trong `source_location_conflict` và ghi chú rà soát.

## 5. Ví dụ trong quá trình tra cứu

| Bản ghi | Căn cứ và cách xử lý |
|---|---|
| **11 — Lùng Thàng–Lùng Cù** | Hai địa danh có tọa độ trong danh mục; Maps trả đoạn nối khoảng 5,1 km. Dùng trung điểm hai mốc để khoanh hành lang, thêm dự phòng và giữ bán kính 5 km. Ngã ba cao su trong nguồn chưa được khóa chính xác. |
| **27, 43 — ĐT128** | Đối chiếu gốc tuyến tại QL12 Km70+300, đoạn đầu Maps khoảng 8,2 km, đoạn OSM liên tục khoảng 25,735 km và đoạn bắc kiểm tra khoảng 3,4 km. Tổng gần 37 km của danh mục hỗ trợ phép suy vị trí; chưa có ảnh xác nhận cọc km. |
| **84 — QL4D Km76+650** | Tin VOV1 gắn Km76+690 với bản Chu Va 12, chỉ cách 40 m lý trình. Dùng tọa độ bản trong danh mục làm mốc khu vực; không đồng nhất hai vụ sạt khác ngày và không dùng pin đỉnh núi. |
| **184 — Nà Un** | Tọa độ Nà Un Trong có trong danh mục; tên Nà Un hiện tại có trên cổng tỉnh. Quan hệ nối tên được hỗ trợ bởi bản sao bản án, là nguồn thứ cấp chưa đối chiếu bản gốc; hạn chế này được giữ trong CSV. |
| **318, 319, 365, 373 — Khau Phạ** | Tin các năm 2021/2023 gắn Km263+500 và Km269+800 với Cao Phạ. Khoanh toàn đoạn QL32 liên tục trong Cao Phạ cũ. Với tin sau 2025, việc áp dụng quan hệ lý trình cũ còn giả định ổn định tuyến, chưa thay thế kiểm tra bình đồ. |
| **435, 436 — đường U Ma** | Maps từ bản Thu Lũm cũ tới U Ma khoảng 22,6 km. Dùng làm kiểm tra với lý trình, có dự phòng cho gốc chưa xác nhận. STT436 giữ 5 km; STT435 vẫn 6 km nên bị loại khỏi CSV đã lọc. Trụ sở Thu Lũm mới không được dùng thay gốc cũ. |

Nguồn minh họa: [danh mục Lai Châu, TT44/2013](https://datafiles.chinhphu.vn/cpp/files/vbpq/2014/01/tt-44.pdf), [VOV1 về Km76+690](https://vov1.vov.vn/xa-hoi/tin-doi-song-xa-hoi/thong-xe-buoc-1-tai-diem-sat-lo-tren-quoc-lo-4d-o-lai-chau-111010.vov), [bài báo về Km269+800 tại Cao Phạ](https://baolaocai.vn/thong-duong-quoc-lo-32-doan-qua-deo-khau-pha-sau-5-gio-bi-ach-tac-do-sat-lo-vi-mua-lon-post434574.html). Nguồn cụ thể và điều kiện suy luận của từng dòng nằm trong các trường nguồn/ghi chú của CSV.

## 6. Ý nghĩa bán kính và quy tắc lọc

`uncertainty_m` là **bán kính ước lượng làm việc**, không phải sai số đo thực địa hay khoảng tin cậy thống kê. Bán kính có thể phản ánh phạm vi bản, cả hành lang đường, nhiều địa danh ứng viên hoặc vùng cấp xã; các trường hợp này không có cùng mức chứng cứ với tọa độ vết sạt.

Quy tắc lọc CSV hiện tại là:

```text
Giữ: 0 < uncertainty_m <= 5000
Loại: uncertainty_m > 5000
```

Do đó 91 dòng đúng 5.000 m vẫn được giữ. Không tự hạ bán kính chỉ để đạt số lượng. Những trường hợp chưa đủ căn cứ, đường thiếu hình tuyến hoặc kết quả bản đồ không phù hợp được giữ bất định lớn và loại khỏi bản CSV này.

## 7. Kiểm tra và các giới hạn còn lại

Đã kiểm tra 459 mã bản ghi duy nhất, đủ kinh/vĩ độ, đủ 61 cột, đúng phân hoạch 459 giữ/44 loại, bảo toàn nội dung nguồn và lưu CSV UTF-8 có BOM. Các lượt kiểm tra GIS không xác nhận thay cho vị trí vết sạt.

**Toàn bộ 459 dòng vẫn là `location_quality=approximate` và `eligible_for_primary_model=False`.** Lọc ≤5 km không tự chuyển bản ghi thành nhãn huấn luyện đã duyệt. Chưa tạo mẫu đối chứng, chia train/test hoặc huấn luyện model trong lần đồng bộ này.

Đủ 61 trường không có nghĩa mọi ô đều có giá trị xác minh. `site_id` và `event_id` chưa chốt được giữ trống; `process_type` và `location_role` chưa xác minh giữ `unknown`. Các trường tọa độ nguồn hoặc tọa độ ứng viên không áp dụng cũng có thể trống. Riêng **37 dòng cũ chưa lưu URL nguồn tọa độ riêng** trong `coordinate_source_url`, nhưng còn liên kết tra địa danh ở `google_earth_url`; liên kết tìm kiếm không thay cho ảnh chụp số tọa độ hoặc bằng chứng vết sạt.

Trước khi dùng làm nhãn chính, cần xác nhận vị trí tại thời điểm sự kiện, xem lại các tâm vùng dùng chung, chốt nhóm địa điểm/sự kiện và đánh giá độ bất định so với đơn vị phân tích. Xem [hướng dẫn pipeline](../../PIPELINE.md).

## 8. Tệp lưu vết

- [Bản sao CSV trước khi sửa](../../../../outputs/20261202-research-data-sync/inventory_coordinate_template.before.csv).
- [44 dòng bị loại, lưu ngoài research/data](../../../../outputs/20261202-research-data-sync/excluded_over5000m_44.csv).
- [Biên bản kiểm tra và checksum đồng bộ](../../../../outputs/20261202-research-data-sync/verification.json).
- [Chi tiết lượt tra gần nhất](../../../../outputs/20261202-target-under10-pass2/report.txt) và [tọa độ, nguồn, giả định của lượt đó](../../../../outputs/20261202-target-under10-pass2/proposals.json).

Các bản raw và bảng làm việc 503 dòng được giữ nguyên để có thể khôi phục và tiếp tục kiểm chứng 44 bản ghi chưa đạt ngưỡng lọc.
