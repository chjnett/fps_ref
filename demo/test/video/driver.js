// plays from the last stop to the front door with ordinary key presses, one 1/60 s frame at a time
window.REC = (() => {
  const d = window.__demo, L = d.level, p = d.player, V = p.pos.constructor, F = 1 / 60;
  let seed = +(new URLSearchParams(location.search).get("seed") || 7); Math.random = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
  // game clock for the game's own setTimeout calls
  let clock = 0; const later = []; const realTO = window.setTimeout.bind(window); window.setTimeout = (f, ms = 0, ...a) => (later.push([clock + ms / 1000, f, a]), 0);
  const H = { gy: -17 }, wrap = (a) => ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  const inA = () => L.current === "subway";
  const plan = () => inA() ? (() => { const q = L.subway.plan(p.pos, {}); return { x: q.x, y: q.y }; })() : { x: p.pos.x, y: -p.pos.z };
  const heading = (dx, dy) => { if (!inA()) return Math.atan2(-dx, dy); const s = L.subway.stn.side; return Math.atan2(-s * dy, -s * dx); };
  let route = [], wi = 0, vy = 0, vp = 0, phase = "train", t = 0, aimT = 0, burst = 0, ox = 0, oy = 0, est = 0, door = 0, pauseT = 0, note = "";
  const look = (yaw, pitch, w) => { // critically damped camera
    const ey = wrap(yaw - p.yaw), ep = pitch - p.pitch; vy += (w * w * ey - 2 * w * vy) * F; vp += (w * w * ep - 2 * w * vp) * F; vy = Math.max(-5, Math.min(5, vy)); p.yaw += vy * F; p.pitch += vp * F; };
  const walk = (dir) => { const r = wrap(dir - p.yaw), k = []; const f = Math.cos(r), l = Math.sin(r); if (f > .38) k.push("KeyW"); if (f < -.38) k.push("KeyS"); if (l > .38) k.push("KeyA"); if (l < -.38) k.push("KeyD"); for (const c of k) d.keys.add(c); };
  function setup() {
    d.setPlaying(true); if (!d.tp.on) d.tp.toggle(); L.goStop(5); const A = L.subway; let g = 0;
    while (!(A.trip.phase === "arrive" && A.trip.i === 5 && -A.stn.off < 9) && g++ < 6000) d.step(F);
    const N = A.nav, s = A.stn.side, HGY = H.gy; door = N.nodes.slice(0, N.N).reduce((b, n, i) => Math.abs(n.x) < Math.abs(N.nodes[b].x) ? i : b, 0); const dn = N.nodes[door];
    p.pos.set(-s * .25, 1.62, A.stn.mid + s * dn.x + 1.3); p.vel.set(0, 0, 0); p.yaw = heading(0, 1) + .75; p.pitch = -.02;
    route = [[dn.x, dn.y], [dn.x, dn.y + 2.9]]; const lanes = N.nodes.filter((n) => Math.abs(n.y - (HGY - 1.3)) < .05), ln = lanes[Math.floor(lanes.length / 2)];
    route.push([dn.x * .5, dn.y + 3.6], [0, dn.y + 5.3], [ln.x, HGY - 1.3], [ln.x, HGY + 1.3], [0, -9.5], [0, -6]); wi = 0;
    return JSON.stringify({ g, side: s, door: dn.x, dy: dn.y, lane: ln.x, off: A.stn.off, nodes: N.nodes.slice(N.N).slice(0, 40).map((n) => [n.x, n.y, n.z].map((v) => +v.toFixed(1)).join()) });
  }
  const HOMEWAY = [[0, -9.5], [0, -5], [0, 2.9], [0, 4.6], [-.6, 8], [-1.6, 13], [-4, 16.6], [-8, 16.9], [-13, 16.7], [-18, 16.5], [-23, 16.8], [-26.2, 18.6], [-26.4, 23], [-26.4, 29], [-25.6, 32], [-25.3, 34.4], [-26.4, 35.9]];
  let wasA = true;
  function tick() {
    t += F; d.keys.clear(); d.st.trigger = false;
    if (inA() && L.subway.trip.phase !== "open" && !p.out) { look(heading(0, 1) + .75 * Math.max(0, 1 - t / 3.2), -.02, 3); return; }
    if (inA() && !p.out && L.subway.stn.open < 1) { look(heading(0, 1), 0, 3); return; }
    if (wasA && !inA()) { wasA = false; route = HOMEWAY; const q = plan(); wi = 0; while (wi < route.length - 1 && route[wi][1] < q.y + .5) wi++; }
    const q = plan(); let w = route[wi], dist = Math.hypot(w[0] - q.x, w[1] - q.y);
    const tight = inA() && wi < 6 ? .35 : .9; while (dist < (wi === route.length - 1 ? .2 : tight) && wi < route.length - 1) { wi++; w = route[wi]; dist = Math.hypot(w[0] - q.x, w[1] - q.y); }
    const dir = heading(w[0] - q.x, w[1] - q.y); let lookDir = dir; if (wi < route.length - 1 && dist < 1.6) { const n = route[wi + 1], k = 1 - dist / 1.6; lookDir = heading((w[0] - q.x) * (1 - k * .6) + (n[0] - q.x) * k * .6, (w[1] - q.y) * (1 - k * .6) + (n[1] - q.y) * k * .6); }
    if (!inA()) {
      const eye = d.view.position, al = L.enemies.filter((e) => !e.dead && e.state !== "wait").map((e) => { const h = e.b.head.getWorldPosition(new V()); return { e, h, D: h.distanceTo(eye), see: e.see }; }).sort((a, b) => a.D - b.D), tg = al.find((a) => a.see && a.D < 16);
      if (tg) {
        const c = tg.h.clone(); c.y -= tg.e.kind === "rusher" ? .32 : .2; const v = c.sub(eye), D = v.length(); if ((aimT -= F) < 0) { aimT = .22; ox = (Math.random() - .5) * .035; oy = (Math.random() - .5) * .022; }
        const yaw = Math.atan2(-v.x, -v.z) + ox, pit = Math.asin(v.y / D) + oy; look(yaw, pit, 13); est += F;
        const err = Math.hypot(wrap(yaw - ox - p.yaw), pit - oy - p.pitch) * D; burst += F; if (burst > .62) burst = 0; d.st.trigger = err < .32 && burst < .38 && est > .22 && !d.st.busy;
        const r = Math.atan2(-v.x, -v.z); if (tg.D < 4) walk(r + Math.PI); else if (tg.e.kind === "gunman") walk(r + (Math.floor(t / 1.1) % 2 ? 1 : -1) * Math.PI / 2); 
        if (d.st.mag === 0 && !d.st.busy) d.reload(); note = "fight"; pauseT = 0; return;
      }
      est = 0; if (al.length && al[0].D < 9 && (pauseT += F) < 1) { note = "wait"; look(lookDir, 0, 6); if (d.st.mag < 7 && !d.st.busy) d.reload(); return; }
      if (!al.length && d.st.mag < 11 && !d.st.busy && d.st.reserve) d.reload();
    }
    note = "walk"; const up = !inA() && q.y > -4.5 && q.y < 2.5 ? .12 : !inA() && q.y > 29 ? .06 : 0; look(lookDir + Math.sin(t * .55) * .05, up + Math.sin(t * .8) * .015, 4.2); walk(dir);
  }
  function step() { tick(); clock += F; d.run(F - 1e-6); for (let i = later.length; i--;) if (later[i][0] <= clock) { const [, f, a] = later.splice(i, 1)[0]; f(...a); } }
  const info = () => { const q = plan(); return { t: +t.toFixed(2), lv: L.current, x: +q.x.toFixed(2), y: +q.y.toFixed(2), wi, hp: Math.round(p.hp), kills: L.kills, note, ammo: d.st.mag + "/" + d.st.reserve, over: L.over, dead: p.dead, goal: document.querySelector("#goal").textContent }; };
  // sound: the game's own synthesiser, rendered in step with the pictures
  let ctx, done, at = 0; const SR = 48000;
  function audio(sec) { window.AudioContext = function () { ctx = new OfflineAudioContext(2, SR * sec, SR); ctx.resume0 = ctx.resume.bind(ctx); ctx.resume = () => Promise.resolve(); return ctx; }; document.querySelector("canvas").requestPointerLock = () => {}; document.querySelector("#start").click(); ctx.suspend(0).then(() => {}); done = ctx.startRendering(); }
  let gate = null;
  async function frameAudio(n) { if (n === 0) return; const s = ctx.suspend(n * F); await ctx.resume0(); await s; }
  const anim = () => { for (const a of document.getAnimations()) { if (a.__t === undefined) { a.__t = 0; a.pause(); } else a.__t += F * 1000; const end = a.effect.getComputedTiming().endTime; if (a.__t >= end) a.finish(); else a.currentTime = a.__t; } };
  const raf = () => new Promise((r) => requestAnimationFrame(() => r()));
  async function frame(n) { await frameAudio(n); step(); await raf(); anim(); return JSON.stringify(info()); }
  async function wav() { await ctx.resume0(); const b = await done, L0 = b.getChannelData(0), R0 = b.getChannelData(1), o = new Int16Array(L0.length * 2); for (let i = 0; i < L0.length; i++) { o[2 * i] = Math.max(-1, Math.min(1, L0[i])) * 32767; o[2 * i + 1] = Math.max(-1, Math.min(1, R0[i])) * 32767; } window.__pcm = new Uint8Array(o.buffer); return window.__pcm.length; }
  const pcm = (a, n) => { let s = ""; const c = window.__pcm.subarray(a, a + n); for (let i = 0; i < c.length; i += 32768) s += String.fromCharCode(...c.subarray(i, i + 32768)); return btoa(s); };
  return { setup, step, info, audio, frame, wav, pcm, realTO };
})();
