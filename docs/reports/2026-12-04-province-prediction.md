# Tiến độ và kiểm chứng dự đoán theo tỉnh

Plan: docs/superpowers/plans/2026-12-04-province-prediction.md

Thiết kế đã duyệt. Triển khai tại workspace hiện tại theo phạm vi người dùng cho phép; không tạo worktree, commit hoặc sửa dữ liệu hiện có.

Pre-flight: Task 1 response points includes complete prediction, features and rank; Task 2 consumes same TypeScript contract; Task 3 owns filter and focus lifecycle.

## Đã triển khai

- API `POST /api/v1/predictions/regions`: chọn ngày, một tỉnh hoặc cả bốn, 5/10/15/20 vùng; xếp hạng giảm dần trên lưới 7 km, giãn tâm ít nhất 7 km.
- `GET /api/v1/boundaries/location`: tra tỉnh/huyện từ polygon thật tại tọa độ, không tin tỉnh trên form.
- Giữ contract LR: bán kính 3.500 m, 47 biến GIS, mưa 24 giờ; trả cả features cho đánh giá thủ công.
- Pin giọt nước, vòng tròn tô nền và đường viền bám địa hình; popup neo theo camera, có đóng/mở lại và toàn bộ thông số GIS.
- Bộ lọc quét riêng, danh sách kết quả, trạng thái tải/rỗng/lỗi; abort và version guard ngăn kết quả cũ ghi đè bộ lọc mới.
- Mưa theo từng tâm vùng được gom tối đa 50 vị trí/lô, tối đa 4 HTTP request đồng thời, cache 30 phút; lỗi kết nối được thử lại tối đa hai lần, không thay mưa thiếu bằng 0.

## Kiểm thử

- `cd frontend; npm test`: **46 passed**. Script test có flag strip-types cần cho Node 22.17 tại máy này.
- `cd frontend; npm run build`: **passed** (TypeScript và Vite).
- Backend: `.venv/Scripts/python.exe -m pytest -q --ignore=tests/test_catalog.py --ignore=tests/test_database.py --ignore=tests/test_display_geometry.py --tb=short`: **66 passed, 2 skipped**. Hai test cần tập research local không có trên checkout.
- Full backend suite đã chạy: 30 test lỗi setup do database test riêng `postgres_test` chưa tồn tại, thuộc `test_catalog.py`, `test_database.py`, `test_display_geometry.py`. Không dùng database ứng dụng thay cho database test. Assertion danh sách route đã được cập nhật cho route mới và các route bản đồ hiện hữu.
- SQL tối ưu giữ kết quả vùng đối chiếu bằng hoàn toàn với SQL gốc, gồm features và coverage: **1,258 s → 0,099 s** tại vùng đo. Test pixel thiếu tile và pixel biên 613 ô chạy cho cả hai nhánh SQL: **4/4 passed**.
- Browser thật: quét Lai Chau **184/184 vùng**, nhận 5 kết quả theo limit; popup hiển thị điểm 0,9998, mưa 0,2 mm và 47 thông số. Chọn vùng khác cập nhật huyện, tọa độ, mưa và điểm; mưa 0 mm được giữ đúng.
- Browser thật: thấy pin giọt nước, vòng tròn có viền; chọn được điểm mới bên trong vòng tròn và tra đúng Muong Te, Lai Chau; bấm pin model mở lại kết quả thay vì tạo điểm thủ công; đóng popup rồi chọn lại dòng kết quả mở được popup.
- Kiểm tra trực tiếp Open-Meteo trả HTTP 200 và các ngày 04–06/12/2026. Một số lô gặp ConnectTimeout trong lần thử đầu; kiểm thử retry tái hiện lỗi rồi xác nhận trả lại đúng mưa thực tế.
- Quét dữ liệu thật cả 4 tỉnh: **809** tâm, **773** đủ dữ liệu, **36** bị loại, **20** kết quả. Khoảng cách nhỏ nhất **7.032,61 m**; điểm từ **0,9999994** xuống **0,9923502**, kiểm tra giảm dần và đủ 47 biến cho từng vùng. Thời gian **284,93 s**. Kết quả lưu ở `2026-12-04-province-prediction-live.json` và đã đọc/kiểm tra độc lập lại. Script kiểm chứng ban đầu lỗi ở bước in ngày ra JSON sau khi đã ghi kết quả; serializer đã sửa sang `jsonable_encoder`.

## Rà soát độc lập

Skill `requesting-code-review` yêu cầu reviewer riêng. Reviewer chỉ đọc code, không thay đổi workspace. Không có lỗi critical. Đã sửa cả hai phát hiện: vòng tròn không được nuốt thao tác chọn điểm gần đó (test RED→GREEN và browser thật); chọn lại cùng kết quả phải mở popup đã đóng (browser thật).

## Quyết định và giới hạn

- Quét chỉ tìm cực đại trong tập tâm lưới, theo thiết kế đã duyệt; không tuyên bố cực đại trên mọi pixel.
- Cao độ, độ dốc và các biến GIS là thống kê vùng 3,5 km, nhãn popup ghi rõ; không mô tả thành phép đo tại một pixel.
- Giữ nhánh SQL gốc cho đánh giá thủ công; nhánh crop raster tối ưu chỉ dùng khi quét nhiều vùng và đã đối chiếu contract.
- Quét bốn tỉnh có chi phí trích GIS và phụ thuộc mạng lấy mưa. Hủy trên UI là hủy chờ kết quả; phần xử lý server đã chạy có thể tiếp tục hoàn tất.
- Không sửa các thay đổi dữ liệu, model, migration, tài liệu và ảnh có sẵn của người dùng; không commit hoặc push.

