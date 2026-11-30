# Kế hoạch thực hiện bàn giao Rubric sạt lở đất

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Với phạm vi hiện tại, đề xuất thực hiện tuần tự bằng `superpowers:executing-plans`; tài liệu này mới là kế hoạch, chưa triển khai Rubric.

**Goal:** Bàn giao Rubric có căn cứ, bảng Excel, trọng số được giải thích và các raster điểm 250 m đủ điều kiện cho nhóm thực hiện Weighted Overlay.

**Architecture:** Giữ dữ liệu gốc trong `QGIS/ie402`, lấy DEM hiện có làm lưới tham chiếu. Kiểm tra chất lượng và vùng dữ liệu hợp lệ trước, sau đó nghiên cứu cơ sở khoa học, chọn yếu tố, thống nhất bảng phân lớp/điểm/trọng số rồi mới Reclassify. Bảng quy tắc dùng chung cho tài liệu, Excel và quy trình QGIS để tránh lệch phiên bản.

**Tech Stack:** QGIS, GDAL/OGR, GeoTIFF, GeoPackage, Excel, DOCX/PDF; Python/PyQGIS chỉ dùng khi giúp tái lập và kiểm tra hàng loạt.

**Spec:** `Landslide-WebGIS/docs/# TÀI LIỆU BÀN GIAO CÔNG VIỆC.txt`; đối chiếu `docs/integration_contract.md`, `data/manifest.csv`, `docs/data_sources.md`.

**Ngày khảo sát:** 30/11/2026. Ước lượng cho một người phụ trách GIS/Rubric, chưa tính thời gian chờ nhóm/chuyên gia phản hồi. Các đường dẫn bên dưới tương đối từ thư mục môn học, trừ những đường dẫn ghi rõ từ repo.

**Cập nhật phạm vi theo yêu cầu mới:** sử dụng toàn bộ loại dữ liệu hiện có. Đã hoàn thành bản phân tích và Rubric nháp trong `outputs/20261130-landslide-rubric`, cùng hai ghi chú nguồn trong `docs/research` và nội dung `docs/rubric_and_weights.md`. Mọi dữ liệu được phân vai; sáu biến đất đều giữ, ba thành phần texture dùng cùng khối để tránh tính lặp. Các đoạn dưới nói về việc chọn/loại ứng viên được hiểu là đánh giá vai trò và cách gộp, không mặc định bỏ loại dữ liệu đã bàn giao. Điểm/trọng số cuối và raster điểm chính thức còn là công việc tiếp theo; các checkbox chưa được đánh dấu hoàn thành toàn bộ mốc.

## Global Constraints

- Khu vực nghiên cứu: Lai Châu, Điện Biên, Sơn La, Yên Bái theo địa giới cũ nêu trong bàn giao.
- Phương pháp: Rule-based Rubric kết hợp Weighted Overlay; điểm là nhạy cảm tương đối, không phải xác suất xảy ra sạt lở.
- Raster đầu ra: EPSG:32648; pixel 250 × 250 m; width 1233; height 1004.
- Extent: Xmin 202053.5372; Xmax 510303.5372; Ymin 2275140.8162; Ymax 2526140.8162.
- Giữ nguyên cả sáu hệ số geotransform của DEM tham chiếu, gồm góc trên trái `(202053.5372, 2526140.8162)` và pixel height `-250`.
- Không thay dữ liệu chính thức bằng bản cũ/trung gian; không ghi đè dữ liệu gốc khi xử lý lỗi.
- `litho_id` là mã lớp; không dùng trực tiếp làm điểm. Không mặc định chọn cả sáu biến đất.
- Ngưỡng, điểm và trọng số phải có căn cứ; tổng trọng số bằng 1 hoặc 100%. Thang 1–5 là đề xuất cần thống nhất.
- NoData đầu ra đề xuất thống nhất `-9999`, dùng Int16 cho raster điểm nguyên; phải thống nhất cả vùng hợp lệ, không chỉ mã NoData.
- Nhiệm vụ chính kết thúc ở Rubric và raster điểm. Weighted Overlay, phân cấp LSI, kiểm định mô hình cuối, PostGIS, API, giao diện và cảnh báo mưa là bước tiếp theo.

## Review Focus

1. Dự án QGIS có dữ liệu trên đĩa nhưng liên kết hỏng: mở lại bản dự án bàn giao và kiểm tra đủ lớp được chọn, không chỉ kiểm tra tệp tồn tại — M0, M7.
2. Raster đúng lưới nhưng thiếu pixel trong vùng nghiên cứu: thống kê vùng thiếu theo yếu tố/tỉnh và dùng mask thống nhất — M0, M6.
3. Sai đơn vị SoilGrids hoặc chấm điểm mã GLiM như số liên tục: kiểm tra đơn vị, đối chiếu đủ 20 mã và lưu bảng quy đổi — M0, M2, M4.
4. Giá trị sát ngưỡng, bằng 0 hoặc ngoài bảng bị chấm sai: kiểm tra ngưỡng chính xác và hai giá trị lân cận; mã chưa ánh xạ phải bị phát hiện — M3, M4, M6.
5. Đánh giá quá mức từ 374 mô tả địa điểm: chưa dùng như bộ điểm kiểm định; dữ liệu hiệu chỉnh và kiểm định phải tách biệt khi có đủ chất lượng — M1, M7 và giai đoạn sau.

