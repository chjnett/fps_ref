import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import glb from "../pistol.glb";
import { Spring, Spring3 } from "./spring.js";
import { sfx, unlockAudio } from "./audio.js";
import { createThirdPerson } from "./thirdperson.js";
import { buildLevel } from "level";                          // build.mjs points this at subway.js or range.js

const V3 = THREE.Vector3, $ = (s) => document.querySelector(s), rnd = (a, b) => a + Math.random() * (b - a);
const CM = 0.01;

/* ---------- weapon data: what a designer would tune ---------- */
const GUN = {
  mag: 20, reserve: 100, rpm: 560, auto: true,                // auto: keeps firing while the button is held
  kick: { back: 2.6, up: 2.3, side: 0.55, roll: 2.6 },       // gun impulse (spring velocity)
  view: { up: 0.55, side: 0.16, recover: 0.72 },             // camera climb in degrees, share that comes back
  autoAds: 1.1,                                                  // seconds the sights stay up after a shot
  spread: { hip: 0.55, ads: 0.05, perShot: 0.5, max: 2.6, decay: 5 },
  // animation events: seconds into the clip -> gameplay / sound
  events: {
    ReloadTac: [[0.03, "cloth"], [0.23, "magOut"], [0.86, "magTouch"], [1.02, "magIn"]],
    ReloadEmpty: [[0.03, "cloth"], [0.23, "magOut"], [0.86, "magTouch"], [1.02, "magIn"], [1.31, "slideRelease"]],
  },
};
const tune = { kick: 1, stiff: 1, view: 1, spread: 1 };

/* ---------- renderer, two scenes: world + viewmodel (own FOV, never clips into walls) ---------- */
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.autoClear = false;
document.body.prepend(renderer.domElement);

const world = new THREE.Scene(), vm = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(75, 1, 0.05, 120), vmCam = new THREE.PerspectiveCamera(52, 1, 0.01, 20);
const env = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.03).texture;
world.environment = vm.environment = env;
world.environmentIntensity = 0.28;
vm.environmentIntensity = 0.66;
let range;                                                       // the level; created once the pistol model is loaded
let tp; const stage = () => (tp?.on ? world : vm), held = () => (tp?.on ? tp.part : node);      // third person: gun effects live in the world and start at the character's pistol

const rigLight = new THREE.Group(); vm.add(rigLight);          // key light travels with the camera
const key = new THREE.DirectionalLight(0xfff1e0, 3.6); key.position.set(-0.75, 0.62, 0.12);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 3; key.shadow.bias = -0.0004; key.shadow.normalBias = 0.0006;
Object.assign(key.shadow.camera, { left: -.28, right: .28, top: .28, bottom: -.28, near: .1, far: 2.2 });
const rim = new THREE.DirectionalLight(0x9fc4ff, 3.2); rim.position.set(0.8, 0.35, -0.7);
rigLight.add(key, key.target, rim, rim.target); key.target.position.set(0.05, -0.05, -0.47);
const flashVM = new THREE.PointLight(0xffb060, 0, 1.6, 2), flashW = new THREE.PointLight(0xffa64d, 0, 14, 1.6);
vm.add(flashVM); world.add(flashW);

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  cam.aspect = vmCam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); vmCam.updateProjectionMatrix();
}
addEventListener("resize", resize); resize();

/* ---------- state ---------- */
const player = { pos: new V3(0, 1.62, 1.2), vel: new V3(), yaw: 0, pitch: 0, bob: 0, hp: 100, dead: false, crouch: 0, wantCrouch: false, run: 0, deadT: 0 };
const RUN = 1.6;                                                // sprint speed as a multiple of walking speed
const st = { chamber: 1, mag: GUN.mag, reserve: GUN.reserve, busy: null, nextShot: 0, ads: 0, wantAds: false, heat: 0, slow: false, away: false, holster: 0, inspect: 0, wantInspect: false, time: 0, shots: 0, hits: 0 };
const keys = new Set();
const kickPos = new Spring3(210, 17), kickRot = new Spring3(230, 15), viewPunch = new Spring3(260, 22), jolt = new Spring3(260, 18), sway = new Spring3(120, 16);
const climb = { p: 0, y: 0 };                                  // recoverable part of view recoil

/* ---------- weapon ---------- */
const holder = new THREE.Group(), gun = new THREE.Group(); holder.add(gun); vm.add(holder);
let mixer, clips = {}, node = {}, current, shellSrc, magSrc;
const pools = { shells: [], mags: [], smoke: [], sparks: [], tracers: [], decals: [] };

