# Nguồn sơ cấp cho rubric trượt lở: địa hình, khoảng cách và mưa

Ngày tra cứu: 30/11/2026. Phạm vi: hỗ trợ **bản nháp phương pháp** cho Lai Châu, Điện Biên, Sơn La, Yên Bái theo ranh giới cũ; không phải kết quả kiểm định hoặc bộ điểm chính thức. Ghi chú này không tính lớp chồng trọng số, không tạo raster điểm. Các nhóm địa chất, lớp phủ và đất được nghiên cứu riêng.

## 1. Cách đọc bằng chứng

Phân biệt ba đối tượng: (a) ranh giới phân lớp mà tác giả chọn; (b) FR hoặc trọng số thật sự tính trong vùng nghiên cứu của tác giả; (c) điểm 1–5 và ngưỡng mới do dự án đề xuất. Không gọi (c) là điểm được chứng minh bởi (a). FR là thống kê phụ thuộc kiểm kê, diện tích từng lớp và khu vực; FR = 0 không chứng minh an toàn tuyệt đối. Trọng số của cả yếu tố cũng không phải điểm của từng phân lớp.

Các nguồn địa phương dưới đây thuộc Yên Bái. Chưa có bằng chứng trong ghi chú này kiểm định khả năng chuyển trực tiếp sang ba tỉnh còn lại, hoặc sang lưới 250 m.

## 2. Khúc Thành Đông và cộng sự, JMES 2023