## 1. Hiện trạng đã kiểm tra trực tiếp

Chi tiết máy đọc được, gồm checksum SHA-256 của đầu vào: [2026-11-30-rubric-input-audit.json](2026-11-30-rubric-input-audit.json). Khảo sát đọc tệp bằng GDAL, giải nén XML của QGZ và đọc thuộc tính vector; chưa nghiệm thu trực quan trong giao diện QGIS.

### 1.1. Dữ liệu đã có

`QGIS/ie402/` có **12 GeoTIFF và 3 vector**, đủ 15 mục đầu vào/tham khảo trong mục 3 của bàn giao. Cả 12 raster thực tế đều đúng CRS, kích thước, extent và geotransform yêu cầu. Chưa cần thu thập lại toàn bộ dữ liệu.

Số pixel thiếu bên dưới được đếm trong mask ranh giới hiện có, raster hóa theo tâm pixel. Mask có **633.743 pixel**, tương đương **39.608,94 km² trên lưới**; đây là quy ước kiểm tra ban đầu, không phải số diện tích hành chính chính thức. Min–max tính trên toàn bộ pixel hợp lệ của từng tệp, trước khi áp mask chung.

| Tệp trong `QGIS/ie402/` | Min–max giá trị đang lưu | NoData | Pixel thiếu trong mask |
|---|---:|---:|---:|
| `dem_4provinces_utm48_250m.tif` | 20,18–3.039,51 | -9999 | 0 |
| `slope_4provinces_utm48_250m.tif` | 0–55,83 | -9999 | 3.718 |
| `GLiM_4provinces_utm48_250m.tif` | 1–20; đủ 20 mã | -9999 | 0 |
| `worldcover_4provinces_utm48_250m.tif` | 7 mã: 10, 30, 40, 50, 60, 80, 90 | **0** | 22 |
| `SoilGrids_clay_15-30cm_utm48_250m_v3.tif` | 175,41–507,96 | -9999 | 10.963 |
| `SoilGrids_sand_15-30cm_utm48_250m.tif` | 173,27–392,28 | -9999 | 10.963 |
| `SoilGrids_silt_15-30cm_utm48_250m.tif` | 176,27–456,86 | -9999 | 10.963 |
| `SoilGrids_soc_15-30cm_utm48_250m.tif` | 64,54–304,81 | -9999 | 10.967 |
| `SoilGrids_bdod_15-30cm_utm48_250m.tif` | 92,89–141,00 | -9999 | 10.967 |
| `SoilGrids_cfvo_15-30cm_utm48_250m.tif` | 8,00–297,03 | -9999 | 10.963 |
| `distance_roads_250m_corrected.tif` | 5,93–14.636,77 | -9999 | 0 |
| `distance_rivers_250m_corrected.tif` | 23,39–18.734,19 | -9999 | 0 |

Các con số này là thống kê dữ liệu, **không phải ngưỡng Rubric**.

### 1.2. Những điểm phải giải quyết trước khi chấm điểm