function play(name, fade = 0) {
  const a = clips[name]; a.reset(); a.setLoop(name === "Idle" ? THREE.LoopRepeat : THREE.LoopOnce); a.clampWhenFinished = true;
  a.setEffectiveWeight(1); a.play();
  if (current && current !== a) { if (fade) current.crossFadeTo(a, fade, false); else current.stop(); }
  current = a; return a;
}

/** put the gun away or take it out; st.holster runs from 0 (in the hands) to 1 (out of sight) */
function holster(v = !st.away) {
  if (player.dead || st.busy || v === st.away) return; st.away = v; st.wantInspect = false; if (v) { st.wantAds = st.trigger = false; st.autoAds = 0; } sfx.cloth();
}

function fire() {
  if (player.dead || range.over) return;
  if (st.away) holster(false); if (st.holster > .12) return;      // a click with the gun away takes it out first
  if (st.busy || st.time < st.nextShot) return;
  if (!st.chamber) { st.nextShot = st.time + 0.2; sfx.dry(); return st.reserve > 0 ? reload() : 0; }
  st.wantInspect = false;
  st.nextShot = st.time + 60 / GUN.rpm;
  st.shots++;
  if (st.mag > 0) st.mag--; else st.chamber = 0;
  node.Round.visible = st.mag > 0;
  play(st.chamber ? "Fire" : "FireLast");
  sfx.shot(!st.chamber);

  // ---- recoil: impulses into springs, so rapid fire stacks up by itself
  const k = tune.kick * (1 - st.ads * 0.42), s = rnd(-1, 1), K = GUN.kick;
  kickPos.push(s * 0.06 * k, 0.16 * k, K.back * k * 0.42);
  kickRot.push(K.up * k, s * K.side * k, -Math.sign(s || 1) * rnd(.5, 1) * K.roll * k * 0.5);
  viewPunch.push(0.16 * tune.view, s * 0.05 * tune.view, s * 0.12 * tune.view);
  const up = THREE.MathUtils.degToRad(GUN.view.up * rnd(.85, 1.15) * tune.view), sd = THREE.MathUtils.degToRad(GUN.view.side * s * tune.view);
  player.pitch += up; player.yaw += sd;
  climb.p += up * GUN.view.recover; climb.y += sd * GUN.view.recover;

  // ---- hitscan from the camera centre, spread grows while firing
  const base = THREE.MathUtils.lerp(GUN.spread.hip, GUN.spread.ads, st.ads) + st.heat * (1 - st.ads * .6);
  const ang = THREE.MathUtils.degToRad(base * tune.spread) * Math.sqrt(Math.random()), th = Math.random() * Math.PI * 2;
  st.heat = Math.min(GUN.spread.max, st.heat + GUN.spread.perShot);
  const dir = new V3(Math.tan(ang) * Math.cos(th), Math.tan(ang) * Math.sin(th), -1).normalize().applyQuaternion(cam.quaternion);
  const from = tp?.on ? tp.shotFrom(dir) : cam.position, hit = range.raycast(from, dir);
  const muzzle = held().socket_muzzle.getWorldPosition(new V3());
  if (hit) { impact(hit, dir); tracer(muzzle, hit.point); }
  range.onShot?.();

  flash(muzzle); smoke(muzzle, dir); eject();
}

function reload() {
  if (player.dead) return; if (st.away) return holster(false); if (st.holster > .12) return;
  if (st.busy || st.reserve <= 0 || st.mag === GUN.mag) return;
  st.wantInspect = false;
  const name = st.chamber ? "ReloadTac" : "ReloadEmpty";
  play(name, 0.06);
  st.busy = { name, t: 0, i: 0 };
}

const onEvent = {
  cloth: () => sfx.cloth(),
  magOut() { sfx.magOut(); jolt.push(0.25, 0, 0.3); dropMag(); node.Magazine.visible = node.Round.visible = false; },
  magTouch: () => { sfx.magTouch(); jolt.push(0.12, 0.1, 0); },
  magIn() {
    sfx.magIn(); jolt.push(0.55, 0.12, -0.25); viewPunch.push(0.05, 0, 0.03);
    const need = Math.min(GUN.mag - st.mag, st.reserve); st.mag += need; st.reserve -= need;
  },
  slideRelease() { sfx.slide(); jolt.push(-0.45, 0, -0.35); viewPunch.push(-0.05, 0, 0.02); st.chamber = 1; st.mag--; },
};

