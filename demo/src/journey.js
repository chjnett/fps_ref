// Level: the whole night in one go. The last train (subway.js) and the walk home (alley.js) as one game.
// Both levels contain the same ticket hall, so the change happens there: at the terminus, just behind the gates, the player is
// moved to the same spot of the alley's copy of the hall. The two levels themselves know nothing about each other.
import * as THREE from "three";
import { buildLevel as buildSubway } from "./subway.js";
import { buildLevel as buildAlley } from "./alley.js";
import { loops } from "./audio.js";
import { EYE, FLOOR, HALL } from "./street.js";

const LAST = 5, M = THREE.MathUtils;                             // LAST: index of the terminus, Hanbit
export const CARRY = { hp: 60, reserve: 60, blend: 1.4 };        // the player never starts the walk home with less than this; blend: seconds for haze and brightness to settle

/** the scene, but everything added to it goes into `group`, so a whole level can be switched off */
const facade = (scene, group) => new Proxy(scene, { get: (t, k) => (k === "add" ? (...o) => group.add(...o) : typeof t[k] === "function" ? t[k].bind(t) : t[k]), set: (t, k, v) => ((t[k] = v), true) });

/** both halls load the same pictures: let the alley use the train level's copies and free its own */
function shareTextures(from, to, root) {
  const twin = new Map(), slots = ["map", "normalMap", "roughnessMap", "metalnessMap"];
  for (const k in to) for (const s of slots) { const a = from[k]?.[s], b = to[k]?.[s]; if (a && b && a !== b && a.image?.width === b.image?.width && a.image?.height === b.image?.height && !a.isCanvasTexture) twin.set(b, a); }
  root.traverse((o) => { if (o.isMesh) for (const s of slots) if (twin.has(o.material[s])) o.material[s] = twin.get(o.material[s]); });
  for (const t of twin.keys()) t.dispose(); return twin.size;
}

