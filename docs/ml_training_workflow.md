# Workflow GIS và model nhạy cảm sạt lở trong vùng 5 km

Cập nhật theo quyết định người dùng ngày **02/12/2026**: chỉ một classifier, **bán kính phân tích cố định 5000 m** cho mọi mẫu huấn luyện và mọi truy vấn ứng dụng. Bỏ dự đoán bán kính và bỏ feature bán kính nguồn.

## 1. Mục tiêu và hợp đồng đầu vào

Đầu ra là điểm nhạy cảm tương đối của vùng tròn bán kính 5 km quanh tọa độ, trên phần giao vùng nghiên cứu. Chưa có mưa, chưa dự báo một vụ sạt trong 24 giờ và chưa hiệu chỉnh thành xác suất sạt thực tế.

- **Nguồn:** inventory sạch 423 bản ghi, chấp nhận `0 < uncertainty_m <= 5000` theo tiêu chí làm việc của người dùng.
- **Vùng đọc GIS:** `analysis_radius_m=5000` cho cả mẫu dương và đối chứng; nguồn sai số 500 m hay 4000 m vẫn dùng cùng phạm vi 5 km.
- **Feature:** 47 thống kê GIS, không có `uncertainty_m` hoặc bán kính như feature. `uncertainty_m` chỉ là metadata chất lượng nguồn và dùng khoanh vùng loại đối chứng.
- **Suy luận:** cần `record_id,longitude,latitude`; hệ thống tự áp dụng 5000 m. Nếu CSV truyền bán kính khác 5000 m, đánh dấu không hợp lệ và không chấm điểm.
- **Schema:** `regional-fixed5km-v1`, khác schema pilot bán kính riêng. Không dùng lại model/dataset cũ bằng cách đổi tên hay bỏ một cột feature.

## 2. Flow huấn luyện

```mermaid
flowchart TD
    I["423 tọa độ nguồn đã làm sạch"] --> S["Khóa train / valid / test theo không gian"]
    S --> P["Mẫu dương: vòng tròn 5 km"]
    S --> C["Đối chứng: cùng vòng tròn 5 km"]
    P --> G["Tổng hợp 12 lớp GIS trong vùng 5 km"]
    C --> G
    G --> X["47 feature và kiểm tra độ phủ GIS"]
    X --> M["Train Dummy / Logistic Regression / Random Forest"]
    M --> V["Validation chọn model và ngưỡng"]
    V --> T["Khóa phương án rồi chấm test"]
    T --> W["Bundle model 5 km dùng suy luận offline / WebGIS"]
```

## 3. Inventory và nhãn

Dùng [inventory sạch](../research/data/interim/inventory_5km_cleaned.csv), giữ bản gốc và [biên bản làm sạch](../research/reports/inventory_cleanup_5km_20261202/verification.json). Không sửa tọa độ/nhãn hoặc tự bật các cờ duyệt tại điểm cũ để chạy flow vùng.

`label=1` là vùng tham chiếu có báo cáo sạt lở; không khẳng định mọi ô trong vòng 5 km đều sạt. `label=0` là vùng đối chứng được chọn, chưa khẳng định an toàn thực tế. Giữ thông tin quá trình/site/event chưa xác minh theo nguồn và công bố giới hạn.

Dataset mới đặt rõ `analysis_radius_m=5000` cho cả hai nhãn. `uncertainty_m` của mẫu nguồn được giữ nguyên; đối chứng không có sai số nguồn để đo nên giữ trống trường này. Phạm vi phân tích 5 km khác với sai số địa lý của nguồn và khác phạm vi đất đá lan tới.

## 4. Trích 47 đặc trưng vùng

Đổi tâm EPSG:4326 sang **EPSG:32648** để đo mét, tạo vòng 5000 m, giao với AOI. Chọn ô raster 250 m có tâm trong vùng. Train, validation, test và suy luận dùng cùng quy tắc này.

