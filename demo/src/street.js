// Everything outside the train: ticket hall, gates, stairs, exit 2 and a patch of night street. The same place serves every station; only the names change.
// Works in "plan" coordinates taken from the Blender script: x = along the platform, y = away from the train, feet = height with the street at 0.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import glb from "../exit.glb"; import lmWebp from "../exit_lm.webp"; import D from "./exit_data.json";
const M = THREE.MathUtils, V3 = THREE.Vector3, LM_SCALE = 4;
export const EYE = 1.62, RAD = .28, HALL = D.hall, STAIRS = D.stairs, FLOOR = D.stairs.z3, LANES = D.hall.lanes;
const NOLM = new Set(["sign", "name", "lamp", "warm", "glass", "roof"]);

/** makeTown (town.js) puts a real street around the exit and opens the road; without it the surroundings are painted and out of reach */
export async function buildStreet({ renderer, softTex, sfx }, makeTown) {
  const g = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), "");
  const lm = new THREE.Texture(await createImageBitmap(new Blob([lmWebp], { type: "image/webp" })));
  lm.flipY = false; lm.colorSpace = THREE.SRGBColorSpace; lm.channel = 1; lm.needsUpdate = true;
  const group = new THREE.Group(), city = new THREE.Group(); group.add(g.scene, city);
  const meshes = [], mats = {}, aniso = renderer.capabilities.getMaxAnisotropy();

  /* ---------- station names: one canvas, redrawn for every stop ---------- */
  const nc = document.createElement("canvas"); nc.width = 2400; nc.height = 1664; const nx = nc.getContext("2d"), nameT = new THREE.CanvasTexture(nc); nameT.colorSpace = THREE.SRGBColorSpace; nameT.anisotropy = aniso; nameT.flipY = false;
  const FONT = '"Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", sans-serif';
  function setName(ko, en, near = "", nearEn = "") {
    const c = nx, NAVY = "#1e242c", OR = "#e0803f", YE = "#ffcd14", W = "#fff", G = "#bec6ce";
    const txt = (t, x, y, px, col, w = 800, al = "left", max = 1e4) => { c.font = `${w} ${px}px ${FONT}`; const m = c.measureText(t).width; if (m > max) c.font = `${w} ${px * max / m}px ${FONT}`; c.fillStyle = col; c.textAlign = al; c.textBaseline = "middle"; c.fillText(t, x, y); return Math.min(m, max); };
    const disc = (x, y, r, col) => { c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); }, line = (x, y, r) => { disc(x, y, r, OR); txt("한빛", x, y + r * .06, r * .82, W, 800, "center"); }, two = (x, y, r) => { disc(x, y, r, YE); txt("2", x, y + r * .07, r * 1.5, "#16181c", 900, "center"); };
    const cell = (x, y, w, h, bar) => { c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.translate(x, y); c.fillStyle = NAVY; c.fillRect(0, 0, w, h); if (bar) { c.fillStyle = OR; c.fillRect(0, h - bar, w, bar); } };
    c.fillStyle = "#000"; c.fillRect(0, 0, 2400, 1664);
    cell(0, 0, 2400, 360, 30); two(200, 166, 122); const w0 = txt(ko + "역", 400, 128, 168, W, 900, "left", 860); txt(en + " Station", 404, 264, 64, G, 600, "left", 860); line(400 + w0 + 190, 164, 102); txt(near, 2326, 124, 104, W, 800, "right", 2326 - (400 + w0 + 330)); txt(nearEn, 2326, 234, 56, G, 500, "right", 2326 - (400 + w0 + 330)); c.restore();
    cell(0, 364, 520, 1300, 48); c.fillStyle = OR; c.fillRect(0, 0, 520, 42); line(260, 222, 128); txt(ko + "역", 260, 446, 130, W, 900, "center", 470); txt(en + " Station", 260, 542, 50, G, 600, "center", 470); two(260, 800, 178); txt("나가는 곳", 260, 1070, 78, W, 800, "center"); txt("Exit 2", 260, 1154, 52, G, 600, "center"); c.restore();
    for (const y of [364, 632]) { cell(528, y, 1600, 260, 22); if (y < 500) two(150, 120, 92); else line(150, 120, 92); txt(ko + "역", 300, 92, 122, W, 900, "left", 980); txt(en + " Station", 304, 192, 46, G, 600, "left", 980); if (y < 500) line(1470, 120, 80); else txt("대합실", 1550, 118, 84, YE, 800, "right"); c.restore(); }
    cell(528, 900, 1000, 92); txt(ko + "역 주변 안내도", 30, 48, 52, W); c.restore(); nameT.needsUpdate = true;
  }
  setName("한빛", "Hanbit", "국악원 · 노래방거리", "Gugagwon · Noraebang-geori");

  g.scene.traverse((o) => {
    if (!o.isMesh) return; const k = o.material.name; let m = o.material; o.userData.mat = k; meshes.push(o);
    for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = aniso;
    if (k === "sign") m = new THREE.MeshBasicMaterial({ map: m.map, color: 0xf2f2f2, toneMapped: false });
    else if (k === "name") m = new THREE.MeshBasicMaterial({ map: nameT, color: 0xf2f2f2, toneMapped: false });
    else if (k === "lamp") m = new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 4.8, 4.4) });
    else if (k === "warm") m = new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 6.2, 3.4) });
    else if (k === "glass") { m = new THREE.MeshStandardMaterial({ color: 0x9fb4b4, roughness: .04, transparent: true, opacity: .13, depthWrite: false, side: THREE.DoubleSide }); o.renderOrder = 2; }
    else if (k === "roof") { m = new THREE.MeshStandardMaterial({ color: 0x8fa6a8, roughness: .16, transparent: true, opacity: .34, depthWrite: false, side: THREE.DoubleSide }); o.renderOrder = 1; }
    if (!NOLM.has(k)) { m.lightMap = lm; m.lightMapIntensity = Math.PI * LM_SCALE; if (m.normalMap) m.normalScale.setScalar(k === "tactile" || k === "tactbar" ? 1.5 : 1); o.receiveShadow = ["ftile", "stone", "paver", "asphalt", "tactile", "tactbar"].includes(k); }
    o.material = mats[k] = m;
  });
  const town = makeTown ? await makeTown({ mats, aniso, lmScale: LM_SCALE, lightmap: lm }) : null, B = [...D.street, Infinity]; if (town) { B.splice(0, 6, ...town.street); city.add(town.group); meshes.push(...town.meshes); }      // B: near wall, near kerb, far wall, both ends, far kerb
  /* ---------- night city around the playable patch: painted, never reached ---------- */
  const cv = (w, h, f) => { const c = document.createElement("canvas"); c.width = w; c.height = h; f(c.getContext("2d"), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; return t; };
  let seed = 11; const rr = (a = 1, b = 0) => { seed = (seed * 16807) % 2147483647; return b + seed / 2147483647 * (a - b); };
  const skyT = cv(4096, 1024, (c, w, h) => {
    const q = c.createLinearGradient(0, 0, 0, h); q.addColorStop(0, "#0c1120"); q.addColorStop(.55, "#1a1e2c"); q.addColorStop(.80, "#38303a"); q.addColorStop(1, "#5c4538"); c.fillStyle = q; c.fillRect(0, 0, w, h);
    for (const [n, hi, base, lit] of [[34, 300, "#1a1b22", .16], [26, 430, "#121319", .22], [20, 330, "#0c0d11", .26]]) for (let i = 0; i < n; i++) {
      const bw = rr(190, 90), bh = rr(hi, hi * .35), x = (i + rr(.4, -.4)) * w / n, y = h - bh; c.fillStyle = base; c.fillRect(x, y, bw, bh); if (rr() < .35) c.fillRect(x + bw * .3, y - 16, bw * .3, 16);
      const sx = rr(15, 11), sy = rr(19, 15), warm = rr(); for (let v = y + 10; v < h - 12; v += sy) for (let u = x + 7; u < x + bw - 9; u += sx) if (rr() < lit) { c.fillStyle = `rgba(${warm < .5 ? "255,206,140" : "214,226,255"},${rr(.85, .22)})`; c.fillRect(u, v, sx * .55, sy * .5); }
    }
    for (const [x, y, t, col] of [[700, 640, "한빛노래타운", "#ff4f7b"], [1500, 700, "24시 해장국", "#ffd257"], [2380, 660, "PC방", "#57c8ff"], [3300, 690, "사우나", "#ff7a3c"]]) { c.font = '800 30px "Apple SD Gothic Neo"'; c.fillStyle = "rgba(0,0,0,.8)"; const tw = c.measureText(t).width; c.fillRect(x - 10, y - 32, tw + 20, 44); c.shadowColor = col; c.shadowBlur = 18; c.fillStyle = col; c.fillText(t, x, y); c.shadowBlur = 0; }
    c.fillStyle = "#ff2a22"; c.shadowColor = "#ff2a22"; c.shadowBlur = 16; c.fillRect(1932, 566, 6, 40); c.fillRect(1920, 578, 30, 6);     // every Korean skyline has a red church cross
  }); skyT.wrapS = THREE.RepeatWrapping; skyT.repeat.x = -1;
  const sky = new THREE.Mesh(new THREE.CylinderGeometry(58, 58, 30, 48, 1, true), new THREE.MeshBasicMaterial({ map: skyT, side: THREE.BackSide, fog: false })); sky.position.y = 13.5; city.add(sky);
  const capT = new THREE.Mesh(new THREE.CircleGeometry(58, 48).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x0c1120, fog: false })); capT.position.y = 28.4; city.add(capT);
  // road and pavements keep going into the haze
  const far = (src, x0, x1, z0, z1, y, tile, dim) => { const m = src.clone(); m.lightMap = null; m.emissive = new THREE.Color(...dim); m.emissiveMap = m.map; m.color.setScalar(.2); const w = x1 - x0, l = z1 - z0, geo = new THREE.PlaneGeometry(w, l).rotateX(-Math.PI / 2), uv = geo.attributes.uv, p = geo.attributes.position; for (let i = 0; i < uv.count; i++) uv.setXY(i, (p.getX(i) + x0 + w / 2) / tile, (-(p.getZ(i) + z0 + l / 2)) / tile); const o = new THREE.Mesh(geo, m); o.position.set(x0 + w / 2, y, z0 + l / 2); city.add(o); };
  const [gx0, curb, gx1, gy0, gy1] = D.street, dim = [.42, .34, .27]; if (town) { const m = new THREE.Mesh(new THREE.CircleGeometry(58, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x0c0b0c })); m.position.y = -.34; city.add(m); m.visible = true; } else paint();
  function paint() {
  for (const [a, b] of [[-58, -gy1], [-gy0, 58]]) { far(mats.paver, gx0, curb, a, b, 0, 1.2, dim); far(mats.asphalt, curb, gx1, a, b, -.15, 2, dim); }
  far(mats.asphalt, gx1, 19, -58, 58, -.151, 2, dim); far(mats.paver, 19, 58, -58, 58, 0, 1.2, dim); far(mats.paver, -58, gx0, -58, 58, -.01, 1.2, dim);
  // the rest of the street: painted fronts on plain boxes. All shop names are made up.
  const SHOPS = [["엄마손 분식", "#c8321e", "#fff4d8"], ["한빛약국", "#0f7a44", "#ffffff"], ["백조세탁소", "#1d4f9c", "#ffffff"], ["꼬꼬댁 치킨호프", "#e0a10d", "#3a1406"], ["은하수 노래연습장", "#5a1f8a", "#ffe45c"], ["쓰리쿠션 당구장", "#0d5c4a", "#f3f3e4"], ["막차 24시 해장국", "#123c69", "#ffd166"], ["정도 공무원 학원", "#0f5132", "#ffffff"], ["PC방 제트", "#12161f", "#57e0ff"], ["한빛부동산", "#f2f2ea", "#b3261e"], ["바르게 치과", "#e9f3f7", "#17618a"], ["제일철물", "#d9d2bd", "#28323a"]];
  const front = (w, fl, base, n0) => { const S = 56, H = 3.9 + fl * 3.1; return [H, cv(w * S, H * S, (c, W, Hh) => {
    c.fillStyle = base; c.fillRect(0, 0, W, Hh); for (let i = 0; i < 260; i++) { c.fillStyle = `rgba(0,0,0,${rr(.16, .02)})`; c.fillRect(rr(W), rr(Hh), rr(5, 1), rr(190, 20)); }
    const sign = (x, y, w, h, i, lit) => { const [t, bg, fg] = SHOPS[i % SHOPS.length]; c.globalAlpha = lit ? 1 : .32; c.fillStyle = bg; c.fillRect(x, y, w, h); c.fillStyle = fg; let px = h * .62; c.font = `800 ${px}px "Apple SD Gothic Neo"`; const m = c.measureText(t).width; if (m > w * .9) { px *= w * .9 / m; c.font = `800 ${px}px "Apple SD Gothic Neo"`; } c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(t, x + w / 2, y + h * .54); c.globalAlpha = 1; };
    for (let f = 0; f < fl; f++) { const y = Hh - (3.9 + (f + 1) * 3.1) * S + .7 * S, on = rr() < .34, n = Math.max(2, Math.round(w / 1.7)), ww = W / n; for (let i = 0; i < n; i++) { const lit = on && rr() < .8; c.fillStyle = "#07090c"; c.fillRect(i * ww + ww * .12, y, ww * .76, 1.5 * S); if (lit) { c.fillStyle = rr() < .5 ? "#cfd9e6" : "#e6c386"; c.globalAlpha = rr(.8, .35); c.fillRect(i * ww + ww * .14, y + 3, ww * .72, 1.5 * S - 6); c.globalAlpha = 1; } c.fillStyle = "rgba(190,190,185,.35)"; c.fillRect(i * ww + ww * .49, y, 3, 1.5 * S); } if (rr() < .75) sign(W * rr(.2, .04), y + 1.62 * S, W * rr(.74, .5), .66 * S, n0 + f + 3, rr() < .6); }
    const k = Math.max(1, Math.round(w / 4.6)), sw = W / k; for (let i = 0; i < k; i++) { const open = rr() < .3, y = Hh - 2.55 * S; sign(i * sw + 8, Hh - 3.55 * S, sw - 16, .85 * S, n0 + i * 5, open || rr() < .35); if (open) { const q = c.createLinearGradient(0, y, 0, Hh); q.addColorStop(0, "#fff0cc"); q.addColorStop(1, "#8a6a40"); c.fillStyle = q; c.fillRect(i * sw + 14, y, sw - 28, 2.5 * S); c.fillStyle = "rgba(40,26,14,.55)"; for (let j = 0; j < 7; j++) c.fillRect(i * sw + 20 + rr(sw - 80), y + rr(1.5, .9) * S, rr(50, 18), rr(1.4, .6) * S); c.fillStyle = "#20242a"; for (const t of [0, .33, .66, 1]) c.fillRect(i * sw + 12 + t * (sw - 28), y, 5, 2.5 * S); } else { c.fillStyle = "#4b4e50"; c.fillRect(i * sw + 14, y, sw - 28, 2.5 * S); c.fillStyle = "rgba(0,0,0,.28)"; for (let v = y; v < Hh; v += 5) c.fillRect(i * sw + 14, v, sw - 28, 2); } }
    const g2 = c.createLinearGradient(0, 0, 0, Hh); g2.addColorStop(0, "rgba(4,6,12,.80)"); g2.addColorStop(.55, "rgba(4,6,12,.42)"); g2.addColorStop(1, "rgba(4,6,12,.12)"); c.globalCompositeOperation = "multiply"; c.fillStyle = g2; c.fillRect(0, 0, W, Hh); c.globalCompositeOperation = "source-over";
  })]; };
  const plain = new THREE.MeshBasicMaterial({ color: 0x0b0c10 }), WALL = ["#57504a", "#6a3426", "#4c5154", "#6b6557", "#3f4448"];
  const house = (x, z0, w, fl, dir, n) => { const [H, t] = front(w, fl, WALL[n % WALL.length], n), f = new THREE.MeshBasicMaterial({ map: t, color: 0xd0d0d0 }), o = new THREE.Mesh(new THREE.BoxGeometry(9, H, w - .12), [dir > 0 ? f : plain, dir > 0 ? plain : f, plain, plain, plain, plain]); o.position.set(x - dir * 4.5, H / 2 - .02, z0 + w / 2); city.add(o); };
  let z = 9.5; [[9, 3], [11, 4], [8, 2], [12, 5]].forEach(([w, f], i) => { house(-5.2, z, w, f, 1, i); z += w + (i === 0 ? 2.2 : 0); });
  z = -13; [[10, 4], [9, 3], [12, 5], [9, 2]].forEach(([w, f], i) => { z -= w; house(-5.2, z, w, f, 1, i + 4); });
  z = -50; [[12, 3], [10, 5], [13, 4], [9, 2], [11, 6], [12, 3], [10, 4], [13, 5], [10, 3]].forEach(([w, f], i) => { house(22, z, w, f, -1, i + 7); z += w; });
  }
  function halo(x, y, z, s, c, o) { const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color: c, opacity: o, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); h.position.set(x, y, z); h.scale.setScalar(s); city.add(h); }
  halo(2.47, 6.45, 2.2, 2.6, 0xffb46a, .34); if (town) for (const [x, y, z] of town.lights) halo(x, z, -y, 2.2, 0xffb46a, .34); else for (const [x, z] of [[18, -14], [18, 8], [18, 30], [18, -36], [4.2, -30], [4.2, 26]]) { halo(x, 6.4, z, 1.8, 0xffb46a, .55); const p = new THREE.Mesh(new THREE.CylinderGeometry(.05, .08, 6.4, 8), new THREE.MeshBasicMaterial({ color: 0x0b0c10 })); p.position.set(x + (x > 10 ? .5 : 0), 3.2, z); city.add(p); }


  /* ---------- gates: glass flaps that swing away, a card beep, a red alarm for fare dodgers ---------- */
  const flapM = new THREE.MeshStandardMaterial({ color: 0xff9a3c, roughness: .2, transparent: true, opacity: .62 }), lanes = LANES.map(([a, b]) => {
    const w = (b - a) / 2 - .02, x = (a + b) / 2, leaf = [-1, 1].map((s) => { const p = new THREE.Group(), m = new THREE.Mesh(new THREE.BoxGeometry(w, .62, .018), flapM); m.position.x = -s * w / 2; p.position.set(s < 0 ? a : b, FLOOR + .62, -HALL.gy); p.add(m); group.add(p); return { p, s }; });
    const light = new THREE.Mesh(new THREE.BoxGeometry(.12, .02, .5), new THREE.MeshBasicMaterial({ color: 0x1c3a24 })); light.position.set(b + .1, FLOOR + 1.0, -HALL.gy); group.add(light); return { x, a, b, leaf, light, k: 0, hold: 0, dir: 1, alarm: 0 };
  });
  /** someone at plan (x, y) wants through; villains never pay */
  function tap(x, y, pays) {
    for (const l of lanes) if (Math.abs(x - l.x) < .46 && Math.abs(y - HALL.gy) < 1.35) { if (l.hold <= 0) { l.dir = y < HALL.gy ? 1 : -1; if (pays) sfx.beep(); else { sfx.alarm(); l.alarm = 1.6; } } l.hold = .55; return l; }
  }
  function updateGates(dt) {
    for (const l of lanes) { l.hold -= dt; l.alarm -= dt; const t = l.hold > 0 ? 1 : 0; if (Math.abs(t - l.k) > .001) { l.k += (t - l.k) * (1 - Math.exp(-14 * dt)); for (const f of l.leaf) f.p.rotation.y = f.s * l.dir * l.k * 1.5; } l.light.material.color.setHex(l.alarm > 0 ? (l.alarm * 6 % 1 > .5 ? 0xff2a1a : 0x3a0a08) : l.hold > 0 ? 0x3cff7a : 0x1c3a24); }
  }

  /* ---------- heights and walls, straight from the Blender script ---------- */
  const S = STAIRS, [X0, CURB, X1, Y0, Y1, CURB2] = B;
  const solids = [...D.solids, [-3, -S.w, S.ye, S.yt, -5, -.05], [S.w, 3, S.ye, S.yt, -5, -.05], ...(town ? town.solids : [])];
  // the ground between street and hall: only stops sight and the camera
  const slabs = [[-60, -S.w, -60, 20, HALL.c, -.02], [S.w, 60, -60, 20, HALL.c, -.02], [-S.w, S.w, S.yt, 20, HALL.c, -.02], [-S.w, S.w, S.ye, -4.4, -.32, -.02], [-S.w, S.w, HALL.yp, S.ye, HALL.c, -.02], ...(town ? [[-60, 60, 20, 60, HALL.c, -.02]] : [])];
  const lerp = (y, ya, za, yb, zb) => za + (zb - za) * (ya - y) / (ya - yb);
  function height(x, y, feet) {
    if (feet < -.6 && y <= S.y3) return S.z3;
    if (Math.abs(x) < S.w + .24 && y > S.ye - .5 && y < S.sill && (y > -4.4 || feet < -.6)) {
      if (y > 3.30) return .15; if (y > S.yt) return S.top; if (Math.abs(x) > S.w + .02) return 0;
      if (y > S.y1) return lerp(y, S.yt, S.top, S.y1, S.z1); if (y > S.y2) return S.z1; return lerp(y, S.y2, S.z1, S.y3, S.z3);
    }
    return x > CURB + .2 && x < CURB2 - .2 ? -.15 : 0;
  }
  /** push a circle out of every wall that is as high as the person; q = {x, y} is changed */
  function collide(q, feet, list, r0 = RAD) {
    if (feet > -.6) { q.x = M.clamp(q.x, X0 + r0, X1 - r0); q.y = M.clamp(q.y, Y0 + .3, Y1 - .3); }
    for (const [a, b, c, d, lo, hi] of list) {
      if (feet + 1.6 < lo || feet + .32 > hi) continue; const dx = q.x - M.clamp(q.x, a, b), dy = q.y - M.clamp(q.y, c, d), r = Math.hypot(dx, dy); if (r >= r0) continue;
      if (r > 1e-5) { q.x += dx / r * (r0 - r); q.y += dy / r * (r0 - r); }
      else { const e = [q.x - a, b - q.x, q.y - c, d - q.y], i = e.indexOf(Math.min(...e)); if (i === 0) q.x = a - r0; else if (i === 1) q.x = b + r0; else if (i === 2) q.y = c - r0; else q.y = d + r0; }
    }
    return q;
  }
  const metal = new Set(["steel", "dark", "shutter", "glass", "roof", "sign", "name", "green"]);

  /* ---------- reflections: once from the hall, once from the street ---------- */
  const env = {}; {
    const w = new THREE.Scene(), pm = new THREE.PMREMGenerator(renderer), shot = (x, y, z) => pm.fromScene(w, 0, .05, 60, { size: 256, position: new V3(x, y, z) }).texture; w.background = new THREE.Color(0x0a0d14); w.add(group); group.updateMatrixWorld(true);
    w.environmentIntensity = .25; env.street = town ? shot(8, 2.2, -5) : shot(0, 1.3, -5.2); w.environment = env.street; env.hall = shot(0, FLOOR + 1.5, -(HALL.gy + 3.5)); w.environment = null; w.remove(group);
    for (const [k, m] of Object.entries(mats)) if (m.isMeshStandardMaterial) { m.envMap = k === "ftile" ? env.hall : env.street; m.envMapIntensity = k === "ftile" ? .55 : 1; }
    if (town) for (const m of Object.values(town.mats)) if (m.isMeshStandardMaterial) m.envMap = env.street;
    flapM.envMap = env.hall;
  }
  let buzz = 0; const lampC = mats.lamp.color.clone();
  const flicker = (dt) => { if ((buzz -= dt) < -7) buzz = .12 + Math.random() * .25; mats.lamp.color.copy(lampC).multiplyScalar(buzz > 0 && Math.random() < .5 ? .7 : 1); };
  return { group, city, meshes, mats, env, solids, slabs, metal, height, collide, tap, updateGates, flicker, setName, lanes, street: B, nodes: town ? town.nodes : [] };
}
/** where a ray enters a box [x0, x1, y0, y1, z0, z1], or Infinity */
export function boxT(o, d, q) {
  let t0 = 0, t1 = Infinity;
  for (let i = 0; i < 3; i++) { const lo = q[i * 2], hi = q[i * 2 + 1]; if (Math.abs(d[i]) < 1e-7) { if (o[i] < lo || o[i] > hi) return Infinity; continue; } let u = (lo - o[i]) / d[i], v = (hi - o[i]) / d[i]; if (u > v) [u, v] = [v, u]; if (u > t0) t0 = u; if (v < t1) t1 = v; if (t0 > t1) return Infinity; }
  return t0;
}
