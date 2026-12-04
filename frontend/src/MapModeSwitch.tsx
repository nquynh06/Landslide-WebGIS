import { Map as MapIcon, Mountain } from "lucide-react";
import type { MapViewMode } from "./map-view";

export function MapModeSwitch({ value, onChange }: { value: MapViewMode; onChange: (mode: MapViewMode) => void }) {
  return <div className="map-mode-switch" role="group" aria-label="Chế độ bản đồ">
    <button type="button" aria-pressed={value === "2d"} onClick={() => onChange("2d")} title="Bản đồ 2D OpenStreetMap cắt theo 4 tỉnh"><MapIcon size={14} />2D · OSM</button>
    <button type="button" aria-pressed={value === "3d"} onClick={() => onChange("3d")} title="Bản đồ địa hình 3D"><Mountain size={14} />3D</button>
  </div>;
}