[Bài gốc, PDF 12 trang](https://jmes.humg.edu.vn/images/paper/2023/64_2/08.%20Khuc%20Thanh%20Dong%2079-90.pdf), DOI [10.46326/JMES.2023.64(2).08](https://doi.org/10.46326/JMES.2023.64(2).08). Tên: *So sánh phương pháp phân tích thứ bậc (AHP) và tỷ số tần suất (FR) trong đánh giá tính nhạy cảm với trượt lở đất. Trường hợp nghiên cứu tại huyện Văn Yên, tỉnh Yên Bái*.

Đã đọc nguyên bản và kiểm tra trực quan trang in 84, 87. **Cần lưu ý lỗi/khác biệt nhãn**:

| Vị trí | Nội dung đọc được | Hệ quả sử dụng |
|---|---|---|
| Hình 2a, tr.84 (trang PDF 6) | Dốc: 0–8; 8–15; 15–20; 20–25; >25°, đơn vị độ | Có thể tham khảo các mốc; không thấy bảng điểm phân lớp 1–5 |
| Hình 5, tr.87 (PDF 9) | Nhãn dốc đổi thành 0–8; 8–10; 10–15; 15–20; >25° | Không tự sửa hoặc tuyên bố hai hình hoàn toàn nhất quán |
| Hình 2b/2f và Hình 5 | Các nhãn khoảng cách đường/sông khác nhau và để khoảng trống, ví dụ 50–100 so với 0–50 m | Không đủ cơ sở chép thành một lookup liên tục chính xác |
| Bảng 2, tr.86 | Trọng số yếu tố: dốc 0,145; đường 0,188; sông 0,029 | Không phải điểm phân lớp; không chuyển nguyên vào bộ 12 đầu vào |

Bài dùng 10 yếu tố, **không có độ cao**. Trang 86 nêu dốc >25° có FR = 4,303; sông đạt tỷ lệ cao nhất ở 200–300 m. Kết luận tr.89 đề xuất kết hợp bản đồ nền với đo liên tục các yếu tố kích hoạt. [Nguồn và vị trí: mục 2.5, 3.2, 4; Hình 2, 5; Bảng 2](https://jmes.humg.edu.vn/images/paper/2023/64_2/08.%20Khuc%20Thanh%20Dong%2079-90.pdf).

## 3. Nguyen và cộng sự, Forests 2019: số liệu FR đối chứng

[Bài gốc toàn văn](https://www.mdpi.com/1999-4907/10/2/157), DOI [10.3390/f10020157](https://doi.org/10.3390/f10020157), *Hybrid Machine Learning Approaches for Landslide Susceptibility Modeling*, Văn Chấn, Yên Bái. Vị trí xác minh: **mục 3.2 và Table 2** trong HTML nhà xuất bản; chưa xác minh được số trang PDF. Bảng sau ghi các giá trị dữ kiện của Table 2, không đổi thành điểm dự án.

| Yếu tố | Khoảng gốc, theo thứ tự | FR tương ứng |
|---|---|---|
| Dốc (°) | 0–7,92; 7,92–17,82; 17,82–26,07; 26,07–34,65; 34,65–44,88; 44,88–84,16 | 0,00; 1,69; 1,44; 1,13; 0,58; 0,41 |
| Cao độ (m) | 0–200; 200–400; 400–600; 600–800; 800–1000; 1000–1200; 1200–1400; 1400–1600; 1600–1800; 1800–2542 | 0,63; 1,16; 1,66; 0,99; 0,87; 0,41; 0,29; 0,00; 0,00; 0,00 |
| Đường (m) | 0–100; 100–200; 200–300; 300–400; >400 | 2,72; 0,85; 0,90; 0,76; 0,50 |
| Sông (m) | 0–100; 100–200; 200–300; 300–400; >400 | 0,83; 1,56; 1,11; 1,00; 0,70 |

Dốc dùng natural breaks; DEM gốc 20 m. Các kết quả không đơn điệu: cao độ cực đại FR ở 400–600 m, sông ở 100–200 m; dốc tăng không đồng nghĩa FR luôn tăng. Bảng FR không phải thang 1–5. [Table 2, mục 3.2](https://www.mdpi.com/1999-4907/10/2/157).

## 4. Khuc và cộng sự, IJG 2023

[Bài gốc trên hệ thống tạp chí](https://ijg.e-geoinfo.com/index.php/journal/article/download/2743/1527), DOI [10.52939/ijg.v19i7.2743](https://doi.org/10.52939/ijg.v19i7.2743), *Comparison of Multi-Criteria Decision Making, Statistics, and Machine Learning Models for Landslide Susceptibility Mapping in Van Yen District, Yen Bai Province, Vietnam*.

Mục 2.2: 301 điểm; DEM 12,5 m; mưa là trung bình 10 năm từ sáu trạm. Mục 4.2/Hình 5: FR chuẩn hóa cao nhất ở cao độ 0–169 m (0,700), dốc 0–10° (0,479), 10–20° (0,275). Đường/sông có xu hướng gần hơn nhạy cảm hơn. Đây là **FR chuẩn hóa**, khác FR thô ở Forests. Trọng số AHP cả yếu tố đường = 0,151, sông = 0,021.

Đã đọc toàn văn HTML nhưng ảnh Hình 2/5 không tải thành công; chưa xác minh được toàn bộ mốc lớp hay các giá trị từng cột. Vì vậy không suy diễn phần còn thiếu, không chép biểu đồ thành điểm 1–5. Kết quả cao độ khác Văn Chấn càng cho thấy xếp hạng phải theo vùng. [Mục 2.2 và 4.2](https://ijg.e-geoinfo.com/index.php/journal/article/download/2743/1527).

## 5. Mưa: tách điều kiện nền và kích hoạt theo thời gian

Nguồn chính: Stanley và cộng sự (2021), *Data-Driven Landslide Nowcasting at the Global Scale*, [toàn văn Frontiers](https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2021.640043/full), DOI 10.3389/feart.2021.640043. Mục Introduction và *A Data-Driven Nowcast*, Figure 2/Table 1 phân biệt biến chậm/tĩnh (địa hình, thạch học) với mưa/ẩm đất thay đổi. Mô hình dùng mưa ngày hiện tại, tổng hai ngày trước và ẩm đất; chuẩn hóa mưa ngày bằng phân vị 99% tại từng vị trí. Phần mở đầu thảo luận ngưỡng cường độ–thời đoạn. Đây là ví dụ mô hình toàn cầu, **không phải bộ ngưỡng mm đã hiệu chỉnh cho Tây Bắc**. [Nguồn](https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2021.640043/full).

Nguồn bổ sung trực tiếp về thời đoạn/tích lũy: Lee và cộng sự (2022), *Dynamic landslide susceptibility analysis that combines rainfall period, accumulated rainfall, and geospatial information*, [PDF gốc](https://www.nature.com/articles/s41598-022-21795-z.pdf), DOI 10.1038/s41598-022-21795-z. Trang 1/Abstract mô tả ghép chuỗi mưa 672 giờ trước sự kiện với đặc trưng không gian; điều chỉnh khoảng tích lũy và khoảng tách trận mưa. Chưa xác minh toàn bộ bảng ngưỡng của bài; không lấy con số 672 giờ làm cửa sổ tối ưu cho dự án. [Nguồn](https://www.nature.com/articles/s41598-022-21795-z.pdf).

Khuyến nghị riêng của dự án: giữ bản đồ nhạy cảm nền và mô-đun kích hoạt mưa thành hai sản phẩm có phiên bản/đơn vị/thời gian riêng. Có thể khảo sát các cửa sổ tích lũy (thí dụ 24/48/72 giờ), cường độ ngắn hạn, thời lượng trận và ẩm đất nếu có. **Các cửa sổ này là phương án để thử, chưa phải ngưỡng cảnh báo được xác nhận**. Không thay mưa sự kiện bằng mưa trung bình năm, và không lấy trung bình mưa nhiều năm cộng thêm mưa sự kiện mà không đánh giá đếm trùng.

## 6. Bộ lớp ứng viên cho bản nháp 250 m — quyết định dự án

| Đầu vào | Phân lớp ứng viên đề nghị để thảo luận | Trạng thái điểm |
|---|---|---|
| Dốc (°) | [0,8); [8,15); [15,20); [20,25); [25,90] | 1,2,3,4,5 chỉ là kịch bản giả thuyết tăng dần; các mốc tham khảo Hình 2a JMES, không phải bảng điểm nguồn |
| Cao độ (m) | [0,200), tiếp tục bước 200 m đến 1800; [1800,+∞) | Để trống xếp hạng nguy cơ; giữ lớp để khảo sát. Mở rộng lớp cuối là điều chỉnh dự án, vì dữ liệu cao hơn 2542 m |
| Khoảng cách đường (m) | [0,250); [250,500); [500,1000); [1000,2000); [2000,+∞) | 5,4,3,2,1 chỉ là kịch bản gần đường; chưa hiệu chỉnh bằng kiểm kê địa phương |
| Khoảng cách sông (m) | Cùng các mốc đường để tiện đánh giá độ nhạy | 5,4,3,2,1 chỉ là kịch bản; không khẳng định nguồn cho thấy đơn điệu |

Các mốc khoảng cách **250/500/1000/2000 m không xuất hiện trong các nguồn đã xác minh ở trên**. Đây là lựa chọn thao tác phù hợp hơn để so sánh với lưới 250 m, phải đặt nhãn `project_scenario`, không ghi `literature_threshold`. Chưa có bằng chứng rằng đây là lựa chọn tối ưu. Khoảng rộng cuối phản ánh hiệu ứng gần tuyến, không phải bằng chứng mọi vị trí xa hơn 2 km đều ít nguy cơ.

Khoảng cách tại tâm ô 250 m có thể nhỏ hơn 100 m; điều đó không có nghĩa cả ô nằm trong dải 100 m. Đường chéo nửa ô xấp xỉ 176,8 m. Khi lấy các dải hẹp từ nghiên cứu 12,5–20 m, cần kiểm tra phương pháp raster hóa/tâm ô, độ đầy đủ của đường và sông, sai số vị trí, và có thể so sánh tỷ lệ diện tích trong buffer nếu vector gốc còn sẵn. Không thể suy ra an toàn ở taluy chỉ từ độ dốc trung bình ô lớn.

Quy ước nửa kín ở bảng là đề xuất để không trùng/hở ranh, không phải ký hiệu nguyên bản của bài. NoData phải giữ riêng; không gán điểm thấp. Trước mọi áp dụng cần dùng min/max đã kiểm tra từ raster thực tế; các khoảng ban đầu được giao nghiên cứu chỉ là bối cảnh, không phải kết quả đọc dữ liệu trong ghi chú này.

## 7. Điều kiện để chuyển từ bản nháp sang mô hình

Chưa đủ cơ sở khoa học để gọi đây là rubric nguy cơ được kiểm định cho bốn tỉnh. Cần kiểm kê trượt độc lập theo không gian/thời gian; phân biệt vị trí khởi phát và vật liệu tràn; kiểm tra thiên lệch khảo sát gần đường; đối chiếu tương quan DEM–dốc–địa chất–đất; đánh giá độ nhạy theo ngưỡng, trọng số, độ phân giải và sai số mạng tuyến. Cao độ nên giữ vai trò bối cảnh hoặc biến giải thích cho đến khi có bằng chứng địa phương để chấm điểm. Các bảng phân lớp 5 mức của bản đồ đầu ra trong bài không được dùng làm chứng cứ cho 5 điểm phân lớp của mọi yếu tố đầu vào.
