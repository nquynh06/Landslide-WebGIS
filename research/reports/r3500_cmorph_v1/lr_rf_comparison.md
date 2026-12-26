# So sánh cơ chế LR và RF trong r3500_cmorph_v1

Ngày ghi nhận: 2026-12-02. Phạm vi: giải thích cấu hình và kết quả đã lưu; không huấn luyện lại hay thay mô hình, ngưỡng.

## Đầu vào giống nhau, cách học khác nhau

LR (Logistic Regression) và RF (Random Forest) cùng nhận một vector **48 đặc trưng cho vùng bán kính 3.500 m**: 47 đặc trưng GIS tổng hợp và `rain_24h_mm` do pipeline CMORPH tạo. GIS gồm trung bình, phân vị 90 của các biến liên tục và tỷ lệ các lớp thạch học, lớp phủ. Chúng không trực tiếp học ảnh raster hay từng pixel. Bộ dữ liệu có 186 dòng, 93 mỗi lớp: train 130, validation 20, test 36. [Manifest](../../data/processed/r3500_cmorph_v1/manifest.json), [schema](../../models/r3500_cmorph_v1/feature_schema.json).

| Khía cạnh | Logistic Regression (LR) | Random Forest (RF) |
|---|---|---|
| Cách học | Một hệ số cho mỗi biến, cộng thành logit rồi qua sigmoid | Nhiều cây chia dữ liệu bằng các điều kiện, sau đó lấy trung bình điểm |
| Kết hợp biến | Các đóng góp cộng dồn trên logit | Điều kiện ở nhánh sau phụ thuộc các nhánh trước, biểu diễn được tương tác |
| Khi đầu vào thay đổi | Điểm thay đổi liên tục | Mỗi cây thay đổi theo ranh giới chia; điểm RF là trung bình các cây |
| Thế mạnh | Xu hướng tương đối đơn giản, nhất quán | Quan hệ phi tuyến và tương tác phức tạp |
| Hạn chế chính | Có thể bỏ sót tương tác nếu chưa tạo biến tương tác | Các nhóm sau phân nhánh cần đủ dữ liệu để ước lượng đáng tin |

Bảng tóm tắt cơ chế từ [tài liệu LR](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression) và [tài liệu RF](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html), áp dụng vào cấu hình bên dưới.

### LR: cộng các đóng góp rồi chuyển thành điểm

Pipeline chuẩn hóa bằng `StandardScaler`, chỉ fit trên train, rồi học `LogisticRegression(C=1, max_iter=2000)`. Cấu hình mặc định dùng phạt L2 để hạn chế hệ số quá lớn. [Mã huấn luyện](../../region_experiment.py), [tài liệu LR](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html).

Với đặc trưng đã chuẩn hóa $z_j$, LR tính:

$$
s=b+\sum_{j=1}^{48}w_jz_j,\qquad p=\frac{1}{1+e^{-s}}.
$$

Mỗi biến đóng góp vào tổng logit theo trọng số học được; điểm biến thiên trơn theo đầu vào. Cấu hình này không thêm tích tương tác, nên tác động lên logit của một biến không tự đổi theo biến khác. Tuy nhiên, điểm sau sigmoid vẫn phi tuyến. Cơ chế và regularization của LR được mô tả trong [tài liệu chính thức](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression).

### RF: nhiều chuỗi câu hỏi rồi lấy trung bình

RF hiện dùng **200 cây**, `max_depth=10`, `min_samples_leaf=3`. Mỗi cây học từ mẫu bootstrap, lấy có hoàn lại từ train; tại mỗi nút, cây xét một tập con đặc trưng ngẫu nhiên để chọn phép chia. Pipeline cũng chuẩn hóa đầu vào cho RF. [Mã huấn luyện](../../region_experiment.py), [tài liệu RF](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html).

Ví dụ **giả định để minh họa, không phải quy tắc trích từ cây đã học**:

```text
slope_mean > A?
├─ Không → sang một nhánh
└─ Có → rain_24h_mm > B?
          ├─ Không → lá có điểm thấp hơn
          └─ Có → lá có điểm cao hơn
```

