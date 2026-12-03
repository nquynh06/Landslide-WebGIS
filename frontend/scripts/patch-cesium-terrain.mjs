import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

// Cesium #13967: even invisible tiles need fill meshes for adjacent visible tiles.
// Remove this patch when the installed Cesium release includes the upstream fix.
export function patchTerrainFill(source) {
  const guard = "  if (isTileClippedAwayByInversePolygons(tileProvider, surfaceTile)) {\n    return;\n  }\n\n";
  const fillEnd = "    surfaceTile.fill.update(tileProvider, frameState);\n  }\n\n";
  const start = source.indexOf("function addDrawCommandsForTile(");
  const end = source.indexOf("  const creditDisplay = frameState.creditDisplay;", start);
  const body = source.slice(start, end);
  if (start < 0 || end < start || body.split(guard).length !== 2 || body.split(fillEnd).length !== 2) {
    throw new Error("Cesium terrain source changed; review the #13967 patch before running/building FE.");
  }
  if (body.indexOf(guard) > body.indexOf(fillEnd)) return source;
  const fixed = body.replace(guard, "").replace(fillEnd, fillEnd + guard);
  return source.slice(0, start) + fixed + source.slice(end);
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const file = new URL("../node_modules/@cesium/engine/Source/Scene/GlobeSurfaceTileProvider.js", import.meta.url);
  const original = readFileSync(file, "utf8");
  const patched = patchTerrainFill(original.replaceAll("\r\n", "\n"));
  if (patched !== original) writeFileSync(file, patched);
}
