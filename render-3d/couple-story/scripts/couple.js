// Low-poly couple story. World units are metres, floor is y = 0, characters face +Z.
// Every frame is rebuilt from the time alone, so any single frame renders the same as in the movie.
import * as T from 'three';
import { RoundedBoxGeometry } from '../node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js';
const { sin, cos, PI, abs, sqrt, max, min, atan2, hypot } = Math,
  tau = PI * 2,
  clamp = (x) => max(0, min(x, 1)),
  ease = (x) => clamp(x) ** 2 * (3 - 2 * clamp(x)),
  mix = (a, b, f) => a + (b - a) * f,
  rad = (d) => (d * PI) / 180;
const V = (...a) => new T.Vector3(...a),
  scene = new T.Scene(),
  cam = new T.PerspectiveCamera(40, 9 / 16, 0.05, 200);
const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: true });
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
const key = new T.DirectionalLight(0xffffff, 1.55),
  sky = new T.HemisphereLight(0xffffff, 0xaab4c8, 2.1);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 60 });
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.02;
scene.add(key, sky, key.target);
let W, H, plan, t, p, s, shot, seed, labels, anchors, matrix = new T.Matrix4();
const out = document.createElement('canvas'),
  ctx = out.getContext('2d');
window.setup = (width, story) => {
  W = out.width = width;
  H = out.height = (W * 16) / 9;
  renderer.setSize(W, H);
  plan = story;
  pages = paginate(plan.words || []);
  document.body.append(out);
};
const rnd = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
// One instanced mesh per shape: draw() adds a coloured copy. lit = flat shaded, ink/glow = unlit.
const lit = () => new T.MeshLambertMaterial({ flatShading: true });
const shapes = {
  box: [new T.BoxGeometry(), lit(), 6000],
  round: [new RoundedBoxGeometry(1, 1, 1, 2, 0.12), lit(), 1500],
  head: [new T.SphereGeometry(0.5, 12, 9), lit(), 40],
  ball: [new T.IcosahedronGeometry(0.5, 1), lit(), 1500],
  drum: [new T.CylinderGeometry(0.5, 0.5, 1, 10), lit(), 2500],
  torso: [new T.CylinderGeometry(0.5, 0.41, 1, 10), lit(), 40],
  cone: [new T.ConeGeometry(0.5, 1, 10), lit(), 300],
  leaf: [new T.DodecahedronGeometry(0.5), lit(), 600],
  ink: [new T.SphereGeometry(0.5, 20, 14), new T.MeshBasicMaterial(), 300],
  glow: [new T.BoxGeometry(), new T.MeshBasicMaterial(), 800],
};
const batches = {},
  colors = new Map(),
  temp = new T.Matrix4(),
  obj = new T.Object3D();
for (const [k, [geo, mat, n]] of Object.entries(shapes)) {
  const mesh = (batches[k] = new T.InstancedMesh(geo, mat, n));
  mesh.frustumCulled = false;
  mesh.castShadow = mesh.receiveShadow = !['ink', 'glow'].includes(k);
  scene.add(mesh);
}
function transform(x, y, z, w, h, d, rx = 0, ry = 0, rz = 0) {
  obj.position.set(x, y, z);
  obj.scale.set(w, h, d);
  obj.rotation.set(rx, ry, rz, 'YXZ');
  obj.updateMatrix();
  return temp.multiplyMatrices(matrix, obj.matrix);
}
function group(x, y, z, yaw, size, build, rx = 0, rz = 0) {
  const prev = matrix;
  matrix = transform(x, y, z, size, size, size, rx, yaw, rz).clone();
  build();
  matrix = prev;
}
function draw(k, c, ...args) {
  const b = batches[k];
  if (b.count >= b.instanceMatrix.count) throw Error('Instance limit ' + k);
  b.setMatrixAt(b.count, transform(...args));
  if (!colors.has(c)) colors.set(c, new T.Color(c));
  b.setColorAt(b.count++, colors.get(c));
}
const B = (...a) => draw('box', ...a),
  R = (...a) => draw('round', ...a),
  O = (...a) => draw('ball', ...a),
  D = (...a) => draw('drum', ...a),
  G = (...a) => draw('glow', ...a);
