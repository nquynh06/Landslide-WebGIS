import { useEffect, useRef, useState } from "react";
import * as Cesium from "cesium";

import { CESIUM_TERRAIN_URL, GEOSERVER_WMS_URL } from "./config";
import { createMapWithinBudget, loadTerrain, pickMapLocation, recoverMapOnce, renderMapFrame, updateSelectedLocation, type MapErrorSource, type TerrainSource } from "./map-services";
import type { ProvinceCollection } from "./types";

export interface MapLocation {
  longitude: number;
  latitude: number;
}

interface Map3DProps {
  boundaries: ProvinceCollection | null;
  selectedProvince: string;
  selectedLocation: MapLocation | null;
  activeWmsLayer: string;
  onLocationPick: (location: MapLocation) => void;
  onTerrainStatus: (status: "loading" | "ready" | "fallback", source?: TerrainSource) => void;
  onMapError: (message: string, source?: MapErrorSource) => void;
}

const terrainExaggeration = 2.5;

function collectPositions(value: unknown, positions: Array<[number, number]>): void {
  if (!Array.isArray(value)) return;
  if (value.length >= 2 && typeof value[0] === "number" && typeof value[1] === "number") {
    positions.push([value[0], value[1]]);
    return;
  }
  for (const child of value) collectPositions(child, positions);
}

function requireArray(value: unknown, description: string): unknown[] {
  if (!Array.isArray(value)) {
    throw new Error(`Ranh giới ${description} không đúng cấu trúc GeoJSON.`);
  }
  return value;
}

function clippingRing(value: unknown, description: string): Cesium.Cartesian3[] {
  const coordinates = requireArray(value, description);
  const positions = coordinates.map((coordinate) => {
    const pair = requireArray(coordinate, description);
    if (typeof pair[0] !== "number" || typeof pair[1] !== "number") {
      throw new Error(`Tọa độ ${description} không phải kinh độ/vĩ độ hợp lệ.`);
    }
    return Cesium.Cartesian3.fromDegrees(pair[0], pair[1]);
  });
  if (positions.length < 3) {
    throw new Error(`Vòng ranh giới ${description} có ít hơn 3 tọa độ.`);
  }
  return positions;
}

function clippingPolygons(boundaries: ProvinceCollection): Cesium.ClippingPolygon[] {
  const polygons: Cesium.ClippingPolygon[] = [];
  for (const feature of boundaries.features) {
    const components =
      feature.geometry.type === "Polygon"
        ? [feature.geometry.coordinates]
        : requireArray(feature.geometry.coordinates, feature.properties.province);
    for (const component of components) {
      const rings = requireArray(component, feature.properties.province);
      if (rings.length === 0) {
        throw new Error(`Thiếu vòng ngoài của tỉnh ${feature.properties.province}.`);
      }
      polygons.push(
        new Cesium.ClippingPolygon({
          positions: clippingRing(rings[0], feature.properties.province),
          holes: rings.slice(1).map((ring) => clippingRing(ring, feature.properties.province)),
        }),
      );
    }
  }
  if (polygons.length === 0) {
    throw new Error("Không có polygon ranh giới để cắt bản đồ.");
  }
  return polygons;
}

function flyToProvince(
  viewer: Cesium.Viewer,
  boundaries: ProvinceCollection,
  province: string | null,
): void {
  const positions: Array<[number, number]> = [];
  for (const feature of boundaries.features) {
    if (province === null || feature.properties.province === province) {
      collectPositions(feature.geometry.coordinates, positions);
    }
  }
  if (!positions.length) return;

  const longitudes = positions.map((position) => position[0]!);
  const latitudes = positions.map((position) => position[1]!);
  const west = Math.min(...longitudes);
  const east = Math.max(...longitudes);
  const south = Math.min(...latitudes);
  const north = Math.max(...latitudes);
  const centerLongitude = (west + east) / 2;
  const centerLatitude = (south + north) / 2;
  const latitudeSpan = (north - south) * 111_000;
  const longitudeSpan =
    (east - west) *
    111_000 *
    Math.cos(Cesium.Math.toRadians(centerLatitude));
  const altitude = Math.max(100_000, Math.max(latitudeSpan, longitudeSpan));
  const pitch = Cesium.Math.toRadians(-75);
  const cameraLatitude =
    centerLatitude -
    altitude / Math.tan(Math.abs(pitch)) / 111_000;

  viewer.camera.setView({
    destination: Cesium.Cartesian3.fromDegrees(
      centerLongitude,
      cameraLatitude,
      altitude,
    ),
    orientation: {
      heading: 0,
      pitch,
      roll: 0,
    },
  });
  viewer.scene.requestRender();
}

