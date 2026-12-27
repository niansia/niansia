// The contact scene: Yuki and the white cat on a floating plate with studs. A letter flies into the mailbox, hearts pop up.
import {cat, pose as catPose} from './cat.js';
import {THREE, Studio, Batch, brickGeometry, shapeGeometry, picture, texture, rng, clamp, mix, ss, easeInOut, backOut, hex, lin} from './engine.js';

const T = 7, FPS = 24, TAU = Math.PI * 2;
const INK = {night: '#1d1938', panel: '#262148', line: '#6d62ad', white: '#fbf7ff', cloud: '#d9d0f2', pink: '#ff7fb2', rose: '#e8407c', mint: '#66e6bb', sky: '#79c8ff', blue: '#3b6cff', amber: '#ffbe5c', violet: '#a98bff', plate: '#54479b', deep: '#382f72', deeper: '#2a2358'};
const C = Object.fromEntries(Object.entries(INK).map(([k, v]) => [k, hex(v)]));
const blend = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
const pulse = (t, a, d) => { const k = (t - a) / d; return k > 0 && k < 1 ? Math.sin(k * Math.PI) : 0; };

/** Bricks of one scene. A group moves and turns all bricks placed through it. */
class Bricks {
  constructor(studio, n, options = {}) { this.b = studio.use(new Batch(options.geometry || brickGeometry(), n, options)); this.n = n; this.q = new THREE.Quaternion(); this.e = new THREE.Euler(); for (let i = 0; i < n; i++) this.b.t[i * 2 + 1] = options.bevel ?? .1; }
  set(i, x, y, z, sx, sy = sx, sz = sx, rx = 0, ry = 0, rz = 0, g = null) {
    const b = this.b; this.q.setFromEuler(this.e.set(rx, ry, rz));
    if (g) { const c = Math.cos(g.ry || 0), s = Math.sin(g.ry || 0), k = g.s ?? 1; if (g.rz) { const a = Math.cos(g.rz), d = Math.sin(g.rz), u = x * a - y * d; y = x * d + y * a; x = u; } if (g.rx) { const a = Math.cos(g.rx), d = Math.sin(g.rx), u = y * a - z * d; z = y * d + z * a; y = u; } const X = x * c + z * s; z = -x * s + z * c; x = X; x = g.x + x * k; y = g.y + y * k; z = g.z + z * k; sx *= k; sy *= k; sz *= k; this.q.premultiply(g.q); }
    const p = i * 3; b.p[p] = x; b.p[p + 1] = y; b.p[p + 2] = z; b.s[p] = sx; b.s[p + 1] = sy; b.s[p + 2] = sz; b.q[i * 4] = this.q.x; b.q[i * 4 + 1] = this.q.y; b.q[i * 4 + 2] = this.q.z; b.q[i * 4 + 3] = this.q.w;
  }
  hide(i) { this.b.s.fill(0, i * 3, i * 3 + 3); }
  color(i, c, glow = 0) { this.b.color(i, c, glow); }
}
const group = g => { g.q = new THREE.Quaternion().setFromEuler(new THREE.Euler(g.rx || 0, g.ry || 0, g.rz || 0, 'YXZ')); return g; };

