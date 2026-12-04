import * as Cesium from "cesium";

export type DisplayMode = "osm" | "satellite" | "elevation" | "solid" | "geology";
export const palettes = {
  natural: { name: "Địa hình tự nhiên", colors: ["#397e61", "#9dbb75", "#e5d492", "#b48c61", "#806455", "#f4f2e9"] },
  spectrum: { name: "Xanh – vàng – đỏ", colors: ["#244ba0", "#42a6b3", "#61b957", "#e6dc55", "#e27739", "#a82630", "#fff0e6"] },
  gray: { name: "Thang xám", colors: ["#434a4e", "#a2a8a9", "#f4f4f0"] },
};
export interface TerrainDisplay {
  mode: DisplayMode;
  palette: keyof typeof palettes;
  surfaceColor: string;
  baseColor: string;
  contours: boolean;
  contourSpacing: number;
  exaggeration: number;
  showBase: boolean;
  quality: "detail" | "balanced";
  reliefLighting: boolean;
}
export const defaultTerrainDisplay: TerrainDisplay = {
  mode: "osm", palette: "natural", surfaceColor: "#b9a45b", baseColor: "#454940",
  contours: false, contourSpacing: 250, exaggeration: 2.5, showBase: false,
  quality: "detail", reliefLighting: true,
};
export const elevationRange = { minimum: 0, maximum: 3500 };

export function elevationGradient(palette: keyof typeof palettes) {
  return `linear-gradient(to right, ${palettes[palette].colors.join(", ")})`;
}

export const lithologyGroups: Record<string, { label: string; color: string }> = {
  sm: { label: "Trầm tích hỗn hợp", color: "#d4ad68" },
  ss: { label: "Trầm tích vụn silic", color: "#b6ba75" },
  sc: { label: "Trầm tích carbonat", color: "#78b5c9" },
  su: { label: "Trầm tích bở rời", color: "#f0dfa3" },
  pa: { label: "Đá xâm nhập axit", color: "#d79491" },
  pb: { label: "Đá xâm nhập bazơ", color: "#8982ac" },
  vb: { label: "Đá núi lửa bazơ", color: "#807c99" },
  mt: { label: "Đá biến chất", color: "#bd91b4" },
};
export function lithologyStyle(properties: { xx: string | null; litho: string | null }) {
  const group = (properties.xx || properties.litho?.slice(0, 2) || "").trim().toLowerCase();
  return lithologyGroups[group] ?? { label: "Chưa phân nhóm", color: "#a8ada8" };
}

export function terrainMaterial(display: TerrainDisplay): Cesium.Material | undefined {
  let shading: { type: string; uniforms: Record<string, unknown> } | undefined;
  if (display.mode === "elevation") {
    const canvas = document.createElement("canvas");
    canvas.width = 256; canvas.height = 1;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Không tạo được bảng màu cao độ.");
    const ramp = context.createLinearGradient(0, 0, 256, 0);
    const colors = palettes[display.palette].colors;
    colors.forEach((color, index) => ramp.addColorStop(index / (colors.length - 1), color));
    context.fillStyle = ramp; context.fillRect(0, 0, 256, 1);
    shading = { type: "ElevationRamp", uniforms: {
      // Cesium passes exaggerated heights to globe materials; keep legend values in real meters.
      image: canvas, minimumHeight: elevationRange.minimum * display.exaggeration,
      maximumHeight: elevationRange.maximum * display.exaggeration,
    } };
  } else if (display.mode !== "osm" && display.mode !== "satellite") {
    shading = { type: "Color", uniforms: {
      color: Cesium.Color.fromCssColorString(display.mode === "solid" ? display.surfaceColor : "#d0d0c4"),
    } };
  }
  if (!display.contours) return shading ? new Cesium.Material({ fabric: shading }) : undefined;
  const contour = { type: "ElevationContour", uniforms: {
    color: Cesium.Color.fromCssColorString("#29372e").withAlpha(0.55),
    spacing: display.contourSpacing * display.exaggeration, width: 1,
  } };
  if (!shading) return new Cesium.Material({ fabric: contour });
  return new Cesium.Material({ fabric: {
    materials: { shading, contour },
    components: {
      diffuse: "mix(shading.diffuse, contour.diffuse, contour.alpha)", alpha: "1.0",
    },
  } });
}

export function configureTerrainRendering(scene: Cesium.Scene, display: TerrainDisplay, lightMode: boolean, flat = false) {
  const detail = !lightMode && display.quality === "detail";
  // Regional views need a subpixel threshold; 1px still selects coarse level 7–8 tiles.
  scene.globe.maximumScreenSpaceError = flat ? 1 : detail ? 0.125 : 4;
  scene.fog.enabled = !flat && !detail;
  scene.globe.tileCacheSize = flat ? 80 : detail ? 160 : 40;
  scene.globe.enableLighting = display.reliefLighting;
  const imagery = display.mode === "osm" || display.mode === "satellite";
  scene.globe.lambertDiffuseMultiplier = imagery ? 0.65 : 0.85;
  scene.globe.vertexShadowDarkness = imagery ? 0.4 : 0.2;
  // Fixed NW illumination at 35° over the study area makes relief readable at any clock time.
  const altitude = Cesium.Math.toRadians(35);
  const horizontal = Math.cos(altitude) / Math.sqrt(2);
  const frame = Cesium.Transforms.eastNorthUpToFixedFrame(Cesium.Cartesian3.fromDegrees(103.8, 21.7));
  const direction = Cesium.Matrix4.multiplyByPointAsVector(frame,
    new Cesium.Cartesian3(horizontal, -horizontal, -Math.sin(altitude)), new Cesium.Cartesian3());
  scene.light = new Cesium.DirectionalLight({ direction: Cesium.Cartesian3.normalize(direction, direction) });
  scene.requestRender();
}
