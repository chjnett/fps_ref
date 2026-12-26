// All surface detail is drawn at load time: no external image files. Every brand, line and station is fictional.
import * as THREE from "three";
const cv = (w, h, f) => { const c = document.createElement("canvas"); c.width = w; c.height = h; f(c.getContext("2d"), w, h); return c; };
const tex = (c, rx = 1, ry = 1, srgb = true) => { const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
const R = (a, b) => a + Math.random() * (b - a), KO = '"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif', GAIN = 1.0;
function wrap(w, h, x, y, r, f) { for (const dx of [0, w, -w]) for (const dy of [0, h, -h]) if (x + dx > -r && x + dx < w + r && y + dy > -r && y + dy < h + r) f(x + dx, y + dy); }
function speck(g, w, h, base, cols, n, r0, r1) { g.fillStyle = base; g.fillRect(0, 0, w, h); for (let i = 0; i < n; i++) { g.fillStyle = cols[Math.random() * cols.length | 0]; const r = R(r0, r1); wrap(w, h, R(0, w), R(0, h), r, (x, y) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }); } }
function smudge(g, w, h, n, a, lo = 20, hi = 120) { for (let i = 0; i < n; i++) { const r = R(lo, hi), c = Math.random() < .5 ? "0,0,0" : "255,255,255"; wrap(w, h, R(0, w), R(0, h), r, (x, y) => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r); }); } }

