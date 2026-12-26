// Damped spring: the standard building block for procedural recoil, sway and landing bumps.
export class Spring {
  constructor(stiffness, damping) { this.s = stiffness; this.d = damping; this.p = 0; this.v = 0; this.k = 1; }
  push(v) { this.v += v; }
  step(dt) { const s = this.s * this.k, d = this.d * Math.sqrt(this.k); this.v += (-s * this.p - d * this.v) * dt; this.p += this.v * dt; }
}
export class Spring3 {
  constructor(s, d) { this.x = new Spring(s, d); this.y = new Spring(s, d); this.z = new Spring(s, d); }
  set k(v) { this.x.k = this.y.k = this.z.k = v; }
  push(x, y, z) { this.x.push(x); this.y.push(y); this.z.push(z); }
  step(dt) { this.x.step(dt); this.y.step(dt); this.z.step(dt); }
}
