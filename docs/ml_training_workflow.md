# Workflow GIS và mô hình nhạy cảm theo vùng bất định

Cập nhật theo yêu cầu người dùng ngày **02/12/2026**: bỏ model B dự đoán bán kính; giữ model A, lấy bán kính nguồn riêng để tổng hợp GIS và thử bổ sung bán kính như một feature.

## 1. Mục tiêu và trạng thái

Đầu vào huấn luyện là tọa độ, bán kính nguồn `uncertainty_m`, nhãn vùng tham chiếu và 12 lớp GIS. Đầu ra là **điểm nhạy cảm tương đối của vùng đang xét**, chưa có mưa hay dự báo 24 giờ.

Mỗi điểm dương dùng `analysis_radius_m = uncertainty_m`: hàng 500 m đọc vùng 500 m, hàng 1500 m đọc vùng 1500 m, không ép tất cả về 5 km. Bán kính có hai vai trò: xác định vùng lấy GIS và là feature ứng viên để model biết quy mô vùng. Đây là mức bất định của nguồn, chưa phải bán kính ảnh hưởng vật lý hoặc sai số đo thực địa.

**Đã triển khai pilot:** [region_experiment.py](../research/region_experiment.py) có các lệnh prepare/train/predict vùng, schema 47/48 chiều và kiểm tra rò rỉ footprint. Từ inventory sạch 423 hàng, giữ 260 vùng báo cáo sau kiểm tra và tạo 260 đối chứng. Đã chạy Dummy, Logistic Regression, Random Forest cho A0/A1, kiểm tra phụ chỉ dùng bán kính và chọn A1 Logistic Regression bằng validation trước khi chấm test. Kết quả ở mục 10; đây là một pilot, chưa tích hợp WebGIS hoặc thử Gradient Boosting/MLP. [PIPELINE.md](../research/PIPELINE.md) có lệnh chạy vùng và phân biệt CLI tại điểm cũ.

## 2. Luồng công việc

```mermaid
flowchart TD
    I["423 bản ghi: tọa độ, uncertainty_m, nhãn 1"] --> S["Khóa train / valid / test theo không gian"]
    S --> C["Tạo đối chứng và bán kính vùng đối chứng"]
    S --> R["Mẫu dương: bán kính vùng = uncertainty_m"]
    C --> G["Tổng hợp 12 lớp GIS trong bán kính riêng từng mẫu"]
    R --> G
    G --> X["47 thống kê GIS; thử thêm bán kính thành 48 feature"]
    X --> M["Train cùng model với / không có feature bán kính"]
    M --> V["So sánh trên cùng validation; chọn model và ngưỡng"]
    V --> T["Khóa phương án; đánh giá test"]
    T --> W["WebGIS: tọa độ và bán kính được cung cấp → điểm nhạy cảm"]
```

Model B được bỏ khỏi luồng. Chỉ còn classifier nhận bán kính được cung cấp, không có bước hồi quy bán kính.

## 3. Inventory, nhãn và bán kính

- Dùng `research/data/interim/inventory_5km_cleaned.csv`: 423 hàng, 64 cột; giữ 61 trường nguồn và chấp nhận `0 < uncertainty_m <= 5000` theo tiêu chí người dùng.
- Đã tách 1 hàng ngoài AOI, 13 hàng thiếu GIS tại tâm và 22 hàng trùng ô. [Báo cáo làm sạch](../research/reports/inventory_cleanup_5km_20261202/verification.json) và bảng quan hệ đại diện vẫn giữ nguồn để truy vết.
- `label=1` là vùng tham chiếu từ báo cáo; không khẳng định mọi ô trong vùng đều đã sạt. Nhãn 0 là đối chứng chưa có ghi nhận, chưa khẳng định an toàn.
- CSV sạch có cột `analysis_radius_m=5000` từ phương án cũ. Giữ nguyên CSV để truy vết; **dataset sinh mới đặt `analysis_radius_m = uncertainty_m` cho mẫu dương**, không dùng hằng 5000 để lấy GIS của mọi điểm.
- Đối chứng phải có bán kính vùng được gán theo protocol nhưng không có sai số nguồn đã biết. Không giả tạo `uncertainty_m` cho đối chứng; `analysis_radius_m` là trường chung để đưa bán kính vùng vào model.
- `uncertainty_m` hiện là nhãn chất lượng định vị do ước lượng, chịu ảnh hưởng của loại nguồn/phương pháp định vị. Việc chọn đại diện ô ưu tiên bán kính nhỏ cũng ảnh hưởng phân bố mẫu. Báo cáo những giới hạn này, không diễn giải bán kính như nguyên nhân vật lý của sạt lở.

