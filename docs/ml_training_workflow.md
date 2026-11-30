# Workflow xây dựng dữ liệu và huấn luyện mô hình sạt lở

**Mục tiêu:** từ dữ liệu sạt lở và GIS hiện có, xây dựng và đánh giá mô hình nhạy cảm sạt lở theo vị trí cho Lai Châu, Điện Biên, Sơn La, Yên Bái theo bộ ranh giới đã nhận.

**Phạm vi phiên bản đầu:** dữ liệu dạng bảng, chưa có mưa. Mô hình học đặc điểm không gian của các địa điểm đã ghi nhận sạt lở so với mẫu đối chứng; chưa dự báo một địa điểm sẽ sạt trong 24 giờ tới. Điểm 0–1 ban đầu là đầu ra mô hình, chưa phải xác suất sạt lở thực tế được kiểm chứng.

**Kiến trúc đề xuất:** QGIS chuẩn bị lớp GIS; pipeline offline làm dữ liệu và huấn luyện; backend nạp model cùng bộ tiền xử lý để suy luận. Dùng MLP nhỏ làm ứng viên, so sánh với Logistic Regression, Random Forest và Gradient Boosting. Không cần BERT cho hàng dữ liệu số/danh mục.

**Trạng thái tài liệu:** workflow đã được người dùng thống nhất ngày 30/11/2026. Đã có [code và hướng dẫn pipeline](../research/PIPELINE.md): trích GIS, chia vùng, đối chứng, train, evaluation và suy luận; kiểm thử bằng dữ liệu mô phỏng và đối chiếu GIS thật. Chưa training nghiên cứu thật vì inventory chưa có tọa độ đã xác minh. Một số sản phẩm bên dưới vẫn là mục tiêu đầy đủ; hướng dẫn research ghi rõ bản đầu chưa có geocoding tự động, cross-validation hoặc vùng đệm tách các tập. Nghiên cứu gần đây và giới hạn đọc nguồn được ghi tại [ghi chú bài báo](research/2026-11-30-recent-landslide-ml.md).

## 1. Đọc nhanh luồng công việc

```mermaid
flowchart TD
    A["374 mô tả địa điểm và nguồn bổ sung"] --> B["Làm sạch, định vị và kiểm tra nhãn 1"]
    B --> C["Chốt đơn vị mẫu và các nhóm không gian/sự kiện"]
    C --> D["Giữ riêng khu vực test; tạo mẫu đối chứng trong từng tập"]
    E["12 raster GIS và ranh giới hiện có"] --> F["Trích thuộc tính tại tọa độ"]
    D --> F
    F --> G["Bảng dữ liệu, nhãn và mã tập cố định"]
    G --> H["Fit tiền xử lý trên train; huấn luyện các model"]
    H --> I["Validation: chọn model, tham số và ngưỡng"]
    I --> J["Khóa phương án; đánh giá test độc lập"]
    J --> K["Đóng gói model, tiền xử lý và báo cáo cho backend"]
```

| Bước | Việc làm | Sản phẩm cần có |
|---|---|---|
| 1 | Thu thập và chuẩn hóa thông tin sạt lở | Inventory có nguồn và loại sự kiện |
| 2 | Xác định vị trí và độ chính xác | Tọa độ/vùng vị trí, sai số, trạng thái đủ dùng |
| 3 | Chia nhóm, giữ test độc lập, lấy mẫu đối chứng | Danh sách mẫu và quy tắc train/valid/test |
| 4 | Đọc các lớp GIS tại vị trí mẫu | Bảng feature có đơn vị, NoData và phiên bản |
| 5 | Tạo pipeline tiền xử lý | Bộ biến đổi chỉ học từ train |
| 6 | Huấn luyện và so sánh model | Các model ứng viên và kết quả validation |
| 7 | Đánh giá phương án đã chốt | Kết quả test và giới hạn áp dụng |
| 8 | Đóng gói và thử suy luận | Model, preprocessing, schema và model card |

## 2. Dữ liệu xuất phát và cách dùng

Đầu vào inventory chuẩn của nhánh nghiên cứu nằm trong repo; đường dẫn GIS dưới đây vẫn tính từ thư mục môn học, phía trên repo `Landslide-WebGIS`.

