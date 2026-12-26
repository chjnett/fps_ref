// Level: walk-around page for one station exit. Ticket hall, gates, stairs, street; no enemies.
import * as THREE from "three";
import { loops } from "./audio.js";
import { buildStreet, boxT, EYE, FLOOR, HALL, STAIRS } from "./street.js";
import { buildTown } from "./town.js";

export async function buildLevel(G) {
  const { world, renderer, player, cam, $ } = G, S = await buildStreet(G, buildTown); world.add(S.group); S.group.updateMatrixWorld(true);
  world.background = new THREE.Color(0x0a0d14); world.fog = new THREE.FogExp2(new THREE.Color(0x1d1a1c), .016); renderer.toneMappingExposure = 1.1;
  const solids = [...S.solids, [-HALL.op, HALL.op, HALL.yp - .3, HALL.yp + .15, FLOOR, HALL.c]];      // no platform on this page: the way to the trains is a wall
  const back = new THREE.Mesh(new THREE.PlaneGeometry(HALL.op * 2, 2.6), new THREE.MeshBasicMaterial({ color: 0x0b0d10 })); back.position.set(0, FLOOR + 1.3, -HALL.yp); back.rotation.y = Math.PI; world.add(back); back.updateMatrixWorld();
  const floorAt = (p) => S.height(p.x, -p.z, p.y < -.3 ? Math.min(p.y, -.7) : p.y), q = { x: 0, y: 0 };
  function move(p, v, dt) {
    const feet = p.y - EYE; q.x = p.x + v.x * dt; q.y = -(p.z + v.z * dt); S.collide(q, feet, solids); S.tap(q.x, q.y, true);
    p.x = q.x; p.z = -q.y; p.y += (S.height(q.x, q.y, feet) + EYE - p.y) * (1 - Math.exp(-16 * dt));
  }
  const ray = new THREE.Raycaster();
  function raycast(o, d) {
    ray.set(o, d); ray.far = 80; const h = ray.intersectObjects(S.meshes, false)[0]; if (!h) return null;
    const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (n.dot(d) > 0) n.negate();
    return { point: h.point, normal: n, distance: h.distance, metal: S.metal.has(h.object.userData.mat) };
  }
  const camRay = (o, d, max) => { const a = [o.x, -o.z, o.y], b = [d.x, -d.z, d.y]; let t = max; for (const s of solids) t = Math.min(t, boxT(a, b, s)); for (const s of S.slabs) t = Math.min(t, boxT(a, b, s)); return t < max ? t : null; };
  const spawn = () => { player.pos.set(1.2, EYE, -10.2); player.vel.set(0, 0, 0); player.yaw = Math.PI + .16; player.pitch = .02; };
  const level = {
    combat: true, over: false, env: S.env.street, envWorld: 1, envGun: 1.5, keyGun: 1.7, rimGun: 2.0, reserve: 200, speed: 2.9, meshes: S.meshes, mats: S.mats, solids, S, floorAt, height: S.height, move, raycast, camRay, spawn,
    ambient(dt) { S.flicker(dt); S.updateGates(dt); }, update(dt) { level.ambient(dt); if (G.st.reserve < 40) G.st.reserve = 200; },
    onPlay() { loops.train(true, .12); $("#start h1").textContent = "일시정지"; $("#start p").textContent = "버튼을 누르면 이어집니다."; }, onPause() { loops.stop(); }, restart() { G.resetGun(); spawn(); },
    hud() { const feet = player.pos.y - EYE, y = -player.pos.z; $("#hp").style.opacity = 0; $("#goal").textContent = feet < -.6 ? (y < HALL.gy ? "개찰구 안쪽" : y < STAIRS.ye ? "한빛역 대합실" : "한빛역 2번 출구 계단") : Math.abs(player.pos.x) < 1.6 && y < 3.6 && y > -4.4 ? "한빛역 2번 출구" : "한빛역 앞 거리"; },
  };
  spawn(); renderer.compile(world, cam); return level;
}
