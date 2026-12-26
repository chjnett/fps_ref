// The street around exit 2 as real geometry, made by blender/build_town.py: buildings on both sides, road, crossing, cars, shelter, trees, wires.
// Passed to buildStreet() by the levels that want it; without it street.js paints a backdrop instead.
import * as THREE from "three";
import bin from "../town.bin"; import lmWebp from "../town_lm.webp"; import exitLm from "../exit_town_lm.webp"; import atlasWebp from "../street_atlas.webp";
import tileW from "../facade_tile.webp"; import tileN from "../facade_tile_n.webp"; import rendW from "../facade_render.webp"; import rendN from "../facade_render_n.webp"; import D from "./town_data.json";

// colour, roughness, metalness [, surface]
const LOOK = { tileW: [0xd9d6cc, .35, 0, "tile"], tileB: [0xb89d78, .4, 0, "tile"], tileG: [0x7f9890, .38, 0, "tile"], tileR: [0x8e5a50, .4, 0, "tile"], rendA: [0xb4b4b4, .9, 0, "render"], rendB: [0xd8cba8, .9, 0, "render"], rendC: [0x94a3b4, .9, 0, "render"],
  bark: [0x4a4036, .95, 0], bag: [0x1c241f, .32, 0], tank: [0xc88f1c, .5, 0], tent: [0xe2641c, .7, 0], carW: [0xdedede, .22, .1], carK: [0x15161a, .16, .3], carO: [0xe0701a, .24, .1], carS: [0x8b929c, .24, .5], carB: [0x24365c, .2, .3], mark: [0xc9c9c2, .7, 0], tprint: [0xffffff, .5, 0] };

export async function buildTown({ mats: base, aniso, lmScale, lightmap }) {
  const img = async (b, srgb, flip = true) => { const t = new THREE.Texture(await createImageBitmap(new Blob([b], { type: "image/webp" }), { imageOrientation: flip ? "flipY" : "none" })); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; t.needsUpdate = true; return t; };
  const rep = (t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
  const [buf, lm, elm, atlas, tw, tn, rw, rn] = await Promise.all([new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), img(lmWebp, true), img(exitLm, true, false), img(atlasWebp, true), img(tileW, true), img(tileN), img(rendW, true), img(rendN)]);
  lm.channel = 1; rep(tw); rep(tn); rep(rw); rep(rn); elm.channel = 1; lightmap.image = elm.image; lightmap.needsUpdate = true;           // the exit patch, relit by the new street
  const SURF = { tile: [tw, tn], render: [rw, rn] }, group = new THREE.Group(), meshes = [], mats = {}, glow = (o) => new THREE.MeshBasicMaterial(o);

  const make = (k) => {
    if (k === "tsign") return glow({ map: atlas, color: 0xf0f0f0, toneMapped: false });
    if (k === "win") return glow({ map: atlas, color: 0xb8b0a4 });
    if (k === "ledR") return glow({ color: 0xff2a1c, toneMapped: false });
    if (k === "pane") return new THREE.MeshStandardMaterial({ color: 0x0b0f14, roughness: .07, metalness: .2 });
    if (["lamp", "warm", "glass"].includes(k)) return base[k];
    let m; if (LOOK[k]) { const [c, r, me, s] = LOOK[k]; m = new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: me }); if (s) { [m.map, m.normalMap] = SURF[s]; } if (k === "tprint") m.map = atlas; }
    else {                                                                          // same surface as on the exit. Its textures came from a glb, whose v axis points down
      m = base[k].clone(); for (const t of ["map", "normalMap", "roughnessMap", "metalnessMap"]) if (m[t]) m[t] = flipped(m[t]);
    }
    m.lightMap = lm; m.lightMapIntensity = Math.PI * lmScale; return m;
  };
  const seen = new Map(), flipped = (t) => { if (!seen.has(t)) { const c = t.clone(); c.repeat.y = -1; c.offset.y = 1; c.needsUpdate = true; seen.set(t, c); } return seen.get(t); };

  const dv = new DataView(buf), hl = dv.getUint32(0, true), H = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))), O = 4 + hl, pad = (n) => n + (-n & 3);
  const S = H.hi.map((h, i) => h - H.lo[i]);
  for (const p of H.parts) {
    let at = O + p.at; const take = (T, n) => { const a = new T(buf, at, n); at += pad(a.byteLength); return a; };
    const P = take(Uint16Array, p.nv * 3), N = take(Int8Array, p.nv * 4), U = take(Float32Array, p.nv * 2), W = take(Uint16Array, p.nv * 2), I = take(Uint32Array, p.ni), pos = new Float32Array(p.nv * 3), nor = new Int8Array(p.nv * 4);
    for (let i = 0; i < p.nv; i++) {                                                // plan (x, y, up) -> three (x, up, -y)
      pos[i * 3] = H.lo[0] + P[i * 3] / 65535 * S[0]; pos[i * 3 + 1] = H.lo[2] + P[i * 3 + 2] / 65535 * S[2]; pos[i * 3 + 2] = -(H.lo[1] + P[i * 3 + 1] / 65535 * S[1]);
      nor[i * 4] = N[i * 4]; nor[i * 4 + 1] = N[i * 4 + 2]; nor[i * 4 + 2] = -N[i * 4 + 1];
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(nor, 4), 3, 0, true)); g.setAttribute("uv", new THREE.BufferAttribute(U, 2)); g.setAttribute("uv1", new THREE.BufferAttribute(W, 2, true)); g.setIndex(new THREE.BufferAttribute(I, 1));
    const m = mats[p.name] ??= make(p.name), o = new THREE.Mesh(g, m); o.userData.mat = p.name; o.receiveShadow = ["paver", "asphalt", "mark", "stone", "tactile"].includes(p.name); if (p.name === "glass") o.renderOrder = 2; group.add(o); meshes.push(o);
  }
  return { group, meshes, mats, solids: D.solids, nodes: D.nodes, lights: D.lights, street: D.street };
}
