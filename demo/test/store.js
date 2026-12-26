// checks of the convenience store; run in the page with audio off. Frames are advanced by hand, so it also works in a hidden window.
window.STORE = (() => {
  const d = window.__demo, L = d.level, S = (L.alley || L).store, out = []; let bad = 0;
  const key = (c) => { dispatchEvent(new KeyboardEvent("keydown", { code: c })); dispatchEvent(new KeyboardEvent("keyup", { code: c })); }, nap = (ms) => new Promise((r) => setTimeout(r, ms));
  const run = async (s) => { d.run(s); }, go = (x, y, yaw, p = 0) => { L.spawnAt(x, y, 0, yaw); d.player.pitch = p; d.run(.4); }, ok = (n, v, x = "") => { out.push(`${v ? "ok  " : "FAIL"} ${n} ${x}`); if (!v) bad++; }, say = () => document.querySelector("#say").textContent;
  /** real key press: the store only listens while the level is running, so keep it running around the press */
  async function press(c) { for (let i = 0; i < 6; i++) { d.run(.02); await nap(60); } key(c); d.run(.05); }
  const W = { in: [-29.6, 17.66], till: [-30.5, 18.7] };
  async function all() {
    d.setPlaying(true); document.querySelector("#start").hidden = true; L.quiet = true; (L.alley || L).reset(); d.st.trigger = false; d.player.hp = 100;
    go(-27.5, 17.66, Math.PI / 2); d.keys.add("KeyW"); await run(1.2); d.keys.clear(); ok("walk in through the door", S.here(), d.player.pos.x.toFixed(2)); ok("greeting", /어서 오세요/.test(say()));
    go(-32.9, 19.4, 1.57, -.12); ok("aim", S.state.aim === "banana", S.state.prompt); await press("KeyE"); ok("take", S.state.basket[0] === "banana"); 
    go(-32.9, 20.6, 1.57, -.12); await press("KeyE"); go(-32.9, 17.6, 1.57, -.12); await press("KeyE"); await press("KeyE"); ok("four taken", S.state.basket.length === 4, S.state.basket); await press("KeyX"); ok("put back", S.state.basket.length === 3);
    go(...W.in, -Math.PI / 2); d.run(1); ok("door stays shut with unpaid goods", S.state.open < .1, say()); d.keys.add("KeyW"); d.run(1.2); d.keys.clear(); ok("cannot leave", S.here(), d.player.pos.x.toFixed(2));
    go(...W.till, 0, -.2); ok("till prompt", /계산하기/.test(S.state.prompt), S.state.prompt); await press("KeyE"); ok("scanning", S.state.sale === "scan"); d.run(2.6); ok("asks for card", S.state.sale === "pay", S.state.prompt); const w = S.state.wallet; await press("KeyE"); ok("paid", S.state.bag.length === 3 && S.state.wallet === w - S.state.spent && S.state.spent > 0, `${S.state.spent}원, 남은 ${S.state.wallet}원`); ok("receipt", document.querySelector("#receipt").children.length > 4);
    d.player.hp = 30; await press("Digit1"); d.run(2); ok("eat", d.player.hp > 30 && S.state.bag.length === 2, d.player.hp.toFixed(0));
    go(...W.in, -Math.PI / 2); d.keys.add("KeyW"); d.run(1.6); d.keys.clear(); ok("leave after paying", !S.here(), d.player.pos.x.toFixed(2)); const hp = d.player.hp; await press("Digit1"); d.run(2); ok("eat outside", d.player.hp > hp);
    // money runs out
    S.reset(); go(-32.9, 20.6, 1.57, -.12); for (let i = 0; i < 4; i++) await press("KeyE"); ok("four lunches", S.state.basket.length === 4, S.state.basket); go(...W.till, 0, -.2); await press("KeyE"); d.run(3); await press("KeyE"); ok("too expensive", S.state.wallet === 20000 && S.state.basket.length === 4, say()); await press("KeyX"); await press("KeyE"); d.run(3); await press("KeyE"); ok("one less works", S.state.bag.length === 3, S.state.wallet);
    // ice cream chest, both sides of the middle shelf, wall shelf
    S.reset(); const seen = new Set(); for (const [x, y] of [[-32.1, 18.8], [-31.6, 18.9], [-32.3, 17.9], [-31.2, 17.9], [-32.3, 16.0], [-31, 16.0], [-29.8, 17.9], [-33.4, 20], [-33.4, 18.3], [-33.4, 16.8]]) for (let a = 0; a < 24; a++) for (const p of [-1.1, -.8, -.5, -.25, 0]) { L.spawnAt(x, y, 0, a / 24 * 6.283); d.player.pitch = p; d.run(.017); if (S.state.aim) seen.add(S.state.aim); } ok("every product can be reached", seen.size === new Set(S.runs.filter((r) => r.sell).map((r) => r.kind)).size, seen.size);
    // a shot inside: goods fall, clerk hides, no sale until calm
    go(-32.9, 19.4, 1.57, -.12); await press("KeyE"); const n = S.slots.filter((s) => s.there).length; d.player.pitch = -.31; d.run(.05); d.fire(); d.run(.3); ok("shot knocks goods off", S.slots.filter((s) => s.there).length === n - 1); ok("clerk hides", S.state.fear > 0); go(...W.till, 0, -.2); await press("KeyE"); ok("no sale while afraid", !S.state.sale, say()); ok("still afraid while villains are near", (d.run(5), S.state.fear > 0) === L.enemies.some((e) => !e.dead && e.state !== "wait" && Math.hypot(e.pos.x + 28.6, -e.pos.z - 17.66) < 5)); for (const e of L.enemies) e.dead = true; d.run(2); await press("KeyE"); ok("sale once calm", !!S.state.sale); S.reset();
    { const T = L.THREE, c = S.clerk, h = new T.Vector3(); c.getObjectByName("head").getWorldPosition(h); const o = h.clone().add(new T.Vector3(0, .1, 2)), f = o.clone(), hit = L.raycast(f, new T.Vector3(0, 0, -1)); ok("bullets ignore the clerk", !hit || !hit.flesh, hit?.distance.toFixed(2)); }
    // villains find their way in
    d.st.mag = 0; d.st.reserve = 0; L.reset(); L.quiet = false; L.spawnAt(-32.6, 16.0, 0, 0); d.player.hp = 100; const g = L.enemies.filter((e) => e.g === 2); for (const e of g) e.wake(); let t = 0, came = false; while (t < 25 && !came) { d.player.hp = 100; d.run(.1); t += .1; came = g.some((e) => S.inside(e.pos.x, -e.pos.z)); } ok("villain comes in", came, t.toFixed(1) + " s"); let hurt = 0; for (let i = 0; i < 150 && !hurt; i++) { d.player.hp = 100; d.run(.1); if (d.player.hp < 100) hurt = i / 10; } ok("and can attack there", hurt > 0, hurt + " s"); 
    L.restart(); return `${bad} failed\n` + out.join("\n");
  }
  return { all, go, press };
})();
