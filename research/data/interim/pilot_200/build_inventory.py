import csv
import hashlib
import json
import math
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RAW = ROOT / 'Landslide-WebGIS/research/data/raw/sat-lo-nui-tay-bac-expanded-2026-11-30.json'
records = json.loads(RAW.read_text(encoding='utf-8'))
assert len(records) == 503
reviews = {}

def reviewed(ids, query, result, note='Chưa thấy kết quả khớp bản/đoạn đường; không dùng tâm xã hoặc kết quả tìm kiếm tổng quát.'):
    for i in ids:
        reviews[i] = dict(query=query, result=result, note=note)

# Các lượt tra trên Google Earth trong trình duyệt ChatGPT, 30/11–01/12/2026.
# Những hàng cùng mô tả tuyến/địa danh được tra theo cụm, không phải 200 sự kiện độc lập.
reviewed([1], 'Cô Lô Hồ, Tà Tổng, Mường Tè, Lai Châu', 'Nhà văn hóa bản cô lô hồ', 'Chỉ tìm được nơi cư trú của nạn nhân; nguồn nói đường đi nương ở xã Tà Tổng, không xác nhận sạt tại bản Cô Lô Hồ.')
reviewed([2], 'Nậm Há 1, Noong Hẻo, Sìn Hồ, Lai Châu', 'Noong Hẻo Commune People\'s Committee; Trường THCS Noong Hẻo')
reviewed([3], 'Nà Cuổi, Căn Co, Sìn Hồ, Lai Châu', 'Nà Cuổi, Nam Ma, Lai Chau')
reviewed([4], 'Ha Chá, Tủa Sín Chải, Sìn Hồ, Lai Châu', 'Tua Sin Chai; Tủa Sín Chải; Sì cha chải')
reviewed([5], 'Phúc Than, Than Uyên, Lai Châu', 'Than Uyen; Đồi Sam Sẩu xã Phúc Than; Trạm kiểm lâm Xã Phúc Than, Bản sắp ngụa')
reviewed([6,36], 'Pắc Ta, Tân Uyên, Lai Châu', 'Pac Ta, Lai Chau', 'Earth chỉ trả địa danh cấp xã; chưa xác nhận lý trình QL32/ĐT134.')
reviewed([7,18,29], 'Trung Chải, Nậm Nhùn, Lai Châu', 'Trạm y tế xã Trung Chải; Chợ huyện Nậm Nhùn')
reviewed([8], 'Nậm Pậy, Tà Ghênh, Lai Châu', 'Nậm Pây, Phong Tho; Nam Tam; Nam Hang', 'Tên/địa bàn kết quả chưa đủ khớp tuyến Tà Ghênh – Nậm Pậy.')
reviewed([9], 'Cửa khẩu Ma Lù Thàng, Lai Châu', 'Cửa khẩu Quốc tế Ma Lù Thàng')
reviewed([10], 'Pô Tô, Huổi Luông, Phong Thổ, Lai Châu', 'Pu Tô, Huổi Luông, Phong Tho, Lai Chau')
reviewed([11], 'Lùng Cù, Lùng Thàng, Sìn Hồ, Lai Châu', 'Lùng Thàng, Ma Quai, Nam Tam, Lai Chau')
reviewed([12], 'Nậm Cầy, Xà Dề Phìn, Sìn Hồ, Lai Châu', 'Đồi Chè Cổ Thụ Sà Dê Phìn; Đỉnh Cát Chùa Sì')
reviewed([13,19,40], 'Pa Tần, Sìn Hồ, Lai Châu', 'Pa Tan, Lai Chau', 'Chỉ có địa danh cấp xã; chưa định vị đoạn QL12/lý trình trong nguồn.')
reviewed([14], 'Sáng Tùng, Tả Ngảo, Sìn Hồ, Lai Châu', 'TRƯỜNG mầm non Sáng Tùng, Tủa Sín Chải, Lai Châu')
reviewed([15], 'Sín Chải, Mù Sang, Phong Thổ, Lai Châu', 'Sín Chải, Khong Lao, Lai Chau')
reviewed([16], 'Nhóm 1, Vàng Ma Chải, Phong Thổ, Lai Châu', 'Thuỷ điện Vàng Ma Chải; Đồn biên phòng Vàng Ma Chải')
reviewed([17], 'Nậm Lằn, Tá Bạ, Mường Tè, Lai Châu', 'Muong Te, Lai Chau', 'Kết quả cấp huyện/khu vực, không khớp bản Nậm Lằn hay đoạn đường.')
reviewed([20], 'Nùng Nàng, Bản Giang, Tam Đường, Lai Châu', 'Trạm y tế xã Nùng Nàng; Bản nà Tăm; Lùng Thàng')
reviewed([21], 'Thèn Thầu, Khun Há, Tam Đường, Lai Châu', 'Nhà Văn Hoá Thèn Thầu, Thenf Thầu, Khun Há, Lai Châu')
reviewed([22], 'Đường vào thác Tác Tình, Lai Châu', 'Tác Tình Waterfall; Đường vào thác Tác Tình, Lai Châu', 'Chưa đối chiếu được đường bê tông nội đồng bản Thác Tình với đường vào thác Tác Tình; chưa chọn thẻ điểm phù hợp.')
reviewed([23,42,80,81,82], 'Can Tỷ 2, Ma Quai, Sìn Hồ, Lai Châu', 'Can tỷ 2, Hồng Thu, Lai Châu')
reviewed([24,33], 'Dào San, Phong Thổ, Lai Châu', 'Dao San, Lai Chau', 'Địa danh cấp xã, chưa có mốc lý trình ĐT132; không dùng tâm xã.')
reviewed([25], 'Ma Li Pho, Phong Thổ, Lai Châu', 'Pờ Mã Hồ; Trạm y tế xã ma ly pho; Phong Tho')
reviewed([26,28,39], 'Lê Lợi, Nậm Nhùn, Lai Châu', 'Trạm Lê Lợi - Nậm Nhùn, QL12, Phiêng Ban, Lê Lợi, Lai Châu', 'Kết quả trên QL12; nguồn là ĐT127, chưa xác nhận điểm đầu/lý trình tương ứng; chỉ lưu tham chiếu.')
reviewed([27,43], 'Làng Mô, Sìn Hồ, Lai Châu', 'Đèo Làng Mô, Tua Sin Chai, Lai Chau')
reviewed([30], 'Hồ Thầu, Tam Đường, Lai Châu', 'Dù lượn Tam Đường, Bản Sì Thâu Chải, Tả Lèng', 'Địa điểm du lịch khác tên bản Hồ Thầu; không dùng làm tọa độ lán nương.')
reviewed([31,38,41,46,47,71,72], 'Gia Tè, Mù Cả, Mường Tè, Lai Châu', 'Gia Tè, Mù Cả, Mu Ca, Lai Chau')
reviewed([32,73,75], 'Xi Nế, Mù Cả, Mường Tè, Lai Châu', 'bản Xi Nê, Mù Cả, Mu Ca, Lai Chau')
reviewed([34], 'Sín Chải, Sì Lờ Lầu, Phong Thổ, Lai Châu', 'Sín Chải, Sì Lở Lầu, Si Lo Lau, Lai Chau')
reviewed([35,44,88], 'Hua Cuổi, Nậm Cuổi, Sìn Hồ, Lai Châu', 'Hứa Cuổi; Thác Hua Cuổi', 'Chưa xác định lý trình ĐT133; biến thể Hua Cuổi/Hứa Cuổi cần đối chiếu.')
reviewed([48], 'Nậm Mở, Tà Mung, Than Uyên, Lai Châu', 'Cánh Đồng Mường Than; Chợ phiên Nậm Pắt; Công Ty Cổ Phần Thủy Điện Nậm Mở')
reviewed([49], 'Chế Hạng, Khoen On, Than Uyên, Lai Châu', 'Trạm y tế xã Khoen On; People\'s Committee of Khoen On Commune')
reviewed([37], 'Chu Va, Sơn Bình, Tam Đường, Lai Châu', 'Chu Va, Sơn Bình, Binh Lu, Lai Chau')
reviewed([74,84], 'Cầu kính Rồng Mây, Tam Đường, Lai Châu', 'Rong May Glass Bridge, QL4D; Binh Lu, Lai Chau')
reviewed([50,51,52,53,54,69,70,85], 'Nậm Ban, Nậm Nhùn, Lai Châu', 'Chợ huyện Nậm Nhùn; Thủy điện Nậm Ban 1', 'Tra cụm QL4H theo mốc xã Nậm Ban của hàng 70; không tìm được mốc đường đủ chắc cho các lý trình, không gán chung tọa độ huyện.')
reviewed([55,56,57,58,59,60], 'Quốc lộ 279D, Lai Châu', 'Quốc lộ 279D / QL279D', 'Earth trả điểm tuyến tại 21.6145584, 103.9348947; không chứng minh được đoạn km15–27 tại Lai Châu nên loại tọa độ.')
reviewed([62,63,64,65,66,67,68], 'Km172 quốc lộ 279, Than Uyên, Lai Châu', 'Quốc lộ 279 / QL279', 'Điểm Earth trả 22.3124177, 105.2157098 nằm sai vùng Than Uyên; loại, không nội suy lý trình từ điểm này.')
reviewed([76], 'Bản Bo, Tam Đường, Lai Châu', 'Ban Bo, Lai Chau', 'Earth chỉ có địa danh xã Bản Bo; không xác định đoạn QL32 giáp Phúc Khoa.')
reviewed([77], 'Thủy điện TA PÁO HỒ 1A', 'Thủy điện TA PÁO HỒ 1A, Sì Lở Lầu, Lai Châu')
reviewed([78], 'Nà Khum, Bản Hon, Tam Đường, Lai Châu', 'Bản Thẳm Ecolodge; Tam đường; Nam Tam')
reviewed([79], 'Thân Thuộc, Tân Uyên, Lai Châu', 'Chom chăng; Tan Uyen; Trường THCS Xã Thân Thuộc')
reviewed([83], 'Bản Thèn Sín, Tam Đường, Lai Châu', 'bản Thèn Sín, Lai Châu, Lai Chau')
reviewed([89], 'Sắp Ngụa, Mường Than, Lai Châu', 'Bản sắp ngụa, Mường Than, Lai Châu')
reviewed([90], 'Sà Hồ, Pa Ủ, Mường Tè, Lai Châu', 'bản Sà Hồ, Pa Ủ, Pa U, Lai Chau')
reviewed([91], 'Bản Pa Ủ, Mường Tè, Lai Châu', 'bản Ư Ma; bản Pa Mu')
reviewed([86,87], 'Nậm Tăm, Sìn Hồ, Lai Châu', 'Sin Ho, Lai Chau', 'Kết quả khác địa điểm cần tìm, không định vị lý trình ĐT135.')
reviewed([92], 'Nà Hỳ, Nậm Pồ, Điện Biên', 'Nà Hỳ, Na Hy, Dien Bien', 'Có mốc bản Nà Hỳ nhưng nguồn chỉ nói xã Nà Hỳ và đường km16+900; chưa liên hệ được mốc bản với đoạn đường.')
reviewed([93,99], 'Hồng Sọt, Búng Lao, Mường Ảng, Điện Biên', 'Hồng Sọt, Búng Lao, Bung Lao, Dien Bien')
reviewed([94], 'Bản Bánh, Chiềng Sinh, Tuần Giáo, Điện Biên', 'bản Bánh, Chiềng Sinh, Chieng Sinh, Dien Bien')
reviewed([95], 'Nà Khuyết, Chà Cang, Nậm Pồ, Điện Biên', 'bản Nà Khuyến, Muong Cha', 'Tên Nà Khuyết/Nà Khuyến chưa được chứng minh tương đương, không gán tọa độ.')
reviewed([96,113,124,125,126], 'Chà Nưa, Nậm Pồ, Điện Biên', 'Bản Du Lịch Cộng Đồng Nà Sự; Nậm Tin; Cổng chào Nậm Pồ', 'Tra cụm QL4H Chà Nưa/Phìn Hồ; chưa xác định các lý trình riêng, không dùng các bản lân cận thay thế.')
reviewed([100], 'Cầu Pa Tần, Điện Biên', 'Pa Tần Bridge, Unnamed Road, Mường Chà, Điện Biên')
reviewed([101], 'Huổi Toóng 2, Huổi Lèng, Mường Chà, Điện Biên', 'Huổi Toòng, Huổi Lèng, Muong Tung, Dien Bien')
reviewed([102,151], 'Phiêng Đất B, Nậm Nèn, Mường Chà, Điện Biên', 'Phiêng Đất B, Pa Ham, Dien Bien')
reviewed([103,104,105,106], 'Tây Trang, Na Ư, Điện Biên', 'Tay Trang, Na Ư, Điện Biên District, Dien Bien')
reviewed([109,137], 'Co Ngựu, Mường Mùn, Tuần Giáo, Điện Biên', 'Bản Co Ngựu Xã Mường Mùn Huyện Tuần Giáo, Bản Co Ngựu, Mường Mùn, Điện Biên')
reviewed([114], 'Nhà Văn hóa Bản Co Hắm, Điện Biên', 'Nhà Văn hóa Bản Co Hắm, bản Cáy, Nà Tấu, Điện Biên')
reviewed([115], 'Bản Sẳng, Ngối Cáy, Mường Ảng, Điện Biên', 'bản Sáng, Ngối Cáy, Na Tau, Dien Bien', 'Sẳng/Sáng chưa chứng minh là cùng bản; lưu ứng viên, chưa gán tọa độ sự kiện.')
reviewed([116], 'Bản Búng, Búng Lao, Mường Ảng, Điện Biên', 'bản Búng, Búng Lao, Bung Lao, Dien Bien')
reviewed([117], 'Mường Báng, Tủa Chùa, Điện Biên', 'bản Báng 2, Mường Báng, Tua Chua, Dien Bien', 'Chưa liên hệ được bản Báng 2 với Km5+850 ĐT144; không lấy điểm bản thay cho lý trình chưa biết.')
reviewed([118], 'Bản Chan 1, Mường Đăng, Mường Ảng, Điện Biên', 'Nậm Chan 1, Mường Đăng, Na Tau, Dien Bien')
reviewed([119], 'Tổ dân phố 8, Mường Ảng, Điện Biên', 'Cửa hàng tạp hoá Phương Kiên; LPBank Mường Ảng')
reviewed([120], 'Tổ dân phố 23, Him Lam, Điện Biên Phủ', 'Tổ 3 phường him lam; Ecotourism destinations Him Lam', 'Kết quả tổ 3 không phải tổ 23; không gán nhầm.')
reviewed([121], 'Đèo Tằng Quái, Mường Ảng, Điện Biên', 'Đèo Tằng Quái, Na Tau, Dien Bien')
reviewed([122,127,128], 'Huổi Lèng, Mường Chà, Điện Biên', 'Huổi Toòng; Bản Huổi Lếch; Huổi Linh', 'Chưa có mốc xác định các lý trình QL12 tại Huổi Lèng.')
reviewed([123], 'Ma Thì Hồ, Mường Chà, Điện Biên', 'Đèo Ma Thi Hồ, QL12, Mường Tùng, Điện Biên', 'Kết quả trên QL12, nguồn yêu cầu QL4H; không dùng làm tọa độ km12 QL4H.')
reviewed([129,135,153,154,155,156,157,170,171], 'Sính Phình, Tủa Chùa, Điện Biên', 'Sinh Phinh, Dien Bien', 'Chỉ tìm được địa danh cấp xã; chưa định vị riêng lý trình ĐT140, không dùng tâm xã.')
reviewed([130,136,138,144,145,147,148,149,150,152], 'Quốc lộ 6, Điện Biên', 'Quốc lộ 6 / QL6', 'Earth trả điểm tuyến 21.0452684, 104.3467248, không thuộc các lý trình Điện Biên cần tìm; loại.')
reviewed([131], 'Tìa Dình 2, Tìa Dình, Điện Biên', 'Chua ta; thủy điện sông mã 2')
reviewed([132], 'Trại Bò, Na Son, Điện Biên', 'bản Bó, Na Son, Dien Bien', 'Trại Bò và bản Bó chưa chứng minh là cùng nơi; không gán tọa độ.')
reviewed([133], 'Háng Giống, Pu Nhi, Điện Biên', 'Pu Nhi')
reviewed([134], 'Háng Pú Xi, Xa Dung, Điện Biên', 'Háng Pu Si, Phì Nhừ, Xa Dung, Dien Bien')
reviewed([139], 'Cáng Phình, Sính Phình, Điện Biên', 'Cáng Phình, Lao Xả Phình, Sin Chai, Dien Bien')
reviewed([140], 'Tù Cha, Tủa Thàng, Điện Biên', 'Tua Thang; Tủa Thàng; Đề Chu')
reviewed([141], 'Hồng Ngài, Tủa Thàng, Điện Biên', 'Huổi Ngài; Từ Ngài', 'Tên khác Hồng Ngài, không tự coi Huổi Ngài là cùng thôn.')
reviewed([142], 'Hoa Ban, Tủa Thàng, Điện Biên', 'Tua Thang; Tà Hồi Tráng; Tạp Hoá Thu Thành')
reviewed([143,146], 'Đèo Huổi Lóng, Điện Biên', 'Huổi Lóng, Huổi Só, Tua Thang, Dien Bien', 'Earth trả bản Huổi Lóng ở Huổi Só/Tủa Thàng, không phải mốc đèo QL6 tại km408–409; loại.')
reviewed([158], 'Bản Phìn Hồ, Si Pa Phìn, Điện Biên', 'Si Pa Phin')
reviewed([159], 'Huổi Só, Tủa Chùa, Điện Biên', 'Trạm Y tế xã Huổi Só, huyện Tủa Chùa, Tủa Thàng, Điện Biên', 'Chưa liên hệ được trạm y tế với Km64+720 đường Tả Phìn – Huổi Só; chỉ tham chiếu.')
reviewed([160], 'Phi Dinh 1, Sính Phình, Điện Biên', 'Phi Dinh 1, Sính Phình, Sinh Phinh, Dien Bien')
reviewed([161], 'Thôn II, Sính Phình, Điện Biên', 'Sính Phình 2; thôn 2, Sin Chai; Phi Dinh 2', 'Nhiều thôn mang số 2, chưa đủ căn cứ chọn đúng thôn II.')
reviewed([162], 'Đông Phi 2, Tủa Chùa, Điện Biên', 'Đông Phi 2, Mường Báng, Tua Chua, Dien Bien')
reviewed([163], 'Co Phát, Tủa Chùa, Điện Biên', 'Co Phát, Mùn Chung, Tuần Giáo District, Dien Bien', 'Kết quả thuộc huyện Tuần Giáo cũ, khác Tủa Chùa trong nguồn; loại.')
reviewed([164], 'Háng Tây, Tìa Dình, Điện Biên', 'Tia Dinh', 'Chưa xác định Háng Tây/Huổi Va A/Đoàn Kết; không dùng tâm xã.')
reviewed([165], 'Ủy ban nhân dân xã Pú Xi, Điện Biên', 'Pu Xi Commune People\'s Committee, Mường Mùn, Điện Biên')
reviewed([166], 'Hua Mức, Mường Mùn, Điện Biên', 'Hua Mức, Mường Mùn, Muong Mun, Dien Bien')
reviewed([167], 'Huổi Chan 2, Mường Pồn, Điện Biên', 'Huổi Chan 2, Muong Pon, Dien Bien')
reviewed([168], 'Cầu Pa Phông, Tủa Thàng, Điện Biên', 'Cầu treo Pa Phông, Tủa Thàng, Điện Biên')
reviewed([169], 'Pê Răng Ky, Tủa Thàng, Điện Biên', 'Pê Răng Ky, Huổi Só, Tua Thang, Dien Bien')
reviewed([172], 'Đung Giàng, Hồng Ngài, Bắc Yên, Sơn La', 'Hang A Phủ; Nhà máy thủy điện Hồng Ngài')
reviewed([173], 'Nặm Tấu, Chiềng Khay, Quỳnh Nhai, Sơn La', 'Nậm Tấu, Chiềng Khay, Muong Chien, Son La')
reviewed([174], 'Nà Mùn, Chiềng Khay, Quỳnh Nhai, Sơn La', 'Khu Nà Mùn - Dự án trồng Mắc Ca - LVSL, Mường Chiên, Sơn La')
reviewed([175], 'Nhà văn hoá bản khóp, Mường Giôn, Sơn La', 'Nhà văn hoá bản khóp, Mường Giôn, Sơn La')
reviewed([176], 'Nhà văn hóa Bản Xa, Mường Giôn, Sơn La', 'Nhà văn hóa Bản Xa, Mường Giôn, Sơn La')
reviewed([177], 'Nhà văn hóa bản Giôn, Mường Giôn, Sơn La', 'Nhà văn hóa bản giôn, Mường Giôn, Sơn La')
reviewed([178], 'Nà Mạt, Mường Giôn, Quỳnh Nhai, Sơn La', 'Bản nà mạt Mường giôn Sơn la, Mường Giôn, Sơn La')
reviewed([179], 'Bản Tôm, Nậm Ét, Quỳnh Nhai, Sơn La', 'Bến Phà Nậm Ét; Nhà Văn Hoá Bản Cà Pống')
reviewed([180], 'Xe Ngoài, Chiềng Ơn, Quỳnh Nhai, Sơn La', 'Bến Xe Khách Quỳnh Nhai; Púa Xe Chiềng Bằng')
reviewed([181], 'Nà Xá 2, Quang Huy, Phù Yên, Sơn La', 'Bản úm 2 xã huy thượng; Thị Trấn Quang Huy')
reviewed([182], 'Búng Lay, Hát Lót, Mai Sơn, Sơn La', 'Chợ Hát Lót; Lucky Lẩu Nướng Hát Lót; Hát Lay')
reviewed([183], 'Bản 428, Hát Lót, Mai Sơn, Sơn La', 'Chợ Hát Lót; Bản Ngò Hén')
reviewed([184], 'Nà Un, Nà Ớt, Mai Sơn, Sơn La', 'Nà ớt; Bản Nà Ớt')
reviewed([185], 'Há Sét, Nà Ớt, Mai Sơn, Sơn La', 'Nà ớt; Bản Nà Ớt; Nà Ớt Bridge')
reviewed([186], 'Xà Vịt, Nà Ớt, Mai Sơn, Sơn La', 'Nà ớt; Bản Nà Ớt; Vịt Bản Chiềng Mai')
reviewed([187], 'Búa Bon, Mường Sại, Quỳnh Nhai, Sơn La', 'Bến thuyền Búa Bon, Mường Sại, Sơn La')
reviewed([188], 'Huổi Khi, Mường Lạn, Sốp Cộp, Sơn La', 'Huổi Liếng; Huổi Lân; Huổi Cốp; Huoi Khang')
reviewed([189], 'Ta Lát, Mường Cai, Sông Mã, Sơn La', 'Muong La; Muong Lam; Trường PTDTBTTHCS Mường Cai')
reviewed([190], 'Huổi Co, Mường Cai, Sông Mã, Sơn La', 'Huổi Côi, Nà Ngựu, Song Ma, Son La', 'Ứng viên Huổi Côi khác tên và xã Mường Cai trong nguồn; loại tọa độ.')
reviewed([191], 'Co Bay, Mường Cai, Sông Mã, Sơn La', 'Bản cang chiềng khoong; Trường PTDTBTTHCS Mường Cai')
reviewed([192], 'Co Chàm, Lóng Luông, Vân Hồ, Sơn La', 'Bản Co Lóng; bản Lóng Luông; Trung tâm Y tế xã Lóng Luông')
reviewed([193], 'Trạm kiểm soát biên phòng Bua Hin, Sơn La', 'Trạm kiểm soát biên phòng Bua Hin, Mường Hung, Sơn La')
reviewed([194], 'Bua Xá, Mường Hung, Sông Mã, Sơn La', 'Most trees Muong Hung History; Bản Huổi Bua')
reviewed([195], 'Văn Cơi, Mường Cơi, Phù Yên, Sơn La', 'Muong Coi, Son La', 'Chỉ có xã Mường Cơi, không có bản Văn Cơi; không dùng tâm xã.')
reviewed([196], 'Sào Và, Nà Nghịu, Sông Mã, Sơn La', 'Sao Va, Nà Ngựu, Song Ma, Son La')
reviewed([197], 'Nà Hin, Nà Nghịu, Sông Mã, Sơn La', 'Nà Hin, Nà Ngựu, Song Ma, Son La')
reviewed([198], 'Pơ Nang, Tân Hợp, Mộc Châu, Sơn La', 'Pơ Nang, Tân Hợp, Tan Yen, Son La')
reviewed([199], 'Suối Chanh, Tân Hợp, Mộc Châu, Sơn La', 'Suối Chanh, Tân Hợp, Tan Yen, Son La')
reviewed([200], 'Nhà văn hóa bản khoa, Mường Khoa, Bắc Yên, Sơn La', 'Nhà văn hóa bản khoa, Tạ Khoa, Sơn La')
reviewed([97,98,108,111,112], 'Quốc lộ 4H, Điện Biên', 'khối 4, tt. Mường Ảng, Muong Ang, Dien Bien', 'Earth trả khối 4, không phải QL4H; không đủ mốc định vị các lý trình nguồn.')
reviewed([107], 'Đường tỉnh 150, Mường Chà, Điện Biên', 'Muong Cha; Trụ Sở Liên Cơ huyện Mường Chà')
reviewed([45], 'Km41+800 đường tỉnh 129, Sìn Hồ, Lai Châu', 'Lai Chau Province Police; Cửa hàng OCCOP; Sở Khoa học và Công nghệ', 'Kết quả tại thành phố Lai Châu, không khớp đoạn ĐT129; loại.')
reviewed([61], 'Km333+300 quốc lộ 32, Lai Châu', 'Connection error; Refresh data Reload', 'Hai lượt Earth báo lỗi kết nối cho truy vấn này; chưa có kết quả định vị.')
reviewed([110], 'Km180 quốc lộ 12, Điện Biên', 'Sở Xây dựng tỉnh Điện Biên; Mốc giới số 0; Cầu Lai Hà')
assert set(reviews) == set(range(1,201))