| Phát hiện | Ý nghĩa và cách đưa vào kế hoạch |
|---|---|
| `QGIS/tesst2.qgz` chứa 48 tham chiếu lớp; cả 48 đường dẫn không tìm được tệp khi phân giải từ vị trí dự án hiện tại. | Các đầu vào chính nằm trong thư mục con `ie402`; nhiều lớp nguồn/trung gian không có trong bản bàn giao. Dùng trực tiếp project hiện tại, cập nhật đường dẫn các lớp cần dùng về `ie402`; không cần dựng lại project. |
| QGZ lưu project CRS EPSG:4326, phiên bản lưu `3.44.15-Solothurn`. | Project CRS dùng cho hiển thị, không làm raster mất CRS 32648. Đặt project làm việc về 32648 cho thuận tiện đo/kiểm tra; không gán lại CRS cho pixel. Ghi phiên bản QGIS/GDAL thực sự dùng khi triển khai. |
| Slope thiếu 3.718 pixel, toàn bộ nằm sát biên AOI một pixel. | Phù hợp với khả năng ảnh hưởng phép tính lân cận/mask, nhưng chưa có lịch sử xử lý để kết luận nguyên nhân. Xem xét tái tính cục bộ từ DEM có vùng đệm nếu có nguồn phù hợp; nếu không, giữ NoData và công bố phạm vi. |
| SoilGrids clay thiếu 10.963 pixel, gồm 10.083 pixel bên trong và 880 ở biên; 4.866 pixel thiếu trùng lớp nước WorldCover 80. | Không thể coi toàn bộ vùng thiếu là nước hoặc chỉ là lỗi mép cắt. Phân biệt nước, khoảng trống nguồn và lỗi xử lý; không tự lấp bằng 0 hay điểm trung bình. |
| Giao vùng hợp lệ của tất cả **12 raster** có 619.828 pixel, bằng 97,8043% mask AOI; thiếu ít nhất một lớp tại 13.915 pixel. | Chỉ là chẩn đoán cho toàn bộ tập ứng viên. Phải tính lại mask theo đúng các yếu tố được chọn, sau khi xử lý và quyết định có loại mặt nước hay không. |
| WorldCover là Byte, NoData 0; có một pixel lớp 90 trên toàn bộ vùng hợp lệ. | Quy đổi NoData trên sản phẩm mới sang Int16/-9999. Kiểm tra lớp hiếm, không xóa chỉ vì ít pixel; không tự gán nước thành nhạy cảm thấp. |
| Các raster không khai báo band unit/scale/offset; SoilGrids giữ các giá trị cỡ hàng chục/hàng trăm. | Metadata của TIFF chưa đủ xác nhận đơn vị hay đã quy đổi. Đối chiếu tài liệu nguồn và lịch sử xử lý trước khi áp ngưỡng. |
| Tổng clay+sand+silt có trung vị khoảng 856,42 trên vùng dữ liệu chung. | Cần truy vết quantile và xử lý. Tổng các dự báo trung vị riêng không bắt buộc bằng 1.000 g/kg; kết quả này tự nó chưa chứng minh dữ liệu sai. Không tự chuẩn hóa tổng về 100%. |
| GLiM vector có 100 polygon hợp lệ, đủ ánh xạ 20 `litho_id` sang `Litho`. | Đã có bảng tra tại chỗ; không cần tự tái tạo mã. Toàn bộ ánh xạ được lưu trong audit JSON. |
| Ranh giới nghiên cứu gồm 38 polygon huyện thuộc bốn tỉnh; `district.geojson` có 1.561 feature, extent vượt xa bốn tỉnh. | Dissolve bản sao ranh giới để có mask thống nhất; lọc/clip district khi thống kê. Không coi district hiện có là lớp đã cắt riêng cho bốn tỉnh. |
| Chưa có vector đường/sông nguồn nêu trong mục 2.6 bàn giao tại folder đã nhận. | Raster khoảng cách đã có, nhưng chưa thể nghiệm thu quan hệ với mạng đường/sông. Tìm lại nguồn/log và thời điểm trích xuất; chỉ bổ sung nguồn cần thiết. Khoảng cách không có giá trị 0 chưa đủ để kết luận sai. |
| `docs/gis_methodology.md` và `docs/rubric_and_weights.md` đều 0 byte; manifest có 13 dòng, đường dẫn chung và clay chưa ghi bản `_v3`. | Hoàn thiện phương pháp, bảng quy tắc và manifest trong các mốc tương ứng; README chưa phản ánh đầy đủ kết quả kiểm tra hiện tại. |
| Bộ JSON có 374 địa điểm, schema chỉ có STT/tỉnh/thời gian/địa điểm/diễn biến/nguồn; chưa có tọa độ. | Là đầu vào để xây dựng inventory, chưa phải 374 điểm kiểm định độc lập. |
| TIFF mưa riêng: EPSG:4326, 225 × 135, pixel 0,02°, band unit `mm/h`. | Giữ cho nhánh cảnh báo mưa sau này; không đưa trực tiếp vào Rubric tĩnh hoặc coi một ảnh là chuỗi mưa lịch sử. |

## 2. Hướng thực hiện đề xuất

Tiếp tục đúng hướng Rule-based Rubric hiện có. Hoàn thiện dữ liệu và bằng chứng trước, dùng AHP nếu thu được so sánh cặp có căn cứ và người cung cấp đánh giá rõ ràng. Nếu chưa có chuyên gia, chỉ lập bộ trọng số đề xuất từ tài liệu, công bố giả định để nhóm phản biện; không ghi thành ý kiến chuyên gia và không xuất như trọng số đã được duyệt.

Đối chiếu thực nghiệm bằng inventory có thể tăng sức thuyết phục, nhưng việc định vị 374 mô tả là công việc bổ sung có quy mô riêng. Không chuyển sang ML hoặc trì hoãn toàn bộ phần Rubric để xây dựng ML.

Danh sách ứng viên để **nghiên cứu**, chưa phải danh sách đã chốt:

| Nhóm | Hướng đánh giá |
|---|---|
| Slope, Lithology, Landcover, Distance to Roads, Distance to Rivers | Ưu tiên xem xét; mỗi yếu tố vẫn phải vượt kiểm tra chất lượng, khả năng phân lớp và giải thích khoa học. |
| DEM | Xem xét thông tin bổ sung so với Slope và quan hệ với thạch học/lớp phủ; không suy diễn cứ cao hơn là nhạy cảm hơn. |
| SoilGrids | Xem xét một đại diện thành phần cơ giới hoặc một nhóm texture, rồi cân nhắc thêm thuộc tính khác khi có cơ sở độc lập. Không tự chọn sẵn clay hay dùng cả sáu lớp. |

Các quyết định còn mở cần được giải quyết ở mốc phụ trách: danh sách biến ở M2; thang điểm và ngưỡng ở M3–M4; phương pháp/trọng số ở M5; nước và NoData ở M0 rồi chốt lại tại M2. Đây là quyết định chuyên môn trong quá trình thực hiện, không được coi là kết quả đã thống nhất từ kế hoạch này.

## 3. Mốc, phụ thuộc và thời lượng

