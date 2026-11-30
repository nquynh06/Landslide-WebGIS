# Nghiên cứu ML trượt lở gần đây: bằng chứng và giới hạn

Ngày chốt tài liệu: **30/11/2026**. Phạm vi đối chiếu: Landslide-WebGIS, bốn tỉnh theo địa giới cũ Lai Châu–Điện Biên–Sơn La–Yên Bái, 12 raster tĩnh ở 250 m, 374 bản ghi địa danh chưa có tọa độ; chưa xét mưa. Đây là ghi chú nghiên cứu, chưa phải quy trình huấn luyện.

Các mục dưới phân biệt số liệu tác giả công bố với nhận xét của người đọc. AUC giữa các bài không phải bảng xếp hạng: vùng nghiên cứu, độ phân giải, chất lượng inventory, mẫu âm và cách chia dữ liệu khác nhau.

## 1. Văn Yên: bộ mẫu nhỏ, sát địa bàn

**Van Anh Tran, Thanh Dong Khuc, Xuan Quang Truong, An Binh Nguyen, Truong Thanh Phi (2024).** *Application of potential machine learning models in landslide susceptibility assessment: A case study of Van Yen district, Yen Bai province, Vietnam*. Quaternary Science Advances 14, 100181; online **16/03/2024**, DOI [10.1016/j.qsa.2024.100181](https://doi.org/10.1016/j.qsa.2024.100181). Đã đọc toàn văn [bản tác giả đăng](https://www.researchgate.net/publication/379030127_Application_of_potential_machine_learning_models_in_landslide_susceptibility_assessment_A_case_study_of_Van_Yen_district_Yen_Bai_province_Vietnam).

| Nội dung | Kết quả kiểm chứng |
|---|---|
| Nhãn, lưới | 302 điểm thực địa + 52 điểm Sentinel-1, kiểm tra thực địa/Google Earth; 12,5 m. |
| Biến | 13: elevation, slope, aspect, plan/profile curvature, TWI, lithology, khoảng cách fault/road/river, LULC, rain, NDVI. |
| Chia mẫu | Train 248 dương + 248 âm. Cách chọn âm, chia không gian: chưa thấy mô tả đủ để tái lập. |
| Mô hình, test | RF/GB/SVM: AUC 0,883/0,861/0,815. RF accuracy 0,796; sensitivity 0,714; specificity 0,877. |

**Nhận xét:** khảo sát thiên về ven đường; chưa chứng minh khả năng tổng quát không gian. Table 2 suy ra test 105 dương/106 âm, khiến tổng dương 353 khác inventory 354. Không tự sửa số liệu. [Toàn văn, §2.2, §3.4, Table 2](https://www.researchgate.net/publication/379030127_Application_of_potential_machine_learning_models_in_landslide_susceptibility_assessment_A_case_study_of_Van_Yen_district_Yen_Bai_province_Vietnam).

## 2. Miền Trung: đối chứng LR/RF/XGB và spatial holdout

**Quang-Viet Nguyen, Viet-Huong Do Thi, Hong-Tinh Nguyen Thi, Thanh-Hoan Nguyen, Duy-Phien Tran (2026).** *Interpretable Machine Learning for Regional-Scale Landslide Susceptibility Modeling in Central Vietnam*. Natural Hazards Research; online **17/10/2026**, accepted journal pre-proof, DOI [10.1016/j.nhres.2026.10.005](https://doi.org/10.1016/j.nhres.2026.10.005). Đọc các mục phương pháp/kết quả được lập chỉ mục từ nhà xuất bản; mở trực tiếp bị 403.

| Nội dung | Kết quả kiểm chứng |
|---|---|
| Mẫu, biến | 466 dương + 466 âm; 13 biến ở 30 m: địa hình, đất/đá, fault/river density, LULC, NDVI. |
| Âm | Ngẫu nhiên ngoài buffer 120 m; loại nước/sông/built-up. |
| Split | Lưới 25×25 khoảng theo longitude/latitude, không phải cạnh block 25 km; mục tiêu 70/30, thực tế 73,9/26,1. Tuning 3-fold trong train, chưa xác nhận spatial. |
| Test | LR/RF/XGB AUC 0,901/0,951/0,970; XGB accuracy 0,915, F1 0,912. |

**Nhận xét:** số split 346+121 dương, 343+122 âm không khớp 466/466. FR-encoding biến phân loại chưa rõ chỉ fit trên train: cần kiểm tra rò rỉ nhãn. Khoảng cách train–test gần nhất trung bình 4,98 km, tối thiểu 0,39 km; không phải buffer cố định 5 km. [§3.2–3.4; Table 2](https://doi.org/10.1016/j.nhres.2026.10.005).

## 3. Tây Bắc: đánh giá theo block, nhãn có hình học

**Tran Trung Hieu, Łukasz Pawlik, Pham Van Tien, Nguyen Cong Quan (2026).** *Evaluating spatiotemporal variations in landslide susceptibility in Northwest Vietnam*. International Journal of Environmental Science and Technology 23, 719; **28/10/2026**, DOI [10.1007/s13762-026-07535-0](https://doi.org/10.1007/s13762-026-07535-0). Đã đọc toàn văn.

| Nội dung | Kết quả kiểm chứng |
|---|---|
| Địa bàn, nhãn | Than Uyên–Mường La–Mù Cang Chải; polygon 2017/2018/2023 từ Planet 5 m/Google Earth; một phần UAV/thực địa. Loại vùng tích tụ. |
| Mẫu | Inventory: 1741+1234+1239 polygon; âm công bố 4210, ngẫu nhiên cách polygon ≥400 m. |
| Biến | 12 ở 30 m: elevation/slope/aspect/profile curvature/TWI, river density, road/fault distance, lithology; rain/LULC/NDVI theo thời gian. |
| Split, model | LR/RF/XGB; outer spatial 10-fold, thử block 1–10 km, chọn 3 km; inner 5-fold tuning. |
| Kết quả | XGB ROC-AUC 0,845–0,870; PR-AUC 0,848–0,868; còn đánh giá Brier/ECE. |

**Nhận xét:** chưa xác nhận inner folds là spatial. Chọn block theo kết quả làm con số 3 km phụ thuộc nghiên cứu. Tổng polygon 4214 khác số âm 4210. Mưa nằm ngoài phạm vi hiện tại của dự án. [Methods; Results](https://link.springer.com/article/10.1007/s13762-026-07535-0).

## 4. Kentucky: mẫu âm dễ có thể làm đẹp AUC

**Jinshun Duan, Peng Zuo, Zeyu Zhou, Weijie Wang, Haize Yu, Huiting Guo, Zihao Zhao, Jiming Jin (2026).** *A New Negative-Sample Construction Strategy for Landslide Susceptibility Mapping*. Land 15(10), 1778; **23/09/2026**, DOI [10.3390/land15101778](https://doi.org/10.3390/land15101778). Đã đọc toàn văn.

| Nội dung | Kết quả kiểm chứng |
|---|---|
| Mẫu | Kentucky, Mỹ; 3087 dương/3087 âm để so môi trường; huấn luyện dùng 1225 dương có ngày và 1225 âm. |
| Âm | So âm địa hình thoải với PU-bagging + hard negatives. |
| Biến, model | 8 biến tĩnh liên tục + lithology; mưa/TWSA chuỗi thời gian; dual-branch, đối chứng LR/RF/HistGradientBoosting. |
| Split | Grid 10×10; test theo block; inner spatial 5-fold. Test 65 dương/263 âm. |
| AUC | Âm truyền thống/tái tạo: regular test 0,961/0,881; hard-negative 0,786/0,823; slope-matched 0,659/0,752. |

**Nhận xét:** AUC cao nhất không đồng nghĩa bền vững nhất. Kết quả phụ thuộc thiết kế âm; pseudo-absence chưa phải ổn định được xác minh. Chỉ vận dụng cảnh báo phương pháp, không sao chép nhánh thủy văn vào bộ dữ liệu tĩnh. [Data; §4.4–4.5; Tables 2–3](https://www.mdpi.com/2073-445X/15/10/1778).

## Diễn giải riêng cho dữ liệu dự án

Đây là suy luận phục vụ dự án, không phải kết quả thực nghiệm của các bài trên:

- **374 địa danh chưa đồng nghĩa 374 mẫu dương hợp lệ.** Cần biết địa danh chỉ đúng vết trượt hay chỉ đúng xã; nhiều bản ghi có thể là một sự kiện hoặc rơi vào cùng ô 250 m. Sai số định vị lớn hơn ô làm nhãn điểm không đáng tin.
- Không có trượt lở được ghi nhận chỉ là **chưa quan sát thấy**, chưa chứng minh không trượt. Không thể biến toàn bộ raster ngoài 374 bản ghi thành âm chắc chắn.
- Kích thước buffer 120 m, 400 m hay block 3 km là thiết lập nghiên cứu cụ thể. Ở lưới 250 m và địa danh chưa định vị, không có cơ sở áp dụng nguyên xi.
- LR và RF là đối chứng có căn cứ từ các nghiên cứu; XGB là ứng viên cần so trên cùng nhãn và cùng vùng giữ lại. Các bài không xác lập một thuật toán thắng mọi vùng.
- Với bộ mẫu cân bằng dương/âm do người nghiên cứu tạo, đầu ra chưa tự động là xác suất trượt lở thực ngoài thực địa. Cần tách khả năng phân hạng không gian khỏi dự báo thời điểm/ngày xảy ra.
- Các giá trị AUC nêu trên chỉ mô tả nghiên cứu tương ứng; không phải mục tiêu cam kết cho Landslide-WebGIS. Chất lượng định vị, độc lập giữa các tập và khả năng quan sát inventory có ý nghĩa quyết định trước khi so thuật toán.
