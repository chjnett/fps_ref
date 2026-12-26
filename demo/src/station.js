// Sliding train doors + a station platform with screen doors that glides in, stops and leaves.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { stationTextures } from "./subway_tex.js";
import { HALL } from "./street.js";

export const HALF = 33; const SLIDE = .60, PSD_X = 1.68, PSD_W = .98, PSD_SLIDE = .92;
export const V0 = 19, BRAKE = 42.75, FAR = 96;                  // cruise speed m/s, braking distance, distance at which a station is out of sight

/** Pull the door leaves out of the one-piece car mesh. Same vertex buffers, new index lists, so the baked light stays valid. */
export function splitDoors(car, DOORS) {
  const leaves = [];                                            // {side, dir, mat, geo}
  car.traverse((o) => {
    if (!o.isMesh || !["steel", "glass", "rubber", "dark"].includes(o.userData.mat)) return;
    const p = o.geometry.attributes.position, ix = o.geometry.index.array, keep = [], out = { "1,1": [], "1,-1": [], "-1,1": [], "-1,-1": [] };
    for (let t = 0; t < ix.length; t += 3) {
      const v = [ix[t], ix[t + 1], ix[t + 2]], x = v.map((i) => p.getX(i)), y = v.map((i) => p.getY(i)), z = v.map((i) => p.getZ(i)), cz = (z[0] + z[1] + z[2]) / 3, D = DOORS.find((d) => Math.abs(cz - d) < .67);
      let key = null;
      if (D !== undefined && x.every((q) => Math.abs(q) > 1.36 && Math.abs(q) < 1.419) && Math.max(...y) < 1.875 && Math.max(...y) > .02) {
        const dz = z.map((q) => q - D), a = dz.map(Math.abs), side = Math.sign(x[0]), jamb = a.every((q) => q > .632) && !a.every((q) => Math.abs(q - .65) < .0006);
        if (a.every((q) => q < .0115)) key = `${side},1`;       // rubber strip in the middle travels with one leaf
        else if (!jamb && a.every((q) => q < .6515) && (dz.every((q) => q > 0) || dz.every((q) => q < 0))) key = `${side},${Math.sign(dz[0])}`;
      }
      (key ? out[key] : keep).push(...v);
    }
    const sub = (list) => { const g = new THREE.BufferGeometry(); for (const k in o.geometry.attributes) g.setAttribute(k, o.geometry.attributes[k]); g.setIndex(list); return g; };
    for (const k in out) if (out[k].length) { const [side, dir] = k.split(",").map(Number); leaves.push({ side, dir, mat: o.userData.mat, material: o.material, geo: sub(out[k]) }); }
    o.geometry = sub(keep);
  });
  return leaves;
}

