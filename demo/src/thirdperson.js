// Third-person view: the player's own body, an over-the-right-shoulder camera, and where shots start from.
// The game itself keeps running on the first-person `cam` (enemies aim at it, recoil moves it); this module only adds a second camera to draw with.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import playerGlb from "../player.glb";
import { Spring3 } from "./spring.js";
const V3 = THREE.Vector3, Q4 = THREE.Quaternion, M = THREE.MathUtils, UP = new V3(0, 1, 0), EYE = 1.62;
const wrap = (a) => ((a + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI, damp = (k, dt) => 1 - Math.exp(-k * dt);

/* ---------- tuning ---------- */
const CAM = { side: .41, back: 1.45, up: .07, adsSide: .34, adsBack: .92, orbit: .85, skin: .14, wall: .34, aimAt: 8 };      // aimAt: distance where gun and crosshair lines meet; wall: the car's luggage racks hang this far in front of its side walls
const CYCLE = { Run: 2.0269, Walk: 1.2009, Cr: .8706 }, SIDE_STEP = .75;        // metres per leg cycle, printed by build_player.py
const LEGS = /^(pelvis|thigh|calf|foot|ball)/, BODY = ["spine_01", "spine_02", "spine_03", "neck_01", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r"];
const TINT = { Hair: 0x3a3634, Suit: [2.5, 2.35, 2.0], Pants: [1.0, .95, .95], Shoes: 0xe8e6e0, Bag: [1.25, 1.2, 1.1] };

export async function createThirdPerson({ world, renderer, cam, player, st, node, pistol, range, kickRot }) {
  const g = await new GLTFLoader().parseAsync(playerGlb.buffer.slice(playerGlb.byteOffset, playerGlb.byteOffset + playerGlb.byteLength), "");
  const root = new THREE.Group(), obj = g.scene, view = new THREE.PerspectiveCamera(75, 1, .05, 120); root.add(obj); root.visible = false; world.add(root);

  /* ---------- look: same recipe as the villains, plus a dither fade for when the camera is pushed into the back of the head ---------- */
  const mats = new Set(), fade = { value: 1 }, b = {};
  obj.traverse((o) => {
    if (o.isBone || o.name === "weapon") b[o.name] = o; if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const m = o.material, k = m.name.split("_")[1]; if (mats.has(m)) return; mats.add(m);
    if (Array.isArray(TINT[k])) m.color.setRGB(...TINT[k]); else if (TINT[k]) m.color.set(TINT[k]); if (m.map) m.map.anisotropy = 4;
    if (k === "Hair" || k === "Brows") { m.transparent = false; m.alphaTest = k === "Hair" ? .42 : .25; m.side = THREE.DoubleSide; m.depthWrite = true; m.roughness = .72; }
  });
  const gun = pistol.clone(true), part = {}; gun.rotation.set(0, Math.PI, 0); gun.position.set(0, .062, .030); b.weapon.add(gun);
  gun.traverse((o) => { part[o.name] = o; o.visible = true; if (o.isMesh) { o.castShadow = false; o.material = o.material.clone(); mats.add(o.material); } });
  part.socket_muzzle.position.set(0, 15.9, 4.7); part.socket_eject.position.set(1, 4.4, 5.4);      // pistol.glb has all sockets at the gun's origin; these are the positions rig_export.py meant (cm from the root bone)
  const dither = (m, key, uni, expr) => { m.onBeforeCompile = (s) => { s.uniforms.uTp = uni; s.fragmentShader = "uniform float uTp;\n" + s.fragmentShader.replace("#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>\n { float k = ${expr}; if (k < .99 && fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(.06711056, .00583715)))) > k) discard; }`); }; m.customProgramCacheKey = () => key; m.needsUpdate = true; };
  for (const m of mats) { m.envMap = world.environment; dither(m, "tpFade", fade, "uTp"); }
  const near = { value: 0 }; for (const m of [range.mats?.handle, range.mats?.belt]) if (m) dither(m, "tpNear", near, "uTp > 0. ? smoothstep(uTp, uTp * 1.5, length(vViewPosition)) : 1.");      // hand straps right in front of the shoulder camera dissolve; uTp = 0 in first person changes nothing

  /* ---------- clips: legs and torso are separate layers, all weights and times are set by hand every frame ---------- */
  const mixer = new THREE.AnimationMixer(obj), A = {}, dur = {}, legs = (n) => LEGS.test(n.split(".")[0]);
  for (const c of g.animations) {
    const whole = c.name.startsWith("Die"), torso = /^(Ready|Aim|Kick|Reload)/.test(c.name);
    if (!whole) c.tracks = c.tracks.filter((t) => legs(t.name) !== torso && (torso || t.name.startsWith("pelvis") || !t.name.endsWith("position")));
    c.tracks = c.tracks.filter((t) => !t.name.endsWith("scale")); const a = A[c.name] = mixer.clipAction(c); dur[c.name] = c.duration; a.setEffectiveWeight(0); a.play();
  }
  const set = (n, w, t) => { A[n].setEffectiveWeight(w); if (w > 0) A[n].time = Math.min(dur[n] - 1e-4, Math.max(0, t)); };

  // facing of a bone in the bind pose, so "where does the head look" can be read back from any pose
  const skel = (() => { let s; obj.traverse((o) => { if (o.isSkinnedMesh && o.skeleton.getBoneByName("head")) s ??= o.skeleton; }); return s; })();
  const front = (n) => new V3(0, 0, 1).applyQuaternion(new Q4().setFromRotationMatrix(skel.boneInverses[skel.bones.findIndex((x) => x.name === n)])), headF = front("head"), pelvF = front("pelvis");
  const q0 = Object.fromEntries(BODY.map((n) => [n, b[n].quaternion.clone()])), pq = new Q4(), rq = new Q4(), qa = new Q4(), v1 = new V3(), v2 = new V3(), v3 = new V3(), v4 = new V3(), v5 = new V3();
  const turn = (n, q) => { const o = b[n]; o.parent.getWorldQuaternion(pq); rq.copy(pq).invert().multiply(q).multiply(pq); o.quaternion.premultiply(rq); };      // rotate a bone by a world-space rotation
  const turnA = (n, axis, a) => turn(n, qa.setFromAxisAngle(axis, a)), worldQ = new Q4(), facing = (n, f, out) => out.copy(f).applyQuaternion(b[n].getWorldQuaternion(worldQ));

  /* ---------- state ---------- */
  const S = { yaw: 0, phase: 0, t: 0, move: 0, run: 0, F: 1, L: 0, R: 0, dir: 1, back: false, turn: 0, turning: false, reload: 0, relName: "ReloadTac", die: 0, dieName: "DieBack", side: CAM.side, hand: 1, dist: CAM.back, low: 0, hp: 100, foot: [0, 0], drop: 0, vx: 0, vz: 0 };
  const last = new V3(), pivot = new V3(), flinch = new Spring3(130, 13), aimDir = new V3(), right = new V3(), tq = new Q4(), eu = new THREE.Euler(0, 0, 0, "YXZ"); let acc = 0;
  const ray = (o, d, far) => range.camRay?.(o, d, far) ?? null;

  /** falling needs about 1.7 m of floor: take the direction with the most room, turning as little as possible */
  function pickFall() {
    let best = -1e9; const o = v1.copy(player.pos); o.y -= 1.1; const y0 = player.yaw;
    for (const a of [0, .5, -.5, 1, -1, 1.57, -1.57]) for (const s of [1, -1]) { const y = y0 + a, room = ray(o, v2.set(-Math.sin(y) * s, 0, -Math.cos(y) * s), 1.8) ?? 1.8, sc = Math.min(room, 1.7) - Math.abs(a) * .12 + (s > 0 ? .08 : 0); if (sc > best) { best = sc; S.yawDie = y; S.dieName = s > 0 ? "DieFwd" : "DieBack"; } }
  }

  function pose(dt) {
    S.t += dt; const p = player.pos;
    if (player.dead && !S.wasDead) pickFall(); if (!player.dead && S.wasDead) { S.die = 0; S.yaw = player.yaw; last.copy(p); } S.wasDead = player.dead;
    if (player.hp < S.hp - 1) flinch.push(M.randFloat(-3.2, -1.6), M.randFloatSpread(5), M.randFloatSpread(2.4)); S.hp = player.hp; for (let n = Math.ceil(dt / .008), i = 0; i < n; i++) flinch.step(dt / n);
    /* ground speed comes from the real displacement, so walking into a wall does not run on the spot */
    if (dt > 0) { let dx = (p.x - last.x) / dt, dz = (p.z - last.z) / dt; if (Math.hypot(dx, dz) > 9) dx = dz = 0; const k = damp(22, dt); S.vx += (dx - S.vx) * k; S.vz += (dz - S.vz) * k; last.copy(p); }
    const sp = Math.hypot(S.vx, S.vz), cr = player.crouch, moving = sp > .25;
    /* hips follow the aim while moving; standing still they stay planted until the torso has twisted far enough */
    let off = wrap(player.yaw - S.yaw); if (!moving && !player.dead) { if (Math.abs(off) > .85) S.turning = true; if (Math.abs(off) < .06) S.turning = false; } else S.turning = false;
    if (player.dead) S.yaw += wrap(S.yawDie - S.yaw) * damp(9, dt); else if (moving) S.yaw += off * damp(12, dt); else if (S.turning) S.yaw += M.clamp(off, -1, 1) * Math.min(1, 6.5 * dt); off = wrap(player.yaw - S.yaw); if (Math.abs(off) > 1.25 && !player.dead) { S.yaw += off - Math.sign(off) * 1.25; off = Math.sign(off) * 1.25; }
    S.turn += ((S.turning ? 1 : 0) - S.turn) * damp(12, dt);
    /* direction of travel in the frame of the hips: forward / left / right clips, backwards = the same clips in reverse */
    const f = -(S.vx * Math.sin(S.yaw) + S.vz * Math.cos(S.yaw)) / (sp || 1), r = (S.vx * Math.cos(S.yaw) - S.vz * Math.sin(S.yaw)) / (sp || 1), k12 = damp(11, dt);
    if (moving) { if (f < -.3) S.back = true; else if (f > -.12) S.back = false; const s = Math.abs(f) + Math.abs(r), R = Math.max(0, S.back ? -r : r) / s, L = Math.max(0, S.back ? r : -r) / s; S.F += (Math.abs(f) / s - S.F) * k12; S.R += (R - S.R) * k12; S.L += (L - S.L) * k12; }
    S.dir += ((S.back ? -1 : 1) - S.dir) * damp(16, dt); S.move += (M.smoothstep(sp, .1, .9) - S.move) * damp(14, dt); S.run += (M.smoothstep(sp, 1.75, 2.5) - S.run) * damp(8, dt);
    const w = S.move, cyc = M.lerp(M.lerp(CYCLE.Walk, CYCLE.Run, S.run), CYCLE.Cr, cr) * Math.max(.45, Math.hypot(S.F, (S.R - S.L) * SIDE_STEP)) * Math.max(.5, w), adv = S.dir * Math.min(2.2, sp / cyc) * dt;      // blended clips take shorter steps, so they cycle faster
    S.phase = (S.phase + (w > .03 ? adv : 0) + S.turn * (1 - w) * dt * 1.7 + 10) % 1;

    /* legs */
    if (player.dead) S.die += (1 - S.die) * damp(22, dt); const al = 1 - S.die, wr = w * (1 - cr) * S.run * al, ww = w * (1 - cr) * (1 - S.run) * al, wc = w * cr * al, idle = (1 - w) * al, u = S.phase;
    for (const d of "FLR") { set("Run" + d, wr * S[d], u * dur["Run" + d]); set("Walk" + d, ww * S[d], u * dur["Walk" + d]); set("Cr" + d, (wc + idle * S.turn * cr * (d === "F" ? .4 : 0)) * (d === "F" && w < .03 ? 1 : S[d]), u * dur["Cr" + d]); }
    set("Step", idle * S.turn * (1 - cr), u * dur.Step); set("Stand", idle * (1 - S.turn) * (1 - cr), S.t % dur.Stand); set("Crouch", idle * cr * (1 - S.turn * .4), S.t % dur.Crouch);
    /* torso */
    if (st.busy) S.relName = st.busy.name; S.reload += ((st.busy ? 1 : 0) - S.reload) * damp(st.busy ? 18 : 10, dt); const rl = S.reload * al, up = (1 - S.reload) * al, kick = M.clamp(kickRot.x.p * 7, 0, 1) * st.ads;
    set("Ready", up * (1 - st.ads), S.t % dur.Ready); set("Aim", up * st.ads * (1 - kick), S.t % dur.Aim); set("Kick", up * st.ads * kick, .05);
    for (const n of ["ReloadTac", "ReloadEmpty"]) set(n, n === S.relName ? rl : 0, st.busy ? st.busy.t : dur[n]);
    for (const n of ["DieBack", "DieFwd"]) set(n, n === S.dieName ? S.die : 0, player.deadT);
    for (const n of BODY) b[n].quaternion.copy(q0[n]); mixer.update(0); for (const n of BODY) q0[n].copy(b[n].quaternion);      // the mixer skips unchanged values, so undo last frame's corrections first

    root.position.set(p.x, p.y - EYE, p.z); root.rotation.y = S.yaw + Math.PI; root.updateMatrixWorld(true);
    if (range.floorAt) feet(dt, al); if (al > .02) aim(al, off); if (st.holster > 0 && al > .02) relax(al); gun.visible = st.holster < .55;
    /* the pistol copies its moving parts from the first-person one, which keeps animating off screen */
    for (const n of ["slide", "hammer", "trigger", "slidestop", "mag"]) { part[n].position.copy(node[n].position); part[n].quaternion.copy(node[n].quaternion); }
    part.Magazine.visible = node.Magazine.visible && !(st.busy && st.busy.t > .2 && st.busy.t < .64); part.Round.visible = part.Magazine.visible && node.Round.visible;
    root.updateMatrixWorld(true);
  }

  /** stairs and kerbs: put each foot on the ground under it (two-bone IK), and lower the hips when the lower foot could not reach */
  const LG = ["l", "r"].map((s) => ({ s, L1: 0, L2: 0 })), H = new V3(), K = new V3(), An = new V3(), T = new V3(), K2 = new V3(), fq = new Q4(), at = (n, o) => o.setFromMatrixPosition(b[n].matrixWorld);
  function feet(dt, al) {
    const base = player.pos.y - EYE; LG.forEach(({ s }, i) => { at("ball_" + s, T); T.y = base; const h = M.clamp(range.floorAt(T) - base, -.38, .38) * al; S.foot[i] += ((Math.abs(h) < .012 ? 0 : h) - S.foot[i]) * damp(20, dt); });
    if (Math.abs(S.foot[0]) + Math.abs(S.foot[1]) + Math.abs(S.drop) < .004) return;
    S.drop += (Math.min(0, S.foot[0], S.foot[1]) * .9 - S.drop) * damp(12, dt); root.position.y += S.drop; root.updateMatrixWorld(true);
    LG.forEach((g, i) => {
      const [t, c, f] = [`thigh_${g.s}`, `calf_${g.s}`, `foot_${g.s}`]; at(t, H); at(c, K); at(f, An); g.L1 = K.distanceTo(H); g.L2 = An.distanceTo(K); b[f].getWorldQuaternion(fq); T.copy(An); T.y += S.foot[i] - S.drop;
      const u = v1.copy(T).sub(H), D = M.clamp(u.length(), .15, (g.L1 + g.L2) * .998); u.normalize(); T.copy(H).addScaledVector(u, D); const n = v2.copy(K).sub(H), a = (g.L1 * g.L1 + D * D - g.L2 * g.L2) / (2 * D); n.addScaledVector(u, -n.dot(u)).normalize(); K2.copy(H).addScaledVector(u, a).addScaledVector(n, Math.sqrt(Math.max(0, g.L1 * g.L1 - a * a)));
      turn(t, qa.setFromUnitVectors(v1.copy(K).sub(H).normalize(), v2.copy(K2).sub(H).normalize())); b[t].updateMatrixWorld(true); at(f, An); turn(c, qa.setFromUnitVectors(v1.copy(An).sub(K2).normalize(), v2.copy(T).sub(K2).normalize()));
      b[c].getWorldQuaternion(pq); b[f].quaternion.copy(pq.invert().multiply(fq));      // the sole keeps the angle the clip gave it
    });
    root.updateMatrixWorld(true);
  }

  /** gun put away: both arms hang down and swing against the legs (in every gait clip the right foot is furthest forward at phase .46) */
  function relax(al) {
    const k = M.smoothstep(st.holster, 0, 1) * al, fx = -Math.sin(S.yaw), fz = -Math.cos(S.yaw), sw = Math.cos((S.phase + .04) * Math.PI * 2) * S.move * M.lerp(.32, .62, S.run);
    for (const [s, o] of [["l", -1], ["r", 1]]) {
      const lift = o * sw, bend = M.lerp(.22, 1.25, S.run * S.move) + Math.max(0, lift) * .5;
      for (const [n, c, a] of [["upperarm_", "lowerarm_", lift], ["lowerarm_", "hand_", lift + bend]]) {
        obj.updateMatrixWorld(true); const have = v1.setFromMatrixPosition(b[c + s].matrixWorld).sub(v2.setFromMatrixPosition(b[n + s].matrixWorld)).normalize(), side = o * (n === "upperarm_" ? .16 : .03);
        const want = v3.set(fx * Math.sin(a) - fz * side, -Math.cos(a), fz * Math.sin(a) + fx * side).normalize(); turn(n + s, tq.identity().slerp(qa.setFromUnitVectors(have, want), k));
      }
    }
  }

  /** twist and bend the spine towards the aim, then turn chest and arms until the barrel really points at the crosshair */
  function aim(al) {
    const pitch = player.pitch, hold = (1 - S.reload) * al * (1 - st.holster); right.set(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
    const h = facing("pelvis", pelvF, v1), tw = wrap(Math.atan2(-Math.sin(player.yaw), -Math.cos(player.yaw)) - Math.atan2(h.x, h.z)) * al, bend = pitch * (pitch > 0 ? .42 : .5) * al + flinch.x.p * -.5 * al, bob = Math.sin(S.phase * Math.PI * 4) * .022 * S.move * al;
    for (const n of ["spine_01", "spine_02", "spine_03"]) { turnA(n, UP, tw / 3 + flinch.y.p * .12); turnA(n, right, bend / 3 + bob / 3); }
    aimDir.set(0, 0, -1).applyQuaternion(cam.quaternion); const target = v4.copy(view.position).addScaledVector(aimDir, CAM.aimAt + S.dist);
    for (let i = 0; i < 2; i++) {
      obj.updateMatrixWorld(true); const m = b.weapon.matrixWorld.elements, at = v2.setFromMatrixPosition(b.weapon.matrixWorld), want = v3.copy(target).sub(at).normalize(); if (kickRot.x.p) want.applyAxisAngle(right, kickRot.x.p * .9);
      const bx = m[8], bz = m[10]; turnA("spine_03", UP, M.clamp(wrap(Math.atan2(want.x, want.z) - Math.atan2(bx, bz)), -.7, .7) * hold);
      obj.updateMatrixWorld(true); const e = b.weapon.matrixWorld.elements, bar = v1.set(e[8], e[9], e[10]).normalize(), ax = v2.setFromMatrixPosition(b.upperarm_r.matrixWorld).sub(v5.setFromMatrixPosition(b.upperarm_l.matrixWorld)).normalize();
      bar.addScaledVector(ax, -bar.dot(ax)).normalize(); want.addScaledVector(ax, -want.dot(ax)).normalize(); const a = Math.atan2(v5.crossVectors(bar, want).dot(ax), bar.dot(want)); for (const n of ["upperarm_l", "upperarm_r"]) turnA(n, ax, a * hold + pitch * .35 * S.reload * al);      // both arms about the line through the shoulders keeps the two-handed grip intact
    }
    const look = v3.copy(aimDir), k = al * (1 - .75 * S.reload); for (const [n, s] of [["neck_01", .5], ["head", 1]]) { b.head.updateWorldMatrix(true, false); tq.setFromUnitVectors(facing("head", headF, v1), look); turn(n, qa.identity().slerp(tq, s * k)); }
  }

  /* ---------- camera ---------- */
  function camera(dt) {
    const dead = player.dead ? 1 : 0; S.low += (dead - S.low) * damp(3.5, dt); const a = st.ads, sway = range.sway || { x: 0, y: 0, r: 0 };
    pivot.set(player.pos.x + sway.x, player.pos.y - .04 - player.crouch * .50 * (1 - S.low) - S.low * .85 + sway.y, player.pos.z);
    if (S.low > .001) { eu.set(M.lerp(player.pitch, -.38, S.low), player.yaw, 0); view.quaternion.setFromEuler(eu); } else view.quaternion.copy(cam.quaternion);
    eu.set((S.low > .001 ? eu.x : player.pitch) * CAM.orbit, player.yaw, 0); tq.setFromEuler(eu); right.set(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
    const wantS = M.lerp(M.lerp(CAM.side, CAM.adsSide, a), 0, S.low), wantD = M.lerp(M.lerp(CAM.back, CAM.adsBack, a), 1.9, S.low), ease = (cur, want, hit, skin) => { const lim = hit === null ? want : Math.min(want, Math.max(0, hit - skin)); return cur + (lim - cur) * damp(lim < cur ? 32 : 8, dt); };
    /* out to the shoulder, then straight back. Quick to pull in, slow to let out. With a wall at the right shoulder the camera changes to the left one, or his head would sit on the crosshair */
    const from = v1.copy(pivot), room = (s) => Math.min(wantS, Math.max(0, (ray(from, v3.copy(right).multiplyScalar(s), wantS + CAM.wall) ?? 9) - CAM.wall)), rr = room(1), rl = room(-1);
    if (S.hand > 0 ? rr < wantS * .6 && rl > rr + .1 : rr > wantS * .85 || rl < rr - .1) S.hand *= -1; const lim = S.hand > 0 ? rr : -rl; S.side += (lim - S.side) * damp(Math.abs(lim) < Math.abs(S.side) && lim * S.side >= 0 ? 32 : 8, dt); S.side = M.clamp(S.side, -rl, rr); from.addScaledVector(right, S.side); from.y += CAM.up;
    const back = v2.set(0, 0, 1).applyQuaternion(tq); const skin = M.lerp(CAM.skin, CAM.wall, Math.abs(back.x)); S.dist = ease(S.dist, wantD, ray(from, back, wantD + skin), skin);
    view.position.copy(from).addScaledVector(back, S.dist); view.position.y = Math.max(view.position.y, player.pos.y - EYE + .14);
    view.fov = cam.fov; view.aspect = cam.aspect; view.updateProjectionMatrix(); view.updateMatrixWorld();
    fade.value = dead ? 1 : M.smoothstep(view.position.distanceTo(pivot), .36, .46);
  }

  const self = {
    on: false, cam: view, root, part, S, b, mats,
    toggle(v = !self.on) { self.on = v; root.visible = v; near.value = v ? .62 : 0; if (v) { last.copy(player.pos); S.yaw = player.yaw; S.hp = player.hp; S.vx = S.vz = 0; S.side = S.dist = S.drop = S.foot[0] = S.foot[1] = 0; S.hand = 1; acc = 0; camera(1e-3); pose(0); } },
    tick(dt) { if (self.on) acc += dt; },
    /** bring pose and camera up to date; called once per drawn frame, and before a shot if nothing was drawn lately */
    fresh(min = 0) {
      if (!self.on || (acc <= min && acc > 0)) return; const dt = Math.min(acc, .1); acc = 0; camera(dt); pose(dt);
      const k = world.environmentIntensity / (range.envWorld || .28); for (const m of mats) { m.envMap = world.environment; m.envMapIntensity = (range.env ? range.envPlayer ?? 2.1 : .5) * k; }
    },
    /** start of the hitscan ray for a shot along `dir`: on the crosshair line, but level with the character, so nothing behind his back can be hit.
     *  If cover right in front of him blocks the line from his eyes, the shot leaves from the eyes instead (and `dir` is turned to match). */
    shotFrom(dir) {
      self.fresh(.02); const o = view.position.clone(); o.addScaledVector(dir, Math.max(0, v1.copy(pivot).sub(o).dot(dir)) + .05); const far = ray(o, dir, 70); if (far === null) return o;
      const to = o.clone().addScaledVector(dir, far).sub(cam.position), L = to.length(); to.divideScalar(L || 1); if (L < .2 || ray(cam.position, to, Math.min(1.6, L - .1)) === null) return o; dir.copy(to); return cam.position.clone();
    },
  };
  // first use must not hitch: compile and upload everything now
  self.toggle(true); for (const m of mats) for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) renderer.initTexture(t); renderer.compile(world, view); renderer.render(world, view); self.toggle(false);
  return self;
}
