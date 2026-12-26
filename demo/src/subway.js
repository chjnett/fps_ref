// Level: last train on a fictional Seoul line. Three connected cars, waves of subway villains, two bosses.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";
import carGlb from "../car.glb"; import lmWebp from "../lightmap.webp";
import gunmanGlb from "../gunman.glb"; import rusherGlb from "../rusher.glb"; import bossGlb from "../boss.glb"; import teacherGlb from "../teacher.glb";
import { loops } from "./audio.js";
import { carMaterials, posterAtlas, POSTERS, lcd, tunnelTexture, boxTexture, noteTextures } from "./subway_tex.js";
import { splitDoors, buildStation, HALF, V0, BRAKE, FAR } from "./station.js";
import { buildStreet, boxT, FLOOR, HALL, STAIRS } from "./street.js";
import { buildTown } from "./town.js";
import { buildNav, OX } from "./nav.js";
import { LM_SCALE } from "./lightmap.js";
import { buildCrowd } from "./crowd.js";

const EYE = 1.62, V3 = THREE.Vector3, M = THREE.MathUtils, rnd = (a, b) => a + Math.random() * (b - a), pick = (a) => a[Math.random() * a.length | 0];
const L = 19.6, PITCH = 20.5, CARS = 3, DOORS = [-7.35, -2.45, 2.45, 7.35];
const carZ = (i) => -i * PITCH, carOf = (z) => M.clamp(Math.round(-z / PITCH), 0, CARS - 1);

/* ---------- tuning ---------- */
const TYPE = {
  gunman: { hp: 75, run: 3.75, dmg: 7 },
  rusher: { hp: 60, run: 4.1, dmg: 16 },
  teacher: { hp: 460, run: 4.0, walk: 1.14, dmg: 14, note: 10, bar: "단소 수행평가 선생님" },
  boss: { hp: 720, walk: 1.0, dmg: 19, bar: "고성방가 회장님" },
};
const AIM = [0, 1, .5, .62, .9, .6];                             // gunman accuracy per stage
const PART = { head: 100, chest: 34, pelvis: 30, limb: 18 };
// One stage per stop, easiest villain first. groups = who boards, and how many seconds after the doors open.
const STAGES = [
  { name: "새치기 돌격병", stop: ["달맞이", "Dalmaji"], groups: [[.5, ["rusher"]], [5, ["rusher", "rusher"]]], say: "우산을 휘두르며 달려듭니다. 붙기 전에 쏘세요." },
  { name: "막차 조직원", stop: ["은행나루", "Eunhaengnaru"], groups: [[.5, ["gunman"]], [5, ["gunman", "gunman"]]], say: "칸막이 뒤에서 총을 쏩니다. 몸을 숙이면(C) 엄폐할 수 있습니다." },
  { name: "빌런 연합", stop: ["먹자골목", "Meokja-golmok"], groups: [[.5, ["rusher", "gunman"]], [6, ["rusher", "gunman"]]], say: "돌격병과 조직원이 함께 탑니다. 달려드는 쪽부터 처리하세요." },
  { name: "단소 수행평가 선생님", stop: ["국악원앞", "Gugagwon-ap"], groups: [[.8, ["teacher"]]], say: "“지금부터 수행평가를 시작합니다.” 음표는 쏘고, “착석!”에는 숙이세요(C)." },
  { name: "고성방가 회장님", stop: ["노래방거리", "Noraebang-geori"], groups: [[.8, ["boss"]], [2.5, ["gunman"]]], say: "음파가 올 때 몸을 숙이세요(C)." },
];
const STOPS = [...STAGES.map((s) => s.stop), ["한빛", "Hanbit"]];
const NEAR = [["달맞이공원 · 전망대", "Dalmaji Park"], ["은행나루터 · 강변길", "Riverside Walk"], ["전통시장 · 먹자골목", "Food Alley"], ["국악원 · 단소거리", "Gugak Center"], ["노래방거리 · 코인상가", "Karaoke Street"], ["국악원 · 노래방거리", "Gugagwon · Noraebang-geori"]];
const DWELL = 9;                                                // seconds the doors stay open at least, so there is time to get off