## 4. Trích đặc trưng GIS theo bán kính riêng

Chuyển tâm từ EPSG:4326 sang **EPSG:32648** để đo mét. Tạo vòng tròn bán kính `analysis_radius_m`, giao với AOI, lấy các ô raster 250 m có tâm nằm trong vùng. Dùng đúng quy tắc này cho cả hai nhãn và khi suy luận.

| Nhóm đầu vào | Thống kê vùng | Số feature |
|---|---|---:|
| Độ cao, độ dốc, khoảng cách đường/sông | Trung bình và phân vị 90 của từng biến | 8 |
| Sáu thuộc tính SoilGrids | Trung bình và phân vị 90 của từng biến | 12 |
| Loại đá | Tỷ lệ các ô hợp lệ thuộc từng mã 1–20 | 20 |
| Lớp phủ | Tỷ lệ các ô hợp lệ thuộc mã 10, 30, 40, 50, 60, 80, 90 | 7 |
| **Bộ GIS** | **20 thống kê + 27 tỷ lệ** | **47** |
| Bán kính vùng | `analysis_radius_m`, đơn vị mét | **+1** |

Phương án ứng viên có **48 feature**. Tỷ lệ đá/lớp phủ là số liên tục 0–1, không lấy trung bình mã và không one-hot lại. Bán kính là feature hợp lệ vì nhãn cần học là `label`, không phải sai số tọa độ. Tuy nhiên, hợp lệ về kỹ thuật chưa bảo đảm tăng chất lượng dự đoán.

Giữ riêng số ô hợp lệ, tỷ lệ diện tích nằm trong AOI và coverage GIS. Chốt ngưỡng coverage trên development rồi áp dụng thống nhất. Tâm đủ GIS chưa bảo đảm toàn vùng đủ GIS; số mẫu có thể giảm. Giữ NoData riêng, không đổi thành 0. Lưu schema, checksum và phiên bản GIS. Hai lớp khoảng cách dùng `_corrected`; SoilGrids giữ giá trị lưu trong raster đến khi xác minh được đơn vị, không tự ép tổng thành phần bằng 100%.

## 5. Chia tập và lấy đối chứng

1. Khóa nhóm không gian, cùng địa điểm/sự kiện khi có căn cứ; không chia ngẫu nhiên các hàng gần nhau. Block 20 km và 60/20/20 là cấu hình thử ban đầu, chưa là kết luận phù hợp.
2. Bảo vệ toàn bộ vùng trích GIS giữa các tập, kiểm tra các vùng bán kính riêng không dùng chung ô raster qua ranh train/valid/test. Có thể dùng bao 5 km để loại mẫu sát ranh một cách bảo thủ vì đây là bán kính tối đa của bộ đã lọc; không ép vùng feature thành 5 km.
3. Tạo đối chứng trong từng vùng đã khóa, khởi đầu âm:dương 1:1. Lấy `analysis_radius_m` đối chứng từ phân bố bán kính dương **train**, lưu quy tắc/seed và áp dụng cho valid/test. Không gán mọi đối chứng một bán kính khác biệt với mẫu dương và không chọn cách lấy mẫu bằng nhãn test.
4. Loại đối chứng giao vùng vị trí khả dĩ của sự kiện đã biết: khoảng cách hai tâm lớn hơn `control_analysis_radius_m + event_uncertainty_m`, thêm phần dự phòng nếu protocol chọn. Xét cả bản ghi đã tách vì trùng ô/thiếu GIS khi vị trí còn dùng được.
5. Áp dụng cùng quy tắc coverage và phạm vi GIS cho cả hai nhãn. Báo cáo số mẫu theo tập, lớp, tỉnh/block và nhóm bán kính. Không coi đối chứng là nơi chắc chắn chưa từng sạt.

