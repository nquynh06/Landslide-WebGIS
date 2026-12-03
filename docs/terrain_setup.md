# Địa hình quantized-mesh từ DEM của nhóm

## Dữ liệu và mô hình biểu diễn

DEM 250 m trong PostGIS dùng cho trích biến GIS/model. Để hiển thị, tạo một bản dẫn xuất từ chính GeoTIFF nguồn thành **quantized-mesh-1.0**: các lưới tam giác ở nhiều mức chi tiết, chia tile theo quadtree. Cesium tải các tile cần thiết khi di chuyển/zoom. Đây là bề mặt cao độ 2.5D hiển thị trong không gian 3D; không mô tả thể tích hoặc nhiều tầng tại cùng vị trí.

Việc tạo tiles không chỉnh file DEM gốc, PostGIS hoặc model. Lưới tam giác được phủ ảnh nền khi render; giao diện hiện không có chế độ vẽ riêng các cạnh tam giác (wireframe). GeoServer WMS là lớp ảnh riêng, không thay thế terrain này.

## 1. Tạo tiles một lần khi DEM thay đổi

Cần Docker Desktop chạy **Linux containers**, và Python có `osgeo/GDAL`. Máy hiện tại dùng QGIS Python. Docker chỉ cần trong lúc tạo tiles, không cần để chạy terrain server sau đó. Công cụ dùng [CTB có hỗ trợ quantized-mesh](https://github.com/tum-gis/cesium-terrain-builder-docker), được ghim theo digest trong script.

Mở PowerShell tại thư mục gốc `Landslide-WebGIS`:

```powershell
$terrainDocker = (Get-Command docker -ErrorAction Stop).Source
& $terrainDocker info --format '{{.OSType}}'
# Kết quả phải là linux. Nếu lỗi, bật Docker Desktop và chờ Engine chạy.
& 'C:/Program Files/QGIS 4.2.3/bin/python-qgis.bat' `
  backend/scripts/build_quantized_terrain.py `
  --dem '../QGIS/ie402/dem_4provinces_utm48_250m.tif' `
  --output data/terrain/dem `
  --max-zoom 11 `
  --docker $terrainDocker
```

Thay đường dẫn QGIS/DEM nếu cài ở nơi khác. Python đã có GDAL và Docker trên PATH có thể gọi trực tiếp `python backend/scripts/build_quantized_terrain.py` với các tham số trên, bỏ `--docker`. Lần đầu Docker có thể tải image công cụ từ registry.

Script chuyển **bản sao hiển thị** sang EPSG:4326, nội suy bilinear và lấp NoData trên bản sao trước khi tạo mesh; CTB không xử lý NoData trực tiếp. Vùng ngoài AOI trong bản sao có cao độ nội suy, không dùng làm dữ liệu phân tích. CRS dọc/giá trị cao độ kế thừa từ DEM, không áp dụng chuyển datum cao độ. Mức zoom cao hơn không làm tăng độ chính xác gốc 250 m.

Kết quả:

```text
data/terrain/
└── dem/
    ├── layer.json
    ├── build-report.json
    ├── 0/0/0.terrain
    ├── 0/1/0.terrain
    └── ... các tile đến mức 11
```

`layer.json` phải có `"format": "quantized-mesh-1.0"`. `build-report.json` ghi checksum DEM, số tile và số pixel NoData xử lý ở bản sao. Dữ liệu sinh ra nằm trong `.gitignore`; máy khác phải tạo hoặc nhận bộ tiles riêng.

**Không chạy lại vào thư mục đã có.** Script từ chối ghi đè. Khi đổi DEM, tạo bộ mới, ví dụ `--output data/terrain/dem-v2`, rồi đổi URL FE sang `/tilesets/dem-v2` sau khi kiểm tra.

## 2. Bật terrain mỗi lần sử dụng

Nếu máy đã có `data/terrain/dem/layer.json`, bỏ qua bước tạo. Từ thư mục gốc repo, mở terminal riêng:

```powershell
python backend/scripts/serve_terrain_tiles.py --tileset-root data/terrain --port 8001
```

`--tileset-root` trỏ tới **thư mục cha của `dem`**, không trỏ vào `dem`. Giữ terminal mở. Script chỉ dùng thư viện chuẩn Python; server đọc metadata/tile thật, giữ nguyên thông tin availability/normals và chỉ gửi gzip header khi tile thực sự được nén. Không tự tạo tile heightmap thay cho mesh bị thiếu.

Trong `frontend/.env.local` (hoặc `.env` nếu chưa có file local), đặt:

```dotenv
VITE_CESIUM_TERRAIN_URL=http://127.0.0.1:8001/tilesets/dem
```

`.env.local` ưu tiên hơn `.env`. Restart `npm run dev` sau khi sửa cấu hình, rồi tải lại trang. Mỗi lần dùng terrain local cần **3 tiến trình BE, FE, terrain server**; GeoServer/PostgreSQL chạy riêng nếu dùng. Không tạo lại tiles mỗi lần khởi động.

## 3. Kiểm tra

1. Mở [metadata local](http://127.0.0.1:8001/tilesets/dem/layer.json), kiểm tra format là `quantized-mesh-1.0`.
2. Từ `frontend/`, chạy kiểm tra tích hợp bằng Cesium thật:

   ```powershell
   node tests/live-terrain.mjs
   ```

   Kiểm tra phải trả `source: local`, giải mã hai root tile và các tile trong vùng nghiên cứu thành `QuantizedMeshTerrainData`, có cao độ hữu hạn. Lệnh này kiểm tra dữ liệu/HTTP; không kiểm tra GPU.
3. Mở FE, kiểm tra nguồn cao độ hiển thị local; zoom gần và nghiêng camera. FE đang phóng đại cao độ **2,5 lần** cho dễ nhìn. Nếu đang ở chế độ nhẹ do WebGL, cao độ tạm tắt; tải lại trang để thử chế độ đầy đủ.

Nếu tắt terrain server hoặc URL sai, FE thử Esri; nếu Esri cũng lỗi thì dùng địa cầu không có cao độ. Vì có fallback, nhìn thấy núi chưa đủ chứng minh đang dùng DEM local: kiểm tra nguồn hiển thị và request tới cổng 8001.

## 4. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Docker pipe / Engine unavailable | Bật Docker Desktop, kiểm tra `docker info` trước khi tạo |
| Không tìm được `docker` khi dùng QGIS Python | Truyền `--docker $terrainDocker` như lệnh mẫu |
| `Output already exists` | Dùng lại bộ hiện có hoặc chọn thư mục phiên bản mới |
| `layer.json` trả 404 | Kiểm tra `data/terrain/dem/layer.json` tồn tại và root server là `data/terrain` |
| Có metadata nhưng tile 404 | Kiểm tra đã chép đủ toàn bộ bộ tiles, gồm cả hai root tile |
| Vẫn hiện Esri | Kiểm tra server 8001, `.env.local`, rồi restart FE |
| WebGL bị gián đoạn | Dùng chế độ nhẹ; khi đó cao độ bị tắt. Xem [kiểm tra render FE](../frontend/README.md#regression-checks) |

Định dạng được mô tả trong [đặc tả quantized-mesh của Cesium](https://github.com/CesiumGS/quantized-mesh).
