// Hanbit convenience store: take goods off the shelf (E), pay at the counter (E), eat them any time (1-6), put the last one back (X).
// The room itself (shelves, counter, lamps) is part of alley.glb, built by store() in blender/build_alley.py; it also says where the shelves are (alley_data.json: store).
// Local axes here: x = -v (v = depth behind the shop front), z = u (along the front), y up. Every product is made up.
import * as THREE from "three";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";
import clerkGlb from "../crowd_w2.glb";

/* ---------- what a designer would tune: price in won, hp = health given back, run = seconds of quicker walking ---------- */
export const SHOP = { wallet: 20000, basket: 6, reach: 2.3, quick: 1.2 };
export const GOODS = {
  tuna:   { name: "참치마요 삼각김밥", tag: "참치마요", price: 1300, hp: 15, shape: "tri", c: "#e9e4d2", b: "#1d5fa8" },
  bulgogi:{ name: "불고기 삼각김밥", tag: "불고기", price: 1400, hp: 15, shape: "tri", c: "#ece3cf", b: "#a8321e" },
  gimbap: { name: "골목 김밥", tag: "골목김밥", price: 3200, hp: 25, shape: "roll", c: "#1c211c", b: "#e0b23a" },
  lunch:  { name: "막차 도시락", tag: "막차도시락", price: 5500, hp: 50, shape: "tray", c: "#2a2320", b: "#d2562a", art: "lunch" },
  milk:   { name: "초코우유", tag: "초코우유", price: 1600, hp: 15, shape: "carton", c: "#5b3420", b: "#f0dcc0" },
  banana: { name: "바나나우유", tag: "바나나우유", price: 1700, hp: 15, shape: "carton", c: "#f2d254", b: "#3a7a3c" },
  coffee: { name: "첫차 캔커피", tag: "첫차커피", price: 1500, hp: 5, run: 25, shape: "can", c: "#3a2418", b: "#d8b070" },
  bolt:   { name: "번쩍 에너지", tag: "번쩍", price: 2500, hp: 10, run: 45, shape: "can", c: "#12161c", b: "#b8e028" },
  honey:  { name: "꿀물", tag: "꿀물", price: 1800, hp: 30, shape: "can", c: "#d9a21b", b: "#6b2c10" },
  cider:  { name: "별빛사이다", tag: "별빛사이다", price: 1700, hp: 15, shape: "bottle", c: "#1f8a4c", b: "#f4f6f0" },
  water:  { name: "한빛샘물", tag: "한빛샘물", price: 1100, hp: 10, shape: "bottle", c: "#a9d3ea", b: "#1c5fa6" },
  tea:    { name: "보리차", tag: "보리차", price: 1500, hp: 10, shape: "bottle", c: "#a5662a", b: "#f3e6c8" },
  ramen:  { name: "얼큰 컵라면", tag: "얼큰라면", price: 1500, hp: 25, shape: "cup", c: "#c62d22", b: "#ffd23c" },
  udon:   { name: "담백 컵우동", tag: "담백우동", price: 1600, hp: 25, shape: "cup", c: "#f1ead8", b: "#c0632a" },
  chips:  { name: "감자칩", tag: "감자칩", price: 1700, hp: 10, shape: "bag", c: "#f0b51e", b: "#b5261e" },
  shrimp: { name: "새우과자", tag: "새우과자", price: 1500, hp: 10, shape: "bag", c: "#e2633c", b: "#fff1d8" },
  corn:   { name: "옥수수콘", tag: "옥수수콘", price: 1600, hp: 10, shape: "bag", c: "#3b8f4d", b: "#ffe36a" },
  choco:  { name: "네모초콜릿", tag: "네모초콜릿", price: 1200, hp: 10, run: 10, shape: "box", c: "#4a2130", b: "#e6b84c" },
  cookie: { name: "버터쿠키", tag: "버터쿠키", price: 2200, hp: 15, shape: "box", c: "#26549c", b: "#f5dfa8" },
  band:   { name: "구급 밴드", tag: "구급밴드", price: 3500, hp: 45, shape: "box", c: "#f3f4f2", b: "#c8242b" },
  tissue: { name: "물티슈", tag: "물티슈", price: 1000, hp: 3, shape: "bag", c: "#cfe6ee", b: "#2b7fae" },
  ice:    { name: "메론바", tag: "메론바", price: 900, hp: 10, shape: "bar", c: "#9bd06a", b: "#1e6b34" },
  redbar: { name: "팥바", tag: "팥바", price: 900, hp: 10, shape: "bar", c: "#7d3b3b", b: "#f4dfcf" },
};
// which goods lie where, left to right; one list per piece of shelf, in the order build_alley.py writes them
const PLAN = {
  cool0: [["water"], ["tea", "water"], ["cider", "tea"], ["water", "cider"]], cool1: [["gimbap", "lunch"], ["milk", "banana"], ["cider", "honey"], ["tea", "water"]],
  cool2: [["lunch"], ["banana", "milk"], ["coffee", "honey"], ["bolt", "cider"]], cool3: [["tuna", "bulgogi"], ["bulgogi", "tuna"], ["honey", "coffee"], ["coffee", "bolt"]],
  midl0: [["chips", "corn"]], midl1: [["shrimp", "chips"]], midl2: [["corn", "shrimp", "chips"]], midr0: [["tissue", "cookie"]], midr1: [["cookie", "choco"]], midr2: [["choco", "band", "cookie"]],
  wall0: [["udon"], ["tissue"]], wall1: [["ramen", "udon"], ["corn"]], wall2: [["udon", "ramen"], ["shrimp", "chips"]], wall3: [["ramen", "udon"], ["choco", "cookie"]], wall4: [["ramen"], ["band", "tissue"]],
  back0: [["cookie", "tissue"]], back1: [["band", "cookie"]], back2: [["tissue", "band"]], ice: [["ice"], ["redbar"]],
};
const SIZE = { can: [.066, .122, .066], bottle: [.066, .215, .066], cup: [.098, .11, .098], bag: [.165, .22, .07], box: [.13, .09, .05], tri: [.105, .10, .045], tray: [.20, .15, .05], carton: [.062, .125, .062], bar: [.075, .17, .022], roll: [.19, .05, .05] };
const FONT = "'Apple SD Gothic Neo','Noto Sans KR',sans-serif", won = (n) => n.toLocaleString("ko-KR") + "원", ROUND = ["can", "bottle", "cup"], M = THREE.MathUtils, V3 = THREE.Vector3;