const here = (x = 0, y = 0, z = 0) => V(x, y, z).applyMatrix4(matrix);
function limb(c, a, b, w, k = 'drum') {
  const [x, y, z] = a,
    [X, Y, Z] = b,
    dx = X - x,
    dy = Y - y,
    dz = Z - z,
    l = hypot(dx, dy, dz) || 0.001;
  draw(k, c, x + dx / 2, y + dy / 2, z + dz / 2, w, l, w, Math.acos(dy / l), atan2(dx, dz));
}
const white = '#ffffff',
  ink = '#15151b',
  wood = '#c98a4b',
  darkWood = '#8a5a35';

// ---------- Characters ----------
const castDefaults = {
  him: { shirt: '#f28a22', pants: '#2b5fcf', skin: '#f0bf96', shoes: '#4a4d57', hair: 'bald', hairColor: '#4a2e1d', size: 1 },
  her: { shirt: '#8d4fd2', pants: '#35434f', skin: '#f0bf96', shoes: '#3b3f48', hair: 'bob', hairColor: '#7a4526', size: 0.93 },
};
const faces = {
  neutral: { brow: [0.05, 0.05], by: 0, eye: 0.085, mouth: 'flat' },
  deadpan: { brow: [0.22, 0.22], by: -0.005, eye: 0.068, mouth: 'flat' },
  annoyed: { brow: [0.36, 0.36], by: -0.012, eye: 0.056, mouth: 'flat' },
  smirk: { brow: [0.3, -0.08], by: 0, eye: 0.07, mouth: 'smirk' },
  smile: { brow: [-0.06, -0.06], by: 0.01, eye: 0.08, mouth: 'smile' },
  shock: { brow: [-0.3, -0.3], by: 0.03, eye: 0.1, mouth: 'o' },
  sad: { brow: [-0.32, -0.32], by: 0.008, eye: 0.07, mouth: 'frown' },
  dreamy: { brow: [-0.16, -0.16], by: 0.012, eye: 0.026, mouth: 'smile' },
};
// Hand and elbow targets for the right arm (x < 0). The left arm mirrors it unless the pose is one-sided.
const armPoses = {
  down: [[-0.31, -0.28, -0.01], [-0.32, -0.55, 0.04]],
  cross: [[-0.33, -0.3, 0.13], [0.12, -0.2, 0.25]],
  hips: [[-0.5, -0.22, -0.06], [-0.3, -0.45, 0.06]],
  hold: [[-0.3, -0.3, 0.14], [-0.11, -0.33, 0.38]],
  shrug: [[-0.43, -0.28, 0.05], [-0.56, -0.18, 0.27]],
  type: [[-0.3, -0.3, 0.16], [-0.16, -0.33, 0.46]],
  present: [[-0.37, -0.25, 0.13], [-0.48, -0.24, 0.42]],
  give: [[-0.29, -0.17, 0.26], [-0.17, -0.12, 0.62]],
  wave: [[-0.46, -0.05, 0.02], [-0.5, 0.3, 0.06]],
};
const oneSided = ['present', 'give', 'wave'];
function cast(who) {
  return { ...castDefaults[who], ...(plan.cast?.[who] || {}) };
}
function onHead(k, c, x, y, w, h, d, rz = 0, lift = 0.004) {
  const a = 0.25,
    b = 0.27,
    cc = 0.24,
    z = cc * sqrt(max(0.04, 1 - (x / a) ** 2 - (y / b) ** 2)),
    nx = x / (a * a),
    ny = y / (b * b),
    nz = z / (cc * cc);
  draw(k, c, x, y, z + lift, w, h, d, -atan2(ny, hypot(nx, nz)), atan2(nx, nz), rz);
}
function face(who, mood) {
  const f = faces[mood] || faces.neutral,
    blink = (t + (who === 'her' ? 1.7 : 0)) % 3.9 < 0.12 ? 0.14 : 1;
  for (const s of [-1, 1]) {
    onHead('ink', ink, s * 0.085, 0.015, 0.052, f.eye * blink, 0.03, 0, -0.006);
    onHead('glow', ink, s * 0.092, 0.105 + f.by, 0.082, 0.017, 0.03, s * f.brow[s < 0 ? 0 : 1], 0.002);
  }
  const m = f.mouth;
  if (m === 'flat') onHead('glow', ink, 0, -0.105, 0.075, 0.016, 0.02);
  if (m === 'smirk') onHead('glow', ink, 0.018, -0.1, 0.075, 0.016, 0.02, 0.24);
  if (m === 'o') onHead('ink', ink, 0, -0.11, 0.045, 0.06, 0.03, 0, -0.006);
  if (m === 'smile' || m === 'frown')
    for (const s of [-1, 1]) onHead('glow', ink, s * 0.024, -0.105, 0.054, 0.016, 0.02, s * (m === 'smile' ? 0.38 : -0.38));
}
function hair(style, c) {
  if (style === 'bald') return;
  if (style === 'short') {
    O(c, 0, 0.1, -0.03, 0.545, 0.42, 0.535);
    return;
  }
  O(c, 0, 0.155, -0.05, 0.57, 0.42, 0.55);
  const low = style === 'long' ? -0.2 : -0.03,
    tall = style === 'long' ? 0.78 : 0.5;
  for (const s of [-1, 1]) O(c, s * 0.215, low, -0.05, 0.17, tall, 0.42);
  O(c, 0, low, -0.125, 0.56, tall + 0.02, 0.4);
  if (style === 'bun') O(c, 0, 0.3, -0.17, 0.22, 0.22, 0.22);
}
function held(type, who) {
  anchors[who + '.hand'] = here(0, 0, 0);
  prop({ type, pos: [0, 0], y: 0, size: 0.75, yaw: 0 }, true);
}
function person(who, o) {
  if (!o || o.pose === 'off') return;
  const c = cast(who),
    [x, z] = o.pos || [0, 0],
    pose = o.pose || 'stand',
    lying = pose === 'lie' || pose === 'side';
  const build = () => body(who, c, o, pose);
  if (lying)
    group(x, o.y ?? 0.7, z, rad(o.yaw ?? 0), c.size, () => group(0, -0.86, 0, 0, 1, build), pose === 'lie' ? -PI / 2 : 0, pose === 'side' ? (o.flip ? -PI / 2 : PI / 2) : 0);
  else group(x, o.y ?? 0, z, rad(o.yaw ?? 0), c.size, build);
}
function body(who, c, o, pose) {
  const sit = pose === 'sit' || pose === 'lounge',
    hipY = sit ? (o.seat ?? 0.48) + 0.1 : 0.86,
    sh = hipY + 0.55,
    girl = c.hair !== 'bald' && c.hair !== 'short';
  for (const s of [-1, 1]) {
    const lx = s * 0.115;
    if (pose === 'sit') {
      limb(c.pants, [lx, hipY - 0.03, 0], [lx, hipY - 0.03, 0.46], 0.2);
      O(c.pants, lx, hipY - 0.03, 0.46, 0.2, 0.2, 0.2);
      limb(c.pants, [lx, hipY - 0.03, 0.46], [lx, 0.12, 0.5], 0.18);
      R(c.shoes, lx, 0.06, 0.56, 0.18, 0.12, 0.3);
    } else if (pose === 'lounge') {
      limb(c.pants, [lx, hipY - 0.03, 0], [lx, hipY - 0.03, 0.88], 0.19);
      R(c.shoes, lx, hipY + 0.02, 0.95, 0.18, 0.28, 0.12);
    } else {
      limb(c.pants, [lx, 0.1, 0], [lx, hipY, 0], 0.2);
      R(c.shoes, lx, 0.06, 0.05, 0.18, 0.12, 0.32);
    }
  }
  R(c.pants, 0, hipY, 0, 0.46, 0.2, 0.28);
  const breathe = 1 + 0.012 * sin(t * 2.3 + (who === 'her' ? 1 : 0));
  draw('torso', c.shirt, 0, hipY + 0.31, 0, girl ? 0.46 : 0.5, 0.56 * breathe, 0.3);
  for (const s of [-1, 1]) O(c.shirt, s * (girl ? 0.22 : 0.24), sh - 0.02, 0, 0.18, 0.17, 0.2);
  D(c.skin, 0, sh + 0.1, 0, 0.12, 0.16, 0.12);
  // Arms
  const arms = o.arms || 'down';
  for (const s of [-1, 1]) {
    const name = oneSided.includes(arms) && s > 0 ? 'down' : arms,
      [e, h] = armPoses[name] || armPoses.down,
      m = s < 0 ? 1 : -1,
      S = [s * (girl ? 0.25 : 0.27), sh, 0],
      wav = name === 'wave' ? 0.08 * sin(t * 9) : 0,
      E = [e[0] * m, sh + e[1], e[2]],
      Hd = [h[0] * m + wav, sh + h[1] + (name === 'cross' ? s * 0.025 : 0), h[2] + (name === 'cross' ? s * 0.02 : 0)];
    const mid = [mix(S[0], E[0], 0.42), mix(S[1], E[1], 0.42), mix(S[2], E[2], 0.42)];
    limb(c.shirt, S, mid, girl ? 0.15 : 0.16);
    limb(c.skin, mid, E, 0.095);
    O(c.skin, ...E, 0.1, 0.1, 0.1);
    limb(c.skin, E, Hd, 0.09);
    O(c.skin, ...Hd, 0.12, 0.12, 0.12);
  }
  if (o.hold) {
    const one = oneSided.includes(arms),
      hx = one ? -0.17 : 0,
      hy = sh + (one ? -0.1 : -0.3),
      hz = one ? 0.66 : 0.44;
    group(hx, hy, hz, 0, 1, () => held(o.hold, who));
  }
  // Head
  const look = rad(o.look ?? 0) + 0.035 * sin(t * 0.9 + (who === 'her' ? 2 : 0));
  group(0, sh + 0.35, 0, look, 1, () => {
    draw('head', c.skin, 0, 0, 0, 0.5, 0.54, 0.48);
    for (const s of [-1, 1]) O(c.skin, s * 0.245, -0.01, -0.01, 0.07, 0.11, 0.06);
    face(who, o.face || (who === 'her' ? 'smirk' : 'deadpan'));
    hair(c.hair, c.hairColor);
    anchors[who] = here(0, 0, 0);
    anchors[who + '.dir'] = here(0, 0, 1).sub(anchors[who]).setY(0).normalize();
  }, rad(o.tilt ?? 0));
}

