import { useEffect, useMemo, useRef, useState } from "react";
import * as Cesium from "cesium";

import { CESIUM_TERRAIN_URL, GEOSERVER_WMS_URL } from "./config";
import { pickedMarkerId, analysisOutline, analysisCircle, locationPin, createMapWithinBudget, loadTerrain, loadSatelliteImagery, pickMapLocation, recoverMapOnce, renderMapFrame, updateSelectedLocation, type MapErrorSource, type TerrainSource } from "./map-services";
import type { ProvinceCollection, LithologyCollection, LocationAddress, PredictionResult, RegionPredictionPoint } from "./types";
import { MapPointPopup } from "./MapPointPopup";
import { MapSelectionOverlay, type OverlayPin } from "./MapSelectionOverlay";
import { popupPlacement } from "./popup-placement";
import { displayForView, locationInBoundaries, mapViewOptions, type MapViewMode } from "./map-view";
import { getStudyOutline } from "./api";
import { defaultTerrainDisplay, terrainMaterial, configureTerrainRendering, lithologyStyle, type TerrainDisplay } from "./terrain-display";
import { sampleBlockBoundary, createTerrainBlock } from "./terrain-block";

export interface MapLocation {
  longitude: number;
  latitude: number;
}

interface Map3DProps {
  viewMode?: MapViewMode;
  boundaries: ProvinceCollection | null;
  selectedProvince: string;
  selectedLocation: MapLocation | null;
  regionPoints?: RegionPredictionPoint[];
  focusedRegion?: RegionPredictionPoint | null;
  selectedAddress?: LocationAddress | null;
  addressError?: string;
  prediction?: PredictionResult | null;
  onRegionPick?: (point: RegionPredictionPoint) => void;
  activeWmsLayer: string;
  display?: TerrainDisplay;
  lithology?: LithologyCollection | null;
  onLocationPick: (location: MapLocation) => void;
  onTerrainStatus: (status: "loading" | "ready" | "fallback", source?: TerrainSource) => void;
  onMapError: (message: string, source?: MapErrorSource) => void;
}

const noRegionPoints: RegionPredictionPoint[] = [];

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
  pitchDegrees = -75,
): void {
  const positions: Array<[number, number]> = [];
  for (const feature of boundaries.features) {
    if (province === null || feature.properties.province === province) {
      collectPositions(feature.geometry.coordinates, positions);
    }
  }
  if (!positions.length) return;

  if (viewer.scene.mode === Cesium.SceneMode.SCENE2D) {
    viewer.camera.setView({ destination: Cesium.Rectangle.fromCartesianArray(positions.map(([longitude, latitude]) => Cesium.Cartesian3.fromDegrees(longitude, latitude))) });
    viewer.scene.requestRender();
    return;
  }

  const sphere = Cesium.BoundingSphere.fromPoints(positions.map(([longitude, latitude]) => Cesium.Cartesian3.fromDegrees(longitude, latitude, 1000)));
  viewer.camera.viewBoundingSphere(sphere, new Cesium.HeadingPitchRange(0, Cesium.Math.toRadians(pitchDegrees), Math.max(100000, sphere.radius * 3)));
  viewer.camera.lookAtTransform(Cesium.Matrix4.IDENTITY);
  viewer.scene.requestRender();
}

export function Map3D(props: Map3DProps) {
  const [popupOpen, setPopupOpen] = useState(true);
  const [popupExpanded, setPopupExpanded] = useState(false);
  const location = props.focusedRegion ?? props.selectedLocation;
  useEffect(() => { setPopupOpen(true); }, [location]);
  useEffect(() => { setPopupExpanded(false); }, [location?.longitude, location?.latitude]);
  // A switch releases the old WebGL scene before creating the other projection.
  // Prediction/selection state belongs to App and survives this keyed canvas.
  return <MapCanvas key={props.viewMode ?? "3d"} {...props} popupOpen={popupOpen} popupExpanded={popupExpanded}
    setPopupOpen={setPopupOpen} setPopupExpanded={setPopupExpanded} />;
}

