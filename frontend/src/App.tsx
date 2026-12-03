import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CalendarDays,
  Check,
  ChevronDown,
  Crosshair,
  Layers3,
  MapPin,
  Mountain,
  RotateCcw,
  Search,
  ShieldAlert,
  Waves,
} from "lucide-react";

import { ApiError, getPredictionStatus, getProvinceBoundaries, submitPrediction } from "./api";
import { CESIUM_TERRAIN_URL, GEOSERVER_LAYERS } from "./config";
import { Map3D, type MapLocation } from "./Map3D";
import type { PredictionResult, PredictionStatus, ProvinceCollection } from "./types";

function localDate(): string {
  const date = new Date();
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 10);
}

function statusText(status: string): string {
  const labels: Record<string, string> = {
    outside_aoi: "Điểm nằm ngoài vùng nghiên cứu",
    insufficient_coverage: "Dữ liệu GIS tại vùng 3,5 km chưa đủ độ phủ",
    invalid_coordinate: "Tọa độ không hợp lệ",
    invalid_coordinate_or_radius: "Tọa độ hoặc phạm vi phân tích không hợp lệ",
    crosses_split_boundary: "Vùng phân tích không được hỗ trợ bởi model",
  };
  return labels[status] ?? "Model không thể đánh giá điểm này";
}