function shapeOf(kind) {
  const [w, h, d] = SIZE[kind], lathe = (P) => { const g = new THREE.LatheGeometry(P.map(([r, y]) => new THREE.Vector2(r, y)), 16), p = g.attributes.position; for (let i = 0; i < p.count; i++) g.attributes.uv.setY(i, p.getY(i) / h); return g.rotateY(-Math.PI / 2); };
  const planar = (g) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) g.attributes.uv.setXY(i, p.getX(i) / w + .5, p.getY(i) / h); return g; };
  if (kind === "can") return lathe([[0, .003], [.026, 0], [.033, .009], [.033, .110], [.028, .121], [.026, .118], [0, .118]]);
  if (kind === "bottle") return lathe([[0, 0], [.030, 0], [.033, .006], [.033, .135], [.028, .160], [.014, .188], [.014, .192], [.0165, .193], [.0165, .213], [0, .215]]);
  if (kind === "cup") return lathe([[0, 0], [.035, 0], [.047, .100], [.049, .102], [.049, .107], [0, .109]]);
  if (kind === "tri") { const s = new THREE.Shape([[-w / 2, 0], [w / 2, 0], [.012, h], [-.012, h]].map(([x, y]) => new THREE.Vector2(x, y))); return planar(new THREE.ExtrudeGeometry(s, { depth: d - .01, bevelSize: .004, bevelThickness: .005, bevelSegments: 1 }).translate(0, 0, -d / 2 + .005)); }
  if (kind === "roll") return planar(new THREE.CylinderGeometry(h / 2, h / 2, w, 12).rotateZ(Math.PI / 2).translate(0, h / 2, 0));
  if (kind === "bag" || kind === "bar") {      // pillow with flat welded ends
    const g = new THREE.BoxGeometry(w, h, d, 6, 8, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / w * 2, y = p.getY(i) / h * 2, k = Math.sqrt(Math.max(0, 1 - x ** 4)) * Math.sqrt(Math.max(0, 1 - Math.abs(y) ** 3)); p.setZ(i, p.getZ(i) * (.06 + .94 * k)); p.setX(i, p.getX(i) * (1 - .07 * (1 - y * y))); }
    g.computeVertexNormals(); return planar(g.translate(0, h / 2, 0));
  }
  if (kind === "carton") { const g = new THREE.BoxGeometry(w, h, d, 1, 4, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) + h / 2; p.setY(i, y); if (y > h * .74) p.setZ(i, p.getZ(i) * (y > h * .99 ? .06 : 1)); } g.computeVertexNormals(); return g; }
  return new THREE.BoxGeometry(w, h, d).translate(0, h / 2, 0);
}
function labelOf(P) {
  const round = ROUND.includes(P.shape), c = document.createElement("canvas"), W = c.width = round ? 512 : 256, H = c.height = 256, g = c.getContext("2d"), light = (h) => parseInt(h.slice(1, 3), 16) * .3 + parseInt(h.slice(3, 5), 16) * .59 + parseInt(h.slice(5, 7), 16) * .11 > 140;
  g.fillStyle = P.c; g.fillRect(0, 0, W, H); const [y0, y1] = { can: [54, 190], bottle: [118, 214], cup: [70, 196], roll: [40, 216], tri: [128, 236], tray: [8, 62], carton: [92, 226] }[P.shape] || [62, 178];
  for (const x of round ? [128, 384] : [128]) {
    g.fillStyle = P.b; if (P.shape === "box") g.fillRect(0, y0, W, y1 - y0); else { g.beginPath(); g.roundRect(x - 112, y0, 224, y1 - y0, 18); g.fill(); }
    if (P.art === "lunch") { g.fillStyle = "#15110f"; g.fillRect(12, 72, 232, 172); g.fillStyle = "#f4f1e8"; g.fillRect(20, 80, 112, 156); g.fillStyle = "#1b1a18"; g.beginPath(); g.arc(76, 156, 13, 0, 7); g.fill(); g.fillStyle = "#8c4a22"; g.fillRect(140, 80, 96, 74); g.fillStyle = "#6f3517"; for (let i = 0; i < 4; i++) g.fillRect(146 + i * 23, 88, 15, 58); g.fillStyle = "#5f9a3c"; g.fillRect(140, 162, 44, 74); g.fillStyle = "#e8b92e"; g.fillRect(192, 162, 44, 74); }
    if (["ramen", "udon"].some((k) => GOODS[k] === P)) { g.strokeStyle = P.c; g.lineWidth = 5; for (let i = 0; i < 4; i++) { g.beginPath(); for (let k = 0; k <= 20; k++) g.lineTo(x - 90 + k * 9, y1 - 12 - i * 9 + Math.sin(k * .9 + i) * 4); g.stroke(); } }
    let px = P.shape === "tray" ? 40 : 58; g.textAlign = "center"; g.textBaseline = "middle"; do { g.font = `800 ${px}px ${FONT}`; px -= 2; } while (g.measureText(P.tag).width > 204); g.fillStyle = light(P.b) ? "#1a1a1a" : "#ffffff"; g.fillText(P.tag, x, (y0 + y1) / 2 - (y1 - y0 > 90 ? 12 : 0));
  }
  if (P.shape === "can") { g.fillStyle = "#c9ccd0"; g.fillRect(0, 0, W, 22); g.fillRect(0, H - 12, W, 12); } if (P.shape === "bottle") { g.fillStyle = P.b; g.fillRect(0, 0, W, 27); } if (P.shape === "cup") { g.fillStyle = "#eeeae0"; g.fillRect(0, 0, W, 18); }
  if (P.shape === "bag" || P.shape === "bar") { g.fillStyle = "rgba(255,255,255,.35)"; g.fillRect(0, 0, W, 12); g.fillRect(0, H - 12, W, 12); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}

export async function buildStore({ D, parse, group, probe, solids, player, enemies, st, sfx, say, $, aimRay }) {
  const S = D.store, root = new THREE.Group(); root.position.set(S.x, 0, S.u0 ? -S.y : -S.y); group.add(root); root.updateMatrixWorld(true);
  const env = probe(S.x - 3.4, S.y - 4.3, 1.5), std = (color, roughness, o = {}) => new THREE.MeshStandardMaterial({ color, roughness, envMap: env, envMapIntensity: 1.15, ...o }), meshes = [];
  const DOOR = { x: S.x - .07, y: S.y - (S.door[0] + S.door[1]) / 2, w: S.door[1] - S.door[0] }, inside = (x, y) => x < S.x - S.v0 && x > S.x - S.v1 && y < S.y - S.u0 && y > S.y - S.u1;

  /* ---------- goods on the shelves ---------- */
  const slots = [], runs = [], byKind = Object.fromEntries(Object.keys(GOODS).map((k) => [k, []])), used = {}, rnd = (a, b) => a + Math.random() * (b - a);
  for (const [name, u0, u1, v0, v1, z, gap, face] of S.shelves) {
    const i = used[name] = (used[name] ?? -1) + 1, kinds = PLAN[name][i % PLAN[name].length], alongU = face === "v-" || face === "z+", a0 = alongU ? u0 : v0, a1 = alongU ? u1 : v1, flat = face === "z+", sell = !name.startsWith("back"), L = (a1 - a0) / kinds.length;
    kinds.forEach((kind, n) => {
      const [w, h, d] = SIZE[GOODS[kind].shape], from = a0 + n * L, cols = Math.max(1, Math.floor((L - .02) / (w + .012))), step = (L - .02) / cols, depth = flat ? v1 - v0 : alongU ? v1 - v0 : u1 - u0, dd = flat ? h + .02 : d + .01, rows = Math.min(flat ? 3 : 3, Math.floor(depth / dd)), run = { kind, sell, slots: [], face }, high = !flat && ["can", "cup", "roll", "tri", "box"].includes(GOODS[kind].shape) ? Math.min(2, Math.floor((gap - .05) / h)) : flat ? 3 : 1;
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) for (let k = 0; k < high; k++) {
        const a = from + .01 + (c + .5) * step, b = (r + .5) * dd + .012, y = z + (flat ? k * (d + .002) + d / 2 : k * h), u = alongU ? a : face === "u-" ? u0 + b : u1 - b, v = alongU ? v0 + b : a;
        const s = { kind, run, r, k, i: byKind[kind].length, p: new V3(-v, y, u), yaw: (alongU ? Math.PI / 2 : face === "u-" ? Math.PI : 0) + rnd(-.05, .05), flat, there: true, pull: 0 }; byKind[kind].push(s); run.slots.push(s); slots.push(s);
      }
      const box = new THREE.Box3(); for (const s of run.slots) box.expandByPoint(s.p); box.expandByVector(new V3(.05, .02, .05)); box.max.y = z + (flat ? .16 : gap); box.min.y = z - .03; run.box = box; run.front = face === "v-" ? new V3(1, 0, 0) : face === "u-" ? new V3(0, 0, -1) : face === "u+" ? new V3(0, 0, 1) : new V3(0, 1, 0); run.tag = [alongU ? from + L / 2 : null, alongU ? null : from + L / 2, z, u0, u1, v0]; runs.push(run);
    });
  }
  const inst = {}, one = {}, m4 = new THREE.Matrix4(), qq = new THREE.Quaternion(), eu = new THREE.Euler(), pos = new V3(), sc = new V3(), col = new THREE.Color();
  function place(s) { eu.set(s.flat ? -Math.PI / 2 : 0, s.yaw, 0, "YXZ"); pos.copy(s.p).addScaledVector(s.run.front, s.pull * .035); m4.compose(pos, qq.setFromEuler(eu), sc.setScalar(s.there ? 1 : 0)); inst[s.kind].setMatrixAt(s.i, m4); col.setScalar(([1, .72, .5][s.r] ?? .5) * (1 + s.pull * .5)); inst[s.kind].setColorAt(s.i, col); inst[s.kind].instanceMatrix.needsUpdate = true; inst[s.kind].instanceColor.needsUpdate = true; }
  for (const [k, P] of Object.entries(GOODS)) {
    const geo = shapeOf(P.shape), mat = std(0xffffff, { can: .3, bottle: .15, bag: .32, bar: .35 }[P.shape] ?? .55, { map: labelOf(P), side: P.shape === "bag" || P.shape === "bar" ? THREE.DoubleSide : THREE.FrontSide }); one[k] = [geo, mat];
    const o = inst[k] = new THREE.InstancedMesh(geo, mat, Math.max(1, byKind[k].length)); o.userData.mat = "goods"; o.userData.goods = k; for (const s of byKind[k]) place(s); o.computeBoundingSphere(); root.add(o); meshes.push(o);
  }
  /* price tags on the shelf edges: one picture, one mesh */
  {
    const K = Object.keys(GOODS), c = document.createElement("canvas"), g = c.getContext("2d"), R = Math.ceil(K.length / 4); c.width = 1024; c.height = R * 100; g.textBaseline = "middle";
    K.forEach((k, i) => { const x = i % 4 * 256, y = (i / 4 | 0) * 100; g.fillStyle = "#fbfaf4"; g.fillRect(x, y, 256, 100); g.fillStyle = "#1f8a4c"; g.fillRect(x, y, 256, 10); g.fillStyle = "#23262a"; g.textAlign = "left"; g.font = `600 27px ${FONT}`; g.fillText(GOODS[k].tag, x + 12, y + 32); g.textAlign = "right"; g.font = `800 42px ${FONT}`; g.fillText(won(GOODS[k].price), x + 246, y + 71); });
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const P = [], U = [], I = [], w = .115, h = .045;
    for (const r of runs) { if (!r.sell || r.face === "z+") continue; const [u, v, z, u0, u1, v0] = r.tag, f = r.face, x = f === "v-" ? -(v0 - .022) : -v, zz = f === "v-" ? u : f === "u-" ? u0 - .024 : u1 + .024, right = new V3(0, 1, 0).cross(r.front), i = K.indexOf(r.kind), a = i % 4 / 4, b = 1 - (i / 4 | 0) / R, n = P.length / 3; for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(x + right.x * sx * w / 2, z - .006 + sy * h / 2, zz + right.z * sx * w / 2); U.push(a + (sx + 1) / 8, b - (1 - sy) / 2 / R); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2)); geo.setIndex(I); geo.computeVertexNormals(); root.add(new THREE.Mesh(geo, std(0xffffff, .6, { map: t })));
  }

  /* ---------- printed things: signs over the shelves, posters, till screen ---------- */
  const board = (w, h, x, y, z, ry, paint, glow = false) => { const c = document.createElement("canvas"), g = c.getContext("2d"), k = 420; c.width = Math.round(w * k); c.height = Math.round(h * k); g.textAlign = "center"; g.textBaseline = "middle"; paint(g, c.width, c.height, (t, px, x, y, col, wt = 800) => { g.fillStyle = col; g.font = `${wt} ${px}px ${FONT}`; g.fillText(t, x, y); }); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h).rotateY(ry), glow ? new THREE.MeshBasicMaterial({ map: t }) : std(0xffffff, .5, { map: t })); o.position.set(x, y, z); root.add(o); return { o, g, c, t }; };
  const fill = (g, W, H, c) => { g.fillStyle = c; g.fillRect(0, 0, W, H); }, GR = "#1f8a4c", E = Math.PI / 2;
  [["간편식", 2.0], ["우유 · 도시락", 3.56], ["커피 · 음료", 5.15], ["생수 · 에너지", 6.74]].forEach(([t, u]) => board(1.5, .2, -5.54, 2.14, u, E, (g, W, H, T) => { fill(g, W, H, GR); T(t, 52, W / 2, H / 2 + 2, "#fff"); }, true));
  board(4.1, .24, -3.15, 2.2, 7.705, Math.PI, (g, W, H, T) => { fill(g, W, H, GR); T("컵라면", 58, W * .2, H / 2, "#fff"); T("과자 · 생활용품", 58, W * .7, H / 2, "#fff"); });
  board(1.9, .26, -1.95, 2.3, 1.02, 0, (g, W, H, T) => { fill(g, W, H, GR); T("계산대", 70, W / 2, H / 2, "#ffe36a"); });
  const poster = (v, bg, a, b, c, ink = "#fff") => board(.52, .74, -v, 1.62, 1.012, 0, (g, W, H, T) => { fill(g, W, H, bg); g.fillStyle = "rgba(255,255,255,.16)"; g.beginPath(); g.arc(W * .5, H * .62, W * .36, 0, 7); g.fill(); T(a, 25, W / 2, H * .14, ink); T(b, 46, W / 2, H * .30, ink); T(c, 27, W / 2, H * .92, ink, 600); const P = GOODS[c === "막차 도시락" ? "lunch" : c === "첫차 캔커피" ? "coffee" : "ice"], L = labelOf(P).image; g.drawImage(L, 0, 0, Math.min(256, L.width), 256, W * .28, H * .44, W * .44, W * .44); });
  poster(3.5, "#d2562a", "야근한 당신에게", "든든한 밤", "막차 도시락"); poster(4.12, "#3a2418", "첫차까지 버티기", "따뜻하게", "첫차 캔커피"); poster(4.74, "#2f8f58", "골목 끝 디저트", "단돈 900원", "메론바");
  const till = board(.30, .20, -2.12, 1.24, 2.80, 0, () => {}, true); { const b = new THREE.Mesh(new THREE.BoxGeometry(.33, .23, .02), std(0x17191c, .5)); b.position.set(-2.12, 1.24, 2.787); root.add(b); }
  const tillShow = (a, b) => { const { g, c, t } = till, W = c.width, H = c.height; fill(g, W, H, "#0f2a1c"); g.fillStyle = "#bfe8cd"; g.font = `600 17px ${FONT}`; g.fillText(a, W / 2, H * .3); g.fillStyle = "#fff"; g.font = `800 26px ${FONT}`; g.fillText(b, W / 2, H * .66); t.needsUpdate = true; }; let tillText = "";

  /* ---------- sliding door ---------- */
  const leaf = new THREE.Group(), steel = std(0x9a9da0, .35, { metalness: .8 }), [d0, d1, dh] = S.door; let open = 0, wantOpen = false; const doorSolid = [S.x - .14, S.x, S.y - d1, S.y - d0, 0, dh]; solids.push(doorSolid);
  { const bar = (z0, z1, y0, y1) => { const o = new THREE.Mesh(new THREE.BoxGeometry(.03, y1 - y0, z1 - z0), steel); o.position.set(-.13, (y0 + y1) / 2, (z0 + z1) / 2); leaf.add(o); }; bar(d0, d0 + .05, .02, dh); bar(d1 - .05, d1, .02, dh); bar(d0, d1, .02, .12); bar(d0, d1, dh - .06, dh); bar(d0 + .1, d0 + .125, .85, 1.25);
    const gl = new THREE.Mesh(new THREE.PlaneGeometry(d1 - d0, dh).rotateY(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x9fb4b4, roughness: .04, transparent: true, opacity: .14, depthWrite: false, side: THREE.DoubleSide, envMap: env })); gl.position.set(-.13, dh / 2, (d0 + d1) / 2); gl.renderOrder = 2; leaf.add(gl);
    const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = 256; c.height = 128; g.fillStyle = "#1f8a4c"; g.beginPath(); g.roundRect(0, 0, 256, 128, 18); g.fill(); g.fillStyle = "#fff"; g.textAlign = "center"; g.font = `800 54px ${FONT}`; g.fillText("자동문", 128, 62); g.font = `600 26px ${FONT}`; g.fillText("AUTO DOOR", 128, 102); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const s = new THREE.Mesh(new THREE.PlaneGeometry(.26, .13).rotateY(Math.PI / 2), std(0xffffff, .5, { map: t })); s.position.set(-.108, 1.42, (d0 + d1) / 2); leaf.add(s); root.add(leaf); }

  /* ---------- clerk: one of the passengers' models in the shop's green ---------- */
  const cg = await parse(clerkGlb), clerk = SkeletonUtils.clone(cg.scene), mix = new THREE.AnimationMixer(clerk), acts = {}, bone = {}; for (const c of cg.animations) acts[c.name] = mix.clipAction(c);
  clerk.traverse((o) => {
    if (o.isBone) bone[o.name] = o; if (!o.isMesh) return; if (o.name.startsWith("Far")) { o.visible = false; return; } o.frustumCulled = false; const src = o.geometry.attributes.color; if (src) o.geometry.setAttribute("aReg", src);
    const m = o.material = std(0xffffff, .78, { map: o.material.map, side: THREE.DoubleSide, alphaTest: .4, envMapIntensity: 1.5 }), T = { c0: { value: new THREE.Color(0x1f8a4c) }, c1: { value: new THREE.Color(0x22262d) }, c2: { value: new THREE.Color(0x15110f) } };
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, T); s.vertexShader = "attribute vec3 aReg; uniform vec3 c0, c1, c2; varying vec4 vTint;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\n vTint = vec4(c0 * aReg.r + c1 * aReg.g + c2 * aReg.b, min(1., aReg.r + aReg.g + aReg.b));"); s.fragmentShader = "varying vec4 vTint;\n" + s.fragmentShader.replace("#include <map_fragment>", "#include <map_fragment>\n diffuseColor.rgb = mix(diffuseColor.rgb, min(diffuseColor.rgb / .214, vec3(2.5)) * vTint.rgb, vTint.a);"); }; m.customProgramCacheKey = () => "clerk";
  });
  const POST = { u: 1.95, v: 2.0 }; clerk.position.set(-POST.v, .012, POST.u); root.add(clerk); let act = null; const play = (n, f = .3) => { const a = acts[n]; if (!a || act === a) return; a.reset().play(); if (act) act.crossFadeTo(a, f, false); act = a; }; play("Wait", 0); mix.update(.5);

  /* ---------- buying ---------- */
  let wallet, basket, bag, boost, heal, sale, fear, met, scold, eatT, paidT, spent; const table = new THREE.Group(), falling = []; root.add(table);
  const sum = (L) => L.reduce((a, s) => a + GOODS[s.kind].price, 0), at = () => [player.pos.x, -player.pos.z], here = () => player.pos.y > 1 && inside(...at());
  const safe = () => fear <= 0, near = () => { const [x, y] = at(), u = S.y - y, v = S.x - x; return u > S.counter[1] - .1 && u < S.counter[1] + 1.1 && v > S.counter[2] - .2 && v < S.counter[3] + .35; };
  const eye = new V3(), dir = new V3(), rr = new THREE.Ray(), hitP = new V3(), hp = new V3(); let aim = null, prompt = "";
  /** the product under the crosshair, within arm's reach */
  function look() {
    if (!here() || player.dead || sale) return null; aimRay(eye, dir); rr.origin.copy(eye).sub(root.position); rr.direction.copy(dir); let best = null, bd = 1e9; hp.copy(player.pos).sub(root.position);
    for (const r of runs) { if (!rr.intersectBox(r.box, hitP)) continue; const d = hitP.distanceTo(rr.origin); if (d < bd && (hitP.x - hp.x) * dir.x + (hitP.y - hp.y) * dir.y + (hitP.z - hp.z) * dir.z > 0) { bd = d; best = { r, at: hitP.clone() }; } }
    if (!best || !best.r.sell || best.at.distanceTo(hp) > SHOP.reach) return null; let s = null, sd = 1e9; for (const q of best.r.slots) if (q.there) { const d = Math.abs(best.r.front.x ? q.p.z - best.at.z : q.p.x - best.at.x) * 2 + (best.r.face === "z+" ? Math.abs(q.p.z - best.at.z) * 2 : 0) + q.r * .3 - q.k * .12; if (d < sd) { sd = d; s = q; } } return { run: best.r, slot: s };
  }
  function giveBack(s) { s.there = true; s.pull = 0; place(s); }
  const stage = (s, v, u = 2.98) => { const o = new THREE.Mesh(...one[s.kind]); o.position.set(-v, S.counter[4], u); o.rotation.y = 0; table.add(o); return o; };
  function use() {
    if (player.dead) return; if (sale) { if (sale.step === "pay") pay(); return; }
    if (aim?.slot) { if (basket.length >= SHOP.basket) return say(`한 번에 ${SHOP.basket}개까지 들 수 있습니다.`, 2); const s = aim.slot; s.there = false; s.pull = 0; place(s); basket.push(s); aim = null; sfx.rustle(); return; }
    if (!here() || !near()) return; if (!safe()) return say("점원: 빌런부터 어떻게 좀 해 주세요!", 2.5); if (!basket.length) return say(paidT > 0 ? "점원: 더 필요한 거 있으세요?" : "점원: 물건 골라서 가져오시면 계산해 드릴게요.", 2.5);
    sale = { step: "scan", t: .35, n: 0, total: 0, L: [...basket], obj: basket.map((s, i) => stage(s, 1.0 + i * .13)) }; sfx.rustle();
  }
  function pay() {
    if (sale.total > wallet) { sfx.deny(); say("점원: 잔액이 부족하다고 나와요. X로 물건을 빼 주세요.", 3); return endSale(); } if (bag.length + basket.length > SHOP.basket) { say("봉투가 꽉 찼습니다. 숫자 키로 먼저 먹거나 X로 물건을 빼세요.", 3); return endSale(); }
    wallet -= sale.total; spent += sale.total; sfx.paid(); receipt(sale.L, sale.total); for (const s of basket) bag.push(s.kind); basket = []; paidT = 7; endSale(); say("점원: 감사합니다. 조심히 들어가세요!", 3);
  }
  function endSale() { sale = null; table.clear(); }
  function back() { if (sale || !basket.length) return; giveBack(basket.pop()); sfx.rustle(); }
  function eat(i) { if (player.dead || eatT > 0 || !bag[i]) return; const k = bag.splice(i, 1)[0], P = GOODS[k]; eatT = .9; heal += P.hp; if (P.run) boost = Math.max(boost, P.run); ["can", "bottle", "carton"].includes(P.shape) ? sfx.gulp() : k === "band" || k === "tissue" ? sfx.rustle() : sfx.bite(); say(`${P.name} · 체력 +${P.hp}${P.run ? ` · ${P.run}초 동안 걸음이 빨라집니다` : ""}`, 2.2); }
  function receipt(L, total) {
    const n = {}; for (const s of L) n[s.kind] = (n[s.kind] || 0) + 1; const el = $("#receipt"); el.replaceChildren(); const row = (a, b, c = "") => { const d = document.createElement("div"), x = document.createElement("span"), y = document.createElement("span"); d.className = c; x.textContent = a; y.textContent = b; d.append(x, y); el.append(d); };
    row("한빛편의점 한빛로12길점", "", "h"); for (const k in n) row(`${GOODS[k].name}${n[k] > 1 ? " ×" + n[k] : ""}`, won(GOODS[k].price * n[k])); row("합계", won(total), "t"); row("부가세 포함", won(Math.round(total / 11))); row("카드 승인", "남은 돈 " + won(wallet));
  }
  function reset() { for (const s of slots) if (!s.there || s.pull) giveBack(s); for (const f of falling) f.o.removeFromParent(); falling.length = 0; wallet = SHOP.wallet; basket = []; bag = []; boost = heal = fear = eatT = paidT = spent = 0; met = scold = false; sale = null; aim = null; table.clear(); open = 0; shown = ""; }

  /* ---------- keys ---------- */
  let ticks = 0, seenTick = -1; setInterval(() => { seenTick = ticks === seenTick ? -1 : ticks; }, 250);       // keys only count while this level is running
  addEventListener("keydown", (e) => { if (e.repeat || e.metaKey || e.ctrlKey || !$("#start").hidden || seenTick < 0) return; if (e.code === "KeyE") use(); if (e.code === "KeyX") back(); if (/^Digit[1-6]$/.test(e.code)) eat(+e.code[5] - 1); });

  let shown = ""; const X = new V3(), qa = new THREE.Quaternion(), qb = qa.clone(), qc = qa.clone(), qp = qa.clone(), rest = {}; let gaze = 0;
  { const c2 = SkeletonUtils.clone(cg.scene); c2.updateMatrixWorld(true); c2.traverse((o) => { if (o.isBone && ["neck_01", "head"].includes(o.name)) rest[o.name] = new V3(0, 0, 1).applyQuaternion(o.getWorldQuaternion(new THREE.Quaternion()).invert()); }); }      // which way each bone points when the face looks straight ahead
  function update(dt) {
    ticks++; const [x, y] = at(), far = Math.hypot(x - S.x + 3, y - S.y + 4); root.visible = far < 26 && player.pos.y > .5; if (heal > 0) { const k = Math.min(heal, dt * 28); heal -= k; player.hp = Math.min(100, player.hp + k); } boost = Math.max(0, boost - dt); eatT -= dt; paidT -= dt; fear = Math.max(0, fear - dt); if (!root.visible) return;
    const isIn = here(); for (const e of enemies) if (!e.dead && e.state !== "wait" && Math.hypot(e.pos.x - S.x, -e.pos.z - DOOR.y) < (isIn ? 5 : 9)) fear = Math.max(fear, 1.2);
    /* door */
    const dd = Math.hypot(x - DOOR.x, y - DOOR.y), held = isIn && basket.length > 0; let w = dd < 1.55 && !held; for (const e of enemies) if (!e.dead && e.state !== "wait" && Math.hypot(e.pos.x - DOOR.x, -e.pos.z - DOOR.y) < 1.2) w = true;
    if (w !== wantOpen) { wantOpen = w; if (dd < 12) sfx.slideDoor(); } open += ((w ? 1 : 0) - open) * (1 - Math.exp(-7 * dt)); leaf.position.z = open * (DOOR.w - .06); doorSolid[4] = open > .55 ? 90 : 0; doorSolid[5] = open > .55 ? 91 : dh;
    if (held && dd < 1.3) { if (!scold) { scold = true; say("점원: 손님, 계산하고 가셔야죠! (카운터에서 E, X는 되돌리기)", 3); } } else if (dd > 2) scold = false;
    if (isIn && !met) { met = true; sfx.bell(); say(safe() ? (st.away ? "점원: 어서 오세요, 한빛편의점입니다." : "점원: 어서 오세요… 저, 총은 좀 넣어 주시겠어요? [B]") : "점원: 으악, 밖에 저 사람들 뭐예요!", 3); } if (!isIn && dd > 5) met = false;
    if (!isIn && basket.length) { basket.forEach(giveBack); basket = []; say("계산하지 않은 물건은 두고 나왔습니다.", 2.5); } if (sale && (!isIn || !near() || !safe())) endSale();
    /* what is under the crosshair */
    const was = aim?.slot; aim = isIn ? look() : null; if (was && was !== aim?.slot && was.there) { was.pull = 0; place(was); } if (aim?.slot && aim.slot.pull < 1) { aim.slot.pull = Math.min(1, aim.slot.pull + dt * 8); place(aim.slot); }
    /* till */
    if (sale?.step === "scan" && (sale.t -= dt) <= 0) { if (sale.n < sale.L.length) { sale.total += GOODS[sale.L[sale.n].kind].price; sfx.scan(); sale.n++; sale.t = .42; if (sale.n === sale.L.length) sale.t = .3; } else { sale.step = "pay"; say(`점원: ${won(sale.total)}입니다. 카드 꽂아 주세요.`, 5); } }
    if (sale) sale.obj.forEach((o, i) => { const done = i < sale.n, tv = done ? 2.45 + (i % 3) * .14 : 1.35 + (i - sale.n) * .13, tu = done ? 2.74 + (i / 3 | 0) * .13 : 2.98, k = 1 - Math.exp(-9 * dt); o.position.x += (-tv - o.position.x) * k; o.position.z += (tu - o.position.z) * k; });
    /* clerk */
    const line = sale ? [`상품 ${sale.n}개`, won(sale.total)] : paidT > 0 ? ["결제 완료", "감사합니다"] : ["한빛편의점", "어서 오세요"]; if (line.join() !== tillText) { tillText = line.join(); tillShow(...line); }
    play(safe() ? "Wait" : "Duck", .25); mix.update(dt); gaze += ((isIn && safe() ? 1 : 0) - gaze) * (1 - Math.exp(-5 * dt)); if (gaze > .01) { clerk.updateMatrixWorld(true); for (const [n, k] of [["neck_01", .4], ["head", 1]]) { const h = bone[n]; if (!h) continue; h.getWorldQuaternion(qa); if (!rest[n]) continue; const f = X.copy(rest[n]).applyQuaternion(qa); eye.copy(player.pos).sub(h.getWorldPosition(pos)).normalize(); qb.setFromUnitVectors(f, eye); qc.identity().slerp(qb, gaze * k * .9); h.parent.getWorldQuaternion(qp); h.quaternion.copy(qp.invert().multiply(qc.multiply(qa))); h.updateMatrixWorld(true); } } const lx = player.pos.x - root.position.x - clerk.position.x, lz = player.pos.z - root.position.z - clerk.position.z, yaw = isIn && safe() ? M.clamp(Math.atan2(lx, lz), -.9, .9) : 0; clerk.rotation.y += (yaw - clerk.rotation.y) * (1 - Math.exp(-4 * dt));
    /* goods knocked off the shelf by a bullet */
    for (const f of falling) { if (f.rest) continue; f.v.y -= 9.8 * dt; f.o.position.addScaledVector(f.v, dt); f.o.rotation.x += f.w * dt; f.o.rotation.z += f.w * .6 * dt; if (f.o.position.y < .05) { f.o.position.y = .05; if (Math.abs(f.v.y) < .8) { f.rest = true; f.o.rotation.x = Math.PI / 2; } f.v.y *= -.3; f.v.x *= .5; f.v.z *= .5; f.w *= .4; sfx.thud(.5); } }
  }
  /** a bullet hit goods: that one jumps off the shelf */
  function shot(kind, id, d) { fear = Math.max(fear, 4); const s = byKind[kind][id]; if (!s?.there) return; s.there = false; place(s); const o = new THREE.Mesh(...one[kind]); o.position.copy(s.p).addScaledVector(s.run.front, .12); root.add(o); falling.push({ o, v: new V3(s.run.front.x * 1.6 + d.x * .3, 1.4, s.run.front.z * 1.6 + d.z * .3), w: rnd(5, 11) }); if (falling.length > 24) falling.shift().o.removeFromParent(); }

  function hud() {
    const isIn = here(); let p = ""; if (isIn && !player.dead) p = sale ? (sale.step === "pay" ? `E  카드로 ${won(sale.total)} 결제` : `계산 중… ${won(sale.total)}`) : aim ? (aim.slot ? `E  집기 · ${GOODS[aim.run.kind].name} ${won(GOODS[aim.run.kind].price)}` : `${GOODS[aim.run.kind].name} · 다 팔렸습니다`) : near() && basket.length ? `E  계산하기 · ${basket.length}개 ${won(sum(basket))}` : "";
    if (p !== prompt) { prompt = p; $("#use").textContent = p; $("#use").style.opacity = p ? 1 : 0; } $("#receipt").style.opacity = paidT > 0 ? 1 : 0;
    const key = [isIn, wallet, basket.length, bag.join(), Math.ceil(boost)].join("|"); if (key === shown) return; shown = key;
    const B = $("#basket"); B.style.opacity = isIn ? 1 : 0; B.replaceChildren(); const line = (a, b, c) => { const d = document.createElement("div"), x = document.createElement("span"), y = document.createElement("span"); if (c) d.className = c; x.textContent = a; y.textContent = b; d.append(x, y); B.append(d); }; line("지갑", won(wallet), "h"); for (const s of basket) line(GOODS[s.kind].name, won(GOODS[s.kind].price)); if (basket.length) { line("합계", won(sum(basket)), sum(basket) > wallet ? "t over" : "t"); line("X  마지막 물건 되돌리기", ""); } else line("물건을 보고 E로 집으세요", "");
    const G = $("#bag"); G.replaceChildren(); bag.forEach((k, i) => { const d = document.createElement("div"), b = document.createElement("b"); b.textContent = i + 1; d.append(b, GOODS[k].name, Object.assign(document.createElement("i"), { textContent: "+" + GOODS[k].hp })); G.append(d); }); if (boost > 0) G.append(Object.assign(document.createElement("div"), { textContent: `빠른 걸음 ${Math.ceil(boost)}초` }));
  }
  /** way in or out for villains who cannot see the player: a point to walk to, or null for the usual path */
  function route(x, y, px, py) {
    const a = inside(x, y), b = inside(px, py); if (a === b) return a ? [px, py] : null; if (a) return Math.abs(y - DOOR.y) > .3 && x < DOOR.x - .4 ? [DOOR.x - .7, DOOR.y] : [DOOR.x + 1.4, DOOR.y];
    const lane = DOOR.x + 1.8; if (Math.hypot(x - lane, y - DOOR.y) > 3) return null; return Math.abs(y - DOOR.y) > .25 && x > DOOR.x + .5 ? [lane, DOOR.y] : [DOOR.x - .9, DOOR.y];
  }
  reset();
  return { root, clerk, meshes, slots, runs, inside, here, near, use, back, eat, update, hud, reset, shot, route, noise() { if (here()) fear = Math.max(fear, 4); }, get quick() { return boost > 0 ? SHOP.quick : 1; }, get state() { return { wallet, spent, basket: basket.map((s) => s.kind), bag: [...bag], aim: aim?.run.kind, sale: sale?.step, fear, open, boost, prompt }; }, DOOR };
}
