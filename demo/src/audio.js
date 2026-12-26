// All sounds are synthesised, no sample files. Real projects layer recorded samples the same way: crack + body + mechanics + tail.
let ac, out, verb, noiseBuf;
export function unlockAudio() {
  if (ac) return void ac.resume();
  ac = new AudioContext(); out = ac.createDynamicsCompressor(); out.threshold.value = -12; out.ratio.value = 5; out.release.value = .12;
  const g = ac.createGain(), sat = ac.createWaveShaper(), c = new Float32Array(2049); g.gain.value = .3;                // soft clip: rapid fire can never go past full scale
  for (let i = 0; i < 2049; i++) { const x = (i - 1024) / 1024 * 2.5, k = .7; c[i] = Math.abs(x) < k ? x : Math.sign(x) * (k + (1 - k) * Math.tanh((Math.abs(x) - k) / (1 - k))); }
  sat.curve = c; out.connect(g).connect(sat).connect(ac.destination);
  const n = ac.sampleRate; noiseBuf = ac.createBuffer(1, n, n); const d = noiseBuf.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const L = n * 1.5 | 0, ir = ac.createBuffer(2, L, n); for (let c = 0; c < 2; c++) { const x = ir.getChannelData(c); for (let i = 0; i < L; i++) x[i] = (Math.random() * 2 - 1) * Math.exp(-i / n * 5.2); }
  verb = ac.createConvolver(); verb.buffer = ir; const w = ac.createGain(); w.gain.value = .32; verb.connect(w).connect(out);
}
function noise(t, dur, type, f0, f1, q, vol, wet = 0) {
  const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = noiseBuf; s.loop = true;
  f.type = type; f.Q.value = q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
  s.connect(f).connect(g).connect(out); if (wet) { const w = ac.createGain(); w.gain.value = wet; g.connect(w).connect(verb); }
  s.start(t, Math.random() * .8); s.stop(t + dur + .02);
}
function tone(t, dur, f0, f1, vol, type = "sine", wet = 0) {
  const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0001, t + dur); o.connect(g).connect(out); if (wet) { const w = ac.createGain(); w.gain.value = wet; g.connect(w).connect(verb); }
  o.start(t); o.stop(t + dur + .02);
}
const click = (t, f, vol, d = .035) => { noise(t, d, "bandpass", f, f * .7, 2.2, vol, .15); tone(t, d * .8, f * .55, f * .4, vol * .25, "square"); };
const R = (a) => 1 + (Math.random() - .5) * a, S = (fn) => (...a) => { if (ac) fn(ac.currentTime, ...a); };
export const sfx = {
  shot: S((t, last) => { const r = R(.08); noise(t, .02, "highpass", 2500, 1800, .7, 1.1, .5); noise(t, .20, "lowpass", 6200 * r, 260, .8, 1.5, 1); noise(t, .09, "bandpass", 1100 * r, 420, .9, 1.2, .6); tone(t, .16, 165 * r, 42, 1.3, "sine", .4); click(t + .045, 3300, .16); click(t + .085, last ? 1500 : 2500, last ? .4 : .22); }),
  dry: S((t) => click(t, 3000, .35)), cloth: S((t) => noise(t, .16, "bandpass", 900, 1700, .8, .07)),
  magOut: S((t) => { click(t, 2600, .4); noise(t + .03, .13, "bandpass", 1500, 700, 1.4, .22); }),
  magTouch: S((t) => { click(t, 1900, .3); noise(t + .02, .12, "bandpass", 900, 1700, 1.5, .16); }),
  magIn: S((t) => { click(t, 1300, .75, .05); tone(t, .07, 210, 95, .45); click(t + .03, 2900, .35); }),
  slide: S((t) => { noise(t, .05, "bandpass", 2100, 3200, 1.6, .3); click(t + .045, 1700, .95, .06); tone(t + .045, .06, 260, 120, .4); click(t + .07, 3600, .3); }),
  shell: S((t, v) => { const f = 4300 * R(.3); tone(t, .11, f, f * .98, .07 * v, "sine", .5); tone(t, .07, f * 1.62, f * 1.6, .04 * v, "sine", .5); }),
  mag: S((t, v) => { click(t, 800, .4 * v, .06); tone(t, .08, 190, 110, .25 * v); }),
  ping: S((t, d, k = 1) => { t += d / 340; const f = 1450 * R(.12) / (k < 1 ? .7 : 1); for (const [m, g, l] of [[1, .22, .7], [2.76, .12, .4], [5.4, .07, .2]]) tone(t, l * k, f * m, f * m * .995, g * k, "sine", .6); click(t, 3000, .3); }),
  thud: S((t, d) => noise(t + d / 340, .09, "lowpass", 1400, 200, .8, .25, .3)),
  flesh: S((t) => { noise(t, .07, "lowpass", 1100, 220, .9, .7, .1); tone(t, .06, 150, 70, .35); }),
  hurt: S((t) => { noise(t, .12, "lowpass", 700, 120, 1, .9, .1); tone(t, .16, 105, 48, .8); }),
  enemyShot: S((t, d) => { t += d / 340; const v = Math.min(1, 5 / (3 + d)); noise(t, .02, "highpass", 2200, 1500, .7, .6 * v, .5); noise(t, .22, "lowpass", 3600 * R(.1), 240, .8, 1.3 * v, 1); tone(t, .14, 150, 45, .9 * v, "sine", .4); }),
  whiz: S((t) => noise(t, .09, "bandpass", 5200, 1400, 3, .3, .1)),
  swing: S((t) => noise(t, .2, "bandpass", 500, 1500, 1.5, .4)), thwack: S((t) => { noise(t, .06, "bandpass", 1500, 600, 1, .9); tone(t, .1, 180, 70, .7); }),
  // danso: airy bamboo flute = soft sine stack + breath noise + slow wide vibrato (yoseong). Notes 중 임 무 황 태
  toot: S((t, n = 0, dur = .34) => {
    const f = [830.6, 932.3, 1108.7, 1244.5, 1396.9][n % 5] * R(.012), g = ac.createGain(), vib = ac.createOscillator(), vg = ac.createGain(); vib.frequency.value = 5.2; vg.gain.setValueAtTime(0, t); vg.gain.linearRampToValueAtTime(f * .022, t + dur); vib.connect(vg);
    g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(.24, t + Math.min(.045, dur * .3)); g.gain.setValueAtTime(.21, t + dur * .7); g.gain.exponentialRampToValueAtTime(.0001, t + dur + .12); g.connect(out); g.connect(verb);
    for (const [m, a] of [[1, 1], [2, .28], [3, .07]]) { const o = ac.createOscillator(), og = ac.createGain(); o.frequency.setValueAtTime(f * m * .965, t); o.frequency.exponentialRampToValueAtTime(f * m, t + .05); vg.connect(o.frequency); og.gain.value = a; o.connect(og).connect(g); o.start(t); o.stop(t + dur + .15); }
    vib.start(t); vib.stop(t + dur + .15); noise(t, dur + .05, "bandpass", f * 2.1, f * 1.9, 1.6, .13, .3);
  }),
  squeak: S((t) => { const o = ac.createOscillator(), g = ac.createGain(), f = 1500 * R(.2); o.type = "triangle"; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f * 1.9, t + .05); o.frequency.exponentialRampToValueAtTime(f * 1.25, t + .11); o.frequency.exponentialRampToValueAtTime(f * 2.1, t + .2); g.gain.setValueAtTime(.2, t); g.gain.exponentialRampToValueAtTime(.0001, t + .24); o.connect(g).connect(out); g.connect(verb); o.start(t); o.stop(t + .26); noise(t, .2, "bandpass", 3200, 4600, 3, .16, .3); }),
  bamboo: S((t) => { for (const [f, a, l] of [[620, .34, .07], [1480, .2, .045], [2550, .1, .03]]) tone(t, l, f * R(.1), f * .93, a, "sine", .35); noise(t, .025, "bandpass", 2400, 1500, 1.2, .6, .2); }),
  // bamboo on a long steel tube: a dry knock, then inharmonic free-tube modes ringing down the car
  clang: S((t, d, i = 0) => { t += d / 340; const v = Math.min(1, 7 / (4 + d)), f = 392 * (1 + i * .012) * R(.015); for (const [m, g, l] of [[1, .30, 1.1], [2.76, .24, .75], [5.40, .13, .42], [8.93, .06, .22]]) tone(t, l, f * m, f * m * .998, g * v, "sine", .9); tone(t, .05, 640, 560, .4 * v, "sine", .3); noise(t, .02, "bandpass", 2600, 1700, 1.2, .5 * v, .4); }),
  grunt: S((t, k = 1) => { const f = 135 * k * R(.35); for (const m of [1, 2.02, 3.1]) tone(t, .2, f * m, f * m * .62, .13 / m, "sawtooth", .3); noise(t, .16, "bandpass", 900, 500, 2, .14, .3); }),
  stage: S((t) => { tone(t, .9, 73, 70, .6, "sawtooth", .6); tone(t, .8, 146, 145, .22, "triangle", .7); noise(t, .35, "lowpass", 900, 120, .8, .5, .7); }),
  pickup: S((t) => { tone(t, .08, 660, 660, .12, "triangle"); tone(t + .07, .14, 990, 990, .12, "triangle"); }),
  chime: S((t) => [[0, 659], [.32, 784], [.64, 1047], [1.0, 784]].forEach(([d, f]) => { tone(t + d, .7, f, f, .10, "sine", .9); tone(t + d, .5, f * 2, f * 2, .03, "sine", .9); })),
  sonic: S((t) => { for (const f of [92, 138, 231, 415]) tone(t, 1.1, f, f * .55, .26, "sawtooth", .9); noise(t, .9, "bandpass", 700, 2600, 3, .5, 1); tone(t, .8, 1900, 2700, .09, "square", .9); }),
  power: S((t) => { tone(t, .7, 120, 34, .7, "sawtooth", .6); click(t, 700, .8, .08); }), brake: S((t) => { noise(t, 3.8, "bandpass", 3300, 2100, 14, .16, .8); noise(t + 3.6, 1.1, "highpass", 3800, 2600, .6, .16, .5); }),
  doorOpen: S((t) => { for (const [d, f] of [[0, 880], [.22, 698]]) tone(t + d, .5, f, f, .13, "sine", .6); noise(t + .1, .35, "highpass", 3000, 1500, .7, .28, .4); noise(t + .3, .8, "bandpass", 900, 500, 1.4, .3, .4); click(t + 1.1, 500, .7, .09); }),
  doorClose: S((t) => { for (let i = 0; i < 4; i++) tone(t + i * .2, .13, 1175, 1175, .11, "square", .3); noise(t + .9, .9, "bandpass", 700, 1100, 1.4, .3, .4); click(t + 2.0, 380, .9, .12); noise(t + 2.05, .3, "highpass", 2500, 1200, .7, .22, .3); }),
  beep: S((t) => { tone(t, .09, 2093, 2093, .16, "sine", .3); tone(t + .11, .13, 2637, 2637, .16, "sine", .3); }), alarm: S((t) => { for (let i = 0; i < 4; i++) tone(t + i * .16, .11, 1480, 1400, .13, "square", .4); }),
  // convenience store
  bell: S((t) => [[0, 988], [.16, 784], [.32, 880], [.48, 1175]].forEach(([d, f]) => { tone(t + d, .45, f, f, .11, "triangle", .5); tone(t + d, .3, f * 2, f * 2, .03, "sine", .5); })), scan: S((t) => tone(t, .11, 1976, 1976, .16, "square", .15)), deny: S((t) => { for (const d of [0, .16]) tone(t + d, .12, 330, 320, .16, "square", .2); }),
  paid: S((t) => { tone(t, .1, 1319, 1319, .14, "triangle", .2); tone(t + .1, .1, 1568, 1568, .14, "triangle", .2); tone(t + .2, .25, 2093, 2093, .14, "triangle", .3); for (let i = 0; i < 9; i++) noise(t + .6 + i * .07, .05, "bandpass", 2600, 2200, 3, .12, .1); }), slideDoor: S((t) => { noise(t, .55, "bandpass", 700, 1100, 1.2, .22, .3); click(t + .5, 500, .3, .06); }),
  rustle: S((t) => { for (let i = 0; i < 4; i++) noise(t + i * .04 * R(.5), .05, "highpass", 3200 * R(.5), 2400, .8, .15, .1); }), gulp: S((t) => { click(t, 2600, .3); for (const d of [.2, .45, .68]) tone(t + d, .09, 230, 120, .3, "sine", .1); }), bite: S((t) => { for (const d of [0, .24, .46, .66]) noise(t + d, .07, "bandpass", 1900 * R(.3), 900, 1.4, .25, .05); }),
  door: S((t) => { noise(t, .7, "bandpass", 1300, 650, 1.5, .26, .3); click(t + .75, 600, .7, .08); }),
};
/* looping beds: the running train and the boss's cheap karaoke amp */
let bed, amp;
export const loops = {
  train(on, speed = 1) {
    if (!ac) return; const t = ac.currentTime;
    if (!bed) {
      const g = ac.createGain(), mk = (type, f, q, v) => { const s = ac.createBufferSource(), b = ac.createBiquadFilter(), a = ac.createGain(); s.buffer = noiseBuf; s.loop = true; b.type = type; b.frequency.value = f; b.Q.value = q; a.gain.value = v; s.connect(b).connect(a).connect(g); s.start(); return a; };
      mk("lowpass", 130, .8, .85); mk("bandpass", 420, .7, .10); mk("bandpass", 2300, 1.2, .018); g.gain.value = 0; g.connect(out); bed = { g, next: 0 };
    }
    bed.g.gain.setTargetAtTime(on ? .34 * speed : 0, t, .4);
    if (on && speed > .15 && t > bed.next) { bed.next = t + 1.05 / speed; for (const d of [0, .13]) { noise(t + d, .07, "lowpass", 420, 90, 1, .34 * speed); tone(t + d, .07, 95, 50, .28 * speed); } }
  },
  amp(on, dist = 10) {
    if (!ac) return; const t = ac.currentTime;
    if (!amp) { const b = ac.createBiquadFilter(), sh = ac.createWaveShaper(), g = ac.createGain(); b.type = "bandpass"; b.frequency.value = 1100; b.Q.value = .7; const c = new Float32Array(257); for (let i = 0; i < 257; i++) c[i] = Math.tanh((i - 128) / 128 * 4); sh.curve = c; sh.connect(b).connect(g).connect(out); g.connect(verb); g.gain.value = 0; amp = { in: sh, g, next: 0, i: 0 }; }
    amp.g.gain.setTargetAtTime(on ? Math.min(.34, 1.5 / (2 + dist)) : 0, t, .15); if (!on) { amp.next = 0; return; }
    if (!amp.next) amp.next = t + .05;
    const N = [57, 60, 62, 64, 67, 69, 72], mel = [5, 4, 3, 4, 2, -1, 3, 2, 1, 2, 0, -1, 2, 3, 4, -1, 5, 5, 6, 5, 4, -1, 3, 4, 2, 1, 0, 1, 0, -1, -1, -1], bass = [45, 52, 45, 52, 50, 57, 52, 40];      // original two-beat tune in A minor pentatonic
    while (amp.next < t + .15) {
      const at = amp.next, i = amp.i++, hz = (n) => 440 * 2 ** ((n - 69) / 12), v = (f, l, g, type) => { const o = ac.createOscillator(), a = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f, at); if (type === "square") { o.frequency.linearRampToValueAtTime(f * 1.012, at + l * .5); o.frequency.linearRampToValueAtTime(f, at + l); } a.gain.setValueAtTime(g, at); a.gain.exponentialRampToValueAtTime(.001, at + l); o.connect(a).connect(amp.in); o.start(at); o.stop(at + l + .02); };
      const m = mel[i % 32]; if (m >= 0) v(hz(N[m]), .24, .26, "square"); if (i % 2 === 0) v(hz(bass[(i >> 1) % 8]), .2, .5, "triangle"); else v(hz(N[1 + (i % 3)] - 12), .07, .16, "sawtooth"); amp.next += .185;
    }
  },
  stop() { this.train(false); this.amp(false); },
};