export function App() {
  const [boundaries, setBoundaries] = useState<ProvinceCollection | null>(null);
  const [boundaryError, setBoundaryError] = useState("");
  const [selectedProvince, setSelectedProvince] = useState("");
  const [selectedLocation, setSelectedLocation] = useState<MapLocation | null>(null);
  const [predictionDate, setPredictionDate] = useState(localDate);
  const [rainfall, setRainfall] = useState("");
  const requestVersion = useRef(0);
  const [predictionStatus, setPredictionStatus] = useState<PredictionStatus | null>(null);
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [requestError, setRequestError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeWmsLayer, setActiveWmsLayer] = useState("");
  const [terrainStatus, setTerrainStatus] = useState<"loading" | "ready" | "fallback">("loading");
  const [mapError, setMapError] = useState("");

  const provinces = useMemo(
    () => boundaries?.features.map((feature) => feature.properties.province) ?? [],
    [boundaries],
  );
  const canPredict =
    predictionStatus?.status === "ready" &&
    selectedLocation !== null &&
    selectedProvince !== "" &&
    predictionDate !== "" &&
    rainfall.trim() !== "" &&
    Number.isFinite(Number(rainfall)) &&
    Number(rainfall) >= 0 &&
    !isSubmitting;

  function clearPrediction(): void {
    requestVersion.current += 1;
    setPrediction(null);
    setRequestError("");
  }

  async function refreshModelStatus(): Promise<void> {
    clearPrediction();
    setSelectedLocation(null);
    setPredictionStatus(null);
    try {
      const [status, collection] = await Promise.all([getPredictionStatus(), getProvinceBoundaries()]);
      setPredictionStatus(status);
      setBoundaries(collection);
      setSelectedProvince((current) => collection.features.some((feature) => feature.properties.province === current)
        ? current : collection.features[0]?.properties.province ?? "");
      setBoundaryError(collection.features.length ? "" : "PostGIS chưa trả về ranh giới tỉnh. Kiểm tra dữ liệu districts_4_provinces.");
    } catch (error: unknown) {
      setRequestError(error instanceof Error ? error.message : "Không kiểm tra được trạng thái model.");
    }
  }

  useEffect(() => {
    let active = true;
    void getProvinceBoundaries()
      .then((collection) => {
        if (!active) return;
        setBoundaries(collection);
        setSelectedProvince(collection.features[0]?.properties.province ?? "");
        if (!collection.features.length) {
          setBoundaryError("PostGIS chưa trả về ranh giới tỉnh. Kiểm tra dữ liệu districts_4_provinces.");
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setBoundaryError(error instanceof Error ? error.message : "Không tải được ranh giới từ backend.");
        }
      });
    void getPredictionStatus()
      .then((status) => {
        if (active) setPredictionStatus(status);
      })
      .catch((error: unknown) => {
        if (active) {
          setRequestError(error instanceof Error ? error.message : "Không kiểm tra được trạng thái model.");
        }
      });
    return () => {
      active = false;
      requestVersion.current += 1;
    };
  }, []);

  async function handlePrediction(): Promise<void> {
    if (!canPredict || !selectedLocation) return;
    const version = ++requestVersion.current;
    setIsSubmitting(true);
    setRequestError("");
    setPrediction(null);
    try {
      const result = await submitPrediction({
        ...selectedLocation,
        prediction_date: predictionDate,
        rain_24h_mm: Number(rainfall),
        province: selectedProvince,
      });
      if (version === requestVersion.current) setPrediction(result);
    } catch (error: unknown) {
      if (version !== requestVersion.current) return;
      setRequestError(
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : "Yêu cầu dự đoán thất bại.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  function pickLocation(location: MapLocation): void {
    clearPrediction();
    setSelectedLocation(location);
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Landslide WebGIS trang chủ">
          <span className="brand-mark"><Mountain size={21} strokeWidth={2.2} /></span>
          <span className="brand-copy">
            <strong>LANDSLIDE <i>WEBGIS</i></strong>
            <small>ỨNG DỤNG GIS 3D · TÂY BẮC VIỆT NAM</small>
          </span>
        </a>
        <div className="topbar-meta">
          <span className="scope-chip"><span className="pulse-dot" /> PHẠM VI 4 TỈNH</span>
          <span className="header-divider" />
          <span className="header-caption">Đánh giá độ nhạy sạt lở</span>
        </div>
      </header>

      <div className="workspace">
        <aside className="control-panel">
          <div className="panel-heading">
            <div className="eyebrow"><span>01</span> PHÂN TÍCH KHÔNG GIAN</div>
            <h1>Đánh giá<br /><em>vùng nhạy cảm</em></h1>
            <p>Model LR final · bán kính 3,5 km · 47 biến GIS và tổng mưa 24 giờ.</p>
          </div>

          <section className="form-section">
            <div className="section-title"><span className="section-icon"><MapPin size={15} /></span> KHU VỰC ĐÁNH GIÁ</div>
            <label className="field-label" htmlFor="province">Tỉnh / khu vực</label>
            <div className="select-wrap">
              <select
                id="province"
                value={selectedProvince}
                onChange={(event) => {
                  clearPrediction();
                  setSelectedProvince(event.target.value);
                  setSelectedLocation(null);
                }}
                disabled={!provinces.length}
              >
                {provinces.length ? (
                  provinces.map((province) => <option key={province} value={province}>{province}</option>)
                ) : (
                  <option value="">Đang tải ranh giới...</option>
                )}
              </select>
              <ChevronDown size={16} aria-hidden="true" />
            </div>
            <div className="location-instruction">
              <Crosshair size={15} />
              <span>Bấm vào bản đồ để chọn vị trí đánh giá</span>
            </div>
            {selectedLocation ? (
              <div className="coordinate-readout">
                <span className="coordinate-check"><Check size={13} /></span>
                <span>
                  <small>TỌA ĐỘ ĐÃ CHỌN · WGS 84</small>
                  <strong>{selectedLocation.latitude.toFixed(5)}° N, {selectedLocation.longitude.toFixed(5)}° E</strong>
                </span>
                <button
                  type="button"
                  className="icon-button"
                  onClick={() => {
                    clearPrediction();
                    setSelectedLocation(null);
                  }}
                  aria-label="Xóa vị trí đã chọn"
                  title="Xóa vị trí"
                >
                  <RotateCcw size={14} />
                </button>
              </div>
            ) : (
              <div className="empty-selection"><Search size={15} /> Chưa chọn điểm trên bản đồ</div>
            )}
          </section>

          <section className="form-section date-section">
            <div className="section-title"><span className="section-icon"><CalendarDays size={15} /></span> THỜI GIAN ĐÁNH GIÁ</div>
            <label className="field-label" htmlFor="prediction-date">Ngày của dữ liệu mưa</label>
            <input
              id="prediction-date"
              type="date"
              value={predictionDate}
              onChange={(event) => {
                clearPrediction();
                setPredictionDate(event.target.value);
              }}
            />
            <p className="field-note">Ngày gắn với lượng mưa bạn cung cấp. Hệ thống chưa tự lấy mưa theo ngày.</p>
            <label className="field-label" htmlFor="rainfall">Tổng mưa 24 giờ (mm)</label>
            <input
              id="rainfall"
              type="number"
              inputMode="decimal"
              min="0"
              step="any"
              required
              placeholder="Nhập lượng mưa, ví dụ 25.5"
              value={rainfall}
              onChange={(event) => {
                clearPrediction();
                setRainfall(event.target.value);
              }}
              aria-describedby="rainfall-note"
            />
            <p className="field-note" id="rainfall-note">Nhập tổng mưa ngày theo UTC+7. Chấp nhận 0 mm; không để trống hoặc nhập số âm. API mưa sẽ được kết nối sau.</p>
          </section>

          <section className="form-section layer-section">
            <div className="section-title"><span className="section-icon"><Layers3 size={15} /></span> LỚP BẢN ĐỒ</div>
            <label className="field-label" htmlFor="wms-layer">Lớp GeoServer (WMS)</label>
            <div className="select-wrap">
              <select
                id="wms-layer"
                value={activeWmsLayer}
                onChange={(event) => setActiveWmsLayer(event.target.value)}
                disabled={!GEOSERVER_LAYERS.length}
              >
                <option value="">Ranh giới hành chính</option>
                {GEOSERVER_LAYERS.map((layer) => <option key={layer} value={layer}>{layer}</option>)}
              </select>
              <ChevronDown size={16} aria-hidden="true" />
            </div>
            {!GEOSERVER_LAYERS.length && (
              <p className="field-note">Cấu hình lớp đã Publish trong <code>frontend/.env</code> để bật raster WMS.</p>
            )}
          </section>

          <div className="data-status">
            <div className="data-status-heading">DỮ LIỆU THEO THỜI GIAN</div>
            <div className="data-status-row">
              <span className="data-status-icon rain"><Waves size={15} /></span>
              <span><strong>Mưa</strong><small>Đầu vào nhập trực tiếp · chưa kết nối API</small></span>
              <span className="status-tag">NHẬP TAY</span>
            </div>
            <div className="data-status-row">
              <span className="data-status-icon events"><ShieldAlert size={15} /></span>
              <span><strong>Lịch sử sạt lở</strong><small>Chưa nạp sự kiện vào PostGIS</small></span>
              <span className="status-tag">CHƯA CÓ</span>
            </div>
          </div>

          {predictionStatus && (
            <div className={`model-status ${predictionStatus.status}`}>
              <span className="model-status-dot" />
              <div>
                <strong>{predictionStatus.status === "ready" ? "Model sẵn sàng" : "Model chưa khả dụng"}</strong>
                <small>{predictionStatus.message}</small>
              </div>
            </div>
          )}

          <button className="model-refresh" type="button" onClick={() => void refreshModelStatus()} disabled={isSubmitting}>
            <RotateCcw size={14} /> Kiểm tra lại model / GIS
          </button>

          <button
            className="predict-button"
            type="button"
            disabled={!canPredict}
            onClick={() => void handlePrediction()}
          >
            {isSubmitting ? <span className="spinner" /> : <Mountain size={18} />}
            {isSubmitting ? "ĐANG PHÂN TÍCH..." : "ĐÁNH GIÁ ĐIỂM ĐÃ CHỌN"}
          </button>

          {requestError && <div className="inline-error"><AlertTriangle size={15} />{requestError}</div>}

          {prediction && (
            <section className={`result-card ${prediction.prediction_status === "ok" ? "supported" : "unsupported"}`}>
              <div className="result-heading">
                <span>KẾT QUẢ · BÁN KÍNH {prediction.analysis_radius_m / 1000} KM</span>
                {prediction.prediction_status === "ok" && <Check size={15} />}
              </div>
              {prediction.prediction_status === "ok" && prediction.score !== null ? (
                <>
                  <div className="score-line">
                    <strong>{prediction.score.toFixed(3)}</strong>
                    <span>điểm model<br />(thang 0–1)</span>
                  </div>
                  <div className="score-track"><span style={{ width: `${prediction.score * 100}%` }} /></div>
                  <div className="classification">
                    {prediction.predicted_label === 1 ? "Trên ngưỡng phân loại của model" : "Dưới ngưỡng phân loại của model"}
                  </div>
                  {prediction.gis_coverage !== null && (
                    <div className="coverage-line">Độ phủ GIS trong vùng phân tích <strong>{(prediction.gis_coverage * 100).toFixed(1)}%</strong></div>
                  )}
                  <p className="field-note">Mưa đầu vào: {prediction.rain_24h_mm} mm · ngày {prediction.prediction_date}. Ngưỡng LR: {prediction.threshold?.toFixed(3)}.</p>
                  <p className="result-disclaimer">Điểm model sử dụng GIS và lượng mưa đã nhập, chưa được hiệu chuẩn thành xác suất sạt lở thực tế.</p>
                </>
              ) : (
                <p className="result-disclaimer">{statusText(prediction.prediction_status)}. Không thay dữ liệu thiếu bằng điểm 0.</p>
              )}
            </section>
          )}

          <div className="panel-footnote">
            <AlertTriangle size={14} />
            <span>Thông tin hỗ trợ nghiên cứu, không thay thế cảnh báo chính thức của cơ quan chức năng.</span>
          </div>
        </aside>

        <section className="map-panel" aria-label="Bản đồ 3D vùng nghiên cứu">
          <Map3D
            boundaries={boundaries}
            selectedProvince={selectedProvince}
            selectedLocation={selectedLocation}
            activeWmsLayer={activeWmsLayer}
            onLocationPick={pickLocation}
            onTerrainStatus={setTerrainStatus}
            onMapError={setMapError}
          />
          <div className="map-top-left">
            <div className="map-context">
              <span className="map-context-pin"><MapPin size={15} /></span>
              <span>
                <strong>{selectedProvince || "Tây Bắc Việt Nam"}</strong>
                <small>EPSG:4326 · Cao độ hiển thị ×2.5</small>
              </span>
            </div>
          </div>
          <div className="map-top-right">
            <span className={`terrain-indicator ${terrainStatus}`}>
              <span className="terrain-dot" />
              {terrainStatus === "ready" ? "ĐỊA HÌNH 3D · ×2.5" : terrainStatus === "loading" ? "ĐANG TẢI ĐỊA HÌNH" : "GLOBE 3D · CHƯA CÓ TERRAIN"}
            </span>
          </div>
          {boundaryError && (
            <div className="map-alert"><AlertTriangle size={16} />{boundaryError}</div>
          )}
          {mapError && (
            <div className="map-alert map-alert-secondary"><AlertTriangle size={16} />{mapError}</div>
          )}
          <div className="map-help">
            <span className="map-help-symbol"><Crosshair size={14} /></span>
            <span>Kéo trái để di chuyển · Kéo giữa/Ctrl+trái để nghiêng · Cuộn để zoom</span>
          </div>
          <div className="map-legend">
            <span className="legend-swatch" />
            <span>Phạm vi nghiên cứu</span>
            <i />
            <span className="legend-point" />
            <span>Điểm đã chọn</span>
          </div>
          <div className="map-attribution">
            © OpenStreetMap · Địa hình © {CESIUM_TERRAIN_URL ? "DEM địa phương" : "Esri WorldElevation3D"} · Dữ liệu ranh giới: PostGIS
          </div>
        </section>
      </div>
      <footer className="app-footer">
        <span>LANDSLIDE WEBGIS <b>·</b> ĐỒ ÁN GIS 3D</span>
        <span>LAI CHÂU · ĐIỆN BIÊN · SƠN LA · YÊN BÁI</span>
      </footer>
    </main>
  );
}