| Mốc | Công việc | Đầu ra kiểm tra được | Phụ thuộc | Ngày công |
|---|---|---|---|---:|
| M0 | Kiểm tra, liên kết QGIS, thống nhất lưới/mask/đơn vị | Dự án làm việc, báo cáo QA, danh sách lỗi và cách xử lý | Bắt đầu ngay | 1–2 |
| M1 | Nghiên cứu cơ sở khoa học — nhiệm vụ 1 | Ma trận bằng chứng có nguồn/trang/bảng và độ phù hợp | Có inventory ban đầu; có thể đọc khi xử lý M0 | 2–3 |
| M2 | Chọn yếu tố — nhiệm vụ 2 | Factor Selection và mask theo bộ biến được chọn | M0 + M1 | 0,5 |
| M3 | Tiêu chí phân lớp — nhiệm vụ 3 | Các khoảng/nhóm có đơn vị và quy tắc biên | M2 | 1–1,5 |
| M4 | Thang điểm — nhiệm vụ 4 | Bảng điểm và lookup đủ mã, có lý giải | M3 | 0,5 |
| M5 | Trọng số — nhiệm vụ 5 | Bảng trọng số, phương pháp và kiểm tra nhất quán | M2 + M4 | 0,5–1 |
| M6 | Reclassification — nhiệm vụ 6 | Bộ raster điểm và báo cáo kiểm tra | M0–M5 đã thống nhất | 1–1,5 |
| M7 | Kiểm tra, tài liệu, bàn giao — nhiệm vụ 7 | XLSX + DOCX/PDF + GeoTIFF + hướng dẫn tái lập | M6 | 1 |

**Tổng dự kiến: 7,5–11 ngày công, làm tròn khoảng 8–12 ngày để có thời gian chỉnh sửa.** Nếu phải lấy lại dữ liệu nguồn, sửa khoảng trống lớn hoặc định vị inventory, ghi thành phần việc phát sinh và ước lượng riêng. Đường phụ thuộc chính: M0/M1 → M2 → M3 → M4 → M5 → M6 → M7.

## 4. Các đầu việc cụ thể

### M0. Chốt đầu vào và khả năng tái lập

**Đọc:** `QGIS/tesst2.qgz`, `QGIS/ie402/*`, audit JSON, tài liệu bàn giao và manifest.

**Cập nhật khi triển khai:** đường dẫn lớp trong `QGIS/tesst2.qgz` hiện tại, giữ bố cục nhóm lớp và style đang có nếu còn phù hợp. **Tạo:** `QGIS/ie402/rubric_v1/qa/input_inventory.csv`; `qa/input_quality.md`; `qa/analysis_mask_250m.tif`; các bản dẫn xuất sửa lỗi nếu cần. Không ghi đè raster/vector đầu vào.

**Giao diện bàn giao sang mốc sau:** inventory gồm tên tệp, checksum, vai trò, nguồn/ngày dữ liệu, CRS, geotransform, NoData, đơn vị gốc, công thức đổi đơn vị, độ sâu/quantile, min/max, tỷ lệ thiếu và trạng thái chất lượng. Mask tạm dùng 1 = nằm trong AOI, 0 = ngoài; chưa coi là mask hợp lệ cuối cùng.

- [ ] Mở `QGIS/tesst2.qgz` hiện tại và liên kết lại 12 raster, GLiM và các ranh giới thực sự cần dùng về `ie402`. Giữ nhóm lớp/style đang có; đánh dấu lớp nguồn/trung gian không có trong gói nhận, chưa xóa khi chưa xác định vai trò.
- [ ] Ghi phiên bản công cụ thực tế, đường dẫn tương đối và lưới DEM tham chiếu. Chỉ tạo bản vector dẫn xuất ở 32648 khi phép xử lý yêu cầu.
- [ ] Tạo AOI dissolve và rà soát 38 huyện/bốn tỉnh; lọc district theo ranh giới trước khi thống kê. Chọn và ghi quy tắc tâm pixel cho mask.
- [ ] Tạo bản đồ vùng thiếu và thống kê theo tỉnh cho Slope, SoilGrids, WorldCover; tìm nguyên nhân ở nguồn hoặc log. Chỉ sửa những lỗi có bằng chứng; phân biệt NoData thật, mặt nước, ngoài phạm vi và lỗi kỹ thuật.
- [ ] Truy vết phép tính slope và khoảng cách; kiểm tra đơn vị độ/mét, raster hóa đường/sông và phương pháp resampling. Tìm lại vector/log đường/sông; nếu chưa có, ghi rõ phần kiểm tra nguồn chưa hoàn tất.
- [ ] Xác nhận phiên bản/quantile/depth SoilGrids và công thức đổi đơn vị từ nguồn gốc; không chỉ dựa vào tên tệp. Kiểm tra cách tổng hợp WorldCover 10 m lên 250 m, tránh nội suy số học mã lớp.
- [ ] Đề xuất mask dùng chung: trong AOI và đủ dữ liệu của các biến được chọn. Nước chỉ bị loại nếu phương pháp thống nhất; giữ lớp phạm vi đánh giá để phân biệt với nhạy cảm thấp. Không tự chuẩn hóa lại trọng số riêng từng pixel thiếu dữ liệu.
- [ ] Lưu và mở lại `QGIS/tesst2.qgz` tại vị trí hiện tại; kiểm tra các lớp chính được nhận dạng và không có cảnh báo mất nguồn ở các lớp cần dùng.

**Nghiệm thu:** từng vấn đề có kết luận sửa/giữ/loại/thiếu bằng chứng; không còn lỗi đơn vị hoặc thiếu nguồn chưa công bố ở yếu tố dự định chọn. Đầu vào lỗi chưa xác minh không được vượt sang raster điểm chính thức. Sau M2, cập nhật mask theo đúng tập biến cuối.

### M1. Nghiên cứu và lập ma trận bằng chứng

**Tạo:** `Landslide-WebGIS/docs/rubric_evidence.csv`; cập nhật `docs/data_sources.md` và ghi nội dung phương pháp vào `docs/gis_methodology.md` khi đã xác minh.

