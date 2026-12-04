# Landslide-WebGIS

A 3D WebGIS prototype for relative landslide-susceptibility assessment across four provinces in northwestern Vietnam.

## Chạy dự án trên Windows

Các lệnh bên dưới dùng **PowerShell** và giả sử terminal đang mở tại thư mục gốc của repository.

### Cần cài một lần

- Python 3.12; worker model cần thêm ML và GDAL/QGIS Python theo [README backend](backend/README.md).
- Node.js 24 LTS và npm (Node 24+ để chạy bộ test FE).
- PostgreSQL có cài PostGIS và PostGIS Raster. Database phải có schema ứng dụng cùng 12 bảng raster trong `raster_data`; xem [hướng dẫn dựng database và nạp raster](database/README.md).
- Java 17 hoặc 21 và GeoServer để xem các lớp GIS qua WMS; xem bước cài bên dưới. GeoServer và PostgreSQL là dịch vụ cài/chạy riêng, không được cài bởi `pip` hoặc `npm`.

DEM, terrain tiles và GeoTIFF nguồn không đóng gói trong repo. Model LR final nằm tại `backend/models/landslide_lr.joblib`: bán kính 3.500 m, 47 GIS + `rain_24h_mm`. Chưa import GIS thì scoring unavailable. Xem [hướng dẫn QGIS → PostGIS](docs/qgis_postgis_setup.md). Địa hình theo DEM của nhóm dùng [quantized-mesh — cách tạo và chạy](docs/terrain_setup.md).

### Cài và bật GeoServer trên Windows

