// Autoplay used for balance checks: paste into the browser console, then bot(seed, maxSeconds, aimError)
window.d = window.__demo;
window.bot = (seed, maxT, err, god, auto) => {
  let s = seed; const R0 = Math.random; Math.random = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const L = d.level, p = d.player, V = p.pos.constructor, log = [], dt = 1 / 60; let t = 0, cool = 0, lw = 0, taken = {}, tm = {}, ph = 100, hold = 0, burst = 0, shoot = false, ox = 0, oy = 0;
  L.restart(); d.setPlaying(true);
  const won = () => L.bossDown ?? L.over;                       // balance runs stop when the boss falls; walking out is tested by route.js
  while (t < maxT && !won() && !p.dead) {
    t += dt; cool -= dt; const al = L.enemies.filter((e) => !e.dead && e.state !== "wait").sort((a, b) => a.pos.distanceTo(p.pos) - b.pos.distanceTo(p.pos)), n = L.notes.find((n) => n.pos.distanceTo(d.cam.position) < 3), tg = n || al.find((e) => !L.blocked(d.cam.position, e.b.head.getWorldPosition(new V()))) || al[0]; d.keys.clear(); d.st.trigger = false;
    p.wantCrouch = al.some((e) => e.state === "shout" || (e.state === "bang" && e.beat > 1));
    if (tg) {
      const q = n ? n.pos.clone() : tg.b.head.getWorldPosition(new V()); if (!n) q.y -= .12; const v = q.sub((d.view || d.cam).position), D = v.length(); p.yaw = Math.atan2(-v.x, -v.z); p.pitch = Math.asin(v.y / D); d.climb.p = d.climb.y = 0; if (auto ? (hold -= dt) < 0 : cool <= .02 && !shoot) { hold = .16; ox = (Math.random() - .5) * err; oy = (Math.random() - .5) * err; } p.yaw += ox; p.pitch += oy;
      if (auto) { burst += dt; if (burst > .85) burst = 0; d.st.trigger = D < 14 && burst < .5; } else if (cool <= 0 && D < 14 && !d.st.busy) { shoot = true; cool = .3 + Math.random() * .2; }
      if (d.st.mag === 0 && !d.st.busy) d.reload(); if (D > 14) d.keys.add("KeyW");
    } else { const k = L.pickups.slice().sort((a, b) => Math.abs(a.g.position.z - p.pos.z) - Math.abs(b.g.position.z - p.pos.z))[0]; p.pitch = 0; if (d.st.mag < 12 && d.st.reserve && !d.st.busy) d.reload(); const gz = k ? k.g.position.z : 0; if (Math.abs(gz - p.pos.z) > .5) { const s = gz < p.pos.z ? 1 : -1; p.yaw = s > 0 ? 0 : Math.PI; d.keys.add("KeyW"); const c = L.crates.find((c) => (p.pos.z - c.z) * s > -.3 && (p.pos.z - c.z) * s < 1.2); if (c) d.keys.add(c.x * s > 0 ? "KeyA" : "KeyD"); } }
    d.step(dt); { const g = L.stage; tm[g] = (tm[g] || 0) + (al.length ? dt : 0); if (p.hp < ph) taken[g] = (taken[g] || 0) + ph - p.hp; ph = p.hp; if (god) p.hp = ph = 100; } if (shoot) { d.fire(); shoot = false; } if (L.wave !== lw) { lw = L.wave; log.push([lw, Math.round(t), Math.round(p.hp), d.st.reserve + d.st.mag + d.st.chamber].join("/")); }
  }
  Math.random = R0; d.keys.clear(); d.st.trigger = false;
  return JSON.stringify({ t: Math.round(t), win: won(), dead: p.dead, hp: Math.round(p.hp), z: +p.pos.z.toFixed(1), grade: L.grade, acc: Math.round(d.st.hits / d.st.shots * 100), log, taken, tm, stage: L.stage, left: L.enemies.filter((e) => !e.dead).map((e) => [e.kind, e.state, +e.pos.z.toFixed(1), Math.round(e.hp)].join(":")) });
};
// average damage taken and seconds per stage, with the player kept alive
window.prof = (err, n, auto) => { const T = {}, M = {}, st = []; for (let s = 1; s <= n; s++) { const r = JSON.parse(bot(s * 7, 300, err, true, auto)); st.push(r.win ? "W" : "x" + r.stage); for (let g = 1; g <= 5; g++) { T[g] = (T[g] || 0) + (r.taken[g] || 0) / n; M[g] = (M[g] || 0) + (r.tm[g] || 0) / n; } } const f = (o) => Object.values(o).map((v) => Math.round(v)).join("/"); return `err ${err} dmg ${f(T)} sec ${f(M)} ${st.join("")}`; };
window.runs = (err, n, auto) => { const o = []; for (let s = 1; s <= n; s++) { const r = JSON.parse(bot(s * 7, 300, err, false, auto)); o.push((r.win ? "WIN" : r.dead ? "dead" : "STUCK") + "@" + r.stage + " " + r.t + "s acc" + r.acc); } return err + ": " + o.join(", "); };