**Giao diện:** mỗi dòng bằng chứng gồm `reference_id`, yếu tố, vùng nghiên cứu, loại sạt lở, dữ liệu/độ phân giải, quan hệ tác động, ngưỡng hoặc phương pháp, trang/bảng, URL/DOI, nhận xét khả năng áp dụng tại bốn tỉnh.

- [ ] Ưu tiên nghiên cứu tại Yên Bái/Tây Bắc và nghiên cứu có địa hình, khí hậu, vật liệu tương đồng; đọc phương pháp và bảng gốc, không chỉ abstract.
- [ ] Tách bằng chứng về cơ chế tác động, bằng chứng ngưỡng phân lớp, bằng chứng điểm và bằng chứng trọng số. Không dùng một trích dẫn chung cho cả bảng khi nó không hỗ trợ mọi hàng.
- [ ] Đọc metadata chính thức của SoilGrids, WorldCover và GLiM; ghi giới hạn tỷ lệ và thời điểm dữ liệu. Phân biệt sạt đất nông, đá rơi và các dạng tai biến khi tổng hợp tài liệu.
- [ ] Xác định phương pháp đánh giá độ nhạy và điều kiện cần cho kiểm định thực địa; ghi mức chất lượng tọa độ cần có so với pixel 250 m.
- [ ] Với yếu tố chưa có đủ bằng chứng, ghi thiếu cơ sở và lựa chọn thu thập thêm hoặc loại khỏi mô hình; không điền ngưỡng minh họa thành kết quả.

**Nghiệm thu:** mọi yếu tố đề nghị chọn có nguồn đọc được và lý do áp dụng; hạn chế và điểm không tương đồng được ghi cụ thể. Nguồn khởi đầu ở mục 7 chỉ hỗ trợ bắt đầu nghiên cứu, chưa thay thế tổng quan tài liệu.

### M2. Chọn danh sách yếu tố

**Tạo:** `QGIS/ie402/rubric_v1/tables/factor_selection.csv`; nội dung tương ứng của sheet `Factor_Selection`.

**Giao diện:** `factor_id`, tệp đầu vào đã nghiệm thu, include/exclude, lý do, reference_id, đơn vị, mức thiếu dữ liệu, quan hệ trùng thông tin; thứ tự factor_id này dùng lại ở Weights và raster điểm.

- [ ] Đánh giá các ứng viên theo đủ năm tiêu chí trong bàn giao: cơ sở khoa học, chất lượng/phạm vi dữ liệu, khả năng phân lớp, hướng tác động, mức trùng lặp.
- [ ] Tính tương quan trên mẫu không gian có kiểm soát cho biến liên tục; xem xét cấu trúc thành phần clay/sand/silt và tự tương quan không gian. Không quyết định chỉ bằng một ngưỡng tương quan.
- [ ] Dùng ma trận Pearson trong audit làm chẩn đoán ban đầu: BDOD–SOC khoảng -0,578; clay–sand khoảng -0,476. Đây không phải bằng chứng các biến còn lại độc lập.
- [ ] Chốt DEM có bổ sung thông tin hay không; chốt cách biểu diễn đất và tránh gộp/trọng số lặp cho cùng đặc tính.
- [ ] Tính lại coverage theo bộ biến được chọn và chính sách nước; lưu mask hợp lệ cuối, diện tích được đánh giá/không đánh giá theo tỉnh.

**Nghiệm thu:** có lý do giữ/loại cho từng ứng viên; danh sách không còn biến đơn vị chưa xác minh hoặc chất lượng chưa kết luận. Không mặc định toàn bộ 12 raster đều vào phép tổng hợp.

### M3. Xây dựng tiêu chí phân lớp

**Tạo:** `QGIS/ie402/rubric_v1/tables/class_rules.csv`; draft các sheet Rubric của yếu tố được chọn.

**Giao diện:** `factor_id`, `class_id`, kiểu biến, đơn vị dùng để phân lớp, min/max hoặc mã danh mục, quy tắc đóng/mở biên, nhãn lớp, pixel_count, ý nghĩa, hướng tác động, reference_id, lý do điều chỉnh so với nguồn.

- [ ] Kết hợp nguồn khoa học với histogram/percentile dữ liệu thực để đề xuất ngưỡng. Quantile hoặc Jenks chỉ là lựa chọn mô tả nếu chưa có bằng chứng liên hệ với sạt lở.
- [ ] Với biến liên tục, dùng một quy ước không chồng lấn, đề xuất `[min, max)` cho nội bộ; xử lý rõ giá trị 0 và lớp cuối. Bảng phải bao phủ toàn bộ miền hợp lệ được chọn, không mở các lớp vô lý chỉ để lấp bảng.
- [ ] Kiểm tra tại từng ngưỡng: giá trị đúng ngưỡng, nhỏ hơn một bước biểu diễn và lớn hơn một bước biểu diễn; không được rơi vào hai lớp hoặc không lớp ngoài ý định.
- [ ] Với danh mục, lập lookup chính xác theo mã; không nội suy hoặc chia đều 1–20 của GLiM thành các nhóm số.
- [ ] Đếm pixel từng lớp trong mask cuối; giải thích lớp rỗng/lớp hiếm. Không ép mọi yếu tố có năm lớp chỉ vì thang điểm dự kiến là 1–5.