/* ---------- effects ---------- */
function radialTex(draw, n = 128) { const c = document.createElement("canvas"); c.width = c.height = n; draw(c.getContext("2d"), n); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const softTex = radialTex((g, n) => { const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(.4, "rgba(255,255,255,.45)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, n, n); });
const flashTex = [0, 1, 2, 3].map(() => radialTex((g, n) => {
  g.translate(n / 2, n / 2); g.globalCompositeOperation = "lighter";
  const spikes = 5 + (Math.random() * 3 | 0), off = Math.random() * 6.28;
  for (let i = 0; i < spikes; i++) {
    const a = off + i / spikes * 6.283 + rnd(-.25, .25), L = n * rnd(.26, .49), w = n * rnd(.03, .075);
    g.save(); g.rotate(a); const r = g.createLinearGradient(0, 0, L, 0);
    r.addColorStop(0, "rgba(255,236,190,.95)"); r.addColorStop(.35, "rgba(255,170,70,.65)"); r.addColorStop(1, "rgba(255,80,10,0)");
    g.fillStyle = r; g.beginPath(); g.moveTo(0, -w); g.quadraticCurveTo(L * .5, -w * .9, L, 0); g.quadraticCurveTo(L * .5, w * .9, 0, w); g.fill(); g.restore();
  }
  const r = g.createRadialGradient(0, 0, 0, 0, 0, n * .24); r.addColorStop(0, "rgba(255,255,245,1)"); r.addColorStop(.45, "rgba(255,200,110,.7)"); r.addColorStop(1, "rgba(255,110,20,0)");
  g.fillStyle = r; g.fillRect(-n / 2, -n / 2, n, n);
}, 256));
const flashSprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: flashTex[0], blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: new THREE.Color(5, 4.2, 3.4) }));
flashSprite.visible = false; vm.add(flashSprite);
let flashT = 0;
function flash(p) {
  flashSprite.position.copy(p); flashSprite.material.map = flashTex[Math.random() * 4 | 0]; flashSprite.material.rotation = Math.random() * 6.28;
  stage().add(flashSprite); flashSprite.scale.setScalar(rnd(.13, .19) * (tp?.on ? 1.7 : 1)); flashT = 0.045; flashVM.position.copy(p); flashW.position.copy(p);
}
function smoke(p, dir) {
  for (let i = 0; i < 4; i++) {
    const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, transparent: true, depthWrite: false, opacity: .10, color: 0xb9b4ac }));
    m.position.copy(p); m.scale.setScalar(.02); stage().add(m);
    pools.smoke.push({ m, scene: stage(), life: rnd(.35, .8), t: 0, o: .10, grow: rnd(.12, .24), v: dir.clone().multiplyScalar(rnd(.15, .9)).add(new V3(rnd(-.06, .06), rnd(.05, .2), rnd(-.06, .06))) });
  }
}
const tracerGeo = new THREE.CylinderGeometry(.004, .004, 1, 5).rotateX(Math.PI / 2), tracerMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(6, 3.6, 1.6), transparent: true, opacity: .75, blending: THREE.AdditiveBlending, depthWrite: false });
function tracer(a, b) { const m = new THREE.Mesh(tracerGeo, tracerMat); const d = b.clone().sub(a), L = d.length(); m.lookAt(d); m.scale.z = Math.min(2.2, L * .5); world.add(m); pools.tracers.push({ m, a: a.clone(), d: d.normalize(), L, s: 0 }); }
const holeTex = radialTex((g, n) => { const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); r.addColorStop(0, "rgba(6,6,6,1)"); r.addColorStop(.3, "rgba(12,12,12,.95)"); r.addColorStop(.42, "rgba(120,115,108,.55)"); r.addColorStop(1, "rgba(90,86,80,0)"); g.fillStyle = r; g.fillRect(0, 0, n, n); }, 64);
const holeMat = new THREE.MeshStandardMaterial({ map: holeTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, roughness: 1 }), holeGeo = new THREE.PlaneGeometry(.05, .05);
const sparkGeo = new THREE.BoxGeometry(.006, .006, .05), sparkMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(7, 3.4, 1) });
function hitmark(kill, head) { const e = $("#hit"); e.style.transition = "none"; e.style.opacity = 1; e.style.filter = kill ? "hue-rotate(0) sepia(1) saturate(12) hue-rotate(-35deg)" : head ? "sepia(1) saturate(6)" : ""; e.style.transform = `scale(${kill ? 1.5 : 1})`; requestAnimationFrame(() => { e.style.transition = "opacity .3s"; e.style.opacity = 0; }); }
function impact(h, dir) {
  const n = h.normal, refl = dir.clone().reflect(n);
  if (h.popped) { st.hits++; hitmark(); return; }
  if (h.flesh) {                                                  // person: small dark puff, no decal, no sparks
    st.hits++; const kill = h.target.hit(h.point, dir, h.part); hitmark(kill, h.part === "head"); sfx.flesh(h.distance);
    for (let i = 0; i < 3; i++) { const c = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, transparent: true, depthWrite: false, opacity: .55, color: 0x4a0d0a })); c.position.copy(h.point); c.scale.setScalar(rnd(.05, .10)); world.add(c); pools.smoke.push({ m: c, scene: world, life: rnd(.25, .45), t: 0, o: .55, grow: rnd(.3, .6), v: refl.clone().multiplyScalar(rnd(.1, .6)).add(new V3(rnd(-.3, .3), rnd(0, .4), rnd(-.3, .3))) }); }
    return;
  }
  if (h.target) { st.hits++; h.target.hit(h.point); sfx.ping(h.distance); hitmark(); }
  else if (h.metal) sfx.ping(h.distance * .5, .35); else sfx.thud(h.distance);
  const d = new THREE.Mesh(holeGeo, holeMat); if (h.deflected) d.visible = false; d.position.copy(h.point).addScaledVector(n, .003); d.lookAt(h.point.clone().add(n)); d.rotateZ(Math.random() * 6);
  if (h.target) h.target.pivot.attach(d); else world.add(d);
  pools.decals.push(d); if (pools.decals.length > 80) pools.decals.shift().removeFromParent();
  for (let i = 0; i < (h.target || h.metal ? 12 : 5); i++) { const m = new THREE.Mesh(sparkGeo, sparkMat); m.position.copy(h.point); world.add(m); pools.sparks.push({ m, t: 0, life: rnd(.12, .4), v: refl.clone().multiplyScalar(rnd(1, 5)).add(new V3(rnd(-3, 3), rnd(-1, 4), rnd(-2, 3))) }); }
  const c = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, transparent: true, depthWrite: false, opacity: .4, color: h.target ? 0x9a9ea3 : 0xaaa49a })); c.position.copy(h.point).addScaledVector(n, .05); c.scale.setScalar(.08); world.add(c);
  pools.smoke.push({ m: c, scene: world, life: .55, t: 0, o: .4, grow: .7, v: n.clone().multiplyScalar(.5) });
}
/* tumbling props: spent brass and dropped magazines */
function toss(src, p, q, v, w, life, clink, r) { const m = src.clone(); m.visible = true; m.traverse((c) => (c.visible = true)); m.position.copy(p); m.quaternion.copy(q); m.scale.setScalar(CM); stage().add(m); pools.shells.push({ m, v, w, t: 0, life, clink, r }); }
function eject() {
  const q = holder.getWorldQuaternion(new THREE.Quaternion()), p = held().socket_eject.getWorldPosition(new V3());
  const v = new V3(rnd(1.25, 1.8), rnd(1.3, 1.9), rnd(.1, .55)).applyQuaternion(cam.quaternion).add(player.vel);
  toss(shellSrc, p, q, v, new V3(rnd(-26, 26), rnd(-30, 30), rnd(-14, 14)), 3, "shell", .006);
}
function dropMag() {
  const q = held().Magazine.getWorldQuaternion(new THREE.Quaternion()), p = held().Magazine.getWorldPosition(new V3());
  toss(magSrc, p, q, new V3(-.12, -.9, .05).applyQuaternion(cam.quaternion).add(player.vel), new V3(rnd(-1, 2), rnd(-1, 1), rnd(-2, 2)), 5, "mag", .02);
}
const dq = new THREE.Quaternion(), ax = new V3();
function updateFx(dt) {
  flashT -= dt; const on = flashT > 0; flashSprite.visible = on; flashVM.intensity = on ? 1.5 : 0; flashW.intensity = on ? 16 : 0;
  pools.smoke = pools.smoke.filter((s) => { s.t += dt; const k = s.t / s.life; if (k >= 1) { s.m.removeFromParent(); s.m.material.dispose(); return false; } s.v.multiplyScalar(1 - 3 * dt); s.m.position.addScaledVector(s.v, dt); s.m.scale.addScalar(s.grow * dt); s.m.material.opacity = s.o * (1 - k) ** 1.5; return true; });
  pools.sparks = pools.sparks.filter((s) => { s.t += dt; if (s.t > s.life) { s.m.removeFromParent(); return false; } s.v.y -= 9.8 * dt; s.m.position.addScaledVector(s.v, dt); s.m.lookAt(ax.copy(s.m.position).add(s.v)); s.m.scale.setScalar(1 - s.t / s.life); return true; });
  pools.tracers = pools.tracers.filter((s) => { s.s += 160 * dt; if (s.s > s.L) { s.m.removeFromParent(); return false; } s.m.position.copy(s.a).addScaledVector(s.d, s.s); return true; });
  pools.shells = pools.shells.filter((s) => {
    s.t += dt; if (s.t > s.life) { s.m.removeFromParent(); return false; }
    s.v.y -= 9.8 * dt; s.m.position.addScaledVector(s.v, dt);
    const sp = s.w.length(); if (sp > .01) s.m.quaternion.premultiply(dq.setFromAxisAngle(ax.copy(s.w).divideScalar(sp), sp * dt));
    const gy = (range.floorAt?.(s.m.position) ?? 0) + s.r;                 // levels with stairs report their own ground height
    if (s.m.position.y < gy && s.v.y < 0) { s.m.position.y = gy; if (s.v.y < -.5) sfx[s.clink](Math.min(1, -s.v.y / 4)); s.v.y *= -.34; s.v.x *= .55; s.v.z *= .55; s.w.multiplyScalar(.45); if (Math.abs(s.v.y) < .25) { s.v.set(0, 0, 0); s.w.set(0, 0, 0); } }
    return true;
  });
}