// ---------- Props ----------
function vacuum(o) {
  D('#2c303a', 0, 0.04, 0, 0.46, 0.08, 0.46);
  D('#585f70', 0, 0.085, 0, 0.4, 0.02, 0.4);
  D('#2c303a', 0, 0.1, -0.06, 0.12, 0.04, 0.12);
  G('#3dff7a', 0, 0.1, 0.12, 0.03, 0.015, 0.03);
  R('#1d2028', 0, 0.045, 0.2, 0.3, 0.07, 0.06);
  if (o.bow) bow(0, 0.14, 0, o.bowColor || '#e8323c');
  if (o.tie) {
    for (const s of [-1, 1]) O('#e8323c', s * 0.05, 0.08, 0.235, 0.08, 0.05, 0.03);
    O('#b51f28', 0, 0.08, 0.24, 0.035, 0.035, 0.03);
  }
}
function bow(x, y, z, c) {
  for (const s of [-1, 1]) O(c, x + s * 0.07, y + 0.03, z, 0.12, 0.08, 0.06, 0, 0, s * 0.4);
  O(c, x, y + 0.02, z, 0.05, 0.05, 0.05);
}
function handheld(o) {
  limb('#f4f6fa', [0, 0.07, -0.18], [0, 0.07, 0.12], 0.13);
  limb('#2f86ff', [0, 0.07, 0.12], [0, 0.05, 0.3], 0.09, 'cone');
  limb('#f4f6fa', [0, 0.1, -0.16], [0, 0.2, -0.05], 0.05);
  D('#2f86ff', 0, 0.07, -0.19, 0.14, 0.04, 0.14, PI / 2);
  if (o.bow) bow(0, 0.13, -0.05, o.bowColor || '#5fb6ff');
}
function dock(o) {
  R('#2c303a', 0, 0.2, 0, 0.5, 0.4, 0.16);
  G('#3dff7a', 0, 0.33, 0.085, 0.06, 0.03, 0.01);
  B('#20232b', 0, 0.01, 0.15, 0.5, 0.02, 0.3);
}
function receipt() {
  B('#fbfbf7', 0, 0, 0, 0.16, 0.26, 0.006, -0.2);
  for (let i = 0; i < 6; i++) G('#b5b8c0', -0.01, 0.08 - i * 0.03, 0.005, i % 2 ? 0.09 : 0.11, 0.008, 0.002, -0.2);
}
function gift(o) {
  B('#ff5a6e', 0, 0.15, 0, 0.3, 0.3, 0.3);
  B('#ffe14a', 0, 0.15, 0, 0.31, 0.31, 0.06);
  B('#ffe14a', 0, 0.15, 0, 0.06, 0.31, 0.31);
  bow(0, 0.3, 0, '#ffe14a');
}
function prop(o, inHand = false) {
  const [x, z] = o.pos || [0, 0];
  group(x, o.y ?? 0, z, rad(o.yaw ?? 0), o.size ?? 1, () => {
    if (!inHand && o.name) anchors[o.name] = here(0, 0.12, 0);
    ({ vacuum, handheld, dock, receipt, gift }[o.type] || (() => { throw Error('Unknown prop ' + o.type); }))(o);
  });
}

