# Rubric nháp Landslide-WebGIS: toàn bộ dữ liệu hiện có

Ngày 30/11/2026. Phạm vi: Lai Châu, Điện Biên, Sơn La và Yên Bái theo bộ ranh giới đã bàn giao.

Bản nháp đã sử dụng toàn bộ dữ liệu để mô tả, phân lớp hoặc phục vụ đối chiếu/phạm vi. Điểm thử nghiệm được phân biệt với dữ kiện nguồn; chưa có trọng số cuối, raster điểm chính thức hoặc bản đồ LSI.

## 1. Danh mục và kết quả đọc dữ liệu

Có 12 raster yếu tố, 3 vector, project QGIS hiện tại, bộ 374 địa điểm sạt lở ở ba định dạng và một TIFF mưa. Ba định dạng JSON/JSONL/Markdown là các biểu diễn của cùng bộ địa điểm, không phải ba bộ sự kiện độc lập.

| Nhóm | Dữ liệu đã đưa vào | Vai trò |
|---|---|---|
| Địa hình | DEM và Slope | Phân bố độ cao/độ dốc; phân lớp và kịch bản điểm |
| Địa chất | GLiM raster và vector | 20 mã và bảng tra; vector không có thêm trọng số |
| Lớp phủ | WorldCover | 7 mã; nhận diện mặt nước và bề mặt |
| Đất | Clay, Sand, Silt, SOC, BDOD, CFVO | Giữ đủ 6 đầu vào trong một nhóm đất |
| Khoảng cách | Roads và Rivers corrected | Phân bố và các dải ảnh hưởng ứng viên |
| Ranh giới | Study area và District | Mask, thống kê, hiển thị |
| Sạt lở thực tế | 374 mô tả địa điểm có nguồn | Chuẩn bị inventory; chưa có tọa độ để trích raster |
| Mưa | TIFF 22/11/2026 và dữ liệu sẽ bổ sung | Kiểm tra cấu trúc và thiết kế nhánh theo thời gian |
| Project | QGIS/tesst2.qgz | Tiếp tục dùng project này; cập nhật đường dẫn khi cần |

<!-- PAGEBREAK -->

### Thống kê toàn bộ raster trong vùng nghiên cứu

Thống kê dưới đây tính trong mask theo tâm pixel, gồm 633.743 ô (39.608,94 km² trên lưới), chưa loại mặt nước. Vì vậy min/max có thể khác thống kê toàn tệp trong tài liệu khảo sát trước.

| Yếu tố | Đơn vị | Min | Trung vị | Max | Pixel hợp lệ |
|---|---|---|---|---|---|
| Độ cao | m | 20,99 | 811,95 | 3.023,17 | 633.743 |
| Độ dốc | degree | 0,00 | 13,20 | 55,83 | 630.025 |
| Thạch học | mã | 1,00 | 6,00 | 20,00 | 633.743 |
| Lớp phủ | mã | 10,00 | 10,00 | 90,00 | 633.721 |
| Sét | đơn vị lưu gốc* | 175,41 | 301,07 | 507,96 | 622.780 |
| Cát | đơn vị lưu gốc* | 173,27 | 239,17 | 392,28 | 622.780 |
| Bụi | đơn vị lưu gốc* | 176,27 | 314,00 | 456,86 | 622.780 |
| Carbon hữu cơ | đơn vị lưu gốc* | 64,54 | 110,49 | 304,81 | 622.776 |
| Dung trọng | đơn vị lưu gốc* | 92,89 | 123,05 | 141,00 | 622.776 |
| Mảnh thô | đơn vị lưu gốc* | 8,00 | 124,68 | 297,03 | 622.780 |
| Khoảng cách đường | m | 5,93 | 511,44 | 14.636,77 | 633.743 |
| Khoảng cách sông/suối | m | 23,39 | 2.441,76 | 18.734,19 | 633.743 |

*Các thuộc tính đất giữ giá trị đang lưu. Phép đổi đơn vị được giải thích ở mục 4; chưa thay đổi raster gốc.

Cả 12 raster trùng lưới EPSG:32648, 250 m, 1233 × 1004. Giao vùng hợp lệ của cả 12 lớp có 619.828 pixel (97,8043% mask); đây là thống kê phạm vi, không phải đánh giá độ chính xác mô hình.

<!-- PAGEBREAK -->

## 2. Phân lớp địa hình và khoảng cách

