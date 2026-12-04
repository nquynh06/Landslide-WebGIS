import * as Cesium from "cesium";
import type { TerrainDisplay } from "./terrain-display";
import type { ProvinceCollection } from "./types";

export type MapViewMode = "2d" | "3d";

export function mapViewOptions(mode: MapViewMode) {
  return {
    sceneMode: mode === "2d" ? Cesium.SceneMode.SCENE2D : Cesium.SceneMode.SCENE3D,
    scene3DOnly: mode === "3d",
    mapProjection: mode === "2d" ? new Cesium.WebMercatorProjection() : new Cesium.GeographicProjection(),
  };
}

export function displayForView(mode: MapViewMode, preferred: TerrainDisplay): TerrainDisplay {
  return mode === "3d" ? preferred : { ...preferred, mode: "osm", exaggeration: 1,
    showBase: false, contours: false, reliefLighting: false, quality: "balanced" };
}

function inRing(longitude: number, latitude: number, value: unknown): boolean {
  if (!Array.isArray(value) || value.length < 3) return false;
  let inside = false;
  for (let i = 0; i < value.length; i++) {
    const a = value[i], b = value[(i + 1) % value.length];
    if (!Array.isArray(a) || !Array.isArray(b) ||
        ![a[0], a[1], b[0], b[1]].every(n => typeof n === "number" && Number.isFinite(n))) continue;
    const [x1, y1] = a as [number, number], [x2, y2] = b as [number, number];
    const cross = (longitude - x1) * (y2 - y1) - (latitude - y1) * (x2 - x1);
    if (Math.abs(cross) < 1e-10 && longitude >= Math.min(x1, x2) && longitude <= Math.max(x1, x2)
        && latitude >= Math.min(y1, y2) && latitude <= Math.max(y1, y2)) return true;
    if ((y1 > latitude) !== (y2 > latitude) && longitude < (x2 - x1) * (latitude - y1) / (y2 - y1) + x1) inside = !inside;
  }
  return inside;
}

/** Match the displayed polygon mask, including holes; blank space is not selectable. */
export function locationInBoundaries(location: { longitude: number; latitude: number }, boundaries: ProvinceCollection | null): boolean {
  return boundaries?.features.some(feature => {
    const polygons = feature.geometry.type === "Polygon" ? [feature.geometry.coordinates] : feature.geometry.coordinates;
    return Array.isArray(polygons) && polygons.some(rings => Array.isArray(rings)
      && inRing(location.longitude, location.latitude, rings[0])
      && !rings.slice(1).some(hole => inRing(location.longitude, location.latitude, hole)));
  }) ?? false;
}
