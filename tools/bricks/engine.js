// A small offline renderer for scenes made of bricks. Every frame is the average of many cheap renders, each with its
// own moment, lens position, sun and sky direction. That gives motion blur, depth of field, soft shadows and
// anti-aliasing at once. Bricks are instanced boxes with a bevel; the front of a brick can show a piece of a picture.
import * as THREE from 'three';

export {THREE};
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mix = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const easeOut = t => 1 - Math.pow(1 - clamp(t), 3);
export const easeInOut = t => { t = clamp(t); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
export const backOut = (t, s = 1.4) => { t = clamp(t) - 1; return 1 + t * t * ((s + 1) * t + s); };
export const rng = seed => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const lin = c => c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4);
export const hex = h => [1, 3, 5].map(i => lin(parseInt(h.slice(i, i + 2), 16) / 255));

const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

// ------------------------------------------------------------------ shapes

function finish(corner, faceN, nrm, front) {
  const g = new THREE.InstancedBufferGeometry();
  const add = (name, a, n) => g.setAttribute(name, new THREE.BufferAttribute(new Float32Array(a), n));
  add('position', corner, 3); add('faceN', faceN, 3); add('nrm', nrm, 3); add('front', front, 1);
  return g;
}

/** Unit cube whose edges are cut by the instance's bevel. */
export function brickGeometry() {
  const P = [], F = [], N = [], U = [], ax = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  const v = (s, f, n) => { P.push(...s); F.push(...f); N.push(...n); U.push(f[2] === 1 ? 1 : 0); };
  const tri = (a, b, c, n) => {
    // keep the outside counter-clockwise
    const at = q => q[0].map((x, i) => x - .2 * x * (1 - Math.abs(q[1][i])));
    const [A, B, C] = [a, b, c].map(at), u = B.map((x, i) => x - A[i]), w = C.map((x, i) => x - A[i]);
    const k = (u[1] * w[2] - u[2] * w[1]) * n[0] + (u[2] * w[0] - u[0] * w[2]) * n[1] + (u[0] * w[1] - u[1] * w[0]) * n[2];
    for (const q of k > 0 ? [a, b, c] : [a, c, b]) v(q[0], q[1], n);
  };
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) {
    const f = ax[a].map(x => x * s), b = (a + 1) % 3, c = (a + 2) % 3;
    const q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => { const p = [0, 0, 0]; p[a] = s; p[b] = x; p[c] = y; return [p, f]; });
    tri(q[0], q[1], q[2], f); tri(q[0], q[2], q[3], f);
  }
  const r2 = Math.SQRT1_2, r3 = 1 / Math.sqrt(3);
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) for (const t of [-1, 1]) {   // edges along axis a
    const b = (a + 1) % 3, c = (a + 2) % 3, fb = [0, 0, 0], fc = [0, 0, 0]; fb[b] = s; fc[c] = t;
    const n = [0, 0, 0]; n[b] = s * r2; n[c] = t * r2;
    const p = z => { const o = [0, 0, 0]; o[a] = z; o[b] = s; o[c] = t; return o; };
    tri([p(-1), fb], [p(1), fb], [p(1), fc], n); tri([p(-1), fb], [p(1), fc], [p(-1), fc], n);
  }
  for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1])
    tri([[x, y, z], [x, 0, 0]], [[x, y, z], [0, y, 0]], [[x, y, z], [0, 0, z]], [x * r3, y * r3, z * r3]);
  return finish(P, F, N, U);
}

/** Any other shape, in world units, to use with a scale of 1. */
export function shapeGeometry(g, front = null) {
  g = g.index ? g.toNonIndexed() : g;
  if (!g.attributes.normal) g.computeVertexNormals();
  const p = Array.from(g.attributes.position.array, x => x * 2), n = Array.from(g.attributes.normal.array);
  const c = g.attributes.position.count, one = new Array(c * 3).fill(1);
  const out = finish(p, one, n, front || new Array(c).fill(0));
  if (g.attributes.uv) out.setAttribute('quv', new THREE.BufferAttribute(new Float32Array(g.attributes.uv.array), 2));
  return out;
}

// ------------------------------------------------------------------ shaders

