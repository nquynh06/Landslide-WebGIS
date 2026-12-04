import { useEffect, useMemo, useRef, useState } from "react";
import * as Cesium from "cesium";
import { analysisOutline } from "./map-services";

interface Location { longitude: number; latitude: number }
export interface OverlayPin extends Location { id: string; rank?: number; label: string }

export function MapPinMarker({ pin, selected, animationVersion, onClick, elementRef }: {
  pin: OverlayPin; selected: boolean; animationVersion: number; onClick: () => void;
  elementRef?: (element: HTMLButtonElement | null) => void;
}) {
  return <button type="button" ref={elementRef} className={`map-vector-pin${selected ? " is-selected" : ""}`}
    aria-label={pin.label} aria-pressed={selected} title={pin.label} onClick={event => { event.stopPropagation(); onClick(); }}>
    {selected && <span key={`pulse-${animationVersion}`} className="map-pin-ripple" />}
    <span key={`pin-${selected ? animationVersion : 0}`} className="map-pin-visual">
      <svg width="36" height="46" viewBox="0 0 36 46" aria-hidden="true">
        <path d="M18 44S2 27 2 18a16 16 0 1 1 32 0c0 9-16 26-16 26Z" fill="currentColor" stroke="white" strokeWidth="2.5" />
        <circle cx="18" cy="18" r={pin.rank ? 9 : 6} fill="white" />
        {pin.rank && <text x="18" y="21.5" textAnchor="middle" fill="currentColor" fontSize="10" fontWeight="700">{pin.rank}</text>}
      </svg>
    </span>
  </button>;
}

function project(viewer: Cesium.Viewer, point: Cesium.Cartographic) {
  const ground = viewer.scene.mode === Cesium.SceneMode.SCENE2D ? 0 : viewer.scene.globe.getHeight(point) ?? 0;
  const height = (ground - viewer.scene.verticalExaggerationRelativeHeight) * viewer.scene.verticalExaggeration + viewer.scene.verticalExaggerationRelativeHeight;
  const world = Cesium.Cartesian3.fromRadians(point.longitude, point.latitude, height);
  return { world, screen: Cesium.SceneTransforms.worldToWindowCoordinates(viewer.scene, world) };
}

export function MapSelectionOverlay({ viewer, pins, focus, focusedId, effectVersion, onPick }: {
  viewer: Cesium.Viewer | null; pins: OverlayPin[]; focus: Location | null; focusedId: string | null;
  effectVersion: number; onPick: (id: string) => void;
}) {
  const buttons = useRef(new Map<string, HTMLButtonElement>());
  const ring = useRef<SVGSVGElement>(null);
  const [animationVersion, setAnimationVersion] = useState(0);
  useEffect(() => { setAnimationVersion(value => value + 1); }, [focus, effectVersion]);
  const locations = useMemo(() => pins.map(pin => ({ id: pin.id,
    point: Cesium.Cartographic.fromDegrees(pin.longitude, pin.latitude) })), [pins]);
  const outline = useMemo(() => focus ? analysisOutline(focus).positions.map(point => Cesium.Cartographic.fromCartesian(point)) : [], [focus]);

  useEffect(() => {
    if (!viewer || viewer.isDestroyed()) return;
    const occluder = new Cesium.EllipsoidalOccluder(Cesium.Ellipsoid.WGS84);
    const update = () => {
      if (viewer.isDestroyed()) return;
      occluder.cameraPosition = viewer.camera.positionWC;
      const flat = viewer.scene.mode === Cesium.SceneMode.SCENE2D;
      for (const { id, point } of locations) {
        const element = buttons.current.get(id);
        if (!element) continue;
        const { world, screen } = project(viewer, point);
        const visible = screen && (flat || occluder.isPointVisible(world)) && screen.x > -40 && screen.x < viewer.canvas.clientWidth + 40 && screen.y > -50 && screen.y < viewer.canvas.clientHeight + 50;
        element.style.visibility = visible ? "visible" : "hidden";
        if (visible) element.style.transform = `translate(${Math.round(screen.x) - 18}px, ${Math.round(screen.y) - 46}px)`;
      }
      if (ring.current && outline.length) {
        const projected = outline.map(point => project(viewer, point));
        const visible = projected.every(p => p.screen && (flat || occluder.isPointVisible(p.world)));
        ring.current.style.visibility = visible ? "visible" : "hidden";
        if (visible) {
          const path = projected.map(({ screen }, index) => `${index ? "L" : "M"}${screen!.x.toFixed(1)},${screen!.y.toFixed(1)}`).join(" ") + " Z";
          ring.current.querySelectorAll("path").forEach(element => element.setAttribute("d", path));
        }
      }
    };
    const remove = viewer.scene.preRender.addEventListener(update);
    update();
    viewer.scene.requestRender();
    return remove;
  }, [viewer, locations, outline]);

  return <div className="map-pins-overlay">
    {focus && <svg className="map-radius-vector" ref={ring} aria-hidden="true"><path className="radius-halo" /><path className="radius-stroke" /></svg>}
    {pins.map(pin => <MapPinMarker key={pin.id} pin={pin} selected={pin.id === focusedId} animationVersion={animationVersion}
      onClick={() => onPick(pin.id)} elementRef={element => { if (element) buttons.current.set(pin.id, element); else buttons.current.delete(pin.id); }} />)}
  </div>;
}
