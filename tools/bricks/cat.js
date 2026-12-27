// Yuki as a cat, sitting, in cubes. Shapes are signed distances; only cubes with a free side are kept.
import {hex, rng} from './engine.js';
const len = (x, y, z) => Math.hypot(x, y, z);
const ell = (p, c, r) => { const x = p[0] - c[0], y = p[1] - c[1], z = p[2] - c[2], k = len(x / r[0], y / r[1], z / r[2]), g = len(x / r[0] ** 2, y / r[1] ** 2, z / r[2] ** 2); return g ? k * (k - 1) / g : -1; };
const cap = (p, a, b, r) => { const d = b.map((v, i) => v - a[i]), q = p.map((v, i) => v - a[i]), h = Math.min(1, Math.max(0, (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / (d[0] ** 2 + d[1] ** 2 + d[2] ** 2))); return len(...q.map((v, i) => v - d[i] * h)) - r; };
const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k / 4; };
export const TAIL = [[.75, .42, -.95], [1.55, .4, -.85], [2.15, .62, -.45], [2.42, 1.2, -.1], [2.36, 1.85, .05], [2.02, 2.25, .1]];
const NECK = 2.35;

const EAR = {x: .92, y: 4.02, h: 1.2, w: .74, lean: .2};
const ear = (p, s) => {   // a soft pyramid, leaning out
  const y = p[1] - EAR.y, h = y / EAR.h, w = EAR.w * Math.pow(Math.max(0, 1 - h), .8), x = p[0] * s - EAR.x - h * EAR.lean, z = p[2] - .1;
  return Math.max(Math.abs(x) - w, Math.abs(z) - .12 - w * .5, -y - .5, y - EAR.h * .93);
};
// One eye, seen from the front, its inner corner to the right. d lashes, a-e iris from light to dark, p pupil, w light.
const EYE = ['..dddd.', '.dddddd', 'dwwedde', 'dwwppe.', '.dcppc.', '.dbppb.', '.baawa.', '..aaa..'], SHUT = ['.......', '.......', '.......', '.......', 'd.....d', '.d...d.', '..ddd..', '.......'];
const INK = {d: '#31265a', e: '#5a37a8', c: '#7d4fd6', b: '#a779f2', a: '#d3a8ff', p: '#3a2380', w: '#ffffff'};
export function cat(size = .112) {
  const head = p => { let d = ell(p, [0, 3.36, .2], [1.5, 1.2, 1.18]); for (const s of [-1, 1]) d = smin(d, ell(p, [s * .74, 3.0, .6], [.76, .58, .68]), .3); return Math.min(d, ear(p, 1), ear(p, -1)); };
  const body = p => { let d = smin(ell(p, [0, 1.3, -.15], [1.18, 1.34, 1.08]), ell(p, [0, 1.62, .5], [.78, .86, .62]), .35); for (const s of [-1, 1]) { d = smin(d, cap(p, [s * .46, .38, 1.0], [s * .46, 1.5, .55], .36), .12); d = Math.min(d, ell(p, [s * .47, .27, 1.18], [.4, .3, .46]), ell(p, [s * 1.08, .3, .55], [.46, .34, .72])); } return Math.max(d, -p[1]); };
  const tail = p => { let d = 9; for (let i = 0; i + 1 < TAIL.length; i++) d = Math.min(d, cap(p, TAIL[i], TAIL[i + 1], .3 + .045 * Math.sin(i * 1.3))); return Math.max(d, -p[1]); };
  const cells = new Map(), K = (i, j, k) => (i + 64) * 16384 + (j + 16) * 128 + (k + 64), n = Math.ceil(3.2 / size);
  for (let i = -n; i <= n; i++) for (let j = 0; j <= Math.ceil(5.6 / size); j++) for (let k = -n; k <= n; k++) {
    const p = [(i + .5) * size, (j + .5) * size, (k + .5) * size], a = head(p), b = body(p), c = tail(p), d = Math.min(a, b, c);
    if (d < 0) cells.set(K(i, j, k), {i, j, k, p, part: a <= b && a <= c ? 'head' : b <= c ? 'body' : 'tail'});
  }
  const white = hex('#fffcff').map(v => v * 1.12), shade = hex('#e9defb'), pink = hex('#ffadc8'), lilac = hex('#d9cbef'), r = rng(5), out = [];
  const front = new Map();   // the cube nearest to us in each column of the head
  for (const c of cells.values()) if (c.part === 'head') { const q = c.i * 1000 + c.j; if (!front.has(q) || front.get(q).k < c.k) front.set(q, c); }
  for (const c of cells.values()) {
    const {i, j, k, p} = c;
    if ([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]].every(([x, y, z]) => cells.has(K(i + x, j + y, k + z)))) continue;
    let col = white.map((v, q) => v + (shade[q] - v) * (.25 + .5 * r()) * (p[2] < .2 ? 1 : .45)), closed = null, glow = 0;
    const s = Math.sign(p[0]), ax = Math.abs(p[0]), face = c.part === 'head' && front.get(i * 1000 + j) === c;
    if (c.part === 'head' && p[1] > 4.22 && p[2] > .2) { const h = (p[1] - EAR.y) / EAR.h; if (Math.abs(ax - EAR.x - h * EAR.lean) < EAR.w * Math.pow(Math.max(0, 1 - h), .8) - .19) col = pink.map((v, q) => v + (white[q] - v) * .35 * h); }
    if (c.part === 'tail' && p[1] > 1.9) col = lilac;
    if (c.part === 'body' && p[1] < .16 && p[2] > 1.1 && ax < .9) col = pink.map((v, q) => v * .5 + white[q] * .5);
    if (c.part === 'body' && p[1] > 2.08 && p[1] < 2.4) col = hex('#2b2740');
    if (face && p[1] < 4.5) {
      const col_ = i < 0 ? -1 - i : i, a = 10 - col_, b = Math.round((3.78 - p[1]) / size), ch = a >= 0 && a < 7 && b >= 0 && b < 8 ? EYE[b][a] : '.', ch2 = a >= 0 && a < 7 && b >= 0 && b < 8 ? SHUT[b][a] : '.';
      if (ch !== '.' || ch2 !== '.') {
        let k = ch; if (i >= 0) { const m = EYE[b][6 - a]; if (ch === 'w' && b < 4) k = 'p'; if (m === 'w' && b < 4 && ch !== '.') k = 'w'; }
        closed = ch2 === 'd' ? hex(INK.d) : white; if (k !== '.') { col = hex(INK[k]); glow = k === 'w' ? .9 : .4; }
      } else if (b >= 7 && b <= 8 && col_ >= 9 && col_ <= 12) col = hex('#ffc0d4');
      const m = Math.round((2.98 - p[1]) / size);
      if (m === 0 && col_ < 2 || m === 1 && col_ < 1) col = hex('#ff86ad');
      if (m === 2 && col_ === 0 || m === 3 && (col_ === 1 || col_ === 2) || m === 2 && col_ === 3) col = hex('#6b5590');
      if (m === 3 && col_ === 0 || m === 4 && col_ < 1) col = hex('#ff7fa0');
      const u = Math.round((p[0] - 1.2) / size), w = Math.round((p[1] - 4.02) / size);   // the hair clip
      if (Math.abs(u) <= 1 && Math.abs(u) === Math.abs(w)) { col = hex('#3b4274'); closed = null; glow = 0; }
    }
    if (c.part === 'body' && ax < size * 1.7 && p[1] > 1.86 && p[1] < 2.2 && p[2] > .9) { col = hex('#ffcf5e'); glow = .3; }
    let along = 0; if (c.part === 'tail') { let best = 9; for (let m = 0; m + 1 < TAIL.length; m++) { const [a, b] = [TAIL[m], TAIL[m + 1]], d = b.map((v, q) => v - a[q]), h = Math.min(1, Math.max(0, d.reduce((s, v, q) => s + v * (p[q] - a[q]), 0) / d.reduce((s, v) => s + v * v, 0))), e = len(...p.map((v, q) => v - a[q] - d[q] * h)); if (e < best) { best = e; along = (m + h) / (TAIL.length - 1); } } }
    out.push({p, part: c.part, col, closed, glow, along});
  }
  return {cubes: out, size, neck: NECK};
}
/** Where a cube of the cat is while it breathes, tilts its head and swings its tail. */
export function pose(c, {tilt = 0, nod = 0, turn = 0, sway = 0, squash = 0}, out) {
  let [x, y, z] = c.p;
  if (c.part === 'head') {
    y -= NECK; let a = Math.cos(tilt), b = Math.sin(tilt), t = x * a - y * b; y = x * b + y * a; x = t;
    a = Math.cos(nod); b = Math.sin(nod); t = y * a - z * b; z = y * b + z * a; y = t;
    a = Math.cos(turn); b = Math.sin(turn); t = x * a + z * b; z = -x * b + z * a; x = t; y += NECK;
  } else if (c.part === 'tail') { const w = c.along * c.along, a = sway * w; const X = x - .75, t = X * Math.cos(a) + (z + .95) * Math.sin(a); z = -X * Math.sin(a) + (z + .95) * Math.cos(a) - .95; x = t + .75; y += Math.abs(sway) * w * .25; }
  y *= 1 - squash; x *= 1 + squash * .45; z *= 1 + squash * .45;
  out[0] = x; out[1] = y; out[2] = z; return out;
}
