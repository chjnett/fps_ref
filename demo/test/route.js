// Walks the player with real key presses: off the train, through the gates, up to the street and back, at any stop. Load after bot.js, audio off.
window.Route = (() => {
  const d = window.__demo, L = d.level, p = d.player, EYE = 1.62, dt = 1 / 60, HY = { gate: -17, street: 6 };
  const plan = () => { const q = L.plan(p.pos, {}); q.z -= EYE; return q; };
  /** steer toward plan point (x, y) */
  const steer = (x, y) => { const q = plan(), s = L.stn.side, dx = x - q.x, dy = y - q.y; p.yaw = Math.atan2(-s * dy, -s * dx); d.keys.clear(); d.keys.add("KeyW"); return Math.hypot(dx, dy); };
  let god = true, max = 0; const tick = () => { const y = p.pos.y; d.step(dt); max = Math.max(max, Math.abs(p.pos.y - y)); if (god) p.hp = 100; };
  function ride(stop, side) {                                   // jump to the moment the doors have opened at a stop
    L.restart(); d.setPlaying(true); L.trip.i = stop; if (stop === 5) { L.trip.i = 4; } L.trip.wait = 0; for (const e of L.enemies) e.hp = 0;
    if (stop === 5) { L.arrive(); const b = L.enemies.find((e) => e.kind === "boss"); b.hp = 1; b.hit(b.pos, b.pos.clone().set(0, 0, 1), "head"); L.trip.phase = "depart"; L.trip.t = 0; }
    let t = 0; while (!(L.trip.phase === "open" && L.stn.open >= 1 && (stop < 5 || L.trip.i === 5)) && t < 60) { t += dt; tick(); } return t;
  }
  /** follow the same node graph the villains use, in reverse */
  function go(tx, ty, tz, limit = 60) {
    let t = 0, stuck = 0, lx = 0, ly = 0; const N = L.nav, goal = { x: tx, y: ty, z: tz }, D = new Map(), nx = new Map();
    for (const n of N.nodes) D.set(n, N.nodes.indexOf(n) >= N.N && N.clear(n, goal) ? Math.hypot(n.x - tx, n.y - ty) : Infinity); const open = new Set(N.nodes);
    while (open.size) { let u = null; for (const n of open) if (!u || D.get(n) < D.get(u)) u = n; open.delete(u); for (const [v, c] of u.to) if (D.get(u) + c < D.get(v)) { D.set(v, D.get(u) + c); nx.set(v, u); } }
    while (t < limit) {
      t += dt; const q = plan(); if (Math.hypot(q.x - tx, q.y - ty) < .5 && Math.abs(q.z - tz) < .6) { d.keys.clear(); return +t.toFixed(1); }
      const me = { x: q.x, y: q.y, z: L.S.height(q.x, q.y, q.z) }; let w = null;
      if (N.clear(me, goal)) w = goal; else { let b = 1e9, n0; N.nodes.forEach((n, i) => { const k = Math.hypot(n.x - q.x, n.y - q.y); if (i >= N.N && k + D.get(n) < b && N.clear(me, n)) { b = k + D.get(n); n0 = n; } }); w = n0 && Math.hypot(n0.x - q.x, n0.y - q.y) < .4 ? nx.get(n0) || goal : n0; }
      if (w) steer(w.x, w.y); tick(); if (Math.hypot(q.x - lx, q.y - ly) < .004) stuck += dt; else stuck = 0; lx = q.x; ly = q.y; if (stuck > 2) return `STUCK at ${q.x.toFixed(2)},${q.y.toFixed(2)},${q.z.toFixed(2)}`;
    }
    d.keys.clear(); return "TIMEOUT";
  }
  function trip(stop, door = 6) {
    max = 0; const out = { stop, side: 0 }; ride(stop); const s = L.stn.side, N = L.nav, dz = N.nodes[door].x; out.side = s; p.pos.set(0, EYE, L.stn.mid + s * dz); p.vel.set(0, 0, 0);
    let t = 0; while (!p.out && t < 5) { t += dt; steer(dz, 2 + N.nodes[door].y); tick(); } out.off = p.out; if (!p.out) return out;
    out.up = go(0, HY.street, 0); out.goal = document.querySelector("#goal").textContent; out.feet = +plan().z.toFixed(2); out.phase = L.trip.phase; out.cleared = L.over;
    if (stop < 5) { for (let i = 0; i < 300; i++) { d.keys.clear(); tick(); } out.chasers = L.enemies.filter((e) => !e.dead).map((e) => { const q = L.plan(e.pos, {}); return `${e.kind}:${e.state}:${q.z > -.6 ? "street" : q.y > -17 ? "hall" : e.out ? "platform" : "train"}`; }).join(" "); out.dist = L.enemies.filter((e) => !e.dead).map((e) => +e.pos.distanceTo(p.pos).toFixed(1));
      out.back = go(dz, 2.6 + N.nodes[door].y, L.nav.nodes[0].z); t = 0; while (p.out && t < 6) { t += dt; steer(dz, N.nodes[door].y); tick(); } out.aboard = !p.out; d.keys.clear(); for (const e of [...L.enemies]) if (!e.dead) { e.hp = 1; e.hit(e.pos, e.pos.clone().set(0, 0, 1), "head"); } t = 0; while (L.trip.phase !== "cruise" && t < 50) { t += dt; tick(); if (Math.abs(p.pos.x) > .5) p.pos.x *= .98; } out.leaves = L.trip.phase + " " + t.toFixed(0) + "s"; }
    out.maxStep = +max.toFixed(3); return out;
  }
  return { trip, go, ride, plan, steer, tick };
})();
// Special cases: bosses fought in the street, a villain left behind, waiting in the doorway, dying outside.
window.edge = {
  board(door) { const d = __demo, L = d.level, p = d.player, s = L.stn.side, N = L.nav; const q = N.nodes[door]; let t = 0; while (!p.out && t < 5) { t += 1 / 60; Route.steer(q.x, 2 + q.y); Route.tick(); } return p.out; },
  put(door) { const L = __demo.level, p = __demo.player; p.pos.set(0, 1.62, L.stn.mid + L.stn.side * L.nav.nodes[door].x); p.vel.set(0, 0, 0); },
  /** lure a boss to the street and shoot it there */
  bossOutside(stop) {
    const d = __demo, L = d.level, p = d.player, o = { stop }; Route.ride(stop); edge.put(5); edge.board(5); o.up = Route.go(1, 8, 0); d.keys.clear(); const b = L.enemies.find((e) => e.cfg.bar), st = {}; let t = 0, best = 99, hurt = 0, hp = 100, lx = 0, idle = 0, still = 0;
    while (t < 45) { t += 1 / 60; const x0 = b.pos.x + b.pos.z; d.step(1 / 60); if (p.hp < hp) hurt += hp - p.hp; hp = p.hp = 100; p.dead = false; st[b.state] = (st[b.state] || 0) + 1 / 60; if (b.state === "come") { still = Math.abs(b.pos.x + b.pos.z - x0) < .0005 ? still + 1 / 60 : 0; idle = Math.max(idle, still); } best = Math.min(best, b.pos.distanceTo(p.pos)); }
    const q = L.plan(b.pos, {}); Object.assign(o, { where: [q.x, q.y, q.z].map((v) => +v.toFixed(1)).join(), best: +best.toFixed(1), hurt: Math.round(hurt), idle: +idle.toFixed(1), states: Object.fromEntries(Object.entries(st).map(([k, v]) => [k, +v.toFixed(1)])), amp: b.amp && +(L.plan(b.amp.position, {}).z - q.z).toFixed(2) });
    for (const e of [...L.enemies]) if (!e.dead) { e.hp = 1; e.hit(e.pos, e.pos.clone().set(0, 0, 1), "head"); } for (let i = 0; i < 90; i++) { p.hp = 100; d.step(1 / 60); } o.cleared = L.over; o.title = document.querySelector("#start h1").textContent; return o;
  },
  leftBehind() { const d = __demo, L = d.level, p = d.player, o = {}; Route.ride(0); edge.put(6); edge.board(6); Route.go(0, 6, 0); d.keys.clear(); for (let i = 0; i < 400; i++) Route.tick(); o.chasers = L.enemies.filter((e) => e.out).length; const n = L.nav.nodes[6]; p.pos.set(0, 1.62, L.stn.mid + L.stn.side * n.x); p.out = false; for (const e of L.enemies) { e.chase = () => {}; } let t = 0; while (L.trip.phase !== "cruise" && t < 60) { t += 1 / 60; Route.tick(); } o.leftAfter = Math.round(t); o.phase = L.trip.phase; o.alive = L.enemies.filter((e) => !e.dead).length; return o; },
  doorway() { const d = __demo, L = d.level, p = d.player; Route.ride(1); for (const e of [...L.enemies]) { e.obj.removeFromParent(); e.gone = e.dead = true; } edge.put(3); const s = L.stn.side; p.pos.x = s * 1.05; for (let i = 0; i < 60 * 20; i++) Route.tick(); const held = L.trip.phase; p.pos.x = 0; let t = 0; while (L.trip.phase !== "cruise" && t < 40) { t += 1 / 60; Route.tick(); } return { held, then: L.trip.phase, t: Math.round(t) }; },
  death() { const d = __demo, L = d.level, p = d.player; Route.ride(2); edge.put(6); edge.board(6); Route.go(0, -12, -3.42); d.damage(500, null); for (let i = 0; i < 60; i++) d.step(1 / 60); const o = { dead: p.dead, y: +d.cam.position.y.toFixed(2) }; L.restart(); d.setPlaying(true); for (let i = 0; i < 30; i++) Route.tick(); return Object.assign(o, { out: p.out, pos: p.pos.toArray().map((v) => +v.toFixed(1)).join(), phase: L.trip.phase, fog: L.S.group.parent.visible }); },
};
/** the wide street: walk to every corner of it, with villains behind; then see whether they really cross the road */
window.town = {
  walk() {
    const d = __demo, L = d.level, o = {}; Route.ride(1); for (const e of [...L.enemies]) { e.obj.removeFromParent(); e.gone = e.dead = true; } edge.put(6); edge.board(6); o.nodes = L.nav.nodes.length; o.lone = L.nav.nodes.filter((n) => !n.to.length).length;
    for (const [k, x, y] of [["exit", 0, 6], ["far", 20.6, 9.6], ["farN", 20.6, -24], ["roadN", 12, -25], ["nearN", 1, -24], ["nearS", 1, 24], ["roadS", 12, 30], ["farS", 21, 29], ["back", 0, 6]]) o[k] = Route.go(x, y, x > 4.8 && x < 18.8 ? -.15 : 0);
    return o;
  },
  chase() {
    const d = __demo, L = d.level, p = d.player, o = {}; Route.ride(2); edge.put(6); edge.board(6); o.over = Route.go(20.6, 9.6, 0); d.keys.clear(); let t = 0, first = 0, ms = 0, worst = 0;
    while (t < 25) { t += 1 / 60; const a = performance.now(); Route.tick(); const c = performance.now() - a; ms += c; worst = Math.max(worst, c); if (!first && L.enemies.some((e) => !e.dead && L.plan(e.pos, {}).x > 15 && e.out)) first = +t.toFixed(1); }
    o.firstAcross = first; o.where = L.enemies.filter((e) => !e.dead).map((e) => { const q = L.plan(e.pos, {}); return `${e.kind} ${q.x.toFixed(1)},${q.y.toFixed(1)}`; }); o.stepMs = +(ms / 1500).toFixed(2); o.worstMs = +worst.toFixed(1); return o;
  },
};