## 6. Kiểm tra thêm bán kính có cải thiện không

Chưa thể kết luận cải thiện trước khi chạy so sánh. Thực hiện **ablation** trên cùng các mẫu, vùng trích, đối chứng, split, thuật toán và ngân sách tuning:

| Phương án | Đầu vào | Mục đích |
|---|---|---|
| A0 | 47 thống kê GIS vùng bán kính riêng | Baseline không đưa bán kính trực tiếp vào model |
| A1 | Cùng 47 thống kê + `analysis_radius_m` | Đo phần cải thiện do thêm feature bán kính |
| Kiểm tra phụ | Chỉ `analysis_radius_m` | Phát hiện model nhận ra nhãn nhờ cách lấy mẫu/bán kính nguồn |

A0 vẫn dùng đúng bán kính riêng để tổng hợp GIS; nó chỉ không nhận cột bán kính trực tiếp. Không so hai phiên bản khác cả vùng trích lẫn cột bán kính rồi quy toàn bộ cải thiện cho feature mới.

Bán kính có thể giúp model phân biệt thống kê của vùng 500 m với vùng 5 km; đồng thời có thể làm model học chất lượng nguồn hoặc thiết kế đối chứng. Nếu model chỉ dùng bán kính đã phân loại tốt, phải kiểm tra phân bố bán kính theo lớp/tập và nguồn trước khi diễn giải. Không tự suy ra bán kính là yếu tố nguy cơ vật lý.

Chọn A0 hay A1 bằng **validation average precision**, đọc thêm recall, F1 và kết quả theo nhóm bán kính/khu vực. Giữ A1 khi có cải thiện đủ rõ và ổn định theo protocol đã khóa; nếu không, dùng A0. Không hứa trước số phần trăm tăng và không chọn bằng test.

## 7. Huấn luyện và đánh giá

So sánh DummyClassifier, Logistic Regression, Random Forest, Gradient Boosting và MLP nhỏ. Fit tiền xử lý bằng train, các tỷ lệ là cột số. Dùng cùng danh sách thuật toán cho A0/A1; không ép phải dùng neural network.

Chọn model bằng validation AP, ngưỡng bằng validation F1. Sau khi khóa schema/thuật toán/ngưỡng, đánh giá test AP, ROC-AUC, precision/recall/F1, confusion matrix, coverage và theo tỉnh/block/bán kính. Nếu thử nhiều split, chỉ thử trong development; test không được dùng để chọn bán kính, schema hoặc phương án.

Metric phản ánh nhãn báo cáo và đối chứng đang có. Chưa xác nhận đây là xác suất sạt trong thực tế hoặc khả năng định vị chính xác vết sạt. Đọc cùng thiên lệch báo chí/đường giao thông và thời điểm lớp phủ/đường so với năm sự kiện.

## 8. Suy luận và WebGIS

```mermaid
flowchart LR
    Q["Tọa độ và bán kính r được cung cấp"] --> G["GIS trong vùng r; kiểm tra coverage"]
    G --> F["47 thống kê; thêm r nếu chọn A1"]
    F --> A["Classifier đã khóa"]
    A --> O["Điểm nhạy cảm của vùng r và trạng thái dữ liệu"]
```

Với inventory, dùng bán kính nguồn đã có. Với tọa độ mới trên WebGIS, người dùng chọn/cung cấp bán kính vùng trong phạm vi đã đánh giá; không có model tự dự đoán bán kính. Nếu chưa có bán kính thì yêu cầu đầu vào này, không âm thầm lấy cột 5000 kế thừa hoặc diễn giải tọa độ bấm là sai số nguồn đã biết.

Đầu ra gồm `analysis_radius_m`, `radius_source` (nguồn hoặc người dùng cung cấp), `susceptibility_score`, `prediction_status` và coverage. Điểm chỉ áp dụng cho vùng có bán kính đó; đổi bán kính thì phải trích GIS lại. Ngoài miền hỗ trợ hoặc thiếu dữ liệu trả giá trị trống và lý do, không trả 0 thay cho thiếu.