// ---------- Sets ----------
function windowOn(x, y, z, w, h, yaw = 0, glass = '#cdeaff') {
  group(x, y, z, yaw, 1, () => {
    B(white, 0, 0, 0, w + 0.16, h + 0.16, 0.06);
    G(glass, 0, 0, 0.035, w, h, 0.01);
    B(white, 0, 0, 0.045, 0.05, h, 0.02);
    B(white, 0, 0, 0.045, w, 0.05, 0.02);
    B(white, 0, -h / 2 - 0.1, 0.06, w + 0.3, 0.05, 0.14);
  });
}
function frame(x, y, z, w, h, c) {
  B('#3a3442', x, y, z, w + 0.08, h + 0.08, 0.04);
  B(c, x, y, z + 0.022, w, h, 0.01);
}
function plant(x, z, sz = 1) {
  group(x, 0, z, 0, sz, () => {
    D('#e9e4da', 0, 0.2, 0, 0.36, 0.4, 0.36);
    for (let i = 0; i < 6; i++) draw('leaf', '#4fae4a', 0.13 * sin(i * 2.1), 0.55 + 0.12 * (i % 3), 0.13 * cos(i * 2.1), 0.3, 0.32, 0.3);
  });
}
function lamp(x, z, h = 1.6) {
  D('#3a3442', x, 0.02, z, 0.3, 0.04, 0.3);
  D('#3a3442', x, h / 2, z, 0.04, h, 0.04);
  draw('cone', '#fff1c9', x, h + 0.08, z, 0.42, 0.34, 0.42);
}
const sets = {
  living: {
    wall: '#78ade6',
    floor: '#b9bec8',
    spots: {
      couchL: { pos: [-0.62, -3.2], pose: 'sit', seat: 0.47 },
      couchR: { pos: [0.62, -3.2], pose: 'sit', seat: 0.47 },
      couchLie: { pos: [0.15, -3.28], pose: 'side', y: 0.74 },
      standL: { pos: [-1.1, -1.5], yaw: 20 },
      standR: { pos: [1.1, -1.5], yaw: -20 },
    },
    build() {
      const c = '#5d6f8f';
      R(c, 0, 0.24, -3.45, 2.7, 0.36, 1.0);
      for (const s of [-1, 1]) R('#6c80a3', s * 0.63, 0.47, -3.3, 1.22, 0.16, 0.78);
      R(c, 0, 0.75, -3.82, 2.7, 0.75, 0.3);
      for (const s of [-1, 1]) R(c, s * 1.33, 0.55, -3.45, 0.26, 0.42, 1.0);
      D('#d8d2c6', 0, 0.006, -2.4, 3.6, 0.012, 2.4);
      R(wood, 0, 0.36, -2.15, 1.2, 0.07, 0.6);
      for (const s of [-1, 1]) for (const u of [-1, 1]) B(darkWood, s * 0.52, 0.17, -2.15 + u * 0.24, 0.06, 0.34, 0.06);
      frame(-0.55, 1.95, -3.98, 0.7, 0.5, '#ffb35c');
      frame(0.5, 1.95, -3.98, 0.5, 0.6, '#6bd3a8');
      windowOn(-2.7, 1.65, -3.97, 1.1, 1.2);
      plant(-2.0, -3.5);
      lamp(1.95, -3.55);
      B('#3a3442', 3.4, 0.4, -3.7, 1.4, 0.8, 0.5);
      B('#20232b', 3.4, 1.25, -3.85, 1.3, 0.75, 0.06);
    },
  },
  bedroom: {
    wall: '#8fbbe9',
    floor: '#bfc3cb',
    spots: {
      bedL: { pos: [-0.5, -2.75], pose: 'lie', y: 0.73 },
      bedR: { pos: [0.5, -2.75], pose: 'lie', y: 0.73 },
      sitL: { pos: [-0.5, -3.35], pose: 'lounge', seat: 0.6 },
      sitR: { pos: [0.5, -3.35], pose: 'lounge', seat: 0.6 },
      door: { pos: [2.2, -1.2], yaw: -40 },
      foot: { pos: [0.3, -0.9], yaw: 180 },
    },
    build() {
      R(darkWood, 0, 0.6, -3.95, 2.3, 1.2, 0.12);
      R(wood, 0, 0.22, -2.75, 2.2, 0.3, 2.4);
      R('#f7f7fa', 0, 0.49, -2.75, 2.1, 0.24, 2.3);
      for (const s of [-1, 1]) R('#ffffff', s * 0.5, 0.66, -3.6, 0.8, 0.16, 0.45);
      if (shot.blanket !== false) R(shot.blanketColor || '#ff9c6b', 0, shot.blanketTop ? 0.6 : 0.64, -2.05, 2.16, shot.blanketTop ? 0.12 : 0.18, 1.5);
      for (const s of [-1, 1]) {
        R(wood, s * 1.55, 0.3, -3.6, 0.55, 0.6, 0.5);
        D('#fff1c9', s * 1.55, 0.85, -3.6, 0.22, 0.3, 0.22);
        D('#3a3442', s * 1.55, 0.65, -3.6, 0.06, 0.12, 0.06);
      }
      windowOn(-2.8, 1.7, -3.97, 1.2, 1.2);
      frame(2.6, 1.9, -3.98, 0.8, 0.55, '#ff8fa8');
      D('#e7d8ef', 0, 0.006, -1.2, 3.2, 0.012, 1.6);
      plant(3.6, -3.4, 1.1);
    },
  },
};

