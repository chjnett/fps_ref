// Ordinary passengers: seated, holding a strap, waiting on the platform. They duck or run when villains come near or shots are fired, and calm down afterwards.
// They are never targets: bullets, sight lines and villains ignore them. Models: blender/build_passenger.py (8 adults, recoloured here so nobody looks like a copy).
// Drawing: all clips are baked once into a texture of bone matrices, so everybody is two instanced meshes (near / far) per model.
import * as THREE from "three";
import m1 from "../crowd_m1.glb"; import m2 from "../crowd_m2.glb"; import m3 from "../crowd_m3.glb"; import m4 from "../crowd_m4.glb";
import w1 from "../crowd_w1.glb"; import w2 from "../crowd_w2.glb"; import w3 from "../crowd_w3.glb"; import w4 from "../crowd_w4.glb";

export const TUNE = { seats: .66, straps: 7, platform: 26, near: 5.5, fear: 12, shot: 17, run: 3.5, walk: 1.14, flee: .45 };
const CAP = 48, FPS = 15, FADE = .28, M = THREE.MathUtils;
const TOPS = [0x23272e, 0x39424f, 0x5b6470, 0x8a8f94, 0xb9b4a8, 0x2c3a2f, 0x6b4a3a, 0x7a2f33, 0x2d4468, 0xa58b63, 0x151619, 0x4d5a45, 0xc7c9cc, 0x5a4a66], BOTS = [0x16181c, 0x22262d, 0x2b3a55, 0x3a4a68, 0x4a4238, 0x6d6353, 0x33363a], HAIR = [0x0e0c0b, 0x15110f, 0x1c1512, 0x2a1d16], GREY = [0x6f6d6a, 0x8b8986, 0x3a3836];
const rnd = (a, b) => a + Math.random() * (b - a), pick = (a) => a[Math.random() * a.length | 0];

/** every clip of one person as rows of bone matrices (3 texels per bone) */
function bake(g) {
  const near = g.scene.getObjectByName("Person"), far = g.scene.getObjectByName("Far"), S = near.skeleton, nb = S.bones.length, mix = new THREE.AnimationMixer(g.scene), clips = {}, m = new THREE.Matrix4(); let rows = 0;
  for (const c of g.animations) { clips[c.name] = { r: rows, n: Math.max(2, Math.round(c.duration * FPS)), d: c.duration }; rows += clips[c.name].n; }
  const data = new Float32Array(nb * 3 * rows * 4);
  for (const c of g.animations) {
    const C = clips[c.name], a = mix.clipAction(c); mix.stopAllAction(); a.play();
    for (let i = 0; i < C.n; i++) { mix.setTime(i / C.n * c.duration); g.scene.updateMatrixWorld(true); for (let b = 0; b < nb; b++) { const e = m.multiplyMatrices(S.bones[b].matrixWorld, S.boneInverses[b]).elements, o = ((C.r + i) * nb + b) * 12; for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) data[o + r * 4 + k] = e[k * 4 + r]; } }
  }
  mix.stopAllAction(); const t = new THREE.DataTexture(data, nb * 3, rows, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return { t, clips, near, far };
}
const VERT = `
attribute vec4 bIdx, bWgt, aAnim, aInfo; attribute vec3 aReg; uniform sampler2D bones; varying vec4 vTint;
mat4 boneOf(float r, float b) { ivec2 p = ivec2(int(b + .5) * 3, int(r + .5)); vec4 x = texelFetch(bones, p, 0), y = texelFetch(bones, p + ivec2(1, 0), 0), z = texelFetch(bones, p + ivec2(2, 0), 0); return mat4(x.x, y.x, z.x, 0., x.y, y.y, z.y, 0., x.z, y.z, z.z, 0., x.w, y.w, z.w, 1.); }
mat4 poseOf(float r) { mat4 m = boneOf(r, bIdx.x) * bWgt.x; if (bWgt.y > 0.) m += boneOf(r, bIdx.y) * bWgt.y; if (bWgt.z > 0.) m += boneOf(r, bIdx.z) * bWgt.z; if (bWgt.w > 0.) m += boneOf(r, bIdx.w) * bWgt.w; return m; }
mat4 pose() { mat4 m = poseOf(aAnim.x) * (1. - aAnim.z) + poseOf(aAnim.y) * aAnim.z; if (aAnim.w > 0.) m = m * (1. - aAnim.w) + poseOf(aInfo.x) * aAnim.w; return m; }
vec3 unpackC(float c) { return pow(vec3(floor(c / 65536.), floor(mod(c, 65536.) / 256.), mod(c, 256.)) / 255., vec3(2.2)); }
`;
function patch(m, bones, depth) {
  m.onBeforeCompile = (s) => {
    s.uniforms.bones = { value: bones }; s.vertexShader = VERT + s.vertexShader;
    if (!depth) s.vertexShader = s.vertexShader.replace("#include <beginnormal_vertex>", "#include <beginnormal_vertex>\n mat4 sk = pose(); objectNormal = mat3(sk) * objectNormal;");
    s.vertexShader = s.vertexShader.replace("#include <begin_vertex>", `${depth ? "mat4 sk = pose();" : "vTint = vec4(unpackC(aInfo.y) * aReg.r + unpackC(aInfo.z) * aReg.g + unpackC(aInfo.w) * aReg.b, min(1., aReg.r + aReg.g + aReg.b));"} vec3 transformed = (sk * vec4(position, 1.)).xyz;`);
    if (!depth) {      // somebody the camera stands in is not drawn
      s.vertexShader = s.vertexShader.replace("#include <project_vertex>", "#include <project_vertex>\n if (distance(cameraPosition.xz, instanceMatrix[3].xz) < .46) gl_Position = vec4(2., 2., 2., 1.);");
      s.fragmentShader = "varying vec4 vTint;\n" + s.fragmentShader.replace("#include <map_fragment>", "#include <map_fragment>\n diffuseColor.rgb = mix(diffuseColor.rgb, min(diffuseColor.rgb / .214, vec3(2.5)) * vTint.rgb, vTint.a);");
    }
  };
  m.customProgramCacheKey = () => "crowd" + (depth ? "D" : ""); return m;
}