Task 1: complete — API, schema, SQL và kiểm thử dữ liệu thật.
Task 2: complete — pin, bán kính, popup và kiểm thử trình duyệt.
Task 3: complete — bộ lọc, danh sách, trạng thái chờ/lỗi, kiểm thử và build.

## Cập nhật theo phản hồi: tiến trình, độ nét và popup gọn

- Thêm `POST /api/v1/predictions/regions/stream`, phản hồi NDJSON: progress, heartbeat, result hoặc error. Phần trăm theo trọng số các giai đoạn; số vùng hoàn tất lấy trực tiếp từ xử lý GIS và các lô mưa, không mô phỏng theo thời gian. Client chỉ xác nhận hoàn tất khi có result và xử lý được UTF-8 chia giữa nhiều chunk.
- Mỗi worker sở hữu một phiên DB snapshot riêng. Ngắt stream đặt cờ hủy; callback kế tiếp dừng quét và đóng phiên. Mưa chỉ đưa tối đa 4 lô vào xử lý, hủy các lô chưa chạy và không giữ phiên DB để chờ toàn bộ hàng đợi HTTP.
- Thay hiệu ứng cập nhật billboard Cesium từng frame bằng SVG DOM và CSS: pin không bị giảm nét theo framebuffer, nhấc nhẹ 3 px trong 0,3 giây và ripple 0,7 giây. Viền vùng 3,5 km chiếu tọa độ địa hình sang SVG sắc nét; giữ nguyên ngân sách framebuffer và vùng phân tích địa lý.
- Popup nền trắng, rộng 260 px, mặc định chỉ hiện vị trí, tọa độ, điểm, mưa, cao độ và ngày/bán kính. Các chỉ số còn lại và 47 biến GIS nằm trong “Hiển thị chi tiết”; khi mở có thể dùng chiều cao 350 px và cuộn nội dung.
- Popup luôn ở trên pin, có mũi tên. Chọn sát mép trên sẽ dịch góc nhìn một lần để chừa chỗ; khi người dùng tự kéo pin sát mép, popup tạm ẩn nếu không đủ chỗ thay vì đè icon.
- Rà soát độc lập không phát hiện lỗi critical. Đã sửa cả phát hiện về popup sát mép trên (3 test RED→GREEN, kiểm tra browser) và hàng đợi mưa tiếp tục chạy sau hủy (test RED→GREEN). Test đóng stream xác nhận phiên DB worker được giải phóng.
- Kiểm chứng browser thật: thanh tiến trình hiện bước kiểm tra dữ liệu ở 3%, quét Lai Chau hoàn tất 184/184 và trả 5 vùng. Popup mặc định đo 260 × 192,2 px và nằm hoàn toàn trên pin; mở chi tiết đo cao 350 px, vẫn ở trên pin. Chọn thủ công sát mép trên được reframe, popup tiếp tục ở trên icon.
- Kiểm chứng cuối: `npm test` **54 passed**; `npm run build` **passed**; backend với cùng 3 file DB-test bị loại như trên: **71 passed, 2 skipped**; `git diff --check` sạch. Các test DB riêng vẫn bị giới hạn bởi database `postgres_test` chưa có; không tạo hoặc sửa database ứng dụng.

## Chuyển chế độ 2D / 3D

- Nút chuyển ở góc phải bản đồ: 2D dùng Cesium SCENE2D, phép chiếu Web Mercator, nền OpenStreetMap và mặt phẳng không cao độ. Inverse polygon clipping giữ đúng phạm vi bốn tỉnh, gồm lỗ và các phần rời; không nhận thao tác chọn điểm trên phần ngoài vùng đã cắt.
- 3D giữ các chế độ địa hình hiện có. Thiết lập màu, nguồn nền, phóng đại và chi tiết được giữ khi chuyển qua lại. Dữ liệu dự đoán, vị trí, tỉnh/huyện và trạng thái popup thuộc lớp giao diện bên ngoài canvas nên vẫn được giữ.
- Mỗi lần chuyển giải phóng Viewer cũ trước khi tạo Viewer mới. Chờ frame đầu tiên trước khi căn camera và popup để tránh góc nhìn bị ghi đè trong lúc khởi tạo. Chuyển 2D lần đầu mở toàn vùng; điểm đã chọn được giữ trong khung nhìn cả khi thuộc tỉnh khác với ô chọn tỉnh.
- Browser thật: thấy OSM cắt theo cả bốn tỉnh; chọn điểm Sin Ho, Lai Chau tại 22.206827 N, 103.309565 E trên 2D, thấy pin, vòng 3,5 km và popup ở phía trên. Chuyển về 3D rồi 2D vẫn giữ đúng tọa độ. Chế độ địa hình một tông và phóng đại ×5 được khôi phục khi về 3D.
- Kiểm thử frontend bổ sung phép chiếu 2D thật, giữ thiết lập 3D, mask gồm lỗ/multipolygon và trạng thái nút chuyển. Tổng **57 tests passed**; build TypeScript/Vite **passed**. Không sửa backend trong thay đổi này.
