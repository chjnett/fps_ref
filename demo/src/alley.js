// Level: the walk home. Hanbit station gates -> exit 2 -> the street -> Hanbit-ro 12-gil (alley) -> up the stair to the front door.
// Reuses the station from street.js and adds the alley made by blender/build_alley.py. Plan coordinates as in street.js: x, y = -z, height with the street at 0.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";
import alleyGlb from "../alley.glb"; import lmWebp from "../alley_lm.webp"; import gunmanGlb from "../gunman.glb"; import rusherGlb from "../rusher.glb"; import carGlb from "../supercar.glb"; import carShadow from "../supercar_shadow.webp"; import D from "./alley_data.json";
import { loops } from "./audio.js"; import { buildStore } from "./store.js";
import { buildStreet, boxT, EYE, RAD, FLOOR, HALL, STAIRS } from "./street.js";

const V3 = THREE.Vector3, M = THREE.MathUtils, rnd = (a, b) => a + Math.random() * (b - a), LM_SCALE = 4;

/* ---------- what a designer would tune ---------- */
export const TUNE = {
  gunman: { hp: 75, run: 3.4, dmg: 6 }, rusher: { hp: 60, run: 3.9, dmg: 14 },
  accuracy: .52, reserve: 100, speed: 2.9, home: { x: -26.4, y: 35.9 },
  car: { color: 0xf0a800, alarm: 9 },                            // paint of the parked supercar; seconds its alarm sounds when it is shot
  // who waits where [kind, x, y]; a group wakes up when the player passes its gate
  groups: [
    { name: "골목 입구", gate: (x, y) => y > 12.4 || x < -4, who: [["rusher", -9.6, 17.6]] },
    { name: "가로등 아래", gate: (x, y) => x < -6.6 && y > 13, who: [["gunman", -16.2, 17.6], ["gunman", -20.4, 16.0]] },
    { name: "편의점 앞", gate: (x, y) => x < -19.5 && y > 13, who: [["rusher", -26.9, 21.4], ["rusher", -25.4, 24.6], ["gunman", -26.7, 28.2]] },
    { name: "계단 위", gate: (x, y) => x < -23 && y > 25, who: [["gunman", -25.4, 34.6]] },
  ],
  supplies: [["drink", -13.2, 18.6], ["ammo", -22.6, 15.5], ["drink", -27.7, 20.0], ["ammo", -25.0, 28.9]],
};
const PART = { head: 100, chest: 34, pelvis: 30, limb: 18 };
const CAPS = [["head", "head", .118, "head", .10], ["neck_01", "spine_03", .15, "chest"], ["spine_03", "spine_02", .20, "chest"], ["spine_02", "pelvis", .19, "chest"], ["thigh_l", "thigh_r", .15, "pelvis"], ["thigh_l", "calf_l", .10, "limb"], ["thigh_r", "calf_r", .10, "limb"], ["calf_l", "foot_l", .075, "limb"], ["calf_r", "foot_r", .075, "limb"], ["upperarm_l", "lowerarm_l", .07, "limb"], ["upperarm_r", "lowerarm_r", .07, "limb"]];
const PATH = [[0, 6], [-1.6, 16.9], [-5, 16.9], [-26.4, 16.9], [-26.4, 29.4], [-25.3, 34.4]];               // middle of the road, for villains who cannot see the player