const PLACE = /* glsl */`
in vec3 faceN, nrm; in float front;
in vec3 iP, iS; in vec4 iQ, iU, iC; in vec2 iT;
vec3 turn(vec4 q, vec3 v){ return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
vec3 local(){ float b = iT.y * min(iS.x, min(iS.y, iS.z)); return .5 * position * iS - b * position * (1. - abs(faceN)); }
`;
const vert = PLACE + /* glsl */`
uniform mat4 uSun, uSky; uniform float uTexel, uSharp, uFocus; uniform vec3 uLens;
out vec3 vN, vW; out vec2 vUV; out vec4 vC, vA, vB; out float vF;
void main(){
  vec3 l = local(), w = iP + turn(iQ, l); vN = turn(iQ, nrm); vW = w; vC = iC;
  vUV = iU.xy + l.xy / max(iS.xy, vec2(1e-5)) * iU.zw; vF = front * iT.x;
  vec3 o = w + vN * uTexel * 1.6; vA = uSun * vec4(o, 1.); vB = uSky * vec4(o, 1.);
  vec4 e = viewMatrix * vec4(w, 1.); e.xy += uSharp * uLens.xy * (1. + e.z / uFocus);   // stays in focus wherever it is
  gl_Position = projectionMatrix * e;
}`;
const frag = /* glsl */`
precision highp float; precision highp sampler2DShadow;
uniform sampler2DShadow tSun, tSky; uniform sampler2D tMap;
uniform vec3 uSunDir, uSkyDir, uSunCol, uSkyCol, uBounce, uEye; uniform float uGain, uSpec, uFade;
in vec3 vN, vW; in vec2 vUV; in vec4 vC, vA, vB; in float vF; out vec4 o;
float lit(sampler2DShadow m, vec4 p){ vec3 q = p.xyz * .5 + .5; if (any(lessThan(q, vec3(0.))) || any(greaterThan(q, vec3(1.)))) return 1.; return texture(m, vec3(q.xy, q.z - .0004)); }
vec3 toLin(vec3 c){ return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
WARP
void main(){
  vec3 n = normalize(vN), base = vC.rgb;
  float cover = 1.;
  if (vF > 0.) { vec4 t = texture(tMap, warp(vUV)); base = mix(base, toLin(t.rgb), vF * TEXA); cover = COVER; }
  if (cover < .5) discard;
  float sun = max(dot(n, uSunDir), 0.), sky = max(dot(n, uSkyDir), 0.) * 2.;
  sun *= lit(tSun, vA); sky *= lit(tSky, vB);
  vec3 L = uGain * (uSunCol * sun + uSkyCol * sky + uBounce * (.6 - .4 * n.y));
  vec3 h = normalize(uSunDir + normalize(uEye - vW));
  float s = pow(max(dot(n, h), 0.), 60.) * uSpec * (1. - vF) * step(.001, sun);
  vec3 c = base * mix(L, vec3(1.), min(vC.a, 1.)) + s + base * max(vC.a - 1., 0.);
  o = vec4(c, 1.) * uFade;
}`;

const quad = /* glsl */`out vec2 v; void main(){ v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }`;

// ------------------------------------------------------------------ renderer

export class Batch {
  /** `count` copies of a shape. `map` is the picture shown on brick fronts, `warp` GLSL that moves its coordinates. */
  constructor(geometry, count, {map = null, warp = '', uniforms = {}, cut = false, shadow = true, fade = 1, sharp = false} = {}) {
    this.count = count; this.shadow = shadow; this.geometry = geometry;
    const mk = (name, n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(count * n), n); a.setUsage(THREE.DynamicDrawUsage); geometry.setAttribute(name, a); return a.array; };
    this.p = mk('iP', 3); this.q = mk('iQ', 4); this.s = mk('iS', 3); this.u = mk('iU', 4); this.c = mk('iC', 4); this.t = mk('iT', 2);
    for (let i = 0; i < count; i++) { this.q[i * 4 + 3] = 1; this.s.fill(1, i * 3, i * 3 + 3); this.c.fill(1, i * 4, i * 4 + 3); }
    geometry.instanceCount = count;
    this.uniforms = {tMap: {value: map}, uFade: {value: fade}, uSharp: {value: sharp ? 1 : 0}, ...uniforms};
    this.code = frag.replace('WARP', warp || 'vec2 warp(vec2 p){ return p; }').replace('TEXA', cut ? '1.' : 't.a').replace('COVER', cut ? 't.a' : '1.');
  }
  flush() { for (const n of ['iP', 'iQ', 'iS', 'iU', 'iC', 'iT']) this.geometry.attributes[n].needsUpdate = true; }
  put(i, x, y, z, s) { const p = this.p, k = this.s; p[i * 3] = x; p[i * 3 + 1] = y; p[i * 3 + 2] = z; k[i * 3] = k[i * 3 + 1] = k[i * 3 + 2] = s; }
  color(i, c, glow = 0) { this.c[i * 4] = c[0]; this.c[i * 4 + 1] = c[1]; this.c[i * 4 + 2] = c[2]; this.c[i * 4 + 3] = glow; }
  euler(i, x, y, z) {
    const a = Math.sin(x / 2), b = Math.cos(x / 2), c = Math.sin(y / 2), d = Math.cos(y / 2), e = Math.sin(z / 2), f = Math.cos(z / 2), q = this.q;
    q[i * 4] = a * d * f + b * c * e; q[i * 4 + 1] = b * c * f - a * d * e; q[i * 4 + 2] = b * d * e + a * c * f; q[i * 4 + 3] = b * d * f - a * c * e;
  }
}