## 9. Thứ tự triển khai

1. Trích thử GIS theo bán kính nguồn, đối chiếu QGIS và chốt schema/coverage.
2. Khóa split, lấy đối chứng có bán kính phù hợp và tạo dataset có provenance.
3. Train A0/A1 cùng model và kiểm tra phụ chỉ dùng bán kính; chọn bằng validation.
4. Chốt phương án, test, lưu bundle gồm model/preprocessing/schema/cấu hình/checksum/model card.
5. Tích hợp tọa độ + bán kính vào backend/WebGIS, kiểm tra cùng đầu vào cho feature/score khớp offline.

Các bước chuẩn bị, so A0/A1 và suy luận offline đã có trong CLI vùng riêng; backend/WebGIS là bước sau. Không sửa nhãn nguồn, tự bật cờ duyệt của pipeline tại điểm hoặc ghi đè CSV. Model B đã bỏ; không có nhãn/metric hồi quy hay bước dự đoán bán kính trong flow này.

Tham khảo: [code và lệnh hiện có](../research/PIPELINE.md), [phương pháp định vị](../research/data/interim/bao_cao_phuong_phap_tim_kiem_toa_do.md), [ghi chú nghiên cứu](research/2026-11-30-recent-landslide-ml.md).

## 10. Pilot đã chạy ngày 02/12/2026

Dữ liệu: [dataset và manifest](../research/data/processed/region_radius_v1/manifest.json). Giữ 260/423 mẫu dương; loại 143 vùng giao ranh phân tập và 20 vùng coverage dưới 90%. Chỉ tính coverage trên phần giao AOI, lưu riêng `aoi_fraction`. Có 260 đối chứng, tránh vùng bất định của toàn bộ 503 bản ghi trong bảng làm việc. Mỗi tập cân bằng hai lớp: train 184+184, valid 53+53, test 23+23. Phân bổ thực tế khác 60/20/20 do tỉ lệ ban đầu tính theo nhóm và bước loại ranh. Không có ô AOI dùng chung giữa các tập.

| Thuật toán | Valid AP A0 | Valid AP A1 | Test AP A0 | Test AP A1 |
|---|---:|---:|---:|---:|
| Logistic Regression | 0,6398 | 0,6538 | 0,8453 | 0,8679 |
| Random Forest | 0,5686 | 0,5885 | 0,7252 | 0,7250 |
| Dummy | 0,5000 | 0,5000 | 0,5000 | 0,5000 |

Thêm bán kính cải thiện nhẹ Logistic Regression ở pilot này; Random Forest chưa cải thiện trên test. Chỉ dùng bán kính với RF cho valid AP 0,4635 và test AP 0,4945. Chưa suy ra cải thiện ổn định cho các phân vùng khác, vì test chỉ có 46 hàng và nhãn đối chứng là giả định.

Đã chọn **A1_lr trước khi chấm test**, theo [validation.json](../research/models/region_radius_v1/validation.json). [Test](../research/models/region_radius_v1/test.json) của model này: ROC-AUC 0,8639, precision 0,6053, recall 1,0000, F1 0,7541; confusion matrix [[8,15],[0,23]]. Recall cao đi cùng 15/23 đối chứng bị báo dương; ngưỡng chọn từ validation F1, chưa phải ngưỡng cảnh báo vận hành. Không điều chỉnh model/ngưỡng bằng kết quả test. Bundle ở [model.joblib](../research/models/region_radius_v1/model.joblib).

Các kiểm tra đã thực hiện: test tổng hợp vùng theo bán kính, tỷ lệ danh mục, coverage, giao ranh/footprint và preprocessing chỉ fit train; kiểm toán độc lập bán kính dương, nhãn đối chứng và khoảng cách tới toàn bộ 503 nguồn. Lưu artifact cùng manifest, checksum và schema; các thư mục sinh tự động được gitignore nên cần bàn giao riêng khi chuyển máy.