/** closed roller shutter with a paper notice, lit from above like the rest of the hall */
function shutterTexture(aspect) {
  const h = 512, w = Math.round(h * aspect), c = document.createElement("canvas"), g = c.getContext("2d"); c.width = w; c.height = h;
  for (let y = 0; y < h; y += 16) { const k = 1 - y / h * .45, r = g.createLinearGradient(0, y, 0, y + 16), t = (v) => `rgb(${v * k | 0},${v * k | 0},${(v + 4) * k | 0})`; r.addColorStop(0, t(74)); r.addColorStop(.25, t(150)); r.addColorStop(.7, t(118)); r.addColorStop(1, t(46)); g.fillStyle = r; g.fillRect(0, y, w, 16); }
  g.fillStyle = "#34373a"; g.fillRect(0, h - 22, w, 22); g.fillStyle = "#c9a21c"; for (let x = -20; x < w; x += 44) { g.beginPath(); g.moveTo(x, h); g.lineTo(x + 22, h); g.lineTo(x + 40, h - 18); g.lineTo(x + 18, h - 18); g.fill(); }
  const x = w / 2 - 105, y = 170; g.fillStyle = "#b9b6ab"; g.fillRect(x, y, 210, 130); g.fillStyle = "#a02a22"; g.fillRect(x, y, 210, 34); g.textAlign = "center"; g.fillStyle = "#eee9dc"; g.font = "700 22px 'Apple SD Gothic Neo','Noto Sans KR',sans-serif"; g.fillText("영업 종료", w / 2, y + 25); g.fillStyle = "#25272a"; g.font = "600 18px 'Apple SD Gothic Neo','Noto Sans KR',sans-serif"; g.fillText("오늘 열차 운행이", w / 2, y + 66); g.fillText("모두 끝났습니다", w / 2, y + 92); g.font = "14px sans-serif"; g.fillText("Service has ended", w / 2, y + 117);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

export async function buildLevel(G) {
  const { world, renderer, player, cam, st, sfx, damage, $ } = G, S = await buildStreet(G);
  const parse = (b) => new GLTFLoader().parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), ""), [map, gunmanG, rusherG, carG] = await Promise.all([alleyGlb, gunmanGlb, rusherGlb, carGlb].map(parse)), SRC = { gunman: gunmanG, rusher: rusherG };
  world.background = new THREE.Color(0x0a0d14); world.fog = new THREE.FogExp2(new THREE.Color(0x1d1a1c), .016); renderer.toneMappingExposure = 1.1;
  const group = new THREE.Group(); group.add(S.group, map.scene); world.add(group);

  /* ---------- the station's painted backdrop starts at y = 13: move its edge to y = 23 ---------- */
  for (const o of [...S.city.children]) {
    if (!o.isMesh) continue; const p = o.position, g = o.geometry.parameters || {};
    if (g.depth > 9 && Math.abs(p.z + 18) < .2 && p.x < -5) o.removeFromParent();                                        // painted house where the alley now opens
    if (g.height === 45 && Math.abs(p.z + 35.5) < .1 && p.x > -5.2 && p.x < 11) {
      const w = g.width, geo = new THREE.PlaneGeometry(w, 35).rotateX(-Math.PI / 2), uv = geo.attributes.uv, q = geo.attributes.position, tile = p.y < -.1 ? 2 : 1.2; for (let i = 0; i < uv.count; i++) uv.setXY(i, (q.getX(i) + p.x) / tile, -(q.getZ(i) - 40.5) / tile); o.geometry = geo; p.z = -40.5;
    }
  }

  /* ---------- alley surfaces ---------- */
  const lm = new THREE.Texture(await createImageBitmap(new Blob([lmWebp], { type: "image/webp" }))); lm.flipY = false; lm.colorSpace = THREE.SRGBColorSpace; lm.channel = 1; lm.needsUpdate = true;
  const mats = {}, meshes = [...S.meshes], mine = [], lit = [], aniso = renderer.capabilities.getMaxAnisotropy(), glow = (r, g, b) => new THREE.MeshBasicMaterial({ color: new THREE.Color(r, g, b) });
  const vertexLight = (m) => {                                                                                            // small props carry their baked light per vertex in the _LM attribute
    m.onBeforeCompile = (s) => { s.vertexShader = "attribute vec3 _lm;\nvarying vec3 vLm;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\n vLm = _lm;"); s.fragmentShader = "varying vec3 vLm;\n" + s.fragmentShader.replace("#include <lights_fragment_maps>", "#include <lights_fragment_maps>\n irradiance += max(vLm, vec3(0.)) * PI;"); };
    m.customProgramCacheKey = () => "alleyLm"; return m;
  };
  map.scene.traverse((o) => {
    if (!o.isMesh) return; let m = o.material; const k = m.name, part = (o.parent?.name + o.name).match(/Props|Decals|Cables/)?.[0]; o.userData.mat = k;
    for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = aniso;
    if (part === "Cables") { o.material = mats.cable ??= new THREE.MeshBasicMaterial({ color: 0x08090b }); return; }
    if (part === "Decals") { m = vertexLight(m); m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; o.renderOrder = 1; o.material = mats.decal = m; lit.push(m); return; }
    if (part === "Props") { m = vertexLight(m); if (m.transparent && !/glass/.test(k)) { m.transparent = false; m.alphaTest = .5; m.depthWrite = true; m.side = THREE.DoubleSide; } o.material = mats[k] = m; lit.push(m); meshes.push(o); mine.push(o); return; }
    if (["paver", "asphalt", "granite", "steel"].includes(k)) { m = S.mats[k].clone(); m.name = k; }                      // same stone and road as the station side
    if (k === "sign") m = new THREE.MeshBasicMaterial({ map: m.map, color: 0xf2f2f2, toneMapped: false });
    else if (k === "lamp") m = glow(5, 4.8, 4.4); else if (k === "shoplamp") m = glow(4, 3.6, 3); else if (k === "warm") m = glow(9, 7.0, 4.6); else if (k === "redlamp") m = glow(6, .3, .2);
    else if (k === "glass") { m = new THREE.MeshStandardMaterial({ color: 0x9fb4b4, roughness: .04, transparent: true, opacity: .12, depthWrite: false, side: THREE.DoubleSide }); o.renderOrder = 2; lit.push(m); }
    else { m.lightMap = lm; m.lightMapIntensity = Math.PI * LM_SCALE; lit.push(m); o.receiveShadow = false; if (k === "leaf") m.side = THREE.DoubleSide; }
    if (m.map === undefined || k !== "glass") meshes.push(o); mine.push(o); o.material = mats[k] = m;
  });
  group.updateMatrixWorld(true);

  /* ---------- the supercar at the kerb (blender/build_supercar.py): stands at its place already, light baked per vertex ---------- */
  const car = { x: 5.78, y: 15.2, group: carG.scene, mats: {}, t: 0, beep: 0 };
  {
    const std = (color, roughness, metalness = 0, o = {}) => vertexLight(new THREE.MeshPhysicalMaterial({ color, roughness, metalness, ...o })), plate = () => { const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = 512; c.height = 108; g.fillStyle = "#e9e8e2"; g.fillRect(0, 0, 512, 108); g.strokeStyle = "#1b1c1e"; g.lineWidth = 5; g.strokeRect(6, 6, 500, 96); g.fillStyle = "#17181a"; g.textAlign = "center"; g.font = "700 76px 'Apple SD Gothic Neo','Noto Sans KR',sans-serif"; g.fillText("00빌 0012", 256, 82); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = aniso; return t; };
    const M_ = car.mats = {
      paint: std(TUNE.car.color, .42, .25, { clearcoat: 1, clearcoatRoughness: .04 }), gloss: std(0x0b0b0d, .16), matte: std(0x16171a, .6), carbon: std(0x1a1b1f, .3, .2, { clearcoat: 1, clearcoatRoughness: .1 }), inner: std(0x08080a, 1), seat: std(0x1d1c1c, .8), tire: std(0x131313, .92), rim: std(0x34363b, .3, .9), lip: std(0xc4c8ce, .2, 1), chrome: std(0xd6d8dc, .12, 1), disc: std(0x6c6e72, .4, .8), caliper: std(TUNE.car.color, .35), lens: std(0x1b2026, .08, .3),
      glass: std(0x0c1116, .03, 0, { transparent: true, opacity: .62, depthWrite: false }), plate: std(0xffffff, .5, 0, { map: plate() }), drl: glow(.9, 1.0, 1.15), tail: glow(1.3, .05, .03),
    };
    carG.scene.traverse((o) => { if (!o.isMesh) return; const k = o.material.name.replace(/\.\d+$/, ""); o.material = M_[k] || M_.matte; o.userData.mat = "car_" + k; if (k === "glass") o.renderOrder = 2; meshes.push(o); });
    const t = new THREE.Texture(await createImageBitmap(new Blob([carShadow], { type: "image/webp" }))); t.flipY = false; t.needsUpdate = true; const sh = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 7).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0, alphaMap: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); sh.position.set(car.x, -.145, -car.y); car.group.add(sh);
  }
  const alarm = () => { if (car.t > 0) return; car.t = TUNE.car.alarm; car.beep = 0; say("차 경보가 울립니다. 골목에서 누가 듣고 나옵니다.", 3); if (!quiet) for (const e of enemies) if (e.g === 0) e.wake(); };
  const updateCar = (dt) => { if (car.t <= 0) return; car.t -= dt; if ((car.beep -= dt) <= 0) { car.beep = .72; sfx.alarm(); } const on = car.t > 0 && car.t % .72 > .36, k = car.t <= 0 ? 1 : on ? 5 : .25; car.mats.drl.color.setRGB(.9 * k, 1.0 * k, 1.15 * k); car.mats.tail.color.setRGB(1.3 * k, .05 * k, .03 * k); };

  /* ---------- lamp glow and moths: cheap things that make night air visible ---------- */
  const halos = [], halo = (x, y, z, s, c, o) => { const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: G.softTex, color: c, opacity: o, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); h.position.set(x, z, -y); h.scale.setScalar(s); group.add(h); halos.push(h); return h; };
  const LAMPS = [[-9.9, 16.5, 5.8], [-17.75, 17.35, 5.8], [-26.7, 23.1, 5.8], [-26.05, 29.2, 5.8]]; for (const [x, y, z] of LAMPS) halo(x, y, z, 1.15, 0xffd9a0, .38);
  const moths = LAMPS.flatMap(([x, y, z], i) => [0, 1, 2].map((j) => ({ s: halo(x, y, z - .1, .035, 0xfff2d8, .9), x, y, z: z - .15, a: i * 2 + j * 2.1, v: 2 + j * .7 })));

  /* ---------- reflections: one probe per stretch of alley ---------- */
  const env = {}; {
    const w = new THREE.Scene(), pm = new THREE.PMREMGenerator(renderer), shot = (x, y, z) => pm.fromScene(w, 0, .05, 70, { size: 256, position: new V3(x, z, -y) }).texture; w.background = world.background; w.add(group); w.environment = S.env.street; w.environmentIntensity = .25;
    env.alley = shot(-15, 16.9, 1.5); env.end = shot(-26.4, 23.5, 1.5); env.car = shot(car.x, car.y, .9); w.remove(group); world.add(group); group.add(car.group); for (const m of Object.values(car.mats)) if (m.isMeshStandardMaterial) { m.envMap = env.car; m.envMapIntensity = .9; } for (const m of lit) if (m.isMeshStandardMaterial) { m.envMap = ["paver", "asphalt", "granite"].includes(m.name) ? S.env.street : env.alley; m.envMapIntensity = 1; }      // the wide road must not mirror the bright shop windows
    if (mats.mirror) { mats.mirror.envMap = env.alley; mats.mirror.lightMap = null; mats.mirror.color.setScalar(.9); }
  }

  const probe = (x, y, z) => { const w = new THREE.Scene(), pm = new THREE.PMREMGenerator(renderer), a = world.environment; w.background = world.background; w.add(group); w.environment = S.env.street; w.environmentIntensity = .25; const t = pm.fromScene(w, 0, .05, 40, { size: 256, position: new V3(x, z, -y) }).texture; w.remove(group); world.add(group); world.environment = a; return t; };

  /* ---------- heights and walls ---------- */
  const back = new THREE.Mesh(new THREE.PlaneGeometry(HALL.op * 2, 2.75), new THREE.MeshBasicMaterial({ map: shutterTexture(HALL.op * 2 / 2.75) })); back.position.set(0, FLOOR + 1.375, -(HALL.yp + .12)); back.rotation.y = Math.PI; back.userData.mat = "shutter"; world.add(back); back.updateMatrixWorld(); meshes.push(back);      // the last train has gone, so the way to the platform is shut
  const solids = [...S.solids, [-HALL.op, HALL.op, HALL.yp - .3, HALL.yp + .15, FLOOR, HALL.c], ...D.solids, [car.x - 1.0, car.x + 1.0, car.y - 2.2, car.y + 2.3, -.15, .95]], RUN = D.tr * D.nst, steps = Array.from({ length: D.nst }, (_, i) => [D.xw, D.xr, D.yt + i * D.tr, D.end, 0, (i + 1) * D.zt / D.nst]);
  const slabs = [...S.slabs, [-60, 60, 13, 60, -1, -.02], ...steps];
  const height = (x, y, feet) => (y < 13 || feet < -.6 ? S.height(x, y, feet) : x < D.xr + .3 && y > D.yt - D.tr ? M.clamp((y - D.yt + D.tr * .5) / RUN, 0, 1) * D.zt : x > S.street[1] + .2 ? -.15 : 0);
  /** push a circle out of every wall that is as high as the person; q = {x, y} is changed */
  function collide(q, feet, r0 = RAD) {
    if (feet < -.6) return S.collide(q, feet, solids, r0);
    if (q.x > D.xe) { q.x = Math.min(q.x, S.street[2] - r0); q.y = M.clamp(q.y, S.street[3] + .3, D.street[4] - r0); }
    for (let pass = 0; pass < 2; pass++) for (const [a, b, c, d, lo, hi] of solids) {
      if (feet + 1.6 < lo || feet + .32 > hi) continue; const dx = q.x - M.clamp(q.x, a, b), dy = q.y - M.clamp(q.y, c, d), r = Math.hypot(dx, dy); if (r >= r0) continue;
      if (r > 1e-5) { q.x += dx / r * (r0 - r); q.y += dy / r * (r0 - r); }
      else { const e = [q.x - a, b - q.x, q.y - c, d - q.y], i = e.indexOf(Math.min(...e)); if (i === 0) q.x = a - r0; else if (i === 1) q.x = b + r0; else if (i === 2) q.y = c - r0; else q.y = d + r0; }
    }
    return q;
  }
  const floorAt = (p) => height(p.x, -p.z, p.y < -.3 ? Math.min(p.y, -.7) : p.y), q = { x: 0, y: 0 };
  function move(p, v, dt) {
    const feet = p.y - EYE; q.x = p.x + v.x * dt; q.y = -(p.z + v.z * dt); collide(q, feet); S.tap(q.x, q.y, true); p.x = q.x; p.z = -q.y; p.y += (height(q.x, q.y, feet) + EYE - p.y) * (1 - Math.exp(-16 * dt));
  }
  const camRay = (o, d, max) => { const a = [o.x, -o.z, o.y], b = [d.x, -d.z, d.y]; let t = max; for (const s of solids) t = Math.min(t, boxT(a, b, s)); for (const s of slabs) t = Math.min(t, boxT(a, b, s)); return t < max ? t : null; };
  const los = new V3(), blocked = (a, b) => { los.copy(b).sub(a); const L = los.length(); return camRay(a, los.divideScalar(L), L) !== null; };

  /* ---------- villains: same models as on the train, with street manners ---------- */
  const people = [], tint = (g, t) => g.scene.traverse((o) => { if (!o.isMesh) return; const m = o.material, k = m.name.split("_")[1]; people.push(m); m.envMap = env.alley; m.envMapIntensity = 2.6; o.frustumCulled = false; if (Array.isArray(t[k])) m.color.setRGB(...t[k]); else if (t[k]) m.color.set(t[k]); if (k === "Hair" || k === "Brows") { m.transparent = false; m.alphaTest = k === "Hair" ? .42 : .25; m.side = THREE.DoubleSide; m.depthWrite = true; } if (m.map) m.map.anisotropy = 4; });
  tint(gunmanG, { Hair: 0x4a4440, Shoes: 0x2a1c18, Suit: [2.6, 2.7, 3.1] }); tint(rusherG, { Hair: 0x555555, Suit: [1.35, 1.4, 1.25] });
  const mat = (color, roughness, metalness = 0) => { const m = new THREE.MeshStandardMaterial({ color, roughness, metalness, envMap: env.alley }); m.envMapIntensity = 2; return m; }, dark = mat(0x101114, .75), chrome = mat(0xb9bcc0, .25, 1), wood = mat(0x4a2413, .45);
  const pistolSrc = G.pistol.clone(true); pistolSrc.traverse((o) => { o.visible = o.name !== "Shell"; if (o.isMesh) o.castShadow = false; }); pistolSrc.scale.setScalar(.01);
  function weapon(kind) {
    const g = new THREE.Group(), cyl = (r0, r1, h, y, m) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, 14), m); c.position.y = y; g.add(c); };
    if (kind === "gunman") { const p = pistolSrc.clone(true); p.rotation.y = Math.PI; p.position.set(0, .062, .030); g.add(p); }
    else { cyl(.011, .011, .20, 0, wood); const hk = new THREE.Mesh(new THREE.TorusGeometry(.035, .011, 8, 14, Math.PI), wood); hk.position.set(0, -.10, .035); hk.rotation.set(Math.PI, Math.PI / 2, 0); g.add(hk); cyl(.017, .032, .52, .38, dark); cyl(.034, .026, .05, .13, dark); cyl(.004, .008, .10, .69, chrome); }
    return g;
  }
  const blob = new THREE.MeshBasicMaterial({ map: G.softTex, color: 0x000000, transparent: true, opacity: .55, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3 }), blobG = new THREE.PlaneGeometry(1.15, 1.15).rotateX(-Math.PI / 2);
  const eFlash = new THREE.PointLight(0xffa64d, 0, 8, 1.7); world.add(eFlash); let eFlashT = 0;
  const enemies = [], pickups = [], tA = new V3(), tB = new V3(); let kills = 0, heads = 0, clock = 0, over = false, started = false, sayT = 0, titleT = 0, woke = 0, dryT = 0, place = "", quiet = false;

  /** where along PATH a point is: [segment, distance from the start] */
  const along = (x, y) => { let best = 1e9, s = 0, L = 0; for (let i = 0; i < PATH.length - 1; i++) { const [ax, ay] = PATH[i], [bx, by] = PATH[i + 1], l = Math.hypot(bx - ax, by - ay), t = M.clamp(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l / l, 0, 1), d = Math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)); if (d < best) { best = d; s = L + t * l; } L += l; } return s; };
  const at = (s) => { for (let i = 0; i < PATH.length - 1; i++) { const [ax, ay] = PATH[i], [bx, by] = PATH[i + 1], l = Math.hypot(bx - ax, by - ay); if (s <= l || i === PATH.length - 2) { const t = M.clamp(s / l, 0, 1); return [ax + (bx - ax) * t, ay + (by - ay) * t]; } s -= l; } };
  const HOME = along(TUNE.home.x, TUNE.home.y);

  class Enemy {
    constructor(kind, x, y, g) {
      this.kind = kind; this.cfg = TUNE[kind]; this.hp = this.cfg.hp; this.g = g; const s = SRC[kind]; this.obj = SkeletonUtils.clone(s.scene); this.scale = rnd(.97, 1.03); this.obj.scale.setScalar(this.scale); this.obj.position.set(x, height(x, y, 0), -y); if (y > D.yt) this.obj.position.y = height(x, y, 0); world.add(this.obj);
      this.mixer = new THREE.AnimationMixer(this.obj); this.acts = {}; for (const c of s.animations) this.acts[c.name] = this.mixer.clipAction(c); this.b = {}; this.obj.traverse((o) => { if (o.isBone || o.name === "weapon") this.b[o.name] = o; }); this.b.weapon.add(weapon(kind)); this.shade = new THREE.Mesh(blobG, blob); world.add(this.shade);
      Object.assign(this, { state: "wait", t: 0, cool: rnd(.5, 1), burst: 0, dead: false, flinch: 0, slide: new V3(), lt: rnd(0, .2), seen: 0, side: rnd(-1.1, 1.1) }); const a = along(x, y), [px, py] = at(Math.max(0, a - 2)); this.yaw = Math.atan2(px - x, -(py - y)); this.obj.rotation.y = this.yaw; this.play("Idle", .01); this.mixer.update(rnd(0, 1.5));
    }
    play(n, fade = .16, once = false, rate = 1) { const a = this.acts[n]; if (!a) return; if (this.cur === a && !once) { a.timeScale = rate; return; } a.reset(); a.timeScale = rate; a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat); a.clampWhenFinished = true; a.setEffectiveWeight(1); a.play(); if (this.cur && this.cur !== a) this.cur.crossFadeTo(a, fade, false); this.cur = a; }
    get pos() { return this.obj.position; }
    go(s) { this.state = s; this.t = 0; this.did = 0; }
    wake() { if (this.state === "wait") { this.go("come"); this.cool = rnd(.5, 1.1); } }
    face(a, dt, k = 8) { const d = ((a - this.yaw + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI; this.yaw += d * (1 - Math.exp(-k * dt)); this.obj.rotation.y = this.yaw; }
    /** straight at the player when there is a clear line, otherwise along the middle of the alley */
    chase(v, dt) {
      const p = this.pos, x = p.x, y = -p.z, px = player.pos.x, py = -player.pos.z; let tx = px, ty = py;
      const way = this.see ? null : store.route(x, y, px, py); if (way) [tx, ty] = way; else if (!this.see) { const a = along(x, y), b = along(px, py), [mx, my] = at(a + M.clamp(b - a, -2.2, 2.2)); if (Math.abs(b - a) > .8) { tx = mx; ty = my; } }
      const dx = tx - x, dy = ty - y, d = Math.hypot(dx, dy) || 1, u = { x: x + dx / d * v * this.scale * dt, y: y + dy / d * v * this.scale * dt };
      for (const e of enemies) if (e !== this && !e.dead) { const ex = u.x - e.pos.x, ey = u.y + e.pos.z, l = Math.hypot(ex, ey); if (l < .7 && l > .01) { u.x += ex / l * (.7 - l) * 6 * dt; u.y += ey / l * (.7 - l) * 6 * dt; } }
      const feet = p.y; collide(u, feet, .26); this.face(Math.atan2(dx, -dy), dt, 9); p.x = u.x; p.z = -u.y; p.y += (height(u.x, u.y, feet) - p.y) * (1 - Math.exp(-14 * dt));
    }
    hit(point, dir, part) {
      if (this.dead) return false; if (part === "head") heads++; for (const e of enemies) if (e.g === this.g) e.wake(); this.wake(); this.hp -= PART[part]; sfx.grunt(1); if (this.hp <= 0) { this.die(dir); return true; }
      if (this.state !== "swing" || part === "head") { this.play("Hit", .05, true); this.flinch = .36; if (this.state === "swing") this.go("come"); } return false;
    }
    die(dir) { this.dead = true; kills++; this.t = 0; this.play(dir.x * Math.sin(this.yaw) + dir.z * Math.cos(this.yaw) < 0 ? "DieBack" : "DieFwd", .08, true, 1.15); this.slide = dir.clone().setY(0).multiplyScalar(.9); if (this.kind === "gunman") drop("ammo", this.pos.x, -this.pos.z); else if (player.hp < 60) drop("drink", this.pos.x, -this.pos.z); }
    shoot() {
      const m = this.b.weapon.getWorldPosition(new V3()), to = cam.position, d = m.distanceTo(to), u = to.clone().sub(m).normalize(); m.addScaledVector(u, .14); this.play("Shoot", .03, true); sfx.enemyShot(d); eFlash.position.copy(m); eFlashT = .05;
      const f = new THREE.Sprite(new THREE.SpriteMaterial({ map: G.flashTex[Math.random() * 4 | 0], blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: new THREE.Color(4, 3.2, 2.4), rotation: rnd(0, 6) })); f.position.copy(m); f.scale.setScalar(.32); world.add(f); G.addSmoke({ m: f, scene: world, life: .05, t: 0, o: 1, grow: 0, v: new V3() });
      const cov = blocked(m, tB.copy(to).setY(to.y - .06)), p = M.clamp(.62 - d * .026 - player.vel.length() / 3 * .24 - player.crouch * .12, .08, .7) * TUNE.accuracy, land = !cov && Math.random() < p, end = to.clone(); if (land) end.y -= .12; else end.add(tA.set(rnd(-.5, .5), rnd(-.35, .4), 0)).addScaledVector(u, cov ? -.8 : 6); G.tracer(m, end);
      if (land) damage(this.cfg.dmg + rnd(-2, 3), this.pos); else if (!cov) sfx.whiz(); else sfx.ping(d, .3);
    }
    update(dt) {
      this.t += dt; const p = this.pos; this.shade.position.set(p.x, height(p.x, -p.z, p.y) + .015, p.z);
      if (this.dead) { if (this.t < 2) this.mixer.update(dt); if (this.t < 1.2) { q.x = p.x + this.slide.x * dt; q.y = -(p.z + this.slide.z * dt); collide(q, p.y, .26); p.x = q.x; p.z = -q.y; p.y = height(q.x, q.y, p.y); this.slide.multiplyScalar(Math.exp(-5 * dt)); } this.shade.visible = false; return; }
      const dx = player.pos.x - p.x, dz = player.pos.z - p.z, dist = Math.hypot(dx, dz), toP = Math.atan2(dx, dz), level = Math.abs(player.pos.y - EYE - p.y) < 1.1;
      if (quiet || this.state === "wait") { this.play("Idle"); this.mixer.update(dt); return; }
      if ((this.lt -= dt) <= 0) { this.lt = .2; this.see = !blocked(this.b.head.getWorldPosition(tA), cam.position); } this.seen = this.see ? this.seen + dt : 0;
      if (this.flinch > 0) this.flinch -= dt; else if (player.dead || over) this.play("Idle"); else this[this.kind](dt, dist, toP, level); this.mixer.update(dt);
    }
    gunman(dt, dist, toP) {
      if (this.state === "hold") {
        this.face(toP, dt); this.cool -= dt; if (!this.burst && this.cool < 1.6) this.play("Aim");
        if (this.cool <= 0 && this.seen > .2) { if (!this.burst) this.burst = 2 + (Math.random() * 2 | 0); this.shoot(); this.burst--; this.cool = this.burst ? .27 : rnd(1.1, 2.1); }
        if (!this.burst && ((!this.see && this.t > 1.2) || dist > 15)) this.go("come"); return;
      }
      if (this.seen > .15 && dist < 12.5) { this.go("hold"); this.cool = Math.max(this.cool, rnd(.4, .8)); this.burst = 0; return; } this.play("Run"); this.chase(this.cfg.run, dt);
    }
    rusher(dt, dist, toP, level) {
      if (this.state === "swing") { this.face(toP, dt, 5); if (!this.did && this.t > .40) { this.did = 1; sfx.swing(); if (dist < 1.75 && level) { sfx.thwack(); damage(this.cfg.dmg, this.pos, 2.2); } } if (this.t > .85) this.go("rest"); return; }
      if (this.state === "rest") { this.face(toP, dt); this.play("Idle"); if (this.t > .5) this.go("come"); return; }
      if (level && dist < 1.35) { this.go("swing"); this.play("Swing", .06, true); return; } this.play("Run"); this.chase(this.cfg.run, dt);
    }
  }

  /* ---------- pickups ---------- */
  const canM = mat(0xd9a21b, .3, .6), glowM = new THREE.MeshBasicMaterial({ color: 0xffe2a8, transparent: true, opacity: .5, map: G.softTex, depthWrite: false, blending: THREE.AdditiveBlending }), magSrc = G.pistol.getObjectByName("Magazine");
  function drop(kind, x, y, feet = y > D.yt ? 1 : 0) {
    const g = new THREE.Group(); let m; if (kind === "ammo") { m = new THREE.Group(); const c = magSrc.clone(true); c.traverse((o) => (o.visible = true)); c.position.set(0, 0, 0); c.scale.setScalar(.016); m.add(c); m.rotation.z = 1.5; } else m = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, .13, 20), canM);
    m.position.y = .16; g.add(m); const s = new THREE.Mesh(new THREE.PlaneGeometry(.7, .7), glowM); s.rotation.x = -Math.PI / 2; s.position.y = .02; g.add(s); g.position.set(x, height(x, y, feet), -y); world.add(g); pickups.push({ g, m, kind });
  }
  function updatePickups(dt) {
    for (let i = pickups.length; i--;) { const k = pickups[i]; k.m.rotation.y += dt * 2; if (Math.hypot(k.g.position.x - player.pos.x, k.g.position.z - player.pos.z) > .85 || Math.abs(k.g.position.y - player.pos.y + EYE) > 1.2 || player.dead) continue; if (k.kind === "drink" && player.hp >= 100) continue;
      if (k.kind === "ammo") { st.reserve += 24; say("탄약 24발을 챙겼습니다.", 1.8); } else { player.hp = Math.min(100, player.hp + 35); say("꿀물 한 캔. 체력이 회복됩니다.", 1.8); } sfx.pickup(); k.g.removeFromParent(); pickups.splice(i, 1); }
  }

  /* ---------- flow ---------- */
  const say = (t, sec = 4) => { $("#say").textContent = t; $("#say").style.opacity = 1; sayT = sec; };
  const title = (a, b) => { $("#stage b").textContent = a; $("#stage span").textContent = b; $("#stage").style.opacity = 1; titleT = 2.8; sfx.stage(); };
  const plan = () => [player.pos.x, -player.pos.z, player.pos.y - EYE];
  function where() { const [x, y, f] = plan(); return f < -.6 && y < 4 ? (y < HALL.gy ? "개찰구 안쪽" : y < STAIRS.ye ? "한빛역 대합실" : "2번 출구 계단") : y < 13 && x > D.xe ? "한빛역 앞 거리" : x > D.xe ? "한빛로12길 입구" : x > D.xr ? "한빛로12길" : store.inside(x, y) ? "한빛편의점" : y < D.yt ? "편의점 앞 골목" : "집 앞 계단"; }
  const aimRay = (o, d) => { const v = G.view?.() || cam; v.updateMatrixWorld(); o.setFromMatrixPosition(v.matrixWorld); d.set(0, 0, -1).transformDirection(v.matrixWorld); }, store = await buildStore({ D, parse, group, probe, solids, player, enemies, st, sfx, say, $, aimRay }); meshes.push(...store.meshes);
  function clear() { for (const e of enemies) { e.obj.removeFromParent(); e.shade.removeFromParent(); } enemies.length = 0; for (const k of pickups) k.g.removeFromParent(); pickups.length = 0; }
  const spawnAt = (x, y, feet, yaw) => { player.pos.set(x, feet + EYE, -y); player.vel.set(0, 0, 0); player.yaw = yaw; player.pitch = 0; };
  function reset() {
    clear(); store.reset(); kills = heads = clock = woke = 0; over = started = false; place = ""; if (car.t > 0) { car.t = 1e-6; updateCar(1); } TUNE.groups.forEach((g, i) => g.who.forEach(([k, x, y]) => enemies.push(new Enemy(k, x, y, i)))); for (const [k, x, y] of TUNE.supplies) drop(k, x, y);
    spawnAt(HALL.lanes[1] ? (HALL.lanes[1][0] + HALL.lanes[1][1]) / 2 : 0, HALL.gy - 2.3, FLOOR, 0);
  }
  const stats = () => `처치 ${kills}/${enemies.length}명 · 명중률 ${st.shots ? Math.min(100, Math.round(st.hits / st.shots * 100)) : 0}% · 머리 ${heads}발 · ${Math.floor(clock / 60)}분 ${Math.floor(clock % 60)}초`;
  function result(a, b, label) { $("#start h1").textContent = a; $("#start p").textContent = b; loops.stop(); G.stop(label); }
  function flow(dt) {
    const [x, y] = plan(); clock += dt; const now = where(); if (now !== place) { if (now === "한빛로12길 입구" && !woke) say("왼쪽 한빛로12길로 들어가면 집입니다."); place = now; }
    TUNE.groups.forEach((g, i) => { if (woke & (1 << i) || !g.gate(x, y)) return; woke |= 1 << i; if (quiet) return; for (const e of enemies) if (e.g === i) e.wake(); title(`한빛로12길 · ${i + 1}/${TUNE.groups.length}`, g.name); });
    if (Math.hypot(x - TUNE.home.x, y - TUNE.home.y) < .95 && !over) { over = true; sfx.chime(); setTimeout(() => result("무사히 귀가했습니다", stats(), "다시 하기"), 700); }
    if (player.dead && player.deadT > 1.8 && !over) { over = true; result("집에 못 갔습니다", stats(), "다시 도전"); }
    if (st.reserve + st.mag < 8 && !pickups.some((p) => p.kind === "ammo") && (dryT += dt) > 5) { dryT = 0; drop("ammo", ...at(Math.max(0, along(x, y) - 1.5))); }
  }

  /* ---------- shots ---------- */
  const ray = new THREE.Raycaster(), a = new V3(), b = new V3(), onRay = new V3(), onSeg = new V3();
  function raycast(o, d) {
    let best = null, bd = 1e9; ray.set(o, d); ray.far = 80;
    for (const e of enemies) { if (e.dead) continue; e.obj.updateMatrixWorld(true); for (const [n0, n1, r, part, up] of CAPS) { if (!e.b[n0] || !e.b[n1]) continue; e.b[n0].getWorldPosition(a); e.b[n1].getWorldPosition(b); if (up) { a.y += up * .4; b.y += up * 1.3; } const w = ray.ray.distanceSqToSegment(a, b, onRay, onSeg); if (w >= r * r) continue; const t = onRay.distanceTo(o) - Math.sqrt(r * r - w); if (t < bd && t > 0) { bd = t; best = { flesh: true, part, target: e, distance: t, point: o.clone().addScaledVector(d, t), normal: d.clone().negate() }; } } }
    const h = ray.intersectObjects(meshes, false)[0]; if (h && h.distance < bd) { const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (n.dot(d) > 0) n.negate(); const k = h.object.userData.mat; if (k.startsWith("car_")) alarm(); if (k === "goods") { store.shot(h.object.userData.goods, h.instanceId, d); n.copy(d).negate(); } return { point: h.point, normal: n, distance: h.distance, metal: S.metal.has(k) || /alu|bronze|gate|yellow|aircon|shutter|utility|manhole|mirror|car_/.test(k) }; } return best;
  }

  /* ---------- motion of the place itself ---------- */
  let T = 0, buzz = 4; const warm = mats.warm?.color.clone(), envNow = () => { const [x, y, f] = plan(); return f < -1.6 ? S.env.hall : y < 13 || x > D.xe - 1 ? S.env.street : x < D.xr - .5 && y > 18.5 ? env.end : env.alley; };
  function ambient(dt) {
    T += dt; S.flicker(dt); S.updateGates(dt); for (const m of moths) { const u = T * m.v + m.a; m.s.position.set(m.x + Math.sin(u) * .22 + Math.sin(u * 2.7) * .08, m.z + Math.sin(u * 1.7) * .14, -(m.y + Math.cos(u * 1.3) * .2)); }
    if ((buzz -= dt) < -6) buzz = rnd(.1, .3); const k = buzz > 0 && buzz < .3 && Math.random() < .5 ? .55 : 1; if (warm) mats.warm.color.copy(warm).multiplyScalar(k); for (let i = 0; i < 4; i++) halos[i].material.opacity = .38 * k;
    const e = envNow(); if (world.environment !== e) world.environment = G.vm.environment = e;
  }
  const level = {
    THREE, combat: true, env: S.env.street, envWorld: 1, envGun: 1.5, keyGun: 1.7, rimGun: 2.0, reserve: TUNE.reserve, get speed() { return level.fast || TUNE.speed * store.quick; }, meshes, mats, solids, slabs, S, D, TUNE, PATH, lm, mine, enemies, height, floorAt, move, raycast, camRay, spawnAt, where, reset, say, drop,
    get over() { return over; }, get quiet() { return quiet; }, set quiet(v) { quiet = v; }, get kills() { return kills; },
    car, store, ambient, update(dt) { ambient(dt); updateCar(dt); store.update(dt); for (const e of enemies) e.update(dt); updatePickups(dt); flow(dt); eFlashT -= dt; eFlash.intensity = eFlashT > 0 ? 12 : 0; if ((sayT -= dt) <= 0) $("#say").style.opacity = 0; if ((titleT -= dt) <= 0) $("#stage").style.opacity = 0; },
    onShot() { store.noise(); for (const e of enemies) if (!e.dead && e.state === "wait" && e.pos.distanceTo(player.pos) < 13 && player.pos.x < -3) e.wake(); },
    onPlay() { loops.train(true, .12); if (!started) { started = true; say("막차에서 내렸습니다. 2번 출구로 나가 집까지 걸어가세요.", 5); } $("#start h1").textContent = "일시정지"; $("#start p").textContent = "버튼을 누르면 이어집니다."; }, onPause() { loops.stop(); }, onDeath() { say("쓰러졌습니다…", 2); },
    restart() { G.resetGun(); reset(); },
    hud() { store.hud(); const [x, y, f] = plan(), left = Math.max(0, Math.round(f < -.6 || y < 6 ? HOME + Math.hypot(x, y - 6) : HOME - along(x, y))), n = enemies.filter((e) => !e.dead && e.state !== "wait").length; $("#hp i").style.width = player.hp + "%"; $("#hp i").style.background = player.hp < 35 ? "#e2402c" : "#dfe5e1"; $("#goal").textContent = `${where()} · 집까지 ${left} m${n ? ` · 빌런 ${n}명` : ""}`; },
  };
  reset(); renderer.compile(world, cam); return level;
}