Nhờ chia tiếp trong từng nhánh, cây biểu diễn được tương tác: mưa có thể mang ý nghĩa khác ở các nhóm độ dốc. Một cây ước lượng điểm từ tỷ lệ lớp dương trong lá; RF lấy trung bình điểm của 200 cây, không đơn thuần đếm số cây trả nhãn 1. Điểm thay đổi khi mẫu đi qua ranh giới các nhánh. [Tài liệu `predict_proba`](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html#sklearn.ensemble.RandomForestClassifier.predict_proba).

## Kết quả thực tế

| Chỉ số | LR | RF |
|---|---:|---:|
| Validation AP, 20 mẫu | 0,635124 | 0,682222 |
| Test AP, 36 mẫu | 0,870007 | 0,600268 |
| Test ROC-AUC | 0,861111 | 0,691358 |
| Test precision | 0,720000 | 0,514286 |
| Test recall | 1,000000 | 1,000000 |
| Test F1 | 0,837209 | 0,679245 |
| Test dự đoán dương | 25/36 | 35/36 |

Nguồn: [validation.json](validation.json), [test.json](test.json). Số dự đoán dương bằng FP + TP trong ma trận nhầm lẫn.

RF được chọn trước khi xem test vì **AP validation cao hơn**, dù F1 validation của LR cao hơn. Mỗi mô hình có ngưỡng riêng, tối đa hóa F1 validation; khi hòa, chọn ngưỡng lớn nhất. Selection và ngưỡng là hai quyết định riêng. [Trainer](../../region_experiment.py), [hàm `_threshold` và `metrics`](../../src/landslide_research/model.py).

## Vì sao RF test kém LR trong lần chạy này?

**Quan sát chắc chắn:** ở ngưỡng đã chọn, cả hai nhận đúng 18 mẫu dương, nhưng RF báo dương nhầm 17 mẫu đối chứng, LR báo nhầm 7. Vì vậy RF có precision và F1 thấp hơn. AP được tính trực tiếp từ điểm, không dùng ngưỡng phân lớp: ngưỡng RF thấp không giải thích được khoảng cách AP 0,600 so với 0,870. RF còn xếp hạng dương/đối chứng kém hơn LR trên test này. [Kết quả test](test.json), [cách tính chỉ số](../../src/landslide_research/model.py).

**Các giải thích hợp lý, chưa được chứng minh là nguyên nhân:**

- **Ít quan sát so với độ linh hoạt.** Với 130 dòng train và 48 biến, phân nhánh có thể dựa vào nhóm ít mẫu. Nhiều cây giảm biến động do từng cây, nhưng bootstrap không tạo thêm quan sát thực địa độc lập. Giới hạn độ sâu và kích thước lá giúp kiểm soát độ phức tạp, không bảo đảm khái quát tốt.
- **Quan hệ tổng thể có thể phù hợp với LR hơn.** Nếu tín hiệu chủ yếu cộng dồn và tương đối ổn định giữa vùng, LR có thể học hữu ích hơn các nhánh cục bộ. Đây là giả thuyết diễn giải kết quả, chưa phải kết luận về quan hệ vật lý.
- **Validation nhỏ và khác biệt không gian có thể làm thứ hạng đổi.** Chỉ 20 mẫu validation và 36 mẫu test khiến kết quả nhạy với thành phần mẫu. Một lần chia chưa đủ chứng minh RF luôn kém hay xác định mức độ overfit. Không có kết quả train trong báo cáo này để kết luận chênh lệch train–test.

Các giả thuyết trên dựa trên [quy mô dữ liệu](../../data/processed/r3500_cmorph_v1/manifest.json) và [cấu hình mô hình](../../region_experiment.py). LR cũng có thể overfit; RF có thể tốt hơn khi dữ liệu hỗ trợ các tương tác. Kết quả hiện tại chỉ cho thấy LR khái quát tốt hơn trên **tập test cụ thể này**.

## Giới hạn diễn giải và trạng thái hiện tại

Nhãn 0 là **pseudo-absence**, không phải xác nhận chắc chắn không sạt lở. Điểm phân biệt inventory với đối chứng không được mặc nhiên hiểu là xác suất rủi ro thực tế đã hiệu chuẩn. [Phạm vi dữ liệu và đánh giá](test.json).

**Mô hình đang được chọn vẫn là RF**, theo AP validation đã chốt trước test. Báo cáo này không đổi selection, ngưỡng, dữ liệu hay model artifact; không dùng kết quả test để tự động chọn lại mô hình. [Selection hiện tại](../../models/r3500_cmorph_v1/feature_schema.json).