class Stage {
  constructor(accent, samples, {w = 840, h = 560, fov = 21.5, wide = 19, deep = 8, y = 3.42} = {}) {
    this.y = y; this.studio = new Studio({w, h, samples, moments: 8, fps: FPS, fov, light: {dir: [-.55, .95, .9], dome: [.1, .7, 1], soft: 9, sun: [.62, .59, .62], sky: [.46, .46, .54], bounce: [.12, .1, .14], at: [0, 2.5, 0], reach: Math.max(11, wide * .46), spec: .22}});
    const L = this.studio.light, d = new THREE.Vector3(...L.dir).normalize().z, k = new THREE.Vector3(...L.dome).normalize().z, S = this.studio.shared, flat = [0, 1, 2].map(i => L.sun[i] * d + L.sky[i] * (.5 + .5 * k) + L.bounce[i] * .6);
    for (const [u, v] of [['uSunCol', L.sun], ['uSkyCol', L.sky], ['uBounce', L.bounce]]) S[u].value.set(...v.map((x, i) => x / flat[i]));
    // the plate: studs on top, a band in the project's colour, ragged layers underneath
    const R = rng(3), P = .8, W = wide, D = deep, slab = [];
    for (let l = 0; l < 5; l++) for (let c = 0; c < W; c++) for (let r = 0; r < D; r++) {
      const e = Math.min(c, W - 1 - c) + (l > 1 ? (R() - .5) * 2.2 : 0), f = Math.min(r, D - 1 - r) + (l > 1 ? (R() - .5) * 1.6 : 0);
      if (l < 2 ? (c === 0 || c === W - 1) && (r === 0 || r === D - 1) : e < (l - 1) * 1.7 || f < (l - 1) * .8) continue;
      if (l > 0 && l < 4 && c > 1 && c < W - 2 && r > 0 && r < D - 1 && l < 2) continue;
      slab.push([(c - (W - 1) / 2) * P, -.2 - l * .42, (r - (D - 1) / 2) * P, l, l === 1 ? hex(accent) : blend(l === 0 ? C.plate : l < 3 ? C.deep : C.deeper, C.violet, R() * .1)]);
    }
    const base = this.base = new Bricks(this.studio, slab.length, {bevel: .06}); slab.forEach((s, i) => base.color(i, s[4], s[3] === 1 ? .25 : 0)); this.slab = slab;
    const top = slab.filter(s => s[3] === 0), cyl = new THREE.CylinderGeometry(.25, .25, .15, 18); this.studs = new Bricks(this.studio, top.length, {geometry: shapeGeometry(cyl)}); this.top = top; top.forEach((s, i) => this.studs.color(i, blend(s[4], C.violet, .12)));
    this.P = P;
  }
  float(t) { const y = .1 * Math.sin(t / T * TAU); this.slab.forEach((s, i) => this.base.set(i, s[0], s[1], s[2], this.P * .985, s[3] ? .41 : .4, this.P * .985)); this.top.forEach((s, i) => this.studs.set(i, s[0], .07, s[2], 1)); return y; }
  view(t) { const a = t / T * TAU, yaw = (this.swing ?? .2) * Math.sin(a + .4), pit = .235 + .035 * Math.cos(a), D = 32, at = [.1, this.y + .06 * Math.sin(a), 0]; return {eye: [at[0] + D * Math.sin(yaw) * Math.cos(pit), at[1] + D * Math.sin(pit), D * Math.cos(yaw) * Math.cos(pit)], at, lens: .1, focus: D - 1.2}; }
}