/* ---------- being hit ---------- */
function damage(n, from, shake = 1) {
  if (player.dead || range.over) return; player.hp = Math.max(0, player.hp - n); player.lastHit = st.time; sfx.hurt();
  viewPunch.push(rnd(-.5, .5) * shake, rnd(-.4, .4) * shake, rnd(-.8, .8) * shake); jolt.push(rnd(-.3, .3), rnd(-.2, .2), rnd(-.6, .6));
  const v = $("#hurt"); if (v) { v.style.transition = "none"; v.style.opacity = Math.min(1, .45 + n / 40); requestAnimationFrame(() => { v.style.transition = "opacity .9s"; v.style.opacity = 0; }); }
  if (from) { const a = Math.atan2(from.x - player.pos.x, from.z - player.pos.z) - player.yaw, d = $("#dir"); if (d) { d.style.transition = "none"; d.style.opacity = 1; d.style.transform = `rotate(${180 - a * 57.3}deg)`; requestAnimationFrame(() => { d.style.transition = "opacity 1.1s"; d.style.opacity = 0; }); } }
  if (player.hp <= 0) { player.dead = true; player.deadT = 0; keys.clear(); st.wantAds = st.trigger = false; range.onDeath?.(); }
}

/* ---------- per-frame ---------- */
const HIP = new V3(0.074, -0.062, -0.385), INSPECT = new V3(0.0, -0.012, -0.47), sight = new V3();
const e = new THREE.Euler(0, 0, 0, "YXZ"), look = { x: 0, y: 0 };
// narrow windows: widen vertical FOV so the gun never leaves the frame horizontally
const fit = (v) => { const a = innerWidth / innerHeight; return a >= 1.35 ? v : THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(v / 2)) * 1.35 / a)); };
function step(dt, rdt) {
  st.time += dt;
  if (player.dead) { player.deadT += dt; keys.clear(); }
  /* movement */
  const f = (keys.has("KeyW") ? 1 : 0) - (keys.has("KeyS") ? 1 : 0), r = (keys.has("KeyD") ? 1 : 0) - (keys.has("KeyA") ? 1 : 0);
  /* hold Shift to run: forwards only; aiming, firing or crouching goes back to a walk (in the developer fly mode Shift means "down") */
  const run = f > 0 && (keys.has("ShiftLeft") || keys.has("ShiftRight")) && !player.wantCrouch && !st.wantAds && !(st.autoAds > 0) && !range.fast;
  player.run += ((run ? 1 : 0) - player.run) * (1 - Math.exp(-9 * dt));
  const wish = new V3(r, 0, -f); if (wish.lengthSq()) wish.normalize().multiplyScalar((range.speed || 2.6) * (1 - st.ads * .45) * (1 - player.crouch * .45) * (run ? RUN : 1)).applyAxisAngle(ax.set(0, 1, 0), player.yaw);
  player.vel.lerp(wish, 1 - Math.exp(-10 * dt)); range.move(player.pos, player.vel, dt);
  player.crouch += ((player.wantCrouch ? 1 : 0) - player.crouch) * (1 - Math.exp(-13 * dt));
  const sp = player.vel.length() / 2.6; player.bob += dt * 9.5 * sp * (1 - player.run * .25);

  /* recoil recovery: give back most of the climb, the rest is the player's job */
  if (st.time > st.nextShot + .02) { const g = 1 - Math.exp(-7 * dt), p = climb.p * g, y = climb.y * g; player.pitch -= p; player.yaw -= y; climb.p -= p; climb.y -= y; }
  st.heat = Math.max(0, st.heat - GUN.spread.decay * dt * (st.time > st.nextShot ? 1 : .25));
  if (st.trigger && GUN.auto) { st.autoAds = GUN.autoAds; if (st.time >= st.nextShot) fire(); }
  st.autoAds = Math.max(0, (st.autoAds || 0) - dt); const tgt = (st.wantAds || st.autoAds > 0) && !st.busy && !player.dead && st.holster < .3 ? 1 : 0;                                                         // firing raises the sights by itself
  st.ads += (tgt - st.ads) * (1 - Math.exp(-15 * dt));
  st.holster = THREE.MathUtils.clamp(st.holster + (st.away ? dt : -dt) / .32, 0, 1);
  st.inspect += ((st.wantInspect && !st.busy ? 1 : 0) - st.inspect) * (1 - Math.exp(-6 * dt));

  for (const s of [kickPos, kickRot]) s.k = tune.stiff;
  kickPos.step(dt); kickRot.step(dt); viewPunch.step(dt); jolt.step(dt);
  sway.push(-look.y * .0011 * 60 * rdt, -look.x * .0011 * 60 * rdt, -look.x * .0016 * 60 * rdt); look.x *= .6; look.y *= .6; sway.step(rdt);

  /* camera */
  const bobY = Math.sin(player.bob * 2) * .012 * sp, bobX = Math.cos(player.bob) * .010 * sp;
  const dk = player.dead ? Math.min(1, player.deadT / .7) ** 2 : 0, tr = range.sway || { x: 0, y: 0, r: 0 };
  cam.position.copy(player.pos); cam.position.y += bobY - player.crouch * .58 - dk * (1.25 - player.crouch * .58) + tr.y; cam.position.x += tr.x;
  cam.quaternion.setFromEuler(e.set(player.pitch + viewPunch.x.p * .25, player.yaw + viewPunch.y.p * .25, viewPunch.z.p * .25 + tr.r + dk * .9));
  cam.fov = fit(75 - 20 * st.ads + 6 * player.run); cam.updateProjectionMatrix(); vmCam.fov = fit(38 - 8 * st.ads); vmCam.updateProjectionMatrix();
  vmCam.position.copy(cam.position); vmCam.quaternion.copy(cam.quaternion); rigLight.position.copy(cam.position); rigLight.quaternion.copy(cam.quaternion);

  /* viewmodel = base pose + ADS + inspect + sway + bob + recoil springs */
  holder.position.copy(cam.position); holder.quaternion.copy(cam.quaternion);
  const free = 1 - st.ads * .88, idle = Math.sin(st.time * 1.5) * .0012 * free, ins = st.inspect * st.inspect * (3 - 2 * st.inspect);
  const adsPos = sight.set(0, -1.97 * CM, -.44);
  gun.position.lerpVectors(HIP, adsPos, st.ads).lerp(INSPECT, ins);
  gun.position.x += bobX * .55 * free + kickPos.x.p * .1 + sway.y.p * .05 * free;
  gun.position.y += idle - Math.abs(Math.sin(player.bob)) * .006 * sp * free + kickPos.y.p * .07 * (1 - st.ads * .6) + jolt.y.p * .1;
  gun.position.z += kickPos.z.p * .55 + jolt.z.p * .1; const hol = st.holster * st.holster * (3 - 2 * st.holster); gun.position.y -= dk * .35 + player.run * .03 + hol * .42; holder.visible = st.holster < 1;
  const t = st.time;
  gun.rotation.set(
    kickRot.x.p * .62 * (1 - st.ads * .45) + sway.x.p * free + jolt.x.p * .5 + ins * (.12 + Math.sin(t * .7) * .28) - hol * .9,
    .028 * (1 - st.ads) + kickRot.y.p * .5 + sway.y.p * free + ins * (1.15 + Math.sin(t * .55) * 1.35),
    kickRot.z.p * .3 + sway.z.p * free + ins * .12, "YXZ");

  /* animation + its events */
  if (mixer) {
    mixer.update(dt);
    if (st.busy) {
      const b = st.busy, ev = GUN.events[b.name]; b.t += dt;
      while (b.i < ev.length && b.t >= ev[b.i][0]) onEvent[ev[b.i++][1]]();
      if (b.i >= 2 && b.t > .5 && !node.Magazine.visible) node.Magazine.visible = node.Round.visible = true;
      if (b.t >= clips[b.name].getClip().duration) { st.busy = null; node.Round.visible = st.mag > 0; play("Idle"); }
    }
  }
  holder.updateMatrixWorld(true);
  range.update(dt); updateFx(dt); tp?.tick(dt);
}
function hud() {
  const n = st.mag + st.chamber, b = $("#ammo b"); $("#ammo").style.opacity = st.away ? .35 : 1; b.textContent = n; b.className = n <= 4 ? "low" : ""; $("#ammo span").textContent = "/ " + st.reserve;
  const gap = 5 + ((tp?.on ? THREE.MathUtils.lerp(GUN.spread.hip, GUN.spread.ads, st.ads) : GUN.spread.hip) + st.heat) * tune.spread * 9 + player.vel.length() * 2, c = $("#cross").children;
  c[0].style.left = gap + "px"; c[1].style.left = -gap - 8 + "px"; c[2].style.top = gap + "px"; c[3].style.top = -gap - 8 + "px";
  $("#cross").style.opacity = st.busy || (!tp?.on && (st.ads > .4 || st.inspect > .2)) ? 0 : st.away ? .35 : .9; $("#slow").style.opacity = st.slow ? 1 : 0; range.hud?.();
}
function draw() {
  if (tp?.on) { tp.fresh(); renderer.clear(); renderer.render(world, tp.cam); return; }
  renderer.clear(); renderer.render(world, cam); renderer.clearDepth(); renderer.render(vm, vmCam);
}
let last = performance.now(), paused = false;
function loop(now) {
  requestAnimationFrame(loop); const rdt = Math.min(.05, (now - last) / 1000); last = now; if (paused) return;
  if (range.combat && !playing) { range.ambient(rdt); draw(); return; }
  const dt = rdt * (st.slow ? .12 : 1), n = Math.max(1, Math.ceil(dt / .008)); for (let i = 0; i < n; i++) step(dt / n, rdt / n);
  hud(); draw();
}