// ---------- Room shell and outside ----------
function shell(st) {
  const wall = shot.wall || st.wall,
    floor = shot.floor || st.floor,
    c = cam.position,
    hgt = c.y > 4.5 ? 3.1 : 6,
    cap = '#f4f1ea';
  B(floor, 0, -0.06, 0, 10, 0.12, 8);
  B('#d8d0c2', 0, -0.32, 0, 10.5, 0.4, 8.5);
  B('#7cc95a', 0, -0.55, 0, 80, 0.1, 80);
  if (c.z > -3.9) {
    B(wall, 0, hgt / 2, -4.07, 10.3, hgt, 0.14);
    B(white, 0, 0.07, -3.99, 10, 0.14, 0.03);
    B(cap, 0, hgt + 0.01, -4.07, 10.3, 0.02, 0.15);
  }
  if (c.x > -4.9) {
    B(wall, -5.07, hgt / 2, 0, 0.14, hgt, 8.3);
    B(white, -4.99, 0.07, 0, 0.03, 0.14, 8);
    B(cap, -5.07, hgt + 0.01, 0, 0.15, 0.02, 8.3);
  }
  if (c.x < 4.9) B(wall, 5.07, hgt / 2, 0, 0.14, hgt, 8.3);
  if (c.z < 3.9) B(wall, 0, hgt / 2, 4.07, 10.3, hgt, 0.14);
  seed = 9;
  for (let i = 0; i < 14; i++) {
    const a = rnd() * tau,
      r = 8 + rnd() * 6,
      x = cos(a) * r * 1.1,
      z = sin(a) * r;
    D(darkWood, x, 0.4, z, 0.25, 1, 0.25);
    draw('leaf', '#4fae4a', x, 1.4, z, 1.5, 1.4, 1.5);
  }
}