- [`research/data/raw/sat-lo-nui-tay-bac-2016-2026.json`](../research/data/raw/sat-lo-nui-tay-bac-2016-2026.json): 374 **địa điểm mô tả**, chưa có tọa độ. JSONL và Markdown đặt cùng thư mục là các biểu diễn của cùng bộ dữ liệu, không cộng thành ba bộ mẫu. Các bản nguồn ngoài repo vẫn giữ nguyên.
- `QGIS/ie402/`: 12 raster trên lưới EPSG:32648, 250 m, 1233 × 1004; có sẵn DEM, Slope, GLiM, WorldCover, sáu biến SoilGrids và hai khoảng cách `_corrected`.
- GLiM vector tra 20 mã đá; hai vector ranh giới dùng xác định vùng, huyện/tỉnh và nhóm kiểm tra. Chúng không trở thành ba feature nguy cơ bổ sung.
- Giữ project `QGIS/tesst2.qgz` hiện tại; training không yêu cầu mở QGIS mỗi lần chạy.
- TIFF mưa một thời điểm hiện có không đưa vào bộ feature phiên bản này.

**Không cần chuyển các raster thành điểm Rubric trước khi học ML.** Giữ giá trị liên tục và mã danh mục đúng nghĩa. Rubric cũ có thể làm phương án đối chiếu sau, không dùng nó tạo nhãn 0–1 để rồi tuyên bố model đã học được sạt lở thực tế.

## 3. Bước 1 — Thu thập và làm sạch inventory

Mục tiêu là mỗi bản ghi có thể truy ngược về bằng chứng, không chỉ có một tọa độ.

- [ ] Giữ nguyên dữ liệu nguồn; tạo bản inventory làm việc riêng và cấp `record_id` ổn định.
- [ ] Chuẩn hóa tỉnh/huyện/xã theo thời điểm nguồn; lưu cả tên gốc. Giữ `source_url`, ngày bài đăng và khoảng thời gian xảy ra sự kiện riêng nhau.
- [ ] Tách nhiều sự kiện ở cùng địa điểm khi nguồn đủ rõ; đồng thời nối các bài báo cùng một sự kiện để tránh đếm trùng.
- [ ] Ghi `process_type` và vị trí mô tả là nơi khởi phát, vùng đất đá đổ tới hay chưa rõ. Lũ quét hoặc xói bờ đơn thuần không tự nhận cùng nhãn với trượt sườn dốc.
- [ ] Rà soát thiên lệch nguồn: nhiều tin trên đường giao thông hoặc nơi có thiệt hại không có nghĩa toàn vùng được khảo sát đồng đều.

**Sẽ tạo:** `inventory.csv`. Trường chính: `record_id`, `site_id`, `event_id`, `process_type`, `event_time_start/end`, `province`, `location_text`, `source_url`, `source_date`.

**Đạt khi:** số 374 đã được đối chiếu thành số bản ghi, địa điểm, sự kiện và ô raster thực sự khác nhau; không tuyên bố có 374 mẫu độc lập ngay từ đầu.

## 4. Bước 2 — Định vị và đánh giá độ chính xác

- [ ] Tra nguồn, bản đồ, ảnh và lý trình đường để xác định điểm/vùng có bằng chứng. Ghi `longitude`, `latitude`, CRS, phương pháp định vị và `location_uncertainty_m` nếu ước lượng được.
- [ ] Phân biệt `point_supported` (đủ căn cứ cho một vị trí), `approximate` (có vùng sai số), `area_only` (chỉ biết xã/huyện/đoạn dài), `unresolved`. Đây là trạng thái bằng chứng, không phải điểm xác suất.
- [ ] Kiểm tra tọa độ nằm trong ranh giới đúng, có giá trị GIS và có phù hợp vị trí khởi phát sạt lở không.
- [ ] Với vị trí gần đúng, đọc thêm các ô trong vùng sai số. Nếu độ dốc, mã đá hoặc lớp phủ thay đổi nhiều, không coi giá trị tại một điểm đại diện là chắc chắn.
- [ ] Các bản ghi chỉ biết cấp xã/huyện giữ để tham khảo/định vị tiếp; không lấy tâm xã làm điểm dương chính xác trên lưới 250 m.