**Nghiệm thu:** bảng không hở/ngậm trùng khoảng; mọi pixel hợp lệ có đúng một lớp hoặc lý do loại trừ đã ghi. Từng ngưỡng có nguồn hoặc phân tích thực nghiệm cụ thể.

### M4. Xây dựng thang điểm và lookup

**Tạo:** `QGIS/ie402/rubric_v1/tables/score_rules.csv`; cập nhật `Landslide-WebGIS/docs/rubric_and_weights.md`.

**Giao diện:** dùng đúng `factor_id/class_id` từ M3; bổ sung `score`, giải thích, reference_id, trạng thái thống nhất, phiên bản. Đây là bảng quy tắc dùng cho M6.

- [ ] Đề xuất thống nhất thang 1–5; ghi rõ 1 thấp nhất, 5 cao nhất và ý nghĩa tương đối. Không ép quan hệ tuyến tính/đơn điệu khi cơ chế không hỗ trợ.
- [ ] Hoàn thiện lookup GLiM: `litho_id → Litho → diễn giải địa chất → nhóm → score → nguồn`; đối chiếu đủ 20 mã đang có, không có mã chưa giải nghĩa.
- [ ] Hoàn thiện lookup WorldCover cho 7 mã thực tế; ghi chính sách mặt nước và lớp hiếm 90. Không chấm cây xanh là luôn an toàn hoặc đất trống luôn cao nhất.
- [ ] Kiểm tra mã chưa biết, NoData đầu vào và ngoài phạm vi: không được ngầm nhận score 1 hoặc giữ nguyên mã nguồn.
- [ ] Cho nhóm phụ trách phương pháp rà soát và lưu phiên bản Rubric được thống nhất trước khi tạo raster điểm chính thức.

**Nghiệm thu:** mọi điểm có lý giải; bảng điểm, bảng lớp và danh sách yếu tố tham chiếu đúng nhau. Không có giá trị điểm được trình bày như xác suất.

### M5. Xác định trọng số có thể giải thích

**Tạo:** `QGIS/ie402/rubric_v1/tables/weights.csv`; `tables/ahp_pairwise.csv` nếu chọn AHP; sheet `Weights` và phần phương pháp tương ứng.

**Giao diện:** `factor_id`, `weight`, method, người/nguồn cung cấp đánh giá, reference_id, phiên bản Rubric, ngày thống nhất; thêm ma trận/CI/RI/CR nếu dùng AHP.

- [ ] Xác nhận phương pháp phù hợp nguồn lực. Nếu AHP, lập ma trận n × n theo đúng bộ biến M2; mỗi so sánh có lý giải, đường chéo 1 và tính nghịch đảo.
- [ ] Thu và ghi nhận đánh giá thực tế; khi có nhiều người, mô tả cách tổng hợp. Không tạo ý kiến chuyên gia giả từ suy đoán của người lập bảng.
- [ ] Tính vector trọng số bằng phương pháp đã chọn và công bố; tính lambda_max, CI, RI, CR. Đề xuất tiêu chí `CR < 0,10`; nếu không đạt, xem lại phán đoán mâu thuẫn thay vì sửa số để ép đạt.
- [ ] Kiểm tra tổng trọng số trong sai số số học `1e-6`; trọng số không âm, tên và thứ tự khớp bộ yếu tố. Làm tròn để trình bày không được làm mất tổng chuẩn trong tệp tính toán.
- [ ] Lập kịch bản độ nhạy trọng số để giai đoạn sau chạy: đề xuất tăng/giảm tương đối 10% và 20% từng yếu tố, chuẩn hóa lại tổng. Đây là biên độ thử nghiệm đề xuất, không phải độ bất định đã đo.

**Nghiệm thu:** người khác tính lại được trọng số và CR từ đầu vào; nguồn trọng số và hạn chế được công bố. Chỉ ghi trạng thái chính thức sau khi nhóm thống nhất. Kiểm tra nhất quán AHP không thay thế kiểm định bản đồ.

### M6. Reclassification trong QGIS

**Tạo:** các GeoTIFF trong `QGIS/ie402/rubric_v1/scores/`; `Landslide-WebGIS/qgis/processing/rubric_workflow.md`; `QGIS/ie402/rubric_v1/qa/score_quality.csv`.

**Giao diện:** đọc `score_rules.csv`, `factor_selection.csv`, mask cuối và raster được nghiệm thu; mỗi yếu tố được chọn xuất một raster điểm cùng phiên bản. Bảng quy tắc phải là đầu vào chung của XLSX và quy trình, tránh nhập lại độc lập.