/* ---------- input ---------- */
let playing = false;
const canvas = renderer.domElement, start = $("#start"), form = $("#tune");
const lock = () => { try { canvas.requestPointerLock()?.catch?.(() => {}); } catch {} };
start.addEventListener("click", () => { unlockAudio(); if (range.over || player.dead) range.restart(); playing = true; range.onPlay?.(); start.hidden = true; document.activeElement?.blur(); lock(); });
document.addEventListener("pointerlockchange", () => { if (!document.pointerLockElement && playing && form.hidden) { playing = false; start.hidden = false; start.querySelector("button").textContent = "계속하기"; keys.clear(); st.wantAds = st.trigger = false; range.onPause?.(); } });
addEventListener("mousemove", (ev) => {
  if (!playing || !form.hidden) return; const s = .0021 * (1 - st.ads * .45);
  player.yaw -= ev.movementX * s; player.pitch = THREE.MathUtils.clamp(player.pitch - ev.movementY * s, -1.35, 1.35); look.x += ev.movementX; look.y += ev.movementY;
  if (ev.movementY > 0) climb.p = Math.max(0, climb.p - ev.movementY * s);       // manual compensation counts as recovery
});
canvas.addEventListener("mousedown", (ev) => { if (!playing) return; if (ev.button === 0) { st.trigger = true; st.autoAds = GUN.autoAds; fire(); } if (ev.button === 2) { holster(false); st.wantAds = true; } });
addEventListener("blur", () => { st.trigger = false; });
addEventListener("mouseup", (ev) => { if (ev.button === 0) st.trigger = false; if (ev.button === 2) st.wantAds = false; });
addEventListener("contextmenu", (ev) => ev.preventDefault());
addEventListener("keydown", (ev) => {
  if (ev.code === "Tab") { ev.preventDefault(); if (!playing) return; form.hidden = !form.hidden; if (form.hidden) lock(); else document.exitPointerLock?.(); return; }
  if (!playing || ev.repeat) return; keys.add(ev.code);
  if (ev.code === "KeyR") reload(); if (ev.code === "KeyF") st.slow = !st.slow; if (ev.code === "KeyB") holster(); if (ev.code === "KeyQ") { if (st.away) holster(false); else st.wantInspect = !st.wantInspect; } if (ev.code.startsWith("Shift")) player.wantCrouch = false; if (ev.code === "KeyC") player.wantCrouch = !player.wantCrouch; if (ev.code === "KeyV") tp?.toggle();
});
addEventListener("keyup", (ev) => keys.delete(ev.code)); addEventListener("blur", () => keys.clear());
form.addEventListener("submit", (ev) => ev.preventDefault());
const sync = () => { for (const i of form.querySelectorAll("input")) { tune[i.name] = +i.value; i.parentElement.querySelector("output").textContent = (+i.value).toFixed(2) + "×"; } };
form.addEventListener("input", sync); sync();

