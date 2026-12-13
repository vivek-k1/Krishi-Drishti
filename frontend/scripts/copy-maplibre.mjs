import fs from "fs";
import path from "path";

const root = path.resolve("node_modules/maplibre-gl/dist");
const dest = path.resolve("public/maplibre");
fs.mkdirSync(dest, { recursive: true });
for (const file of ["maplibre-gl-worker.mjs", "maplibre-gl-shared.mjs"]) {
  const from = path.join(root, file);
  if (fs.existsSync(from)) fs.copyFileSync(from, path.join(dest, file));
}
