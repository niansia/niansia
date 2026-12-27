// The banner: Yuki at her desk in 20,000 bricks. They fly up, become a white cat, and build the scene again.
import {THREE, Studio, Batch, brickGeometry, shapeGeometry, picture, texture, rng, clamp, mix, ss, easeInOut, easeOut, backOut, hex, lin} from './engine.js';
import {SVGLoader} from 'three/addons/loaders/SVGLoader.js';
import {cat, pose} from './cat.js';

export const LOOP = 12;
const G = {w: 200, h: 112}, CELL = .08, EYE = 22;       // the art is 16 units wide, one brick is 8 px of it
const LEAVE = [3.1, 1.35, 1.55], BACK = [8.15, 1.65, 1.5];   // first brick, spread, flight time
const AXIS = [1.3, .7];                                // the vortex turns around this x, z

const keys = (list, t) => {   // smooth periodic curve through [time, value]
  const n = list.length, at = i => { const k = Math.floor(i / n), [a, b] = list[((i % n) + n) % n]; return [a + k * LOOP, b]; };
  t = ((t % LOOP) + LOOP) % LOOP; let i = n - 1; while (i >= 0 && list[i][0] > t) i--;
  const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)], h = c[0] - b[0], u = (t - b[0]) / h, m0 = (c[1] - a[1]) / (c[0] - a[0]) * h, m1 = (d[1] - b[1]) / (d[0] - b[0]) * h;
  return (2 * u ** 3 - 3 * u * u + 1) * b[1] + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * c[1] + (u ** 3 - u * u) * m1;
};
const YAW = [[0, -5], [1.7, 5], [3.4, 0], [5.3, -22], [7.0, 6], [8.4, 17], [10.2, -9]], PITCH = [[0, 1.5], [1.7, 0], [3.3, 2], [5.4, 13], [7.6, 7], [9.6, 5], [11, 1]], ZOOM = [[0, 0], [3, 0], [5.6, 1.2], [7.4, -.6], [9, 1], [11, 0]];

