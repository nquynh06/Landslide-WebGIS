// Dev-only regression: real Map3D, local terrain and PostGIS province boundaries.
import React, { StrictMode, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import * as Cesium from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import "../src/styles.css";
import { Map3D } from "../src/Map3D";
import { getProvinceBoundaries, getLithologyGeometry } from "../src/api";
import type { ProvinceCollection, LithologyCollection } from "../src/types";
import { defaultTerrainDisplay } from "../src/terrain-display";
import { TerrainControls, TerrainLegend } from "../src/TerrainControls";

let scene: Cesium.Scene | undefined;
let viewer: Cesium.Viewer | undefined;
const resize = Cesium.Viewer.prototype.resize;
Cesium.Viewer.prototype.resize = function (...args: Parameters<typeof resize>) {
  viewer = this;
  return resize.apply(this, args);
};
let frames = 0;
let clippedFillUpdates = 0;
const faults: string[] = [];
const observed = new WeakSet<Cesium.Scene>();
const render = Cesium.Scene.prototype.render;
Cesium.Scene.prototype.render = function (...args: Parameters<typeof render>) {
  scene = this;
  frames++;
  if (!observed.has(this)) {
    observed.add(this);
    this.renderError.addEventListener((_scene, error: Error) => faults.push(error.stack ?? error.message));
  }
  return render.apply(this, args);
};
// Track the previously skipped update, rather than relying only on an intermittent crash.
const fillUpdate = Cesium.TerrainFillMesh.prototype.update;
Cesium.TerrainFillMesh.prototype.update = function (...args: Parameters<typeof fillUpdate>) {
  const [provider] = args;
  if (provider._clippingPolygons?.inverse && !this.tile.data.vertexArray &&
      !(this.tile.data.clippingPolygonData?.polygonRings.length)) clippedFillUpdates++;
  return fillUpdate.apply(this, args);
};

function Fixture() {
  const [boundaries, setBoundaries] = useState<ProvinceCollection | null>(null);
  const [clip, setClip] = useState(true);
  const [error, setError] = useState("");
  const [source, setSource] = useState("");
  const [status, setStatus] = useState("idle");
  const [metrics, setMetrics] = useState("");
  const [display, setDisplay] = useState({ ...defaultTerrainDisplay });
  const [lithology, setLithology] = useState<LithologyCollection | null>(null);
  const running = useRef(false);
  useEffect(() => {
    void getProvinceBoundaries().then(setBoundaries).catch(error => setError(String(error)));
  }, []);
  useEffect(() => {
    if (display.mode !== "geology" || lithology) return;
    let active = true;
    void getLithologyGeometry().then(data => { if (active) setLithology(data); }).catch(error => setError(String(error)));
    return () => { active = false; };
  }, [display.mode, lithology]);
  function inspect() {
    const canvas = document.querySelector<HTMLCanvasElement>("#terrain-map canvas");
    const gl = canvas?.getContext("webgl2") ?? canvas?.getContext("webgl");
    setMetrics(JSON.stringify({ frames, faults, source, clippedFillUpdates,
      contextLost: gl?.isContextLost(), buffer: [gl?.drawingBufferWidth, gl?.drawingBufferHeight],
      pitch: scene ? Cesium.Math.toDegrees(scene.camera.pitch) : null,
      cacheSize: scene?.globe.tileCacheSize,
      cameraHeight: scene?.camera.positionCartographic.height,
      depthTest: scene?.globe.depthTestAgainstTerrain,
      showSkirts: scene?.globe.showSkirts,
      cameraDirection: scene?.camera.directionWC,
      dataSources: viewer ? Array.from({length: viewer.dataSources.length}, (_,index) => {
        const source = viewer!.dataSources.get(index);
        return { name: source.name, entities: source.entities.values.length };
      }) : [],
      material: scene?.globe.material?.type,
      vertexNormals: viewer?.terrainProvider.hasVertexNormals,
      maximumScreenSpaceError: scene?.globe.maximumScreenSpaceError,
      lighting: scene?.globe.enableLighting,
      tilesLoaded: scene?.globe.tilesLoaded,
      renderedLevels: scene ? scene.globe._surface._tilesToRender.reduce((counts, tile) => {
        counts[tile.level] = (counts[tile.level] ?? 0) + 1;
        return counts;
      }, {} as Record<number, number>) : {},
    }));
  }
  async function sweep() {
    if (!scene || running.current) return;
    running.current = true;
    faults.length = 0;
    setError("");
    let step = 0;
    const startFrames = frames;
    const centers = [[103.1, 21.7], [103.8, 21.3], [103, 22.3], [104.6, 21.7]];
    for (const [longitude, latitude] of centers) {
      for (const range of [250000, 50000, 12000]) {
        for (const pitch of [-75, -30, -8]) {
          if (faults.length || !scene || scene.isDestroyed()) break;
          scene.camera.lookAt(Cesium.Cartesian3.fromDegrees(longitude!, latitude!, 1000),
            new Cesium.HeadingPitchRange(0, Cesium.Math.toRadians(pitch), range));
          scene.camera.lookAtTransform(Cesium.Matrix4.IDENTITY);
          scene.requestRender();
          setStatus(`running ${++step}/36`);
          // Render explicitly so a background test tab still exercises tile stitching.
          for (let frame = 0; frame < 18 && !faults.length; frame++) {
            scene.requestRender();
            viewer!.resize();
            viewer!.render();
            await new Promise(resolve => setTimeout(resolve, 30));
          }
        }
      }
    }
    running.current = false;
    setStatus(faults.length ? "failed" : frames - startFrames >= 648 ? "passed" : "incomplete");
    inspect();
  }
  return <div style={{ padding: 12 }}>
    <h1>Terrain tilt regression</h1>
    <label><input type="checkbox" checked={clip} onChange={event => {
      setClip(event.target.checked); faults.length = 0; setStatus("idle"); setError("");
    }} />Clip province boundaries</label>
    <button disabled={!boundaries || source !== "local"} onClick={() => void sweep()}>Run tilt sweep</button>
    <button onClick={inspect}>Inspect terrain</button>
    <button onClick={() => {
      if (!scene) return;
      scene.camera.lookAt(Cesium.Cartesian3.fromDegrees(103.8, 21.7, 1000),
        new Cesium.HeadingPitchRange(0, Cesium.Math.toRadians(-35), 500000));
      scene.camera.lookAtTransform(Cesium.Matrix4.IDENTITY);
      scene.requestRender();
    }}>Regional view at 500 km</button>
    <button onClick={async () => {
      for (let i = 0; i < 60 && viewer && !viewer.isDestroyed(); i++) {
        viewer.scene.requestRender(); viewer.resize(); viewer.render();
        await new Promise(resolve => setTimeout(resolve, 30));
      }
      inspect();
    }}>Render current view</button>
    <p data-testid="sweep-status">{status}</p>
    <p data-testid="terrain-source">{source}</p>
    <p data-testid="terrain-error">{error}</p>
    <pre data-testid="terrain-metrics" style={{ whiteSpace: "pre-wrap" }}>{metrics}</pre>
    <TerrainControls value={display} onChange={setDisplay} geologyStatus="" />
    <div id="terrain-map" style={{ position: "relative", width: 960, maxWidth: "100%", height: 540 }}>
      <Map3D key={String(clip)} boundaries={clip ? boundaries : null} selectedProvince="Dien Bien"
        display={display} lithology={lithology}
        selectedLocation={null} activeWmsLayer="" onLocationPick={() => undefined}
        onMapError={setError} onTerrainStatus={(_status, provider) => { if (provider) setSource(provider); }} />
      <TerrainLegend display={display} lithology={lithology} />
    </div>
  </div>;
}
const root = createRoot(document.getElementById("root")!);
root.render(<StrictMode><Fixture /></StrictMode>);
import.meta.hot?.dispose(() => {
  root.unmount();
  Cesium.Scene.prototype.render = render;
  Cesium.Viewer.prototype.resize = resize;
  Cesium.TerrainFillMesh.prototype.update = fillUpdate;
});