/** Yuki as a figure of bricks. Faces: 0 looking, 1 smiling, 2 blinking. */
async function figure(stage, outfit, x, z) {
  const im = await picture(`/data/yuki-${outfit}.webp`), S = 5, cw = 224, nx = Math.floor(cw / S), ny = Math.floor(im.h / S), H = 8.5, u = H / ny, solid = [], cells = [];
  const A = (c, r) => { if (c < 0 || r < 0 || c >= nx || r >= ny) return null; let n = 0, k = [0, 0, 0]; for (let y = 0; y < S; y++) for (let q = 0; q < S; q++) { const o = ((r * S + y) * im.w + c * S + q) * 4; if (im.data[o + 3] > 128) { n++; for (let j = 0; j < 3; j++) k[j] += lin(im.data[o + j] / 255); } } return n > S * S * .42 ? k.map(v => v / n) : null; };
  for (let r = 0; r < ny; r++) for (let c = 0; c < nx; c++) solid.push(A(c, r));
  const at = (c, r) => c >= 0 && r >= 0 && c < nx && r < ny && solid[r * nx + c];
  for (let r = 0; r < ny; r++) for (let c = 0; c < nx; c++) { const col = at(c, r); if (!col) continue; const y = (ny - r - .5) * u, X = (c + .5 - nx / 2) * u; cells.push({x: X, y, col: col.map(v => v * .86), c, r, len: 0, tail: X < -.98 && y > 2.5 && y < 4.0 && col[0] < col[2] * 1.12}); }
  // round it: thicker far from the outline, smoothed so that the face has no steps
  const far = Array.from({length: nx * ny}, (_, i) => { const c = i % nx, r = Math.floor(i / nx); if (!at(c, r)) return 0; let m = 8; for (let y = -8; y <= 8; y++) for (let q = -8; q <= 8; q++) if (!at(c + q, r + y)) m = Math.min(m, Math.hypot(q, y)); return Math.sqrt(m); });
  for (const q of cells) { let s = 0, n = 0; for (let y = -2; y <= 2; y++) for (let k = -2; k <= 2; k++) if (at(q.c + k, q.r + y)) { s += far[(q.r + y) * nx + q.c + k]; n++; } q.len = u * (1.2 + 2.6 * s / n); }
  const b = new Bricks(stage.studio, cells.length, {map: texture(im), bevel: .035}); cells.forEach((q, i) => { b.color(i, q.col); b.b.t[i * 2] = 1; });
  return {cells, pose({face = 0, hop = 0, sway = 0, tilt = 0, tail = 0, turn = 0, squash = 0}) {
    const c0 = Math.cos(turn), s0 = Math.sin(turn);
    cells.forEach((q, i) => {
      let X = q.x, Y = q.y, a = 0; if (q.tail) { const w = clamp((-.98 - X) / .7), k = tail * w; const dx = X + .95, dy = Y - 3.3; X = -.95 + dx * Math.cos(k) - dy * Math.sin(k); Y = 3.3 + dx * Math.sin(k) + dy * Math.cos(k); a = k; }
      const h = Y / H, up = ss(.78, .84, h) * tilt; if (up) { const dx = X, dy = Y - 6.75; X = dx * Math.cos(up) - dy * Math.sin(up); Y = 6.75 + dx * Math.sin(up) + dy * Math.cos(up); a += up; }
      X += sway * h * h; Y = Y * (1 - squash) + hop; X *= 1 + squash * .5;
      const p = i * 3; b.b.p[p] = x + X * c0; b.b.p[p + 1] = Y; b.b.p[p + 2] = z - X * s0; b.b.s[p] = b.b.s[p + 1] = u * 1.004; b.b.s[p + 2] = q.len; b.b.euler(i, 0, turn, a);
      b.b.u.set([(q.c + .5) * S / im.w + face / 3, 1 - (q.r + .5) * S / im.h, S / im.w, S / im.h], i * 4);
    });
  }};
}
const blinks = (t, ...at) => at.some(a => Math.abs(t - a) < .075);

/** Small bright cubes that fly off something and shrink. */
class Sparks {
  constructor(stage, n, colors, seed = 1) { this.r = rng(seed); this.n = n; this.b = new Bricks(stage.studio, n, {shadow: false, bevel: .12}); this.s = Array.from({length: n}, (_, i) => { this.b.color(i, colors[i % colors.length], 1); return Array.from({length: 6}, this.r); }); }
  update(f) { this.s.forEach((r, i) => { const o = f(r, i); o ? this.b.set(i, o[0], o[1], o[2], o[3], o[3], o[3], r[0] * 6 + o[4] * 3, r[1] * 6 + o[4] * 4, 0) : this.b.hide(i); }); }
}