export default async function hero({theme = 'dark', form = 'wide', samples = 24, scale = 1}) {
  const night = theme === 'dark', name = night ? 'night' : 'day', wide = form === 'wide';
  const F = wide ? {w: 1600, h: 680, k: 70, cx: 1024, cy: 338} : {w: 880, h: 1000, k: 64, cx: 352, cy: 680};
  scale = +scale; for (const k of Object.keys(F)) F[k] *= scale;
  const fov = 2 * Math.atan(F.h / 2 / F.k / EYE) * 180 / Math.PI;
  const studio = new Studio({w: Math.round(F.w), h: Math.round(F.h), samples: +samples, moments: 6, fps: 24, fov, light: night
    ? {dir: [-.45, .75, 1], dome: [.1, .55, 1], soft: 7, sun: [.62, .58, .66], sky: [.5, .5, .62], bounce: [.13, .1, .16], at: [0, 0, 0], reach: 10.5, spec: .22, fill: [.16, .13, .29]}
    : {dir: [-.45, .8, 1], dome: [.1, .55, 1], soft: 7, sun: [.66, .63, .6], sky: [.48, .5, .56], bounce: [.13, .12, .14], at: [0, 0, 0], reach: 10.5, spec: .16, fill: [.8, .78, .88]}});
  { const L = studio.light, d = new THREE.Vector3(...L.dir).normalize().z, k = new THREE.Vector3(...L.dome).normalize().z; const flat = [0, 1, 2].map(i => L.sun[i] * d + L.sky[i] * (.5 + .5 * k) * 1.0 + L.bounce[i] * .6); studio.shared.uGain.value = 1; studio.shared.uSunCol.value.set(...L.sun.map((v, i) => v / flat[i])); studio.shared.uSkyCol.value.set(...L.sky.map((v, i) => v / flat[i])); studio.shared.uBounce.value.set(...L.bounce.map((v, i) => v / flat[i])); }

  // ---- the picture, with eyes open, half and shut
  const [art, back, depth, parts] = await Promise.all([picture(`/profile/${name}-1600.webp`), picture(`/data/${name}-back.webp`), picture('/data/depth.png'), picture('/data/parts.png')]);
  const lids = []; for (const i of [0, 1]) { const c = document.createElement('canvas'); c.width = art.w; c.height = art.h; const x = c.getContext('2d'); x.drawImage(art.canvas, 0, 0); for (const [j, at] of [[872, 290], [985, 247]].entries()) x.drawImage((await picture(`/data/${name}-eye${j}-${i}.webp`)).canvas, ...at); lids.push(texture(c)); }
  const U = {tHalf: {value: lids[0]}, tShut: {value: lids[1]}, uLid: {value: 0}, uHead: {value: 0}, uWind: {value: 0}, uBreath: {value: 0}, uEars: {value: new THREE.Vector2()}, uType: {value: 0}, uPhase: {value: 0}};
  // The drawing itself moves by bending the coordinates it is read at: head, ears, hair, breath and typing fingers.
  const WARP = /* glsl */`
    uniform sampler2D tHalf, tShut; uniform float uLid, uHead, uWind, uBreath, uType, uPhase; uniform vec2 uEars;
    vec2 rot(vec2 p, vec2 c, float a){ p -= c; return c + vec2(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)); }
    float ear(vec2 p, vec2 b, vec2 tip, float half_){ vec2 u = tip - b; float L = length(u); u /= L; float al = dot(p - b, u), ac = abs(dot(p - b, vec2(-u.y, u.x))); return smoothstep(0., 1., al / (L * .95)) * (1. - smoothstep(L + 8., L + 42., al)) * (1. - smoothstep(half_ * .8, half_ * .8 + 34., ac)); }
    vec2 warp(vec2 uv){
      vec2 p = vec2(uv.x * 1600., (1. - uv.y) * 900.);
      float h = 1. - smoothstep(.82, 1.42, length((p - vec2(960., 262.)) / vec2(262., 250.)));
      p = rot(p, vec2(985., 455.), uHead * h);
      p = rot(p, vec2(836., 182.), uEars.x * ear(p, vec2(836., 182.), vec2(727., 103.), 52.));
      p = rot(p, vec2(1016., 128.), uEars.y * ear(p, vec2(1016., 128.), vec2(1052., 22.), 50.));
      float hair = smoothstep(250., 420., p.y) * (1. - smoothstep(430., 520., p.y)) * (smoothstep(1090., 1170., p.x) * (1. - smoothstep(1225., 1270., p.x)) + smoothstep(870., 790., p.x) * smoothstep(660., 700., p.x));
      p.x += hair * uWind * 7. * sin(uPhase * 6.2832 * 3. + p.y * .02 + p.x * .008);
      p.y += uBreath * 3. * smoothstep(430., 520., p.y) * (1. - smoothstep(640., 760., p.y)) * smoothstep(690., 800., p.x) * (1. - smoothstep(1200., 1290., p.x));
      p.y += uType * 5. * smoothstep(735., 760., p.x) * (1. - smoothstep(800., 880., p.x)) * smoothstep(700., 735., p.y) * (1. - smoothstep(775., 792., p.y));
      return vec2(p.x / 1600., 1. - p.y / 900.);
    }`;
  const code = `vec4 t = uLid < .25 ? texture(tMap, warp(vUV)) : uLid < .75 ? texture(tHalf, warp(vUV)) : texture(tShut, warp(vUV));`;

  // ---- bricks of the scene
  const R = rng(11), at = (im, c, r, q) => im.data[(r * im.w + c) * 4 + q], N = [];
  const noise = (x, y) => Math.sin(x * .31 + 1.7) * Math.cos(y * .27 - .6) * .5 + Math.sin(x * .13 - y * .19 + 2.1) * .5;
  const mean = (im, c, r) => { const s = im.w / G.w, o = [0, 0, 0]; let n = 0; for (let y = Math.floor(r * s); y < (r + 1) * s && y < im.h; y++) for (let x = Math.floor(c * s); x < (c + 1) * s; x++) { for (let q = 0; q < 3; q++) o[q] += lin(at(im, x, y, q) / 255); n++; } return o.map(v => v / n); };
  const Z = (c, r) => at(depth, clamp(c, 0, G.w - 1), clamp(r, 0, G.h - 1), 0) / 50 - 1.5, part = (c, r) => at(parts, clamp(c, 0, G.w - 1), clamp(r, 0, G.h - 1), 0);
  const home = (c, r, z) => { const k = (EYE - z) / EYE; return [(c + .5 - G.w / 2) * CELL * k, (G.h / 2 - r - .5) * CELL * k, z, CELL * k]; };
  const near = (c, r, z, test) => { for (let y = -9; y <= 9; y += 1) for (let x = -9; x <= 9; x += 1) if (x * x + y * y < 82 && c + x >= 0 && c + x < G.w && r + y >= 0 && r + y < G.h && test(c + x, r + y)) return true; return false; };
  for (let r = 0; r < G.h; r++) for (let c = 0; c < G.w; c++) {
    const z = Z(c, r), id = part(c, r), wob = noise(c, r) * 4.5 + (R() - .5) * 5;
    const left = wide ? 31 + 9 * Math.sin(r * .06 + .4) : 58, edge = Math.min((c - left) * (wide ? .45 : .8), G.w - c - (wide ? 1 : 1), r + 1, G.h - r) + wob * (c < 70 ? 1.15 : .55);
    const inside = edge > 2.2, loose = !inside && edge > -5 && R() < (edge > -1 ? .75 : .32);
    if (!inside && !loose) continue;
    let lo = z; for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) lo = Math.min(lo, Z(c + x, r + y));
    N.push({c, r, z, id, col: mean(art, c, r), len: clamp(z - lo + .1, .12, id === 11 ? .16 : .7), loose, art: true});
    if (inside && id >= 7 && near(c, r, z, (x, y) => Z(x, y) < z - .5)) { const b = id === 15 || r < 95 ? (c > 166 ? -.3 : r > 48 ? -.45 : -1) : .7; if (b < z - .5) N.push({c, r, z: b, id: 0, col: mean(back, c, r), len: .12, loose: false, art: false}); }
  }
  // the cat takes Yuki's own bricks first, then the laptop's and the desk's
  const C = cat(), CS = 1.32, order = {10: 0, 11: 1, 9: 1, 12: 2, 6: 2, 13: 2, 14: 3};
  N.forEach((b, i) => { b.rank = (order[b.id] ?? 5) + (b.art ? 0 : 3) + (b.loose ? 9 : 0) + R() * .9; b.i = i; });
  const pool = [...N].sort((a, b) => a.rank - b.rank).slice(0, C.cubes.length), high = [...C.cubes].sort((a, b) => b.p[1] - a.p[1]);
  pool.sort((a, b) => a.r - b.r).forEach((b, i) => { b.cat = high[i]; });
  console.log('bricks', N.length, 'cat', C.cubes.length);
  for (const b of N) {
    [b.x, b.y, b.hz, b.s] = home(b.c, b.r, b.z); b.R = [R(), R(), R(), R(), R(), R()];
    if (b.loose) { const out = b.c < 60 ? -1 : b.c > 192 ? 1 : 0; b.x += out * (.1 + b.R[0] ** 2 * 1.3); b.y += (b.R[1] - .5) * .5 + (b.r < 5 ? .1 : b.r > 106 ? -.1 : 0); b.hz += (b.R[2] - .3) * 1.4; b.s *= .4 + .6 * b.R[3]; }
    const dx = b.x + 2.2, dy = b.y + 1.9, far = Math.hypot(dx, dy) / 11;    // it starts at the laptop
    b.t0 = LEAVE[0] + LEAVE[1] * clamp(far * .85 + b.R[0] * .22); b.d0 = LEAVE[2] * (.85 + .3 * b.R[1]);
    const low = (b.y + 4.5) / 9;                                        // it is built from the ground up, far to near
    b.t1 = BACK[0] + BACK[1] * clamp(low * .55 + (b.hz + 1.1) / 3.6 * .28 + b.R[2] * .2); b.d1 = BACK[2] * (.85 + .3 * b.R[3]);
    b.r0 = Math.hypot(b.x - AXIS[0], b.hz - AXIS[1]); b.a0 = Math.atan2(b.hz - AXIS[1], b.x - AXIS[0]);
    if (!b.cat) { const q = b.R[4]; b.or = 3.3 + 3.6 * Math.sqrt(q); b.oa = b.R[5] * 2 * Math.PI; b.oy = -2.75 + (b.R[0] - .5) * (.25 + .5 * q) + .9 * Math.max(0, q - .75) * (b.R[1] - .2) * 4; b.os = CELL * (.35 + .75 * b.R[2] ** 2); b.ov = .55 + .5 * (1 - q); }
    b.dist = Math.hypot(b.x + 3.0, b.y + 2.0);
  }
  const bricks = studio.use(new Batch(brickGeometry(), N.length, {map: texture(art), warp: WARP, uniforms: U}));
  bricks.code = bricks.code.replace('vec4 t = texture(tMap, warp(vUV));', code); bricks.mesh.material.fragmentShader = bricks.code;
  const TINT = ['#ff9cc3', '#b79bff', '#8fc4ff', '#ffc58f', '#ff7fae', '#9d86f0'].map(hex);   // day only: pale bricks would vanish on a white page
  N.forEach((b, i) => { bricks.u.set([(b.c + .5) / G.w, 1 - (b.r + .5) * 8 / 900, 1 / G.w, 8 / 900], i * 4); b.side = b.col.map(v => v * .82); b.tint = TINT[i % TINT.length]; bricks.color(i, b.side); bricks.t[i * 2] = b.art ? 1 : 0; });

  // ---- petals, sparks from the laptop, steam, dust
  const bits = [], petal = night ? ['#ffb3d1', '#ff8fbd', '#ffd3e4'] : ['#ffc3da', '#ff9cc3', '#ffe0ec'], spark = night ? ['#7fd0ff', '#a58bff', '#79f2e6'] : ['#7aa8ff', '#a07bff', '#ff8fc0'];
  for (let i = 0; i < 64; i++) bits.push({kind: 'petal', col: hex(petal[i % 3]), r: Array.from({length: 6}, R)});
  for (let i = 0; i < 90; i++) bits.push({kind: 'spark', col: hex(spark[i % 3]), r: Array.from({length: 6}, R)});
  for (let i = 0; i < 16; i++) bits.push({kind: 'steam', col: hex('#ffffff'), r: Array.from({length: 6}, R)});
  const small = studio.use(new Batch(brickGeometry(), bits.length, {shadow: false}));
  bits.forEach((b, i) => { small.color(i, b.col, b.kind === 'spark' ? (night ? 1.7 : 1) : b.kind === 'steam' ? .5 : .15); small.t[i * 2 + 1] = .12; });

  // ---- the name, as solid letters that stay with the camera
  const title = await (await fetch('/profile/niansia-title.json')).json(), P = wide ? {em: 168, x: 44, y: 372, line: [48, 184], sub: [48, 432], text: 38, sub_: 35} : {em: 196, x: 40, y: 262, line: [46, 40], sub: [46, 318], text: 42, sub_: 40};
  const focal = F.h / 2 / Math.tan(fov * Math.PI / 360), DIST = 15.5, u = DIST / focal, ink = hex(night ? '#fff4fa' : '#2b2545'), rose = hex(night ? '#ff92bd' : '#e0457f');
  const px = (x, y) => [(x * scale - F.cx) * u, (F.cy - y * scale) * u];
  const shapes = SVGLoader.createShapes(new SVGLoader().parse(`<svg><path d="${title.path}"/></svg>`).paths[0]).sort((a, b) => a.getPoints(4)[0].x - b.getPoints(4)[0].x), em = P.em * scale * u / 1000, boxes = shapes.map(s => new THREE.Box2().setFromPoints(s.getPoints(6)));
  const letters = [], groups = [];   // dots belong to their i
  shapes.map((s, i) => [s, boxes[i]]).sort((a, b) => (a[1].min.x + a[1].max.x) - (b[1].min.x + b[1].max.x)).forEach(([s, b]) => { const g = groups.at(-1); if (g && Math.min(g.b.max.x, b.max.x) - Math.max(g.b.min.x, b.min.x) > 40) { g.s.push(s); g.b.union(b); } else groups.push({s: [s], b: b.clone()}); });
  const solid = (sh, cx) => { const g = new THREE.ExtrudeGeometry(sh, {depth: 120, bevelEnabled: true, bevelThickness: 20, bevelSize: 9, bevelOffset: -9, bevelSegments: 3, curveSegments: 10}); g.translate(-cx, 0, -60); g.scale(em, em, em); return shapeGeometry(g); };
  for (const g of groups) { const cx = (g.b.min.x + g.b.max.x) / 2, b = studio.use(new Batch(solid(g.s, cx), 1, {shadow: false, sharp: true})); b.color(0, ink, .25); letters.push({b, x: P.x + cx * P.em / 1000, y: P.y}); }
  { const w = 330, bar = new THREE.Shape(); bar.moveTo(28, 0); bar.lineTo(w - 28, 0); bar.quadraticCurveTo(w, 0, w, 28); bar.lineTo(w, 62); bar.quadraticCurveTo(w, 90, w - 28, 90); bar.lineTo(28, 90); bar.quadraticCurveTo(0, 90, 0, 62); bar.lineTo(0, 28); bar.quadraticCurveTo(0, 0, 28, 0); const b = studio.use(new Batch(solid([bar], w / 2), 1, {shadow: false, sharp: true})); b.color(0, rose, .3); letters.push({b, x: P.x + (title.advance + 45 + w / 2) * P.em / 1000, y: P.y - 2, cursor: true}); }
  const label = (W, H) => { const c = document.createElement('canvas'); c.width = W * 2; c.height = H * 2; const x = c.getContext('2d'); x.scale(2, 2); const tex = texture(c), g = new THREE.PlaneGeometry(W * scale * u, H * scale * u); g.translate(W * scale * u / 2, 0, 0); const b = studio.use(new Batch(shapeGeometry(g, new Array(6).fill(1)), 1, {map: tex, cut: true, shadow: false, sharp: true})); b.t[0] = 1; b.color(0, [1, 1, 1], 1); b.u.set([0, .5, 1, 1], 0); return {b, x, tex, W, H, said: null}; };
  const line = label(620, 64), sub = label(620, 64);
  // plane coordinates: local x runs 0..W, so read the picture from its left edge
  for (const l of [line, sub]) l.b.u.set([0, .5, 1 / (l.W * scale * u), 1 / (l.H * scale * u)], 0);
  const say = (l, draw, key) => { if (l.said === key) return; l.said = key; l.x.clearRect(0, 0, l.W, l.H); draw(l.x); l.tex.needsUpdate = true; };
  const css = c => night ? c[0] : c[1];
  say(sub, x => { x.font = `800 ${P.sub_}px Nunito`; x.textBaseline = 'middle'; let at_ = 2; for (const [s, c] of [['AI security', ['#e2daff', '#4d4670']], [' × ', ['#ff92bd', '#e0457f']], ['Computer vision', ['#e2daff', '#4d4670']]]) { x.fillStyle = css(c); x.fillText(s, at_, 33); at_ += x.measureText(s).width; } }, 'sub');
  const TALK = [[.25, 'hello, world!'], [2.75, 'yuki.scatter()'], [5.75, 'meow?'], [8.05, 'yuki.build()'], [11.55, '']];
  const talk = t => { let i = -1; while (i + 1 < TALK.length && TALK[i + 1][0] <= t) i++; if (i < 0) return ['', true]; const [a, s] = TALK[i], end = (TALK[i + 1]?.[0] ?? LOOP) - .22, n = Math.min(Math.floor((t - a) / .055), t > end ? Math.max(0, Math.ceil(s.length * (1 - (t - end) / .2))) : 99); return [s.slice(0, n), (t - a) % .9 < .55 || n < s.length]; };

  // ---- motion
  const tmp = [0, 0, 0], q0 = new THREE.Quaternion(), rig = new THREE.Matrix4(), rigQ = new THREE.Quaternion(), V = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  const pivot = [.6, 0, .7];
  const view = t => { const yaw = keys(YAW, t) * Math.PI / 180, pit = keys(PITCH, t) * Math.PI / 180, d = EYE - pivot[2] + keys(ZOOM, t), e = [pivot[0] + d * Math.sin(yaw) * Math.cos(pit) - pivot[0] * Math.cos(yaw), d * Math.sin(pit), pivot[2] + d * Math.cos(yaw) * Math.cos(pit) + pivot[0] * Math.sin(yaw)];
    const f = [-Math.sin(yaw) * Math.cos(pit), -Math.sin(pit), -Math.cos(yaw) * Math.cos(pit)];
    return {eye: e, at: [e[0] + f[0], e[1] + f[1], e[2] + f[2]], shift: [F.cx - F.w / 2, F.cy - F.h / 2], lens: .13, focus: EYE - 1.6, yaw, pit}; };
  const lid = t => { let o = 0; for (const b of [1.15, 2.6, 2.86, 11.62]) { const d = Math.abs(t - b); o = Math.max(o, d < .045 ? 1 : d < .1 ? .5 : 0); } return o; };
  const limits = {l: wide ? 6 : 0, r: F.w, t: 0, b: F.h};
  const update = raw => {
    const t = ((raw % LOOP) + LOOP) % LOOP, v = view(t), cy = Math.cos(v.yaw), sy = Math.sin(v.yaw), cp = Math.cos(v.pit), sp = Math.sin(v.pit);
    // screen position, to let bricks shrink before they would be cut off by the border
    const fade = (x, y, z) => { const X = x - v.eye[0], Y = y - v.eye[1], Z_ = z - v.eye[2], a = X * cy - Z_ * sy, f = -(X * sy * cp + Y * sp + Z_ * cy * cp), b = -X * sy * sp + Y * cp - Z_ * cy * sp, k = focal / f, sx = F.cx + a * k, sz = F.cy - b * k, m = 46 * scale; return ss(limits.l, m, sx) * ss(0, m, F.w - sx) * ss(0, m, sz) * ss(0, m, F.h - sz); };
    const phase = t / LOOP;
    U.uPhase.value = phase; U.uWind.value = 1; U.uHead.value = (.012 + .010 * Math.sin(phase * 2 * Math.PI * 2 + .5)) * Math.sin(phase * 2 * Math.PI * 3) + .008; U.uBreath.value = Math.sin(phase * 2 * Math.PI * 4); U.uLid.value = lid(t);
    const tw = (a, d) => { const k = (t - a) / d; return k > 0 && k < 1 ? Math.sin(k * Math.PI * 3) * (1 - k) : 0; };
    U.uEars.value.set(tw(.5, .5) * -.16 + tw(2.2, .4) * -.14, tw(1.75, .5) * .16 + tw(11.7, .3) * .1); U.uType.value = Math.max(0, Math.sin(t * 2 * Math.PI * 3)) * (t < 3 || t > 11 ? 1 : 0);

    // the cat: arrives, looks around, crouches, jumps
    const jump = clamp((t - 7.72) / .62), hop = 4 * jump * (1 - jump) * 1.5, crouch = ss(7.3, 7.62, t) * (1 - ss(7.7, 7.82, t)) * .2 + ss(8.24, 8.34, t) * (1 - ss(8.4, 8.6, t)) * .22;
    const P_ = {tilt: .17 * Math.sin((t - 5.6) * 2.3), nod: .06 * Math.sin((t - 5.2) * 3.1), turn: .34 * Math.sin((t - 5.9) * 1.75), sway: .55 * Math.sin((t - 5) * 3.4), squash: crouch - .06 * Math.sin(jump * Math.PI)};
    const blinkCat = Math.abs(t - 6.5) < .07 || Math.abs(t - 7.0) < .06;
    const ripple = (t - 1.0) * 8.5, swell = ss(1, 1.15, t) * (1 - ss(2.3, 2.9, t)), settle = (t < 6 ? t + LOOP : t) - 11.15;
    for (let i = 0; i < N.length; i++) {
      const b = N[i], go = clamp((t - b.t0) / b.d0), come = clamp((t - b.t1) / b.d1), out = go >= 1 ? 1 : easeInOut(go), inn = easeInOut(come), away = out * (1 - inn);
      let x = b.x, y = b.y, z = b.hz, s = b.s, len_ = b.len, rx = 0, ry = 0, rz = 0, paint = b.art ? 1 : 0, glow = 0, bevel = .045;
      if (b.loose) { const w = b.R[4] * 6.283, k = 1 + Math.floor(b.R[5] * 2); y += .16 * Math.sin(phase * 6.283 * k + w); x += .1 * Math.cos(phase * 6.283 * k + w); rx = Math.sin(phase * 6.283 + w) * .9; ry = Math.cos(phase * 6.283 + w * 2) * .9; s *= fade(x, y, z); len_ = s; bevel = .1; }
      if (away > 0) {
        // two places in cylinder coordinates around the axis, so the way between them is a spiral
        let tx, ty, tz, ts, tr = 0, bx = 0, by = 0;
        if (b.cat) { pose(b.cat, P_, tmp); tx = tmp[0] * CS + AXIS[0]; ty = tmp[1] * CS - 3.55 + hop * CS * .42; tz = tmp[2] * CS + AXIS[1]; ts = C.size * CS * .985; if (b.cat.part === 'head') { tr = P_.tilt; by = P_.turn; bx = P_.nod; } }
        else { const a = b.oa + (t - 6) * b.ov * 1.5; tx = AXIS[0] + b.or * Math.cos(a); tz = AXIS[1] + b.or * Math.sin(a) * .95; ty = b.oy + .22 * Math.sin(a * 2 + b.R[1] * 6) - (tx - AXIS[0]) * .1; ts = b.os; }
        const r1 = Math.hypot(tx - AXIS[0], tz - AXIS[1]), a1 = Math.atan2(tz - AXIS[1], tx - AXIS[0]);
        const back_ = come > 0, k = back_ ? 1 - inn : out, wind = 2 * Math.PI, bump = Math.sin(Math.PI * k);
        // outwards it turns once; homewards it keeps turning the same way
        let a = back_ ? a1 + ((((b.a0 - a1) % wind) + wind) % wind + (b.R[1] < .4 ? wind : 0)) * (1 - k) : b.a0 + ((((a1 - b.a0) % wind) + wind) % wind + (b.R[1] < .4 ? wind : 0)) * k;
        const rr = mix(b.r0, r1, k) + bump * (.4 + 2.4 * b.R[2] * b.R[2]), stay = ss(0, .22, k);
        const vx = AXIS[0] + rr * Math.cos(a), vz = AXIS[1] + rr * Math.sin(a), vy = mix(y, ty, k) + bump * (b.R[0] - .32) * 3.2;
        x = mix(x, vx, stay); z = mix(z, vz, stay); y = vy; s = mix(s, ts, k) * (1 + bump * (b.R[5] < .2 ? 1.7 : -.4)); len_ = mix(len_, ts, ss(0, .35, k));
        const spin = bump * 5; rx = rx * (1 - k) + bx * k + spin * (b.R[3] - .5) * 2; ry = ry * (1 - k) + by * k + spin * (b.R[4] - .5) * 2; rz = tr * k + spin * (b.R[5] - .5);
        paint *= 1 - ss(.45, .95, k); bevel = mix(bevel, .1, ss(0, .2, k)); glow = bump * (night ? .55 : .25);
        if (b.cat) { const q = ss(.5, 1, k), c = blinkCat && b.cat.closed ? b.cat.closed : b.cat.col; for (let j = 0; j < 3; j++) bricks.c[i * 4 + j] = mix(b.side[j], c[j], q); glow = Math.max(glow, b.cat.glow * q); } else { const q = 1 + 1.1 * ss(.5, 1, k) * (night ? 1 : .2), m = night ? 0 : ss(.3, .9, k) * .62; for (let j = 0; j < 3; j++) bricks.c[i * 4 + j] = mix(b.side[j] * q, b.tint[j], m); glow = Math.max(glow, .55 * ss(.6, 1, k)); }
        s *= fade(x, y, z); len_ *= 1;
      } else {
        // at rest: a ring runs out from the keyboard, and fresh bricks sink in with a small bounce
        const w = (b.dist - ripple) / .75, e = Math.exp(-w * w) * swell, late = (t < 6 ? t + LOOP : t) - (b.t1 + b.d1), drop = late > 0 && late < .5 ? Math.sin(late / .5 * Math.PI * 2) * (1 - late / .5) * .16 : 0;
        z += e * .62 + drop; s *= 1 - e * .06; bevel += e * .08; glow = e * (night ? .25 : .1); for (let j = 0; j < 3; j++) bricks.c[i * 4 + j] = b.side[j];
      }
      const p = i * 3; bricks.p[p] = x; bricks.p[p + 1] = y; bricks.p[p + 2] = z - len_ / 2 * (1 - clamp(away * 4)); bricks.s[p] = bricks.s[p + 1] = s * 1.002; bricks.s[p + 2] = away > 0 ? len_ * (s / Math.max(s, 1e-4)) * (s < .004 ? 0 : 1) : len_;
      if (away > 0) bricks.s[p + 2] = Math.min(len_, Math.max(s, len_ * (1 - ss(0, .35, away)))) ;
      bricks.euler(i, rx, ry, rz); bricks.c[i * 4 + 3] = glow; bricks.t[i * 2] = paint; bricks.t[i * 2 + 1] = bevel;
    }
    const calm = 1 - ss(3.0, 3.8, t) + ss(10.6, 11.6, t);
    bits.forEach((b, i) => {
      const r = b.r, k = (phase * (b.kind === 'petal' ? 1 : b.kind === 'steam' ? 4 : 4 + Math.floor(r[4] * 3)) + r[0]) % 1; let x, y, z, s, a = 1;
      if (b.kind === 'petal') { x = 8.4 - r[1] * 15 - k * 3.4 + .5 * Math.sin(k * 9 + r[2] * 6); y = 5 - k * 10; z = .8 + r[3] * 4.6; s = .1 + .07 * r[5]; small.euler(i, k * 11 + r[2] * 6, k * 7 + r[3] * 6, k * 5); }
      else if (b.kind === 'steam') { x = 4.72 + (r[1] - .5) * .5 + .18 * Math.sin(k * 7 + r[2] * 6); y = -1.95 + k * 1.7; z = 2.1; s = .1 * Math.sin(k * Math.PI) * (.6 + r[3] * .6); a = calm; small.euler(i, k * 3 + r[1] * 6, k * 4, 0); }
      else { const q = r[1]; x = -4.75 + q * 4.0 + .3 * Math.sin(k * 6 + r[2] * 6); y = -.65 + k * (1.6 + 2.6 * r[3]) + (.02 * q); z = 1.7 + .5 * r[5]; s = .075 * (1 - k) * Math.min(1, k * 9) * (.5 + r[2]); a = calm; small.euler(i, k * 5 + r[2] * 6, k * 4 + r[3] * 6, 0); }
      s *= a * fade(x, y, z); small.put(i, x, y, z, s); if (b.kind === 'petal') small.s[i * 3 + 2] = s * .22; if (b.kind === 'petal') small.s[i * 3 + 1] = s * .72;
    });
    // letters: in front of the camera, leaning against its movement, each hopping as the bricks rush by
    rig.makeRotationFromEuler(new THREE.Euler(-v.pit, v.yaw, 0, 'YXZ')); rigQ.setFromRotationMatrix(rig);
    const place = (b, x, y, z = 0, lift = 0, rx = 0, ry = 0) => { const [a, c] = px(x, y); V.set(a, c + lift, -DIST + z).applyQuaternion(rigQ); b.p.set([V.x + v.eye[0], V.y + v.eye[1], V.z + v.eye[2]], 0); q0.setFromEuler(new THREE.Euler(rx, ry, 0)).premultiply(rigQ); b.q.set([q0.x, q0.y, q0.z, q0.w], 0); };
    letters.forEach((l, i) => { const hopAt = (a, d) => { const k = (t - a - i * .075) / d; return k > 0 && k < 1 ? Math.sin(k * Math.PI) * (1 - k * .3) : 0; }, h = hopAt(3.3, .55) + hopAt(8.35, .55), flip = easeInOut(clamp((t - 8.35 - i * .075) / .7)) * Math.PI * 2;
      const lean = -v.yaw * .9 + .05 * Math.sin(phase * 6.283 * 2 + i * .5); place(l.b, l.x, l.y, 0, h * .2 + .015 * Math.sin(phase * 6.283 * 3 + i * .7), .1 + v.pit * .4, lean + (l.cursor ? flip : 0)); if (l.cursor) { const on = t > 3 && t < 11.4 ? 1 : (t % 1.2) < .75 ? 1 : 0; l.b.s.fill(on || .0001); } });
    place(line.b, P.line[0], P.line[1] + 24); place(sub.b, P.sub[0], P.sub[1] + 24);
    const [s, on] = talk(t); say(line, x => { x.font = `700 ${P.text}px Mono`; x.textBaseline = 'middle'; x.fillStyle = css(['#a99be8', '#8b7fc0']); x.fillText('>', 2, 32); x.fillStyle = css(['#ff92bd', '#d43d7c']); x.fillText(s, 2 + P.text * 1.0, 32); if (on) { const w = x.measureText(s).width; x.fillRect(6 + P.text * 1.0 + w, 32 - P.text * .46, P.text * .52, P.text * .92); } }, s + on);
  };
  return {studio, length: LOOP, render: t => studio.frame(t, update, view)};
}
