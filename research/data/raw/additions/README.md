# Đợt thu thập bổ sung ngày 30/11/2026

Các file ở đây lưu **134 ứng viên ban đầu**, gồm cả những hàng đã gộp hoặc có thể trùng. Bộ raw mở rộng chỉ nhận **129 hàng có `collection_status=retained`**; không nối toàn bộ thư mục này vào 374 hàng cũ.

| File | Thu thập | Giữ vào bộ mở rộng |
|---|---:|---:|
| `2026-11-30-lai-chau.json` | 35 | 33 |
| `2026-11-30-dien-bien.json` | 44 | 43 |
| `2026-11-30-son-la.json` | 22 | 22 |
| `2026-11-30-yen-bai.json` | 33 | 31 |
| **Tổng** | **134** | **129** |

Các trạng thái:

- `retained`: giữ làm bản ghi raw có nguồn; chưa xác minh tọa độ, cơ chế và tính độc lập ở cấp ô GIS.
- `merged`: gộp bảo thủ vào `merged_into`, không cộng thêm số địa điểm.
- `possible_overlap`: chưa tách chắc khỏi bản ghi liên quan trong `related_record_id`; giữ bằng chứng để rà soát, không cộng tổng mở rộng.

Mỗi hàng có thời gian theo nguồn, địa điểm, mô tả ngắn, URL, ngày đăng, mức mô tả vị trí và `dedup_note`. Không bổ sung kinh/vĩ độ ở bước này. `road_chainage` là mốc/đoạn lý trình, không đảm bảo đã đủ chính xác cho một ô 250 m; `road_segment` là tuyến/đoạn dài; `village` là cấp thôn/bản; `named_site` là công trình/vị trí có tên.

Trong từng nguồn, `verification_method=opened_page` nghĩa là đọc được nội dung trang; `indexed_text` nghĩa là đối chiếu nội dung chỉ mục tìm kiếm trong khi mở trực tiếp lỗi hoặc bị chặn. Cần kiểm tra lại nhóm chỉ mục trước khi duyệt nhãn. Không lưu toàn văn bài báo và không giả định URL sẽ luôn truy cập được.

Xem [bộ mở rộng](../sat-lo-nui-tay-bac-expanded-2026-11-30.md) và [nhật ký nguồn](../../../../docs/research/2026-11-30-inventory-expansion.md). Bộ 374 gốc giữ nguyên; tên tỉnh/xã/huyện theo thời điểm nguồn. Tất cả hàng bổ sung có `process_review=reported_landslide_needs_review`, bao gồm cả đá rơi và khối trượt chậm cần phân loại tiếp.