// A letter arrives. Yuki's cat self sits next to her.
async function scene(stage) {
  stage.swing = .1; const yuki = await figure(stage, '24-sakura-picnic', -2.4, .2), body = cat(.15), K = 1.02, kit = new Bricks(stage.studio, body.cubes.length, {bevel: .09}), tmp = [0, 0, 0];
  const box = [], S = .34; for (let x = 0; x < 9; x++) for (let y = 0; y < 9; y++) for (let z = 0; z < 8; z++) { const u = (x - 4) / 4.2, v = (y - 3.6) / 4.4, top = y > 3.6 ? u * u + v * v : 0; if (top > 1.02) continue; const hole = z === 7 && x > 1 && x < 7 && y > 3 && y < 6; if (hole) continue; const inner = x > 0 && x < 8 && y > 0 && z > 0 && z < 6 && (y < 4 || (Math.abs(x - 4) + 1) ** 2 / 17.6 + (y - 2.6) ** 2 / 19.4 < .9); if (inner) continue; box.push([(x - 4) * S, 2.3 + y * S, (z - 3.5) * S, z === 7 ? (hole ? C.night : blend(C.pink, C.white, .12)) : z === 6 && x > 0 && x < 8 && y > 0 ? C.night : C.pink]); }
  const post = new Bricks(stage.studio, 7), mail = new Bricks(stage.studio, box.length, {bevel: .08}), flag = new Bricks(stage.studio, 6), at = {x: 6.5, y: 0, z: .1, ry: -.32}; box.forEach((b, i) => mail.color(i, b[3])); for (let i = 0; i < 7; i++) post.color(i, C.line); for (let i = 0; i < 6; i++) flag.color(i, i < 4 ? C.cloud : C.amber, .1);
  const env = [], E = .17; for (let x = 0; x < 13; x++) for (let y = 0; y < 9; y++) { const d = Math.abs(x - 6), fold = Math.abs((8 - y) - (6 - d) * .72) < .55 && y > 2, seal = d < 1.5 && y > 2.4 && y < 5.6 && d + Math.abs(y - 4) < 2.3; env.push([(x - 6) * E, (y - 4) * E, seal ? .06 : 0, seal ? C.rose : fold ? blend(C.cloud, C.line, .4) : C.white]); } const letter = new Bricks(stage.studio, env.length, {bevel: .08}); env.forEach((e, i) => letter.color(i, e[3], .2));
  const HEART = ['0110110', '1111111', '1111111', '0111110', '0011100', '0001000'], heart = []; for (let k = 0; k < 7; k++) HEART.forEach((row, y) => [...row].forEach((c, x) => c === '1' && heart.push([k, x - 3, 2.5 - y]))); const hearts = new Bricks(stage.studio, heart.length, {bevel: .1}); heart.forEach((h, i) => hearts.color(i, [C.pink, C.rose, C.violet][h[0] % 3], .5));
  const HI = ['10001 111 1', '10001 010 1', '10001 010 1', '11111 010 1', '10001 010 1', '10001 010 0', '10001 111 1'], word = [], hs = .47; HI.forEach((row, y) => [...row].forEach((c, x) => c === '1' && [0, 1].forEach(z => word.push([x - 5, 6 - y, z, x < 5 ? 0 : x < 9 ? 1 : 2])))); const sign = new Bricks(stage.studio, word.length, {bevel: .09}); word.forEach((w, i) => sign.color(i, [C.violet, C.sky, C.pink][w[3]], .15));
  const trail = new Sparks(stage, 60, [C.amber, C.pink, C.white], 6), path = k => [mix(-11.5, 6.0, k), 5.6 + 1.9 * Math.sin(k * Math.PI * 1.1) - ss(.66, 1, k) * .95 + .45 * Math.sin(k * 9) * (1 - k), mix(-2.6, 1.7, ss(.35, .9, k))], fly = t => easeInOut(clamp((t - .7) / 2.3)) * .55 + clamp((t - .7) / 2.3) * .45;
  return t => {
    const got = 3.05, sh = pulse(t, got, .4) * Math.sin(t * 60) * .04, g = group({...at, rz: sh}); box.forEach((b, i) => mail.set(i, b[0], b[1], b[2], S * .99, S * .99, S * .99, 0, 0, 0, g)); for (let i = 0; i < 7; i++) post.set(i, 0, .15 + i * .33, 0, .42, .33, .42, 0, 0, 0, g);
    const up = backOut(clamp((t - 3.2) / .4)) * (1 - easeInOut(clamp((t - 6.3) / .5))), a = -Math.PI / 2 * (1 - up); for (let i = 0; i < 6; i++) { const y = i < 4 ? i * .3 : .95 + (i - 4) * .3, z = i < 4 ? 0 : -.3; flag.set(i, 1.62, 3.6 + y * Math.cos(a) - z * Math.sin(a), .5 - y * Math.sin(a) * -1 + z * Math.cos(a), .2, .3, i < 4 ? .22 : .75, -a, 0, 0, g); }
    const k = fly(t), [x, y, z] = path(k), [nx, ny] = path(Math.min(1, k + .01)), into = ss(3.0, 3.25, t), show = t < 3.3 ? ss(.7, 1, t) * (1 - into) : 0, G = group({x: x + into * .1, y, z: z - into * 1.4, ry: -.25 * k + .2 * Math.sin(k * 8), rz: clamp((ny - y) / Math.max(nx - x, .02), -.6, .6) * .6, s: Math.max(show, .001)}); env.forEach((e, i) => letter.set(i, e[0], e[1], e[2], E * .99, E * .99, .16 + e[2], 0, 0, 0, G));
    word.forEach(([x, y, z, n], i) => { const h = pulse(t, .9 + n * .16, .45) * .8 + pulse(t, 3.4 + n * .13, .4) * .55, q = 1 - .1 * pulse(t, 1.35 + n * .16, .18); sign.set(i, -7.9 + x * hs, .28 + y * hs * q + h, .2 - z * hs, hs * .985, hs * .985 * q, hs * .985); });
    trail.update((r, i) => { const s = .8 + r[0] * 2.1, q = (t - s) / (.5 + r[1] * .5); if (q <= 0 || q >= 1) return null; const p = path(fly(s)); return [p[0] + (r[2] - .5) * .7, p[1] + (r[3] - .5) * .7 - q * .7, p[2] - .2, .15 * (1 - q), q]; });
    heart.forEach(([n, hx, hy], i) => { const q = clamp((t - 3.25 - n * .16) / 1.9), s = Math.sin(q * Math.PI) * (.1 + .045 * (n % 3)) * 1.25, X = 6.2 + (n - 3) * .75 + Math.sin(q * 5 + n) * .35, Y = 5.2 + q * (2.6 + (n % 4) * .35), w = Math.sin(t * 3 + n) * .5; q > 0 && q < 1 ? hearts.set(i, X + hx * s * Math.cos(w), Y + hy * s, 1 + (n % 3) * .5 - hx * s * Math.sin(w), s * .98, s * .98, s * 1.5, 0, w, 0) : hearts.hide(i); });
    const look = mix(-.55, .5, ss(.8, 2.9, t)) * (1 - ss(5.2, 6.8, t)) + ss(5.2, 6.8, t) * -.55, P = {turn: look, tilt: .1 * Math.sin(t / T * TAU * 2), nod: -.12 * ss(.7, 1.4, t) * (1 - ss(2.8, 3.2, t)), sway: .5 * Math.sin(t / T * TAU * 4), squash: .05 * pulse(t, 3.1, .2) - .05 * pulse(t, 3.3, .4)}, hop = pulse(t, 3.3, .42) * 1.0 + pulse(t, 3.8, .36) * .5, shut = blinks(t, .4, 1.7, 5.3) || (t > 3.35 && t < 4.4);
    body.cubes.forEach((c, i) => { catPose(c, P, tmp); const col = shut && c.closed ? c.closed : c.col; kit.set(i, 1.9 + tmp[0] * K, .02 + tmp[1] * K + hop, .5 + tmp[2] * K, body.size * K * .985, body.size * K * .985, body.size * K * .985, c.part === 'head' ? P.nod : 0, c.part === 'head' ? P.turn : 0, c.part === 'head' ? P.tilt : 0); kit.color(i, col, c.glow); });
    yuki.pose({face: t > 3.2 && t < 5.4 ? 1 : blinks(t, .5, 2.0, 6.0) ? 2 : 0, hop: pulse(t, 3.2, .42) * .6 + pulse(t, 3.66, .36) * .35, sway: .07 * Math.sin(t / T * TAU * 2), tilt: .07 * Math.sin(t / T * TAU * 2 + 1), tail: .32 * Math.sin(t / T * TAU * 4), turn: .1});
  };
}

export default async function contact({samples = 24}) {
  const stage = new Stage(INK.pink, +samples, {w: 1360, h: 470, fov: 20.4, wide: 31, deep: 7, y: 3.3}), play = await scene(stage), wrap = t => ((t % T) + T) % T;
  const update = t => { t = wrap(t); stage.float(t); play(t); };
  return {studio: stage.studio, length: T, render: t => stage.studio.frame(t, update, u => stage.view(u))};
}