**Sẽ tạo:** `inventory_geocoded.gpkg`, `geocoding_review.csv`, cờ `eligible_for_primary_model` và lý do. Không áp dụng một bán kính sai số cố định cho mọi nguồn; tiêu chí đủ dùng phải dựa trên sai số và biến thiên raster tại chỗ.

**Đạt khi:** mọi điểm đủ dùng có nguồn và căn cứ vị trí; mọi điểm chưa đủ được giữ rõ trạng thái. Sai số vị trí có thể làm sai cả quan hệ học được lẫn kết quả kiểm định. [Steger et al., 2016](https://nhess.copernicus.org/articles/16/2729/2016/).

## 5. Bước 3 — Chốt mẫu, chia tập và tạo nhãn 0

### 5.1. Đơn vị mẫu và ý nghĩa nhãn

- Mẫu nền là một ô 250 m. Một ô có nhiều bản ghi dương không tạo nhiều hàng feature giống nhau để chia sang nhiều tập; giữ số sự kiện trong metadata.
- `label=1`: ô có sạt lở phù hợp loại quá trình, được xác minh đủ dùng.
- `label=0`: ô đối chứng được chọn theo quy trình, **chưa chắc là vị trí đã xác nhận không bao giờ sạt lở**. Ghi thêm `label_source=verified_control` hoặc `pseudo_absence` theo bằng chứng.
- “Chưa có tin báo” không tự thành nhãn âm thật. Giữ riêng `background_unlabeled` và không đánh giá chúng như một inventory đầy đủ.

### 5.2. Chia tập theo khu vực trước khi chọn model

- [ ] Tạo `cell_id`, `site_group`, `event_group` và `spatial_block_id` từ tọa độ chiếu theo mét. Không chia ngẫu nhiên từng bài báo/hàng dữ liệu.
- [ ] Khóa một vùng/tập block làm **test cuối**. Phần còn lại là **development**, dùng train/valid hoặc cross-validation theo nhóm để chọn phương án.
- [ ] Các ô trùng, cùng địa điểm và bản ghi cùng sự kiện phải giữ chung nhóm. Kiểm tra các liên kết này có gây nhóm quá lớn khiến không còn đủ mẫu cho từng tập hay không; nếu có, điều chỉnh thiết kế và công bố giới hạn.
- [ ] Chọn block và khoảng cách tách biệt dựa trên cụm sự kiện, sai số vị trí và tự tương quan không gian của dữ liệu development. Thử phương án chia trong development; không chọn bằng điểm test cuối.
- [ ] Báo cáo số mẫu dương/âm, tỉnh/huyện, block, khoảng cách gần nhất giữa các tập và phần dữ liệu bị loại vì vùng đệm. Không ép tỷ lệ 70/15/15 nếu các nhóm không cho phép.

**Train** để học tham số. **Valid** để chọn kiến trúc, tham số, điểm dừng và ngưỡng phân loại. **Test** chỉ đánh giá phương án đã khóa, không điều chỉnh tiếp để làm đẹp kết quả. Block 3 km hoặc lưới chia 25×25 theo hai trục trong các bài báo là lựa chọn của vùng khác, không phải tiêu chuẩn áp dụng nguyên xi; 25×25 là số khoảng chia, không phải cạnh block 25 km.

### 5.3. Tạo mẫu đối chứng trong từng vùng đã chia

- [ ] Chốt cùng một phạm vi dự đoán cho cả mẫu dương và âm: trong AOI, có dữ liệu GIS cần thiết; quyết định xử lý mặt nước theo mục tiêu và áp dụng nhất quán.
- [ ] Loại ô đã biết sạt lở và vùng bất định vị trí tương ứng khỏi ứng viên âm; không sao chép một buffer 120/500 m từ bài báo mà chưa giải thích.
- [ ] Lấy đối chứng có cả địa hình dễ và khó: đồng bằng, đồi dốc, các loại đá/đất/lớp phủ khác nhau. Không chỉ chọn đồng bằng hoặc chỉ chọn vùng Rubric hiện có cho là an toàn.
- [ ] Dùng cùng quy tắc và seed được lưu để tạo mẫu trong train/valid/test. Nếu có bước chọn mẫu theo mô hình hoặc học phân bố để matching, chỉ fit bước đó bằng train; không dùng nhãn/test-score để dựng mẫu.
- [ ] Cố định một bộ test chính có quy tắc đại diện được công bố. Các bộ chỉ có mẫu dễ, chỉ có sườn dốc hoặc thay tỷ lệ âm/dương là phép thử bổ sung, không đổi test chính sau khi thấy kết quả.

**Sẽ tạo:** `samples.gpkg`, `split_manifest.csv`, `sampling_protocol.json`. Trường mẫu: `sample_id`, `cell_id`, `label`, `label_source`, `group_id`, `spatial_block_id`, `split`, `sampling_seed`.

**Đạt khi:** không trùng ô/nhóm được bảo vệ giữa các tập; không lấy âm chỉ từ đồng bằng; số mẫu độc lập đủ để đánh giá từng tập. Nếu chưa đủ, bổ sung inventory hoặc báo cáo thăm dò, không nhân bản điểm để tăng cỡ mẫu. [Duan et al., 2026](https://www.mdpi.com/2073-445X/15/10/1778).

## 6. Bước 4 — Trích các thông số GIS

Giữ đủ 12 đầu vào để có baseline dùng toàn bộ raster. Sử dụng ranh giới và GLiM vector theo vai trò hỗ trợ. Chưa cần gán điểm 1–5.

| Feature | Dữ liệu gốc trong `QGIS/ie402` | Cách biểu diễn |
|---|---|---|
| `elevation` | `dem_4provinces_utm48_250m.tif` | Số liên tục, mét |
| `slope` | `slope_4provinces_utm48_250m.tif` | Số liên tục, độ |
| `distance_roads` | `distance_roads_250m_corrected.tif` | Số liên tục, mét |
| `distance_rivers` | `distance_rivers_250m_corrected.tif` | Số liên tục, mét |
| `clay`, `sand`, `silt` | Ba tệp SoilGrids cùng tên; clay dùng bản `_v3` | Liên tục; kiểm tra đơn vị và quan hệ thành phần |
| `soc`, `bdod`, `cfvo` | Ba tệp SoilGrids cùng tên | Liên tục; lưu đơn vị/phép đổi chính xác |
| `lithology` | `GLiM_4provinces_utm48_250m.tif` | Danh mục, không coi 20 lớn hơn 1 về mức nguy cơ |
| `landcover` | `worldcover_4provinces_utm48_250m.tif` | Danh mục; mã 0 là NoData, mã 80 là nước |

- [ ] Chuyển tọa độ đầu vào EPSG:4326 sang EPSG:32648, xác định ô từ chính geotransform hiện có. Lưu phiên bản feature và checksum raster để train/BE đọc giống nhau.
- [ ] Đọc NoData trước khi chuyển đơn vị; không biến -9999 hoặc WorldCover 0 thành giá trị học hợp lệ. Quy tắc thiếu dữ liệu phải được lưu và áp dụng thống nhất.
- [ ] Lưu `feature_snapshot_date` và cờ tương thích thời gian. Lớp phủ 2021 hoặc mạng đường về sau có thể đã thay đổi sau vụ sạt lở 2017; không coi đó là bằng chứng dự báo trước sự kiện.
- [ ] Tọa độ, tên tỉnh/huyện, URL, diễn biến báo chí, nhãn, số lần xuất hiện và ID mẫu chỉ là metadata trong baseline; không cho model học từ dấu hiệu trực tiếp của nhãn hoặc ghi nhớ địa điểm.

**Sẽ tạo:** `features.parquet` và `feature_schema.json`. Mỗi hàng là metadata mẫu + 12 feature + cờ chất lượng. Ghi rõ thứ tự cột, đơn vị, phép đổi SoilGrids đã được xác nhận và quy tắc trích mẫu. Không đổi đơn vị hai lần.

**Đạt khi:** trích thử một số ô bằng pipeline khớp đọc trực tiếp trong QGIS; nhóm sai số vị trí có đánh giá lân cận; không có giá trị NoData lọt vào số hợp lệ.

## 7. Bước 5 — Tiền xử lý chỉ học từ train

- [ ] Dùng giá trị liên tục cho 10 biến số. Median/giá trị điền thiếu và bộ chuẩn hóa cho LR/MLP chỉ fit trên train của từng fold; loại đá và lớp phủ dùng one-hot theo quyết định ở mục 7.1. Embedding là thí nghiệm sau.
- [ ] Không chuẩn hóa toàn bộ data trước khi split. Không dùng FR/target encoding tính từ cả bộ nhãn; nếu thử cách này, phải thực hiện bên trong từng fold train và có cách xử lý lớp hiếm.
- [ ] Giữ đủ sáu thuộc tính đất trong baseline. Việc nhiều biến liên quan nhau không buộc loại hết, nhưng phải thử độ nhạy của khối đất; không tự ép clay+sand+silt về 100% hoặc biến SOC thành sức rễ.
- [ ] Không dùng SMOTE/nhân bản trước khi chia tập. Khởi đầu không cần dữ liệu tổng hợp; nếu thử cân bằng lớp, chỉ thực hiện trong train và không sinh mã đá/lớp phủ dạng số thập phân vô nghĩa.

**Sẽ tạo:** pipeline tiền xử lý gắn với model. Bản ghi thiếu dữ liệu phải được giữ trạng thái; ngoài AOI hoặc thiếu đến mức ngoài quy tắc đã học thì BE trả không đủ dữ liệu thay vì điểm 0.

### 7.1. Quyết định biểu diễn loại đá và lớp phủ: one-hot

**Phiên bản đầu dùng one-hot, không dùng mã số như đại lượng liên tục và không cần BERT.** Mỗi loại có một cột riêng: 1 nếu mẫu thuộc loại đó, 0 nếu không. Model học ảnh hưởng của các cột qua dữ liệu; không gán trước điểm nguy cơ cho từng mã.

Ví dụ rút gọn chỉ xét ba loại lớp phủ:

| Lớp phủ | Cây gỗ | Đất canh tác | Xây dựng |
|---|---|---|---|
| Cây gỗ | 1 | 0 | 0 |
| Đất canh tác | 0 | 1 | 0 |
| Xây dựng | 0 | 0 | 1 |

Với dữ liệu hiện có, giữ đủ danh mục và không bỏ cột tham chiếu:

```text
10 giá trị số đã xử lý
+ 20 cột lithology (litho_id 1–20)
+  7 cột landcover (10, 30, 40, 50, 60, 80, 90)
= 37 thành phần đầu vào
```

Con số 37 chưa tính cờ thiếu dữ liệu hoặc các feature bổ sung nếu được thiết kế sau. Danh sách mã có thể chốt từ bảng tra GIS đã biết, không dùng nhãn sạt lở; các thống kê điền thiếu/scale và tham số model vẫn chỉ học từ train.

- [ ] Lưu danh mục mã, thứ tự 37 cột và các mã thực sự đã xuất hiện trong train vào `feature_schema.json`/metadata model. Train, valid, test và BE dùng đúng cùng bộ biến đổi.
- [ ] Mã hợp lệ trong GIS nhưng không xuất hiện trong train phải được đánh dấu `unsupported_category`; có một cột dành sẵn không có nghĩa model đã học được ảnh hưởng của lớp đó. Bản đầu không trả kết luận nhạy cảm thông thường cho mẫu này; báo cáo cả độ phủ suy luận và số mẫu test chưa được hỗ trợ.
- [ ] Mã lạ ngoài từ điển hoặc NoData được xử lý riêng, không tự gán thành một loại đã biết hay mức nguy cơ thấp. Không âm thầm biến thành vector toàn 0 rồi coi như mẫu bình thường.
- [ ] Chỉ thử embedding danh mục sau khi có baseline one-hot; so trên cùng giao thức validation và quy tắc test độc lập, không mặc định embedding sẽ tốt hơn.

Tham khảo cách biểu diễn và khai báo danh mục: [OneHotEncoder, tài liệu scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.OneHotEncoder.html). Chính sách đánh dấu/không suy luận lớp chưa được học là lựa chọn của dự án, không phải hành vi mặc định của thư viện.

## 8. Bước 6 — Huấn luyện các model ứng viên

Mỗi model dùng cùng mẫu, cùng cách chia và cùng bộ test cố định.

| Model | Mục đích |
|---|---|
| Dummy baseline | Biết kết quả khi chỉ đoán theo tỷ lệ lớp, tránh so với mốc không rõ |
| Logistic Regression | Mốc đơn giản, có regularization, giúp kiểm tra pipeline |
| Random Forest | Mốc mô hình cây cho quan hệ phi tuyến |
| Gradient Boosting | Đối chứng bổ sung; chọn một triển khai khi dựng môi trường |
| MLP nhỏ | Ứng viên mạng neural theo ý tưởng của nhóm |

Đề xuất khởi đầu MLP: vector 37 thành phần theo mục 7.1 → hai lớp ẩn 32 và 16 neuron → đầu ra nhị phân; regularization và early stopping dùng validation trong development. Đây là cấu hình thử của dự án, không phải kiến trúc tối ưu đã được chứng minh. Nếu cần embedding danh mục, đó là thí nghiệm sau trên cùng giao thức đánh giá.

- [ ] Huấn luyện baseline trước, rồi tuning trong development với cùng ngân sách thử hợp lý cho các ứng viên.
- [ ] Lưu tham số, seed, split/dataset version, learning curve và kết quả từng fold. Không chọn model theo accuracy train hoặc theo độ phức tạp.
- [ ] Đăng ký trước tiêu chí chọn model: PR-AUC validation là chỉ số chính với tỷ lệ mẫu âm/dương cố định; kèm ROC-AUC, recall/precision và hiệu quả theo khu vực. Các chỉ số có thể đổi khi đổi tỷ lệ lấy mẫu.
- [ ] Chọn ngưỡng phân loại từ validation theo mức bỏ sót/báo nhầm mà nhóm muốn đánh đổi; nếu chưa có yêu cầu nghiệp vụ, báo cáo đường cong theo ngưỡng, không tuyên bố 0,5 là tối ưu.
- [ ] Sau khi chốt, có thể fit lại trên toàn development bằng cấu hình/điểm dừng đã xác định; không dùng test để early stopping, calibration hoặc chọn epoch.

**Sẽ tạo:** model ứng viên, cấu hình chạy và `validation_metrics.csv`. Không cần GPU, BERT hoặc Transformer trong baseline đầu; nếu thử FT-Transformer thì giữ làm đối chứng sau, không bỏ qua model đơn giản. [Gorishniy et al., NeurIPS 2021](https://proceedings.neurips.cc/paper_files/paper/2021/hash/9d86d83f925f2149e9edb0ac3b49229c-Abstract.html).

## 9. Bước 7 — Test cuối và đánh giá độ ổn định

- [ ] Đánh giá một lần theo phương án đã khóa; ghi confusion matrix, precision, recall, F1, ROC-AUC, PR-AUC, số mẫu và tỷ lệ nhãn của test. Precision/FPR chỉ phản ánh nhãn mẫu đối chứng nếu âm vẫn là giả định.
- [ ] Báo cáo theo tỉnh/block/nguồn và khoảng cách tới đường để thấy khả năng chuyển vùng và thiên lệch báo chí. Tính khoảng bất định bằng lấy lại mẫu theo nhóm độc lập nếu đủ nhóm, không coi mọi điểm kề nhau là độc lập.
- [ ] Thử dịch vị trí trong vùng sai số đã ghi; so các bộ lấy mẫu đối chứng và các mô hình/seed theo giao thức định trước. Điểm ổn định không tự chứng minh điểm đúng.
- [ ] Giải thích bằng permutation importance trên validation/holdout phù hợp và ví dụ dự đoán; nếu dùng SHAP, diễn giải là đóng góp trong model, không phải quan hệ nhân quả. Các biến đất tương quan có thể chia sẻ mức quan trọng.
- [ ] Báo cáo khu vực ngoài miền dữ liệu huấn luyện và giới hạn ảnh hưởng thời điểm lớp phủ/đường. Không chọn lọc chỉ trình bày vùng làm tốt.

**Sẽ tạo:** `test_report.md`, bảng metric, bản đồ lỗi/độ ổn định, `model_card.md`. Không đặt trước mục tiêu “AUC phải >0,9”. Điểm sigmoid hoặc kết quả calibration trên tập âm/dương tự lấy chưa xác nhận xác suất sạt lở ngoài thực tế.

Nếu không vượt baseline hoặc kết quả chuyển vùng kém, giữ nguyên báo cáo test và quay lại một phiên bản thử nghiệm mới. Không sửa model tiếp trên cùng test rồi vẫn gọi đó là test độc lập; phải công bố tập đó đã tham gia phát triển hoặc có đánh giá ngoài mới.

## 10. Bước 8 — Đóng gói để BE sử dụng

Sẽ bàn giao một bundle theo phiên bản, gồm model (`.joblib` hoặc `.pt`), bộ tiền xử lý, `feature_schema.json`, `inference_config.json`, ngưỡng được chọn, checksum dữ liệu và model card.

Luồng suy luận: tọa độ → đổi CRS → đọc 12 raster → kiểm tra chất lượng → cùng preprocessing như lúc học → model → điểm nhạy cảm/cờ giới hạn. Không yêu cầu QGIS đang mở, không huấn luyện lại mỗi request. Có thể tính trước toàn lưới để hiển thị WebGIS.

Kiểm tra bắt buộc khi triển khai: cùng một tọa độ cho feature và điểm giống pipeline offline; danh mục chưa gặp/NoData/ngoài AOI được xử lý đúng; metadata nói rõ `static_susceptibility`, chưa có mưa. Việc làm API và tích hợp là giai đoạn sau workflow training này.

## 11. Các bài gần đây giúp chốt workflow

| Nguồn | Cách làm liên quan | Điều lấy cho dự án |
|---|---|---|
| [Văn Yên, 2024](https://doi.org/10.1016/j.qsa.2024.100181) | RF, GB, SVM; inventory địa phương; mô tả chia train/test | So sánh các baseline; không mặc định kết quả random/không rõ spatial split là khả năng chuyển vùng |
| [Miền Trung Việt Nam, online 17/10/2026](https://doi.org/10.1016/j.nhres.2026.10.005) | LR, RF, XGB; outer spatial blocks; một số bước/đếm mẫu cần đọc thận trọng | Giữ split không gian, kiểm tra feature encoding chỉ học train; không chép buffer hoặc số block cố định |
| [Tây Bắc Việt Nam, 28/10/2026](https://doi.org/10.1007/s13762-026-07535-0) | LR/RF/XGB, inventory nhiều thời kỳ, spatial block CV và giải thích model | Đánh giá chuyển vùng, tương thích thời gian; phần mưa/NDVI nhiều năm của bài chưa đưa vào baseline này |
| [Duan et al., 23/09/2026](https://doi.org/10.3390/land15101778) | So các cách tạo mẫu âm dễ/khó, đánh giá theo kịch bản | Không chỉ lấy nhãn 0 ở đồng bằng. Bài có nhánh thủy văn động nên không sao chép nguyên kiến trúc |

Chi tiết, số liệu kiểm chứng và hạn chế nằm trong [ghi chú nghiên cứu](research/2026-11-30-recent-landslide-ml.md). Các lựa chọn workflow ở trên là đề xuất tổng hợp cho bộ dữ liệu này, không phải yêu cầu nguyên văn của một bài báo.

## 12. Điều kiện bắt đầu và bước đầu tiên

**Đã có:** raster GIS, ranh giới, project và danh sách địa điểm để làm đầu vào. **Còn phải xây dựng:** inventory có vị trí đủ chất lượng, mẫu đối chứng và split độc lập. Chưa biết số mẫu sau làm sạch nên chưa chốt số fold, kích thước block hoặc tỷ lệ cuối.

Khi triển khai, bắt đầu bằng **inventory và thí điểm định vị một nhóm địa điểm có nguồn rõ**, rồi trích thử GIS để kiểm tra sai số. Sau khi xác định số ô dương độc lập đủ dùng, mới khóa phương án chia và tạo dataset training đầy đủ.

Đây là nhánh phương pháp mới thay phần chấm điểm thủ công bằng học có giám sát. Khi nhánh được triển khai chính thức, cần đồng bộ README, phương pháp GIS và hợp đồng bàn giao với BE; tài liệu Rubric cũ giữ làm lịch sử/đối chứng, không tự coi điểm thử nghiệm là ground truth.
