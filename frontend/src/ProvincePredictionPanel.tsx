import { useEffect, useRef, useState } from "react";
import { AlertTriangle, CalendarDays, MapPin, Search } from "lucide-react";
import { streamRegionPrediction } from "./api";
import { lastForecastDate, vietnamDate } from "./rainfall";
import type { RegionPredictionPoint, RegionPredictionResult, RegionScanProgress } from "./types";

export function ScanProgress({ progress }: { progress: RegionScanProgress | null }) {
  const percent = Math.max(0, Math.min(99, progress?.percent ?? 0));
  return <div className="scan-progress-meter">
    <div className="scan-progress-caption"><span>{progress?.message ?? "Đang chuẩn bị quét…"}</span><strong>{percent}%</strong></div>
    <div className="scan-progress-track" role="progressbar" aria-label="Tiến trình dự đoán theo tỉnh"
      aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent} aria-valuetext={progress?.message}>
      <span style={{ width: `${percent}%` }} />
    </div>
  </div>;
}

export function ProvincePredictionPanel({ provinces, ready, focusedRank, onResult, onFocus, onClear }: {
  provinces: string[];
  ready: boolean;
  focusedRank?: number;
  onResult: (result: RegionPredictionResult) => void;
  onFocus: (point: RegionPredictionPoint) => void;
  onClear: () => void;
}) {
  const [province, setProvince] = useState("");
  const [day, setDay] = useState(vietnamDate);
  const [limit, setLimit] = useState(20);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState<RegionScanProgress | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState<RegionPredictionResult | null>(null);
  const request = useRef<{ version: number; controller?: AbortController }>({ version: 0 });
  const today = vietnamDate();

  useEffect(() => () => { request.current.version++; request.current.controller?.abort(); }, []);

  function clear() {
    request.current.version++;
    request.current.controller?.abort();
    setBusy(false);
    setProgress(null);
    setError("");
    setResult(null);
    onClear();
  }

  async function scan() {
    clear();
    const version = ++request.current.version;
    const controller = new AbortController();
    request.current.controller = controller;
    setBusy(true);
    try {
      const data = await streamRegionPrediction({ province: province || null, prediction_date: day, limit }, update => {
        if (version === request.current.version) setProgress(update);
      }, controller.signal);
      if (version !== request.current.version) return;
      setResult(data);
      onResult(data);
    } catch (error: unknown) {
      if (version === request.current.version) setError(error instanceof Error ? error.message : "Không quét được vùng dự đoán.");
    } finally {
      if (version === request.current.version) setBusy(false);
    }
  }

  return <section className="province-prediction-panel form-section" aria-label="Dự đoán theo tỉnh và ngày">
    <div className="section-title"><span className="section-icon"><Search size={15} /></span> TÌM VÙNG ĐIỂM CAO THEO TỈNH</div>
    <p className="field-note">Chọn ngày và tỉnh để tìm các vùng có điểm model cao nhất trong lưới được quét.</p>
    <label className="field-label" htmlFor="scan-province">Phạm vi dự đoán</label>
    <select id="scan-province" value={province} disabled={!provinces.length} onChange={e => { clear(); setProvince(e.target.value); }}>
      <option value="">Cả 4 tỉnh nghiên cứu</option>
      {provinces.map(name => <option key={name} value={name}>{name}</option>)}
    </select>
    <div className="scan-filter-row">
      <div><label className="field-label" htmlFor="scan-day"><CalendarDays size={13} /> Ngày dự đoán</label>
        <input id="scan-day" type="date" value={day} min={today} max={lastForecastDate(today)} onChange={e => { clear(); setDay(e.target.value); }} /></div>
      <div><label className="field-label" htmlFor="scan-limit">Số vùng tối đa</label>
        <select id="scan-limit" value={limit} onChange={e => { clear(); setLimit(Number(e.target.value)); }}>
          {[5, 10, 15, 20].map(count => <option key={count} value={count}>{count} vùng</option>)}
        </select></div>
    </div>
    <p className="field-note">Mưa dự báo: hôm nay và 2 ngày tiếp theo (UTC+7). Tâm vùng cách nhau ít nhất 7 km.</p>
    <button type="button" className="predict-button scan-button" disabled={!ready || !provinces.length || !day || day < today || day > lastForecastDate(today) || busy} onClick={() => void scan()}>
      {busy ? <span className="spinner" /> : <Search size={17} />}{busy ? "ĐANG QUÉT CÁC VÙNG…" : "DỰ ĐOÁN THEO TỈNH"}
    </button>
    {busy && <div className="scan-progress">
      <ScanProgress progress={progress} />
      <span>Quét cả bốn tỉnh có thể mất vài phút.</span>
      <button type="button" onClick={clear}>Hủy chờ kết quả</button></div>}
    {error && <div className="inline-error" role="alert"><AlertTriangle size={15} />{error}</div>}
    {result && <div className="scan-results" aria-live="polite">
      <div className="scan-results-heading"><strong>{result.points.length} vùng được chọn</strong><button type="button" onClick={clear}>Xóa kết quả</button></div>
      <p className="field-note">Đã chấm {result.evaluated_count}/{result.candidate_count} tâm lưới · bỏ {result.skipped_count} vùng thiếu dữ liệu GIS.</p>
      {result.points.length === 0 ? <p className="empty-selection">Không có vùng đủ dữ liệu trong phạm vi đã chọn.</p> : <ol className="scan-result-list">
        {result.points.map(point => <li key={point.rank}><button type="button" className={focusedRank === point.rank ? "active" : ""} onClick={() => onFocus(point)}>
          <span className="scan-rank">{point.rank}</span><span className="scan-place"><strong><MapPin size={12} /> {point.province}</strong><small>{point.latitude.toFixed(4)}° N · {point.longitude.toFixed(4)}° E</small></span><b>{point.score?.toFixed(3)}</b>
        </button></li>)}
      </ol>}
      <p className="field-note">{result.message}</p>
    </div>}
  </section>;
}