points = {}
references = {}
def point(ids, lat, lon, place, radius, level='village', note='', plus=''):
    for i in ids:
        points[i] = dict(lat=lat, lon=lon, place=place, radius=radius, level=level, note=note, plus=plus)

# Tọa độ được đọc từ URL khung nhìn sau khi Earth mở thẻ địa danh.
# POI có Plus Code hiển thị được giải mã ở dưới; tuyệt đối không dùng tâm danh sách kết quả.
point([3],22.19758725,103.438822,'Nà Cuổi',3000,note='Earth ghi Nam Ma, nguồn ghi Căn Co; cần đối chiếu địa giới cũ/mới. Đây chỉ là mốc bản.')
point([9],22.60615994,103.16567424,'Cửa khẩu Quốc tế Ma Lù Thàng',2000,'road_corridor','Mốc cửa khẩu, nguồn là trạm kiểm soát Km1; chưa xác định chính xác trạm/vết sạt.', 'J547+9X')
point([10],22.55174035,103.19397921,'Pu Tô',4000,note='Nguồn ghi Pô Tô; dùng bản Pu Tô làm mốc gần đúng, chưa định vị bốt thu phí.')
point([11],22.35649565,103.3213949,'Lùng Thàng',10000,'road_corridor','Mốc đầu khu vực Lùng Thàng; chưa truy vết đường đến Lùng Cù.')
point([14],22.272643,103.3007567,'TRƯỜNG mầm non Sáng Tùng',3000,note='Mốc trường mang tên bản; Earth ghi Tủa Sín Chải, nguồn ghi Tả Ngảo, cần rà địa giới.',plus='78F2+382')
point([15],22.61403065,103.33244565,'Sín Chải',3000,note='Earth ghi Khong Lao, nguồn ghi Mù Sang; giữ ghi chú địa giới cũ/mới.')
point([18,29],22.4140753,103.1893089,'Trạm y tế xã Trung Chải',15000,'road_corridor','Mốc trong xã Trung Chải; QL4H Km336+950/970 chưa được khớp trên ảnh. Bán kính rộng, không phải điểm vết sạt.', 'C57Q+JPM')
point([21],22.2190183,103.6293973,'Nhà Văn Hoá Thèn Thầu',5000,'road_corridor','Tham chiếu bản Thèn Thầu trên mô tả tuyến; chưa khớp Km7+850–7+900.', '6J9H+JQ2')
point([23,42],22.4329125,103.3486449,'Can tỷ 2',5000,'road_corridor','Hàng 42 nêu Can Tỷ 2 ở Km17+340; dùng làm mốc cho khoảng Km17 ĐT129. Hàng 23 ghi xã Phìn Hồ khác Ma Quai; cần kiểm tra.', 'C8MX+5C')
point([80,81,82],22.4329125,103.3486449,'Can tỷ 2',10000,'road_corridor','Tham chiếu khu vực Km17+340 của hàng 42; các lý trình Km13+400–13+770 cách khoảng 4 km theo tên tuyến, chưa khớp trắc dọc/lý trình. Không nội suy tọa độ.', 'C8MX+5C')
point([27,43],22.25469676,103.23962429,'Đèo Làng Mô',10000,'road_corridor','Mốc đèo/bản Làng Mô, chưa khớp lý trình ĐT128.')
point([31,38,41,46,47,71,72],22.47159745,102.43214615,'Gia Tè',15000,'road_corridor','Hàng 38 nêu bản Gia Tè tại Km196+050 QL4H. Các hàng khác chỉ dùng chung mốc đoạn tuyến; độ lệch lý trình tối đa khoảng 10 km, chưa xác minh trên ảnh.')
points[38]['radius']=5000
points[41]['radius']=6000
points[46]['radius']=8000
points[47]['radius']=6000
point([32,73,75],22.52563925,102.4782157,'bản Xi Nê',7000,'road_corridor','Hàng 73 nêu bản Xi Nế tại Km218+750 QL4H; mốc Xi Nê dùng cho cụm Km217–219, chưa định vị từng vết sạt.')
point([34],22.75641535,103.3159877,'Sín Chải, Sì Lở Lầu',3000)
point([37],22.3524175,103.70115285,'Chu Va',4000,'road_corridor','Mốc bản Chu Va, chưa khớp Km87+750–87+860 QL4D.')
point([44],22.12707535,103.5184407,'Hứa Cuổi',5000,'road_corridor','Nguồn ghi Hua Cuổi, Earth ghi Hứa Cuổi; ứng viên tên gần giống trong Nậm Cuổi, cần xác nhận trước khi dùng phân tích.')
point([74],22.3723777,103.7575047,'Rong May Glass Bridge',3000,'road_corridor','Nguồn mô tả gần cầu kính Rồng Mây; đây là mốc cầu, không phải điểm khởi phát.', '9QC5+X2')
point([84],22.3723777,103.7575047,'Rong May Glass Bridge',15000,'road_corridor','Dùng cùng mốc QL4D của hàng 74 ở Km85+700; hàng 84 ở Km76+650 chênh khoảng 9 km lý trình. Bán kính rộng, chưa khớp đường thực tế.', '9QC5+X2')
point([77],22.7610625,103.3443125,'Thủy điện TA PÁO HỒ 1A',2000,'reported_worksite','Mốc công trình, chưa xác định vị trí mái dốc/khối trượt trong công trường.', 'Q86V+CP')
point([83],22.4518868,103.45977545,'bản Thèn Sín',5000,'road_corridor','Mốc bản Thèn Sin; chưa khớp Km1+350 ĐT131.')
point([89],22.02217521,103.9320689,'Bản sắp ngụa',4000,'road_corridor','Mốc bản Sắp Ngụa; chưa khớp Km156+300 QL279.', '2WCJ+VRG')
point([90],22.58495935,102.6909149,'bản Sà Hồ',3000,note='Nguồn ghi Xà Hồ, Earth ghi Sà Hồ; biến thể tên cần xác nhận.')
point([93,99],21.5468024,103.3109343,'Hồng Sọt, Búng Lao',5000,'road_corridor','Đã chọn Hồng Sọt thuộc Búng Lao; loại ứng viên cùng tên ở Ẳng Cang. Hai lý trình nguồn khác nhau, chưa xác định quan hệ/đổi lý trình.')
point([94],21.5311542,103.36896655,'bản Bánh, Chiềng Sinh',4000,'road_corridor','Mốc bản, chưa khớp Km11+300 QL279.')
point([100],22.0288024,102.7477992,'Pa Tần Bridge',5000,note='Dùng cầu mang tên Pa Tần làm mốc khu vực bản, chưa xác định nhà/vị trí bị vùi lấp.',plus='2PHX+G4F')
point([101],21.8908896,103.13089375,'Huổi Toòng',4000,note='Nguồn ghi Huổi Toóng 2, Earth chỉ ghi Huổi Toòng; chưa xác định phân bản số 2.')
point([102,151],21.86294245,103.2894767,'Phiêng Đất B',5000,'road_corridor','Mốc bản Phiêng Đất B, cụm Km436 QL6; cần đối chiếu địa giới Nậm Nèn/Pa Ham và lý trình.')
point([103,104,105,106],21.22858185,102.9159737,'Tay Trang, Na Ư',7000,'road_corridor','Mốc địa danh Tây Trang ở Na Ư; chưa xác định riêng các vết sạt Km108+920–110+710. Không dùng làm 4 mẫu vị trí độc lập.')
point([109,137],21.7605221,103.3319898,'Bản Co Ngựu',5000,'road_corridor','Mốc bản Co Ngựu, cụm Km421 QL6; chưa xác định riêng hai năm/sự kiện.', 'Q86J+6Q5')
point([114],21.5852159,103.2190158,'Nhà Văn hóa Bản Co Hắm',3000,note='Mốc nhà văn hóa; Earth ghi bản Cáy/Nà Tấu, nguồn ghi Ngối Cáy; cần rà địa giới.',plus='H6P9+3JJ')
point([116],21.51247015,103.3405137,'bản Búng',3000)
point([118],21.58244335,103.17310095,'Nậm Chan 1',3000,note='Nguồn ghi bản Chan 1, Earth ghi Nậm Chan 1 thuộc Mường Đăng; cần xác nhận biến thể tên.')
point([121],21.52817305,103.1737491,'Đèo Tằng Quái',5000,'road_corridor','Mốc đèo, chưa khớp riêng Km43+210 QL279.')
point([134],21.2714192,103.2784795,'Háng Pu Si',3000,note='Nguồn Háng Pú Xi, Earth Háng Pu Si thuộc Phì Nhừ/Xa Dung; cần xác nhận biến thể tên và địa giới.')
point([139],21.9894123,103.29017395,'Cáng Phình',7000,'road_corridor','Mốc một đầu tuyến Đèo Gió – Bản Phô – Cáng Phình; Earth ghi Lao Xả Phình/Sin Chai, nguồn ghi Sính Phình, cần kiểm tra địa giới và Km16+450.')
point([160],21.87946065,103.3283365,'Phi Dinh 1',5000,'village_cluster','Nguồn chỉ ghi Phi Dinh; Earth có Phi Dinh 1 và 2. Dùng Phi Dinh 1 làm mốc cụm, chưa xác nhận thôn/đường cụ thể.')
point([162],21.8696435,103.3413076,'Đông Phi 2',5000,'village_cluster','Nguồn ghi Đông Phi; Earth có Đông Phi 1 và 2. Dùng mốc cụm Đông Phi 2, không gán thành điểm sạt chính xác.')
point([165],21.751805,103.2580135,'Pu Xi Commune People\'s Committee',7000,'road_corridor','Mốc cuối đường QL6 đi trụ sở UBND Pú Xi cũ; chưa định vị điểm hỏng trên đường.', 'Q725+P6C')
point([166],21.7758204,103.3005166,'Hua Mức',7000,'road_corridor','Mốc một đầu tuyến Hua Mức – Hát Láu, chưa tìm điểm sạt cụ thể.')
point([167],21.6005198,103.05334575,'Huổi Chan 2',4000,'road_corridor','Mốc bản, chưa xác định đoạn đường liên bản bị sạt.')
point([168],22.0584182,103.4244527,'Cầu treo Pa Phông',7000,'road_corridor','Mốc đầu đường cầu Pa Phông – trung tâm thôn Cộng Hòa; chưa xác định điểm sạt trên tuyến.', '3C5F+9Q')
point([169],22.08915905,103.41074465,'Pê Răng Ky',5000,'road_corridor','Mốc cụm Pê Răng Ky, chưa xác định đường nối cụm Căn Hồ.')
point([173],21.8726205,103.71144175,'Nậm Tấu',3000,note='Nguồn ghi Nặm Tấu; Earth ghi Nậm Tấu, Chiềng Khay.')
point([174],21.9367008,103.6271696,'Khu Nà Mùn - Dự án trồng Mắc Ca - LVSL',5000,note='Mốc khu Nà Mùn, không phải vết sạt/nhà bị tác động.',plus='WJPG+MVM')
point([175],21.8175962,103.657989,'Nhà văn hoá bản khóp',3000,note='Nguồn ghi Khốp, Earth ghi khóp; mốc nhà văn hóa bản.',plus='RM95+25')
point([176],21.7981993,103.6596369,'Nhà văn hóa Bản Xa',3000,plus='QMX5+7VC')
point([177],21.7886948,103.6634773,'Nhà văn hóa bản giôn',3000,plus='QMQ7+F9H')
point([178],21.7305817,103.7084809,'Bản nà mạt Mường giôn Sơn la',3000,plus='PPJ5+69')
point([187],21.6023213,103.6824236,'Bến thuyền Búa Bon',4000,note='Dùng bến thuyền mang tên bản làm mốc, chưa xác định nhà/vết sạt.',plus='JM2J+WXF')
point([193],20.887646,103.8715884,'Trạm kiểm soát biên phòng Bua Hin',4000,note='Mốc trong khu vực Bua Hin, chưa xác định nhà/vết sạt.',plus='VVQC+3J')
point([196],21.09314885,103.75720025,'Sao Va',3000,note='Nguồn Sào Và/Nà Nghịu, Earth Sao Va/Nà Ngựu; cần đối chiếu tên cũ.')
point([197],21.0722066,103.73509875,'Nà Hin',3000,note='Earth ghi Nà Ngựu, nguồn Nà Nghịu; cần đối chiếu địa giới/tên cũ.')
point([198],21.0295519,104.5879984,'Pơ Nang',3000)
point([199],21.01907665,104.63477615,'Suối Chanh',3000)
point([200],21.2060677,104.2977433,'Nhà văn hóa bản khoa',3000,note='Mốc nhà văn hóa bản Khoa; Earth ghi Tạ Khoa, nguồn Mường Khoa, cần rà địa giới.',plus='674X+C3H')