const OPEN = HALL.op;
/** two rows: arrow left / arrow right */
function wayOut() {
  const c = document.createElement("canvas"); c.width = 1020; c.height = 408; const g = c.getContext("2d"); g.fillStyle = "#ffcd14"; g.fillRect(0, 0, 1020, 408); g.fillStyle = "#16181c";
  for (const [y, d] of [[0, -1], [204, 1]]) { g.save(); g.translate(0, y); g.fillStyle = "#16181c"; const x = d < 0 ? 100 : 920; g.beginPath(); g.moveTo(x + d * 66, 102); g.lineTo(x, 34); g.lineTo(x, 78); g.lineTo(x - d * 62, 78); g.lineTo(x - d * 62, 126); g.lineTo(x, 126); g.lineTo(x, 170); g.fill(); g.font = '800 92px "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; g.textBaseline = "middle"; g.textAlign = "center"; g.fillText("나가는 곳", 510, 88); g.font = '600 40px "Apple SD Gothic Neo", sans-serif'; g.fillText("Exit 2", 510, 164); g.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
/** what you see of the train from the platform: steel panels with an orange stripe and lit windows, between the doors */
function skins(root, doors, z0, z1, mid) {
  const c = document.createElement("canvas"); c.width = 1024; c.height = 512; const g = c.getContext("2d"), q = g.createLinearGradient(0, 0, 0, 512); q.addColorStop(0, "#8f9498"); q.addColorStop(.3, "#c3c7ca"); q.addColorStop(1, "#7f8488"); g.fillStyle = q; g.fillRect(0, 0, 1024, 512); g.fillStyle = "#d9732f"; g.fillRect(0, 318, 1024, 34); g.fillRect(0, 40, 1024, 12);
  g.fillStyle = "#14171a"; g.beginPath(); g.roundRect(120, 88, 784, 206, 18); g.fill(); const w = g.createLinearGradient(0, 96, 0, 286); w.addColorStop(0, "#f3f1e6"); w.addColorStop(1, "#8b8f90"); g.fillStyle = w; g.fillRect(134, 100, 372, 182); g.fillRect(518, 100, 372, 182); g.fillStyle = "rgba(0,0,0,.18)"; for (let x = 0; x < 1024; x += 8) g.fillRect(x, 360, 1, 152);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const m = new THREE.MeshBasicMaterial({ map: t, color: 0xe0e0e0 }), E = [z0, ...doors.flatMap((d) => [d - .66, d + .66]), z1];
  return Object.fromEntries([1, -1].map((s) => { const list = []; for (let i = 0; i < E.length; i += 2) list.push(new THREE.PlaneGeometry(E[i + 1] - E[i], 2.35).rotateY(s * Math.PI / 2).translate(s * 1.435, 1.1, mid + (E[i] + E[i + 1]) / 2)); const o = new THREE.Mesh(mergeGeometries(list), m); o.visible = false; root.add(o); return [s, o]; }));
}

export function buildStation({ root, leaves, carZ, CARS, DOORS, meshes, tunnels }) {
  /* ---------- train doors ---------- */
  const sets = [];
  for (let c = 0; c < CARS; c++) for (const side of [1, -1]) for (const dir of [1, -1]) {
    const g = new THREE.Group(); g.position.set(0, 0, carZ(c)); root.add(g); sets.push({ g, side, dir, z: carZ(c) });
    for (const l of leaves) if (l.side === side && l.dir === dir) { const m = new THREE.Mesh(l.geo, l.material); m.userData.mat = l.mat; m.receiveShadow = l.mat !== "glass"; g.add(m); meshes.push(m); }
    g.updateMatrixWorld(true);
  }
  /* ---------- platform, built for the right-hand side and turned around for the left ---------- */
  const T = stationTextures(), P = new THREE.Group(), hits = []; P.visible = false; root.add(P);
  const box = (x0, x1, y0, y1, z0, z1) => new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  const S = (o) => new THREE.MeshStandardMaterial(o), add = (geo, mat, kind, shadow) => { const m = new THREE.Mesh(Array.isArray(geo) ? mergeGeometries(geo) : geo, mat); m.userData.mat = kind; m.receiveShadow = !!shadow; P.add(m); if (kind) hits.push(m); return m; };
  const steel = S({ color: 0xb4b8bc, metalness: .85, roughness: .34 }), glass = S({ color: 0xdfeef0, roughness: .05, transparent: true, opacity: .13, depthWrite: false }), dark = S({ color: 0x22262b, roughness: .5 });
  const plane = (w, h) => new THREE.PlaneGeometry(w, h), mid = carZ(1);
  const floor = plane(4.8, HALF * 2).rotateX(-Math.PI / 2).translate(1.46 + 2.4, 0, 0); T.floor.repeat.set(4, HALF * 2 / 1.2); add(floor, S({ map: T.floor, roughness: .28, emissive: 0xffffff, emissiveMap: T.floor, emissiveIntensity: .62 }), "floor", true);
  T.tactile.repeat.set(2, HALF * 2 / .15); add(plane(.3, HALF * 2).rotateX(-Math.PI / 2).translate(2.15, .004, 0), S({ map: T.tactile, roughness: .6, emissive: 0xffffff, emissiveMap: T.tactile, emissiveIntensity: .5 }));
  add(box(1.44, 1.50, -.35, .003, -HALF, HALF), S({ color: 0x3b3e42, roughness: .8 }), "wall");
  T.wall.repeat.set(1 / 4, 1 / 3.1);                             // UVs below are in metres
  const panel = (z0, z1, y0, y1) => { const g = plane(z1 - z0, y1 - y0), u = g.attributes.uv; for (let i = 0; i < 4; i++) u.setXY(i, z0 + u.getX(i) * (z1 - z0), y0 + u.getY(i) * (y1 - y0)); return g.rotateY(-Math.PI / 2).translate(6.24, (y0 + y1) / 2, (z0 + z1) / 2); }, wallM = new THREE.MeshBasicMaterial({ map: T.wall, color: new THREE.Color(1.7, 1.7, 1.66) });
  add([panel(-HALF, -OPEN, 0, 3.1), panel(OPEN, HALF, 0, 3.1), panel(-OPEN, OPEN, 2.55, 3.1)], wallM, "wall");      // the gap leads to the ticket hall
  add([-1, 1].map((s) => plane(4.8, 3).rotateY(s < 0 ? 0 : Math.PI).translate(3.86, 1.5, s * HALF)), new THREE.MeshBasicMaterial({ color: 0x8d918f }), "wall");
  // yellow way-out signs above the platform, readable from both directions
  const outM = new THREE.MeshBasicMaterial({ map: wayOut() }), outs = []; for (const z of [-24, -12, 12, 24]) for (const f of [0, 1]) { const g = plane(1.7, .34), u = g.attributes.uv, flip = (z > 0) === !f; for (let i = 0; i < 4; i++) u.setY(i, (u.getY(i) + (flip ? 1 : 0)) / 2); outs.push(g.rotateY(f ? Math.PI : 0).translate(3.4, 2.55, z + (f ? -.03 : .03))); }
  add(outs, outM); add([-24, -12, 12, 24].flatMap((z) => [box(2.53, 4.27, 2.36, 2.74, z - .025, z + .025), box(2.8, 2.82, 2.7, 3, z - .01, z + .01), box(3.98, 4.0, 2.7, 3, z - .01, z + .01)]), dark, "dark");
  add(plane(4.8, HALF * 2).rotateX(Math.PI / 2).translate(3.86, 3.0, 0), new THREE.MeshBasicMaterial({ color: 0xc4c7c6 }));
  add([2.7, 4.9].map((x) => plane(.22, HALF * 2 - 1).rotateX(Math.PI / 2).translate(x, 2.985, 0)), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 2.6, 2.5) }));
  const cols = []; for (let z = -28; z <= 28; z += 8) cols.push(box(4.0, 4.5, 0, 3, z - .25, z + .25)); add(cols, S({ map: T.column, roughness: .35, emissive: 0xffffff, emissiveMap: T.column, emissiveIntensity: .6 }), "wall");
  const dz = []; for (let c = 0; c < CARS; c++) for (const d of DOORS) dz.push(carZ(c) - d - mid); dz.sort((a, b) => a - b);
  const fixed = [], frame = [box(PSD_X - .05, PSD_X + .08, 2.12, 2.52, -HALF, HALF)], lg = { 1: [], "-1": [] }, lf = { 1: [], "-1": [] }, edges = [-HALF, ...dz.flatMap((z) => [z - PSD_W, z + PSD_W]), HALF];
  for (let i = 0; i < edges.length; i += 2) { const a = edges[i], b = edges[i + 1]; fixed.push(box(PSD_X + .02, PSD_X + .04, .12, 2.12, a, b)); frame.push(box(PSD_X, PSD_X + .06, 0, .12, a, b)); for (const z of [a, b]) frame.push(box(PSD_X - .01, PSD_X + .07, 0, 2.12, z - .035, z + .035)); }
  for (const z of dz) for (const s of [1, -1]) { const a = Math.min(z, z + s * PSD_W), b = Math.max(z, z + s * PSD_W); lg[s].push(box(PSD_X - .035, PSD_X - .02, .1, 2.08, a, b)); lf[s].push(box(PSD_X - .045, PSD_X - .01, 0, .1, a, b), box(PSD_X - .045, PSD_X - .01, 2.06, 2.12, a, b), box(PSD_X - .045, PSD_X - .01, 0, 2.12, s > 0 ? a : b - .05, s > 0 ? a + .05 : b)); }
  add(fixed, glass, "glass"); add(frame, steel, "steel");
  const psd = [1, -1].map((s) => { const g = add(lg[s], glass, "glass"), f = add(lf[s], steel, "steel"); return { s, m: [g, f] }; });
  // station name: on the wall, and over the screen doors facing the train
  const nameM = new THREE.MeshBasicMaterial({ map: T.name.tex, color: new THREE.Color(1.5, 1.5, 1.5) }); const signs = []; for (let z = -24; z <= 24; z += 8) signs.push(plane(2.6, .54).rotateY(-Math.PI / 2).translate(6.2, 1.75, z + 4 * (z < 24 ? 1 : -1.6))); add(signs, nameM);
  add(dz.map((z) => plane(1.5, .312).rotateY(-Math.PI / 2).translate(PSD_X - .055, 2.32, z)), nameM); add(dz.map((z) => plane(1.5, .312).rotateY(Math.PI / 2).translate(PSD_X + .085, 2.32, z)), nameM);
  add([-20, -4, 12, 26].map((z) => box(5.55, 6.0, .40, .46, z - .9, z + .9)).concat([-20, -4, 12, 26].flatMap((z) => [-.7, .7].map((k) => box(5.65, 5.9, 0, .40, z + k - .03, z + k + .03)))), dark, "dark");

  const skin = skins(root, dz, -HALF + 2, HALF - 2, mid);

  // the platform replaces the tunnel wall on its side
  const clip = [new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), new THREE.Plane(new THREE.Vector3(0, 0, -1), 0)];
  const self = {
    group: P, hits, dz, mid, side: 1, off: -FAR, open: 0,
    show(side, names) { self.side = side; for (const s of [1, -1]) skin[s].visible = s === side; P.rotation.y = side > 0 ? 0 : Math.PI; P.visible = true; T.name.draw(...names); for (const t of tunnels) { t.m.material.clippingPlanes = t.side === side ? clip : null; t.m.material.clipIntersection = true; t.m.material.needsUpdate = true; } self.place(-FAR); },
    hide() { P.visible = false; skin[1].visible = skin[-1].visible = false; self.off = -FAR; for (const t of tunnels) if (t.m.material.clippingPlanes) { t.m.material.clippingPlanes = null; t.m.material.needsUpdate = true; } },
    place(off) { self.off = off; const z = mid + off; P.position.set(0, 0, z); clip[0].constant = -(z + HALF); clip[1].constant = z - HALF; P.updateMatrixWorld(true); },
    /** 0 closed .. 1 open; train doors and screen doors run together */
    doors(k) { self.open = k; const e = k * k * (3 - 2 * k); for (const d of sets) if (d.side === self.side || !k) { d.g.position.z = d.z + d.dir * SLIDE * (d.side === self.side ? e : 0); d.g.updateMatrixWorld(true); } for (const q of psd) for (const m of q.m) { m.position.z = q.s * PSD_SLIDE * e; m.updateMatrixWorld(true); } },
  };
  return self;
}
