// Developer tools for the alley page. Talks to the game only through window.__demo, so the game itself stays unchanged.
const D = await new Promise((ok) => { const t = setInterval(() => { if (window.__demo?.ready) { clearInterval(t); ok(window.__demo); } }, 50); });
const J = D.level, L = J.alley || J, T = L.THREE, P = D.player, box = document.querySelector("#dev"), pre = box.querySelector("pre"), on = {}; box.hidden = false; box.addEventListener("click", (e) => e.stopPropagation());

/* ---------- switches ---------- */
const walk = J.move, look = new T.Vector3(), walls = new T.Group(); (J.alleyRoot || D.world).add(walls); walls.visible = false;
for (const [list, color] of [[L.solids, 0x35e0a8], [L.slabs, 0x4a80ff]]) for (const [a, b, c, d, lo, hi] of list) { if (b - a > 40) continue; const o = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(b - a, hi - lo, d - c)), new T.LineBasicMaterial({ color, fog: false })); o.position.set((a + b) / 2, (lo + hi) / 2, -(c + d) / 2); walls.add(o); }
const path = new T.Line(new T.BufferGeometry().setFromPoints(L.PATH.map(([x, y]) => new T.Vector3(x, L.height(x, y, y > 30 ? 1 : 0) + .1, -y))), new T.LineBasicMaterial({ color: 0xffc84a, fog: false })); walls.add(path);
const kept = new Map(), white = new T.MeshStandardMaterial({ color: 0xb0b0b0, roughness: 1 }), swap = (f) => { for (const o of L.mine) { if (!kept.has(o)) kept.set(o, o.material); o.material = f(o, kept.get(o)); } };
const bare = {}, light = (o, m) => { if (!m.lightMap) return m; return (bare[m.uuid] ??= Object.assign(white.clone(), { lightMap: m.lightMap, lightMapIntensity: m.lightMapIntensity })); }, wire = {}, wired = (o, m) => (wire[m.uuid] ??= new T.MeshBasicMaterial({ color: 0x7fd6c2, wireframe: true, fog: false }));
const TOGGLE = {
  fly: ["벽 통과 비행", "G", (v) => { J.fast = v ? 9 : 0; J.move = v ? (p, vel, dt) => { const k = D.keys; look.set(0, 0, -1).applyQuaternion(D.cam.quaternion); const s = vel.length(), f = (k.has("KeyW") ? 1 : 0) - (k.has("KeyS") ? 1 : 0); p.x += vel.x * dt; p.z += vel.z * dt; p.y += (look.y * f * s + ((k.has("Space") ? 1 : 0) - (k.has("ShiftLeft") ? 1 : 0)) * 5) * dt; } : walk; }],
  quiet: ["적 멈추기", "H", (v) => { J.quiet = v; }], god: ["무적", "J", () => {}],
  walls: ["충돌 상자와 이동 경로", "K", (v) => { walls.visible = v; }],
  light: ["조명만 보기", "L", (v) => { if (v && on.wire) set("wire", false); swap(v ? light : (o, m) => m); }], wire: ["와이어프레임", "N", (v) => { if (v && on.light) set("light", false); swap(v ? wired : (o, m) => m); }],
};
const row = {}; for (const [k, [name, key]] of Object.entries(TOGGLE)) { const l = document.createElement("label"), i = document.createElement("input"), b = document.createElement("kbd"); i.type = "checkbox"; b.textContent = key; l.append(i, name, b); document.querySelector("#dev-t").append(l); i.addEventListener("change", () => { set(k, i.checked); i.blur(); }); row[k] = i; }
function set(k, v) { on[k] = v; row[k].checked = v; TOGGLE[k][2](v); }
addEventListener("keydown", (e) => { if (e.repeat || e.metaKey || e.ctrlKey) return; for (const k in TOGGLE) if (e.code === "Key" + TOGGLE[k][1]) set(k, !on[k]); if (e.code === "Backquote") box.hidden = !box.hidden; if (e.code === "KeyP") copy(); });

/* ---------- places ---------- */
const PLACES = { 개찰구: [0, -19.3, -3.42, 0], "계단 아래": [0, -8, -3.42, 0], 거리: [-1, 6, 0, .3], 슈퍼카: [2.6, 10.6, 0, -.55], "골목 입구": [-3.4, 16.9, 0, Math.PI / 2], 전봇대: [-12.5, 16.9, 0, Math.PI / 2], 모퉁이: [-23, 16.9, 0, Math.PI / 2], "편의점 앞": [-25.4, 19.6, 0, 1.0], "편의점 안": [-29.6, 17.66, 0, 1.57], "계단 앞": [-26.4, 28, 0, 0], 집: [-26.4, 34.4, 1.92, 0] };
const button = (to, text, f) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.addEventListener("click", () => { f(b); b.blur(); }); document.querySelector(to).append(b); return b; };
if (J.goStop) ["1 새치기", "2 조직원", "3 연합", "4 단소", "5 회장님", "종착역"].forEach((n, i) => button("#dev-p", n, () => { J.goStop(i); D.step(1 / 60); D.resume(); }));
for (const [n, [x, y, f, yaw]] of Object.entries(PLACES)) button("#dev-p", n, () => { J.spawnAt(x, y, f, yaw); D.step(1 / 60); D.resume(); });
const where = () => `[${P.pos.x.toFixed(2)}, ${(-P.pos.z).toFixed(2)}, ${(P.pos.y - 1.62).toFixed(2)}, ${P.yaw.toFixed(2)}]`, copy = async (b) => { let ok = false; try { await navigator.clipboard.writeText(where()); ok = true; } catch {} if (b?.textContent) { const t = b.textContent; b.textContent = ok ? "복사됨" : "복사 안 됨"; setTimeout(() => (b.textContent = t), 900); } };
button("#dev-b", "위치 복사 (P)", copy); button("#dev-b", "처음부터", () => { J.restart(); D.step(1 / 60); D.resume(); }); button("#dev-b", "체력·탄약 채우기", () => { P.hp = 100; D.st.reserve = 200; });
const range = box.querySelector("input[type=range]"), out = box.querySelector("output"), expo = () => { D.renderer.toneMappingExposure = +range.value; out.textContent = (+range.value).toFixed(2); }; range.addEventListener("input", expo); expo();

/* ---------- read-out: counted over the whole frame, world pass and gun pass together ---------- */
const info = D.renderer.info; info.autoReset = false; let n = 0, t0 = performance.now(), worst = 0, last = t0;
(function tick(now = performance.now()) {
  requestAnimationFrame(tick); worst = Math.max(worst, now - last); last = now; n++; if (on.god) P.hp = 100; const c = info.render.calls, tri = info.render.triangles; info.reset();
  if (now - t0 > 400) { pre.textContent = `${Math.round(n * 1000 / (now - t0))} fps (가장 느린 프레임 ${worst.toFixed(0)} ms)\n그리기 ${c}회 · 삼각형 ${(tri / 1000).toFixed(0)}k\n텍스처 ${info.memory.textures} · 지오메트리 ${info.memory.geometries}\n위치 ${where()}\n${J.where()} · 처치 ${J.kills}`; n = worst = 0; t0 = now; }
})();
if (["localhost", "127.0.0.1"].includes(location.hostname) && location.port === "5190") { const es = new EventSource("/__live"); es.onmessage = () => location.reload(); }
window.__dev = { set, on, PLACES };
