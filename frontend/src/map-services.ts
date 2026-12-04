import * as Cesium from "cesium";

export type TerrainSource = "local" | "esri" | "ellipsoid";
export type MapErrorSource = "webgl" | "terrain" | "basemap" | "boundaries" | "wms" | "block" | "lithology" | "satellite";

const publicTerrainUrl =
  "https://elevation3d.arcgis.com/arcgis/rest/services/WorldElevation3D/Terrain3D/ImageServer";

export const satelliteImageryUrl = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer";

export async function loadSatelliteImagery(onTileSuccess?: () => void) {
  // The ArcGIS provider reads the service's current source credits from its metadata.
  const provider = await Cesium.ArcGisMapServerImageryProvider.fromUrl(satelliteImageryUrl, { enablePickFeatures: false });
  if (onTileSuccess) {
    const requestImage = provider.requestImage;
    provider.requestImage = (...args: Parameters<typeof requestImage>) => {
      const request = requestImage.apply(provider, args);
      // Preserve undefined when Cesium throttles; successful later tiles can clear transient errors.
      return request?.then(image => { onTileSuccess(); return image; });
    };
  }
  return provider;
}

export function renderMapFrame(viewer: Cesium.Viewer, gl: WebGLRenderingContext | WebGL2RenderingContext) {
  const { clientWidth: width, clientHeight: height } = viewer.canvas;
  if (gl.isContextLost() || width <= 0 || height <= 0) return;
  // Cap the GPU framebuffer even on large/HiDPI monitors; CSS map size is unchanged.
  viewer.resolutionScale = Math.min(1, 1280 / width, 800 / height);
  viewer.resize();
  if (!gl.isContextLost() && gl.drawingBufferWidth > 0 && gl.drawingBufferHeight > 0) viewer.render();
}

export function createMapWithinBudget<T>(container: HTMLElement, create: () => T): T {
  const { maxWidth, maxHeight } = container.style;
  try {
    // Cesium allocates its first canvas before resolutionScale can be assigned.
    container.style.maxWidth = "1280px";
    container.style.maxHeight = "800px";
    return create();
  } catch (error) {
    container.replaceChildren();
    throw error;
  } finally {
    container.style.maxWidth = maxWidth;
    container.style.maxHeight = maxHeight;
  }
}

export function recoverMapOnce(budget: { current: number }, rebuild: () => void): boolean {
  if (budget.current >= 1) return false;
  budget.current += 1;
  rebuild();
  return true;
}

export async function loadTerrain(localUrl: string): Promise<{
  provider: Cesium.TerrainProvider;
  source: TerrainSource;
}> {
  if (localUrl) {
    try {
      // Cesium treats a metadata 404 as legacy heightmap success; require a real tileset.
      const resource = new Cesium.Resource({ url: localUrl });
      resource.appendForwardSlash();
      await Cesium.Resource.fetchJson({ url: resource.getDerivedResource({ url: "layer.json" }).url });
      return { provider: await Cesium.CesiumTerrainProvider.fromUrl(localUrl, { requestVertexNormals: true }), source: "local" };
    } catch {
      // A stopped local tile server should not prevent loading public elevation.
    }
  }
  try {
    return { provider: await Cesium.ArcGISTiledElevationTerrainProvider.fromUrl(publicTerrainUrl), source: "esri" };
  } catch {
    return { provider: new Cesium.EllipsoidTerrainProvider(), source: "ellipsoid" };
  }
}

export function pickMapLocation(viewer: Cesium.Viewer, screen: Cesium.Cartesian2) {
  const ray = viewer.camera.getPickRay(screen);
  const position = ray && viewer.scene.globe.pick(ray, viewer.scene);
  if (!position) return null;
  const point = Cesium.Cartographic.fromCartesian(position);
  return {
    longitude: Cesium.Math.toDegrees(point.longitude),
    latitude: Cesium.Math.toDegrees(point.latitude),
  };
}

export function pickedMarkerId(picked: { id?: unknown; primitive?: unknown } | undefined): string | null {
  // An entity may also own a ground circle. Intercept only the pin/label itself.
  return picked?.id instanceof Cesium.Entity &&
    (picked.primitive instanceof Cesium.Billboard || picked.primitive instanceof Cesium.Label)
    ? picked.id.id : null;
}

export function locationPin(color = "#e56c4f"): string {
  // A vector asset stays sharp on HiDPI screens; the bottom tip is the picked coordinate.
  return `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="36" height="46" viewBox="0 0 36 46"><path d="M18 44S2 27 2 18a16 16 0 1 1 32 0c0 9-16 26-16 26Z" fill="${color}" stroke="white" stroke-width="2.5"/><circle cx="18" cy="18" r="6" fill="white"/></svg>`)}`;
}

export function analysisCircle(color = "#e56c4f") {
  return {
    semiMajorAxis: 3500,
    semiMinorAxis: 3500,
    material: Cesium.Color.fromCssColorString(color).withAlpha(0.1),
    heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
    classificationType: Cesium.ClassificationType.TERRAIN,
  };
}

export function analysisOutline(location: { longitude: number; latitude: number }, color = "#e56c4f") {
  const geometry = Cesium.CircleOutlineGeometry.createGeometry(new Cesium.CircleOutlineGeometry({
    center: Cesium.Cartesian3.fromDegrees(location.longitude, location.latitude), radius: 3500, granularity: 0.004,
  }));
  const values = geometry?.attributes.position?.values;
  const positions: Cesium.Cartesian3[] = [];
  if (values) {
    const packed = Array.from(values);
    for (let i = 0; i < packed.length; i += 3) positions.push(Cesium.Cartesian3.fromArray(packed, i));
    if (positions[0]) positions.push(positions[0]);
  }
  return { positions, show: false, width: 2, clampToGround: true, material: Cesium.Color.fromCssColorString(color) };
}

export function updateSelectedLocation(viewer: Cesium.Viewer, location: { longitude: number; latitude: number } | null) {
  viewer.entities.removeById("prediction-location");
  if (location) {
    viewer.entities.add({
      id: "prediction-location",
      name: "Vị trí đang chọn",
      position: Cesium.Cartesian3.fromDegrees(
        location.longitude,
        location.latitude,
      ),
      billboard: {
        show: false,
        image: locationPin(),
        width: 32,
        height: 42,
        verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
        heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
      },
      ellipse: analysisCircle(),
      polyline: analysisOutline(location),
      label: {
        show: false,
        text: "Điểm đánh giá",
        font: "12px sans-serif",
        fillColor: Cesium.Color.WHITE,
        outlineColor: Cesium.Color.fromCssColorString("#10231e"),
        outlineWidth: 3,
        style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        pixelOffset: new Cesium.Cartesian2(0, -52),
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
        heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
      },
    });
  }
  viewer.scene.requestRender();
}