- [ ] Chạy thử một yếu tố với `native:reclassifybytable` hoặc lookup chính xác cho danh mục; đối chiếu từng lớp với bảng đã thống nhất.
- [ ] Với bảng liên tục, cấu hình rõ `RASTER_BAND=1`, `RANGE_BOUNDARIES=1` cho `[min,max)`, `NODATA_FOR_MISSING=True`, `NO_DATA=-9999`, kiểu Int16. Kiểm tra lớp cuối và tính hợp lệ trước chạy; giá trị không khớp phải được báo cáo. Tham số cần được đối chiếu lại với phiên bản QGIS đang chạy. [Tài liệu QGIS](https://docs.qgis.org/3.44/en/docs/user_manual/processing_algs/qgis/rasteranalysis.html#reclassify-by-table).
- [ ] Với GLiM/WorldCover, dùng ánh xạ danh mục chính xác; có thể dùng khoảng `[code,code+1)` chỉ sau khi xác minh raster chứa mã nguyên hợp lệ. Mã lạ phải khiến kiểm tra thất bại, không được lẫn vào lớp lân cận.
- [ ] Áp mask hợp lệ chung và chính sách loại trừ; không tự nội suy hoặc bổ sung NoData. Bản riêng chưa áp mask chỉ giữ làm trung gian nếu cần QA.
- [ ] Giữ nguyên geotransform tham chiếu; không warp lại các raster đã khớp lưới chỉ để chấm điểm. Nếu bắt buộc warp bản sửa lỗi, đặt extent/kích thước theo DEM và kiểm tra lại sáu hệ số; không bật `-tap` theo thói quen vì nó không bảo đảm trùng lưới nguồn. [Tài liệu GDAL](https://gdal.org/en/stable/programs/gdalwarp.html#cmdoption-gdalwarp-tap).
- [ ] Xuất các tên được chọn: `dem_score_250m.tif`, `slope_score_250m.tif`, `lithology_score_250m.tif`, `landcover_score_250m.tif`, `distance_roads_score_250m.tif`, `distance_rivers_score_250m.tif`; biến đất dùng tên cụ thể như `<soil_variable>_score_250m.tif`. Chỉ xuất `soil_score_250m.tif` khi đã định nghĩa rõ phép kết hợp nhóm đất và tránh cộng trọng số hai lần.
- [ ] Chạy QA toàn bộ pixel: grid đúng; NoData -9999; tập điểm nằm trong thang đã duyệt; số pixel mỗi lớp khớp bảng; mask các raster điểm bằng nhau; không có NaN/Inf hoặc mã nguồn còn sót.
- [ ] Kiểm tra ảnh và một số vị trí đại diện từng lớp, vùng sát ngưỡng, lớp hiếm, vùng biên và vùng thiếu; lưu ảnh minh chứng cùng log tham số.

**Nghiệm thu:** giá trị chấm điểm trùng bảng quy tắc ở mọi pixel hợp lệ; số pixel ngoài bảng bằng 0; raster chính thức cùng grid và mask, có báo cáo diện tích không được đánh giá. Không yêu cầu mọi mức điểm đều phải xuất hiện nếu bảng/đặc điểm dữ liệu không có lớp đó.

### M7. Đóng gói và bàn giao

**Tạo:** `QGIS/ie402/rubric_v1/Landslide_Rubric.xlsx`; `Landslide_Rubric.docx` và bản PDF nếu cần; `Landslide_Rubric_Reproduction.md`; `handover_manifest.csv`. Cập nhật `Landslide-WebGIS/data/manifest.csv` và các tài liệu phương pháp trong repo bằng metadata đã xác minh.

- [ ] Hoàn thiện DOCX/PDF đủ chín phần yêu cầu: phương pháp, cơ sở khoa học, yếu tố chọn, phân lớp, điểm, giải thích, phương pháp trọng số, trọng số cuối, tài liệu tham khảo. Kèm giới hạn dữ liệu và phạm vi hợp lệ.
- [ ] Tạo Excel: `Factor_Selection`, các sheet Rubric của yếu tố thực sự chọn, `Weights`, `References`; nếu AHP thêm `AHP_Matrix` và `QA`. Công thức trọng số/CR phải tính lại được. Không để các sheet yếu tố bị loại trông như đang dùng trong mô hình.
- [ ] Hướng dẫn tái lập ghi phiên bản QGIS/GDAL, đường dẫn tương đối, checksum đầu vào, bảng quy tắc, mask, tham số, biểu thức/công cụ, tên đầu ra và kết quả kiểm tra mong đợi. Nếu có bản sửa dữ liệu, ghi cả bước tạo bản đó.
- [ ] Manifest ghi từng tệp thật, trạng thái input/intermediate/final, đơn vị, CRS, grid, NoData, phiên bản, nguồn và giấy phép đã xác minh; giữ dataset_id đang được backend dùng và bổ sung mục thiếu. Không đổi ID hàng loạt hoặc đánh dấu bản đồ LSI final khi chưa có.
- [ ] Dùng cấu hình/thư mục dữ liệu gốc thay cho đường dẫn máy cá nhân trong hướng dẫn chia sẻ. Cập nhật nguồn tương đối của QGZ theo nơi lưu thực tế và bàn giao cả cấu trúc thư mục.
- [ ] Chạy lại quy trình sang thư mục sạch bằng cùng môi trường; so giá trị pixel, grid, mask và metadata với lần xuất trước. Không yêu cầu file TIFF nén phải có checksum giống nhau nếu metadata kỹ thuật khác nhưng kết quả raster bằng nhau.
- [ ] Mở lại Excel để kiểm tra công thức; render DOCX/PDF để kiểm tra bảng/nguồn không bị cắt; mở dự án QGIS từ gói bàn giao để kiểm tra liên kết và hiển thị.
- [ ] Đối chiếu checklist của tài liệu bàn giao và `integration_contract.md`; lập biên bản nêu đủ sản phẩm, phiên bản và hạn chế còn lại.

**Nghiệm thu:** thành viên khác tìm được đầu vào, chạy lại và thu được raster điểm tương đương; đọc được căn cứ của từng ngưỡng/điểm/trọng số. Bộ raster điểm đủ điều kiện chuyển sang bước Weighted Overlay, chưa được gọi là bản đồ nhạy cảm cuối cùng.

## 5. Cấu trúc đầu ra dự kiến

```text
QGIS/
  tesst2.qgz                         # dùng project hiện tại, cập nhật liên kết lớp
  ie402/                            # giữ nguyên 15 đầu vào hiện có
    rubric_v1/
      tables/                       # factor_selection, class_rules, score_rules, weights, AHP
      scores/                       # chỉ raster điểm của biến được chọn
      qa/                           # inventory, mask, thống kê thiếu, kiểm tra đầu ra
      Landslide_Rubric.xlsx
      Landslide_Rubric.docx
      Landslide_Rubric.pdf
      Landslide_Rubric_Reproduction.md
      handover_manifest.csv
Landslide-WebGIS/
  qgis/processing/rubric_workflow.md
  docs/rubric_evidence.csv
  docs/gis_methodology.md
  docs/rubric_and_weights.md
  data/manifest.csv
```

Đây là nơi lưu đề xuất, không yêu cầu di chuyển đầu vào. GeoTIFF/GeoPackage đang bị `.gitignore` loại khỏi Git; phải chia sẻ thư mục dữ liệu hoặc gói bàn giao riêng cùng manifest, không coi việc commit tài liệu là đã chuyển đủ raster cho nhóm.

## 6. Bước tiếp theo sau phạm vi bàn giao

Nhóm chỉ chạy `LSI = Σ(Wi × Si)` sau khi nghiệm thu Rubric, trọng số và mask. Sau đó mới phân cấp LSI bằng phương pháp có giải thích, thử các kịch bản độ nhạy, đối chiếu inventory đạt chất lượng và chuẩn bị metadata cho PostGIS/WebGIS.

Với bộ 374 địa điểm: công việc bổ sung gồm kiểm tra nguồn/trùng lặp, phân biệt địa điểm với sự kiện, định vị theo bằng chứng, ghi sai số/tin cậy và chuẩn hóa thời gian/địa giới. Không dùng tâm xã/huyện như vị trí sạt lở chính xác; dữ liệu dùng chỉnh ngưỡng không được tính tiếp thành kiểm định độc lập. Nếu chưa có inventory đủ tốt, chỉ báo cáo độ ổn định và mức hợp lý không gian, không tự công bố AUC hay độ chính xác dự báo.

## 7. Nguồn khởi đầu đã đối chiếu

- [SoilGrids — mô tả lớp và đơn vị chính thức](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html): nếu còn đơn vị lưu gốc, clay/sand/silt chia 10 để ra %, SOC chia 10 để ra g/kg, BDOD chia 100 để ra kg/dm³, CFVO chia 10 để ra % thể tích. Chỉ áp dụng sau khi xác nhận tệp chưa đổi đơn vị; Q0.50 là trung vị dự báo.
- [ESA WorldCover — Product User Manual v2.0](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf): đối chiếu mã lớp, sản phẩm 2021 và giới hạn của đầu vào 10 m; cần truy vết phương pháp tổng hợp 250 m riêng của dự án.
- [Hartmann & Moosdorf (2012), GLiM](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2012GC004370): tra ý nghĩa mã phân cấp; đây là cơ sở diễn giải thạch học, không phải bảng điểm sạt lở cho bốn tỉnh.
- [Khúc Thành Đông và cộng sự (2023), so sánh AHP và FR tại Văn Yên, Yên Bái](https://tapchi.humg.edu.vn/images/paper/2023/64_2/08.%20Khuc%20Thanh%20Dong%2079-90.pdf): nguồn gần vùng nghiên cứu để đọc cách chọn yếu tố, so sánh cặp và đánh giá kết quả. Không chuyển nguyên trọng số hoặc ngưỡng từ cấp huyện sang bốn tỉnh.
- [QGIS 3.44 — Reclassify by table](https://docs.qgis.org/3.44/en/docs/user_manual/processing_algs/qgis/rasteranalysis.html#reclassify-by-table): kiểm tra biên khoảng, giá trị ngoài bảng và kiểu đầu ra.
- [GDAL — gdalwarp](https://gdal.org/en/stable/programs/gdalwarp.html): kiểm tra extent, resolution, resampling và xử lý NoData khi cần tạo bản sửa lỗi.

## 8. Đối chiếu độ bao phủ yêu cầu

| Yêu cầu bàn giao | Được xử lý ở |
|---|---|
| Nhiệm vụ 1–7 | M1–M7 tương ứng; M0 bổ sung từ kiểm tra tệp thực |
| Tài liệu Rubric DOCX/PDF | M7; nội dung tích lũy từ M1–M5 |
| Bảng Excel và nguồn | M2–M5, đóng gói M7 |
| Raster điểm đúng lưới và NoData | M0, M6 |
| Hướng dẫn tái lập và tham số | M6–M7 |
| Kiểm tra trùng thông tin và chọn biến đất | M2 |
| Phân biệt sản phẩm Rubric với LSI/WebGIS | Global Constraints, M7, mục 6 |

**Trạng thái sau lần lập kế hoạch này:** đã đọc bàn giao, kiểm kê đầu vào, kiểm tra grid/NoData/thuộc tính và lưu bằng chứng khảo sát. Các checkbox thực hiện M0–M7 còn mở; chưa sửa dự án QGIS, chưa đặt ngưỡng/điểm/trọng số, chưa tạo raster điểm hoặc sản phẩm Rubric cuối.
