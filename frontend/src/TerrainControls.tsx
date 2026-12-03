import { defaultTerrainDisplay, elevationGradient, elevationRange, lithologyStyle, palettes, type TerrainDisplay } from "./terrain-display";
import type { LithologyCollection } from "./types";

export function TerrainControls({ value, onChange, geologyStatus }: {
  value: TerrainDisplay; onChange: (value: TerrainDisplay) => void; geologyStatus: string;
}) {
  const update = (changes: Partial<TerrainDisplay>) => onChange({ ...value, ...changes });
  return <section className="form-section terrain-controls" aria-label="Hiển thị địa hình">
    <div className="section-title">HIỂN THỊ ĐỊA HÌNH</div>
    <label className="field-label" htmlFor="terrain-mode">Chế độ hiển thị</label>
    <div className="select-wrap"><select id="terrain-mode" value={value.mode} onChange={event => update({ mode: event.target.value as TerrainDisplay["mode"] })}>
      <option value="osm">Bản đồ nền OSM</option><option value="satellite">Ảnh vệ tinh · Esri World Imagery</option><option value="elevation">Màu theo cao độ</option>
      <option value="solid">Địa hình một tông</option><option value="geology">Địa chất bề mặt · GLiM</option>
    </select></div>
    {value.mode === "satellite" && <p className="field-note">Ảnh nền ghép theo đợt chụp, không phải ảnh trực tiếp. Cần Internet; cao độ vẫn lấy từ DEM đang sử dụng.</p>}
    <label className="field-label" htmlFor="terrain-quality">Chi tiết địa hình</label>
    <div className="select-wrap"><select id="terrain-quality" value={value.quality} onChange={event => update({ quality: event.target.value as TerrainDisplay["quality"] })}>
      <option value="detail">Chi tiết toàn vùng · tải nặng hơn</option><option value="balanced">Nhẹ · ưu tiên tốc độ</option>
    </select></div>
    {value.quality === "detail" && <p className="field-note">Giữ địa hình rõ hơn khi kéo ra xa. Lần đầu cần chờ tải chi tiết; chọn Nhẹ nếu thao tác chậm.</p>}
    <label className="check-field"><input type="checkbox" checked={value.reliefLighting} onChange={event => update({ reliefLighting: event.target.checked })} />Chiếu sáng nổi địa hình</label>
    {value.mode === "elevation" && <>
      <label className="field-label" htmlFor="terrain-palette">Bảng màu cao độ</label>
      <div className="select-wrap"><select id="terrain-palette" value={value.palette} onChange={event => update({ palette: event.target.value as TerrainDisplay["palette"] })}>
        {Object.entries(palettes).map(([key, palette]) => <option key={key} value={key}>{palette.name}</option>)}
      </select></div>
    </>}
    {value.mode === "solid" && <label className="color-field">Màu bề mặt<input aria-label="Màu bề mặt" type="color" value={value.surfaceColor} onChange={event => update({ surfaceColor: event.target.value })} /></label>}
    {value.mode === "geology" && <p className="field-note" role="status">{geologyStatus || "Loại đá ở bề mặt; không biểu diễn các tầng đá bên dưới."}</p>}
    <label className="range-field" htmlFor="terrain-exaggeration">Phóng đại cao độ <strong>×{value.exaggeration}</strong></label>
    <input id="terrain-exaggeration" type="range" min="1" max="5" step="0.5" value={value.exaggeration} onChange={event => update({ exaggeration: Number(event.target.value) })} />
    <label className="check-field"><input type="checkbox" checked={value.contours} onChange={event => update({ contours: event.target.checked })} />Đường đồng mức</label>
    {value.contours && <>
      <label className="field-label" htmlFor="contour-spacing">Khoảng cao đều</label>
      <div className="select-wrap"><select id="contour-spacing" value={value.contourSpacing} onChange={event => update({ contourSpacing: Number(event.target.value) })}>
        {[100, 250, 500].map(spacing => <option key={spacing} value={spacing}>{spacing} m</option>)}
      </select></div>
    </>}
    <label className="check-field"><input type="checkbox" checked={value.showBase} onChange={event => update({ showBase: event.target.checked })} />Hiện đế khối địa hình (thử nghiệm)</label>
    {value.showBase && <label className="color-field">Màu đế<input aria-label="Màu đế" type="color" value={value.baseColor} onChange={event => update({ baseColor: event.target.value })} /></label>}
    <p className="field-note">Đế chỉ dùng trình bày, không biểu diễn chiều sâu địa chất. Phóng đại không làm thay đổi dữ liệu dự đoán.</p>
    <button className="display-reset" type="button" onClick={() => onChange({ ...defaultTerrainDisplay })}>Đặt lại hiển thị</button>
  </section>;
}

export function TerrainLegend({ display, lithology }: { display: TerrainDisplay; lithology: LithologyCollection | null }) {
  if (display.mode === "elevation") return <div className="terrain-legend" aria-label="Chú giải cao độ">
    <strong>Cao độ thực (m)</strong>
    <div className="elevation-ramp" style={{ background: elevationGradient(display.palette) }} />
    <div className="ramp-labels"><span>{elevationRange.minimum}</span><span>{elevationRange.maximum}</span></div>
    <small>Màu theo DEM · Phóng đại hình ×{display.exaggeration}</small>
  </div>;
  if (display.mode !== "geology" || !lithology?.features.length) return null;
  const groups = [...new Map(lithology.features.map(feature => {
    const style = lithologyStyle(feature.properties); return [style.label, style] as const;
  })).values()];
  return <div className="terrain-legend geology-legend" aria-label="Chú giải địa chất">
    <strong>Địa chất bề mặt · GLiM</strong>
    {groups.map(group => <span className="geology-key" key={group.label}><i style={{ background: group.color }} />{group.label}</span>)}
    <small>Nhóm loại đá · không phải mức nguy cơ</small>
  </div>;
}