| Nhóm GIS | Thống kê trong vòng 5 km | Số feature |
|---|---|---:|
| Độ cao, độ dốc, khoảng cách đường/sông | Trung bình và phân vị 90 từng biến | 8 |
| Sáu thuộc tính SoilGrids | Trung bình và phân vị 90 từng biến | 12 |
| Loại đá | Tỷ lệ từng mã 1–20 | 20 |
| Lớp phủ | Tỷ lệ mã 10, 30, 40, 50, 60, 80, 90 | 7 |
| **Tổng** | **20 thống kê số và 27 tỷ lệ** | **47** |

Dùng chung mask ô đủ 12 biến và mã danh mục hợp lệ. Không lấy trung bình mã đá/lớp phủ, không one-hot lại tỷ lệ. Lưu `aoi_fraction`, số ô và `gis_coverage`. Coverage mặc định phải đạt 90% trong phần AOI; ngoài AOI được cắt và báo riêng tỷ lệ diện tích còn lại. Tâm đủ GIS không bảo đảm cả vòng đủ GIS nên có thể loại thêm mẫu.

Hai raster khoảng cách dùng `_corrected`. SoilGrids giữ đơn vị đang lưu trong raster đến khi xác minh phép đổi; không ép tổng clay/sand/silt bằng 100%. Lưu checksum, phiên bản GIS, percentile `linear`, schema và thứ tự feature. Tên/ID/URL, tọa độ tuyệt đối, diễn biến và chất lượng định vị không đi vào model.

## 5. Chia không gian và lấy đối chứng

1. Khóa nhóm/block trước khi fit hoặc chọn model, giữ liên kết site/event khi có căn cứ. Block 20 km, tỷ lệ nhóm 60/20/20 và seed 42 là cấu hình pilot; tỷ lệ hàng thực tế có thể khác.
2. Chỉ nhận vùng 5 km nằm trong phần phân tập đã khóa, không dùng chung ô raster giữa train/valid/test. Loại vùng giao ranh và ghi danh sách, không chia lại hàng ngẫu nhiên để tăng số lượng.
3. Đối chứng có cùng bán kính 5000 m, khởi đầu 1:1 với mẫu dương còn lại trong mỗi tập. Lấy đều theo ô ứng viên đủ dữ liệu, không chỉ chọn địa hình thấp hoặc điểm Rubric an toàn.
4. Tránh vùng vị trí khả dĩ của toàn bộ sự kiện đã biết, kể cả hàng đã tách vì trùng/thiếu GIS: khoảng cách giữa tâm đối chứng và nguồn lớn hơn `5000 + event_uncertainty_m` mét.
5. Dùng cùng coverage và quy tắc GIS cho hai lớp. Kiểm toán độc lập footprint, bán kính hằng 5000 m, feature hữu hạn và khoảng cách đối chứng tới các nguồn.

## 6. Train, chọn và đánh giá

Một bộ 47 feature thống nhất. Pilot so DummyClassifier, Logistic Regression và Random Forest; chưa cần hồi quy hoặc phép so A0/A1 theo bán kính. Fit StandardScaler bằng train; không dùng test để chọn thuật toán/ngưỡng.

Chọn model bằng **validation average precision (AP)**, ngưỡng theo **validation F1**. Ghi quyết định chọn trước khi chấm test. Báo cáo test AP, ROC-AUC, precision/recall/F1, confusion matrix và số mẫu/nhãn/block. Các metric phản ánh nhãn báo cáo và đối chứng giả định, không phải xác suất sạt thực tế.

Đây là một pilot trên phân vùng cố định. Phân vùng này đã được dùng trong thí nghiệm bán kính riêng trước đó, nên kết quả mới không phải một kiểm định ngoài hoàn toàn mới cho việc chọn phương pháp. Không đổi ngưỡng/model theo test và không so trực tiếp mức AP giữa hai dataset khác nhau rồi quy khác biệt cho riêng bán kính.

## 7. Suy luận khi ứng dụng