export class Studio {
  constructor({w, h, samples = 24, moments = 6, fps = 24, shadow = 2048, fov = 24, light}) {
    Object.assign(this, {w, h, samples, moments, fps, light});
    this.gl = new THREE.WebGLRenderer({antialias: false, alpha: true, preserveDrawingBuffer: true});
    this.gl.setSize(w, h, false); this.gl.autoClear = false; this.gl.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.scene = new THREE.Scene(); this.camera = new THREE.PerspectiveCamera(fov, w / h, .5, 200);
    this.batches = [];
    const depth = () => { const t = new THREE.WebGLRenderTarget(shadow, shadow, {depthBuffer: true}); t.depthTexture = new THREE.DepthTexture(shadow, shadow, THREE.FloatType); t.depthTexture.compareFunction = THREE.LessEqualCompare; t.depthTexture.minFilter = t.depthTexture.magFilter = THREE.LinearFilter; return t; };
    this.sun = depth(); this.sky = depth(); this.lamp = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 100);
    const rt = type => new THREE.WebGLRenderTarget(w, h, {type, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter});
    this.one = rt(THREE.HalfFloatType); this.sum = rt(THREE.FloatType); this.sum.depthBuffer = false;
    this.shared = {tSun: {value: this.sun.depthTexture}, tSky: {value: this.sky.depthTexture}, uSun: {value: new THREE.Matrix4()}, uSky: {value: new THREE.Matrix4()}, uSunDir: {value: new THREE.Vector3()}, uSkyDir: {value: new THREE.Vector3()},
      uSunCol: {value: new THREE.Vector3(...light.sun)}, uSkyCol: {value: new THREE.Vector3(...light.sky)}, uBounce: {value: new THREE.Vector3(...light.bounce)}, uEye: {value: new THREE.Vector3()}, uGain: {value: light.gain ?? 1}, uSpec: {value: light.spec ?? .12}, uTexel: {value: 2 * light.reach / shadow}, uLens: {value: new THREE.Vector3()}, uFocus: {value: 1}};
    this.dark = new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, vertexShader: PLACE + 'void main(){ gl_Position = projectionMatrix * viewMatrix * vec4(iP + turn(iQ, local()), 1.); }', fragmentShader: 'void main(){}', colorWrite: false});
    const pass = (code, uniforms, extra = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, vertexShader: quad, fragmentShader: 'precision highp float; in vec2 v; out vec4 o;' + code, uniforms, depthTest: false, depthWrite: false, ...extra})); m.frustumCulled = false; const s = new THREE.Scene(); s.add(m); return s; };
    this.add = pass('uniform sampler2D a; uniform float k; void main(){ o = texture(a, v) * k; }', {a: {value: this.one.texture}, k: {value: 1}}, {blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor});
    // Straight alpha. Empty pixels get the colour of the nearest brick-ish tone so that compression has no dark halo to bleed.
    this.out = pass(`uniform sampler2D a; uniform vec3 fill;
      vec3 enc(vec3 c){ c = clamp(c, 0., 1.); return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); }
      vec3 roll(vec3 c){ vec3 x = max(c - .86, 0.); return min(c, .86) + .14 * (1. - exp(-x / .14)); }
      void main(){ vec4 s = texture(a, vec2(v.x, 1. - v.y)); float al = clamp(s.a, 0., 1.); vec3 c = s.a > .002 ? enc(roll(s.rgb / s.a)) : fill; o = vec4(mix(fill, c, smoothstep(0., .25, al)), al); }`, {a: {value: this.sum.texture}, fill: {value: new THREE.Vector3(...(light.fill || [.25, .22, .42]))}});
    this.flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.final = new THREE.WebGLRenderTarget(w, h);
  }
  use(b) {
    const mat = new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, vertexShader: vert, fragmentShader: b.code, uniforms: {...this.shared, ...b.uniforms}});
    b.mesh = new THREE.Mesh(b.geometry, mat); b.mesh.frustumCulled = false; this.scene.add(b.mesh); this.batches.push(b); return b;
  }
  shade(target, dir, matrix) {
    const L = this.light, c = this.lamp, R = L.reach; c.left = c.bottom = -R; c.right = c.top = R; c.near = 1; c.far = 4 * R; c.updateProjectionMatrix();
    c.position.set(L.at[0] + dir.x * 2 * R, L.at[1] + dir.y * 2 * R, L.at[2] + dir.z * 2 * R); c.up.set(0, Math.abs(dir.y) > .95 ? 0 : 1, Math.abs(dir.y) > .95 ? 1 : 0); c.lookAt(...L.at); c.updateMatrixWorld();
    matrix.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse);
    for (const b of this.batches) b.mesh.visible = b.shadow;
    this.scene.overrideMaterial = this.dark; this.gl.setRenderTarget(target); this.gl.clear(); this.gl.render(this.scene, c); this.scene.overrideMaterial = null;
    for (const b of this.batches) b.mesh.visible = true;
  }
  /** update(t) places everything; view(t) returns {eye, at, shift:[px,px], lens, focus}. */
  frame(t, update, view) {
    const {gl, camera: cam, shared: S, samples: N, moments: M, light: L} = this, D = THREE.MathUtils.degToRad;
    gl.setClearColor(0, 0); gl.setRenderTarget(this.sum); gl.clear();
    const axis = new THREE.Vector3(...L.dir).normalize(), up = new THREE.Vector3(0, 1, 0), side = new THREE.Vector3().crossVectors(up, axis).normalize(), top = new THREE.Vector3().crossVectors(axis, side);
    const dome = new THREE.Vector3(...(L.dome || [0, .5, .85])).normalize(), dq = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), dome);
    let now = -1;
    for (let i = 0; i < N; i++) {
      const m = Math.floor(i * M / N), when = t + ((m + .5) / M - .5) * (this.shutter ?? .5) / this.fps;
      if (m !== now) { update(when); for (const b of this.batches) b.flush(); now = m; }
      const k = i + 1, a = halton(k, 2), b = halton(k, 3), r = Math.sqrt(halton(k, 5)) * Math.tan(D(L.soft ?? 9)), f = halton(k, 7) * 2 * Math.PI;
      S.uSunDir.value.copy(axis).addScaledVector(side, r * Math.cos(f)).addScaledVector(top, r * Math.sin(f)).normalize();
      const z = halton(k, 2), g = 2 * Math.PI * halton(k, 3), q = Math.sqrt(1 - z * z); S.uSkyDir.value.set(q * Math.cos(g), q * Math.sin(g), z).applyQuaternion(dq);
      this.shade(this.sun, S.uSunDir.value, S.uSun.value); this.shade(this.sky, S.uSkyDir.value, S.uSky.value);
      const v = view(when), lr = Math.sqrt(halton(k, 5)) * (v.lens || 0), lf = 2 * Math.PI * halton(k, 7);
      cam.position.set(...v.eye); cam.up.set(0, 1, 0); cam.lookAt(...v.at); cam.updateMatrixWorld();
      const e = cam.matrixWorld.elements, dx = lr * Math.cos(lf), dy = lr * Math.sin(lf), focus = v.focus;
      cam.position.x += e[0] * dx + e[4] * dy; cam.position.y += e[1] * dx + e[5] * dy; cam.position.z += e[2] * dx + e[6] * dy; cam.updateMatrixWorld();
      // An off-centre picture and the lens position are both plain shifts of the image.
      const px = this.h / 2 / Math.tan(D(cam.fov / 2)) / focus, jx = halton(k + 11, 2) - .5, jy = halton(k + 11, 3) - .5;
      cam.updateProjectionMatrix();
      const P = cam.projectionMatrix.elements, sx = (v.shift?.[0] || 0) + dx * px + jx, sy = (v.shift?.[1] || 0) - dy * px + jy;
      P[8] = -sx * 2 / this.w; P[9] = sy * 2 / this.h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
      S.uEye.value.copy(cam.position); S.uLens.value.set(dx, dy, 0); S.uFocus.value = focus;
      gl.setRenderTarget(this.one); gl.clear(); gl.render(this.scene, cam);
      this.add.children[0].material.uniforms.k.value = 1 / N; gl.setRenderTarget(this.sum); gl.render(this.add, this.flat);
    }
    gl.setRenderTarget(this.final); gl.clear(); gl.render(this.out, this.flat);
    const px = new Uint8Array(this.w * this.h * 4); gl.readRenderTargetPixels(this.final, 0, 0, this.w, this.h, px); return px;
  }
}

export async function picture(url, {nearest = false} = {}) {
  const im = new Image(); im.src = url; await im.decode();
  const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(im, 0, 0);
  return {w: c.width, h: c.height, canvas: c, data: x.getImageData(0, 0, c.width, c.height).data, nearest};
}
export function texture(source) {
  const t = new THREE.CanvasTexture(source.canvas || source); t.colorSpace = THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 8; t.generateMipmaps = true; t.premultiplyAlpha = false; return t;
}