export function Map3D({
  boundaries,
  selectedProvince,
  selectedLocation,
  activeWmsLayer,
  onLocationPick,
  onTerrainStatus,
  onMapError,
}: Map3DProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const [contextVersion, setContextVersion] = useState(0);
  const [graphicsStatus, setGraphicsStatus] = useState<"ready" | "lost" | "error">("ready");
  const [lightMode, setLightMode] = useState(false);
  const recoveryAttempts = useRef(0);
  const onLocationPickRef = useRef(onLocationPick);
  const onTerrainStatusRef = useRef(onTerrainStatus);
  const onMapErrorRef = useRef(onMapError);

  onLocationPickRef.current = onLocationPick;
  onTerrainStatusRef.current = onTerrainStatus;
  onMapErrorRef.current = onMapError;

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let active = true;
    onTerrainStatusRef.current("loading");
    let viewer: Cesium.Viewer;
    try {
      viewer = createMapWithinBudget(container, () => new Cesium.Viewer(container, {
        baseLayer: false,
        baseLayerPicker: false,
        animation: false,
        timeline: false,
        geocoder: false,
        homeButton: false,
        sceneModePicker: false,
        navigationHelpButton: false,
        fullscreenButton: false,
        infoBox: false,
        selectionIndicator: false,
        terrainProvider: new Cesium.EllipsoidTerrainProvider(),
        scene3DOnly: true,
        requestRenderMode: true,
        maximumRenderTimeChange: Infinity,
        useDefaultRenderLoop: false,
        showRenderLoopErrors: false,
        useBrowserRecommendedResolution: true,
        msaaSamples: 1,
        orderIndependentTranslucency: false,
        contextOptions: { webgl: { antialias: false, powerPreference: "default" } },
      }));
    } catch {
      setGraphicsStatus("error");
      onMapErrorRef.current("Không tạo được bản đồ WebGL. Thử tải lại bản đồ ở chế độ nhẹ.", "webgl");
      return;
    }
    viewerRef.current = viewer;
    setGraphicsStatus("ready");
    onMapErrorRef.current("", "webgl");
    onMapErrorRef.current("", "basemap");
    const canvas = viewer.canvas;
    const gl = canvas.getContext("webgl2") ?? canvas.getContext("webgl");
    let contextUnavailable = false;
    let renderingFailed = false;
    let frameId = 0;
    let lastFrameTime = -Infinity;
    let recoveryTimer: ReturnType<typeof setTimeout> | undefined;
    const recover = () => {
      clearTimeout(recoveryTimer);
      if (!active) return;
      recoverMapOnce(recoveryAttempts, () => {
        setLightMode(true);
        setContextVersion((version) => version + 1);
      });
    };
    const onContextLost = (event: Event) => {
      event.preventDefault();
      if (!active) return;
      // CSS size can remain positive while WebGL's drawing buffer becomes 0x0.
      contextUnavailable = true;
      setGraphicsStatus("lost");
      onMapErrorRef.current("Đồ họa WebGL bị gián đoạn. Đang chờ trình duyệt khôi phục bản đồ.", "webgl");
      // One bounded retry prevents an indefinitely blank map without a rebuild loop.
      if (recoveryAttempts.current === 0) {
        recoveryTimer = setTimeout(() => {
          if (!active || !contextUnavailable) return;
          recover();
        }, 2000);
      }
    };
    const onContextRestored = () => {
      if (!active) return;
      // Cesium's GPU resources must be rebuilt, not resumed on the old context.
      recover();
    };
    canvas.addEventListener("webglcontextlost", onContextLost);
    canvas.addEventListener("webglcontextrestored", onContextRestored);
    const removeRenderError = viewer.scene.renderError.addEventListener((_scene, error: Error) => {
      renderingFailed = true;
      setGraphicsStatus("error");
      onMapErrorRef.current(`Không thể vẽ bản đồ: ${error.message}`, "webgl");
    });
    const renderFrame = (frameTime: number) => {
      if (!active || renderingFailed) return;
      try {
        if (!document.hidden && !contextUnavailable && gl && frameTime - lastFrameTime >= 1000 / 30) {
          lastFrameTime = frameTime;
          renderMapFrame(viewer, gl);
        }
      } catch (error: unknown) {
        renderingFailed = true;
        setGraphicsStatus("error");
        onMapErrorRef.current(error instanceof Error ? error.message : "Không thể vẽ bản đồ.", "webgl");
        return;
      }
      frameId = requestAnimationFrame(renderFrame);
    };
    frameId = requestAnimationFrame(renderFrame);
    viewer.scene.highDynamicRange = false;
    viewer.scene.postProcessStages.fxaa.enabled = false;
    viewer.scene.globe.maximumScreenSpaceError = 4;
    viewer.scene.globe.tileCacheSize = 40;
    viewer.scene.globe.enableLighting = true;
    viewer.scene.verticalExaggeration = terrainExaggeration;
    viewer.scene.skyBox = undefined;
    viewer.scene.skyAtmosphere = undefined;
    viewer.scene.backgroundColor = Cesium.Color.fromCssColorString("#e8eee8");
    viewer.camera.setView({
      destination: Cesium.Cartesian3.fromDegrees(103.8, 21.7, 620000),
      orientation: {
        heading: 0,
        pitch: Cesium.Math.toRadians(-55),
        roll: 0,
      },
    });

    const osmProvider = new Cesium.OpenStreetMapImageryProvider({
      url: "https://tile.openstreetmap.org/",
    });
    osmProvider.errorEvent.addEventListener((error) => {
      if (active) onMapErrorRef.current(`Không tải được nền bản đồ: ${error.message}`, "basemap");
    });
    viewer.imageryLayers.addImageryProvider(osmProvider);

    onMapErrorRef.current("", "terrain");
    const terrain = lightMode
      ? Promise.resolve({ provider: new Cesium.EllipsoidTerrainProvider(), source: "ellipsoid" as const })
      : loadTerrain(CESIUM_TERRAIN_URL);
    void terrain
      .then(({ provider, source }) => {
        if (!active) return;
        viewer.terrainProvider = provider;
        viewer.scene.globe.depthTestAgainstTerrain = source !== "ellipsoid";
        viewer.scene.requestRender();
        onTerrainStatusRef.current(source === "ellipsoid" ? "fallback" : "ready", source);
        if (source === "ellipsoid" && !lightMode) {
          onMapErrorRef.current("Không tải được dữ liệu cao độ local hoặc Esri; bản đồ đang hiển thị địa cầu không có cao độ.", "terrain");
        }
      })
      .catch(() => {
        if (!active) return;
        onTerrainStatusRef.current("fallback", "ellipsoid");
        onMapErrorRef.current("Không tải được dịch vụ địa hình; bản đồ đang dùng địa cầu 3D không có cao độ.", "terrain");
      });

    const clickHandler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);
    clickHandler.setInputAction((movement: Cesium.ScreenSpaceEventHandler.PositionedEvent) => {
      const location = pickMapLocation(viewer, movement.position);
      if (location) onLocationPickRef.current(location);
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

    return () => {
      active = false;
      clearTimeout(recoveryTimer);
      cancelAnimationFrame(frameId);
      removeRenderError();
      canvas.removeEventListener("webglcontextlost", onContextLost);
      canvas.removeEventListener("webglcontextrestored", onContextRestored);
      clickHandler.destroy();
      viewer.destroy();
      viewerRef.current = null;
    };
  }, [contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !boundaries) return;
    onMapErrorRef.current("", "boundaries");
    if (lightMode) return;

    try {
      viewer.scene.globe.clippingPolygons = new Cesium.ClippingPolygonCollection({
        polygons: clippingPolygons(boundaries),
        inverse: true,
      });
      viewer.scene.requestRender();
    } catch (error: unknown) {
      onMapErrorRef.current(
        error instanceof Error ? `Không cắt được bản đồ theo ranh giới tỉnh: ${error.message}` : "Không cắt được bản đồ theo ranh giới tỉnh.",
        "boundaries",
      );
    }
  }, [boundaries, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !boundaries) return;

    let active = true;
    let source: Cesium.GeoJsonDataSource | undefined;
    void Cesium.GeoJsonDataSource.load(boundaries, {
      clampToGround: true,
      stroke: Cesium.Color.fromCssColorString("#80a99a"),
      strokeWidth: 2,
      fill: Cesium.Color.fromCssColorString("#64a98a").withAlpha(0.13),
    }).then((dataSource) => {
      if (!active) return;
      source = dataSource;
      void viewer.dataSources.add(dataSource);
      viewer.scene.requestRender();
    }).catch((error: unknown) => {
      if (active) {
        onMapErrorRef.current(error instanceof Error ? error.message : "Không hiển thị được ranh giới tỉnh.", "boundaries");
      }
    });

    return () => {
      active = false;
      if (source && !viewer.isDestroyed()) {
        void viewer.dataSources.remove(source, true);
      }
    };
  }, [boundaries, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (viewer && boundaries) flyToProvince(viewer, boundaries, selectedProvince || null);
  }, [boundaries, selectedProvince, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    onMapErrorRef.current("", "wms");
    if (!viewer || !activeWmsLayer || !GEOSERVER_WMS_URL) return;

    let active = true;
    let removeErrorListener: (() => void) | undefined;
    let imagery: Cesium.ImageryLayer;
    try {
      const provider = new Cesium.WebMapServiceImageryProvider({
        url: GEOSERVER_WMS_URL,
        layers: activeWmsLayer,
        parameters: {
          format: "image/png",
          transparent: true,
          version: "1.1.1",
        },
      });
      removeErrorListener = provider.errorEvent.addEventListener(() => {
        if (active) onMapErrorRef.current(`Không tải được lớp WMS ${activeWmsLayer}. Kiểm tra GeoServer đang chạy, lớp đã Publish và CORS.`, "wms");
      });
      imagery = viewer.imageryLayers.addImageryProvider(provider);
    } catch (error: unknown) {
      onMapErrorRef.current(
        error instanceof Error ? error.message : `Không khởi tạo được lớp WMS ${activeWmsLayer}.`,
        "wms",
      );
      removeErrorListener?.();
      return;
    }
    imagery.alpha = 0.72;
    return () => {
      active = false;
      removeErrorListener?.();
      if (!viewer.isDestroyed()) viewer.imageryLayers.remove(imagery, true);
    };
  }, [activeWmsLayer, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    updateSelectedLocation(viewer, selectedLocation);
  }, [selectedLocation, contextVersion, lightMode]);

  return <>
    <div className="map-canvas" ref={containerRef} aria-label="Bản đồ địa hình 3D" />
    {(graphicsStatus !== "ready" || lightMode) && <div className="map-recovery" role="status">
      <span>{graphicsStatus !== "ready" ? "Bản đồ bị gián đoạn đồ họa." : "Đang dùng chế độ nhẹ, tạm tắt cao độ. Vẫn có thể chọn điểm và dự đoán."}</span>
      <button type="button" onClick={() => {
        setLightMode(true);
        setContextVersion((version) => version + 1);
      }}>Tải lại bản đồ nhẹ</button>
    </div>}
  </>;
}
