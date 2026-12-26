// The way home (exit 2 -> alley) as two pages that share one bundle and one set of model files:
//   dist/alley/index.html = the game        dist/alley/dev.html = the same game plus developer tools (src/alley_dev.js)
// node build_alley.mjs                     build once; any static server can host dist/alley/
// node build_alley.mjs --dev [port 5190]   build, serve on localhost, rebuild and reload the browser when a source or model changes
import { build } from "esbuild"; import fs from "node:fs"; import path from "node:path"; import http from "node:http";
const OUT = "dist/alley/", names = new Set();
const assets = { name: "assets", setup(b) {                                         // models stay separate files instead of being pasted into the script
  b.onLoad({ filter: /\.(glb|webp)$/ }, (a) => { const n = path.basename(a.path); names.add(n); return { contents: `export default await globalThis.__asset(${JSON.stringify(n)});`, loader: "js", watchFiles: [a.path] }; });
} };
async function make() {
  fs.mkdirSync(OUT + "assets", { recursive: true }); names.clear(); const opt = { bundle: true, minify: true, format: "esm", target: "es2022" };
  await build({ ...opt, entryPoints: ["src/main.js"], outfile: OUT + "game.js", plugins: [assets], alias: { level: path.resolve("src/alley.js") } });
  await build({ ...opt, entryPoints: ["src/alley_dev.js"], outfile: OUT + "dev.js" });
  const sizes = {}; for (const n of [...names].sort()) { fs.copyFileSync(n, OUT + "assets/" + n); sizes[n] = fs.statSync(n).size; }
  const page = fs.readFileSync("src/alley.html", "utf8").replace("/*SIZES*/{}", () => JSON.stringify(sizes));
  fs.writeFileSync(OUT + "index.html", page.replace("<!--DEV-->\n", "").replace("<!--DEVJS-->", ""));
  fs.writeFileSync(OUT + "dev.html", page.replace("<title>", "<title>[개발] ").replace("<!--DEV-->", () => fs.readFileSync("src/alley_dev.html", "utf8")).replace("<!--DEVJS-->", '\n<script type="module" src="dev.js"></script>'));
  console.log(new Date().toTimeString().slice(0, 8), "built", (Object.values(sizes).reduce((a, b) => a + b, 0) / 1e6).toFixed(1), "MB of models,", (fs.statSync(OUT + "game.js").size / 1e6).toFixed(2), "MB of code");
}
await make();
if (process.argv.includes("--dev")) {
  const port = +process.argv[process.argv.indexOf("--dev") + 1] || 5190, open = new Set(), MIME = { html: "text/html; charset=utf-8", js: "text/javascript", glb: "model/gltf-binary", webp: "image/webp" };
  http.createServer((q, r) => {
    const u = decodeURIComponent(q.url.split("?")[0]); if (u === "/__live") { r.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store" }); r.write(": hi\n\n"); open.add(r); q.on("close", () => open.delete(r)); return; }
    const root = path.resolve(OUT), f = path.join(root, u === "/" ? "dev.html" : u); if (!f.startsWith(root + path.sep) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); return r.end("not found"); }
    r.writeHead(200, { "content-type": MIME[f.split(".").pop()] || "application/octet-stream", "cache-control": "no-store" }); fs.createReadStream(f).pipe(r);
  }).listen(port, "127.0.0.1", () => console.log(`dev  http://localhost:${port}/dev.html\nplay http://localhost:${port}/index.html`));
  let t; const again = (_, f) => { if (f && !/\.(js|json|html|glb|webp)$/.test(f)) return; clearTimeout(t); t = setTimeout(async () => { try { await make(); for (const r of open) r.write("data: reload\n\n"); } catch (e) { console.error(String(e.message).split("\n")[0]); } }, 250); };
  fs.watch("src", again); fs.watch(".", (e, f) => { if (/\.(glb|webp)$/.test(f || "")) again(e, f); });
}
