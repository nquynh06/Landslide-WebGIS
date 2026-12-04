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

import { ApiError, getPredictionStatus, getProvinceBoundaries, getRainfallForecast, submitPrediction, getLithologyGeometry, getLocationAddress } from "./api";
import { GEOSERVER_LAYERS } from "./config";
import { Map3D, type MapLocation } from "./Map3D";
import type { MapErrorSource, TerrainSource } from "./map-services";
import type { PredictionResult, PredictionStatus, ProvinceCollection, RainfallForecast, LithologyCollection, LocationAddress, RegionPredictionPoint } from "./types";
import { ProvincePredictionPanel } from "./ProvincePredictionPanel";
import { defaultTerrainDisplay } from "./terrain-display";
import { displayForView, type MapViewMode } from "./map-view";
import { MapModeSwitch } from "./MapModeSwitch";
import { TerrainControls, TerrainLegend } from "./TerrainControls";
import { lastForecastDate, rainfallResultNote, vietnamDate } from "./rainfall";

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
  const [addressState, setAddressState] = useState<{ location: MapLocation; data?: LocationAddress; error?: string } | null>(null);
  const [regionPoints, setRegionPoints] = useState<RegionPredictionPoint[]>([]);
  const [focusedRegion, setFocusedRegion] = useState<RegionPredictionPoint | null>(null);
  const [predictionDate, setPredictionDate] = useState(vietnamDate);
  const [rainfall, setRainfall] = useState("");
  const [rainfallSource, setRainfallSource] = useState<"manual" | "open_meteo_forecast">("open_meteo_forecast");
  const [forecastState, setForecastState] = useState<{ key: string; data?: RainfallForecast; error?: string } | null>(null);
  const [forecastAttempt, setForecastAttempt] = useState(0);
  const requestVersion = useRef(0);
  const [predictionStatus, setPredictionStatus] = useState<PredictionStatus | null>(null);
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [requestError, setRequestError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeWmsLayer, setActiveWmsLayer] = useState("");
  const [terrainStatus, setTerrainStatus] = useState<"loading" | "ready" | "fallback">("loading");
  const [terrainSource, setTerrainSource] = useState<TerrainSource>("ellipsoid");
  const [mapErrors, setMapErrors] = useState<Partial<Record<MapErrorSource, string>>>({});
  const [terrainDisplay, setTerrainDisplay] = useState({ ...defaultTerrainDisplay });
  const [mapView, setMapView] = useState<MapViewMode>("3d");
  const viewDisplay = useMemo(() => displayForView(mapView, terrainDisplay), [mapView, terrainDisplay]);
  const [lithology, setLithology] = useState<LithologyCollection | null>(null);
  const [geologyStatus, setGeologyStatus] = useState("");

  useEffect(() => {
    if (terrainDisplay.mode !== "geology" || lithology) return;
    let active = true;
    setGeologyStatus("Đang tải địa chất bề mặt…");
    void getLithologyGeometry().then(data => {
      if (active) {
        setLithology(data);
        setGeologyStatus(data.features.length ? "" : "Chưa có dữ liệu GLiM trong cơ sở dữ liệu.");
      }
    }).catch((error: unknown) => {
      if (active) setGeologyStatus(error instanceof Error ? error.message : "Không tải được GLiM. Chọn lại chế độ để thử lại.");
    });
    return () => { active = false; };
  }, [terrainDisplay.mode, lithology]);

  const provinces = useMemo(
    () => boundaries?.features.map((feature) => feature.properties.province) ?? [],
    [boundaries],
  );
  const automaticRain = rainfallSource === "open_meteo_forecast";
  const selectedAddress = addressState?.location === selectedLocation ? addressState.data : null;
  const addressError = addressState?.location === selectedLocation ? addressState.error : undefined;
  const forecastKey = automaticRain && selectedLocation && predictionDate
    ? `${selectedLocation.longitude}/${selectedLocation.latitude}/${predictionDate}` : "";
  const currentForecast = forecastState?.key === forecastKey ? forecastState : null;
  const forecast = currentForecast?.data;
  const rainReady = automaticRain ? Boolean(forecastKey && forecast)
    : rainfall.trim() !== "" && Number.isFinite(Number(rainfall)) && Number(rainfall) >= 0;
  const canPredict =
    predictionStatus?.status === "ready" &&
    selectedLocation !== null &&
    Boolean(selectedAddress?.province) &&
    predictionDate !== "" &&
    rainReady &&
    !isSubmitting;

  useEffect(() => {
    if (!selectedLocation) return;
    let active = true;
    const controller = new AbortController();
    setAddressState({ location: selectedLocation });
    void getLocationAddress(selectedLocation, controller.signal).then(data => {
      if (active) setAddressState({ location: selectedLocation, data });
    }).catch((error: unknown) => {
      if (active) setAddressState({ location: selectedLocation, error: error instanceof Error ? error.message : "Không xác định được tỉnh của điểm." });
    });
    return () => { active = false; controller.abort(); };
  }, [selectedLocation]);

  useEffect(() => {
    if (!forecastKey || !selectedLocation) return;
    let active = true;
    const controller = new AbortController();
    setForecastState({ key: forecastKey });
    void getRainfallForecast(selectedLocation, predictionDate, controller.signal).then((data) => {
      if (active) setForecastState({ key: forecastKey, data });
    }).catch((error: unknown) => {
      if (active) setForecastState({ key: forecastKey, error: error instanceof Error ? error.message : "Không lấy được mưa dự báo." });
    });
    return () => { active = false; controller.abort(); };
  }, [forecastKey, forecastAttempt, selectedLocation, predictionDate]);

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
        rainfall_source: rainfallSource,
        ...(automaticRain ? {} : { rain_24h_mm: Number(rainfall) }),
        province: selectedAddress?.province ?? "",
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
    setFocusedRegion(null);
    setSelectedLocation(location);
  }

  function focusRegion(point: RegionPredictionPoint): void {
    clearPrediction();
    setSelectedLocation(null);
    setFocusedRegion({ ...point });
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

          <ProvincePredictionPanel provinces={provinces} ready={predictionStatus?.status === "ready"}
            focusedRank={focusedRegion?.rank} onFocus={focusRegion}
            onClear={() => { setRegionPoints([]); setFocusedRegion(null); }}
            onResult={result => { setRegionPoints(result.points); if (result.points[0]) focusRegion(result.points[0]); }} />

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
                  <small>{selectedAddress?.province ? [selectedAddress.district, selectedAddress.province].filter(Boolean).join(", ") : addressError || (selectedAddress ? "Ngoài ranh giới 4 tỉnh nghiên cứu" : "Đang xác định tỉnh…")}</small>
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
            <label className="field-label" htmlFor="rainfall-source">Nguồn lượng mưa</label>
            <div className="select-wrap">
              <select id="rainfall-source" value={rainfallSource} onChange={(event) => {
                clearPrediction();
                setRainfallSource(event.target.value as "manual" | "open_meteo_forecast");
              }}>
                <option value="open_meteo_forecast">Mưa dự báo · Open-Meteo</option>
                <option value="manual">Nhập lượng mưa thủ công</option>
              </select>
              <ChevronDown size={16} aria-hidden="true" />
            </div>
            <label className="field-label" htmlFor="prediction-date">Ngày của dữ liệu mưa</label>
            <input
              id="prediction-date"
              type="date"
              value={predictionDate}
              min={automaticRain ? vietnamDate() : undefined}
              max={automaticRain ? lastForecastDate() : undefined}
              onChange={(event) => {
                clearPrediction();
                setPredictionDate(event.target.value);
              }}
            />
            <p className="field-note">{automaticRain ? "Dự báo cho hôm nay và hai ngày tiếp theo. Lấy tổng cả ngày 00:00–24:00 theo UTC+7." : "Ngày gắn với lượng mưa nhập thủ công theo UTC+7."}</p>
            <label className="field-label" htmlFor="rainfall">Tổng mưa 24 giờ (mm)</label>
            <input
              id="rainfall"
              type="number"
              inputMode="decimal"
              min="0"
              step="any"
              required={!automaticRain}
              readOnly={automaticRain}
              placeholder={automaticRain ? "Tự lấy sau khi chọn điểm trên bản đồ" : "Nhập lượng mưa, ví dụ 25.5"}
              value={automaticRain ? forecast?.rain_24h_mm ?? "" : rainfall}
              onChange={(event) => {
                clearPrediction();
                setRainfall(event.target.value);
              }}
              aria-describedby="rainfall-note"
            />
            <p className="field-note" id="rainfall-note" role="status">{automaticRain
              ? forecast ? `Mưa dự báo Open-Meteo / ECMWF IFS. Lấy lúc ${new Date(forecast.fetched_at).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" })} (UTC+7).`
                : forecastKey && !currentForecast?.error ? "Đang lấy mưa dự báo..." : "Chọn điểm trên bản đồ để lấy mưa dự báo."
              : "Chấp nhận 0 mm; không để trống hoặc nhập số âm."}</p>
            {automaticRain && currentForecast?.error && <div className="inline-error" role="alert">
              <span>{currentForecast.error}</span>
              <button type="button" onClick={() => { clearPrediction(); setForecastAttempt(value => value + 1); }}>Thử lấy mưa lại</button>
            </div>}
          </section>

          <section className="form-section layer-section">
            <div className="section-title"><span className="section-icon"><Layers3 size={15} /></span> LỚP BẢN ĐỒ</div>
            <label className="field-label" htmlFor="wms-layer">Lớp GeoServer (WMS)</label>
            <div className="select-wrap">
              <select
                id="wms-layer"
                value={activeWmsLayer}
                onChange={(event) => setActiveWmsLayer(event.target.value)}
                disabled={!GEOSERVER_LAYERS.length || (viewDisplay.mode !== "osm" && viewDisplay.mode !== "satellite")}
              >
                <option value="">Ranh giới hành chính</option>
                {GEOSERVER_LAYERS.map((layer) => <option key={layer} value={layer}>{layer}</option>)}
              </select>
              <ChevronDown size={16} aria-hidden="true" />
            </div>
            {viewDisplay.mode !== "osm" && viewDisplay.mode !== "satellite" && <p className="field-note">Chuyển về OSM hoặc ảnh vệ tinh để hiển thị lớp phủ WMS.</p>}
            {!GEOSERVER_LAYERS.length && (
              <p className="field-note">Cấu hình lớp đã Publish trong <code>frontend/.env</code> để bật raster WMS.</p>
            )}
          </section>

          {mapView === "3d" ? <TerrainControls value={terrainDisplay} onChange={setTerrainDisplay} geologyStatus={geologyStatus} />
            : <section className="form-section"><div className="section-title">BẢN ĐỒ 2D · OPENSTREETMAP</div><p className="field-note">Bản đồ phẳng cắt theo ranh giới 4 tỉnh. Vẫn có thể chọn điểm, dự đoán và xem thông tin. Chuyển 3D để xem địa hình.</p></section>}

          <div className="data-status">
            <div className="data-status-heading">DỮ LIỆU THEO THỜI GIAN</div>
            <div className="data-status-row">
              <span className="data-status-icon rain"><Waves size={15} /></span>
              <span><strong>Mưa</strong><small>{automaticRain ? "Dự báo ngày · Open-Meteo / ECMWF IFS" : "Lượng mưa nhập trực tiếp"}</small></span>
              <span className="status-tag">{automaticRain ? "DỰ BÁO" : "NHẬP TAY"}</span>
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
                  <p className="field-note" data-testid="result-rainfall-source">{rainfallResultNote(prediction)}</p>
                  <p className="field-note">Ngưỡng LR: {prediction.threshold?.toFixed(3)}.{prediction.rainfall_forecast && ` Mưa lấy lúc ${new Date(prediction.rainfall_forecast.fetched_at).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" })} (UTC+7).`}</p>
                  <p className="result-disclaimer">Điểm model chưa được hiệu chuẩn thành xác suất sạt lở thực tế.{prediction.rainfall_source === "open_meteo_forecast" && " Model train bằng mưa CMORPH; chất lượng khi dùng mưa dự báo chưa được đánh giá."}</p>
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

        <section className={`map-panel map-panel-${mapView}`} aria-label={`Bản đồ ${mapView.toUpperCase()} vùng nghiên cứu`}>
          <Map3D
            viewMode={mapView}
            boundaries={boundaries}
            selectedProvince={selectedProvince}
            selectedLocation={selectedLocation}
            regionPoints={regionPoints}
            focusedRegion={focusedRegion}
            selectedAddress={selectedAddress}
            addressError={addressError}
            prediction={prediction}
            onRegionPick={focusRegion}
            activeWmsLayer={activeWmsLayer}
            display={terrainDisplay}
            lithology={lithology}
            onLocationPick={pickLocation}
            onTerrainStatus={(status, source) => {
              setTerrainStatus(status);
              if (source) setTerrainSource(source);
            }}
            onMapError={(message, source = "webgl") => {
              setMapErrors((current) => current[source] === message ? current : { ...current, [source]: message });
            }}
          />
          <MapModeSwitch value={mapView} onChange={setMapView} />
          <div className="map-top-left">
            <div className="map-context">
              <span className="map-context-pin"><MapPin size={15} /></span>
              <span>
                <strong>{focusedRegion?.province ?? selectedAddress?.province ?? (selectedProvince || "Tây Bắc Việt Nam")}</strong>
                <small>{mapView === "2d" ? "OSM · Bản đồ phẳng · Phạm vi 4 tỉnh" : `EPSG:4326 · Cao độ hiển thị ×${terrainDisplay.exaggeration}`}</small>
              </span>
            </div>
          </div>
          <div className="map-top-right">
            <span className={`terrain-indicator ${mapView === "2d" ? "ready" : terrainStatus}`}>
              <span className="terrain-dot" />
              {mapView === "2d" ? "2D · OPENSTREETMAP" : terrainStatus === "ready" ? `ĐỊA HÌNH 3D · ×${terrainDisplay.exaggeration}` : terrainStatus === "loading" ? "ĐANG TẢI ĐỊA HÌNH" : "GLOBE 3D · CHƯA CÓ TERRAIN"}
            </span>
          </div>
          <div className="map-alerts" role="status">
            {boundaryError && <div className="map-alert"><AlertTriangle size={16} />{boundaryError}</div>}
            {Object.entries(mapErrors).filter(([, message]) => message).map(([source, message]) => (
              <div className="map-alert" key={source}><AlertTriangle size={16} />{message}</div>
            ))}
          </div>
          <div className="map-help">
            <span className="map-help-symbol"><Crosshair size={14} /></span>
            <span>{mapView === "2d" ? "Kéo để di chuyển · Cuộn để zoom · Bấm để chọn điểm" : "Kéo trái để di chuyển · Kéo giữa/Ctrl+trái để nghiêng · Cuộn để zoom"}</span>
          </div>
          {mapView === "3d" && <TerrainLegend display={terrainDisplay} lithology={lithology} />}
          <div className="map-legend">
            <span className="legend-swatch" />
            <span>Phạm vi nghiên cứu</span>
            <i />
            <span className="legend-point" />
            <span>Điểm đã chọn</span>
          </div>
          <div className="map-attribution">
            {mapView === "2d" ? "© OpenStreetMap · " : <>{terrainDisplay.mode === "osm" ? "© OpenStreetMap · " : terrainDisplay.mode === "satellite" ? "Nguồn ảnh: Esri World Imagery · " : terrainDisplay.mode === "geology" ? "GLiM · Hartmann & Moosdorf · " : ""}{terrainStatus === "loading" ? "Đang tải cao độ" : terrainSource === "local" ? "Địa hình: DEM địa phương" : terrainSource === "esri" ? "Địa hình © Esri WorldElevation3D" : "Chưa có dữ liệu cao độ"} · </>}Dữ liệu ranh giới: PostGIS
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