1. Cài [Temurin Java 17](https://adoptium.net/temurin/releases/?version=17), chọn Windows, x64, JDK, MSI. GeoServer hiện hỗ trợ Java 17/21; Java 8 không đủ cho bản mới.
2. Mở [GeoServer Stable](https://geoserver.org/release/stable/), chọn **Windows Installer** (không chọn Web Archive). Dùng bản Stable đang được hỗ trợ; không cần Tomcat riêng với bộ cài này.
3. Chạy bộ cài. Chọn đường dẫn Java 17 vừa cài, không thêm `bin`; giữ data directory mặc định; đặt tài khoản quản trị và mật khẩu riêng; giữ cổng **8080**; chọn **Run manually** cho máy phát triển.
4. Cài xong, mở **Start → GeoServer → Start GeoServer**, giữ tiến trình chạy. Nếu đã chọn **Install as a service**, bật dịch vụ GeoServer trong Windows Services thay cho chạy thủ công.
5. Mở [trang quản trị GeoServer](http://localhost:8080/geoserver) và đăng nhập bằng tài khoản đã đặt. Nếu không mở được, GeoServer chưa chạy thành công; kiểm tra log khởi động, Java và cổng 8080.

Các bước theo [tài liệu cài Windows chính thức](https://docs.geoserver.org/stable/en/user/installation/win_installer/).

**Cài/bật GeoServer chưa tự đưa dữ liệu lên bản đồ.** Sau đó tạo workspace **`landslide`**, kết nối PostGIS để publish vector, tạo GeoTIFF store cho các raster hiển thị, và bật CORS cho FE. Làm theo [hướng dẫn publish layer và kiểm tra WMS](docs/geoserver_setup.md). Import raster vào PostGIS phục vụ model không tự tạo các layer GeoServer.

| Thành phần cần chạy | Địa chỉ mặc định | Dùng cho |
|---|---|---|
| PostgreSQL/PostGIS | `localhost:5432` | Dữ liệu GIS và đầu vào model |
| FastAPI BE | `http://127.0.0.1:8000` | API, ranh giới và dự đoán |
| Vite FE | `http://127.0.0.1:5173` | Giao diện web |
| GeoServer | `http://localhost:8080/geoserver` | Các layer WMS đã publish |
| Terrain server, khi có tileset | `http://127.0.0.1:8001` | Cao độ 3D địa phương; nếu thiếu thì thử Esri |

Ranh giới tỉnh từ BE và dự đoán không phụ thuộc GeoServer. WMS không thay thế terrain 3D: ảnh DEM qua WMS là lớp ảnh, không phải tileset cao độ Cesium.

Trong FE, cuộn panel trái xuống **HIỂN THỊ ĐỊA HÌNH** để chọn OSM, **Ảnh vệ tinh · Esri World Imagery**, màu theo cao độ, địa hình một tông hoặc GLiM bề mặt; bật đường đồng mức, đổi phóng đại và màu đế. Có lựa chọn **Chi tiết / Nhẹ**, bật/tắt ánh sáng nổi địa hình và nút **Xem nghiêng** / **Nhìn từ trên** trên bản đồ. Ảnh vệ tinh cần Internet, là ảnh ghép theo đợt chụp; cao độ vẫn dùng DEM hiện tại. Đế chỉ dùng trình bày, không phải mô hình địa tầng. Xem [các chế độ hiển thị và đế khối](docs/terrain_setup.md#4-chế-độ-hiển-thị-và-đế-khối). Sau khi cập nhật phần này cần restart BE để có API đường bao và GLiM mới.

### Cài dependencies và cấu hình môi trường

Tạo môi trường Python 3.12, cài dependencies API và model. File requirements ở thư mục gốc tham chiếu `backend/requirements.txt`; dependencies frontend được cài riêng theo lockfile bằng `npm ci`.

```powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-model.txt
Push-Location frontend
npm ci
Pop-Location
```

Tạo file môi trường mẫu một lần rồi điền thông tin của máy:

```powershell
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
if (-not (Test-Path frontend\.env.local)) { Copy-Item frontend\.env.example frontend\.env.local }
notepad backend\.env
notepad frontend\.env.local
```

Trong `backend\.env`, kiểm tra `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` và `DB_PASSWORD` khớp với PostgreSQL local. `FRONTEND_ORIGINS` mặc định cho phép Vite chạy ở cổng 5173. Không chia sẻ hoặc commit các file `.env`.

Các lệnh pip trên chưa cung cấp GDAL trên Windows. Cấu hình `RESEARCH_PYTHON` và các gói worker theo [README backend](backend/README.md) trước khi chạy model. Máy hiện tại đã có `.venv312` đi kèm QGIS; dùng lệnh khởi động dành cho máy hiện tại bên dưới, không cần tạo lại môi trường hay ghi đè `.env`.

Trong `frontend\.env.local`, `VITE_API_BASE_URL` mặc định trỏ tới API local. Để dùng DEM địa phương qua terrain server ở bước chạy bên dưới, đặt:

```dotenv
VITE_CESIUM_TERRAIN_URL=http://127.0.0.1:8001/tilesets/dem
```

Để terrain server trả đúng dữ liệu, thư mục tileset phải có sẵn tại đường dẫn truyền cho `--tileset-root`. Nếu chưa có terrain tiles, để `VITE_CESIUM_TERRAIN_URL` trống; Cesium thử terrain công khai của Esri, rồi dùng địa cầu không cao độ nếu dịch vụ đó cũng lỗi.

Sau khi publish, đặt URL và **chỉ liệt kê các layer đã tồn tại** trong `frontend/.env.local`. Ví dụ khi mới publish ranh giới và DEM:

```dotenv
VITE_GEOSERVER_WMS_URL=http://localhost:8080/geoserver/wms
VITE_GEOSERVER_LAYERS=landslide:districts_4_provinces,landslide:dem_4provinces_utm48_250m
```

Cho phép CORS từ `http://localhost:5173` và `http://127.0.0.1:5173` theo [hướng dẫn GeoServer](docs/geoserver_setup.md). Chưa dùng WMS thì để hai biến này trống. Khởi động lại Vite sau khi sửa `.env.local`; file này ưu tiên hơn `frontend/.env`.

### Database

Nếu database đã có schema, dữ liệu GIS và raster PostGIS, cấu hình đúng thông tin kết nối ở `backend\.env`; **không chạy lại** lệnh tạo schema, seed hoặc import raster. Nếu database còn trống, làm theo [hướng dẫn database](database/README.md): tạo PostGIS, bật `postgis_raster`, tạo bảng nghiệp vụ và import đủ 12 raster vào `raster_data`. Chọn **một** cách khởi tạo schema (SQL hoặc Alembic), không chạy cả hai. Seed chỉ tạo dữ liệu mẫu nghiệp vụ.

### Tạo địa hình quantized-mesh từ DEM (một lần)

Để dùng địa hình của nhóm thay Esri, bật Docker Desktop (Linux containers), rồi chạy từ thư mục gốc:

```powershell
$terrainDocker = (Get-Command docker -ErrorAction Stop).Source
& 'C:/Program Files/QGIS 4.2.3/bin/python-qgis.bat' `
  backend/scripts/build_quantized_terrain.py `
  --dem 'C:\Users\admin\Downloads\important\ds402\dem_4provinces_utm48_250m.tif' `
  --output data/terrain/dem --max-zoom 11 --docker $terrainDocker
```

Máy hiện tại đã tạo bộ tiles tại `data/terrain/dem` từ DEM 250 m của nhóm. Nếu thư mục này đã có, **bỏ qua lệnh tạo**; script từ chối ghi đè. Máy mới cần file DEM và QGIS/GDAL. Docker chỉ dùng khi tạo tiles. Bước này chỉ tạo dữ liệu hiển thị, không sửa DEM nguồn/PostGIS/model. Xem [chi tiết nguồn dữ liệu, xử lý NoData và kiểm tra mesh](docs/terrain_setup.md).

### Khởi động

Đảm bảo dịch vụ PostgreSQL (và GeoServer nếu dùng WMS) đang chạy. Mở các terminal riêng tại thư mục gốc repository:

**Dùng Esri: 2 terminal BE + FE. Dùng quantized-mesh local: thêm terminal terrain, tổng 3 terminal.** Chỉ tạo tiles một lần, sau đó mỗi lần dùng chỉ bật server đọc tiles.

**Terminal 1 — API backend:**

Máy hiện tại dùng `.venv312` và DLL của QGIS; từ thư mục gốc chạy:

```powershell
Set-Location backend
& .venv312/Scripts/python.exe -c "import os,runpy; dll=os.add_dll_directory('C:/Program Files/QGIS 4.2.3/bin'); runpy.run_module('uvicorn',run_name='__main__')" app.main:app --host 127.0.0.1 --port 8000
```

Máy mới dùng `.venv` đã chuẩn bị ở trên thì chạy lệnh sau **thay cho** lệnh `.venv312`:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — terrain tiles địa phương (chỉ khi đã tạo tileset):**

```powershell
python backend\scripts\serve_terrain_tiles.py --tileset-root data/terrain --port 8001
```

Lệnh trên phục vụ `data/terrain/dem/layer.json` và các tile quantized-mesh. `--tileset-root` là thư mục cha của `dem`. Nếu tileset ở nơi khác, thay đường dẫn trong lệnh. Terrain server chỉ dùng thư viện chuẩn Python, không cần Docker/ML/GDAL lúc chạy. Giữ terminal này mở khi sử dụng bản đồ.

**Terminal 3 — giao diện web:**

```powershell
Set-Location frontend
npm run dev
```

Mở [http://localhost:5173](http://localhost:5173). Có thể kiểm tra API tại [http://localhost:8000/docs](http://localhost:8000/docs) và terrain metadata tại [http://127.0.0.1:8001/tilesets/dem/layer.json](http://127.0.0.1:8001/tilesets/dem/layer.json) khi terrain server đang chạy.

**GeoServer — chạy riêng:** mở **Start GeoServer** hoặc bật Windows Service trước khi chọn lớp WMS trên FE. Kiểm tra [WMS GetCapabilities](http://localhost:8080/geoserver/wms?service=WMS&version=1.1.1&request=GetCapabilities): phải nhận XML và có tên layer `landslide:...`. Kiểm tra ảnh thật tại **Browse Layers / Layer Preview → OpenLayers**; XML thành công chưa chứng minh layer render được. Nếu GeoServer tắt, FE có thể vẫn tải ranh giới từ BE nhưng không tải được lớp WMS.

Nếu bản đồ trắng kèm thông báo WebGL, nhấn **Tải lại bản đồ nhẹ** và xem [hướng dẫn kiểm tra FE](frontend/README.md#regression-checks). Đây là lỗi render của trình duyệt, cần kiểm tra riêng với lỗi kết nối GeoServer. Sau khi sửa code BE phải restart tiến trình nếu chạy không có `--reload`; sau đó **Ctrl+Shift+R** ở FE.

Kiểm tra backend và thử đọc raster PostGIS từ một terminal PowerShell khác:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/predictions/status'
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/v1/predictions/features' `
  -ContentType 'application/json' `
  -Body '{"longitude":103.5,"latitude":21.5}'
```

`/predictions/features` trả 47 biến GIS ở 3,5 km khi độ phủ ít nhất 90%; `/predictions` ghép mưa nhập tay hoặc mưa dự báo để chạy LR final sau khi model/runtime/GIS đều hợp lệ.

### Mưa dự báo — Open-Meteo

API đã được nối vào BE/FE, không cần cài ứng dụng hay đăng ký API key cho mục đích đồ án phi thương mại. `httpx` đã nằm trong requirements. Có thể đặt `RAINFALL_PROVIDER=open_meteo` trong `backend/.env`; để trống cũng dùng provider này.

Khởi động lại BE sau cập nhật code, mở FE và **Ctrl+Shift+R**. Chọn **Nguồn lượng mưa → Mưa dự báo · Open-Meteo**, chọn điểm/ngày; FE tự điền tổng mưa ngày UTC+7. Hỗ trợ hôm nay và hai ngày tiếp theo. Ô kết quả ghi rõ **“Sử dụng lượng mưa dự báo cho hôm nay (…)”** hoặc ngày được chọn, kèm số mm, nguồn và thời điểm lấy dữ liệu. Vẫn có chế độ nhập tay.

Xem [hướng dẫn cấu hình, kiểm tra API và sử dụng](docs/rainfall_setup.md). Mưa dự báo trên ô lưới khác với mưa CMORPH trung bình vùng 3,5 km lúc train; chất lượng khi đổi nguồn chưa được đánh giá. Dữ liệu thiếu không được tự thay bằng 0.

### Ghi chú dependencies

`requirements.txt` ở thư mục gốc cài dependencies Python của API; model dùng thêm `backend/requirements-model.txt` và worker có GDAL để chiếu tọa độ. Pixel raster được đọc bằng SQL PostGIS Raster. `npm ci` cài dependencies JavaScript chính xác theo `frontend/package-lock.json`. PostgreSQL/PostGIS, GeoServer, Java, Node.js và QGIS được cài riêng. Không cài `research/requirements-qgis.txt` vào môi trường backend. Xem [README backend](backend/README.md), [README frontend](frontend/README.md) và [README database](database/README.md).

## 1. Project Overview

Landslide-WebGIS connects QGIS-prepared GIS data, PostgreSQL/PostGIS, GeoServer, a FastAPI backend, and a React/CesiumJS frontend for Lai Chau, Dien Bien, Son La, and Yen Bai.

The backend extracts 47 GIS features from PostGIS within 3.5 km, appends required input rainfall, and scores the frozen final LR after pixel/grid/AOI verification.

## 2. Project Objectives

- Collect and preprocess geographic and environmental datasets.
- Analyze landslide-related factors using QGIS.
- Prepare terrain, geology, soil, land-cover, and distance layers in QGIS.
- Run final LR with 47 PostGIS features and supplied rainfall at 3.5 km.
- Store spatial and application data using PostgreSQL and PostGIS.
- Fetch Open-Meteo daily forecast rainfall; keep observed-rainfall database ingestion as future work.
- Develop backend services using FastAPI.
- Build an interactive 3D WebGIS interface using React and CesiumJS.
- Display the four-province study area and select a location/date for future model assessment.
- Keep rainfall observations, historical events, and official warnings clearly separate from model output.

## 3. Study Area

The initial study area consists of four provinces in Northern Vietnam:

- Lai Chau
- Dien Bien
- Son La
- Yen Bai

## 4. Methodology

The final model combines static GIS summaries with manual daily rainfall or Open-Meteo forecast input. Forecast-input performance has not been validated against the CMORPH training source.

### 4.1. Static Regional Susceptibility

QGIS supplies aligned source layers. After import, FastAPI verifies PostGIS sources, extracts 47 GIS features within 3.5 km, appends rain_24h_mm and runs the full frozen LR pipeline.

### 4.2. Rainfall and Historical Events

The API and database structures remain available for later rainfall/event ingestion. They currently contain no operational observations/events, and no rainfall thresholds or warning engine are implemented.

## 5. Technology Stack

| Component | Technology |
|---|---|
| GIS Processing | QGIS |
| Spatial Database | PostgreSQL + PostGIS |
| Backend | Python + FastAPI |
| Frontend | React |
| Web Map | CesiumJS 3D |
| Spatial Data | GeoTIFF, GeoPackage |
| Version Control | Git + GitHub |

## 6. System Architecture

The system follows a layered architecture:

1. GIS processing layer: QGIS prepares the source raster/vector layers.
2. Data layer: PostGIS stores boundaries, application metadata, and the 12 analysis rasters; GeoServer serves published map layers.
3. Backend layer: FastAPI exposes boundaries and reads raster-derived features from PostGIS.
4. Frontend layer: React/CesiumJS displays the four-province study area with clipped OpenStreetMap imagery and terrain, optional WMS overlays, and model output.

## 7. Repository Structure

- `docs/`: Project documentation and technical specifications.
- `data/`: Dataset inventory and data access information.
- `qgis/`: QGIS project files, styles, and processing resources.
- `database/`: Database schema and SQL scripts.
- `backend/`: FastAPI application.
- `frontend/`: React WebGIS application.
- `requirements.txt`: Root entry point for installing backend Python dependencies.
- `screenshots/`: Project screenshots.

## 8. Project Status

BE and FE are wired to final LR with manual rainfall and Open-Meteo daily forecast input. The local PostGIS database contains all 12 source rasters and four GIS vector layers. PostGIS-to-LR parity with supplied rainfall passed; see [verification results](docs/reports/2026-12-03-postgis-import-verification.json). This parity check does not validate forecast-input accuracy. New installations follow the QGIS import guide.

- [x] Initial study area preparation.
- [x] DEM preprocessing.
- [x] Slope derivation.
- [x] Initial geology and soil data preparation.
- [x] Road and river distance raster preparation.
- [ ] Complete input data standardization.
- [x] Package the evaluated final LR at 3.5 km with 48 inputs.
- [x] Import and validate the 12 aligned rasters in local PostGIS.
- [x] Implement PostGIS/model pixel/grid/AOI validation before enabling scores.
- [x] Implement the PostgreSQL/PostGIS schema and application migrations.
- [ ] Apply migrations and validate the application against the local PostGIS database.
- [ ] Integrate operational rainfall data and an approved warning engine (future scope).
- [x] Connect Open-Meteo forecast rainfall and label its use in prediction results.
- [x] Create the initial 3D WebGIS frontend.
- [x] Test PostGIS → features → final LR → API using supplied rainfall.

## 9. Documentation

See the [`docs/`](docs/README.md) directory for detailed project documentation.

## 10. Disclaimer

The final LR score uses GIS within 3.5 km and daily rainfall. It is not a calibrated event probability. Forecast mode fetches rainfall for the selected date; manual mode uses the entered amount.

Open-Meteo forecast inputs are labelled with their provider, day and retrieval time. The model was trained with CMORPH rainfall; performance with forecast inputs has not been evaluated. Historical-event records are not model features. The application does not issue official warnings.