export function carMaterials(lm, scale) {
  const S = (o, k = 1) => { const m = new THREE.MeshStandardMaterial(o); m.lightMap = lm; m.lightMapIntensity = m.userData.lm = Math.PI * scale * k * GAIN; return m; };
  const floorC = cv(1024, 1024, (g, w, h) => { speck(g, w, h, "#8c8f92", ["#6f7377", "#a5a8aa", "#5b6066", "#b9bcbc", "#7a6f66"], 26000, .5, 2.1); smudge(g, w, h, 26, .05); });
  const floorR = cv(1024, 1024, (g, w, h) => { g.fillStyle = "rgb(0,96,0)"; g.fillRect(0, 0, w, h); smudge(g, w, h, 60, .10); g.strokeStyle = "rgba(255,255,255,.07)"; for (let i = 0; i < 240; i++) { g.lineWidth = R(.5, 2); g.beginPath(); const x = R(0, w), y = R(0, h); g.moveTo(x, y); g.lineTo(x + R(-140, 140), y + R(-30, 30)); g.stroke(); } });
  const brush = cv(512, 512, (g, w, h) => { g.fillStyle = "rgb(0,92,0)"; g.fillRect(0, 0, w, h); for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(${Math.random() < .5 ? "0,0,0" : "255,255,255"},${R(.02, .10)})`; g.fillRect(0, R(0, h), w, R(.5, 1.6)); } smudge(g, w, h, 22, .12, 15, 70); });
  const wallC = cv(512, 512, (g, w, h) => { speck(g, w, h, "#dedcd3", ["#d3d1c7", "#e6e4db"], 2600, .5, 1.6); smudge(g, w, h, 16, .025); });
  const seatC = cv(256, 256, (g, w, h) => { g.fillStyle = "#1c5c8f"; g.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 4) for (let x = 0; x < w; x += 4) { g.fillStyle = `rgba(${((x + y) / 4) % 2 ? "0,0,20" : "150,200,255"},${R(.03, .13)})`; g.fillRect(x, y, 4, 4); } });
  const tact = cv(128, 128, (g, w, h) => { g.fillStyle = "#e0a10d"; g.fillRect(0, 0, w, h); for (let y = 16; y < h; y += 32) for (let x = 16; x < w; x += 32) { const q = g.createRadialGradient(x - 3, y - 3, 1, x, y, 11); q.addColorStop(0, "#ffd45a"); q.addColorStop(.8, "#c98d06"); q.addColorStop(1, "rgba(120,80,0,0)"); g.fillStyle = q; g.beginPath(); g.arc(x, y, 11, 0, 7); g.fill(); } });
  return {
    floor: S({ map: tex(floorC, .8, .8), roughnessMap: tex(floorR, .37, .37, false), roughness: 1 }), wall: S({ map: tex(wallC, .7, .7), roughness: .38 }),
    steel: S({ color: 0xc4c7ca, metalness: .86, roughness: 1, roughnessMap: tex(brush, .9, .9, false) }, 1.2), ceiling: S({ color: 0xe6e5df, roughness: .55 }), seat: S({ map: tex(seatC, 6, 6), roughness: .72 }), seatpink: S({ color: 0xc2466f, roughness: .7 }),
    rubber: S({ color: 0x17181a, roughness: .75 }), dark: S({ color: 0x2b2d31, roughness: .5, metalness: .3 }), tactile: S({ map: tex(tact, 7, 7), roughness: .6 }), red: S({ color: 0xb01c17, roughness: .32 }), bellows: S({ color: 0x33353a, roughness: .85 }),
    frost: S({ color: 0xb9c7ca, roughness: .28, transparent: true, opacity: .80, side: THREE.DoubleSide }), ad: S({ roughness: .3 }), screen: new THREE.MeshBasicMaterial({ color: 0xdddddd }), light: new THREE.MeshBasicMaterial({ color: 0xffffff }),
    glass: new THREE.MeshStandardMaterial({ color: 0x05070a, roughness: .04, metalness: 0, transparent: true, opacity: .42 }),
    steelplain: new THREE.MeshStandardMaterial({ color: 0xa9acb0, metalness: .8, roughness: .42 }), handle: new THREE.MeshStandardMaterial({ color: 0xe3ab1c, roughness: .35 }), belt: new THREE.MeshStandardMaterial({ color: 0x3a3c40, roughness: .6 }),
  };
}
const clamped = (t) => { t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.flipY = false; t.needsUpdate = true; return t; };      // glTF UVs start at the top
export const POSTERS = 7;
export function posterAtlas() {
  const W = 768, H = 192, P = [
    ["#123c69", "#ffd166", "새벽까지 달린다", "막차 24시 해장국", "한빛역 3번 출구"], ["#f3efe6", "#b3261e", "쩍벌 금지", "옆 사람도 요금 냈습니다", "한빛도시철도 이용 캠페인"], ["#0f5132", "#ffffff", "합격은 새치기 없이", "정도 공무원 학원", "개강 매월 1일"],
    ["#fbe4e7", "#a61e4d", "통화는 작게", "사랑은 크게", "함께 쓰는 열차, 한 칸의 예의"], ["#1d1d1f", "#7ee0ff", "이어폰을 꺼내세요", "스피커는 넣어 두세요", "소음 없는 객실 만들기"], ["#fff4d6", "#7a3e00", "제철 감귤 10kg", "시장에서 문 앞까지", "보따리 배송"],
    ["#3a2416", "#f2d9a0", "삑사리는 이제 그만", "단소 수행평가 대비반", "한빛국악원 · 일주일 완성"]];
  return clamped(tex(cv(W * POSTERS, H, (g) => P.forEach(([bg, fg, a, b, c], i) => { g.save(); g.beginPath(); g.rect(i * W, 0, W, H); g.clip(); g.translate(i * W, 0); g.fillStyle = bg; g.fillRect(0, 0, W, H); g.fillStyle = fg; g.globalAlpha = .13; g.beginPath(); g.arc(W - 90, H * .5, 150, 0, 7); g.fill(); g.beginPath(); g.arc(W - 170, H * 1.1, 110, 0, 7); g.fill(); g.globalAlpha = 1; g.font = `800 66px ${KO}`; g.fillText(a, 34, 82); g.font = `600 36px ${KO}`; g.fillText(b, 36, 130); g.globalAlpha = .75; g.font = `500 22px ${KO}`; g.fillText(c, 37, 166); g.restore(); }))));
}
export function lcd() {
  const c = cv(768, 154, () => {}), g = c.getContext("2d"), t = clamped(tex(c));
  return { tex: t, draw(name, arrived, time, en = "Hanbit") {
    g.fillStyle = "#081a2e"; g.fillRect(0, 0, 768, 154); g.fillStyle = "#e0935a"; g.fillRect(0, 0, 768, 10); g.fillStyle = "#9fc3e6"; g.font = `600 30px ${KO}`; g.fillText(arrived ? "이번 역 도착" : "다음 역", 30, 58); g.fillStyle = "#fff"; g.font = `800 66px ${KO}`; g.fillText(name, 30, 128); g.font = `600 34px ${KO}`; g.fillStyle = "#cfe3f7"; const nx = 30 + (g.font = `800 66px ${KO}`, g.measureText(name).width) + 18; g.font = `600 30px ${KO}`; g.fillText(Math.floor(time / 4) % 2 ? en : "막차 운행 중", nx, 124);
    for (let i = 0; i < 6; i++) { g.fillStyle = i <= Math.floor(time * 1.5) % 6 ? "#e0935a" : "#27425e"; g.beginPath(); g.arc(470 + i * 52, 62, 10, 0, 7); g.fill(); } t.needsUpdate = true; } };
}
export function tunnelTexture() {
  return tex(cv(2048, 256, (g, w, h) => {
    g.fillStyle = "#0b0c0d"; g.fillRect(0, 0, w, h); for (let i = 0; i < 500; i++) { g.fillStyle = `rgba(${Math.random() < .6 ? "0,0,0" : "70,66,60"},${R(.05, .3)})`; g.fillRect(R(0, w), R(0, h), R(4, 80), R(1, 9)); }
    for (const [y, c] of [[70, "#1f2124"], [78, "#26231f"], [88, "#1b1d1f"], [150, "#1c1c1c"]]) { g.fillStyle = c; g.fillRect(0, y, w, 4); } for (let x = 0; x < w; x += 128) { g.fillStyle = "rgba(0,0,0,.6)"; g.fillRect(x, 0, 6, h); }
    for (const x of [340, 1364]) { const q = g.createRadialGradient(x, 96, 0, x, 96, 170); q.addColorStop(0, "rgba(255,226,170,.85)"); q.addColorStop(.12, "rgba(255,190,110,.35)"); q.addColorStop(1, "rgba(255,170,90,0)"); g.fillStyle = q; g.fillRect(x - 170, 0, 340, h); g.fillStyle = "#fff3d8"; g.fillRect(x - 22, 90, 44, 9); }
  }), 5, 1);
}
export function boxTexture() {
  return tex(cv(512, 512, (g, w, h) => {
    g.fillStyle = "#a57c4e"; g.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 5) { g.fillStyle = `rgba(60,35,10,${R(.02, .10)})`; g.fillRect(x, 0, 2, h); } smudge(g, w, h, 12, .06); g.fillStyle = "rgba(214,190,150,.75)"; g.fillRect(0, h * .46, w, 44); g.strokeStyle = "rgba(60,35,12,.6)"; g.lineWidth = 5; g.strokeRect(2, 2, w - 4, h - 4);
    g.textAlign = "center"; g.fillStyle = "#b4441a"; g.font = `800 92px ${KO}`; g.fillText("감귤", w / 2, 170); g.fillStyle = "#4b2c12"; g.font = `700 46px ${KO}`; g.fillText("10kg 특품", w / 2, 380); g.font = `600 30px ${KO}`; g.fillText("던지지 마세요", w / 2, 440);
  }));
}
/* floating danso notes: the old jeongganbo note names 중 임 무 황 태 */
export const noteTextures = () => ["仲", "林", "無", "黃", "太"].map((ch) => tex(cv(128, 128, (g) => { const q = g.createRadialGradient(64, 64, 10, 64, 64, 62); q.addColorStop(0, "rgba(255,190,90,.95)"); q.addColorStop(.6, "rgba(220,90,30,.55)"); q.addColorStop(1, "rgba(200,60,20,0)"); g.fillStyle = q; g.fillRect(0, 0, 128, 128); g.fillStyle = "#fff8e6"; g.font = `800 66px ${KO}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(ch, 64, 68); })));
/* ---------- station platform ---------- */
export function stationTextures() {
  const floor = tex(cv(512, 512, (g, w, h) => { speck(g, w, h, "#a9a59c", ["#8f8b83", "#bdb9b0", "#77736c", "#cbc7be"], 9000, .5, 1.8); g.strokeStyle = "rgba(60,56,50,.55)"; g.lineWidth = 3; g.strokeRect(0, 0, w, h); smudge(g, w, h, 8, .05); }));
  const tactile = tex(cv(64, 64, (g, w, h) => { g.fillStyle = "#e0a10d"; g.fillRect(0, 0, w, h); for (const y of [16, 48]) for (const x of [16, 48]) { g.fillStyle = "#b97f04"; g.beginPath(); g.arc(x + 1, y + 2, 9, 0, 7); g.fill(); g.fillStyle = "#f7bf33"; g.beginPath(); g.arc(x, y, 8, 0, 7); g.fill(); } }));
  // light falls off toward the floor and is painted in, so the wall needs no real lamps
  const wall = tex(cv(1024, 794, (g, w, h) => {
    g.fillStyle = "#b9bdb8"; g.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 64) for (let x = 0; x < w; x += 128) { const v = R(-7, 7); g.fillStyle = `rgb(${186 + v},${191 + v},${186 + v})`; g.fillRect(x + 1.5, y + 1.5, 125, 61); }
    g.fillStyle = "#c26a35"; g.fillRect(0, 500, w, 26); g.fillStyle = "#5b6065"; g.fillRect(0, h - 40, w, 40);
    const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, "rgba(255,252,240,.35)"); q.addColorStop(.35, "rgba(0,0,0,0)"); q.addColorStop(1, "rgba(0,0,0,.42)"); g.fillStyle = q; g.fillRect(0, 0, w, h);
  }));
  const column = tex(cv(256, 512, (g, w, h) => { g.fillStyle = "#d3d4cf"; g.fillRect(0, 0, w, h); g.strokeStyle = "rgba(90,90,85,.4)"; g.lineWidth = 2; for (let y = 0; y < h; y += 64) g.strokeRect(0, y, w, 64); g.fillStyle = "#c26a35"; g.fillRect(0, 300, w, 14); }));
  const c = cv(1024, 213, () => {}), g = c.getContext("2d"), t = tex(c); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  const name = { tex: t, draw(ko, en, prev = "", next = "") {
    g.fillStyle = "#f4f4f0"; g.fillRect(0, 0, 1024, 213); g.fillStyle = "#e0935a"; g.fillRect(0, 158, 1024, 55); g.textAlign = "center"; g.fillStyle = "#17191c"; g.font = `800 98px ${KO}`; g.fillText(ko, 512, 104); g.font = `600 32px ${KO}`; g.fillStyle = "#4a4e53"; g.fillText(en, 512, 145);
    g.fillStyle = "#fff"; g.font = `700 36px ${KO}`; g.textAlign = "left"; if (prev) g.fillText("◀ " + prev, 30, 199); g.textAlign = "right"; if (next) g.fillText(next + " ▶", 994, 199); t.needsUpdate = true;
  } };
  return { floor, tactile, wall, column, name };
}
