import * as Cesium from "cesium";
import type { ProvinceCollection } from "./types";

type Rings = Cesium.Cartographic[][];
export const blockFloor = -2000; // Display plinth only, not a measured geological depth.

export function blockBoundary(collection: ProvinceCollection): Rings[] {
  const polygons: Rings[] = [];
  for (const feature of collection.features) {
    const components = feature.geometry.type === "Polygon" ? [feature.geometry.coordinates] : feature.geometry.coordinates;
    if (!Array.isArray(components)) throw new Error("Đường bao khối không hợp lệ.");
    for (const component of components) {
      if (!Array.isArray(component) || !component.length) throw new Error("Thiếu đường bao khối.");
      polygons.push(component.map((ring: unknown) => {
        if (!Array.isArray(ring) || ring.length < 3) throw new Error("Vòng đường bao khối không hợp lệ.");
        const corners = ring.map((pair: unknown) => {
          if (!Array.isArray(pair) || !Number.isFinite(pair[0]) || !Number.isFinite(pair[1]) ||
              Math.abs(pair[0]) > 180 || Math.abs(pair[1]) > 90) throw new Error("Tọa độ đường bao khối không hợp lệ.");
          return Cesium.Cartographic.fromDegrees(pair[0], pair[1]);
        });
        if (!Cesium.Cartographic.equals(corners[0]!, corners[corners.length - 1]!)) corners.push(Cesium.Cartographic.clone(corners[0]!));
        const positions: Cesium.Cartographic[] = [];
        for (let index = 1; index < corners.length; index++) {
          const edge = new Cesium.EllipsoidGeodesic(corners[index - 1], corners[index]);
          const steps = Math.max(1, Math.ceil(edge.surfaceDistance / 250));
          for (let step = 0; step < steps; step++) positions.push(edge.interpolateUsingFraction(step / steps));
        }
        positions.push(Cesium.Cartographic.clone(positions[0]!));
        return positions;
      }));
    }
  }
  if (!polygons.length) throw new Error("Chưa có đường bao vùng nghiên cứu.");
  return polygons;
}

export async function sampleBlockBoundary(collection: ProvinceCollection, provider: Cesium.TerrainProvider, signal?: AbortSignal) {
  signal?.throwIfAborted();
  const polygons = blockBoundary(collection);
  const positions = polygons.flat(2);
  const tiles = new Map<string, { level: number; positions: Cesium.Cartographic[] }>();
  for (const point of positions) {
    const level = provider.availability?.computeMaximumLevelAtPosition(point) ?? 11;
    if (level < 0) throw new Error("Đường bao nằm ngoài phạm vi dữ liệu cao độ.");
    const tile = provider.tilingScheme.positionToTileXY(point, level);
    if (!tile) throw new Error("Không xác định được tile ở đường bao.");
    const key = `${level}/${tile.x}/${tile.y}`;
    if (!tiles.has(key)) tiles.set(key, { level, positions: [] });
    tiles.get(key)!.positions.push(point);
  }
  // Sampling the whole perimeter at once bypasses Cesium's render-request throttle.
  // Four tile requests at a time avoid flooding the local HTTP server.
  const queue = [...tiles.values()];
  let failed = false;
  await Promise.all(Array.from({ length: Math.min(4, queue.length) }, async () => {
    while (!signal?.aborted && !failed) {
      const tile = queue.pop();
      if (!tile) break;
      try {
        await Cesium.sampleTerrain(provider, tile.level, tile.positions, true);
      } catch (error) {
        failed = true;
        throw error;
      }
    }
  }));
  signal?.throwIfAborted();
  if (positions.some(point => !Number.isFinite(point.height))) throw new Error("Thiếu cao độ ở đường bao; chưa thể tạo đế kín.");
  return polygons;
}

export function createTerrainBlock(viewer: Cesium.Viewer, polygons: Rings[], exaggeration: number, color: string) {
  const source = new Cesium.CustomDataSource("terrain-block");
  const walls: Array<{ ring: Cesium.Cartographic[]; entity: Cesium.Entity; heights: number[] }> = [];
  const material = Cesium.Color.fromCssColorString(color);
  const positions = (ring: Cesium.Cartographic[]) => ring.map(point => Cesium.Cartesian3.fromRadians(point.longitude, point.latitude));
  for (const rings of polygons) {
    source.entities.add({ polygon: {
      hierarchy: new Cesium.PolygonHierarchy(positions(rings[0]!), rings.slice(1).map(ring => new Cesium.PolygonHierarchy(positions(ring)))),
      height: blockFloor, extrudedHeight: blockFloor - 20, material,
      outline: false, closeTop: true, closeBottom: true,
    } });
    for (const ring of rings) {
      const entity = source.entities.add({ wall: {
        positions: positions(ring), minimumHeights: ring.map(() => blockFloor),
        maximumHeights: ring.map(point => point.height * exaggeration), material, outline: false,
      } });
      walls.push({ ring, entity, heights: [] });
    }
  }
  function refresh() {
    if (viewer.isDestroyed()) return;
    for (const wall of walls) {
      const heights = wall.ring.map(point => {
        const height = viewer.scene.globe.getHeight(point);
        // Globe.getHeight already returns the exaggerated visible surface height.
        return (Number.isFinite(height) ? height! : point.height * exaggeration) + 0.5;
      });
      if (heights.some((height, index) => Math.abs(height - (wall.heights[index] ?? Infinity)) > 2)) {
        wall.entity.wall!.maximumHeights = new Cesium.ConstantProperty(heights);
        wall.heights = heights;
      }
    }
    viewer.scene.requestRender();
  }
  refresh();
  return { source, refresh };
}