// ---------- Cameras ----------
function view(pos, look, fov) {
  cam.position.copy(pos);
  cam.fov = fov;
  cam.updateProjectionMatrix();
  cam.lookAt(look);
  cam.updateMatrixWorld();
  key.target.position.set(look.x, 0, look.z);
  key.position.set(look.x + 6, 14, look.z + 9);
}
function target(name) {
  const a = anchors[name];
  if (!a) throw Error('No camera target ' + name + '. Use him, her, him.hand, her.hand or a prop name.');
  return a.clone();
}
function camera() {
  const k = shot.cam || 'two',
    push = shot.push ?? (k === 'close' ? 0.12 : 0.07),
    e = ease(p);
  if (typeof k === 'object') {
    const a = V(...k.pos),
      b = V(...(k.to || k.pos)),
      l = V(...k.look),
      m = V(...(k.lookTo || k.look));
    return view(a.lerp(b, e), l.lerp(m, e), k.fov || 40);
  }
  if (k === 'close') {
    const who = shot.on || 'her',
      T0 = target(who),
      dir = anchors[who + '.dir'] ? anchors[who + '.dir'].clone() : V(0, 0, 1);
    dir.applyAxisAngle(V(0, 1, 0), rad(shot.angle ?? 0));
    const d = (shot.dist ?? 2.5) * (1 - push * e);
    const pos = T0.clone().addScaledVector(dir, d).add(V(0, 0.04 + (shot.height ?? 0), 0));
    pos.add(V(-dir.z, 0, dir.x).multiplyScalar(0.04 * (p - 0.5)));
    return view(pos, T0.clone().add(V(0, -0.3, 0)), shot.fov ?? 38);
  }
  if (k === 'prop') {
    const T0 = target(shot.on),
      a = rad(shot.angle ?? 0),
      d = (shot.dist ?? 1.2) * (1 - push * e);
    const pos = T0.clone().add(V(sin(a) * d, d * (shot.rise ?? 0.55), cos(a) * d));
    return view(pos, T0.clone().add(V(0, -0.05, 0)), shot.fov ?? 38);
  }
  if (k === 'iso') {
    const a = rad((shot.angle ?? 42) + (shot.orbit ?? 6) * (e - 0.5)),
      c = V(...(shot.center || [0, 0, -1.6])),
      d = (shot.dist ?? 15) * (1 - push * e);
    return view(c.clone().add(V(sin(a) * d, d * 0.95, cos(a) * d)), c, shot.fov ?? 32);
  }
  // two / wide: frame the listed targets
  const names = shot.frame || (k === 'wide' ? null : ['him', 'her'].filter((n) => anchors[n]));
  let M = V(0, 1.3, -2.2),
    sep = 3;
  if (names?.length) {
    const pts = names.map(target);
    M = pts.reduce((a, b) => a.add(b), V()).multiplyScalar(1 / pts.length);
    sep = max(0.6, ...pts.map((q) => hypot(q.x - M.x, q.z - M.z) * 2));
  }
  const a = rad(shot.angle ?? 0),
    fov = shot.fov ?? 40,
    half = Math.tan(rad(fov / 2)) * (9 / 16),
    d = ((sep / 2 + 0.6) / half) * (shot.dist ?? 1) * (1 - push * e),
    drop = shot.drop ?? 0.35;
  return view(M.clone().add(V(sin(a) * d, 0.25 + (shot.height ?? 0), cos(a) * d)), M.clone().add(V(0, -drop, 0)), fov);
}