function MapCanvas({
  viewMode = "3d",
  boundaries,
  selectedProvince,
  selectedLocation,
  regionPoints = noRegionPoints,
  focusedRegion = null,
  selectedAddress,
  addressError,
  prediction,
  onRegionPick,
  activeWmsLayer,
  onLocationPick,
  onTerrainStatus,
  onMapError,
  display: preferredDisplay = defaultTerrainDisplay,
  lithology,
  popupOpen,
  popupExpanded,
  setPopupOpen,
  setPopupExpanded,
}: Map3DProps & { popupOpen: boolean; popupExpanded: boolean; setPopupOpen: (open: boolean) => void; setPopupExpanded: (open: boolean) => void }) {
  const display = useMemo(() => displayForView(viewMode, preferredDisplay), [viewMode, preferredDisplay]);
  const flat = viewMode === "2d";
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const [mapViewer, setMapViewer] = useState<Cesium.Viewer | null>(null);
  const cameraReadyRef = useRef(false);
  const [cameraVersion, setCameraVersion] = useState(0);
  const osmRef = useRef<Cesium.ImageryLayer | null>(null);
  const [outline, setOutline] = useState<ProvinceCollection | null>(null);
  const visibleBoundariesRef = useRef(boundaries);
  visibleBoundariesRef.current = outline?.features.length ? outline : boundaries;
  const [loadedTerrain, setLoadedTerrain] = useState<Cesium.TerrainProvider | null>(null);
  const [blockSamples, setBlockSamples] = useState<{
    outline: ProvinceCollection; provider: Cesium.TerrainProvider;
    polygons: Awaited<ReturnType<typeof sampleBlockBoundary>>;
  } | null>(null);
  const [blockLoading, setBlockLoading] = useState(false);
  const [satelliteStatus, setSatelliteStatus] = useState<"loading" | "ready" | "error">("loading");
  const [terrainPending, setTerrainPending] = useState(0);
  const [contextVersion, setContextVersion] = useState(0);
  const [graphicsStatus, setGraphicsStatus] = useState<"ready" | "lost" | "error">("ready");
  const [lightMode, setLightMode] = useState(false);
  const recoveryAttempts = useRef(0);
  const onLocationPickRef = useRef(onLocationPick);
  const onTerrainStatusRef = useRef(onTerrainStatus);
  const onMapErrorRef = useRef(onMapError);
  const regionPointsRef = useRef(regionPoints);
  const onRegionPickRef = useRef(onRegionPick);
  const popupAnchorRef = useRef<HTMLDivElement>(null);
  const [selectionEffectVersion, setSelectionEffectVersion] = useState(0);
  const initialSelection = useRef(selectedLocation);
  const firstProvinceFrame = useRef(true);

  onLocationPickRef.current = onLocationPick;
  onTerrainStatusRef.current = onTerrainStatus;
  onMapErrorRef.current = onMapError;
  regionPointsRef.current = regionPoints;
  onRegionPickRef.current = onRegionPick;

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let active = true;
    cameraReadyRef.current = false;
    firstProvinceFrame.current = true;
    initialSelection.current = selectedLocation;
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
        ...mapViewOptions(viewMode),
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
    setMapViewer(viewer);
    const removeFirstFrame = viewer.scene.postRender.addEventListener(() => {
      removeFirstFrame();
      if (active) { cameraReadyRef.current = true; setCameraVersion(value => value + 1); }
    });
    setLoadedTerrain(null);
    setTerrainPending(0);
    const removeTileProgress = viewer.scene.globe.tileLoadProgressEvent.addEventListener((count: number) => setTerrainPending(count));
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
    viewer.scene.globe.tileCacheSize = 40;
    viewer.scene.verticalExaggeration = flat ? 1 : defaultTerrainDisplay.exaggeration;
    viewer.scene.skyBox = undefined;
    viewer.scene.skyAtmosphere = undefined;
    viewer.scene.backgroundColor = Cesium.Color.fromCssColorString("#e8eee8");
    viewer.scene.globe.show = !flat;
    if (!flat) viewer.camera.setView({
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
    osmRef.current = viewer.imageryLayers.addImageryProvider(osmProvider);

    onMapErrorRef.current("", "terrain");
    const terrain = flat || lightMode
      ? Promise.resolve({ provider: new Cesium.EllipsoidTerrainProvider(), source: "ellipsoid" as const })
      : loadTerrain(CESIUM_TERRAIN_URL);
    void terrain
      .then(({ provider, source }) => {
        if (!active) return;
        viewer.terrainProvider = provider;
        setLoadedTerrain(source === "ellipsoid" ? null : provider);
        viewer.scene.globe.depthTestAgainstTerrain = source !== "ellipsoid";
        viewer.scene.requestRender();
        onTerrainStatusRef.current(flat || source !== "ellipsoid" ? "ready" : "fallback", source);
        if (source === "ellipsoid" && !lightMode && !flat) {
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
      const picked = viewer.scene.pick(movement.position);
      // The temporary ripple must not hide the clickable pin beneath it.
      const markerId = pickedMarkerId(picked) ?? (picked?.id?.id === "selection-pulse"
        ? viewer.scene.drillPick(movement.position, 8).map(pickedMarkerId).find(id => id !== null)
        : null);
      if (markerId) {
        if (markerId.startsWith("region-prediction-")) {
          const rank = Number(markerId.slice("region-prediction-".length));
          const point = regionPointsRef.current.find(p => p.rank === rank);
          if (point) { setPopupOpen(true); setSelectionEffectVersion(value => value + 1); onRegionPickRef.current?.(point); return; }
        }
        if (markerId === "prediction-location") {
          setPopupOpen(true);
          setSelectionEffectVersion(value => value + 1);
          return;
        }
      }
      const location = pickMapLocation(viewer, movement.position);
      if (location && (!flat || locationInBoundaries(location, visibleBoundariesRef.current))) onLocationPickRef.current(location);
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

    return () => {
      active = false;
      clearTimeout(recoveryTimer);
      cancelAnimationFrame(frameId);
      removeFirstFrame();
      removeTileProgress();
      removeRenderError();
      canvas.removeEventListener("webglcontextlost", onContextLost);
      canvas.removeEventListener("webglcontextrestored", onContextRestored);
      clickHandler.destroy();
      viewer.destroy();
      viewerRef.current = null;
      setMapViewer(null);
      osmRef.current = null;
    };
  }, [contextVersion, lightMode]);

  useEffect(() => {
    if (!boundaries || (lightMode && !flat)) return;
    let active = true;
    setOutline(null);
    void getStudyOutline().then(collection => {
      if (active) setOutline(collection);
    }).catch((error: unknown) => {
      if (active) onMapErrorRef.current(`Không tải được đường bao đế: ${error instanceof Error ? error.message : String(error)}`, "block");
    });
    return () => { active = false; };
  }, [boundaries, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !boundaries) return;
    onMapErrorRef.current("", "boundaries");
    if (lightMode && !flat) return;

    try {
      const polygons = clippingPolygons(outline?.features.length ? outline : boundaries);
      // Bound quadtree traversal as well as clipping pixels, especially in regional detail mode.
      viewer.scene.globe.cartographicLimitRectangle = Cesium.Rectangle.fromCartesianArray(polygons.flatMap(polygon => polygon.positions));
      viewer.scene.globe.clippingPolygons = new Cesium.ClippingPolygonCollection({
        polygons,
        inverse: true,
      });
      viewer.scene.globe.show = true;
      viewer.scene.requestRender();
    } catch (error: unknown) {
      if (flat) viewer.scene.globe.show = false;
      onMapErrorRef.current(
        error instanceof Error ? `Không cắt được bản đồ theo ranh giới tỉnh: ${error.message}` : "Không cắt được bản đồ theo ranh giới tỉnh.",
        "boundaries",
      );
    }
    return () => {
      if (!viewer.isDestroyed()) {
        const clipping = viewer.scene.globe.clippingPolygons;
        if (clipping) clipping.enabled = false;
        viewer.scene.globe.cartographicLimitRectangle = Cesium.Rectangle.MAX_VALUE;
        viewer.scene.requestRender();
      }
    };
  }, [boundaries, outline, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (viewer) configureTerrainRendering(viewer.scene, display, lightMode, flat);
  }, [display.quality, display.reliefLighting, display.mode, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    onMapErrorRef.current("", "satellite");
    if (!viewer || display.mode !== "satellite") return;
    let active = true;
    let removeTileError: (() => void) | undefined;
    setSatelliteStatus("loading");
    const layer = Cesium.ImageryLayer.fromProviderAsync(loadSatelliteImagery(() => {
      if (!active) return;
      setSatelliteStatus("ready");
      onMapErrorRef.current("", "satellite");
    }));
    const fail = () => {
      if (!active) return;
      setSatelliteStatus("error");
      onMapErrorRef.current("Không tải được ảnh vệ tinh Esri. Kiểm tra Internet hoặc chọn lại chế độ để thử lại.", "satellite");
      viewer.scene.requestRender();
    };
    const removeError = layer.errorEvent.addEventListener(fail);
    const removeReady = layer.readyEvent.addEventListener((provider: Cesium.ImageryProvider) => {
      if (!active) return;
      removeTileError = provider.errorEvent.addEventListener(fail);
      setSatelliteStatus("ready");
      viewer.scene.requestRender();
    });
    // Insert below WMS overlays and let the provider supply its source attribution.
    viewer.imageryLayers.add(layer, 0);
    viewer.scene.requestRender();
    return () => {
      active = false;
      removeReady(); removeError(); removeTileError?.();
      if (!viewer.isDestroyed()) {
        viewer.imageryLayers.remove(layer, true);
        viewer.scene.requestRender();
      }
    };
  }, [display.mode, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    if (osmRef.current) osmRef.current.show = display.mode === "osm";
    const material = terrainMaterial({ ...display, exaggeration: lightMode ? 1 : display.exaggeration });
    viewer.scene.globe.material = material;
    viewer.scene.requestRender();
    return () => {
      if (!viewer.isDestroyed()) viewer.scene.globe.material = undefined;
      if (material && !material.isDestroyed()) material.destroy();
    };
  }, [display.mode, display.palette, display.surfaceColor, display.contours, display.contourSpacing, display.exaggeration, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    viewer.scene.verticalExaggeration = lightMode ? 1 : display.exaggeration;
    viewer.scene.requestRender();
  }, [display.exaggeration, contextVersion, lightMode]);

  useEffect(() => {
    onMapErrorRef.current("", "block");
    if (!outline || !loadedTerrain || lightMode || !display.showBase) { setBlockLoading(false); return; }
    if (blockSamples?.outline === outline && blockSamples.provider === loadedTerrain) return;
    let active = true;
    const controller = new AbortController();
    setBlockLoading(true);
    void sampleBlockBoundary(outline, loadedTerrain, controller.signal).then(polygons => {
      if (active) { setBlockSamples({ outline, provider: loadedTerrain, polygons }); setBlockLoading(false); }
    }).catch((error: unknown) => {
      if (active) {
        setBlockLoading(false);
        onMapErrorRef.current(`Chưa tạo được đế địa hình: ${error instanceof Error ? error.message : String(error)}`, "block");
      }
    });
    return () => { active = false; controller.abort(); };
  }, [outline, loadedTerrain, display.showBase, lightMode, blockSamples]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !display.showBase || lightMode || viewer.terrainProvider !== loadedTerrain || blockSamples?.provider !== loadedTerrain || blockSamples?.outline !== outline || !blockSamples) return;
    const block = createTerrainBlock(viewer, blockSamples.polygons, display.exaggeration, display.baseColor);
    let active = true;
    void viewer.dataSources.add(block.source).then(() => {
      if (!active && !viewer.isDestroyed()) void viewer.dataSources.remove(block.source, true);
    });
    // The closed plinth replaces exposed skirts; restore them when the plinth is hidden.
    viewer.scene.globe.showSkirts = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const scheduleRefresh = () => { clearTimeout(timer); timer = setTimeout(block.refresh, 300); };
    const removeMove = viewer.camera.moveEnd.addEventListener(scheduleRefresh);
    const removeLoad = viewer.scene.globe.tileLoadProgressEvent.addEventListener(scheduleRefresh);
    const removeFirstRender = viewer.scene.postRender.addEventListener(() => { removeFirstRender(); scheduleRefresh(); });
    viewer.scene.requestRender();
    return () => {
      active = false;
      clearTimeout(timer); removeMove(); removeLoad(); removeFirstRender();
      if (!viewer.isDestroyed()) {
        viewer.scene.globe.showSkirts = true;
        void viewer.dataSources.remove(block.source, true);
        viewer.scene.requestRender();
      }
    };
  }, [blockSamples, loadedTerrain, outline, display.showBase, display.exaggeration, display.baseColor, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    onMapErrorRef.current("", "lithology");
    if (!viewer || display.mode !== "geology" || !lithology) return;
    let active = true;
    let source: Cesium.GeoJsonDataSource | undefined;
    void Cesium.GeoJsonDataSource.load(lithology, { clampToGround: true, stroke: Cesium.Color.TRANSPARENT, strokeWidth: 0 }).then(data => {
      if (!active) { data.entities.removeAll(); return; }
      source = data;
      for (const entity of data.entities.values) {
        if (entity.polygon) {
          const properties = entity.properties?.getValue(Cesium.JulianDate.now());
          entity.polygon.material = new Cesium.ColorMaterialProperty(Cesium.Color.fromCssColorString(lithologyStyle(properties).color).withAlpha(0.88));
          entity.polygon.outline = new Cesium.ConstantProperty(false);
        }
      }
      void viewer.dataSources.add(data).then(() => {
        if (!active && !viewer.isDestroyed()) void viewer.dataSources.remove(data, true);
      });
      viewer.scene.requestRender();
    }).catch((error: unknown) => {
      if (active) onMapErrorRef.current(`Không vẽ được địa chất: ${error instanceof Error ? error.message : String(error)}`, "lithology");
    });
    return () => { active = false; if (source && !viewer.isDestroyed()) void viewer.dataSources.remove(source, true); };
  }, [display.mode, lithology, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !boundaries) return;

    let active = true;
    let source: Cesium.GeoJsonDataSource | undefined;
    void Cesium.GeoJsonDataSource.load(boundaries, {
      clampToGround: true,
      stroke: Cesium.Color.fromCssColorString("#80a99a"),
      strokeWidth: 2,
      fill: Cesium.Color.TRANSPARENT,
    }).then((dataSource) => {
      if (!active) return;
      source = dataSource;
      void viewer.dataSources.add(dataSource).then(() => {
        if (!active && !viewer.isDestroyed()) void viewer.dataSources.remove(dataSource, true);
      });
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
    if (viewer && boundaries && cameraReadyRef.current) {
      if (firstProvinceFrame.current && selectedLocation) { firstProvinceFrame.current = false; return; }
      flyToProvince(viewer, boundaries, flat && firstProvinceFrame.current ? null : selectedProvince || null);
      firstProvinceFrame.current = false;
    }
  }, [boundaries, selectedProvince, cameraVersion, contextVersion, lightMode]);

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
    imagery.show = display.mode === "osm" || display.mode === "satellite";
    return () => {
      active = false;
      removeErrorListener?.();
      if (!viewer.isDestroyed()) viewer.imageryLayers.remove(imagery, true);
    };
  }, [activeWmsLayer, display.mode, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    updateSelectedLocation(viewer, selectedLocation);
  }, [selectedLocation, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    const location = initialSelection.current;
    if (!viewer || !location || focusedRegion || !cameraReadyRef.current) return;
    initialSelection.current = null;
    if (flat) viewer.camera.setView({ destination: Cesium.Rectangle.fromDegrees(
      location.longitude - .1, location.latitude - .1, location.longitude + .1, location.latitude + .1,
    ) });
    else {
      viewer.camera.viewBoundingSphere(new Cesium.BoundingSphere(Cesium.Cartesian3.fromDegrees(location.longitude, location.latitude), 5000),
        new Cesium.HeadingPitchRange(0, Cesium.Math.toRadians(-65), Math.max(20000, display.exaggeration * 12000)));
      viewer.camera.lookAtTransform(Cesium.Matrix4.IDENTITY);
    }
    viewer.scene.requestRender();
  }, [cameraVersion, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    const ids: string[] = [];
    for (const point of regionPoints) {
      const id = `region-prediction-${point.rank}`;
      ids.push(id);
      viewer.entities.add({ id, name: `Vùng #${point.rank} · ${point.province}`,
        position: Cesium.Cartesian3.fromDegrees(point.longitude, point.latitude),
        billboard: { show: false, image: locationPin("#a94932"), width: 32, height: 42,
          verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          disableDepthTestDistance: Number.POSITIVE_INFINITY },
        label: { show: false, text: String(point.rank), font: "bold 12px sans-serif",
          fillColor: Cesium.Color.fromCssColorString("#8f3b28"),
          pixelOffset: new Cesium.Cartesian2(0, -26),
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          disableDepthTestDistance: Number.POSITIVE_INFINITY },
      });
    }
    viewer.scene.requestRender();
    return () => { if (!viewer.isDestroyed()) { ids.forEach(id => viewer.entities.removeById(id)); viewer.scene.requestRender(); } };
  }, [regionPoints, contextVersion, lightMode]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !focusedRegion || !cameraReadyRef.current) return;
    viewer.entities.add({ id: "region-highlight",
      position: Cesium.Cartesian3.fromDegrees(focusedRegion.longitude, focusedRegion.latitude),
      ellipse: analysisCircle("#e56c4f"),
      polyline: analysisOutline(focusedRegion),
    });
    if (flat) viewer.camera.flyTo({ duration: .35, destination: Cesium.Rectangle.fromDegrees(
      focusedRegion.longitude - .1, focusedRegion.latitude - .1, focusedRegion.longitude + .1, focusedRegion.latitude + .1,
    ) });
    else viewer.camera.flyToBoundingSphere(new Cesium.BoundingSphere(
      Cesium.Cartesian3.fromDegrees(focusedRegion.longitude, focusedRegion.latitude), 5000), {
      duration: 0.8, offset: new Cesium.HeadingPitchRange(0, Cesium.Math.toRadians(-65), Math.max(20000, display.exaggeration * 12000)),
    });
    viewer.scene.requestRender();
    return () => { if (!viewer.isDestroyed()) { viewer.entities.removeById("region-highlight"); viewer.scene.requestRender(); } };
  }, [focusedRegion, cameraVersion, contextVersion, lightMode]);

  const popupLocation = focusedRegion ?? selectedLocation;
  const overlayPins = useMemo<OverlayPin[]>(() => [
    ...regionPoints.map(point => ({ ...point, id: `region-prediction-${point.rank}`, label: `Chọn vùng #${point.rank} · ${point.province}` })),
    ...(selectedLocation ? [{ ...selectedLocation, id: "prediction-location", label: "Điểm đánh giá đang chọn" }] : []),
  ], [regionPoints, selectedLocation]);

  const popupResult = focusedRegion ?? prediction;
  const activeProvince = focusedRegion?.province ?? selectedAddress?.province ?? selectedProvince;

  useEffect(() => {
    const viewer = viewerRef.current;
    const anchor = popupAnchorRef.current;
    if (!viewer || !anchor || !popupLocation || !popupOpen || !cameraReadyRef.current) return;
    const cartographic = Cesium.Cartographic.fromDegrees(popupLocation.longitude, popupLocation.latitude);
    const occluder = new Cesium.EllipsoidalOccluder(Cesium.Ellipsoid.WGS84);
    const worldPosition = () => {
      const height = flat ? 0 : viewer.scene.globe.getHeight(cartographic) ?? 0;
      const displayHeight = (height - viewer.scene.verticalExaggerationRelativeHeight) * viewer.scene.verticalExaggeration + viewer.scene.verticalExaggerationRelativeHeight;
      return Cesium.Cartesian3.fromRadians(cartographic.longitude, cartographic.latitude, displayHeight);
    };
    const positionPopup = () => {
      const world = worldPosition();
      occluder.cameraPosition = viewer.camera.positionWC;
      const screen = Cesium.SceneTransforms.worldToWindowCoordinates(viewer.scene, world);
      const width = viewer.canvas.clientWidth, heightPx = viewer.canvas.clientHeight;
      if (!screen || (!flat && !occluder.isPointVisible(world)) || screen.x < 0 || screen.x > width || screen.y < 0 || screen.y > heightPx) {
        anchor.style.visibility = "hidden";
        return;
      }
      const layout = popupPlacement(screen, { width: anchor.offsetWidth, height: anchor.offsetHeight }, { width, height: heightPx });
      anchor.style.visibility = layout ? "visible" : "hidden";
      if (!layout) return;
      anchor.style.setProperty("--map-popup-height", `${layout.maxHeight}px`);
      anchor.style.setProperty("--popup-tip-x", `${layout.tipX}px`);
      anchor.style.transform = `translate(${Math.round(layout.left)}px, ${Math.round(layout.top)}px)`;
    };
    // Reframe a newly selected top-edge point once. Later panning hides the popup
    // when it cannot fit above the icon, rather than obscuring the selected pin.
    let mayReframe = true;
    const reframe = () => {
      if (!mayReframe || viewer.isDestroyed()) return;
      const world = worldPosition();
      const screen = Cesium.SceneTransforms.worldToWindowCoordinates(viewer.scene, world);
      if (!screen || screen.x < 0 || screen.x > viewer.canvas.clientWidth) return;
      mayReframe = false;
      const targetY = Math.min(viewer.canvas.clientHeight - 20, (popupExpanded ? 350 : popupResult ? 195 : 115) + 62);
      const frustum = viewer.camera.frustum;
      if (flat && frustum instanceof Cesium.OrthographicOffCenterFrustum && frustum.top !== undefined && frustum.bottom !== undefined && screen.y < targetY) {
        viewer.camera.moveUp((targetY - screen.y) * (frustum.top - frustum.bottom) / viewer.canvas.clientHeight);
        viewer.scene.requestRender();
        return;
      }
      if (screen.y >= targetY || !(frustum instanceof Cesium.PerspectiveFrustum)) return;
      const fovy = frustum.fovy;
      if (!fovy) return;
      const relative = Cesium.Cartesian3.subtract(world, viewer.camera.positionWC, new Cesium.Cartesian3());
      const depth = Cesium.Cartesian3.dot(relative, viewer.camera.directionWC);
      if (depth <= 0) return;
      const metres = (targetY - screen.y) * 2 * depth * Math.tan(fovy / 2) / viewer.canvas.clientHeight;
      const destination = Cesium.Cartesian3.add(viewer.camera.positionWC,
        Cesium.Cartesian3.multiplyByScalar(viewer.camera.upWC, metres, new Cesium.Cartesian3()), new Cesium.Cartesian3());
      viewer.camera.flyTo({ destination, duration: .3, orientation: {
        direction: Cesium.Cartesian3.clone(viewer.camera.directionWC), up: Cesium.Cartesian3.clone(viewer.camera.upWC),
      } });
    };
    const removeListener = viewer.scene.preRender.addEventListener(positionPopup);
    const removeMoveEnd = viewer.camera.moveEnd.addEventListener(reframe);
    const reframeTimer = setTimeout(reframe, focusedRegion && !popupExpanded ? 1000 : 0);
    const resize = new ResizeObserver(() => { positionPopup(); viewer.scene.requestRender(); });
    resize.observe(anchor);
    positionPopup();
    viewer.scene.requestRender();
    return () => { removeListener(); removeMoveEnd(); clearTimeout(reframeTimer); resize.disconnect(); };
  }, [popupLocation, popupOpen, popupExpanded, popupResult, selectedAddress, addressError, selectionEffectVersion, cameraVersion, contextVersion, lightMode]);

  return <>
    <div className="map-canvas" ref={containerRef} aria-label={flat ? "Bản đồ 2D OpenStreetMap trong 4 tỉnh" : "Bản đồ địa hình 3D"} />
    <MapSelectionOverlay viewer={mapViewer} pins={overlayPins} focus={popupLocation}
      focusedId={focusedRegion ? `region-prediction-${focusedRegion.rank}` : selectedLocation ? "prediction-location" : null}
      effectVersion={selectionEffectVersion} onPick={id => {
        setPopupOpen(true);
        setSelectionEffectVersion(value => value + 1);
        const point = regionPoints.find(point => id === `region-prediction-${point.rank}`);
        if (point) onRegionPickRef.current?.(point);
      }} />
    {popupOpen && popupLocation && <div className="point-popup-anchor" ref={popupAnchorRef}>
      <MapPointPopup key={`${popupLocation.longitude}/${popupLocation.latitude}`} location={popupLocation} address={selectedAddress} addressError={addressError}
        result={popupResult} detailsOpen={popupExpanded} onDetailsToggle={setPopupExpanded} onClose={() => { setPopupOpen(false); setPopupExpanded(false); }} />
    </div>}
    {terrainPending > 0 && <div className="map-terrain-progress" role="status">{flat ? "Đang tải OSM…" : `Đang tải ${display.quality === "detail" && !lightMode ? "chi tiết " : ""}địa hình…`} ({terrainPending})</div>}
    {display.mode === "satellite" && <div className="map-imagery-status" role="status">{satelliteStatus === "loading" ? "Đang tải nguồn ảnh vệ tinh…" : satelliteStatus === "error" ? "Ảnh vệ tinh đang gặp lỗi tải" : "Ảnh vệ tinh Esri · ảnh ghép theo đợt chụp"}</div>}
    <div className="map-view-actions">
      <button type="button" onClick={() => { if (viewerRef.current && boundaries) flyToProvince(viewerRef.current, boundaries, null, -35); }}>Toàn vùng</button>
      {!flat && <><button type="button" onClick={() => { if (viewerRef.current && boundaries) flyToProvince(viewerRef.current, boundaries, activeProvince || null, -25); }}>Xem nghiêng</button>
      <button type="button" onClick={() => { if (viewerRef.current && boundaries) flyToProvince(viewerRef.current, boundaries, activeProvince || null, -90); }}>Nhìn từ trên</button></>}
    </div>
    {display.showBase && <div className="block-note" role="status">{lightMode || !loadedTerrain ? "Đế tạm tắt khi chưa có cao độ" : blockLoading ? "Đang dựng đế địa hình…" : blockSamples?.outline === outline && blockSamples?.provider === loadedTerrain ? "Đế minh họa · không biểu diễn địa tầng" : "Chưa có đế địa hình"}</div>}
    {(graphicsStatus !== "ready" || lightMode) && <div className="map-recovery" role="status">
      <span>{graphicsStatus !== "ready" ? "Bản đồ bị gián đoạn đồ họa." : flat ? "Đang dùng bản đồ 2D nhẹ." : "Đang dùng chế độ nhẹ, tạm tắt cao độ. Vẫn có thể chọn điểm và dự đoán."}</span>
      <button type="button" onClick={() => {
        setLightMode(true);
        setContextVersion((version) => version + 1);
      }}>Tải lại bản đồ nhẹ</button>
    </div>}
  </>;
}
