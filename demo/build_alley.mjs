// The game as static pages. Each page set shares one bundle and one folder of model files:
//   dist/game/index.html  = the whole night: last train, then the walk home      dist/game/dev.html  = the same plus developer tools (src/alley_dev.js)
//   dist/alley/index.html = only the walk home                                    dist/alley/dev.html
// node build_alley.mjs                     build once; any static server can host dist/
// node build_alley.mjs --dev [port 5190]   build, serve on localhost (/dev.html, /index.html, /alley/dev.html), rebuild and reload the browser when a source or model changes
import { build } from "esbuild"; import fs from "node:fs"; import path from "node:path"; import http from "node:http";
const PAGES = [
  { out: "dist/game/", level: "src/journey.js", title: "막차 빌런", intro: "한빛행 마지막 열차입니다. 역마다 타는 빌런을 막고 종착역에서 내려, 골목을 지나 집 문 앞까지 가세요. 소리가 납니다.", go: "승차", making: "열차와 골목을 만드는 중" },
  { out: "dist/alley/", level: "src/alley.js", title: "집으로 가는 골목", intro: "막차에서 내렸습니다. 한빛역 2번 출구로 나가 골목 안의 빌런을 뚫고 집 문 앞까지 가세요. 소리가 납니다.", go: "집으로 가기", making: "골목을 만드는 중" },
];
const assets = (names) => ({ name: "assets", setup(b) {                              // models stay separate files instead of being pasted into the script
  b.onLoad({ filter: /\.(glb|webp|bin)$/ }, (a) => { const n = path.basename(a.path); names.add(n); return { contents: `export default await globalThis.__asset(${JSON.stringify(n)});`, loader: "js", watchFiles: [a.path] }; });
} });
async function page(P) {
  const names = new Set(), opt = { bundle: true, minify: true, format: "esm", target: "es2022" }; fs.mkdirSync(P.out + "assets", { recursive: true });
  await build({ ...opt, entryPoints: ["src/main.js"], outfile: P.out + "game.js", plugins: [assets(names)], alias: { level: path.resolve(P.level) } });
  await build({ ...opt, entryPoints: ["src/alley_dev.js"], outfile: P.out + "dev.js" });
  const sizes = {}; for (const n of [...names].sort()) { fs.copyFileSync(n, P.out + "assets/" + n, fs.constants.COPYFILE_FICLONE); sizes[n] = fs.statSync(n).size; }
  const html = fs.readFileSync("src/alley.html", "utf8").replace(/\{\{(\w+)\}\}/g, (_, k) => P[k]).replace("/*SIZES*/{}", () => JSON.stringify(sizes));
  fs.writeFileSync(P.out + "index.html", html.replace("<!--DEV-->\n", "").replace("<!--DEVJS-->", ""));
  fs.writeFileSync(P.out + "dev.html", html.replace("<title>", "<title>[개발] ").replace("<!--DEV-->", () => fs.readFileSync("src/alley_dev.html", "utf8")).replace("<!--DEVJS-->", '\n<script type="module" src="dev.js"></script>'));
  console.log(new Date().toTimeString().slice(0, 8), P.out, (Object.values(sizes).reduce((a, b) => a + b, 0) / 1e6).toFixed(1), "MB of models,", (fs.statSync(P.out + "game.js").size / 1e6).toFixed(2), "MB of code");
}
const make = () => Promise.all(PAGES.map(page));
await make();
if (process.argv.includes("--dev")) {
  const port = +process.argv[process.argv.indexOf("--dev") + 1] || 5190, open = new Set(), MIME = { html: "text/html; charset=utf-8", js: "text/javascript", glb: "model/gltf-binary", bin: "application/octet-stream", webp: "image/webp" };
  http.createServer((q, r) => {
    const u = decodeURIComponent(q.url.split("?")[0]); if (u === "/__live") { r.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store" }); r.write(": hi\n\n"); open.add(r); q.on("close", () => open.delete(r)); return; }
    const alley = u.startsWith("/alley/"), root = path.resolve(PAGES[alley ? 1 : 0].out), v = alley ? u.slice(6) : u, f = path.join(root, v === "/" ? "dev.html" : v); if (!f.startsWith(root + path.sep) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); return r.end("not found"); }
    r.writeHead(200, { "content-type": MIME[f.split(".").pop()] || "application/octet-stream", "cache-control": "no-store" }); fs.createReadStream(f).pipe(r);
  }).listen(port, "127.0.0.1", () => console.log(`dev  http://localhost:${port}/dev.html\nplay http://localhost:${port}/index.html`));
  let t; const again = (_, f) => { if (f && !/\.(js|json|html|glb|webp|bin)$/.test(f)) return; clearTimeout(t); t = setTimeout(async () => { try { await make(); for (const r of open) r.write("data: reload\n\n"); } catch (e) { console.error(String(e.message).split("\n")[0]); } }, 250); };
  fs.watch("src", again); fs.watch(".", (e, f) => { if (/\.(glb|webp|bin)$/.test(f || "")) again(e, f); });
}