references[1]=dict(lat=22.3673938,lon=102.6193582,place='Nhà văn hóa bản cô lô hồ',plus='9J89+XP5')
references[26]=references[28]=references[39]=dict(lat=22.0985256,lon=103.1685992,place='Trạm Lê Lợi - Nậm Nhùn trên QL12',plus='35X9+CC9')
references[92]=dict(lat=21.81246015,lon=102.76216515,place='Nà Hỳ',plus='')
references[115]=dict(lat=21.5775945,lon=103.19904335,place='bản Sáng, Ngối Cáy',plus='')
references[117]=dict(lat=21.8442713,lon=103.35287335,place='bản Báng 2',plus='')
references[123]=dict(lat=21.8517646,lon=103.1226228,place='Đèo Ma Thi Hồ trên QL12',plus='V42F+P25')
references[159]=dict(lat=22.03904,lon=103.434597,place='Trạm Y tế xã Huổi Só',plus='2CQM+JR9')

ALPHABET='23456789CFGHJMPQRVWX'
RESOLUTIONS=(20,1,.05,.0025,.000125)
def decode_displayed_plus(short,lat,lon):
    # Khôi phục prefix của Plus Code ngắn từ tâm khung nhìn cùng thẻ địa danh.
    yy,xx=lat+90,lon+180
    encoded=''
    for step in RESOLUTIONS:
        a,b=math.floor(yy/step+1e-10),math.floor(xx/step+1e-10)
        encoded+=ALPHABET[a]+ALPHABET[b]
        yy-=a*step
        xx-=b*step
    missing=8-short.index('+')
    code=encoded[:missing]+short.replace('+','')
    yy,xx=-90.,-180.
    for i,step in enumerate(RESOLUTIONS):
        yy+=ALPHABET.index(code[2*i])*step
        xx+=ALPHABET.index(code[2*i+1])*step
    height=width=RESOLUTIONS[-1]
    for ch in code[10:]:
        height/=5
        width/=4
        index=ALPHABET.index(ch)
        yy+=(index//4)*height
        xx+=(index%4)*width
    yy+=height/2
    xx+=width/2
    assert abs(yy-lat)<.1 and abs(xx-lon)<.1, (short,lat,lon,yy,xx)
    return yy,xx

for p in list(points.values())+list(references.values()):
    if p.get('plus'):
        p['lat'],p['lon']=decode_displayed_plus(p['plus'],p['lat'],p['lon'])

# Trạm biên phòng Bua Hin nằm ngoài polygon địa giới hiện có. Giữ làm ứng viên,
# không đưa mốc này vào cặp longitude/latitude của vụ sạt.
references[193]=points.pop(193)
reviews[193]['note']='Mốc Trạm kiểm soát biên phòng Bua Hin nằm ngoài polygon địa giới trong lớp GIS hiện có; có thể là sai lệch biên giới/định vị POI, chưa đủ căn cứ nhận là vị trí sạt. Chỉ lưu tham chiếu.'

def inside_ring(x,y,ring):
    inside=False
    previous=ring[-1]
    for current in ring:
        x1,y1=previous[:2]
        x2,y2=current[:2]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1:
            inside=not inside
        previous=current
    return inside

district_data=json.loads((ROOT/'QGIS/ie402/district.geojson').read_text(encoding='utf-8'))
def district_at(lon,lat):
    for feature in district_data['features']:
        geom=feature['geometry']
        polygons=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
        for rings in polygons:
            if inside_ring(lon,lat,rings[0]) and not any(inside_ring(lon,lat,r) for r in rings[1:]):
                prop=feature['properties']
                return prop.get('Province',''),prop.get('District','')
    return '', ''

rows=[]
def normalized_name(value):
    value=value.lower().replace('đ','d')
    return ''.join(c for c in unicodedata.normalize('NFD',value) if c.isalnum())

for i,rec in enumerate(records[:200],1):
    assert rec['stt']==i
    r=reviews[i]
    p=points.get(i)
    ref=p or references.get(i)
    notes=r['note'] if not p else p['note']
    if p:
        notes+=' Tọa độ là mốc tham chiếu gần đúng, không phải vết sạt đã xác minh. '
        notes+='Sai số là bán kính thao tác ước lượng, chưa kiểm định bao phủ; không có mức tin cậy thống kê. '
    notes+=' Chưa rà soát trùng địa điểm/sự kiện; site_id và event_id để trống, không coi mỗi hàng là một mẫu độc lập.'
    gp,gd=district_at(p['lon'],p['lat']) if p else ('','')
    if p:
        assert normalized_name(gp)==normalized_name(rec['tinh']), (i,rec['tinh'],gp,gd)
    row=dict(record_id=rec['record_id'],source_stt=i,province=rec['tinh'],reported_time=rec['thoi_gian'],
        location_text=rec['dia_diem'],description=rec['dien_bien'],sources=json.dumps(rec['nguon'],ensure_ascii=False),
        longitude=round(p['lon'],6) if p else '',latitude=round(p['lat'],6) if p else '',
        location_quality='approximate' if p else 'unresolved',uncertainty_m=p['radius'] if p else '',
        site_id='',event_id='',process_type='unknown',location_role='unknown',eligible_for_primary_model='False',
        label=1,label_source='reported_inventory_unverified',review_notes=notes.strip(),
        coordinate_level=p['level'] if p else 'unresolved',
        coordinate_method=('google_earth_displayed_plus_code' if p.get('plus') else 'google_earth_place_view_center') if p else '',
        uncertainty_basis='estimated_working_radius_not_validated' if p else 'not_estimated_without_location',
        matched_place=p['place'] if p else r['result'],google_earth_query=r['query'],
        google_earth_url='https://earth.google.com/web/search/'+quote(r['query'],safe=''),
        review_status='approximate_needs_validation' if p else ('search_connection_error' if i==61 else 'searched_unresolved'),
        reference_longitude=round(ref['lon'],6) if ref else '',reference_latitude=round(ref['lat'],6) if ref else '',
        reference_place=ref['place'] if ref else '',displayed_plus_code=ref.get('plus','') if ref else '',
        local_gis_province=gp,local_gis_district=gd,source_batch=rec['source_batch'],reviewed_date='2026-12-01')
    rows.append(row)

OUT.mkdir(parents=True,exist_ok=True)
csv_path=OUT/'inventory_first200_google_earth_reviewed.csv'
with csv_path.open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

# Kiểm tra lại chính file đã ghi, bảo toàn từng trường nguồn và số bản ghi.
with csv_path.open(encoding='utf-8-sig',newline='') as f:
    saved=list(csv.DictReader(f))
assert len(saved)==200 and len({r['record_id'] for r in saved})==200
for i,(row,src) in enumerate(zip(saved,records[:200]),1):
    assert int(row['source_stt'])==i
    assert row['record_id']==src['record_id']
    assert row['province']==src['tinh'] and row['reported_time']==src['thoi_gian']
    assert row['location_text']==src['dia_diem'] and row['description']==src['dien_bien']
    assert json.loads(row['sources'])==src['nguon']
    assert row['eligible_for_primary_model']=='False'
    if row['longitude']:
        assert 101<float(row['longitude'])<106 and 20<float(row['latitude'])<24
        assert int(row['uncertainty_m'])>0 and row['location_quality']=='approximate'
    else:
        assert row['latitude']=='' and row['uncertainty_m']=='' and row['location_quality']=='unresolved'

summary=dict(input_records=len(records),output_records=len(saved),
    approximate_coordinates=sum(bool(r['longitude']) for r in saved),
    unresolved_coordinates=sum(not r['longitude'] for r in saved),
    verified_landslide_initiation_points=0,eligible_for_primary_model=0,
    reference_only_records=[int(r['source_stt']) for r in saved if not r['longitude'] and r['reference_longitude']],
    statuses=dict(Counter(r['review_status'] for r in saved)),
    coordinate_levels=dict(Counter(r['coordinate_level'] for r in saved)),
    approximate_points_match_source_province_in_local_gis=True,
    local_gis_sha256=hashlib.sha256((ROOT/'QGIS/ie402/district.geojson').read_bytes()).hexdigest(),
    input_sha256=hashlib.sha256(RAW.read_bytes()).hexdigest(),
    output_sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest(),
    source_fields_preserved=True,crs='EPSG:4326',
    remaining_requirements=['Xác minh vết sạt/điểm khởi phát','Đối chiếu tên bản và địa giới cũ/mới','Định vị lý trình đường','Kiểm định sai số vị trí','Phân loại quá trình','Rà soát trùng và cấp site_id/event_id'],
    note='200 hàng được rà theo địa danh hoặc cụm tuyến trên Google Earth, không phải 200 tọa độ sạt lở đã xác minh.')
(OUT/'review_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'earth_lookup_evidence.json').write_text(json.dumps(dict(reviews=reviews,points=points,references=references),ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
print(str(csv_path))