export async function buildLevel(G) {
  const { world, renderer, cam, player, st, sfx, damage, $ } = G;
  const parse = (bin) => new Promise((ok, no) => new GLTFLoader().parse(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength), "", ok, no));
  const [car, gunmanG, rusherG, bossG, teacherG] = await Promise.all([carGlb, gunmanGlb, rusherGlb, bossGlb, teacherGlb].map(parse));
  const SRC = { gunman: gunmanG, rusher: rusherG, boss: bossG, teacher: teacherG };
  const lm = new THREE.Texture(await createImageBitmap(new Blob([lmWebp], { type: "image/webp" })));
  lm.flipY = false; lm.colorSpace = THREE.SRGBColorSpace; lm.channel = 1; lm.needsUpdate = true;
  world.background = new THREE.Color(0x050607); renderer.toneMappingExposure = 1;

  /* ---------- cars ---------- */
  const mats = carMaterials(lm, LM_SCALE), meshes = [], root = new THREE.Group(); world.add(root);
  const screens = lcd(); mats.screen.map = screens.tex; mats.ad.map = posterAtlas();
  const strapSrc = []; let carSrc;
  car.scene.traverse((o) => { if (o.name === "Car") carSrc = o; if (o.isMesh && (o.name.startsWith("Strap") || o.parent?.name === "Strap")) strapSrc.push(o); });
  carSrc.traverse((o) => {
    if (!o.isMesh) return; const k = o.material.name; o.material = mats[k] || mats.wall; o.receiveShadow = !["light", "screen", "glass"].includes(k); o.userData.mat = k;
    if (k === "ad") {                                             // every poster quad = two consecutive triangles; give each its own atlas cell
      const u = o.geometry.attributes.uv, ix = o.geometry.index.array;
      for (let t = 0, n = 0; t < ix.length; t += 6, n++) for (const v of new Set(ix.slice(t, t + 6))) u.setX(v, (M.clamp(u.getX(v), .003, .997) + (n * 3 + (n >> 2)) % POSTERS) / POSTERS);
    }
  });
  carSrc.removeFromParent(); const leaves = splitDoors(carSrc, DOORS);
  for (let i = 0; i < CARS; i++) { const c = carSrc.clone(); c.position.set(0, 0, carZ(i)); root.add(c); c.updateMatrixWorld(true); c.traverse((o) => o.isMesh && meshes.push(o)); }
  for (const [z, s] of [[L / 2 + .3, 1], [carZ(CARS - 1) - L / 2 - .3, -1]]) {      // both ends of the train are closed
    const m = new THREE.Mesh(new THREE.BoxGeometry(1.5, 2.2, .06), mats.steelplain); m.position.set(0, 1.1, z); m.userData.mat = "steel"; root.add(m); m.updateMatrixWorld(); meshes.push(m);
    const w = new THREE.Mesh(new THREE.BoxGeometry(.5, .8, .07), mats.glass); w.position.set(0, 1.45, z - s * .005); root.add(w);
  }
  const straps = [];                                              // one instanced mesh; every handle swings with the train
  for (let c = 0; c < CARS; c++) for (const s of [-1, 1]) for (let y = -8.9; y <= 8.9; y += .36) if (!DOORS.some((d) => Math.abs(d - y) < .55)) straps.push({ x: s * .62, z: carZ(c) - y, ph: rnd(0, 6), a: rnd(.8, 1.2) });
  const strapI = strapSrc.map((m) => { const im = new THREE.InstancedMesh(m.geometry, m.material.name === "tactile" ? mats.handle : mats.belt, straps.length); im.frustumCulled = false; root.add(im); return im; });

  // one wall per side; the two textures scroll in opposite directions because the planes face each other
  renderer.localClippingEnabled = true;
  let tunnels0; const tunnels = [1, -1].map((side) => { const map = side > 0 ? tunnelTexture() : tunnels0.clone(); if (side > 0) tunnels0 = map; const m = new THREE.Mesh(new THREE.PlaneGeometry(110, 4), new THREE.MeshBasicMaterial({ map })); m.position.set(side * 2.5, 1.3, -20); m.rotation.y = -side * Math.PI / 2; root.add(m); return { m, side, map }; });
  const stn = buildStation({ root, leaves, carZ, CARS, DOORS, meshes, tunnels });
  /* ---------- outside: ticket hall, gates and street hang on the platform, so they turn and glide in with it ---------- */
  const S0 = await buildStreet(G, buildTown), nav = buildNav(S0, stn.dz, HALF); S0.group.rotation.y = -Math.PI / 2; S0.group.position.set(OX, -FLOOR, 0); stn.group.add(S0.group); S0.city.visible = false;
  world.fog = new THREE.FogExp2(new THREE.Color(0x1d1a1c), 0);   // density 0 in the train; always present so shaders never recompile
  const plan = (p, o = {}) => { o.x = stn.side * (p.z - stn.mid - stn.off); o.y = stn.side * p.x - OX; o.z = p.y + FLOOR; return o; };
  const ground = (q) => S0.height(q.x, q.y, q.z) - FLOOR, isOut = (p) => Math.abs(p.x) > 1.4, atStop = () => stn.group.visible && stn.off > -.02 && stn.off < .02;
  const planDir = (d) => [stn.side * d.z, stn.side * d.x, d.y], doorsOpen = () => atStop() && stn.open > .8 && (trip.phase === "open" || trip.phase === "close"), byDoor = (z) => stn.dz.some((d) => Math.abs(z - stn.mid - stn.side * d) < .5);
  player.out = false;

  /* ---------- cover: market goods left in the aisle ---------- */
  const crates = [], solids = [], boxM = new THREE.MeshStandardMaterial({ map: boxTexture(), roughness: .9 }), blobM = new THREE.MeshBasicMaterial({ map: G.softTex, color: 0x000000, transparent: true, opacity: .55, depthWrite: false });
  const box = (x, y, z, w, h, d, r) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), boxM); m.position.set(x, y + h / 2, z); m.rotation.y = r; m.castShadow = m.receiveShadow = true; m.userData.mat = "box"; root.add(m); m.updateMatrixWorld(); meshes.push(m); };
  for (const [x, z, tall] of [[.45, 4.2, 0], [-.45, -5, 1], [.46, carZ(1) + 5.1, 1], [-.46, carZ(1) - .2, 0], [.45, carZ(1) - 5.4, 1], [-.46, carZ(2) + 4.8, 1], [.46, carZ(2) - .3, 0]]) {
    box(x, 0, z, .52, .40, .42, rnd(-.06, .06)); box(x + rnd(-.03, .03), .40, z, .50, .38, .40, rnd(-.12, .12)); if (tall) box(x, .78, z + .02, .4, .26, .34, rnd(-.3, .3));
    crates.push({ x0: x - .26, x1: x + .26, z0: z - .21, z1: z + .21, h: tall ? 1.04 : .78, x, z });
    const s = new THREE.Mesh(new THREE.PlaneGeometry(.9, .75), blobM); s.rotation.x = -Math.PI / 2; s.position.set(x, .007, z); root.add(s);
  }
  // simple boxes that stop enemy sight and bullets: seat-end screens, crates, gangway walls
  for (let c = 0; c < CARS; c++) for (const d of DOORS) for (const e of [-1, 1]) for (const s of [-1, 1]) solids.push({ x0: s > 0 ? .84 : -1.36, x1: s > 0 ? 1.36 : -.84, y1: 1.29, z0: carZ(c) - d - e * .67 - .02, z1: carZ(c) - d - e * .67 + .02 });
  for (const c of crates) solids.push({ x0: c.x0, x1: c.x1, y1: c.h, z0: c.z0, z1: c.z1 });
  for (let c = 0; c < CARS - 1; c++) for (const s of [-1, 1]) solids.push({ x0: s > 0 ? .62 : -1.4, x1: s > 0 ? 1.4 : -.62, y1: 2.2, z0: carZ(c) - L / 2 - .9, z1: carZ(c) - L / 2 });
  const blocked = (a, b) => inTrainBlocked(a, b) || ((isOut(a) || isOut(b)) && stn.group.visible && nav.hitT(Object.values(plan(a)), planDir(b.clone().sub(a)), 1) < 1);
  const inTrainBlocked = (a, b) => solids.some((q) => {
    let t0 = 0, t1 = 1; for (const [p, d, lo, hi] of [[a.x, b.x - a.x, q.x0, q.x1], [a.y, b.y - a.y, 0, q.y1], [a.z, b.z - a.z, q.z0, q.z1]]) { if (Math.abs(d) < 1e-6) { if (p < lo || p > hi) return false; continue; } let u = (lo - p) / d, v = (hi - p) / d; if (u > v) [u, v] = [v, u]; t0 = Math.max(t0, u); t1 = Math.min(t1, v); if (t0 > t1) return false; }
    return true;
  });

  /* ---------- lights ---------- */
  const sun = new THREE.DirectionalLight(0xfff6ea, .9); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 5; sun.shadow.bias = -.0006; sun.shadow.normalBias = .02;
  Object.assign(sun.shadow.camera, { left: -2, right: 2, top: 9, bottom: -9, near: .5, far: 6 }); sun.shadow.camera.up.set(0, 0, -1); world.add(sun, sun.target);
  const eFlash = new THREE.PointLight(0xffa64d, 0, 7, 1.7); world.add(eFlash); let eFlashT = 0;
  const env = new THREE.PMREMGenerator(renderer).fromScene(world, .02, .05, 60, { size: 256, position: new V3(0, 1.35, -2.4) }).texture;   // the train reflects itself

  /* ---------- characters ---------- */
  const people = [];                                              // people get extra bounce light: the baked light only reaches the car itself
  const tint = (g, map) => g.scene.traverse((o) => { if (!o.isMesh) return; people.push(o.material); o.material.envMap = env; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const m = o.material, k = m.name.split("_")[1]; if (Array.isArray(map[k])) m.color.setRGB(...map[k]); else if (map[k]) m.color.set(map[k]); if (k === "Hair" || k === "Brows") { m.transparent = false; m.alphaTest = k === "Hair" ? .42 : .25; m.side = THREE.DoubleSide; m.depthWrite = true; } if (m.map) m.map.anisotropy = 4; });
  tint(gunmanG, { Hair: 0x4a4440, Shoes: 0x2a1c18, Suit: [2.6, 2.7, 3.1] }); tint(rusherG, { Hair: 0x555555, Suit: [1.35, 1.4, 1.25] }); tint(bossG, { Hair: 0x6b6660, Suit: [1.9, 1.25, 1.15] }); tint(teacherG, { Hair: 0x6a5a58, Shoes: 0x2a1c18, Suit: [5.2, 1.7, 2.1] });
  const pistolSrc = G.pistol.clone(true); pistolSrc.traverse((o) => { o.visible = o.name !== "Shell"; if (o.isMesh) o.castShadow = false; }); pistolSrc.scale.setScalar(.01);
  const S = (color, roughness, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness }), dark = S(0x101114, .75), chrome = S(0xb9bcc0, .25, 1), wood = S(0x4a2413, .45), bamboo = S(0xb98a45, .42), bambooD = S(0x6d4a1e, .5);
  function weapon(kind) {
    const g = new THREE.Group(), cyl = (r0, r1, h, y, m) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, 14), m); c.position.y = y; c.castShadow = true; g.add(c); return c; };
    if (kind === "gunman") { const p = pistolSrc.clone(true); p.rotation.y = Math.PI; p.position.set(0, .062, .030); g.add(p); }
    if (kind === "rusher") { cyl(.011, .011, .20, 0, wood); const hk = new THREE.Mesh(new THREE.TorusGeometry(.035, .011, 8, 14, Math.PI), wood); hk.position.set(0, -.10, .035); hk.rotation.set(Math.PI, Math.PI / 2, 0); g.add(hk); cyl(.017, .032, .52, .38, dark); cyl(.034, .026, .05, .13, dark); cyl(.004, .008, .10, .69, chrome); }      // long black umbrella
    if (kind === "teacher") { cyl(.0115, .0125, .44, .13, bamboo); for (const y of [-.07, .05, .17, .29]) cyl(.0135, .0135, .008, y, bambooD); for (const y of [-.01, .045, .10, .155]) { const h = new THREE.Mesh(new THREE.CircleGeometry(.0042, 12), dark); h.position.set(0, y, .0125); g.add(h); } }     // danso, a little oversized so it reads on screen
    if (kind === "boss") { cyl(.017, .013, .15, 0, dark); const h = new THREE.Mesh(new THREE.SphereGeometry(.029, 16, 12), chrome); h.position.y = .095; g.add(h); }
    return g;
  }
  function ampCart() {
    const g = new THREE.Group(), b = (w, h, d, x, y, z, m) => { const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); q.position.set(x, y, z); q.castShadow = true; g.add(q); return q; };
    b(.42, .66, .34, 0, .47, 0, dark); b(.38, .03, .36, 0, .12, 0, chrome); b(.32, .02, .02, 0, 1.32, -.18, chrome);
    for (const s of [-1, 1]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, .04, 18).rotateZ(Math.PI / 2), dark); w.position.set(s * .21, .07, -.12); g.add(w); b(.02, .55, .02, s * .15, 1.05, -.18, chrome); }
    g.cones = [[.36, .15], [.63, .10]].map(([y, r]) => { const c = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 10, 0, 6.3, 0, 1), S(0x24262a, .5)); c.rotation.x = Math.PI / 2; c.scale.y = -.4; c.position.set(0, y, .17); g.add(c); const t = new THREE.Mesh(new THREE.TorusGeometry(r * .92, .012, 8, 28), chrome); t.position.set(0, y, .172); g.add(t); return c; });
    g.led = new THREE.Mesh(new THREE.BoxGeometry(.3, .025, .01), new THREE.MeshBasicMaterial({ color: 0xff3a6a })); g.led.position.set(0, .765, .172); g.add(g.led); return g;
  }

  const enemies = [], pickups = [], rings = [], notes = [], tA = new V3(), tB = new V3(), tC = new V3();
  let heads = 0, kills = 0, started = false, over = false, clock = 0, power = 1, powerT = 0, speed = 1, trainX = 0, flick = 0, sub = 0, warnT = 0, grade = 100, dryT = 0, tense = 0, stage = 1, stageT = 0;
  const trip = { phase: "cruise", t: 0, i: 0, wait: 4, sent: 0 };        // i = index of the next (or current) stop
  const rattle = { z: 0, k: 0 };                                  // straps near a struck pole shiver

  class Enemy {
    constructor(kind, z, x) {
      this.kind = kind; this.cfg = TYPE[kind]; this.hp = this.max = this.cfg.hp; const s = SRC[kind];
      this.obj = SkeletonUtils.clone(s.scene); this.scale = this.cfg.bar ? 1.03 : rnd(.97, 1.03); this.obj.scale.setScalar(this.scale); this.obj.position.set(x, 0, z); world.add(this.obj);
      this.mixer = new THREE.AnimationMixer(this.obj); this.acts = {}; for (const c of s.animations) this.acts[c.name] = this.mixer.clipAction(c);
      this.b = {}; this.obj.traverse((o) => { if (o.isBone || o.name === "weapon") this.b[o.name] = o; }); this.b.weapon.add(weapon(kind));
      this.state = "come"; this.t = 0; this.cool = rnd(.5, 1); this.burst = 0; this.lane = rnd(-.32, .32); this.yaw = 0; this.dead = false; this.cover = null; this.flinch = 0; this.phase = 0; this.parry = 0; this.shot = 0; this.out = false; this.slide = new V3(); this.rt = 0; this.seen = 0; this.lt = 0;
      if (kind === "boss") { this.amp = ampCart(); this.amp.position.set(x + .5, 0, z - .5); world.add(this.amp); this.cool = 2.2; }
      if (kind === "teacher") this.threat = true;
      this.play(kind === "boss" || kind === "teacher" ? "Walk" : "Run"); this.mixer.update(rnd(0, .5));
    }
    play(n, fade = .16, once = false, rate = 1) {
      const a = this.acts[n]; if (!a) return; if (this.cur === a && !once) { a.timeScale = rate; return; }
      a.reset(); a.timeScale = rate; a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat); a.clampWhenFinished = true; a.setEffectiveWeight(1); a.play(); if (this.cur && this.cur !== a) this.cur.crossFadeTo(a, fade, false); this.cur = a;
    }
    get pos() { return this.obj.position; }
    go(state) { this.state = state; this.t = 0; this.did = 0; }
    /** stand on the platform in front of a train door; moves with the station until it stops */
    queue(side, door, k) { this.side = side; this.out = true; this.door = door; this.wz = door + (k % 2 ? .45 : -.45) * (k > 0 ? 1 : 0); this.pos.set(side * (2.45 + .55 * (k >> 1)), 0, this.wz + stn.off); this.yaw = -side * Math.PI / 2; this.obj.rotation.y = this.yaw; this.go("wait"); this.play("Idle", .01); if (this.amp) this.amp.position.set(side * 2.9, 0, this.pos.z - .5); return this; }
    waiting() { this.pos.z = this.wz + stn.off; if (this.amp) this.amp.position.z = this.pos.z - .5; }
    board(dt, dist, toP) {
      const p = this.pos, C = this.cfg, v = C.run && !C.bar ? C.run * .8 : (C.walk || 1) * 1.15, out = Math.abs(p.x) > 1.55, tz = this.door + this.lane * .5, dz = tz - p.z; this.play(C.run && !C.bar ? "Run" : "Walk");
      let vx = -this.side, vz = 0; if (out && Math.abs(dz) > .38) { vx = 0; vz = Math.sign(dz); } else vz = M.clamp(dz * 2, -.6, .6); const q = Math.hypot(vx, vz); p.x += vx / q * v * dt; p.z += vz / q * v * dt; this.face(Math.atan2(vx, vz), dt, 9);
      if (this.amp) { loops.amp(!st.slow, dist); this.tow(dt); } if (p.x * this.side < .55) { this.out = false; p.y = 0; this.go("come"); this.cover = null; if (this.amp) this.cool = 2.2; }
    }
    /** walk out through a train door */
    leave(dt) {
      const p = this.pos, s = stn.side, dz = this.door - p.z, v = (this.cfg.run || this.cfg.walk * 1.15) * .85; if (!doorsOpen()) return this.go("come"); this.play(this.cfg.run ? "Run" : "Walk");
      const narrow = p.x * s > .5, vx = Math.abs(dz) > .36 && !narrow ? 0 : s, vz = M.clamp(dz * 3, -1, 1), q = Math.hypot(vx, vz) || 1; p.x += vx / q * v * dt; p.z += vz / q * v * dt; if (narrow) p.z = M.clamp(p.z, this.door - .34, this.door + .34); this.face(Math.atan2(vx, vz), dt, 9); if (this.amp) this.tow(dt); if (p.x * s > 2.1) { this.out = true; this.go("come"); }
    }
    /** one step toward the player through doors, gates and stairs */
    chase(v0, dt) {
      const p = this.pos, s = stn.side;
      if (!this.out) { const z = stn.mid + s * nav.nodes[nav.leaveBy(s * (p.z - stn.mid))].x; if (Math.abs(p.z - z) < .4 || this.walkTo(0, z, v0, dt)) { this.door = z; this.side = s; this.go("leave"); } return; }
      const a = plan(p, this.a ||= {}); if ((this.rt -= dt) <= 0 || !this.wp) { this.rt = rnd(.18, .3); this.wp = nav.step(a); } const w = this.wp; if (!w) return;
      if (w.door !== undefined) { this.side = s; this.door = stn.mid + s * w.x; this.wp = null; this.go("board"); return; }
      const dx = w.x - a.x, dy = w.y - a.y, d = Math.hypot(dx, dy) || 1; if (d < .25) this.rt = 0; const u = { x: a.x + dx / d * v0 * dt, y: a.y + dy / d * v0 * dt };
      for (const e of enemies) if (e !== this && !e.dead && e.out) { const b = plan(e.pos, tP), ex = u.x - b.x, ey = u.y - b.y, q = Math.hypot(ex, ey); if (q < .62 && q > .01) { u.x += ex / q * (.62 - q) * 6 * dt; u.y += ey / q * (.62 - q) * 6 * dt; } }
      S0.collide(u, a.z, nav.walls, .24); S0.tap(u.x, u.y, false); this.face(Math.atan2(s * dy, s * dx), dt, 9); this.place(u, a.z, dt);
    }
    place(u, feet, dt) { const s = stn.side, y = S0.height(u.x, u.y, feet) - FLOOR; this.pos.set(s * (u.y + OX), this.pos.y + (y - this.pos.y) * (1 - Math.exp(-14 * dt)), stn.mid + stn.off + s * u.x); }
    /** used as soon as the player or this villain is outside the train */
    roam(dt, dist, toP) {
      const C = this.cfg, k = this.kind, level = Math.abs(player.pos.y - EYE - this.pos.y) < 1.1; if ((this.lt -= dt) <= 0) { this.lt = .2; this.see = !blocked(this.b.head.getWorldPosition(tA), cam.position); } this.seen = this.see ? this.seen + dt : 0;
      if (["swing", "rest", "combo", "back", "blow", "stun", "shout"].includes(this.state) || (this.state === "hold" && this.seen > 0)) return this[k](dt, level ? dist : dist + 9, toP);
      if (this.state === "hold" || this.state === "bang") this.go("come"); if (player.dead) { this.play("Idle"); return; }
      if (k === "gunman") { if (this.seen > .15 && dist < 10) { this.go("hold"); this.cool = Math.max(this.cool, rnd(.35, .7)); this.burst = 0; this.stay = rnd(3, 6); return; } }
      else if (k === "rusher") { if (level && dist < 1.35) { this.go("swing"); this.play("Swing", .06, true); return; } }
      else if (k === "teacher") {
        this.threat = false; this.pole = null; this.cool -= dt; if (this.parry > 0) { this.parry -= dt; this.face(toP, dt, 12); return; } if (level && dist < 1.4) { this.go("combo"); this.play("Combo", .07, true); return; }
        if (this.state === "rush") { if (this.t > 4) { this.go("come"); this.cool = 1.2; } }      // after a tune he closes in before the next one
        else if (this.cool <= 0 && this.seen > .3 && dist < 11) { this.go("blow"); this.slip = Math.random() < .4 ? 2 + (Math.random() * 3 | 0) : -1; this.play("Blow", .2); return; }
      } else {
        const A = this.amp, beat = Math.abs(Math.sin(st.time * 17)); loops.amp(!st.slow, dist); for (const c of A.cones) c.scale.y = -.4 + beat * .12; this.tow(dt); this.cool -= dt;
        if (this.cool <= 0 && this.seen > .3 && dist < 12 && level) { this.go("shout"); this.play("Shout", .15); warn("음파! 숙이세요 [C]", 1.5); return; } if (this.seen > 0 && dist < 4.5 && level) { this.face(toP, dt, 4); this.play("Idle"); return; }
      }
      const run = C.run && (k !== "teacher" || dist > 6 || !this.see || this.state === "rush"); this.play(run ? "Run" : "Walk"); this.chase(run ? C.run : C.walk * (this.see ? 1 : 1.9), dt);
    }
    tow(dt) { const A = this.amp; if (this.out) { const b = this.obj, k = 1 - Math.exp(-4 * dt), hx = this.pos.x - Math.sin(this.yaw) * .75, hz = this.pos.z - Math.cos(this.yaw) * .75; A.position.x += (hx - A.position.x) * k; A.position.z += (hz - A.position.z) * k; A.position.y = ground(plan(tB.copy(A.position).setY(b.position.y), tP)); A.rotation.y = this.yaw; return; } A.position.y = 0; const k = 1 - Math.exp(-3 * dt); A.position.x += (Math.abs(this.pos.x) > .8 ? this.pos.x + this.side * .5 : M.clamp(this.pos.x + (this.pos.x > 0 ? -.55 : .55), -.62, .62)) * k - A.position.x * k; A.position.z += (this.pos.z - .25 - A.position.z) * k; A.rotation.y = this.yaw * .6; }
    chooseCover() {
      let best, bs = 1e9; const dir = this.pos.z < player.pos.z ? 1 : -1;
      const c = carOf(player.pos.z); for (const d of DOORS) for (const s of [-1, 1]) {
        const z = carZ(c) - d - dir * .30, gap = (player.pos.z - z) * dir; if (gap < 3.2 || gap > 12 || enemies.some((e) => e !== this && !e.dead && e.cover && Math.abs(e.cover.z - z) < .4 && e.cover.x * s > 0)) continue;
        const sc = Math.abs(gap - 6.5) + Math.abs(z - this.pos.z) * .5 + rnd(0, 2.5); if (sc < bs) { bs = sc; best = { x: s * .80, z }; }
      }
      this.cover = best || { x: this.lane, z: M.clamp(player.pos.z + (this.pos.z > player.pos.z ? 7 : -7), Zmin, Zmax) };
    }
    walkTo(x, z, v0, dt) {
      const p = this.pos, dz = z - p.z; let lane = Math.abs(dz) > .9 ? this.lane : x;
      for (const c of crates) if (Math.abs(c.z - p.z) < 1.1 && (c.z - p.z) * dz > -.25) lane = -Math.sign(c.x) * .38;
      if (Math.abs(Math.abs(p.z - carZ(carOf(p.z))) - L / 2) < 1.2) lane = M.clamp(lane, -.3, .3);
      const v = tA.set(M.clamp((lane - p.x) * 3, -1.2, 1.2), 0, Math.abs(dz) < .06 ? 0 : Math.sign(dz)); if (v.lengthSq() > 1) v.normalize(); this.face(Math.atan2(v.x, v.z), dt, 9); v.multiplyScalar(v0 * this.scale);
      for (const e of enemies) if (e !== this && !e.dead) { const dx = p.x - e.pos.x, d2 = p.z - e.pos.z, q = Math.hypot(dx, d2); if (q < .62 && q > .01) { v.x += dx / q * (.62 - q) * 6; v.z += d2 / q * (.62 - q) * 6; } }
      p.addScaledVector(v, dt); const hw = halfWidth(p.z) + .05; p.x = M.clamp(p.x, -hw, hw); return Math.abs(dz) < .12 && Math.abs(x - p.x) < .12;
    }
    face(a, dt, k = 8) { const d = ((a - this.yaw + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI; this.yaw += d * (1 - Math.exp(-k * dt)); this.obj.rotation.y = this.yaw; }
    /** true when the shot is knocked away instead of landing */
    deflects(part) { return this.kind === "teacher" && !this.dead && part !== "head" && ["come", "rush"].includes(this.state) && Math.random() < .5; }
    hit(point, dir, part) {
      if (this.dead) return false; let d = PART[part]; if (this.cfg.bar) d = part === "head" ? 62 : d * .9; if (part === "head") heads++;
      this.hp -= d; sfx.grunt(this.kind === "teacher" ? 1.7 : 1); if (this.hp <= 0) { this.die(dir); return true; }
      if (this.kind === "boss") for (const [i, f] of [[1, .66], [2, .33]]) if (this.hp / this.max < f && this.phase < i) { this.phase = i; spawn(i === 1 ? ["rusher", "rusher"] : ["rusher", "gunman"]); blackout(); say("회장님이 추종자를 불렀습니다!"); }
      if (this.kind === "teacher") {
        if (this.phase === 0 && this.hp / this.max < .5) { this.phase = 1; this.threat = true; blackout(); say("“박자가 틀렸잖아요. 처음부터 다시.”"); this.cool = 0; }
        if (this.state === "blow" && part === "head") { sfx.squeak(); say("삑사리! 연주가 끊겼습니다.", 1.6); this.play("Hit", .05, true); this.flinch = .42; this.go("come"); this.cool = 1; }
      } else if (this.kind !== "boss" && (this.state !== "swing" || part === "head")) { this.play("Hit", .05, true); this.flinch = .36; if (this.state === "swing") this.go("come"); }
      return false;
    }
    die(dir) {
      this.dead = true; kills++; this.t = 0; this.play(dir.x * Math.sin(this.yaw) + dir.z * Math.cos(this.yaw) < 0 ? "DieBack" : "DieFwd", .08, true, 1.15); this.slide = dir.clone().setY(0).multiplyScalar(.9);
      if (this.kind === "boss") return win();
      if (this.kind === "teacher") { for (const n of notes) n.gone = true; sfx.squeak(); say(`수행평가 결과: ${grade >= 90 ? "A+" : grade >= 70 ? "B" : grade >= 50 ? "C" : "재시험"} (${Math.max(0, grade)}점)`, 6); drop("ammo", this.pos); drop("drink", this.out ? tA.copy(this.pos).add(tB.set(.5, 0, .3)) : tA.copy(this.pos).setX(-this.pos.x)); return; }
      if (this.kind === "gunman") drop("ammo", this.pos); else if (Math.random() < .55 || player.hp < 45) drop("drink", this.pos);
    }
    shoot() {
      const m = this.b.weapon.getWorldPosition(new V3()), to = cam.position, d = m.distanceTo(to), u = to.clone().sub(m).normalize(); m.addScaledVector(u, .14); this.play("Shoot", .03, true); sfx.enemyShot(d); eFlash.position.copy(m); eFlashT = .05;
      const f = new THREE.Sprite(new THREE.SpriteMaterial({ map: pick(G.flashTex), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: new THREE.Color(4, 3.2, 2.4), rotation: rnd(0, 6) })); f.position.copy(m); f.scale.setScalar(.32); world.add(f); G.addSmoke({ m: f, scene: world, life: .05, t: 0, o: 1, grow: 0, v: new V3() });
      const cov = blocked(m, tC.copy(to).setY(to.y - .06)), p = M.clamp(.55 - d * .028 - player.vel.length() / 3 * .22 - player.crouch * .12, .10, .7) * AIM[stage], land = !cov && Math.random() < p;
      const end = to.clone(); if (land) end.y -= .12; else end.add(tA.set(rnd(-.5, .5), rnd(-.35, .4), 0)).addScaledVector(u, cov ? -.8 : 6); G.tracer(m, end);
      if (land) damage(this.cfg.dmg + rnd(-2, 3), this.pos); else if (!cov) sfx.whiz(); else sfx.ping(d, .3);
    }
    update(dt) {
      this.t += dt; const p = this.pos;
      if (this.dead) { if (this.t < 2) this.mixer.update(dt); p.addScaledVector(this.slide, dt); this.slide.multiplyScalar(Math.exp(-5 * dt)); if (!this.out) p.x = M.clamp(p.x, -.75, .75); if (this.t > 14 && !this.cfg.bar) { p.y -= dt * .15; if (this.t > 17) { this.obj.removeFromParent(); this.gone = true; } } return; }
      const dx = player.pos.x - p.x, dz = player.pos.z - p.z, dist = Math.hypot(dx, dz), toP = Math.atan2(dx, dz);
      if (this.flinch > 0) this.flinch -= dt; else if (this.state === "wait") this.waiting(); else if (this.state === "board") this.board(dt, dist, toP); else if (this.state === "leave") this.leave(dt); else if (this.out || (player.out && doorsOpen())) this.roam(dt, dist, toP); else this[this.kind](dt, dist, toP); this.mixer.update(dt);
    }
    gunman(dt, dist, toP) {
      if (this.state === "come") { if (!this.cover) this.chooseCover(); this.play("Run"); if (this.walkTo(this.cover.x, this.cover.z, this.cfg.run, dt) || dist < 2.6) { this.go("hold"); this.cool = rnd(.5, .95); this.burst = 0; this.stay = rnd(5, 9); } return; }
      this.face(toP, dt); this.cool -= dt; if (!this.burst && this.cool < 1.6) this.play("Aim");
      if (this.cool <= 0 && !player.dead) { if (!this.burst) this.burst = blocked(this.b.head.getWorldPosition(tA), cam.position) ? 1 : 2 + (Math.random() * 2 | 0); this.shoot(); this.burst--; this.cool = this.burst ? .26 : rnd(1, 2); }
      if ((this.t > this.stay && !this.burst) || dist > 15 || (!this.burst && this.t > 1.5 && carOf(this.pos.z) !== carOf(player.pos.z))) { this.cover = null; this.go("come"); }
    }
    rusher(dt, dist, toP) {
      if (this.state === "swing") { this.face(toP, dt, 5); if (!this.did && this.t > .40) { this.did = 1; sfx.swing(); if (dist < 1.75 && !player.dead) { sfx.thwack(); damage(this.cfg.dmg, this.pos, 2.2); } } if (this.t > .85) this.go("rest"); return; }
      if (this.state === "rest") { this.face(toP, dt); this.play("Idle"); if (this.t > .45) this.go("come"); return; }
      if (dist < 1.35) { this.go("swing"); this.play("Swing", .06, true); return; }
      this.play("Run"); this.walkTo(player.pos.x, player.pos.z, this.cfg.run, dt); if (dist < 3) this.face(toP, dt, 14);
    }
    /* plays the danso from range, then closes in for a two-hit combo; swats bullets while moving */
    teacher(dt, dist, toP) {
      this.cool -= dt; if (this.parry > 0) { this.parry -= dt; this.face(toP, dt, 12); return; }
      if (this.state === "combo") {
        this.face(toP, dt, 6); for (const [i, at] of [[0, .32], [1, .68]]) if (this.did === i && this.t > at) { this.did++; sfx.swing(); sfx.toot(i ? 4 : 2, .13); if (dist < 1.75 && !player.dead) { sfx.bamboo(); damage(this.cfg.dmg, this.pos, 1.8); grade -= 8; } }
        if (this.t > 1.05) { this.go("back"); this.cool = this.phase ? .7 : 1.5; } return;
      }
      if (this.state === "back") { this.face(toP, dt); this.play("Idle"); if (this.t > .8) this.go("come"); return; }
      if (this.state === "blow") {
        this.face(toP, dt, 5); const gap = this.phase ? .30 : .42, n = this.phase ? 7 : 5; if (this.did < n && this.t > .5 + this.did * gap) {
          if (this.did === this.slip) { this.slip = -1; sfx.squeak(); say("삑사리! “…방금 건 연습입니다.” 지금 공격하세요.", 2.4); this.go("stun"); this.play("Idle", .1); return; }
          note(this, this.did++);
        }
        if (this.t > .8 + n * gap) this.go("rush"); return;
      }
      if (this.state === "stun") { this.face(toP, dt, 3); if (this.t > 1.8) { this.go("rush"); } return; }
      if (this.state === "rush") { if (dist < 1.4) { this.go("combo"); this.play("Combo", .07, true); return; } this.play("Run"); this.walkTo(player.pos.x, player.pos.z, this.cfg.run, dt); if (dist < 3) this.face(toP, dt, 14); if (this.t > 5) this.go("come"); return; }
      if (this.state === "bang") {                                  // raps the pole: slow, slow, slow, then quick-quick
        this.face(this.poleYaw, dt, 12); const rate = this.beat < 3 ? 1 : 1.65, at = .315 / rate, len = (this.beat < 3 ? .86 : .46);
        if (!this.did && this.t > at) { this.did = 1; sfx.clang(dist, this.beat); rattle.z = this.pos.z; rattle.k = 1; flick = .06; if (this.beat === 1) { warn("착석! 숙이세요 [C]", 1.7); say("“착석!”", 1.6); }
          if (this.beat === 4 && !player.dead) { if (player.crouch > .5) { grade += 5; say("“좋아요. 태도 점수 +5”", 1.8); } else { grade -= 15; damage(12, this.pos, 2); say("“서 있는 학생, 감점.”", 1.8); } } G.viewPunch.push(rnd(-.12, .12), 0, rnd(-.2, .2)); }
        if (this.t > len) { this.beat++; if (this.beat > 4) { this.threat = false; this.cool = 0; this.go("come"); } else { this.go("bang"); this.play("Bang", .06, true, this.beat < 3 ? 1 : 1.65); } } return;
      }
      if (dist < 1.4) { this.go("combo"); this.play("Combo", .07, true); return; }
      if (this.threat && !player.dead) {                            // walk to the nearest pole that leaves the player some room
        const dir = Math.sign(player.pos.z - this.pos.z) || 1; if (!this.pole) { let bs = 1e9; for (let c = 0; c < CARS; c++) for (const D of DOORS) for (const e of [-1, 1]) { const z = carZ(c) - D - e * .67, room = (player.pos.z - z) * dir; if (room < 3 || room > 9) continue; const q = Math.abs(z - this.pos.z); if (q < bs) { bs = q; this.pole = { x: -dir * .84, z, dir }; } } }
        if (!this.pole || this.t > 6) { this.threat = false; this.pole = null; } else {
          const P = this.pole, tx = P.x + P.dir * .72, tz = P.z - P.dir * .30; this.play(Math.abs(tz - this.pos.z) > 3 ? "Run" : "Walk"); if (this.walkTo(tx, tz, Math.abs(tz - this.pos.z) > 3 ? this.cfg.run : this.cfg.walk, dt)) { this.poleYaw = P.dir > 0 ? 0 : Math.PI; this.pole = null; this.beat = 0; this.go("bang"); this.play("Bang", .12, true); } return;
        }
      }
      if (this.cool <= 0 && dist < 11 && !player.dead) { this.go("blow"); this.slip = Math.random() < .4 ? 2 + (Math.random() * 3 | 0) : -1; this.play("Blow", .2); return; }
      this.play("Walk"); this.walkTo(this.lane * .5, player.pos.z, this.cfg.walk, dt); if (dist < 8) this.face(toP, dt, 12); if (dist > 12) { this.play("Run"); this.walkTo(this.lane, player.pos.z, this.cfg.run, dt); }
    }
    boss(dt, dist, toP) {
      const A = this.amp, beat = Math.abs(Math.sin(st.time * 17)), low = this.hp < this.max * .5; loops.amp(!st.slow, dist); for (const c of A.cones) c.scale.y = -.4 + beat * .12; A.led.material.color.setRGB(1, .1 + beat * .6, .3 + beat * .4);
      this.tow(dt); this.cool -= dt;
      if (this.state === "shout") { this.face(toP, dt, 4); if (!this.did && this.t > .75) { this.did = 1; wave(this); } if (this.t > (low ? 1.7 : 2)) { this.go("come"); this.cool = low ? 1.5 : 2.6; } return; }
      if (this.cool <= 0 && dist < 15 && !player.dead) { this.go("shout"); this.play("Shout", .15); warn("음파! 숙이세요 [C]", 1.5); return; }
      if (dist > 5.5) { this.play("Walk"); this.walkTo(0, player.pos.z, this.cfg.walk, dt); } else { this.face(toP, dt, 4); this.play("Idle"); }
    }
  }

  const crowd = await buildCrowd({ parse, env, world, stn, carZ, CARS, DOORS, crates, straps, enemies, player, doorsOpen }); people.push(...crowd.mats);      // ordinary passengers, never targets

  /* ---------- boss sound wave: runs down the car, passes over a crouching player ---------- */
  const ringG = new THREE.TorusGeometry(.62, .018, 8, 48);
  function wave(b) {
    sfx.sonic(); G.viewPunch.push(.1, 0, .2); const free = b.out || player.out, dx = free ? player.pos.x - b.pos.x : 0, dz = free ? player.pos.z - b.pos.z : Math.sign(player.pos.z - b.pos.z) || 1, l = Math.hypot(dx, dz) || 1, dir = new V3(dx / l, 0, dz / l);
    for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(ringG, new THREE.MeshBasicMaterial({ color: 0xff2f7d, transparent: true, opacity: .8, depthWrite: false, toneMapped: false })); m.position.set(b.pos.x * (free ? 1 : .5), b.pos.y + 1.52, b.pos.z).addScaledVector(dir, .5 - i * .35); m.rotation.y = Math.atan2(dir.x, dir.z); world.add(m); rings.push({ m, dir, lead: !i, run: 0, o: m.position.clone(), b }); }
  }
  function updateRings(dt) {
    for (const r of rings) {
      const was = r.run, run = r.run += 7.5 * dt, s = Math.min(1, run); r.m.position.addScaledVector(r.dir, 7.5 * dt); r.m.scale.set(.5 + .75 * s, .35 + .15 * s, 1); r.m.material.opacity = .8 * Math.max(0, 1 - run / 18);
      const px = player.pos.x - r.o.x, pz = player.pos.z - r.o.z, at = px * r.dir.x + pz * r.dir.z, off = Math.abs(px * r.dir.z - pz * r.dir.x);
      if (r.lead && !r.done && was <= at && run >= at && off < 1.5 && Math.abs(player.pos.y - .1 - r.o.y) < 1.2) { r.done = true; if (player.crouch < .55) { damage(r.b.cfg.dmg, r.b.pos, 3); player.vel.addScaledVector(r.dir, 4); } else { sfx.whiz(); G.viewPunch.push(.2, 0, .4); } }
      if (run > 17.6) { r.m.removeFromParent(); r.gone = true; }
    }
    for (let i = rings.length; i--;) if (rings[i].gone) rings.splice(i, 1);
  }
  /* ---------- danso notes: slow homing sprites, can be shot down ---------- */
  const noteT = noteTextures(), MEL = [0, 1, 2, 3, 4, 3, 1];
  function note(e, i) {
    const n = MEL[i % 7], m = new THREE.Sprite(new THREE.SpriteMaterial({ map: noteT[n], transparent: true, depthWrite: false, color: new THREE.Color(1.7, 1.5, 1.3) })); e.b.head.getWorldPosition(m.position); m.position.y -= .12; m.scale.setScalar(.26); world.add(m); sfx.toot(n, .34);
    const v = cam.position.clone().sub(m.position).normalize().multiplyScalar(3.6); v.x += rnd(-1.3, 1.3); v.y += rnd(-.1, .5); notes.push({ m, v, t: 0, n, pos: m.position, isNote: true });
  }
  function popNote(n) { n.gone = true; sfx.squeak(n.n); for (let i = 0; i < 3; i++) { const c = new THREE.Sprite(new THREE.SpriteMaterial({ map: G.softTex, transparent: true, depthWrite: false, opacity: .6, color: 0xffa94d, blending: THREE.AdditiveBlending })); c.position.copy(n.pos); c.scale.setScalar(.12); world.add(c); G.addSmoke({ m: c, scene: world, life: .35, t: 0, o: .6, grow: 1.1, v: new V3(rnd(-1, 1), rnd(-1, 1), rnd(-.5, .5)) }); } }
  function updateNotes(dt) {
    for (const n of notes) {
      if (!n.gone) {
        n.t += dt; const to = tA.copy(cam.position).sub(n.pos), d = to.length(); n.v.addScaledVector(to.normalize(), 4.6 * dt).clampLength(0, 4.4); n.pos.addScaledVector(n.v, dt); if (!player.out && !isOut(n.pos)) n.pos.x = M.clamp(n.pos.x, -1.1, 1.1); n.m.material.rotation = Math.sin(n.t * 6) * .3;
        if (d < .42) { damage(TYPE.teacher.note, n.pos, 1.2); grade -= 6; popNote(n); } else if (n.t > 6 || blocked(tB.copy(n.pos).addScaledVector(n.v, -dt), n.pos)) popNote(n);
      }
      if (n.gone) n.m.removeFromParent();
    }
    for (let i = notes.length; i--;) if (notes[i].gone) notes.splice(i, 1);
  }

  /* ---------- pickups ---------- */
  const canM = S(0xd9a21b, .3, .6), glowM = new THREE.MeshBasicMaterial({ color: 0xffe2a8, transparent: true, opacity: .5, map: G.softTex, depthWrite: false, blending: THREE.AdditiveBlending }), magSrc = G.pistol.getObjectByName("Magazine");
  function drop(kind, p) {
    const g = new THREE.Group(); let m;
    if (kind === "ammo") { m = new THREE.Group(); const mag = magSrc.clone(true); mag.traverse((o) => (o.visible = true)); mag.position.set(0, 0, 0); mag.scale.setScalar(.016); m.add(mag); m.rotation.z = 1.5; } else m = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, .13, 20), canM);
    m.position.y = .14; g.add(m); const s = new THREE.Mesh(new THREE.PlaneGeometry(.6, .6), glowM); s.rotation.x = -Math.PI / 2; s.position.y = .012; g.add(s); if (isOut(p)) g.position.set(p.x, ground(plan(p, tP)), p.z); else g.position.set(M.clamp(p.x, -.6, .6), 0, p.z + .3); world.add(g); pickups.push({ g, m, kind });
  }

  /* ---------- flow ---------- */
  const say = (t, sec = 4.5) => { $("#say").textContent = t; $("#say").style.opacity = 1; sub = sec; };
  const announce = (t) => { sfx.chime(); say(t, 6); try { const v = speechSynthesis.getVoices().find((x) => x.lang.startsWith("ko")); if (v) { const u = new SpeechSynthesisUtterance(t); u.voice = v; u.lang = "ko-KR"; u.rate = .95; u.volume = .55; setTimeout(() => speechSynthesis.speak(u), 1500); } } catch {} };
  const warn = (t, sec) => { $("#warn").textContent = t; warnT = sec; };
  const blackout = () => { powerT = 1.6; sfx.power(); };
  function spawn(list) {
    const c = carOf(player.pos.z), base = c < CARS - 1 ? carZ(c + 1) + 6 : carZ(c) - 8.6;
    list.forEach((k, i) => enemies.push(new Enemy(k, Math.max(Math.min(base, player.pos.z - 11) - i * 1.5, Zmin + i * .5), rnd(-.3, .3))));
  }
  function win() { over = true; trip.t = 0; trip.wait = 1; loops.amp(false); for (const e of enemies) if (!e.dead) { e.hp = 0; e.die(new V3(0, 0, -1)); } say("막차가 조용해졌습니다.", 3); }
  /* ---------- the timetable: cruise -> arrive -> open -> close -> depart -> cruise ---------- */
  function arrive() {
    const n = trip.i, side = n % 2 ? -1 : 1; trip.phase = "arrive"; trip.t = 0; trip.sent = 0; trip.braked = false; trip.queue = []; stn.show(side, [...STOPS[n], STOPS[n - 1]?.[0], STOPS[n + 1]?.[0]]); S0.setName(...STOPS[n], ...NEAR[n]); S0.city.visible = false; if (over) crowd.arrive([], true);
    announce(`이번 역은 ${STOPS[n][0]}, ${STOPS[n][0]}역입니다. 내리실 문은 ${side > 0 ? "오른쪽" : "왼쪽"}입니다.`); if (over) return;
    const doors = [], c = carOf(player.pos.z); for (const d of DOORS) { const z = carZ(c) - d, q = Math.abs(z - player.pos.z); if (q > 3.2) doors.push({ z, q: Math.abs(q - 6) + rnd(0, 2.5) }); } doors.sort((x, y) => x.q - y.q);
    const load = {}; let k = 0; for (const [at, list] of STAGES[n].groups) for (const kind of list) { const D = doors[k++ % Math.min(doors.length, 4)]; load[D.z] = (load[D.z] ?? -1) + 1; const e = new Enemy(kind, 0, 0).queue(side, D.z, load[D.z]); enemies.push(e); trip.queue.push({ at, e }); }
    crowd.arrive(trip.queue.map((q) => q.e.door));
  }
  function openDoors() {
    trip.phase = "open"; trip.t = 0; stn.place(0); speed = 0; sfx.doorOpen(); crowd.open(over ? [] : trip.queue.map((q) => q.e.door), over); if (over) { announce("종착역 한빛, 한빛역입니다. 내려서 개찰구를 지나 2번 출구로 나가 주십시오."); return; }
    const S = STAGES[trip.i]; stage = trip.i + 1; if (stage > 1) player.hp = Math.min(100, player.hp + 55); sfx.stage(); say(S.say, 6); stageT = 3.2; $("#stage b").textContent = `${stage}단계 · ${S.stop[0]}역`; $("#stage span").textContent = S.name;
  }
  function travel(dt) {
    trip.t += dt; const alive = enemies.some((e) => !e.dead);
    if (trip.phase === "cruise") { speed = Math.min(1, speed + dt / 4.5); if (alive || !started || player.dead) trip.t = 0; else if (trip.t > trip.wait) arrive(); }
    else if (trip.phase === "arrive") {
      const rem = -stn.off; speed = rem > BRAKE ? 1 : Math.max(.025, Math.sqrt(rem / BRAKE)); if (rem < BRAKE && !trip.braked) { trip.braked = true; sfx.brake(); } const off = stn.off + V0 * speed * dt; if (off > -.01) openDoors(); else stn.place(off);
    } else if (trip.phase === "open") {
      if (stn.open < 1) stn.doors(Math.min(1, stn.open + dt / 1.1)); if (over && trip.i === STOPS.length - 1) return;                    // terminus: stay open until the player walks out
      for (const q of trip.queue) if (q.e.state === "wait" && !q.e.dead && trip.t > q.at + .6) q.e.go(player.out ? "come" : "board");
      if (player.out || (Math.abs(player.pos.x) > .95 && byDoor(player.pos.z))) return;      // the driver waits for anyone on the platform or in the doorway
      const out = enemies.filter((e) => !e.dead && (e.out || e.state === "leave" || (e.state === "board" && Math.abs(e.pos.x) > .9)));      // slow followers are left behind, bosses never
      if (trip.t > DWELL && (!out.length || (trip.t > 22 && !out.some((e) => e.cfg.bar || (Math.abs(e.pos.x) < 2.2 && byDoor(e.pos.z)))))) { trip.phase = "close"; trip.t = 0; sfx.doorClose(); for (const e of out) { e.obj.removeFromParent(); e.gone = e.dead = true; } if (out.length) say("쫓아오던 빌런을 따돌렸습니다."); }
    } else if (trip.phase === "close") {
      if (stn.open > .3 && (player.out || (Math.abs(player.pos.x) > .95 && byDoor(player.pos.z)))) { trip.phase = "open"; trip.t = DWELL - 4; sfx.doorOpen(); return; }
      if (trip.t > .9 && stn.open > 0) { stn.doors(Math.max(0, stn.open - dt / 1.1)); if (!stn.open) { trip.phase = "depart"; trip.t = 0; if (TYPE[STAGES[trip.i].groups[0][1][0]].bar && alive) blackout(); } }
    } else if (trip.phase === "depart") { speed = Math.min(1, speed + dt / 4.5); stn.place(stn.off + V0 * speed * dt); if (stn.off > FAR) { stn.hide(); trip.phase = "cruise"; trip.t = 0; trip.wait = 3; trip.i = Math.min(trip.i + 1, STOPS.length - 1); } }
  }
  function result(title, body, label) { $("#start h1").textContent = title; $("#start p").textContent = body; loops.stop(); G.stop(label); }
  const stats = () => `${over ? "전 단계 완료" : stage + "단계 " + STAGES[stage - 1].name} · 처치 ${kills}명 · 명중률 ${st.shots ? Math.min(100, Math.round(st.hits / st.shots * 100)) : 0}% · 머리 ${heads}발 · ${Math.floor(clock / 60)}분 ${Math.floor(clock % 60)}초`;

  /* ---------- collision ---------- */
  const Zmin = carZ(CARS - 1) - L / 2 + .3, Zmax = L / 2 - .3;
  function halfWidth(z) { const l = Math.abs(z - carZ(carOf(z))); return l > L / 2 - .12 ? .40 : DOORS.some((d) => Math.abs(l - Math.abs(d)) < .5) ? 1.12 : .66; }
  const tP = {}, mP = {};
  function move(p, v, dt) {
    if (!player.out) crowd.push(p, dt);
    if (player.out) {
      const s = stn.side, q = plan(p, mP); q.z -= EYE; q.x += s * v.z * dt; q.y += s * v.x * dt; S0.collide(q, q.z, nav.walls); if (S0.tap(q.x, q.y, true) && !player.tapped) { player.tapped = true; say(q.y < HALL.gy ? "카드를 찍었습니다. 2번 출구로 나가세요." : "다시 들어갑니다.", 2.4); } else if (Math.abs(q.y - HALL.gy) > 2.5) player.tapped = false;
      const y = S0.height(q.x, q.y, q.z) - FLOOR + EYE; p.set(s * (q.y + OX), p.y + (y - p.y) * (1 - Math.exp(-16 * dt)), stn.mid + stn.off + s * q.x); if (p.x * s < 1.28) { player.out = false; p.y = EYE; trip.t = Math.min(trip.t, DWELL - 2.5); say("열차에 다시 탔습니다.", 2); } return;
    }
    if (doorsOpen() && byDoor(p.z) && p.x * stn.side > .6) {     // standing in an open doorway
      const c = stn.mid + stn.side * stn.dz.reduce((a, d) => (Math.abs(p.z - stn.mid - stn.side * d) < Math.abs(p.z - stn.mid - stn.side * a) ? d : a)); p.x += v.x * dt; p.z += v.z * dt; if (p.x * stn.side > .95) p.z = M.clamp(p.z, c - .34, c + .34); p.y = EYE;
      if (p.x * stn.side > 1.36) { player.out = true; S0.city.visible = false; say(over ? "개찰구를 지나 2번 출구로 나가면 끝입니다." : `${STOPS[trip.i][0]}역에 내렸습니다. 열차는 문을 열고 기다립니다.`, 4); } return;
    }
    let hw = halfWidth(p.z); p.x = M.clamp(p.x + v.x * dt, -hw, hw); const nz = M.clamp(p.z + v.z * dt, Zmin, Zmax); hw = halfWidth(nz); const s = Math.abs(p.x) - hw;
    if (s > .001 && s < .3) p.x -= Math.sign(p.x) * Math.min(s, 1.8 * dt); if (Math.abs(p.x) <= hw + .001) p.z = nz;
    for (const c of crates) { const dx = p.x - M.clamp(p.x, c.x0, c.x1), dz = p.z - M.clamp(p.z, c.z0, c.z1), d = Math.hypot(dx, dz); if (d < .2 && d > 1e-5) { p.x += dx / d * (.2 - d); p.z += dz / d * (.2 - d); } }
  }
  /* ---------- player bullets: exact car mesh + bone capsules ---------- */
  const ray = new THREE.Raycaster(), a = new V3(), b = new V3(), onRay = new V3(), onSeg = new V3();
  const CAPS = [["head", "head", .118, "head", .10], ["neck_01", "spine_03", .15, "chest"], ["spine_03", "spine_02", .20, "chest"], ["spine_02", "pelvis", .19, "chest"], ["thigh_l", "thigh_r", .15, "pelvis"], ["thigh_l", "calf_l", .10, "limb"], ["thigh_r", "calf_r", .10, "limb"], ["calf_l", "foot_l", .075, "limb"], ["calf_r", "foot_r", .075, "limb"], ["upperarm_l", "lowerarm_l", .07, "limb"], ["upperarm_r", "lowerarm_r", .07, "limb"]];
  function raycast(o, d) {
    let best = null, bd = 1e9; ray.set(o, d); ray.far = 70; const near = ray.ray;
    for (const e of enemies) {
      if (e.dead) continue; const fat = e.kind === "boss" ? 1.25 : 1; e.obj.updateMatrixWorld(true);
      for (const [n0, n1, r, part, up] of CAPS) {
        e.b[n0].getWorldPosition(a); e.b[n1].getWorldPosition(b); if (up) { a.y += up * .4; b.y += up * 1.3; } const q = near.distanceSqToSegment(a, b, onRay, onSeg), R = r * fat; if (q >= R * R) continue;
        const t = onRay.distanceTo(o) - Math.sqrt(R * R - q); if (t < bd && t > 0) { bd = t; best = { flesh: true, part, target: e, distance: t, point: o.clone().addScaledVector(d, t), normal: d.clone().negate() }; }
      }
    }
    for (const n of notes) { const q = near.distanceSqToPoint(n.pos); if (q < .16 * .16) { const t = n.pos.distanceTo(o); if (t < bd) { bd = t; best = { note: n, distance: t, point: n.pos.clone(), normal: d.clone().negate() }; } } }
    const h = ray.intersectObjects(!stn.group.visible ? meshes : player.out ? meshes.concat(stn.hits, S0.meshes) : meshes.concat(stn.hits), false)[0];
    if (h && h.distance < bd) { const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (n.dot(d) > 0) n.negate(); return { point: h.point, normal: n, distance: h.distance, metal: ["steel", "dark", "frost"].includes(h.object.userData.mat) || S0.metal.has(h.object.userData.mat) }; }
    if (best?.note) { popNote(best.note); grade += 2; best.popped = true; }
    else if (best?.flesh && best.target.deflects(best.part)) { const e = best.target; e.parry = .26; e.play("Parry", .04, true); sfx.bamboo(); sfx.toot(3, .1); return { point: best.point, normal: best.normal, distance: best.distance, metal: true, deflected: true }; }
    return best;
  }

  /** distance to the first wall for the third-person camera, or null */
  function camRay(o, d, max) {
    let t = max; if (player.out) { t = nav.hitT(Object.values(plan(o)), planDir(d), max); if (d.y < 0) { const q = plan(o, {}), g = ground(q) + .12; t = Math.min(t, Math.max(0, (g - o.y) / d.y)); } const lid = player.pos.y - EYE < .6 && Math.abs(o.x) < 6.2 ? 2.9 : 1e3; if (d.y > 0) t = Math.min(t, (lid - o.y) / d.y); return t < max ? Math.max(0, t) : null; }
    const g = Math.abs(Math.abs(o.z - carZ(carOf(o.z))) - L / 2) < .5, w = g ? .58 : 1.27, a = [o.x, o.y, o.z], b = [d.x, d.y, d.z]; for (const [i, lo, hi] of [[0, -w, w], [1, .1, 2.12], [2, Zmin - .2, Zmax + .2]]) if (Math.abs(b[i]) > 1e-6) t = Math.min(t, Math.max(0, ((b[i] > 0 ? hi : lo) - a[i]) / b[i]));
    if (!g) for (const e of [-1, 1]) t = Math.min(t, boxT(a, b, [e > 0 ? .97 : -1.36, e > 0 ? 1.36 : -.97, 1.5, 1.98, Zmin, Zmax]));      // luggage racks
    for (const q of solids) t = Math.min(t, boxT(a, b, [q.x0, q.x1, 0, q.y1, q.z0, q.z1])); return t < max ? t : null;
  }
  const floorAt = (p) => (player.out && isOut(p) ? ground(plan(p, tP)) : 0);

  /* ---------- environment motion ---------- */
  const sway = { x: 0, y: 0, r: 0 }, mtx = new THREE.Matrix4(), q = new THREE.Quaternion(), e3 = new THREE.Euler(), one = new V3(1, 1, 1), pv = new V3(); let T = 0, lcdT = 0, strapT = 0;
  function ambient(dt) {
    T += dt; const v = speed; sway.x = (Math.sin(T * 1.7) * .006 + Math.sin(T * 4.3 + 1) * .0025) * v; sway.y = (Math.sin(T * 11.3) * .0009 + Math.sin(T * 7.1) * .0014) * v; sway.r = (Math.sin(T * 1.7 + .4) * .0045 + Math.sin(T * 3.1) * .002) * v;
    if ((strapT -= dt) <= 0) {                                     // physics runs in small substeps; straps only need ~60 Hz
      strapT = .016; straps.forEach((s, i) => { e3.set((Math.sin(T * 2.6 + s.ph * .25) * .05 + Math.sin(T * 5.1 + s.ph) * .02) * v * s.a, Math.PI / 2, (Math.sin(T * 1.75 + s.ph * .12) * .13 + Math.sin(T * 4.4 + s.ph) * .035) * v * s.a + rattle.k * Math.exp(-Math.abs(s.z - rattle.z) * .55) * Math.sin(T * 31 + s.ph) * .22, "ZXY"); mtx.compose(pv.set(s.x, 1.9, s.z), q.setFromEuler(e3), one); for (const m of strapI) m.setMatrixAt(i, mtx); }); for (const m of strapI) m.instanceMatrix.needsUpdate = true;
    }
    rattle.k *= Math.exp(-2.6 * dt); const T0 = enemies.some((e) => !e.dead && e.kind === "teacher" && (e.threat || e.state === "bang")) ? 1 : 0; tense += (T0 - tense) * (1 - Math.exp(-2.5 * dt));
    trainX += dt * V0 * v; for (const t of tunnels) t.map.offset.x = -t.side * trainX / 22;
    if (powerT > 0) { powerT -= dt; if (Math.random() < dt * 22) power = Math.random() < .3 ? .75 : .16; if (powerT <= 0) power = 1; } else if (Math.random() < dt * .05) flick = .07; if (flick > 0) flick -= dt; const k = power * (flick > 0 ? .72 : 1) * (1 - .38 * tense);
    for (const m of Object.values(mats)) if (m.userData.lm) m.lightMapIntensity = m.userData.lm * k; mats.light.color.setRGB(2.7 * k, 2.62 * k, 2.45 * k); world.environmentIntensity = level.envWorld * k; zone(dt); for (const m of people) m.envMapIntensity = (1.75 - .85 * open) * k; sun.intensity = (.9 - .72 * open) * k;
    if (player.out) { sun.position.set(player.pos.x + .1, player.pos.y + 2.6, player.pos.z); sun.target.position.set(player.pos.x, player.pos.y - 1.6, player.pos.z); } else { sun.position.set(.25, 4.1, player.pos.z - 4.5); sun.target.position.set(0, 0, player.pos.z - 4.6); } if ((lcdT -= dt) < 0) { lcdT = .5; screens.draw(STOPS[trip.i][0], trip.phase === "open" || trip.phase === "close", T, STOPS[trip.i][1]); }
  }

  /** blend light, haze and exposure between the train (0) and the street (1) */
  let open = 0, wide = false; const vmEnv = [.95, 1.5];
  function zone(dt) {
    const feet = player.pos.y - EYE, t = player.out ? M.clamp((feet - .4) / 2.6, 0, 1) : 0; open += (t - open) * (1 - Math.exp(-5 * dt)); world.fog.density = .016 * open; renderer.toneMappingExposure = 1 + .1 * open; G.vm.environmentIntensity = M.lerp(...vmEnv, open); level.envPlayer = 2.1 + .5 * open;
    if (player.out !== wide) { wide = player.out; const c = sun.shadow.camera, w = wide ? 8 : 2; Object.assign(c, { left: -w, right: w, top: wide ? 8 : 9, bottom: wide ? -8 : -9, far: wide ? 9 : 6 }); c.updateProjectionMatrix(); }
    if (stn.group.visible) { S0.updateGates(dt); S0.flicker(dt); if (player.out) S0.city.visible = stn.side * player.pos.x - OX > HALL.gy - 1; if (atStop() && (player.out || enemies.some((e) => e.out && !e.dead)) && (navT -= dt) <= 0) { navT = .22; const q = plan(player.pos, {}); q.z -= EYE; nav.solve(q, !player.out); } }
  }
  let navT = 0, cleared = false;
  const place = () => { const q = plan(player.pos, tP), n = STOPS[trip.i][0]; return q.z - EYE > -.6 ? (q.y > 3.4 || Math.abs(q.x) > 1.7 ? `${n}역 앞 거리` : `${n}역 2번 출구`) : q.y > STAIRS.ye ? `${n}역 2번 출구 계단` : q.y > HALL.gy ? `${n}역 대합실 · 2번 출구로 올라가세요` : q.y > HALL.yp ? `${n}역 개찰구 · 통과하면 카드가 찍힙니다` : `${n}역 승강장 · 나가는 곳 ${Math.round(Math.hypot(q.x, q.y - HALL.yp))}m`; };

  const level = {
    combat: true, env, envWorld: .62, envGun: .95, keyGun: 1.7, rimGun: 1.5, reserve: 80, speed: 2.9, sway, enemies, notes, solids, spawn, blocked, mats, sun, crates, Enemy, raycast, move, ambient, get over() { return cleared; }, get bossDown() { return over; }, trip, nav, plan, S: S0, camRay, floorAt, doorsOpen, stn, pickups, arrive, get wave() { return trip.i; }, set wave(v) { trip.phase = "off"; }, get grade() { return grade; }, get stage() { return stage; },
    crowd, onShot() { crowd.shot(); },
    onPlay() { loops.train(true, speed); if (!started) { started = true; $("#start h1").textContent = "막차 빌런"; announce("이번 열차는 오늘의 마지막 열차입니다."); } },
    onPause() { if (cleared || player.dead) return; loops.stop(); $("#start h1").textContent = "일시정지"; $("#start p").textContent = "버튼을 누르면 이어집니다."; },
    onDeath() { loops.amp(false); setTimeout(() => player.dead && result("막차를 놓쳤습니다", stats(), "다시 도전"), 1500); },
    restart() {
      for (const e of enemies) { e.obj.removeFromParent(); e.amp?.removeFromParent(); } for (const p of pickups) p.g.removeFromParent(); for (const r of rings) r.m.removeFromParent(); for (const n of notes) n.m.removeFromParent(); enemies.length = pickups.length = rings.length = notes.length = 0;
      heads = kills = clock = powerT = 0; Object.assign(trip, { phase: "cruise", t: 0, i: 0, wait: 4, sent: 0, queue: [] }); stn.hide(); stn.doors(0); over = started = cleared = player.out = player.tapped = false; navT = 0; speed = power = 1; grade = 100; tense = rattle.k = dryT = stageT = 0; stage = 1; player.pos.set(0, 1.62, 8.6); crowd.reset(); G.resetGun();
    },
    update(dt) {
      travel(dt); ambient(dt); if (!over) clock += dt;
      if (player.out && !player.dead) { const q = plan(player.pos, tP), up = q.z - EYE > -.4 && q.y > 4.1; if (up && over && !cleared) { cleared = true; result("막차 빌런 소탕 완료", `${STOPS[trip.i][0]}역 2번 출구로 무사히 나왔습니다. ${stats()}`, "다시 하기"); } else if (up && !player.up) say(enemies.some((e) => !e.dead) ? `${STOPS[trip.i][0]}역 밖으로 나왔습니다. 아직 쫓아오고 있습니다!` : `${STOPS[trip.i][0]}역 밖으로 나왔습니다. 열차로 돌아가면 다시 출발합니다.`, 5); player.up = up; } loops.train(true, speed * (1 - .45 * tense));
      crowd.update(dt); for (const e of [...enemies]) e.update(dt); for (let i = enemies.length; i--;) if (enemies[i].gone) enemies.splice(i, 1);
      updateRings(dt); updateNotes(dt); eFlashT -= dt; eFlash.intensity = eFlashT > 0 ? 9 : 0; warnT -= dt; stageT -= dt; if ((sub -= dt) < 0) $("#say").style.opacity = 0;
      if (st.time - (player.lastHit ?? -99) > 6 && player.hp < 50 && !player.dead) player.hp = Math.min(50, player.hp + 4 * dt);
      for (let i = pickups.length; i--;) { const p = pickups[i]; p.m.rotation.y += dt * 2; if (Math.hypot(p.g.position.x - player.pos.x, p.g.position.z - player.pos.z) > .95 || Math.abs(p.g.position.y - player.pos.y + EYE) > 1) continue; if (p.kind === "ammo") { st.reserve += 20; say("탄약 +20", 1.4); } else if (player.hp < 100) { player.hp = Math.min(100, player.hp + 30); say("피로회복제 +30", 1.4); } else continue; sfx.pickup(); p.g.removeFromParent(); pickups.splice(i, 1); }
      dryT = st.reserve + st.mag + st.chamber === 0 ? dryT + dt : 0; if (dryT > (pickups.length ? 3 : .5) && !over) {   // never leave the player without a way to win
        dryT = 0; st.reserve += 20; say("비상 탄창을 찾았습니다 +20", 2); }
    },
    hud() {
      const n = enemies.filter((e) => !e.dead), B = n.find((e) => e.cfg.bar); $("#hp i").style.width = player.hp + "%"; $("#hp i").style.background = player.hp < 35 ? "#d9482f" : "#e9ece9"; $("#boss").style.opacity = B ? 1 : 0; if (B) { $("#boss b").textContent = B.cfg.bar; $("#boss i").style.width = B.hp / B.max * 100 + "%"; } $("#warn").style.opacity = warnT > 0 && !over ? 1 : 0; $("#stage").style.opacity = stageT > 0 && !over && !player.dead ? 1 : 0;
      $("#goal").textContent = player.out ? place() + (n.length ? ` · 추격 ${n.length}` : "") : over ? (doorsOpen() && trip.i === 5 ? "종착역 한빛 · 내려서 2번 출구로 나가세요" : "종착역 한빛으로 갑니다") : doorsOpen() ? `${stage}/5단계 · ${stn.side > 0 ? "오른쪽" : "왼쪽"} 문 열림, 내릴 수 있습니다${n.length ? ` · 빌런 ${n.length}` : ""}` : trip.phase === "arrive" ? `곧 ${STOPS[trip.i][0]}역 · ${stn.side > 0 ? "오른쪽" : "왼쪽"} 문이 열립니다` : n.length ? `${stage}/5단계 · 남은 빌런 ${n.length}` : `다음 역 ${STOPS[Math.min(trip.i + (trip.phase === "cruise" ? 0 : 1), 5)][0]}`;
    },
  };
  player.pos.set(0, 1.62, 8.6); ambient(0);
  // warm-up: draw every villain, the platform and the special effects once while loading, so nothing hitches at the first stop
  {
    const cam2 = new THREE.PerspectiveCamera(80, 1, .05, 120), tmp = Object.keys(SRC).map((k, i) => new Enemy(k, -4 - i, (i - 1.5) * .5)); cam2.position.set(-.8, 1.6, 0);
    wave(tmp.find((e) => e.kind === "boss")); note(tmp[3], 0); drop("ammo", tmp[0].pos); drop("drink", tmp[0].pos); eFlash.intensity = 1;
   
    S0.city.visible = true;
    for (const [side, yaw] of [[1, -.6], [-1, .6]]) { stn.show(side, ["한빛", "Hanbit"]); stn.place(0); stn.doors(1); cam2.rotation.y = yaw; cam2.updateMatrixWorld(); renderer.render(world, cam2); stn.doors(0); }
    S0.group.traverse((o) => { if (o.isMesh) { o.userData.fc = o.frustumCulled; o.frustumCulled = false; } }); stn.group.visible = true; renderer.render(world, cam2); S0.group.traverse((o) => { if (o.isMesh) o.frustumCulled = o.userData.fc; }); S0.city.visible = false;      // upload the street too
    stn.hide(); renderer.render(world, cam2); eFlash.intensity = 0; for (const e of tmp) { e.obj.removeFromParent(); e.amp?.removeFromParent(); } for (const r of rings) r.m.removeFromParent(); for (const n of notes) n.m.removeFromParent(); for (const p of pickups) p.g.removeFromParent(); rings.length = notes.length = pickups.length = 0;
  }
  return level;
}
