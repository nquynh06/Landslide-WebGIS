import { MapPin, X } from "lucide-react";
import type { LocationAddress, PredictionResult, RegionPredictionPoint } from "./types";

const featureLabels: Record<string, string> = {
  elevation: "Cao độ (m)", slope: "Độ dốc (°)",
  distance_roads: "Khoảng cách tới đường (m)", distance_rivers: "Khoảng cách tới sông (m)",
  clay: "Sét · giá trị raster", sand: "Cát · giá trị raster", silt: "Bột · giá trị raster",
  soc: "Carbon hữu cơ · giá trị raster", bdod: "Dung trọng · giá trị raster", cfvo: "Mảnh thô · giá trị raster",
};

function featureLabel(key: string): string {
  const statistic = key.endsWith("_p90") ? "P90" : "TB";
  const base = key.replace(/_(mean|p90)$/, "");
  if (featureLabels[base]) return `${featureLabels[base]} · ${statistic}`;
  const category = /^(lithology|landcover)_fraction_(\d+)$/.exec(key);
  return category ? `${category[1] === "lithology" ? "Thạch học" : "Lớp phủ"} · mã ${category[2]} (%)` : key;
}

function FeatureValue({ name, value }: { name: string; value: number }) {
  return <>{(name.includes("_fraction_") ? value * 100 : value).toLocaleString("vi-VN", { maximumFractionDigits: 2 })}</>;
}

export function MapPointPopup({ location, address, addressError, result, onClose, onDetailsToggle, detailsOpen }: {
  location: { longitude: number; latitude: number };
  address?: LocationAddress | null;
  addressError?: string;
  result?: PredictionResult | RegionPredictionPoint | null;
  onClose: () => void;
  onDetailsToggle?: (open: boolean) => void;
  detailsOpen?: boolean;
}) {
  const region = result && "rank" in result ? result : null;
  const province = region?.province ?? address?.province;
  const district = region?.district ?? address?.district;
  const features = result?.features;
  return <section className="map-point-popup" role="dialog" aria-label="Thông tin vị trí đang chọn">
    <div className="point-popup-heading">
      <strong><MapPin size={15} /> {region ? `Vùng xếp hạng #${region.rank}` : "Vị trí đánh giá"}</strong>
      <button className="icon-button" type="button" aria-label="Đóng thông tin vị trí" onClick={onClose}><X size={16} /></button>
    </div>
    <p className="point-popup-address">{province ? [district, province].filter(Boolean).join(", ")
      : addressError || (address ? "Ngoài ranh giới 4 tỉnh nghiên cứu" : "Đang xác định tỉnh / huyện…")}</p>
    <div className="point-popup-coordinates">{location.latitude.toFixed(6)}° N · {location.longitude.toFixed(6)}° E</div>
    {result && <>
      <div className="point-popup-summary">
        <div><span>Điểm model LR</span><strong>{result.score === null ? "—" : result.score.toFixed(4)}</strong></div>
        <div><span>Mưa 24 giờ</span><b>{result.rain_24h_mm.toLocaleString("vi-VN")} mm</b></div>
        <div><span>Cao độ TB vùng</span><b>{features?.elevation_mean?.toLocaleString("vi-VN", { maximumFractionDigits: 0 }) ?? "—"} m</b></div>
      </div>
      <div className="point-popup-radius">{result.prediction_date.split("-").reverse().join("/")} · Bán kính <b>3,5 km</b></div>
      <details className="point-popup-details" open={detailsOpen} onToggle={event => onDetailsToggle?.(event.currentTarget.open)}><summary><span className="details-closed-label">Hiển thị chi tiết</span><span className="details-open-label">Thu gọn chi tiết</span></summary>
      <dl className="point-popup-metrics">
        <div><dt>Ngày dự đoán</dt><dd>{result.prediction_date.split("-").reverse().join("/")}</dd></div>
        <div><dt>Mưa 24 giờ</dt><dd>{result.rain_24h_mm.toLocaleString("vi-VN")} mm</dd></div>
        <div><dt>Nguồn mưa</dt><dd>{result.rainfall_source === "manual" ? "Nhập thủ công" : "Open-Meteo · ECMWF"}</dd></div>
        {features && <>
          <div><dt>Cao độ TB vùng</dt><dd>{features.elevation_mean?.toLocaleString("vi-VN", { maximumFractionDigits: 1 }) ?? "—"} m</dd></div>
          <div><dt>Độ dốc TB vùng</dt><dd>{features.slope_mean?.toLocaleString("vi-VN", { maximumFractionDigits: 1 }) ?? "—"}°</dd></div>
        </>}
        {result.gis_coverage !== null && <div><dt>Độ phủ GIS</dt><dd>{(result.gis_coverage * 100).toFixed(1)}%</dd></div>}
        {result.threshold !== null && <div><dt>Ngưỡng phân loại</dt><dd>{result.threshold.toFixed(4)}</dd></div>}
      </dl>
      {features && <><p className="point-popup-feature-title">Tất cả {Object.keys(features).length} thông số GIS của vùng</p>
        <dl className="point-popup-metrics">{Object.entries(features).map(([name, value]) =>
          <div key={name}><dt title={name}>{featureLabel(name)}</dt><dd><FeatureValue name={name} value={value} /></dd></div>)}</dl>
      </>}
      <p className="point-popup-note">Thông số GIS thống kê trong vùng 3,5 km. Điểm model chưa được hiệu chuẩn thành xác suất sạt lở thực tế.</p>
      </details>
    </>}
    {!result && <div className="point-popup-radius">Bán kính phân tích <b>3,5 km</b></div>}
  </section>;
}