export async function buildLevel(G) {
  const { world, renderer, player, st, sfx, $ } = G, rootA = new THREE.Group(), rootB = new THREE.Group(); world.add(rootA, rootB);
  let done = 0, clock = 0; const seen = new WeakSet();           // what happened on the train, for the last screen
  const stop = (label) => { if (cur === B && !player.dead) $("#start p").textContent = `열차 5개 역 돌파, 빌런 ${done}명 · ${$("#start p").textContent}`; G.stop(label); };

  rootA.visible = false; const B = await buildAlley({ ...G, world: facade(world, rootB), stop }), skyB = world.background, fogB = world.fog, haze = fogB.density, bright = renderer.toneMappingExposure;
  rootA.visible = true; rootB.visible = false; const A = await buildSubway({ ...G, world: facade(world, rootA) }), skyA = world.background, fogA = world.fog, shared = shareTextures(A.S.mats, B.S.mats, rootB);
  let cur = A, blend = 1, from = {}, warm = false, quiet = false;

  function show(L) { cur = L; rootA.visible = L === A; rootB.visible = L === B; world.background = L === A ? skyA : skyB; world.fog = L === A ? fogA : fogB; }
  // draw the alley once while loading, so nothing hitches at the change
  {
    const all = [], c = new THREE.PerspectiveCamera(75, 1, .05, 120); show(B); c.position.set(-15, 1.6, -16.9); rootB.traverse((o) => { if (o.isMesh && o.frustumCulled) { all.push(o); o.frustumCulled = false; } }); c.updateMatrixWorld(); renderer.render(world, c); for (const o of all) o.frustumCulled = true; show(A);
  }
  const clearFx = () => { for (const o of [...world.children]) if (!keep.has(o)) o.removeFromParent(); };      // bullet holes, brass and smoke stay behind in the other place
  const keep = new Set();
  function settle() { for (const o of world.children) keep.add(o); const body = world.children.find((o) => o.isGroup && o !== rootA && o !== rootB); if (body) { const v = body.visible; body.visible = true; show(B); renderer.compile(body, G.cam, world); show(A); body.visible = v; } }

  /** true at the moment the player can be moved without seeing it: past the gates of the terminus and not looking back */
  function ready() {
    if (cur !== A || !A.bossDown || A.trip.i !== LAST || !player.out || player.dead) return false; const y = A.plan(player.pos, {}).y;
    return y > HALL.gy + 3.5 || (y > HALL.gy + .9 && -A.stn.side * Math.sin(player.yaw) > .15);
  }
  function walkHome() {
    const q = A.plan(player.pos, {}), s = A.stn.side, yaw = player.yaw, to = Math.atan2(s * Math.cos(yaw), -s * Math.sin(yaw)), pitch = player.pitch, v = player.vel.clone(); from = { haze: fogA.density, bright: renderer.toneMappingExposure, gun: G.vm.environmentIntensity };
    show(B); B.reset(); clearFx(); player.pos.set(q.x, q.z, -q.y); player.yaw = to; player.pitch = pitch; player.vel.set(s * v.z, v.y, -s * v.x); const tp = window.__demo?.tp; if (tp) tp.S.yaw += to - yaw;
    player.hp = Math.max(player.hp, CARRY.hp); st.reserve = Math.max(st.reserve, CARRY.reserve); world.environmentIntensity = B.envWorld; blend = 0; tick(0); for (const id of ["#boss", "#warn", "#stage"]) $(id).style.opacity = 0;
    B.drop("drink", -3.9, HALL.gy + 5.5, FLOOR); B.drop("ammo", 3.9, HALL.gy + 5.5, FLOOR); B.onPlay(); for (const ms of [0, 450, 900]) setTimeout(() => sfx.door(), ms); B.say("막차가 끊겨 승강장 셔터가 내려갑니다. 2번 출구로 나가 집까지 걸어가세요.", 6);
  }
  function tick(dt) { if (blend >= 1 && dt) return; blend = Math.min(1, blend + dt / CARRY.blend); const k = blend * blend * (3 - 2 * blend); fogB.density = M.lerp(from.haze, haze, k); renderer.toneMappingExposure = M.lerp(from.bright, bright, k); G.vm.environmentIntensity = M.lerp(from.gun, B.envGun, k); }
  function toTrain() { if (cur === A) return; show(A); clearFx(); world.environment = G.vm.environment = A.env; }

  const own = {
    subway: A, alley: B, alleyRoot: rootB, shared, fast: 0, get current() { return cur === A ? "subway" : "alley"; }, get speed() { return own.fast || cur.speed; }, get kills() { return done + (cur === B ? B.kills : 0); },
    move(p, v, dt) { if (ready()) walkHome(); cur.move(p, v, dt); },                    // before the camera is placed, so no frame shows the old position in the new hall
    update(dt) {
      if (!warm) { warm = true; settle(); } cur.update(dt);
      if (cur === A) { if (!A.bossDown) clock += dt; for (const e of A.enemies) if (e.dead && !e.gone && !seen.has(e)) { seen.add(e); done++; } } else tick(dt);
    },
    /** died on the way home: try again from the gates. Everything else starts the night over */
    restart() { if (cur === B && player.dead) return B.restart(); done = clock = 0; toTrain(); A.restart(); },
    /* ---------- for the developer page and the tests ---------- */
    get quiet() { return quiet; }, set quiet(v) { quiet = v; B.quiet = v; const P = A.Enemy.prototype; P.think ??= P.update; P.update = v ? () => {} : P.think; },
    where: () => (cur === B ? B.where() : `열차 ${A.trip.i + 1}번째 역 · ${{ cruise: "달리는 중", arrive: "들어오는 중", open: "문 열림", close: "문 닫힘", depart: "떠나는 중" }[A.trip.phase] || A.trip.phase}`),
    spawnAt(x, y, feet, yaw) { if (cur === A) { from = { haze, bright, gun: B.envGun }; show(B); B.reset(); clearFx(); world.environmentIntensity = B.envWorld; blend = 0; tick(CARRY.blend); B.onPlay(); } B.spawnAt(x, y, feet, yaw); },
    /** jump to the ride into stop n (0-4 with villains, 5 = the terminus with the boss already beaten) */
    goStop(n) {
      done = clock = 0; toTrain(); A.restart(); A.onPlay(); A.trip.wait = 0; A.trip.i = Math.min(n, LAST - 1); if (n < LAST) return;
      A.arrive(); const b = A.enemies.find((e) => e.kind === "boss"); b.hp = 1; b.hit(b.pos, new THREE.Vector3(0, 0, 1), "head"); A.trip.phase = "depart"; A.trip.t = 0;
    },
  };
  return new Proxy(own, { get: (t, k) => (k in t ? t[k] : cur[k]), has: (t, k) => k in t || k in cur, set: (t, k, v) => { if (k in t) t[k] = v; else cur[k] = v; return true; } });
}
