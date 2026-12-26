// Bundles three.js + game code + models into single html files that open by double-click.
//   dist/index.html  = subway game      dist/range.html = original shooting range      dist/exit.html = station exit 2 (walk-around test)
import { build } from "esbuild"; import fs from "node:fs"; import path from "node:path";
fs.mkdirSync("dist", { recursive: true });
for (const [level, page, out] of [["subway", "subway.html", "index.html"], ["range", "index.html", "range.html"], ["exit", "exit.html", "exit.html"]]) {
  const r = await build({ entryPoints: ["src/main.js"], bundle: true, minify: true, format: "iife", write: false, loader: { ".glb": "binary", ".webp": "binary", ".bin": "binary" }, target: "es2022",
    alias: { level: path.resolve(`src/${level}.js`) } });
  const js = r.outputFiles[0].text.replaceAll("</script", "<\\/script");
  fs.writeFileSync("dist/" + out, fs.readFileSync("src/" + page, "utf8").replace("/*BUNDLE*/", () => js));
  console.log("dist/" + out, (fs.statSync("dist/" + out).size / 1e6).toFixed(2), "MB");
}