// ---------- Captions: two short uppercase lines, current word on a red box ----------
let pages = [];
function paginate(words) {
  const res = [],
    maxc = plan.captionChars ?? 17;
  let page = null,
    line = [];
  const flush = () => {
    if (line.length) page.lines.push(line);
    line = [];
  };
  words.forEach((w, i) => {
    const text = w[2].toUpperCase(),
      len = line.reduce((a, b) => a + b.text.length + 1, 0) + text.length;
    const newLine = !page || w[3] !== page.beat || (line.length && len > maxc);
    if (newLine) {
      flush();
      if (!page || w[3] !== page.beat || page.lines.length >= 2) {
        page = { beat: w[3], lines: [], start: w[0] };
        res.push(page);
      }
    }
    line.push({ text, start: w[0], end: w[1] });
    page.end = w[1];
  });
  flush();
  return res;
}
function captions() {
  if (plan.captions === false) return;
  const pg = pages.findLast((g) => g.start <= t + 0.02);
  if (!pg || t > pg.end + 0.35) return;
  const size = W * (plan.captionSize ?? 0.058),
    gap = size * 1.18,
    y0 = H * (plan.captionY ?? 0.7);
  ctx.save();
  ctx.font = '900 ' + size + 'px "Arial Black", "Arial", sans-serif';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  pg.lines.forEach((ln, li) => {
    const widths = ln.map((w) => ctx.measureText(w.text).width),
      space = size * 0.28,
      total = widths.reduce((a, b) => a + b, 0) + space * (ln.length - 1);
    let x = W / 2 - total / 2;
    const y = y0 + li * gap;
    ln.forEach((w, i) => {
      if (t + 0.02 >= w.start && t < w.end + 0.05) {
        const pad = size * 0.14;
        ctx.fillStyle = plan.highlight || '#e3262f';
        ctx.strokeStyle = '#15151b';
        ctx.lineWidth = size * 0.07;
        ctx.beginPath();
        ctx.roundRect(x - pad, y - size * 0.6, widths[i] + pad * 2, size * 1.16, size * 0.14);
        ctx.fill();
        ctx.stroke();
      }
      ctx.strokeStyle = '#15151b';
      ctx.lineWidth = size * 0.2;
      ctx.strokeText(w.text, x, y);
      ctx.fillStyle = '#ffffff';
      ctx.fillText(w.text, x, y);
      x += widths[i] + space;
    });
  });
  ctx.restore();
}
function composite() {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, '#7cc0ff');
  g.addColorStop(1, '#d9f0ff');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  ctx.drawImage(renderer.domElement, 0, 0);
  for (const [str, v, hgt, color] of labels) {
    const d = v.distanceTo(cam.position);
    v.project(cam);
    if (v.z >= 1 || abs(v.x) > 1.2 || abs(v.y) > 1.2) continue;
    const px = (hgt * H) / (2 * d * Math.tan(rad(cam.fov / 2)));
    ctx.font = '900 ' + px + 'px "Arial Black", Arial, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = color;
    ctx.fillText(str, ((1 + v.x) * W) / 2, ((1 - v.y) * H) / 2);
  }
  ctx.textAlign = 'left';
  captions();
}
window.frame = (time, quality = 0.95) => {
  t = time;
  shot = plan.shots.findLast((v) => v.at <= time + 1e-6) || plan.shots[0];
  const i = plan.shots.indexOf(shot);
  s = t - shot.at;
  p = clamp(s / ((plan.shots[i + 1]?.at ?? plan.duration) - shot.at));
  labels = [];
  anchors = {};
  seed = 71;
  for (const b of Object.values(batches)) b.count = 0;
  const st = sets[shot.set || 'living'];
  if (!st) throw Error('Unknown set ' + shot.set + '. Sets: ' + Object.keys(sets).join(', '));
  st.build();
  for (const who of ['him', 'her']) {
    const o = shot[who];
    if (!o) continue;
    const spot = st.spots[o.spot] || {};
    if (o.spot && !st.spots[o.spot]) throw Error('Unknown spot ' + o.spot + ' in ' + shot.set);
    person(who, { ...spot, ...o });
  }
  for (const pr of shot.props || []) prop(pr);
  for (const [k, v] of Object.entries(anchors)) if (!k.includes('.')) anchors[k] = v;
  camera();
  shell(st);
  for (const b of Object.values(batches)) {
    b.instanceMatrix.needsUpdate = true;
    if (b.instanceColor) b.instanceColor.needsUpdate = true;
    b.visible = b.count > 0;
  }
  renderer.render(scene, cam);
  composite();
  return out.toDataURL('image/jpeg', quality).split(',')[1];
};
