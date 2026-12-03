// Browser regression fixture: actual Map3D, no external API/terrain dependency.
import React, { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import * as Cesium from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import "../src/styles.css";
import { Map3D } from "../src/Map3D";

let currentScene: Cesium.Scene | undefined;
let renderCount = 0;
const render = Cesium.Scene.prototype.render;
Cesium.Scene.prototype.render = function (...args: Parameters<typeof render>) {
  currentScene = this;
  renderCount += 1;
  return render.apply(this, args);
};
let lostContext: WEBGL_lose_context | null = null;

function Fixture() {
  const [width, setWidth] = useState(640);
  const [mounted, setMounted] = useState(true);
  const [error, setError] = useState("");
  const [metrics, setMetrics] = useState("");
  function inspect() {
    const canvas = document.querySelector<HTMLCanvasElement>("#map canvas");
    const gl = canvas?.getContext("webgl2") ?? canvas?.getContext("webgl");
    setMetrics(JSON.stringify({
      cssWidth: canvas?.clientWidth, cssHeight: canvas?.clientHeight,
      drawingBufferWidth: gl?.drawingBufferWidth, drawingBufferHeight: gl?.drawingBufferHeight,
      contextLost: gl?.isContextLost(), renderCount,
      renderError: document.querySelector(".cesium-widget-errorPanel")?.textContent ?? null,
    }));
  }
  return <>
    <h1>Map lifecycle regression</h1>
    <button onClick={() => setWidth(0)}>Collapse map</button>
    <button onClick={() => setWidth(640)}>Expand map</button>
    <button onClick={() => {
      const canvas = document.querySelector<HTMLCanvasElement>("#map canvas");
      const gl = canvas?.getContext("webgl2") ?? canvas?.getContext("webgl");
      lostContext = gl?.getExtension("WEBGL_lose_context") ?? null;
      if (!lostContext) throw new Error("WEBGL_lose_context is required for this regression.");
      lostContext.loseContext();
      currentScene?.requestRender();
    }}>Lose WebGL context</button>
    <button onClick={() => lostContext?.restoreContext()}>Restore WebGL context</button>
    <button onClick={() => setMounted(value => !value)}>Toggle map</button>
    <button onClick={inspect}>Inspect map</button>
    <pre data-testid="metrics">{metrics}</pre>
    <p data-testid="map-error">{error}</p>
    <div id="map" style={{position:"relative",width,height:480}}>
      {mounted && <Map3D boundaries={null} selectedProvince="" selectedLocation={null}
        activeWmsLayer="" onLocationPick={() => undefined} onTerrainStatus={() => undefined}
        onMapError={setError} />}
    </div>
  </>;
}
createRoot(document.getElementById("root")!).render(<StrictMode><Fixture /></StrictMode>);