Ký hiệu khoảng dùng [cận dưới, cận trên); lớp cuối mở tới +∞. Các bảng sau bao phủ đầy đủ pixel hợp lệ của từng lớp. Diện tích là pixel × 0,0625 km².

Nguồn [Khúc Thành Đông và cộng sự (2023), Hình 2a, trang 84](https://jmes.humg.edu.vn/images/paper/2023/64_2/08.%20Khuc%20Thanh%20Dong%2079-90.pdf) có các mốc dốc 8/15/20/25°. Nhãn giữa một số hình của bài không nhất quán; ghi chú nghiên cứu lưu rõ khác biệt. Điểm tăng 1–5 dưới đây là kịch bản cơ chế do dự án đề xuất, không phải điểm phân lớp được trích nguyên từ bài.

[Nguyen và cộng sự (2019), Table 2](https://www.mdpi.com/1999-4907/10/2/157) cho thấy FR cực đại ở cao độ 400–600 m tại Văn Chấn; các lớp dốc và khoảng cách cũng có thể không đơn điệu. Không chuyển trực tiếp thứ hạng FR của nghiên cứu đó thành điểm cho bốn tỉnh.

Với khoảng cách, mốc 250/500/1000/2000 m và điểm 5→1 chỉ là kịch bản khảo sát tác động gần tuyến trên lưới hiện tại. Nguồn khu vực không xác nhận các mốc này là ngưỡng tối ưu hoặc quan hệ luôn giảm đều. Giữ chúng để thảo luận và thử độ nhạy, chưa dùng xuất sản phẩm chính thức.

### Độ dốc (độ)

| Khoảng | Điểm thử | Pixel | Diện tích km² | % hợp lệ |
|---|---|---|---|---|
| 0 ≤ x < 8 | 1 | 165.822 | 10.363,88 | 26,32 |
| 8 ≤ x < 15 | 2 | 202.710 | 12.669,38 | 32,17 |
| 15 ≤ x < 20 | 3 | 132.203 | 8.262,69 | 20,98 |
| 20 ≤ x < 25 | 4 | 80.756 | 5.047,25 | 12,82 |
| ≥ 25 | 5 | 48.534 | 3.033,38 | 7,70 |

### Độ cao (m)

| Khoảng | Điểm thử | Pixel | Diện tích km² | % hợp lệ |
|---|---|---|---|---|
| 0 ≤ x < 200 | Chưa xếp | 40.885 | 2.555,31 | 6,45 |
| 200 ≤ x < 400 | Chưa xếp | 56.338 | 3.521,12 | 8,89 |
| 400 ≤ x < 600 | Chưa xếp | 92.130 | 5.758,12 | 14,54 |
| 600 ≤ x < 800 | Chưa xếp | 120.346 | 7.521,62 | 18,99 |
| 800 ≤ x < 1000 | Chưa xếp | 113.678 | 7.104,88 | 17,94 |
| 1000 ≤ x < 1200 | Chưa xếp | 86.629 | 5.414,31 | 13,67 |
| 1200 ≤ x < 1400 | Chưa xếp | 52.675 | 3.292,19 | 8,31 |
| 1400 ≤ x < 1600 | Chưa xếp | 30.241 | 1.890,06 | 4,77 |
| 1600 ≤ x < 1800 | Chưa xếp | 17.151 | 1.071,94 | 2,71 |
| ≥ 1800 | Chưa xếp | 23.670 | 1.479,38 | 3,73 |

### Khoảng cách đường (m)

| Khoảng | Điểm thử | Pixel | Diện tích km² | % hợp lệ |
|---|---|---|---|---|
| 0 ≤ x < 250 | 5 | 211.203 | 13.200,19 | 33,33 |
| 250 ≤ x < 500 | 4 | 101.981 | 6.373,81 | 16,09 |
| 500 ≤ x < 1000 | 3 | 118.072 | 7.379,50 | 18,63 |
| 1000 ≤ x < 2000 | 2 | 110.883 | 6.930,19 | 17,50 |
| ≥ 2000 | 1 | 91.604 | 5.725,25 | 14,45 |

### Khoảng cách sông/suối (m)

| Khoảng | Điểm thử | Pixel | Diện tích km² | % hợp lệ |
|---|---|---|---|---|
| 0 ≤ x < 250 | 5 | 45.035 | 2.814,69 | 7,11 |
| 250 ≤ x < 500 | 4 | 39.156 | 2.447,25 | 6,18 |
| 500 ≤ x < 1000 | 3 | 70.901 | 4.431,31 | 11,19 |
| 1000 ≤ x < 2000 | 2 | 118.667 | 7.416,69 | 18,72 |
| ≥ 2000 | 1 | 359.984 | 22.499,00 | 56,80 |

Cao độ giữ 10 khoảng mô tả, chưa xếp điểm do chưa có quan hệ địa phương đủ căn cứ. Lớp cuối ≥1800 m mở rộng để bao phủ DEM hiện tại, không chỉ dừng ở 2542 m như nghiên cứu tham khảo. Các dải khoảng cách tính tại ô không chứng minh toàn bộ diện tích ô nằm trong dải đó.

<!-- PAGEBREAK -->

## 3. Thạch học và lớp phủ

### Thạch học: dùng đủ 20 mã

Đã đối chiếu 100 polygon GLiM với 20 mã raster. [Hartmann & Moosdorf (2012), Appendix A, Table A2](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2012GC004370) là nguồn tra ba cấp mã. Hậu tố cl nghĩa vật liệu thực vật hóa thạch/than, không phải hàm lượng sét; mã mt cuối chuỗi là ảnh hưởng biến chất, khác lớp biến chất chính.

Excel có đủ tên nhóm, thông tin bổ sung, số pixel và diện tích cho từng mã. Chưa xếp 20 loại đá theo số ID hoặc độ bền suy đoán; điểm cần quan hệ địa chất, phong hóa/cấu trúc và bằng chứng sạt lở địa phương. Đây vẫn là dữ liệu được sử dụng, không bị loại khỏi bản nháp.

| ID | Litho | Nhóm chính | Pixel | Diện tích km² |
|---|---|---|---|---|
| 1 | smmxcl | Trầm tích hỗn hợp | 59.822 | 3.738,88 |
| 2 | sssscl | Trầm tích vụn silic | 983 | 61,44 |
| 3 | ssmxbs | Trầm tích vụn silic | 12 | 0,75 |
| 4 | smmxmt | Trầm tích hỗn hợp | 174.634 | 10.914,62 |
| 5 | smmx__ | Trầm tích hỗn hợp | 38.680 | 2.417,50 |
| 6 | scpu__ | Trầm tích carbonate | 63.580 | 3.973,75 |
| 7 | scmxmt | Trầm tích carbonate | 38.053 | 2.378,31 |
| 8 | pa____ | Xâm nhập acid | 42.516 | 2.657,25 |
| 9 | smmxvr | Trầm tích hỗn hợp | 54.018 | 3.376,12 |
| 10 | vb____ | Núi lửa bazơ | 49.473 | 3.092,06 |
| 11 | pb____ | Xâm nhập bazơ | 49.494 | 3.093,38 |
| 12 | scmx__ | Trầm tích carbonate | 20.905 | 1.306,56 |
| 13 | mt____ | Biến chất | 27.926 | 1.745,38 |
| 14 | sumxcl | Trầm tích chưa gắn kết | 12.453 | 778,31 |
| 15 | scsh__ | Trầm tích carbonate | 19 | 1,19 |
| 16 | smsh__ | Trầm tích hỗn hợp | 592 | 37,00 |
| 17 | ssmxcl | Trầm tích vụn silic | 14 | 0,88 |
| 18 | sspyvr | Trầm tích vụn silic | 144 | 9,00 |
| 19 | scpuvr | Trầm tích carbonate | 118 | 7,38 |
| 20 | ssmx__ | Trầm tích vụn silic | 307 | 19,19 |

### Lớp phủ: dùng đủ 7 mã

[ESA WorldCover PUM v2.0, Table 3](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf) mô tả mã che phủ, không cung cấp điểm sạt lở. Tree cover có thể gồm cây trồng gỗ; lớp trống có thể gồm đá lộ. [Roering và cộng sự (2003)](https://pubs.usgs.gov/publication/70025712) hỗ trợ xem xét gia cường rễ nhưng không chứng minh mọi pixel cây gỗ đều an toàn.

| Mã | Lớp phủ | Pixel | Diện tích km² |
|---|---|---|---|
| 10 | Che phủ cây gỗ | 442.924 | 27.682,75 |
| 30 | Thảm cỏ | 145.567 | 9.097,94 |
| 40 | Đất cây trồng | 32.563 | 2.035,19 |
| 50 | Xây dựng | 3.507 | 219,19 |
| 60 | Trống/ít thực vật | 971 | 60,69 |
| 80 | Mặt nước thường xuyên | 8.188 | 511,75 |
| 90 | Đất ngập nước cây thân thảo | 1 | 0,06 |

NoData 0 khác lớp nước 80. Mặt nước được dùng để xem xét phạm vi mô hình; chưa gán điểm nhạy cảm thấp. Lớp 90 có một pixel vẫn giữ trong bảng tra và đánh dấu để đối chiếu.

<!-- PAGEBREAK -->

## 4. Nhóm đất: giữ đủ sáu thuộc tính

[ISRIC SoilGrids layers](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html) quy định đơn vị và Q0.50 là trung vị dự báo. Nếu tệp còn đơn vị gốc: clay/sand/silt chia 10 ra % khối lượng; SOC chia 10 ra g/kg; BDOD chia 100 ra kg/dm³; CFVO chia 10 ra % thể tích. Chưa xác nhận từ lịch sử xử lý rằng tệp đã đổi đơn vị hay chưa, nên bảng giữ cả giá trị lưu và phép đổi có điều kiện.

| Biến | Phép đổi nếu còn đơn vị gốc | Min đổi | Trung vị đổi | Max đổi |
|---|---|---|---|---|
| clay | x/10 | 17,54 | 30,11 | 50,80 |
| sand | x/10 | 17,33 | 23,92 | 39,23 |
| silt | x/10 | 17,63 | 31,40 | 45,69 |
| soc | x/10 | 6,45 | 11,05 | 30,48 |
| bdod | x/100 | 0,93 | 1,23 | 1,41 |
| cfvo | x/10 | 0,80 | 12,47 | 29,70 |

### Cách dùng cả sáu biến mà không tính lặp

Clay, Sand và Silt cùng mô tả thành phần cơ giới. [Poggio và cộng sự (2021), §2.1.2](https://soil.copernicus.org/articles/7/217/2021/) mô tả mô hình thành phần; ba lớp sẽ dùng chung khối texture. Tổng ba trung vị biên có thể không bằng 1000 g/kg. Không tự sửa pixel để ép khép tổng hoặc coi sai lệch tổng là bằng chứng lỗi.

SOC, BDOD và CFVO vẫn được giữ trong nhóm đất để thể hiện hữu cơ, độ chặt và mảnh thô. [Saxton & Rawls (2006)](https://acsess.onlinelibrary.wiley.com/doi/abs/10.2136/sssaj2005.0117) hỗ trợ vai trò của các thuộc tính đối với nước trong đất; không cung cấp bảng điểm trượt lở. Các bằng chứng thực nghiệm về [SOC](https://acsess.onlinelibrary.wiley.com/doi/full/10.2136/sssaj2014.01.0007) và [hỗn hợp đất–đá](https://cge.nhri.cn/en/article/doi/10.11779/CJGE202108009) không hỗ trợ một chiều tác động chung cho mọi điều kiện.

Đã tính 30 khoảng phân vị Q1–Q5 cho sáu biến, kèm số pixel và diện tích trong Excel/CSV. Đây là các lớp mô tả phân bố, không phải 30 lớp đã có điểm nguy cơ. Độ sâu 15–30 cm không được diễn giải thành độ sâu mặt trượt.

Tương quan mô tả trên 619.828 pixel chung: DEM–BDOD khoảng -0,714; DEM–SOC 0,519; SOC–BDOD -0,578; Clay–Sand -0,476. Các con số này giúp thiết kế nhóm trọng số và thử độ nhạy; không chứng minh quan hệ nhân quả hoặc độc lập vì pixel có tự tương quan không gian.

Cấu trúc đề xuất là một ngân sách trọng số cho toàn nhóm đất, bên trong gồm texture (đủ ba thành phần), SOC, BDOD, CFVO. Chưa gán trọng số số học cho các nhánh khi chưa có căn cứ.

<!-- PAGEBREAK -->

## 5. Trọng số, phạm vi và mưa

### Cấu trúc tổng hợp sẽ hoàn thiện

Bảy nhóm nền: độ dốc, độ cao, thạch học, lớp phủ, nhóm đất sáu biến, khoảng cách đường và khoảng cách sông. Khi có điểm và trọng số được thống nhất: LSI = Σ Wi × Si, tổng Wi = 1. Hiện sheet Weights để trống trọng số đầu vào; ô tổng hiển thị “Chưa đủ trọng số”, không tạo tổng bằng 0 hoặc trọng số đều giả định.

Ranh giới, vector tra GLiM và dữ liệu sạt lở có vai trò hỗ trợ phạm vi/tra cứu/kiểm định, không nhận thêm trọng số. Hai vector ranh giới giữ CRS 4326; chuyển bản sao khi cần tính toán mét và lọc huyện theo vùng nghiên cứu. Tiếp tục dùng project tesst2.qgz hiện tại.

### Mưa đang có

Tệp mua_tay_bac_20261122_1900_ICT.tif: EPSG:4326; 225 × 135; pixel 0,02°; đơn vị mm/h; cả 30.375 ô hợp lệ đều bằng 0. Mốc 22/11/2026 19:00 ICT lấy từ tên tệp, chưa xác minh được nhà cung cấp, chu kỳ tích lũy hoặc ý nghĩa quan trắc/dự báo. Không kết luận ảnh này lỗi hoặc phản ánh mọi thời điểm không mưa.

### Mưa sẽ bổ sung

[Iverson (2000)](https://pubs.usgs.gov/publication/70022499) trình bày cơ chế thấm và áp lực nước. [Stanley và cộng sự (2021)](https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2021.640043/full) phân biệt điều kiện nền với mưa và ẩm đất thay đổi. Dự án giữ bản đồ nhạy cảm tĩnh và nhánh kích hoạt theo thời gian riêng, phù hợp README hiện có.

Khi nhận dữ liệu, lưu vị trí/ô lưới, nguồn, đơn vị, thời điểm phát hành, thời điểm hiệu lực, quan trắc hay dự báo, khoảng tích lũy và cờ thiếu dữ liệu. Có thể khảo sát cường độ và tổng mưa 1h/3h/24h/72h/7 ngày; đây là cửa sổ ứng viên, chưa có ngưỡng cảnh báo mm được xác nhận.

Nếu đầu vào là cường độ I (mm/h), tổng mưa R = Σ I_k × Δt_k với Δt bằng giờ và ý nghĩa đại diện thời đoạn phù hợp. Nếu đã là lượng mưa mm của từng khoảng, chỉ cộng các khoảng không trùng. Giữ dữ liệu thiếu khác mưa bằng 0; resample mưa lên 250 m không tạo thêm độ chi tiết thực.

### Bộ địa điểm sạt lở

374 địa điểm gồm Lai Châu 91, Điện Biên 80, Sơn La 138, Yên Bái theo địa giới cũ 65. Đã dùng để đánh giá khả năng đối chiếu và cấu trúc dữ liệu; schema chưa có tọa độ. Bước tiếp theo là định vị có bằng chứng, ghi sai số và loại quá trình, tách địa điểm/sự kiện trùng; không dùng tâm xã như tọa độ sạt lở chính xác.

<!-- PAGEBREAK -->

## 6. Tái lập và sản phẩm

Giữ nguyên toàn bộ TIFF/vector và project QGIS gốc trong lần thực hiện này. Các sản phẩm mới nằm trong outputs/20261130-landslide-rubric; ghi chú nguồn và phương pháp nằm trong docs của repo.

### Các bước đã thực hiện

1. Đọc toàn bộ 12 raster và 3 vector bằng GDAL/OGR. Raster hóa ranh giới theo tâm pixel trên chính geotransform DEM, không thay lưới hay ghi lại đầu vào.

2. Tính min/trung vị/max, độ phủ, 48 cặp tỉnh–yếu tố, tần suất 20 mã GLiM và 7 mã lớp phủ, 30 khoảng phân vị đất và ma trận tương quan.

3. Đếm pixel trong 25 khoảng địa hình/khoảng cách ứng viên, kiểm tra từng ngưỡng và hai giá trị lân cận. Chưa dùng điểm thử nghiệm để tạo raster chính thức.

4. Tạo workbook 12 sheet; kiểm tra công thức diện tích/tỷ lệ, tổng lớp và tình huống thiếu trọng số. Đọc lại tệp xuất để so số đếm với kết quả GDAL.

Lệnh phân tích, chạy tại thư mục môn học: python-qgis.bat Landslide-WebGIS/qgis/processing/analyze_rubric_inputs.py. Môi trường khảo sát GDAL 3.13.3, Python 3.12.15, NumPy 2.4.6. Các script dựng sản phẩm giữ trong thư mục _build để tái lập.

### Việc tiếp theo để có raster điểm chính thức

Cần hoàn thiện điểm cho DEM, 20 lớp thạch học, 7 lớp phủ và khối đất; đánh giá ba kịch bản điểm địa hình/khoảng cách, rồi xác định trọng số có căn cứ. Có thể dùng tài liệu địa phương và phản biện chuyên môn; inventory có tọa độ sẽ tăng khả năng kiểm định nhưng không được tự giả lập từ các mô tả hiện tại.

Sau khi Rubric được thống nhất mới Reclassify các yếu tố trên cùng mask, xuất raster điểm, kiểm tra rồi Weighted Overlay. Việc còn mở thuộc về phương pháp chấm điểm; không phải yêu cầu thu thập lại bộ dữ liệu GIS đã bàn giao.

<!-- PAGEBREAK -->

### Tài liệu nguồn

Chi tiết vị trí trang/bảng, cách đọc và giới hạn được lưu trong hai ghi chú nghiên cứu. Các nguồn chính:

- [S01: ISRIC SoilGrids layers](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html). Properties; depth intervals; prediction quantiles. Đơn vị, phép đổi, 15–30 cm, Q0.50; không cung cấp điểm sạt lở.

- [S02: Poggio et al. (2021), SoilGrids 2.0](https://soil.copernicus.org/articles/7/217/2021/). §2.1.2, Eq. (1). Texture là thành phần. Trung vị biên không tự bảo đảm khép tổng.

- [S03: Hartmann & Moosdorf (2012), GLiM](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2012GC004370). Appendix A, §A4, Table A2. Tra mã thạch học; không dùng ID làm thứ hạng nguy hiểm.

- [S04: ESA WorldCover Product User Manual v2.0](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf). §3.3.1, Table 3, trang in 15. Mã lớp/ý nghĩa che phủ; không cung cấp điểm sạt lở.

- [S05: Khúc Thành Đông và cộng sự (2023), Văn Yên](https://tapchi.humg.edu.vn/images/paper/2023/64_2/08.%20Khuc%20Thanh%20Dong%2079-90.pdf). AHP và FR; xem ghi chú nghiên cứu. Nguồn khu vực; không sao chép trọng số cho toàn bộ bốn tỉnh.

- [S06: Comparison of MCDM, Statistics and ML, Văn Yên (2023)](https://doi.org/10.52939/ijg.v19i7.2743). Phân lớp các biến; xem ghi chú nghiên cứu. Đối chiếu ngưỡng và hướng tác động theo vùng.

- [S07: Saxton & Rawls (2006)](https://acsess.onlinelibrary.wiley.com/doi/abs/10.2136/sssaj2005.0117). Abstract. Texture, hữu cơ, mật độ/sỏi liên quan thủy lực; không phải bảng điểm trượt.

- [S08: Iverson (2000), Landslide triggering by rain infiltration](https://pubs.usgs.gov/publication/70022499). USGS publication abstract. Thấm mưa, áp lực nước và thời gian; không có ngưỡng mm áp chung.

- [S09: Roering et al. (2003)](https://pubs.usgs.gov/publication/70025712). USGS publication abstract. Cơ chế gia cường rễ; không suy cây gỗ luôn an toàn.

- [S10: Chakraborty et al. (2014)](https://acsess.onlinelibrary.wiley.com/doi/full/10.2136/sssaj2014.01.0007). Results and Discussion; Conclusions. Tác động hữu cơ phụ thuộc đất/điều kiện thí nghiệm.

- [S11: Yang et al. (2021)](https://cge.nhri.cn/en/article/doi/10.11779/CJGE202108009). Abstract, DOI 10.11779/CJGE202108009. Tỷ lệ đá và sức chống cắt có thể phi tuyến; không chuyển ngưỡng sang CFVO.

- [S12: Nguyen et al. (2019), Van Chan, Yen Bai](https://doi.org/10.3390/f10020157). Table 2: classes and frequency ratios. Phân lớp theo vùng; FR cho thấy độ cao/độ dốc/khoảng cách có thể không đơn điệu.

- [S13: Stanley et al. (2021), LHASA 2](https://doi.org/10.3389/feart.2021.640043). Dynamic rainfall and static conditions. Tham khảo cách tách yếu tố tĩnh và mưa hiện tại/trước đó; không chuyển mô hình ML vào dự án.
