// Demo video, one frame at a time in headless Chrome.  WORK=<scratch folder holding snap/dist/game> node rec.mjs dry|rec <seed> <max seconds> <name>
import { spawn } from "node:child_process"; import fs from "node:fs"; import http from "node:http"; import path from "node:path";
const [mode = "dry", seed = "7", maxS = "150", out = "out"] = process.argv.slice(2), SRC = import.meta.dirname, HERE = process.env.WORK, ROOT = path.join(HERE, "snap/dist/game");
const MIME = { html: "text/html; charset=utf-8", js: "text/javascript" };
const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split("?")[0])); if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { "content-type": MIME[f.split(".").pop()] || "application/octet-stream" }); fs.createReadStream(f).pipe(r); }).listen(0, "127.0.0.1"); await new Promise((r) => srv.on("listening", r));
const prof = path.join(HERE, "chrome-" + process.pid), ch = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + prof, "--no-first-run", "--use-angle=metal", "--enable-gpu", "--mute-audio", "--window-size=1280,720", "--hide-scrollbars", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const wsUrl = await new Promise((r) => { let b = ""; ch.stderr.on("data", (x) => { b += x; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); }), port = new URL(wsUrl).port;
const bye = (c) => { ch.kill(); srv.close(); setTimeout(() => { fs.rmSync(prof, { recursive: true, force: true }); process.exit(c); }, 800); };
const tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"), ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const wait = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { const [a, b] = wait.get(d.id); wait.delete(d.id); d.error ? b(new Error(JSON.stringify(d.error))) : a(d.result); } else if (d.method === "Runtime.exceptionThrown") console.log("PAGE ERROR", d.params.exceptionDetails.exception?.description?.slice(0, 400)); };
const cmd = (method, params = {}) => new Promise((a, b) => { wait.set(++id, [a, b]); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (e) => { const r = await cmd("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
const shot = async (q = 93) => Buffer.from((await cmd("Page.captureScreenshot", { format: "jpeg", quality: q, optimizeForSpeed: true })).data, "base64");
try {
  await cmd("Page.enable"); await cmd("Runtime.enable"); await cmd("Emulation.setDeviceMetricsOverride", { width: 1280, height: 720, deviceScaleFactor: mode === "dry" ? 1 : 1.5, mobile: false });
  await cmd("Page.navigate", { url: `http://127.0.0.1:${srv.address().port}/index.html?seed=${seed}` });
  for (let i = 0; ; i++) { await new Promise((r) => setTimeout(r, 500)); if (await ev("!!window.__demo?.ready")) break; if (i > 180) throw new Error("load timeout"); }
  console.log("loaded; gpu:", await ev(`(()=>{const g=document.createElement("canvas").getContext("webgl");const e=g.getExtension("WEBGL_debug_renderer_info");return g.getParameter(e.UNMASKED_RENDERER_WEBGL)})()`));
  await ev(fs.readFileSync(path.join(SRC, "driver.js"), "utf8") + ";1"); await ev(`document.head.insertAdjacentHTML("beforeend","<style>#keys{display:none!important}</style>");1`); console.log(await ev("REC.setup()"));
  const N = Math.round(+maxS * 60);
  if (mode === "dry") {
    fs.rmSync(path.join(HERE, out), { recursive: true, force: true }); fs.mkdirSync(path.join(HERE, out)); let last = "";
    for (let n = 0; n < N; n += 30) { const s = JSON.parse(await ev("(()=>{for(let i=0;i<30;i++){REC.step(); const f=REC.info(); if(f.over||f.dead) return JSON.stringify(f)} return JSON.stringify(REC.info())})()")); if (n % 60 === 0 || s.over || s.dead) { console.log(JSON.stringify(s)); fs.writeFileSync(path.join(HERE, out, String(n).padStart(5, "0") + ".jpg"), await shot(75)); } if (s.over || s.dead) break; }
  } else {
    const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "60", "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", path.join(HERE, out + "_v.mp4")], { stdio: ["pipe", "inherit", "inherit"] });
    await ev(`REC.audio(${+maxS + 4});1`); let end = Infinity, t0 = Date.now(), n = 0;
    for (; n < N && n < end; n++) { const s = JSON.parse(await ev(`REC.frame(${n})`)), b = await shot(); if (!ff.stdin.write(b)) await new Promise((r) => ff.stdin.once("drain", r)); if (s.over && end === Infinity) end = n + 38; if (n % 300 === 0) console.log(n, ((Date.now() - t0) / 1000).toFixed(0) + "s", JSON.stringify(s)); if (s.dead) { console.log("DEAD", JSON.stringify(s)); break; } }
    ff.stdin.end(); await new Promise((r) => ff.on("close", r)); const len = await ev("REC.wav()"), fd = fs.openSync(path.join(HERE, out + ".pcm"), "w"); for (let a = 0; a < len; a += 3e6) fs.writeSync(fd, Buffer.from(await ev(`REC.pcm(${a},3000000)`), "base64")); fs.closeSync(fd); console.log("frames", n, "pcm", len);
  }
  bye(0);
} catch (e) { console.error("FAILED", e.message); bye(1); }
