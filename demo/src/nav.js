// Walls and way-finding for everything outside the train. "Plan" coordinates (see street.js): x along the platform, y away from the train, feet with the street at 0.
// One solve from the player's position serves every villain: each one just walks to the visible node with the shortest rest of the way.
import { STAIRS as T, HALL as H, LANES, FLOOR as F, boxT } from "./street.js";
export const OX = 6.24 - H.yp;                                   // plan y = platform x - OX

export function buildNav(S, doors, half) {
  const walls = [...S.solids], P = (x0, x1, a, b, z0 = F, z1 = F + 3) => walls.push([x0, x1, a - OX, b - OX, z0, z1]);
  const edges = [-half, ...doors.flatMap((d) => [d - .62, d + .62]), half]; for (let i = 0; i < edges.length; i += 2) P(edges[i], edges[i + 1], 1.36, 1.76);      // train side + screen doors
  P(-half, -H.op, 6.24, 6.5); P(H.op, half, 6.24, 6.5); P(-half - .5, -half + .1, 1, 7); P(half - .1, half + .5, 1, 7);
  for (let z = -28; z <= 28; z += 8) P(z - .25, z + .25, 4.0, 4.5); for (const z of [-20, -4, 12, 26]) P(z - .9, z + .9, 5.55, 6.0, F, F + .46);

  /** can a person walk straight from a to b? both are {x, y, z} with z = floor height */
  const tmp = { x: 0, y: 0 };
  function clear(a, b) {
    const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy), n = Math.max(1, Math.ceil(L / .22)); let feet = a.z;
    const x0 = Math.min(a.x, b.x) - .31, x1 = Math.max(a.x, b.x) + .31, y0 = Math.min(a.y, b.y) - .31, y1 = Math.max(a.y, b.y) + .31, near = walls.filter((q) => q[0] < x1 && q[1] > x0 && q[2] < y1 && q[3] > y0);
    for (let i = 1; i <= n; i++) {
      const x = tmp.x = a.x + dx * i / n, y = tmp.y = a.y + dy * i / n, h = S.height(x, y, feet); if (Math.abs(h - feet) > .42) return false; feet = h;
      if (i < n) for (const q of i * L / n < .35 || (n - i) * L / n < .35 ? [] : near) if (x > q[0] - .31 && x < q[1] + .31 && y > q[2] - .31 && y < q[3] + .31 && feet + 1.6 > q[4] && feet + .32 < q[5]) return false;
    }
    return Math.abs(feet - b.z) < .5;
  }
  const nodes = [], add = (x, y, z, door) => nodes.push({ x, y, z, door, to: [], D: 0, next: null });
  doors.forEach((d, i) => add(d, -OX, F, i)); const N = doors.length;       // inside the train, one per door
  for (const d of doors) add(d, 2.9 - OX, F); add(0, 2.9 - OX, F); add(0, 5.3 - OX, F);
  for (const [a, b] of LANES) { add((a + b) / 2, H.gy - 1.3, F); add((a + b) / 2, H.gy + 1.3, F); }
  for (const [x, y, z] of [[0, T.ye - 4, F], [0, T.ye - .8, F], [0, T.ye + .6, F], [0, T.y2, T.z1], [0, T.y1, T.z1], [0, 2.9, .3], [0, 4.4, 0], [2.15, 3.78, 0], [-2.15, 3.8, 0], [2.15, -5.1, 0], [-2.15, -5.1, 0], [3.05, -4.4, 0], [3.05, -6.8, 0]]) add(x, y, z);
  for (const [x, y, z] of S.nodes || []) add(x, y, z);
  const link = (a, b, c = Math.hypot(a.x - b.x, a.y - b.y)) => { a.to.push([b, c]); b.to.push([a, c]); };
  for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) { const a = nodes[i], b = nodes[j]; if (i < N && j < N) link(a, b); else if (i < N) { if (j === i + N) link(a, b); } else if (clear(a, b)) link(a, b); }

  const goal = { x: 0, y: 0, z: 0, train: false };
  /** shortest ways from every node to the player */
  function solve(p, inTrain) {
    Object.assign(goal, { x: p.x, y: p.y, z: S.height(p.x, p.y, p.z), train: inTrain }); const open = new Set(nodes);
    nodes.forEach((n, i) => { n.next = null; n.D = inTrain ? (i < N ? Math.abs(n.x - p.x) : Infinity) : i >= N && clear(n, goal) ? Math.hypot(n.x - p.x, n.y - p.y) : Infinity; });
    while (open.size) { let u = null; for (const n of open) if (!u || n.D < u.D) u = n; open.delete(u); if (u.D === Infinity) break; for (const [v, c] of u.to) if (u.D + c < v.D) { v.D = u.D + c; v.next = u; } }
  }
  /** where to walk now from plan point a (outside the train): the player, a node, or a train door ({door}) */
  function step(a) {
    const s = { x: a.x, y: a.y, z: S.height(a.x, a.y, a.z) }; if (!goal.train && clear(s, goal)) return goal;
    let best = null, bd = Infinity; for (let i = N; i < nodes.length; i++) { const n = nodes[i], d = Math.hypot(n.x - s.x, n.y - s.y); if (d + n.D < bd && clear(s, n)) { bd = d + n.D; best = n; } }
    return best && best.next && Math.hypot(best.x - s.x, best.y - s.y) < .5 ? best.next : best;
  }
  /** best door to leave by, for someone standing in the train at plan x */
  const leaveBy = (x) => { let b = 0; for (let i = 1; i < N; i++) if (Math.abs(nodes[i].x - x) + nodes[i].D < Math.abs(nodes[b].x - x) + nodes[b].D) b = i; return b; };
  const hitT = (a, d, max) => { let t = max; for (const q of walls) t = Math.min(t, boxT(a, d, q)); for (const q of S.slabs) t = Math.min(t, boxT(a, d, q)); return t; };
  return { walls, nodes, N, goal, clear, solve, step, leaveBy, hitT };
}
