# Cơ sở nguồn: SoilGrids, GLiM và WorldCover trong chỉ số nhạy cảm trượt lở

Ngày kiểm tra: 2026-11-30. Phạm vi: sáu biến SoilGrids 15–30 cm, Q0.5; 20 mã GLiM và bảy mã WorldCover được cung cấp trong yêu cầu nghiên cứu. Bảng ID bên dưới là đầu vào của yêu cầu, chưa phải kết quả kiểm tra giá trị raster tại máy.

## Kết luận sử dụng

Các nguồn xác nhận được **ý nghĩa biến, đơn vị, cơ chế và giới hạn**, chưa cung cấp một bảng điểm trượt lở 1–5 áp dụng trực tiếp cho vùng nghiên cứu. Có thể chuẩn bị lớp dữ liệu và bảng chú giải ngay. Điểm thứ bậc và trọng số phải ghi rõ là giả thuyết chuyên gia hoặc được hiệu chỉnh bằng kiểm kê trượt lở địa phương. Một chỉ số độ nhạy cảm không tự trở thành xác suất, cảnh báo theo thời gian hay bản đồ rủi ro thiệt hại.

Không có căn cứ trong các tài liệu dữ liệu gốc để mặc định: sét cao luôn nguy hiểm; cát cao luôn an toàn; hữu cơ cao luôn an toàn; đá vụn nhiều luôn nguy hiểm; rừng luôn an toàn; mặt nước là mức nguy hiểm thấp.

## 1. SoilGrids: chuẩn hóa đúng trước khi chấm điểm

Nguồn chính thức: ISRIC, [SoilGrids layers](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html), các mục **Properties**, **Depth intervals**, **Prediction quantiles**. Q0.50 là trung vị dự báo, không phải giá trị trung bình, xác suất xảy ra trượt lở hoặc độ tin cậy 50%. Lớp 15–30 cm đại diện khoảng sâu đó.

| Biến | Đơn vị lưu trữ | Quy đổi từ giá trị raster `x` |
|---|---|---|
| clay | g/kg | `x/10` % khối lượng |
| sand | g/kg | `x/10` % khối lượng |
| silt | g/kg | `x/10` % khối lượng |
| soc | dg/kg | `x/10` g/kg; `x/100` % khối lượng carbon |
| bdod | cg/cm³ | `x/100` kg/dm³ = g/cm³; `10*x` kg/m³ |
| cfvo | cm³/dm³ | `x/10` % thể tích |

`soc` là nồng độ carbon hữu cơ, không phải trữ lượng carbon; không đồng nhất SOC với phần trăm chất hữu cơ. `cfvo` dùng cơ sở thể tích, ba phần hạt dùng cơ sở khối lượng; không cộng chúng thành 100%.