export async function buildCrowd({ parse, env, world, stn, carZ, CARS, DOORS, crates, straps, enemies, player, doorsOpen }) {
  const G = await Promise.all([m1, m2, m3, m4, w1, w2, w3, w4].map(parse)), group = new THREE.Group(), mats = []; world.add(group);
  const KIND = G.map((g, i) => {
    const B = bake(g), map = B.near.material.map, mat = patch(new THREE.MeshStandardMaterial({ map, roughness: .78, envMap: env, side: THREE.DoubleSide, alphaTest: .4 }), B.t), dep = patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), B.t, true); mats.push(mat); map.anisotropy = 4;
    const inst = [B.near, B.far].map((src, k) => {
      const q = src.geometry, geo = new THREE.BufferGeometry(); geo.setIndex(q.index); for (const [a, b] of [["position", "position"], ["normal", "normal"], ["uv", "uv"], ["bIdx", "skinIndex"], ["bWgt", "skinWeight"], ["aReg", "color"]]) geo.setAttribute(a, q.attributes[b]);
      const A = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4).setUsage(THREE.DynamicDrawUsage), I = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4).setUsage(THREE.DynamicDrawUsage); geo.setAttribute("aAnim", A); geo.setAttribute("aInfo", I);
      const o = new THREE.InstancedMesh(geo, mat, CAP); o.frustumCulled = false; o.castShadow = o.receiveShadow = !k; o.customDepthMaterial = dep; o.count = 0; group.add(o); return { o, A, I };
    });
    return { clips: B.clips, inst, old: i === 2 || i === 6, n: 0 };
  });

  /* ---------- places ---------- */
  const seats = [], hold = [];
  for (let c = 0; c < CARS; c++) {
    for (const s of [-1, 1]) for (const [m, n] of [[-8.85, 3], [-4.9, 7], [0, 7], [4.9, 7], [8.85, 3]]) for (let k = 0; k < n; k++) seats.push({ c, x: s * 1.08, z: carZ(c) - m + (k - (n - 1) / 2) * .46, yaw: -s * Math.PI / 2 });
    for (const m of [-4.9, 0, 4.9]) {      // one side of the aisle per bench, away from the crates, so there is always a way through
      const z0 = carZ(c) - m, near = crates.filter((q) => Math.abs(q.z - z0) < 2.4), s = near.length ? Math.sign(near[0].x) : (c + (m > 0)) % 2 ? 1 : -1;
      for (const h of straps.filter((h) => h.x * s > 0 && Math.abs(h.z - z0) < 1.5 && !crates.some((q) => Math.abs(q.z - h.z) < .75))) if (!hold.some((q) => q.s === s && Math.abs(q.z - h.z) < .7)) hold.push({ c, s, x: s * .35, z: h.z, yaw: s * Math.PI / 2, who: null });
    }
  }

  /* ---------- people ---------- */
  let list = [], bag = [], time = 0, shotT = -99;
  const packHex = (h) => h;
  function person(role, at, clip) {
    if (!bag.length) bag = KIND.map((_, i) => i).sort(() => Math.random() - .5); let k = bag.pop(); if (KIND[k].n >= CAP - 2) k = KIND.reduce((b, q, i) => (q.n < KIND[b].n ? i : b), 0); KIND[k].n++;
    const p = { k, role, x: at.x, z: at.z, yaw: at.yaw, home: at, plat: false, clip, t: rnd(0, 5), rate: rnd(.88, 1.1), from: 0, fade: 0, fear: 0, nerve: rnd(.05, .7), sc: rnd(.97, 1.03), path: null, side: 0, top: packHex(pick(TOPS)), bot: packHex(pick(BOTS)), hair: packHex(KIND[k].old ? pick(GREY) : pick(HAIR)), base: clip }; list.push(p); return p;
  }
  const rowOf = (p) => { const C = KIND[p.k].clips[p.clip], f = (p.t / C.d % 1) * C.n, a = Math.floor(f); return [C.r + a % C.n, C.r + (a + 1) % C.n, f - a]; };
  const play = (p, clip) => { if (p.clip === clip) return; const r = rowOf(p); p.from = r[2] < .5 ? r[0] : r[1]; p.fade = 1; p.clip = clip; p.t = clip === "Go" || clip === "Flee" ? rnd(0, 1) : rnd(0, 3); };
  const drop = (p) => { KIND[p.k].n--; if (p.home?.who === p) p.home.who = null; p.gone = true; };
  /** platform places are in the station's own coordinates: x away from the track, z along it */
  const toWorld = (p, o) => { if (!p.plat) { o.x = p.x; o.z = p.z; o.yaw = p.yaw; return o; } const s = stn.side; o.x = s * p.x; o.z = stn.mid + stn.off + s * p.z; o.yaw = p.yaw + (s > 0 ? 0 : Math.PI); return o; };
  const swap = (p) => { const s = stn.side, z = stn.mid + stn.off; if (p.plat) { p.x *= s; p.z = z + s * p.z; } else { p.x *= s; p.z = s * (p.z - z); } if (s < 0) p.yaw += Math.PI; p.plat = !p.plat; };
  const walk = (p, path, fast, done) => { p.path = path; p.fast = fast; p.done = done; play(p, fast ? "Flee" : "Go"); };

  function reset() {
    for (const h of hold) h.who = null; for (const k of KIND) k.n = 0; list = []; bag = []; shotT = -99;
    for (const s of seats) if (Math.random() < TUNE.seats) person("seat", s, Math.random() < .2 ? "Doze" : "Sit");
    for (let c = 0; c < CARS; c++) for (const h of hold.filter((q) => q.c === c).sort(() => Math.random() - .5).slice(0, TUNE.straps)) h.who = person("strap", h, "Strap");
  }

  /* ---------- the station ---------- */
  const clearOf = (x, z) => !list.some((q) => q.plat && Math.hypot((q.spot?.x ?? q.x) - x, (q.spot?.z ?? q.z) - z) < .62) && !(x > 3.6 && x < 4.9 && Math.abs((z + 28) % 8 - (z < -28 ? -8 : 0)) < .7);
  const local = (z) => stn.side * (z - stn.mid);
  /** people on the platform when the train comes in; `taken` = doors where villains wait */
  function arrive(taken, last) {
    for (const p of list) if (p.plat) drop(p); list = list.filter((p) => !p.gone); const T = taken.map(local);
    for (const z of [-20, -4, 12, 26]) for (const k of [-.6, 0, .6]) if (Math.random() < .5) { const p = person("bench", { x: 5.72, z: z + k, yaw: -Math.PI / 2 }, Math.random() < .25 ? "Doze" : "Sit"); p.plat = true; }
    if (last) return;
    for (let i = 0, n = 0; i < 300 && n < TUNE.platform; i++) {
      const d = pick(stn.dz), far = Math.random() < .3, x = far ? rnd(3.0, 5.4) : rnd(2.5, 2.95), z = far ? rnd(-30, 30) : d + pick([-1, 1]) * rnd(.72, 1.05); if (Math.abs(z) > 31 || !clearOf(x, z) || T.some((t) => Math.abs(t - z) < 1.5 && x < 3.6)) continue;
      const p = person("wait", { x, z, yaw: -Math.PI / 2 + rnd(-.25, .25) }, "Wait"); p.plat = true; p.door = d; p.far = far; n++;
    }
  }
  /** a quiet place on the platform to end up in, away from the player */
  function spot(z) { for (let i = 0; i < 40; i++) { const x = rnd(3.0, 5.5), q = M.clamp(z + pick([-1, 1]) * rnd(4, 15), -31, 31); if (clearOf(x, q) && Math.abs(q) > 3) return { x, z: q }; } return { x: 5.3, z: M.clamp(z, -31, 31) }; }
  function getOff(p, fast) {
    const lz = local(p.z), free = stn.dz.filter((d) => !danger.some((t) => Math.abs(t - d) < 1)), d = free.reduce((a, b) => (Math.abs(b - lz) < Math.abs(a - lz) ? b : a), 1e3); if (Math.abs(d - lz) > (fast ? 5.5 : 9)) return false;
    if (p.home.who === p) p.home.who = null; const s = stn.side, wz = stn.mid + s * d, to = spot(d); p.role = "off"; p.spot = to;
    walk(p, [[p.role === "seat" ? p.x * .3 : p.x * .5, p.z], [0, wz], [s * 1.2, wz], [s * 2.6, wz], "swap", [2.75, d], [2.85, d + (to.z - d) * .25], [to.x, to.z]], fast, () => { p.home = { x: p.x, z: p.z, yaw: -Math.PI / 2 + rnd(-.6, .6) }; p.base = "Wait"; play(p, "Wait"); }); return true;
  }
  let danger = [], opened = false;
  function open(taken, last) {
    danger = taken.map(local); let k = 0;
    if (last) { for (const p of list) if (!p.plat && Math.random() < (p.role === "strap" ? .8 : .3)) p.leave = rnd(.8, 9); return; }
    for (const p of list) if (p.role === "strap" && Math.random() < .25) p.leave = rnd(.4, 3);       // some get off here anyway
    for (const p of list) if (p.role === "wait" && !p.far && k++ < 18) p.enter = rnd(2.2, 5.2);
  }
  /** a waiting person takes a free strap close to their door */
  function board(p) {
    const s = stn.side, wz = stn.mid + s * p.door, h = hold.filter((q) => !q.who && Math.abs(q.z - wz) < 5).sort((a, b) => Math.abs(a.z - wz) - Math.abs(b.z - wz))[0]; if (!h || danger.some((t) => Math.abs(t - p.door) < 1)) return; h.who = p; p.role = "strap"; p.base = "Strap";
    walk(p, [[2.4, p.door], [1.9, p.door], "swap", [s * .9, wz], [h.x * .3, wz + (h.z - wz) * .25], [h.x, h.z]], false, () => { p.home = h; p.plat = false; play(p, "Strap"); });
  }

  const W = {}, m4x = new THREE.Matrix4(), q4 = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), pos = new THREE.Vector3(), one = new THREE.Vector3();
  const turn = (p, a, dt, k = 9) => { const d = ((a - p.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; p.yaw += d * (1 - Math.exp(-k * dt)); };
  function think(p, dt, foes) {
    toWorld(p, W); let scared = time - shotT < .3 && Math.hypot(W.x - player.pos.x, W.z - player.pos.z) < TUNE.shot; if (!scared) for (const e of foes) if (Math.abs(e.pos.z - W.z) < TUNE.fear && Math.abs(e.pos.x - W.x) < 9) { scared = true; break; }
    const was = p.fear > 0; if (scared) p.fear = Math.max(p.fear, 3.5 + p.nerve * 3); else p.fear -= dt; if (scared && !was) p.wake = p.nerve;
    if (p.wake > 0) { p.wake -= dt; if (p.wake > 0) return; }
    const afraid = p.fear > 0;
    if (p.leave > 0 && (p.leave -= dt) <= 0 && doorsOpen() && !p.path && p.role !== "off") { if (getOff(p, afraid)) return; }
    if (p.enter > 0 && (p.enter -= dt) <= 0 && doorsOpen() && !afraid && !p.path) board(p);
    if (p.path) {
      if (afraid && !p.fast) { p.fast = true; play(p, "Flee"); } const w = p.path[0];
      if (w === "swap") { swap(p); p.path.shift(); return; }
      if (!p.plat && Math.abs(p.x) > 1.25 && !doorsOpen() && stn.open < .5) { p.x = Math.sign(p.x) * 1.0; p.path = null; p.done(); return; }
      const dx = w[0] - p.x, dz = w[1] - p.z, d = Math.hypot(dx, dz), v = (p.fast ? TUNE.run : TUNE.walk) * dt; if (d <= v + .02) { p.path.shift(); if (!p.path.length) { p.path = null; p.done(); } return; } p.x += dx / d * v; p.z += dz / d * v; turn(p, Math.atan2(dx, dz), dt); return;
    }
    if (p.role === "seat" || p.role === "bench") { play(p, afraid ? "SitDuck" : p.base); return; }
    if (afraid) {
      if (!p.tried) { p.tried = true; if (p.role === "strap" && doorsOpen() && Math.random() < TUNE.flee && getOff(p, true)) return; if (p.role === "wait" && Math.random() < .7) { const to = spot(p.z); p.spot = to; walk(p, [[M.clamp(p.x + .3, 2.8, 3.4), p.z + Math.sign(to.z - p.z) * .8], [to.x, to.z]], true, () => { p.home = { x: p.x, z: p.z, yaw: p.yaw }; play(p, "Duck"); }); p.enter = 0; return; } }
      play(p, "Duck");
    } else { p.tried = false; play(p, p.base); }
    if (p.role === "strap") {      // against the seats while there is trouble or while somebody squeezes past
      const h = p.home, close = Math.abs(player.pos.z - p.z) < .6 && !player.out, tx = h.s * (afraid ? .60 : close ? .54 : .35); p.x += (tx - p.x) * (1 - Math.exp(-6 * dt)); p.z += (h.z - p.z) * (1 - Math.exp(-4 * dt));
    }
    turn(p, p.home.yaw, dt, 6);
  }

  function draw() {
    for (const k of KIND) for (const i of k.inst) i.o.count = 0; const vis = stn.group.visible;
    for (const p of list) {
      if (p.plat && !vis) continue; toWorld(p, W); const d = Math.hypot(W.x - player.pos.x, W.z - player.pos.z), I = KIND[p.k].inst[d < TUNE.near ? 0 : 1], n = I.o.count; if (n >= CAP) continue; I.o.count++;
      I.o.setMatrixAt(n, m4x.compose(pos.set(W.x, 0, W.z), q4.setFromAxisAngle(up, W.yaw), one.setScalar(p.sc))); const r = rowOf(p), e = p.fade; I.A.setXYZW(n, r[0], r[1], r[2], e * e * (3 - 2 * e)); I.I.setXYZW(n, p.from, p.top, p.bot, p.hair);
    }
    for (const k of KIND) for (const i of k.inst) { i.o.visible = i.o.count > 0; i.o.instanceMatrix.needsUpdate = i.A.needsUpdate = i.I.needsUpdate = true; }
  }
  let drawT = 0;
  function update(dt) {
    time += dt; const foes = enemies.filter((e) => !e.dead && e.state !== "wait"); let gone = false;
    for (const p of list) { p.t += dt * p.rate; if (p.fade > 0) p.fade = Math.max(0, p.fade - dt / FADE); think(p, dt, foes); if (p.plat && !stn.group.visible) { drop(p); gone = true; } } if (gone) list = list.filter((p) => !p.gone);
    if ((drawT -= dt) <= 0) { drawT = .012; draw(); }      // physics runs in small substeps
  }
  /** the player squeezes past people standing in the aisle instead of walking through them */
  function push(pos, dt) { for (const p of list) if (p.role === "strap" && !p.path && !p.plat) { const dz = Math.abs(pos.z - p.z), dx = pos.x - p.x; if (dz < .42 && Math.abs(dx) < .44) pos.x -= Math.sign(p.home.s) * Math.min(.44 - Math.abs(dx), 1.6 * dt); } }
  reset(); draw();
  return { mats, group, update, reset, arrive, open, push, shot() { shotT = time; }, get list() { return list; }, hold, seats };
}
