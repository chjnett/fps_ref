import * as THREE from "three";
const V3 = THREE.Vector3;
function tex(w, h, draw, rx = 1, ry = 1) { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8; t.colorSpace = THREE.SRGBColorSpace; return t; }
function speckle(g, w, h, base, amt, n) { g.fillStyle = base; g.fillRect(0, 0, w, h); for (let i = 0; i < n; i++) { const v = Math.random(), r = v < .97 ? Math.random() * 1.6 : Math.random() * 46; g.fillStyle = `rgba(${Math.random() < .5 ? "0,0,0" : "255,250,240"},${(v < .97 ? amt : amt * .16)})`; g.beginPath(); g.arc(Math.random() * w, Math.random() * h, r, 0, 7); g.fill(); } }
export async function buildLevel({ world: scene }) {
  scene.background = new THREE.Color(0x0c0d0e); scene.fog = new THREE.Fog(0x0c0d0e, 16, 46);
  const solids = [], targets = [];
  const add = (geo, mat, x, y, z, solid = true) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.receiveShadow = true; scene.add(m); if (solid) solids.push(m); return m; };
  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d), std = (o) => new THREE.MeshStandardMaterial(o);
  const floorT = tex(1024, 1024, (g, w, h) => { speckle(g, w, h, "#6d6b67", .12, 9000); g.strokeStyle = "rgba(0,0,0,.45)"; g.lineWidth = 3; g.strokeRect(0, 0, w, h); }, 3, 10);
  const blockT = tex(1024, 512, (g, w, h) => { speckle(g, w, h, "#7f7d78", .09, 5000); g.strokeStyle = "rgba(20,18,16,.55)"; g.lineWidth = 4; for (let r = 0; r < 4; r++) { g.beginPath(); g.moveTo(0, r * h / 4); g.lineTo(w, r * h / 4); g.stroke(); for (let c = 0; c < 5; c++) { const x = (c + (r % 2) * .5) * w / 4; g.beginPath(); g.moveTo(x, r * h / 4); g.lineTo(x, (r + 1) * h / 4); g.stroke(); } } }, 12, 2);
  const Z0 = 4.5, Z1 = -27, L = Z0 - Z1, mid = (Z0 + Z1) / 2;
  add(box(9, .2, L), std({ map: floorT, roughness: .62 }), 0, -.1, mid);
  add(box(9, .2, L), std({ color: 0x1d1e20, roughness: .95 }), 0, 3.5, mid);
  for (const s of [-1, 1]) { add(box(.2, 3.6, L), std({ map: blockT, roughness: .92 }), s * 4.3, 1.7, mid); add(box(.03, .28, L), std({ color: 0xb9672f, roughness: .7 }), s * 4.185, 1.15, mid, false); }
  add(box(9, 3.6, .3), std({ color: 0x3a3733, roughness: 1 }), 0, 1.7, Z1); add(box(9, 3.6, .3), std({ map: blockT, roughness: .92 }), 0, 1.7, Z0);
  for (let i = 0; i < 7; i++) { const b = add(box(8.4, .62, .12), std({ color: 0x24211e, roughness: .95 }), 0, .34 + i * .5, Z1 + .5); b.rotation.x = -.55; }
  // firing line bench + lane dividers
  const wood = std({ color: 0x33302c, roughness: .55 }), dark = std({ color: 0x17181a, roughness: .5, metalness: .6 });
  for (const x of [-2.9, 2.9]) add(box(2.2, .06, .6), wood, x, .98, -.9);
  for (const x of [-2.9, 2.9]) for (const s of [-1, 1]) add(box(.06, .95, .5), dark, x + s * 1.02, .475, -.9);
  add(box(8.4, .004, .1), std({ color: 0xc9682c, roughness: .6 }), 0, .003, -1.3, false);
  add(box(8.4, .004, .05), std({ color: 0xd8d4c8, roughness: .6 }), 0, .003, -1.5, false);
  // ceiling strips
  const strip = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 3.1, 2.8) });
  for (const z of [1.2, -5, -11.5, -18, -24]) { for (const x of [-2, 2]) add(box(.12, .04, 2.6), strip, x, 3.36, z, false); const p = new THREE.PointLight(0xfff0dc, z < -10 ? 26 : 18, 15, 1.7); p.position.set(0, 3.0, z); scene.add(p); }
  const spot = new THREE.SpotLight(0xffe9cc, 160, 40, .5, .7, 1.7); spot.position.set(0, 3.3, -5); spot.target.position.set(0, .9, -16); spot.castShadow = true; spot.shadow.mapSize.set(2048, 2048); spot.shadow.bias = -.0005; scene.add(spot, spot.target);
  // steel targets on hinges
  const paint = tex(256, 256, (g, w, h) => { speckle(g, w, h, "#d8d4c8", .05, 1200); g.strokeStyle = "#b8501f"; g.lineWidth = 13; for (const r of [102, 66]) { g.beginPath(); g.arc(128, 128, r, 0, 7); g.stroke(); } g.fillStyle = "#b8501f"; g.beginPath(); g.arc(128, 128, 28, 0, 7); g.fill(); });
  const face = std({ map: paint, roughness: .55, metalness: .25 }), edge = std({ color: 0x8a8d90, roughness: .4, metalness: .9 });
  class Target {
    constructor(x, z, r, h) {
      this.pivot = new THREE.Group(); this.pivot.position.set(x, h - r - .12, z); scene.add(this.pivot); this.a = 0; this.v = 0; this.down = 0;
      const p = new THREE.Mesh(new THREE.CylinderGeometry(r, r, .025, 48).rotateX(Math.PI / 2).rotateZ(Math.PI / 2), [edge, face, face]); p.position.y = r + .12; p.castShadow = p.receiveShadow = true; p.userData.target = this; this.pivot.add(p); solids.push(p);
      const st = new THREE.Mesh(box(.05, .2, .02), edge); st.position.y = .06; this.pivot.add(st);
      const post = add(box(.06, h - r - .12, .06), dark, x, (h - r - .12) / 2, z - .03); post.castShadow = true; add(box(.4, .03, .4), dark, x, .015, z - .03);
    }
    hit() { this.v -= 9; this.down = 1.6; }
    update(dt) { this.down -= dt; const goal = this.down > 0 ? -1.45 : 0; this.v += ((goal - this.a) * 90 - this.v * 9) * dt; this.a += this.v * dt; if (this.a < -1.5) { this.a = -1.5; this.v *= -.3; } this.pivot.rotation.x = this.a; }
  }
  for (const a of [[-2.6, -8, .2, 1.35], [0, -9.5, .24, 1.5], [2.5, -8.6, .2, 1.3], [-1.5, -14, .24, 1.6], [1.4, -15, .24, 1.35], [3.1, -18, .26, 1.6], [-3.1, -19, .26, 1.5], [0, -21, .3, 1.75]]) targets.push(new Target(...a));
  const ray = new THREE.Raycaster();
  return {
    move(p, v, dt) { p.addScaledVector(v, dt); p.x = THREE.MathUtils.clamp(p.x, -3.4, 3.4); p.z = THREE.MathUtils.clamp(p.z, -.2, 3.4); },
    targets, update(dt) { for (const t of targets) t.update(dt); },
    raycast(o, d) { ray.set(o, d); scene.updateMatrixWorld(); const h = ray.intersectObjects(solids, false)[0]; if (!h) return null; const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); return { point: h.point, normal: n, distance: h.distance, target: h.object.userData.target && h.object.userData.target.down <= 0 ? h.object.userData.target : null }; },
  };
}