```mermaid
flowchart LR
    Q["Tọa độ người dùng chọn"] --> R["Vòng tròn bán kính cố định 5 km"]
    R --> G["GIS vùng 5 km và kiểm tra coverage"]
    G --> F["47 feature đúng schema lúc train"]
    F --> M["Model 5 km đã khóa"]
    M --> O["Điểm nhạy cảm vùng 5 km và trạng thái"]
```

Đầu ra có `analysis_radius_m=5000`, `score`, `predicted_label`, `prediction_status` và coverage. Ngoài AOI, thiếu dữ liệu hoặc đầu vào sai trả điểm trống với lý do, không trả 0 thay cho thiếu. Bundle sai schema/bán kính/GIS/sklearn bị từ chối; model 48 feature hoặc model trích vùng bán kính riêng không được đưa vào luồng này.

Không cần người dùng nhập bán kính hay model B. WebGIS cho chọn tỉnh, bấm tọa độ trên bản đồ 3D và chọn ngày hiển thị; API luôn dùng vòng 5 km.

## 8. Code, dữ liệu và artifact

[region_experiment.py](../research/region_experiment.py) có prepare/train/predict cho schema fixed 5 km; [hướng dẫn chạy](../research/PIPELINE.md) ghi lệnh và đường dẫn. Dataset/model mới dùng thư mục `fixed5km_v1`, tách khỏi lịch sử `region_radius_v1`.

Bộ kiểm thử có kiểm tra tổng hợp vùng, coverage, footprint, preprocessing train-only, từ chối dataset bán kính khác và từ chối bundle schema cũ. Pilot cũ vẫn lưu nguyên để truy vết, không dùng làm model mặc định hoặc trích dẫn metric của nó như kết quả 5 km.

Tham khảo: [phương pháp định vị nguồn](../research/data/interim/bao_cao_phuong_phap_tim_kiem_toa_do.md), [ghi chú nghiên cứu](research/2026-11-30-recent-landslide-ml.md).

## 9. Pilot fixed5km_v1 đã chạy

[Dataset manifest](../research/data/processed/fixed5km_v1/manifest.json) ghi 215 vùng báo cáo và 215 đối chứng, mọi vùng bán kính 5000 m. Từ 423 điểm sạch, loại 190 vùng giao ranh tập và 18 vùng thiếu coverage. Train/valid/test là 156+156, 43+43 và 16+16; kiểm toán không có ô AOI dùng chung giữa các tập.

Đã so Dummy, Logistic Regression và Random Forest; validation AP tương ứng 0,5000 / 0,5606 / 0,6025. Chọn Random Forest trước khi chấm test. Model được lưu tại [fixed5km_v1/model.joblib](../research/models/fixed5km_v1/model.joblib), schema 47 chiều và chỉ đọc vùng 5000 m.

[Test](../research/models/fixed5km_v1/test.json) của model chọn: AP 0,7709; ROC-AUC 0,7188. Ngưỡng F1 từ validation hiện cho confusion matrix [[0,16],[0,16]], tức báo dương cả 32 mẫu test. Do đó **ngưỡng này chưa phù hợp cảnh báo vận hành**; không đổi ngưỡng bằng test. Cần thiết kế tiêu chí vận hành và đánh giá development/kiểm định bổ sung trước khi triển khai cảnh báo. Không coi AP là tỷ lệ dự đoán đúng hoặc xác suất sạt thực tế.

Đã pass 17 test nghiên cứu, gồm guard dataset sai bán kính và từ chối schema cũ. Backend hiện trích xuất feature qua PostGIS Raster, không đọc GeoTIFF cục bộ; `POST /api/v1/predictions/features` kiểm tra luồng này độc lập. API chưa trả điểm model: cần bundle đã huấn luyện và adapter xác minh fingerprint PostGIS với provenance của bundle. Dữ liệu/model bán kính riêng lịch sử giữ nguyên và không được dùng cho endpoint này.
