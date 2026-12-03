import { useEffect, useRef } from "react";
import * as Cesium from "cesium";

import { CESIUM_TERRAIN_URL, GEOSERVER_WMS_URL } from "./config";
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
  onTerrainStatus: (status: "loading" | "ready" | "fallback") => void;
  onMapError: (message: string) => void;
}

const defaultTerrainUrl =
  "https://elevation3d.arcgis.com/arcgis/rest/services/WorldElevation3D/Terrain3D/ImageServer";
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
  const initialCameraTargetRef = useRef(false);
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
    initialCameraTargetRef.current = false;
    onTerrainStatusRef.current("loading");
    const viewer = new Cesium.Viewer(container, {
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
    });
    viewerRef.current = viewer;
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
      if (active) onMapErrorRef.current(`Không tải được nền bản đồ: ${error.message}`);
    });
    viewer.imageryLayers.addImageryProvider(osmProvider);

    const terrainProvider = CESIUM_TERRAIN_URL
      ? Cesium.CesiumTerrainProvider.fromUrl(CESIUM_TERRAIN_URL)
      : Cesium.ArcGISTiledElevationTerrainProvider.fromUrl(defaultTerrainUrl);
    void terrainProvider
      .then((provider) => {
        if (!active) return;
        viewer.terrainProvider = provider;
        viewer.scene.globe.depthTestAgainstTerrain = true;
        viewer.scene.requestRender();
        onTerrainStatusRef.current("ready");
      })
      .catch(() => {
        if (!active) return;
        onTerrainStatusRef.current("fallback");
        onMapErrorRef.current("Không tải được dịch vụ địa hình; bản đồ đang dùng địa cầu 3D không có cao độ.");
      });

    const clickHandler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);
    clickHandler.setInputAction((movement: Cesium.ScreenSpaceEventHandler.PositionedEvent) => {
      const position = viewer.camera.pickEllipsoid(
        movement.position,
        viewer.scene.globe.ellipsoid,
      );
      if (!position) return;
      const cartographic = Cesium.Cartographic.fromCartesian(position);
      onLocationPickRef.current({
        longitude: Number(Cesium.Math.toDegrees(cartographic.longitude).toFixed(6)),
        latitude: Number(Cesium.Math.toDegrees(cartographic.latitude).toFixed(6)),
      });
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

    return () => {
      active = false;
      clickHandler.destroy();
      viewer.destroy();
      viewerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !boundaries) return;

    try {
      viewer.scene.globe.clippingPolygons = new Cesium.ClippingPolygonCollection({
        polygons: clippingPolygons(boundaries),
        inverse: true,
      });
      viewer.scene.requestRender();
    } catch (error: unknown) {
      onMapErrorRef.current(
        error instanceof Error ? `Không cắt được bản đồ theo ranh giới tỉnh: ${error.message}` : "Không cắt được bản đồ theo ranh giới tỉnh.",
      );
    }
  }, [boundaries]);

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
      flyToProvince(
        viewer,
        boundaries,
        initialCameraTargetRef.current ? selectedProvince : null,
      );
      initialCameraTargetRef.current = true;
    }).catch((error: unknown) => {
      if (active) {
        onMapErrorRef.current(error instanceof Error ? error.message : "Không hiển thị được ranh giới tỉnh.");
      }
    });

    return () => {
      active = false;
      if (source && !viewer.isDestroyed()) {
        void viewer.dataSources.remove(source, true);
      }
    };
  }, [boundaries, selectedProvince]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !activeWmsLayer || !GEOSERVER_WMS_URL) return;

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
      provider.errorEvent.addEventListener((error) => {
        onMapErrorRef.current(`Không tải được lớp WMS ${activeWmsLayer}: ${error.message}`);
      });
      imagery = viewer.imageryLayers.addImageryProvider(provider);
    } catch (error: unknown) {
      onMapErrorRef.current(
        error instanceof Error ? error.message : `Không khởi tạo được lớp WMS ${activeWmsLayer}.`,
      );
      return;
    }
    imagery.alpha = 0.72;
    return () => {
      if (!viewer.isDestroyed()) viewer.imageryLayers.remove(imagery, true);
    };
  }, [activeWmsLayer]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    viewer.entities.removeById("prediction-location");
    if (selectedLocation) {
      viewer.entities.add({
        id: "prediction-location",
        name: "Vị trí đang chọn",
        position: Cesium.Cartesian3.fromDegrees(
          selectedLocation.longitude,
          selectedLocation.latitude,
        ),
        point: {
          pixelSize: 13,
          color: Cesium.Color.fromCssColorString("#f15c43"),
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2,
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
        },
        label: {
          text: "Điểm đánh giá",
          font: "12px sans-serif",
          fillColor: Cesium.Color.WHITE,
          outlineColor: Cesium.Color.fromCssColorString("#10231e"),
          outlineWidth: 3,
          style: Cesium.LabelStyle.FILL_AND_OUTLINE,
          pixelOffset: new Cesium.Cartesian2(0, -22),
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
        },
      });
      viewer.scene.requestRender();
    }
  }, [selectedLocation]);

  return <div className="map-canvas" ref={containerRef} aria-label="Bản đồ địa hình 3D" />;
}
