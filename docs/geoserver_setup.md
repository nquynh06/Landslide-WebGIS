# Cấu hình GeoServer cho Landslide-WebGIS

Làm bước [cài Java và GeoServer trong README](../README.md#cài-và-bật-geoserver-trên-windows) trước. Hướng dẫn này dành cho cấu hình mới, không xác nhận các layer đã được publish trên máy. Giữ nguyên dữ liệu PostGIS đã import; không cần import lại để bật GeoServer.

## 1. Chọn nguồn hiển thị

| Dữ liệu | Nguồn cho GeoServer | Tên layer FE cần |
|---|---|---|
| Ranh giới huyện/tỉnh | PostGIS `public.districts_4_provinces` | `landslide:districts_4_provinces` |
| Ranh giới quốc gia | PostGIS `public.country` | `landslide:country` |
| Địa chất vector | PostGIS `public.lithology_4provinces` | Publish với Name `GLiM_4provinces_utm48` để khớp FE |
| 12 raster | Các GeoTIFF nguồn trong `QGIS/ie402`, cạnh repo | `landslide:` + tên file bỏ `.tif` |

Danh sách chính xác 12 GeoTIFF nằm trong [bảng nguồn raster](qgis_postgis_setup.md#3-import-12-raster-bằng-raster2pgsql). Ví dụ DEM là `dem_4provinces_utm48_250m.tif`, nên tên WMS là `landslide:dem_4provinces_utm48_250m`.

Trong hướng dẫn này, raster hiển thị đọc từ **GeoTIFF**, còn BE/model vẫn đọc 12 bảng **PostGIS Raster**. Hai phần cấu hình độc lập. Giữ file nguồn tại đường dẫn cố định và bảo đảm tiến trình GeoServer có quyền đọc. WMS chỉ trả ảnh; cao độ Cesium cần terrain tiles hoặc Esri riêng.

## 2. Tạo workspace và publish vector

Đăng nhập [GeoServer local](http://localhost:8080/geoserver). Trong **Workspaces → Add new workspace**, đặt Name là `landslide`, Namespace URI là `https://example.org/landslide` (mã định danh, không cần mở được trang web).

Trong **Stores → Add new Store → PostGIS**, chọn workspace trên và đặt tên store `landslide_postgis`. Host, port, database, user và mật khẩu dùng theo kết nối PostgreSQL của máy; schema là `public`. Dùng tài khoản có LOGIN và quyền SELECT. `landslide_user` của dự án là role phân quyền NOLOGIN, không dùng trực tiếp làm tài khoản kết nối. Không đưa mật khẩu vào README hoặc Git.

Save store, rồi publish `districts_4_provinces`. Xác nhận CRS nhận diện đúng **EPSG:32648**, tính Native Bounding Box bằng **Compute from data**, sau đó Lat/Lon Bounding Box bằng **Compute from native bounds**. Chọn style polygon và Save. Làm tương tự cho hai vector còn lại; giữ CRS thực của từng nguồn, không gán EPSG:4326 cho dữ liệu UTM. Xem [quy trình PostGIS chính thức](https://docs.geoserver.org/stable/en/user/gettingstarted/postgis-quickstart/).

## 3. Publish raster GeoTIFF

Trong **Stores → Add new Store → GeoTIFF**, chọn workspace `landslide`, đặt tên store theo raster và chọn đúng file nguồn. Với DEM, chọn `dem_4provinces_utm48_250m.tif`. Save rồi Publish; Name phải là `dem_4provinces_utm48_250m`, không có `.tif`.

Kiểm tra CRS **EPSG:32648** và bounding boxes; Save rồi mở **Browse Layers / Layer Preview → OpenLayers** để kiểm tra ảnh. Lặp lại với 11 file còn lại. GeoServer không tự dùng style QGIS; chọn hoặc tạo raster style phù hợp để đọc rõ các giá trị. Xem [quy trình GeoTIFF chính thức](https://docs.geoserver.org/stable/en/user/gettingstarted/image-quickstart/).

Không cần GDAL extension để bắt đầu với các GeoTIFF này. Không đổi tên bảng, resample hoặc chỉnh pixel PostGIS phục vụ model để sửa cách tô màu WMS.

## 4. Bật CORS và nối FE

Với GeoServer Stable hiện tại: **Server → Global Settings → CORS Settings**, bật Enabled; Allowed Origin Patterns điền:

```text
http://localhost:5173,http://127.0.0.1:5173
```

Cho phép `GET,HEAD,OPTIONS`; Save và restart GeoServer. Cấu hình nằm ở GeoServer, riêng với `FRONTEND_ORIGINS` của BE. Phiên bản cũ có thể cần cấu hình container theo [tài liệu CORS chính thức](https://docs.geoserver.org/stable/en/user/production/container/#enable-cors).

Trong `frontend/.env.local`, ví dụ chỉ mới publish DEM và ranh giới:

```dotenv
VITE_GEOSERVER_WMS_URL=http://localhost:8080/geoserver/wms
VITE_GEOSERVER_LAYERS=landslide:districts_4_provinces,landslide:dem_4provinces_utm48_250m
```

Chỉ thêm tên layer đã publish. Khi hoàn thành cả 15 lớp hiển thị, đối chiếu danh sách trong `frontend/.env.example`. Restart Vite sau mỗi lần sửa biến môi trường.

## 5. Kiểm tra trước khi dùng

1. Mở [GeoServer](http://localhost:8080/geoserver): trang quản trị phải tải được.
2. Mở [GetCapabilities](http://localhost:8080/geoserver/wms?service=WMS&version=1.1.1&request=GetCapabilities): phải là XML WMS, có layer `landslide:...` mong muốn.
3. Mở preview từng layer: kiểm tra có ảnh thật, đúng vị trí và style. GetCapabilities thành công chưa đủ.
4. Mở [FE](http://127.0.0.1:5173), chọn layer WMS đã kiểm tra; không còn lỗi WMS/CORS.

| Hiện tượng | Kiểm tra |
|---|---|
| Connection refused ở 8080 | Bật GeoServer, kiểm tra log Java/cổng; khởi động BE không tự bật GeoServer |
| `LayerNotDefined` | Workspace và Name có đúng với FE, layer đã Publish chưa |
| Preview được, FE lỗi CORS | Hai origin FE đã được cho phép, GeoServer đã restart chưa |
| Raster trắng hoặc một màu | Bounds, vùng camera, NoData và raster style; xem preview trước |
| BE báo model ready nhưng không có WMS | Model đọc DB; cần cấu hình và bật GeoServer riêng |
| Mất WebGL / drawing buffer 0 | Dùng nút tải lại bản đồ nhẹ và [kiểm tra FE](../frontend/README.md#regression-checks); đây là nhánh lỗi render |

Máy đã cấu hình xong: mỗi lần làm việc bật PostgreSQL, GeoServer, BE và FE; terrain server chỉ bật khi có tileset local. Không chạy lại schema/import GIS khi chỉ cần khởi động hệ thống.