/* ---------- load ---------- */
new GLTFLoader().parse(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), "", async (g) => {
  g.scene.traverse((o) => {
    node[o.name] = o;
    if (o.isMesh) {
      o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const m = o.material;
      if (m.roughnessMap) { m.aoMap = m.roughnessMap; m.aoMapIntensity = .9; }
      for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    }
  });
  node.socket_muzzle.position.set(0, 15.9, 4.7); node.socket_eject.position.set(1, 4.4, 5.4);      // exported at the gun's origin by mistake; cm from the root bone
  shellSrc = node.Shell; shellSrc.removeFromParent(); magSrc = node.Magazine;
  g.scene.scale.setScalar(CM); gun.add(g.scene);
  mixer = new THREE.AnimationMixer(g.scene); for (const c of g.animations) clips[c.name] = mixer.clipAction(c);
  play("Idle");
  const stop = (label) => { playing = false; document.exitPointerLock?.(); start.hidden = false; start.querySelector("button").textContent = label; keys.clear(); };
  const resetGun = () => { Object.assign(st, { chamber: 1, mag: GUN.mag, reserve: range?.reserve ?? GUN.reserve, busy: null, heat: 0, ads: 0, wantAds: false, autoAds: 0, trigger: false, away: false, holster: 0, shots: 0, hits: 0, time: st.time, slow: false }); Object.assign(player, { hp: 100, dead: false, crouch: 0, wantCrouch: false, run: 0, yaw: 0, pitch: 0 }); climb.p = climb.y = 0; player.vel.set(0, 0, 0); node.Magazine.visible = node.Round.visible = true; play("Idle"); };
  range = await buildLevel({ THREE, world, vm, renderer, cam, player, st, sfx, tracer, damage, viewPunch, softTex, flashTex, stop, resetGun, view: () => (tp?.on ? tp.cam : cam), pistol: g.scene, addSmoke: (s) => pools.smoke.push(s), $ });
  if (range.env) { world.environment = vm.environment = range.env; world.environmentIntensity = range.envWorld; vm.environmentIntensity = range.envGun; key.intensity = range.keyGun; rim.intensity = range.rimGun; }
  if (range.reserve) st.reserve = range.reserve;
  tp = await createThirdPerson({ world, renderer, cam, player, st, node, pistol: g.scene, range, kickRot });
  step(1 / 240, 1 / 240); hud(); draw();                          // pose the gun and camera before the first frame
  requestAnimationFrame(loop);
  // test hook: drives the sim deterministically for automated checks
  window.__demo = { keys, sheet: null, st, tune, player, node, GUN, fire, reload, holster, kickRot, gun, climb, pools, damage, level: range, world, cam, tp, get view() { if (tp.on) { tp.fresh(); return tp.cam; } return cam; }, renderer, setPlaying(v) { playing = v; start.hidden = v; if (v) range.onPlay?.(); }, run(sec) { paused = true; for (let t = 0; t < sec; t += 1 / 240) step(1 / 240, 1 / 240); hud(); draw(); }, resume() { paused = false; }, step(dt) { paused = true; for (let i = 0; i < 4; i++) step(dt / 4, dt / 4); }, ready: true };
}, (err) => { document.body.textContent = "모델을 불러오지 못했습니다: " + err.message; });