**Texture là dữ liệu thành phần.** [Poggio và cộng sự (2021)](https://soil.copernicus.org/articles/7/217/2021/), §2.1.2, phương trình (1), mô tả ALR `log(sand/clay)` và `log(silt/clay)`. [ISRIC Introduction](https://docs.isric.org/globaldata/soilgrids/index.html), đoạn mô tả cải tiến so với 2017, cũng ghi các phần hạt được mô hình như thành phần. Vì vậy không mô tả hệ thống này là ba mô hình hoàn toàn độc lập.

**Phân biệt đó với ba trung vị biên tải về.** Suy luận toán học: tổng các trung vị không nhất thiết bằng trung vị của tổng. Ví dụ tự tạo ba mẫu thành phần (%) `(80,10,10)`, `(10,80,10)`, `(10,10,80)` đều khép tổng 100, nhưng ba trung vị đều bằng 10, tổng bằng 30. Ví dụ này minh họa toán học, không phải dữ liệu SoilGrids. Nguồn trên không bảo đảm mọi bộ ba raster Q0.5 đã tải về khép tổng đúng 1000 g/kg; cần đo sai lệch thực tế, kiểm tra lớp/phiên bản/NoData và quy trình tải trước khi giải thích.

Khuyến nghị xử lý: giữ nguyên ba giá trị gốc; xuất `texture_sum_gkg` và `texture_closure_error_gkg = clay+sand+silt-1000`; không tự động biến bộ ba lệch tổng thành “số đo đúng”. Nếu cần tam giác texture, có thể tạo thêm `100*x/sum` sau khi loại NoData và tổng không dương, ghi rõ đây là biến đổi khép tổng dùng cho phân loại, lưu cả trước/sau và kiểm tra độ nhạy. Khép tổng không sửa được sai số dự báo từng thành phần.

## 2. Sáu biến đều có vai trò; không có sáu chiều rủi ro độc lập

Nguồn cơ chế thủy lực: [Saxton & Rawls (2006)](https://acsess.onlinelibrary.wiley.com/doi/abs/10.2136/sssaj2005.0117), **Abstract**: đặc trưng giữ nước và dẫn nước được ước tính từ texture, hữu cơ và cấu trúc, có xét ảnh hưởng mật độ và sỏi. Đây là nghiên cứu hàm chuyển đổi thổ nhưỡng; không đưa ra điểm trượt lở. Nguồn quá trình trượt: [Iverson (2000), USGS publication record](https://pubs.usgs.gov/publication/70022499), **Abstract**: đáp ứng áp lực nước phụ thuộc độ sâu và thang thời gian khuếch tán thủy lực. Các diễn giải trong bảng là giả thuyết cơ chế cần kiểm chứng ở địa phương, không phải hệ số mà hai nguồn đã hiệu chỉnh cho khu vực này.

| Biến | Vai trò cần đưa vào dự thảo | Vì sao chưa gán chiều đơn điệu hoặc ngưỡng 1–5 |
|---|---|---|
| clay | Nhánh hạt mịn trong texture; liên hệ giữ nước và đáp ứng thấm | Phụ thuộc khoáng sét, cấu trúc, bão hòa, thoát nước; % sét không đo trực tiếp sức chống cắt |
| sand | Nhánh hạt thô trong texture; tham gia ước tính đường giữ nước/dẫn nước | Thoát nước và truyền xung thấm cùng có thể quan trọng; không suy ra “cát cao = an toàn” |
| silt | Phần hạt còn lại giúp phân biệt hỗn hợp đất có cùng % sét | Tăng silt bắt buộc thay đổi phần hạt khác; thiếu cấu trúc và trạng thái nước |
| soc | Biến liên quan trạng thái hữu cơ, cấu trúc và giữ nước | SOC không phải lực gia cường rễ; ảnh hưởng cơ học phụ thuộc loại đất và trạng thái ứng suất |
| bdod | Dung trọng khô phần đất mịn; thông tin về trạng thái độ chặt | Không phải dung trọng bão hòa toàn khối dùng trực tiếp trong ổn định sườn; độ chặt cũng ảnh hưởng cường độ và nước |
| cfvo | Tỷ lệ thể tích mảnh thô; cấu trúc bộ khung và không gian nước | Tác động phụ thuộc tiếp xúc hạt, độ lớn/hình dạng, phần đất mịn, ứng suất và mặt tiếp xúc đá nền |

Hai kết quả thực nghiệm giới hạn suy diễn:

- [Chakraborty và cộng sự (2014)](https://acsess.onlinelibrary.wiley.com/doi/full/10.2136/sssaj2014.01.0007), **Results and Discussion**, đoạn *Effect of Soil Organic Carbon on Aggregate Strength and Stability*, và **Conclusions**: thử nghiệm ba trục trên clay loam/sandy loam cho thấy phản ứng biến dạng với quản lý hữu cơ; một nhóm đất không thể hiện tác động SOC lên độ bền kết tập. Suy luận: không thay sức chống cắt sườn dốc bằng ngưỡng SOC hoặc chỉ số chống xói mòn.
- [Yang và cộng sự (2021)](https://cge.nhri.cn/en/article/doi/10.11779/CJGE202108009), **Abstract**, DOI `10.11779/CJGE202108009`: thử cắt hỗn hợp đất–đá/đá nền cho sức chống cắt tăng rồi giảm theo tỷ lệ đá. Đây là mặt tiếp xúc và vật liệu cụ thể; không chuyển tỷ lệ đá thử nghiệm thành ngưỡng `cfvo` SoilGrids. Nó bác bỏ sự cần thiết của một quan hệ tuyến tính duy nhất cho mọi trường hợp.

**Đề xuất mô hình hóa, không phải kết luận nguồn:** gom clay–sand–silt thành một khối texture hoặc dùng hai tọa độ thành phần; vẫn giữ cả ba lớp trong dữ liệu và kiểm tra chất lượng. Dành một ngân sách trọng số tổng cho khối đất rồi phân chia cho texture, SOC, BDOD, CFVO. Nếu dùng hàm chuyển đổi để tạo thông số thủy lực từ sáu đầu vào, tránh cộng lại cả sáu điểm thô và thông số suy ra với đầy đủ trọng số: như vậy cùng một cơ chế nước có thể được tính nhiều lần. Kiểm tra tương quan, độ nhạy bỏ từng khối và hiệu quả trên dữ liệu kiểm định theo không gian trước khi chốt.

Độ sâu 15–30 cm không cho biết mặt trượt nằm ở đâu. Khuyến nghị: mô tả đây là lớp đất nông đại diện; nếu cần mô hình cơ học, phải bổ sung chiều dày đất, trạng thái nước, lực dính, góc ma sát và dung trọng thích hợp. Không suy lực dính/góc ma sát duy nhất từ raster này.

## 3. GLiM: giải mã theo vị trí, không theo tên gợi nhớ

Nguồn chính: [Hartmann & Moosdorf (2012)](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2012GC004370), **Appendix A, §A4, Table A2**. Giữ nhãn gốc ngắn dưới đây để tránh dịch sai. Cấu trúc là `xx|yy|zz`; `__` nghĩa không có thông tin bổ sung.

| Vị trí | Từ điển cần dùng |
|---|---|
| xx | `sm`: mixed sedimentary; `ss`: siliciclastic sedimentary; `sc`: carbonate sedimentary; `su`: unconsolidated sediments; `pa`: acid plutonic; `vb`: basic volcanic; `pb`: basic plutonic; `mt`: metamorphics |
| yy | `mx`: mixed/unknown grain size; `ss`: coarse grained; `sh`: fine grained; `pu`: (pure) carbonate; `py`: pyroclastics mentioned |
| zz | `cl`: fossil plant organic material/coal; `bs`: black shale; `mt`: metamorphic influence; `vr`: subordinate volcanics |

Đối chiếu chi tiết: **A4.2.2** (cỡ hạt), **A4.2.4** (`pu`, `py`), **A4.3.1** (`bs`, `cl`), **A4.3.3** (`mt`), **A4.3.4** (`vr`). `cl` không phải clay; `mt` cuối không đồng nghĩa lớp metamorphics chính. Thuộc tính bổ sung vắng không chứng minh vật liệu đó vắng.

Bảng đầu vào 20 ID, tách theo cấu trúc vừa xác nhận; ID là mã phân loại nội bộ, không phải bậc nguy hiểm:

| ID | Chuỗi đầu vào | xx | yy | zz |
|---|---|---|---|---|
| 1 | smmxcl | sm | mx | cl |
| 2 | sssscl | ss | ss | cl |
| 3 | ssmxbs | ss | mx | bs |
| 4 | smmxmt | sm | mx | mt |
| 5 | smmx__ | sm | mx | __ |
| 6 | scpu__ | sc | pu | __ |
| 7 | scmxmt | sc | mx | mt |
| 8 | pa____ | pa | __ | __ |
| 9 | smmxvr | sm | mx | vr |
| 10 | vb____ | vb | __ | __ |
| 11 | pb____ | pb | __ | __ |
| 12 | scmx__ | sc | mx | __ |
| 13 | mt____ | mt | __ | __ |
| 14 | sumxcl | su | mx | cl |
| 15 | scsh__ | sc | sh | __ |
| 16 | smsh__ | sm | sh | __ |
| 17 | ssmxcl | ss | mx | cl |
| 18 | sspyvr | ss | py | vr |
| 19 | scpuvr | sc | pu | vr |
| 20 | ssmx__ | ss | mx | __ |

**Quyết định dự thảo:** có thể dùng 20 lớp làm biến định danh, hoặc phân nhóm cơ chế có tài liệu địa chất địa phương hỗ trợ. Chưa xếp ID 1–20 hoặc xx/yy/zz theo một thứ tự nguy hiểm. Muốn gán điểm cần kiểm kê trượt, diện tích phơi lộ từng lớp, mức phong hóa, cấu trúc nứt nẻ/phân lớp, phương–góc cắm so với sườn và kiểm định phân bố mẫu. Không gán `cl` thành đất sét cao, `pa` thành đá chắc an toàn, `mt` thành nguy hiểm cao chỉ từ tên mã.

## 4. ESA WorldCover 2021: bảy lớp quan sát, không phải bảy mức rủi ro

Nguồn chính thức: [ESA WorldCover Product User Manual v2.0](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf), **§3.3.1, Table 3, trang in 15**. Bảy mã yêu cầu:

| Mã | Nhãn gốc | Nhãn Việt ngắn |
|---|---|---|
| 10 | Tree cover | Che phủ cây gỗ |
| 30 | Grassland | Thảm cỏ |
| 40 | Cropland | Đất cây trồng hằng năm |
| 50 | Built-up | Xây dựng |
| 60 | Bare / sparse vegetation | Trống/ít thực vật |
| 80 | Permanent water bodies | Mặt nước thường xuyên |
| 90 | Herbaceous wetland | Đất ngập nước cây thân thảo |

Lớp 10 bao gồm đồn điền và cây trồng gỗ; lớp 60 gồm cả đất, cát và đá lộ. Không thể coi chúng lần lượt đồng nhất với rừng tự nhiên khỏe mạnh và đất rời dễ trượt. Nhãn lớp mô tả che phủ, không đo sức rễ hay cường độ đất. WorldCover đầy đủ có 11 lớp; bảy mã ở đây là tập con đầu vào, không phải toàn bộ bảng chú giải.

Nguồn thực địa về vai trò rễ: [Roering và cộng sự (2003), USGS publication record](https://pubs.usgs.gov/publication/70025712), **Abstract**, DOI `10.1139/t02-113`: khảo sát 32 vết trượt nông tại Oregon cho thấy vị trí trượt có liên quan phân bố và đặc điểm cây, khu vực lực rễ thấp. Suy luận cho dự thảo: cây gỗ là chỉ báo thô của gia cường rễ, không phải bảo đảm ổn định từng pixel, không đủ để suy “Tree cover = 1”.

Các quyết định cần ghi rõ là giả định dự án, chưa phải kết luận ESA:

- 10/30/40: kiểm tra loại cây, chiều sâu rễ, mùa vụ, quản lý, tưới tiêu, mất rừng và loại trượt trước khi gán thứ tự. Bản đồ che phủ của năm 2021 không ghi hết lịch sử tác động.
- 50: chỉ báo có công trình; cần thêm taluy đào/đắp, thoát nước, rò rỉ và quy mô công trình. Không mặc định mọi khu xây dựng có cùng tải trọng hay cùng khả năng trượt. Nhà/công trình còn là đối tượng phơi lộ; tránh vô tình trộn thiệt hại vào độ nhạy cảm.
- 60: tách nếu có thể đất trống, bãi khai thác và đá lộ; xác định đang mô hình trượt đất nông hay đá rơi. Không tự coi 60 là cực đại chung.
- 80: nếu mô hình chỉ dự đoán nơi phát sinh trượt trên đất liền, có thể đặt **ngoài miền mô hình** với lý do được công bố; không cho điểm thấp để kéo trung bình xuống. Điểm bờ sông/hồ và đường lan truyền cần xử lý riêng theo mục tiêu.
- 90: giữ là lớp riêng; cần hiểu hình thái và trạng thái nước địa phương, chưa suy bằng “ngập = dễ trượt” hoặc “đồng bằng = an toàn”.

## 5. Những gì có thể bàn giao ngay và những gì còn thiếu

**Có thể chốt:** bảng quy đổi sáu biến; Q0.5/15–30 cm; QC tổng texture; chú giải GLiM theo vị trí; chú giải WorldCover; cờ NoData/ngoài miền; nhóm cơ chế và danh sách giả định.

**Chưa thể coi đã được nguồn chứng minh:** ngưỡng 1–5 của từng biến, thứ tự nguy hiểm 20 đá, thứ tự bảy che phủ, trọng số AHP/WLC, hệ số cơ học hoặc xác suất trượt. Nếu cần bản minh họa chưa hiệu chỉnh, đặt tên “kịch bản chấm điểm chuyên gia”, công khai bảng và chạy nhiều phương án để thể hiện vùng kết quả không ổn định.

Khuyến nghị kiểm định: kiểm kê trượt có thời gian và loại quá trình; chọn miền đối chứng và kiểm tra thiếu mẫu; tách kiểm định theo không gian; so sánh có/không từng nhóm biến; xem độ nhạy với khép tổng texture, trọng số và gộp lớp; kiểm tra ảnh hưởng của độ phân giải và sai vị trí lớp phân loại. Đây là đề xuất quy trình nghiên cứu, không phải chứng nhận độ chính xác cho dữ liệu hiện tại.

### Các giới hạn tra cứu

Các nội dung GLiM, ISRIC và WorldCover được đọc từ nguồn sở hữu dữ liệu. Cơ chế SOC/CFVO dùng bài nghiên cứu thực nghiệm gốc, có điều kiện vật liệu cụ thể; không ngoại suy các ngưỡng thí nghiệm sang SoilGrids. Bản ghi USGS cung cấp tóm tắt gốc cho Iverson/Roering; chưa dùng toàn văn của hai bài đó để khẳng định các công thức hoặc bảng số ngoài phần tóm tắt. Không có kiểm kê trượt địa phương được phân tích trong ghi chú này.
