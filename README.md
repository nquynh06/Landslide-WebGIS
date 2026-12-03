# Landslide-WebGIS

A 3D WebGIS prototype for relative landslide-susceptibility assessment across four provinces in northwestern Vietnam.

## Chạy dự án trên Windows

Các lệnh bên dưới dùng **PowerShell** và giả sử terminal đang mở tại thư mục gốc của repository.

### Cần cài một lần

- Python 3.11.
- Node.js 22 LTS và npm.
- PostgreSQL có cài PostGIS và PostGIS Raster. Database phải có schema ứng dụng cùng 12 bảng raster trong `raster_data`; xem [hướng dẫn dựng database và nạp raster](database/README.md).
- GeoServer chỉ cần nếu muốn xem các lớp WMS. GeoServer và PostgreSQL là dịch vụ cài/chạy riêng, không được cài bởi `pip` hoặc `npm`.

DEM, terrain tiles và GeoTIFF nguồn không đóng gói trong repo. Model LR final nằm tại `backend/models/landslide_lr.joblib`: bán kính 3.500 m, 47 GIS + `rain_24h_mm`. Chưa import GIS thì scoring unavailable. Xem [hướng dẫn QGIS → PostGIS](docs/qgis_postgis_setup.md).

### Cài dependencies và cấu hình môi trường

Tạo môi trường Python và cài dependencies backend bằng một lệnh requirements ở thư mục gốc. File này tham chiếu `backend/requirements.txt`; dependencies frontend được cài riêng theo lockfile bằng `npm ci`.

```powershell
py -3.11 -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r requirements.txt
Push-Location frontend
npm ci
Pop-Location
```

Tạo file môi trường mẫu một lần rồi điền thông tin của máy:

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
notepad backend\.env
notepad frontend\.env.local
```

Trong `backend\.env`, kiểm tra `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` và `DB_PASSWORD` khớp với PostgreSQL local. `FRONTEND_ORIGINS` mặc định cho phép Vite chạy ở cổng 5173. Không chia sẻ hoặc commit các file `.env`.

Trong `frontend\.env.local`, `VITE_API_BASE_URL` mặc định trỏ tới API local. Để dùng DEM địa phương qua terrain server ở bước chạy bên dưới, đặt:

```dotenv
VITE_CESIUM_TERRAIN_URL=http://127.0.0.1:8001/tilesets/dem
```

Để terrain server trả đúng dữ liệu, thư mục tileset phải có sẵn tại đường dẫn truyền cho `--tileset-root`. Nếu chưa có terrain tiles, để `VITE_CESIUM_TERRAIN_URL` trống; Cesium sẽ dùng terrain công khai của Esri. GeoServer WMS là tùy chọn; khi dùng, xác nhận `VITE_GEOSERVER_WMS_URL` và `VITE_GEOSERVER_LAYERS` khớp cấu hình GeoServer, đồng thời cho phép CORS từ `http://localhost:5173` và `http://127.0.0.1:5173`.

### Database

Nếu database đã có schema, dữ liệu GIS và raster PostGIS, cấu hình đúng thông tin kết nối ở `backend\.env`; **không chạy lại** lệnh tạo schema, seed hoặc import raster. Nếu database còn trống, làm theo [hướng dẫn database](database/README.md): tạo PostGIS, bật `postgis_raster`, tạo bảng nghiệp vụ và import đủ 12 raster vào `raster_data`. Chọn **một** cách khởi tạo schema (SQL hoặc Alembic), không chạy cả hai. Seed chỉ tạo dữ liệu mẫu nghiệp vụ.

### Khởi động

Đảm bảo dịch vụ PostgreSQL (và GeoServer nếu dùng WMS) đang chạy. Mở các terminal riêng tại thư mục gốc repository:

**Terminal 1 — API backend:**

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — terrain tiles địa phương (chỉ khi đã tạo tileset):**

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\serve_terrain_tiles.py --tileset-root "C:\GISData\terrain\tilesets\terrain" --port 8001
```

Nếu tileset ở nơi khác, thay đường dẫn trong lệnh. Giữ terminal này mở khi sử dụng bản đồ.

**Terminal 3 — giao diện web:**

```powershell
Set-Location frontend
npm run dev
```

Mở [http://localhost:5173](http://localhost:5173). Có thể kiểm tra API tại [http://localhost:8000/docs](http://localhost:8000/docs) và terrain metadata tại [http://127.0.0.1:8001/tilesets/dem/layer.json](http://127.0.0.1:8001/tilesets/dem/layer.json) khi terrain server đang chạy.

Kiểm tra backend và thử đọc raster PostGIS từ một terminal PowerShell khác:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/predictions/status'
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/v1/predictions/features' `
  -ContentType 'application/json' `
  -Body '{"longitude":103.5,"latitude":21.5}'
```

`/predictions/features` trả 47 biến GIS ở 3,5 km khi độ phủ ít nhất 90%; `/predictions` nhận thêm `rain_24h_mm` để chạy LR final sau khi model/runtime/GIS đều hợp lệ.

### Ghi chú dependencies

`requirements.txt` ở thư mục gốc cài dependencies Python của backend. Trích xuất raster chạy bằng các hàm SQL PostGIS Raster trên PostgreSQL nên không cần thêm gói raster Python. `npm ci` cài dependencies JavaScript chính xác theo `frontend/package-lock.json`. Không thể cài PostgreSQL/PostGIS, GeoServer, Node.js hoặc QGIS bằng pip requirements. Không cài `research/requirements-qgis.txt` vào môi trường backend. Xem [README backend](backend/README.md), [README frontend](frontend/README.md) và [README database](database/README.md).

## 1. Project Overview

Landslide-WebGIS connects QGIS-prepared GIS data, PostgreSQL/PostGIS, GeoServer, a FastAPI backend, and a React/CesiumJS frontend for Lai Chau, Dien Bien, Son La, and Yen Bai.

The backend extracts 47 GIS features from PostGIS within 3.5 km, appends required input rainfall, and scores the frozen final LR after pixel/grid/AOI verification.

## 2. Project Objectives

- Collect and preprocess geographic and environmental datasets.
- Analyze landslide-related factors using QGIS.
- Prepare terrain, geology, soil, land-cover, and distance layers in QGIS.
- Run final LR with 47 PostGIS features and supplied rainfall at 3.5 km.
- Store spatial and application data using PostgreSQL and PostGIS.
- Keep rainfall API/database integration as future work.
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

The final model combines static GIS summaries with explicitly supplied daily rainfall; automatic rainfall services remain future work.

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

BE and FE are wired to final LR with direct rainfall input. The local PostGIS database now contains all 12 source rasters and four GIS vector layers. Live PostGIS-to-LR parity and API checks passed; see [verification results](docs/reports/2026-12-03-postgis-import-verification.json). New installations follow the QGIS import guide.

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
- [x] Create the initial 3D WebGIS frontend.
- [x] Test PostGIS → features → final LR → API using supplied rainfall.

## 9. Documentation

See the [`docs/`](docs/README.md) directory for detailed project documentation.

## 10. Disclaimer

The final LR score uses GIS within 3.5 km and supplied daily rainfall. It is not a calibrated event probability. The date describes that value; changing the date alone does not fetch or change rainfall.

Rainfall is supplied directly through rain_24h_mm. No live rainfall API is connected; historical-event records are not model features. The application does not issue official warnings.
