import * as THREE from 'three';
import * as T from './tex.js';
import { FX } from './fx.js';
import * as B from './build.js';

const qs = new URLSearchParams(location.search);
const W = +(qs.get('w') || 1080), H = +(qs.get('h') || 1920);
const FPS = 30, DT = 1 / FPS;
await document.fonts.load('700 100px Poppins');
await document.fonts.load('800 100px Poppins');

/* ---------------- renderer / scene ---------------- */
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);
const outc = document.createElement('canvas'); outc.width = W; outc.height = H; const g2 = outc.getContext('2d');

const FOGC = 0xd3e1ef;
const scene = new THREE.Scene(); scene.background = new THREE.Color(FOGC); scene.fog = new THREE.Fog(FOGC, 70, 360);
const CAM = { pos: [0, 28, -19], look: [0, 0, 20.3], fov: 38 };
if (qs.get('cam')) Object.assign(CAM, JSON.parse(qs.get('cam')));
const cam = new THREE.PerspectiveCamera(CAM.fov, W / H, 1, 700);
cam.position.set(...CAM.pos); cam.lookAt(...CAM.look); cam.updateMatrixWorld();
const baseQuat = cam.quaternion.clone();

scene.add(new THREE.HemisphereLight(0xeaf2ff, 0xa4a9b3, 1.75));
const sun = new THREE.DirectionalLight(0xfff0dc, 3.0);
sun.position.set(10, 24, 28); sun.target.position.set(0, 0, 12); scene.add(sun, sun.target);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -17, right: 17, top: 24, bottom: -24, near: 1, far: 120 });
sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03; sun.shadow.radius = 3;

const world = B.buildWorld(scene);
for (const b of world.barrels) b.label.quaternion.copy(baseQuat);
const fx = new FX(scene, FOGC, 70, 360);

/* ---------------- instanced characters ---------------- */
function inst(geo, max, { rough = 0.6, metal = 0.1, shadow = true } = {}) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, metalness: metal });
  const im = new THREE.InstancedMesh(geo, m, max);
  im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); im.castShadow = shadow; im.receiveShadow = true; im.frustumCulled = false; im.count = 0;
  scene.add(im); return im;
}
const SM = 48, ZM = 420;
const sBodyR = inst(B.soldierBody(false), SM, { rough: 0.5, metal: 0.15 });
const sBodyL = inst(B.soldierBody(true), SM, { rough: 0.5, metal: 0.15 });
const sLegGeo = B.soldierLeg();
const sLegA = inst(sLegGeo, SM), sLegB = inst(sLegGeo, SM);
const zBody = inst(B.zombieBody(), ZM, { shadow: false, rough: 0.85, metal: 0 });
const zLegGeo = B.zombieLeg();
const zLegA = inst(zLegGeo, ZM, { shadow: false, rough: 0.85, metal: 0 }), zLegB = inst(zLegGeo, ZM, { shadow: false, rough: 0.85, metal: 0 });
{
  const c = new THREE.Color();
  for (let i = 0; i < ZM; i++) { const k = 0.55 + 0.5 * T.rnd(); c.setRGB(k * (0.95 + 0.1 * T.rnd()), k * (0.9 + 0.1 * T.rnd()), k * 0.9); zBody.setColorAt(i, c); zLegA.setColorAt(i, c); zLegB.setColorAt(i, c); }
}
const boss = B.buildBoss(); boss.root.visible = false; boss.root.rotation.y = Math.PI; boss.root.scale.setScalar(1.25); scene.add(boss.root);

/* ---------------- gates ---------------- */
const ZS = 7.0, VG = 10;
const GATES = [
  { tc: 3.2, L: ['+1', ['add', 1], false], R: ['+2', ['add', 2], false], take: 'R' },
  { tc: 5.4, L: ['x2', ['mul', 2], false], R: ['+3', ['add', 3], false], take: 'L' },
  { tc: 7.6, L: ['+5', ['add', 5], false], R: ['-3', ['add', -3], true], take: 'L' },
  { tc: 10.8, L: ['-3', ['add', -3], true], R: ['+7', ['add', 7], false], take: 'R' },
  { tc: 15.8, L: ['-5', ['add', -5], true], R: ['+13', ['add', 13], false], take: 'R' },
];
for (const g of GATES) {
  for (const side of ['L', 'R']) { const o = B.makeGate(g[side][0], g[side][2]); o.position.set(side === 'L' ? -1.0 : 1.0, 0, 200); scene.add(o); g[side + 'o'] = o; }
  g.hit = null;
}
const WAY = [[0, 0], [2.0, 0], [3.0, 1.0], [4.3, 1.0], [5.0, -1.0], [9.6, -1.0], [10.4, 1.0], [12.6, 1.0], [13.8, 0], [14.6, 0], [15.5, 1.0], [17.0, 1.0], [18.4, 0], [60, 0]];
const smooth = (p) => { p = Math.min(1, Math.max(0, p)); return p * p * (3 - 2 * p); };
function wayX(t) { for (let i = 0; i < WAY.length - 1; i++) { const [t0, x0] = WAY[i], [t1, x1] = WAY[i + 1]; if (t >= t0 && t < t1) return x0 + (x1 - x0) * smooth((t - t0) / (t1 - t0)); } return 0; }

/* ---------------- sim state ---------------- */
let rs = 987654321;
function rnd() { rs = (rs + 0x6D2B79F5) >>> 0; let t = rs; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
const rr = (a, b) => a + (b - a) * rnd();
let rs2 = 555; const rnd2 = () => { rs2 = (rs2 + 0x6D2B79F5) >>> 0; let t = rs2; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

let t = 0, fi = 0;
const S = { N: 3, sx: 0, rocket: false, shake: 0, flash: 0, badge: -9, bossHit: -9, bossDead: false, victory: -1, upgradeT: -9, bossSpawned: false, bossStep: 0 };
const zombies = [], soldiers = [], rockets = [], dmg = [], events = [], gun = [];
let kAcc = 0, rAcc = 0, sAcc = 0, bAcc = 0;
const BEV = [[1, 0, 7.2, 8.7, 12], [-1, 0, 8.4, 10.0, 12], [1, 1, 9.7, 11.2, 8], [-1, 1, 10.9, 12.4, 8], [-1, 2, 12.0, 13.4, 6], [1, 2, 12.9, 14.4, 6], [1, 3, 14.9, 16.4, 10], [-1, 3, 15.9, 17.4, 10]]
  .map(a => ({ side: a[0], row: a[1], t0: a[2], t1: a[3], hp0: a[4], done: false }));
for (const e of BEV) { const b = world.barrels.find(o => o.side === e.side && o.row === e.row); e.b = b; b.hp = e.hp0; b.label.material = world.labelMat(e.hp0); }
const HPC = [[19.2, 999], [20.6, 999], [21.4, 954], [22.6, 569], [23.8, 185], [24.5, 0]];
function bossHP(tt) { if (tt >= HPC[HPC.length - 1][0]) return 0; for (let i = 0; i < HPC.length - 1; i++) { const [t0, h0] = HPC[i], [t1, h1] = HPC[i + 1]; if (tt >= t0 && tt < t1) return Math.round(h0 + (h1 - h0) * (tt - t0) / (t1 - t0)); } return 999; }
const spawnRate = (tt) => tt < 3 ? 4 : tt < 8 ? 8 : tt < 14 ? 14 : tt < 17 ? 26 : tt < 19.2 ? 30 : tt < 23.2 ? 4 : 0;
const rocketRate = (tt) => (tt < 14.6 || tt > 24.4) ? 0 : tt < 16.5 ? 5 : tt < 19.2 ? 7 : tt < 20.3 ? 4 : 6.5;
const boss0 = { x: 0, z: 70 };

function newZombie(x, z) {
  return { x, z, y: 0, vz: rr(3.0, 4.6), ph: rr(0, 6.28), state: 0, age: 0, vx: 0, vy: 0, vzz: 0, rx: 0, rz: 0, vrx: 0, vrz: 0, ry: Math.PI, sc: rr(1.1, 1.32), lean: rr(0.15, 0.4), sway: rr(-0.5, 0.5), back: rnd() < 0.6, hit: 0 };
}
for (let i = 0; i < 40; i++) zombies.push(newZombie(rr(-1.7, 1.7), rr(30, 66)));

const REAR = 3.6;
function formation(N) {
  const n = Math.min(N, SM); const cols = Math.max(3, Math.min(6, Math.ceil(Math.sqrt(n * 1.2)))); const rows = Math.ceil(n / cols);
  const cs = n <= 12 ? 1.3 : 1.02; const out = []; let idx = 0;
  for (let r = 0; r < rows; r++) { const k = Math.min(cols, n - idx); for (let c = 0; c < k; c++) out.push([(c - (k - 1) / 2) * cs, REAR + (rows - 1 - r) * 1.1]); idx += k; }
  return out;
}
function syncSoldiers() {
  const slots = formation(S.N);
  while (soldiers.length < slots.length) { const sl = slots[soldiers.length]; soldiers.push({ x: S.sx + sl[0], z: sl[1], ph: rr(0, 6.28), born: t, tx: 0, tz: 0 }); }
  while (soldiers.length > slots.length) soldiers.pop();
  for (let i = 0; i < soldiers.length; i++) { soldiers[i].tx = slots[i][0]; soldiers[i].tz = slots[i][1]; }
}
syncSoldiers(); for (const s of soldiers) { s.x = s.tx; s.z = s.tz; s.born = -9; }

/* ---------------- effects helpers ---------------- */
const BLASTCOL = [0.55, 0.45, 0.4];
function killZ(z, type, ox, oz) {
  if (z.state !== 0) return; z.state = 1; z.age = 0; z.hitT = t;
  for (let i = 0; i < 4; i++) fx.bb({ x: z.x + rr(-0.3, 0.3), y: rr(0.9, 1.6), z: z.z + rr(-0.3, 0.3), vx: rr(-2, 2), vy: rr(1, 3), vz: rr(0, 3), drag: 3, s0: rr(0.35, 0.6), s1: rr(0.9, 1.4), life: rr(0.35, 0.6), ramp: 'goo', a0: 0.95, frame: 1, rot: rr(0, 6), additive: false });
  for (let i = 0; i < 5; i++) fx.streak({ x: z.x, y: rr(1.0, 1.6), z: z.z, vx: rr(-4, 4), vy: rr(2, 7), vz: rr(-1, 6), grav: 20, len: 0.35, w: 0.09, life: rr(0.4, 0.7), r: 0.45, g: 0.06, b: 0.05, a0: 1, fadeOut: false, goo: 1 });
  fx.bb({ x: z.x, y: 1.3, z: z.z - 0.3, vx: 0, vy: 0, vz: 0, s0: 0.9, s1: 1.8, life: 0.12, ramp: 'glow', r: 1, g: 0.9, b: 0.6, a0: 1, frame: 2, additive: true });
  if (type === 'blast') {
    const dx = z.x - ox, dz = z.z - oz, d = Math.hypot(dx, dz) + 0.4;
    z.vx = dx / d * rr(2, 7); z.vzz = dz / d * rr(2, 7) + rr(0, 2); z.vy = rr(6, 13); z.vrx = rr(-9, 9); z.vrz = rr(-6, 6);
  } else { z.vx = rr(-1, 1); z.vzz = rr(1.5, 4.5); z.vy = rr(2, 4.5); z.vrx = -rr(3, 6); z.vrz = rr(-2, 2); }
  if (type !== 'blast') {
    fx.bb({ x: z.x, y: 1.0, z: z.z, vx: 0, vy: 0.8, vz: 0, s0: 0.5, s1: 1.4, life: 0.5, ramp: 'smoke', a0: 0.5, c0: 0.25, frame: 1, rot: rr(0, 6), additive: false });
    for (let i = 0; i < 3; i++) fx.streak({ x: z.x, y: 1.1, z: z.z, vx: rr(-3, 3), vy: rr(1, 5), vz: rr(-3, 3), grav: 18, len: 0.5, w: 0.06, life: 0.4, r: 1, g: 0.8, b: 0.4, a0: 1, fadeOut: true });
  }
}
function blast(x, z, rad) {
  for (const zb of zombies) if (zb.state === 0 && Math.hypot((zb.x - x), (zb.z - z) * 0.85) < rad) killZ(zb, 'blast', x, z);
}
function explode(x, y, z, s, o = {}) {
  const kill = o.kill !== false, rad = o.rad || 3.3;
  fx.bb({ x, y: y + 0.6 * s, z, vx: 0, vy: 0, vz: 0, s0: 2.6 * s, s1: 6 * s, life: 0.2, ramp: 'glow', r: 1, g: 0.93, b: 0.7, a0: 1, frame: 2, additive: true, fade: 1.2 });
  const nf = Math.round(6 + 9 * s);
  for (let i = 0; i < nf; i++) {
    const a = rnd() * 6.283, d = rnd() * 0.8 * s;
    fx.bb({ x: x + Math.cos(a) * d, y: y + rr(0.2, 1.2) * s, z: z + Math.sin(a) * d, vx: Math.cos(a) * rr(0.5, 3.2) * s, vy: rr(1.5, 5.5) * s, vz: Math.sin(a) * rr(0.5, 3.2) * s, drag: 1.6, s0: rr(1.1, 1.9) * s, s1: rr(2.8, 4.4) * s, life: rr(0.45, 0.85), ramp: 'fire', a0: 1, frame: 0, rot: rr(0, 6.28), vr: rr(-2, 2), additive: false });
  }
  for (let i = 0; i < 3; i++) fx.bb({ x: x + rr(-0.4, 0.4) * s, y: y + rr(0.3, 1.1) * s, z: z + rr(-0.4, 0.4) * s, vx: 0, vy: rr(0.5, 2) * s, vz: 0, s0: 1.2 * s, s1: 2.5 * s, life: 0.3, ramp: 'glow', r: 1, g: 0.97, b: 0.82, a0: 0.95, frame: 2, additive: true });
  for (let i = 0; i < 3; i++) fx.bb({ x: x + rr(-0.5, 0.5) * s, y: y + rr(0.4, 1.2) * s, z: z + rr(-0.5, 0.5) * s, vx: rr(-1, 1), vy: rr(1, 3) * s, vz: rr(-1, 1), drag: 2, s0: 1.4 * s, s1: 2.8 * s, life: 0.32, ramp: 'fire', a0: 1, frame: 0, rot: rr(0, 6), additive: false });
  const ns = Math.round(5 + 5 * s);
  for (let i = 0; i < ns; i++) fx.bb({ x: x + rr(-0.8, 0.8) * s, y: y + rr(0.2, 1.2) * s, z: z + rr(-0.8, 0.8) * s, vx: rr(-1.5, 1.5) * s, vy: rr(1.2, 3.2) * s, vz: rr(-1.5, 1.5) * s, drag: 1.1, s0: rr(1.4, 2.2) * s, s1: rr(4, 6.5) * s, life: rr(1.2, 2.1), ramp: 'smoke', a0: rr(0.4, 0.65), c0: 0.12, frame: 1, rot: rr(0, 6.28), vr: rr(-0.6, 0.6), additive: false });
  for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283 + rr(0, 0.6); fx.bb({ x, y: y > 1 ? y : 0.4, z, vx: Math.cos(a) * rr(4, 7) * s, vy: 0.2, vz: Math.sin(a) * rr(4, 7) * s, drag: 3, s0: 1.3 * s, s1: 3.4 * s, life: 0.9, ramp: 'dust', a0: 0.4, frame: 1, rot: rr(0, 6), additive: false }); }
  const nsp = Math.round(14 + 16 * s);
  for (let i = 0; i < nsp; i++) { const a = rnd() * 6.283, sp = rr(4, 14) * s; fx.streak({ x, y: y + 0.4, z, vx: Math.cos(a) * sp * 0.7, vy: rr(3, 13) * Math.min(s, 1.4), vz: Math.sin(a) * sp * 0.7, grav: 22, len: 0.9, w: 0.09, life: rr(0.35, 0.8), r: 1, g: 0.8, b: 0.35, a0: 1, fadeOut: true }); }
  const nd = Math.round(3 + 6 * s);
  const dc = o.debCol || BLASTCOL;
  for (let i = 0; i < nd; i++) { const a = rnd() * 6.283, sp = rr(3, 9) * s; fx.debris({ x, y: y + 0.5, z, vx: Math.cos(a) * sp, vy: rr(5, 13) * Math.min(s, 1.4), vz: Math.sin(a) * sp, sz: rr(0.14, 0.36), ax: rr(0.6, 1.4), ay: rr(0.5, 1.2), az: rr(0.6, 1.4), rx: 0, rz: 0, vr: rr(-10, 10), life: rr(1.2, 2.0), r: dc[0], g: dc[1], b: dc[2] }); }
  fx.flat(fx.gl, x, z, y > 1 ? 1.0 : 0.06, 6 * s, 11 * s, 0.5, 0xff9a3a, 0.9);
  fx.flat(fx.rg, x, z, y > 1 ? 1.0 : 0.07, 1.5 * s, 9 * s, 0.45, 0xffd9a0, 0.8);
  if (s >= 0.8 && y < 1) fx.scorch(x, z, 2.3 * s);
  S.shake = Math.max(S.shake, o.shake ?? 0.55 * s);
  if (s >= 1.3) S.flash = Math.max(S.flash, 0.18 * s);
  events.push({ t, k: 'boom', s: Math.min(s, 2.2) });
  if (kill) blast(x, z, rad);
}
function muzzle(s) { return [s.x + 0.16, 1.85, s.z + 1.3]; }

/* ---------------- sim step ---------------- */
function step() {
  S.sx = wayX(t);
  syncSoldiers();
  for (const s of soldiers) { const k = Math.min(1, DT * 9); s.x += (S.sx + s.tx - s.x) * k; s.z += (s.tz - s.z) * k; }
  // gates
  for (const g of GATES) {
    const zf = ZS + 0.6 + (g.tc - t) * VG;
    if (g.hit === null && t >= g.tc) {
      g.hit = t; const [lab, eff] = g[g.take]; const prev = S.N;
      S.N = eff[0] === 'add' ? Math.max(1, S.N + eff[1]) : S.N * eff[1]; S.badge = t;
      const gx = g.take === 'L' ? -1.0 : 1.0; const neg = g[g.take][2];
      fx.bb({ x: gx, y: 1.0, z: ZS + 0.6, vx: 0, vy: 0, vz: 0, s0: 2.0, s1: 6.5, life: 0.35, ramp: 'glow', r: neg ? 1 : 0.5, g: neg ? 0.35 : 0.85, b: neg ? 0.3 : 1, a0: 1, frame: 2, additive: true });
      for (let i = 0; i < 26; i++) fx.streak({ x: gx + rr(-0.9, 0.9), y: rr(0.2, 1.4), z: ZS + 0.6, vx: rr(-6, 6), vy: rr(1, 9), vz: rr(-4, 8), grav: 14, len: 0.7, w: 0.07, life: rr(0.4, 0.8), r: neg ? 1 : 0.5, g: neg ? 0.4 : 0.9, b: neg ? 0.35 : 1, a0: 1, fadeOut: true });
      fx.flat(fx.gl, gx, ZS + 0.6, 0.06, 2.5, 7, 0.4, neg ? 0xff5050 : 0x60c8ff, 0.9);
      events.push({ t, k: neg ? 'neg' : 'gate', s: 1 });
      if (S.N > prev) for (let i = prev; i < Math.min(S.N, SM); i++) { /* newborns get pop via born time */ }
      syncSoldiers(); for (let i = Math.min(prev, SM); i < soldiers.length; i++) soldiers[i].born = t;
    }
    const zg = ZS + 0.6 + (g.tc - t) * VG;
    for (const side of ['L', 'R']) {
      const o = g[side + 'o']; o.position.z = zg; o.visible = zg > -3 && zg < 120;
      if (g.hit !== null && g.take === side) { const age = t - g.hit; o.visible = age < 0.12; o.scale.setScalar(1 + age * 3); }
    }
  }
  // barrels
  for (const e of BEV) {
    const b = e.b;
    if (!e.done && t >= e.t0 && t < e.t1) {
      const u = (t - e.t0) / (e.t1 - e.t0); const hp = Math.max(1, Math.round(e.hp0 * (1 - u)));
      if (hp !== b.hp) { b.hp = hp; b.label.material = world.labelMat(hp); }
      bAcc += 16 * DT;
      while (bAcc >= 1 && soldiers.length) { bAcc -= 1; const s = soldiers[(rnd() * soldiers.length) | 0]; const m = muzzle(s); const tx = b.x - e.side * 1.9, ty = b.y, tz = b.z + rr(-0.5, 0.5); const dx = tx - m[0], dy = ty - m[1], dz = tz - m[2], d = Math.hypot(dx, dy, dz), sp = 80; fx.streak({ x: m[0], y: m[1], z: m[2], vx: dx / d * sp, vy: dy / d * sp, vz: dz / d * sp, len: 1.8, w: 0.15, life: d / sp, a0: 1 }); }
      if (rnd() < 0.5) fx.streak({ x: b.x - e.side * 2.1, y: b.y + rr(-0.5, 0.8), z: b.z + rr(-0.8, 0.8), vx: rr(-3, 3) - e.side * 3, vy: rr(1, 6), vz: rr(-3, 3), grav: 18, len: 0.5, w: 0.06, life: 0.35, r: 1, g: 0.85, b: 0.4, a0: 1, fadeOut: true });
    }
    if (!e.done && t >= e.t1) {
      e.done = true; b.alive = false; b.mesh.visible = false; b.label.visible = false; if (b.pickup) b.pickup.visible = false;
      explode(b.x - e.side * 1.9, b.y + 0.3, b.z, 2.0, { rad: 4.6, debCol: [0.8, 0.12, 0.14], shake: 1.1 });
      if (b.pickup && !S.rocket) {
        S.rocket = true; S.upgradeT = t; S.flash = Math.max(S.flash, 0.4);
        fx.bb({ x: S.sx, y: 1.5, z: ZS - 1, vx: 0, vy: 0, vz: 0, s0: 4, s1: 12, life: 0.5, ramp: 'glow', r: 0.5, g: 1, b: 0.4, a0: 1, frame: 2, additive: true });
        for (let i = 0; i < 40; i++) fx.streak({ x: S.sx + rr(-2, 2), y: rr(0.5, 2), z: ZS - rr(0, 3), vx: rr(-4, 4), vy: rr(2, 10), vz: rr(-3, 3), grav: 12, len: 0.8, w: 0.08, life: rr(0.5, 1.0), r: 0.6, g: 1, b: 0.4, a0: 1, fadeOut: true });
        events.push({ t, k: 'up', s: 1 });
      }
    }
  }
  if (!S.rocket && t >= 14.4) { S.rocket = true; S.upgradeT = t; }
  // zombies
  sAcc += spawnRate(t) * DT;
  while (sAcc >= 1) { sAcc -= 1; if (zombies.length < ZM - 10) zombies.push(newZombie(rr(-1.7, 1.7), rr(62, 74))); }
  for (const z of zombies) {
    if (z.state === 0) {
      z.z -= z.vz * DT;
      if (z.z < 26) { const tx = S.sx + rr(-0.01, 0.01) * 0 + z.sway * 3; z.x += (tx - z.x) * 0.8 * DT; z.x = Math.max(-5.6, Math.min(5.6, z.x)); } else z.x = Math.max(-1.78, Math.min(1.78, z.x + z.sway * 0.12 * DT));
      if (z.z < ZS + 1.8) { killZ(z, 'shot'); }
      if (S.bossDead && z.die === undefined) z.die = t + rnd() * 0.5;
      if (z.die !== undefined && t >= z.die) killZ(z, 'blast', S.sx, 30);
    } else if (z.state === 1) {
      z.age += DT; z.vy -= 24 * DT; z.x += z.vx * DT; z.z += z.vzz * DT; z.y += z.vy * DT; z.rx += z.vrx * DT; z.rz += z.vrz * DT;
      if (z.y <= 0.15 && z.vy < 0) { z.y = 0.15; z.state = 2; z.age = 0; z.rx = z.back ? -Math.PI / 2 : Math.PI / 2; z.rz = 0; }
    } else { z.age += DT; if (z.age > 2.2) z.y -= 0.9 * DT; }
  }
  for (let i = zombies.length - 1; i >= 0; i--) if (zombies[i].state === 2 && zombies[i].y < -1.2) zombies.splice(i, 1);
  // rifle kills
  const bossOn = S.bossSpawned && !S.bossDead;
  const kRate = Math.max(2.5, S.N * 0.55) * (S.rocket ? 0.55 : 1) * (bossOn ? 0.4 : 1) * (t > 24.4 ? 0 : 1);
  kAcc += kRate * DT; kAcc = Math.min(kAcc, 4);
  if (kAcc >= 1) {
    const live = zombies.filter(z => z.state === 0 && z.z < 58).sort((a, b) => a.z - b.z);
    let li = 0;
    while (kAcc >= 1 && li < live.length && soldiers.length) {
      kAcc -= 1; const z = live[li++]; const s = soldiers[(rnd() * soldiers.length) | 0]; const m = muzzle(s);
      const dx = z.x - m[0], dy = 1.2 - m[1], dz = z.z - m[2], d = Math.hypot(dx, dy, dz), sp = 90;
      fx.streak({ x: m[0], y: m[1], z: m[2], vx: dx / d * sp, vy: dy / d * sp, vz: dz / d * sp, len: 2.4, w: 0.24, life: Math.min(d / sp, 0.5), a0: 1 });
      killZ(z, 'shot');
    }
  }
  // cosmetic bullet streams + muzzle flashes
  const firing = t > 0.25 && t < 24.4;
  if (firing) {
    const rate = S.rocket ? 3.2 : 9;
    for (const s of soldiers) {
      if (rnd() < rate * DT) { const m = muzzle(s); fx.streak({ x: m[0] + rr(-0.05, 0.05), y: m[1], z: m[2], vx: rr(-0.5, 0.5) - s.x * 0.05, vy: 0, vz: 62, len: 2.2, w: 0.22, life: Math.max(0.1, (60 - m[2]) / 62), a0: 1 }); }
      if (!S.rocket && rnd() < 0.35) { const m = muzzle(s); fx.bb({ x: m[0], y: m[1], z: m[2] + 0.25, vx: 0, vy: 0, vz: 0, s0: rr(0.45, 0.7), s1: 0.3, life: 0.06, ramp: 'glow', r: 1, g: 0.85, b: 0.45, a0: 1, frame: 2, additive: true }); }
    }
  }
  gun.push(firing ? Math.min(1, soldiers.length / 28) * (S.rocket ? 0.55 : 1) : 0);
  // rockets
  rAcc += rocketRate(t) * DT;
  while (rAcc >= 1 && soldiers.length) {
    rAcc -= 1; const s = soldiers[(rnd() * Math.min(soldiers.length, 12)) | 0]; const m = [s.x + 0.1, 1.75, s.z + 1.2];
    let tgt, onBoss = false;
    if (bossOn && t >= 20.3 && boss0.z < 62 && rnd() < 0.92) { onBoss = true; tgt = [boss0.x + rr(-1.3, 1.3), rr(3.4, 7.0), boss0.z - 0.8]; }
    else { const c = zombies.filter(z => z.state === 0 && z.z > 16 && z.z < 54); if (c.length) { const z = c[(rnd() * c.length) | 0]; tgt = [z.x, 0.8, z.z]; } else tgt = [rr(-1.5, 1.5), 0.8, rr(25, 45)]; }
    const d = Math.hypot(tgt[0] - m[0], tgt[1] - m[1], tgt[2] - m[2]); rockets.push({ t0: t, t1: t + d / 46, p0: m, p1: tgt, boss: onBoss });
    events.push({ t, k: 'rocket', s: 1 });
  }
  for (let i = rockets.length - 1; i >= 0; i--) {
    const r = rockets[i]; const u = (t - r.t0) / (r.t1 - r.t0);
    if (u >= 1) {
      rockets.splice(i, 1);
      if (r.boss) {
        S.bossHit = t; explode(r.p1[0], r.p1[1], r.p1[2] + 0.3, 0.7, { kill: false, shake: 0.6, debCol: [0.7, 0.3, 0.25] });
        if (dmg.length < 3 && !dmg.some(q => q.age < 0.2)) dmg.push({ x: r.p1[0] - 2.2 + rr(-0.5, 0.5), y: r.p1[1] + 0.8, z: r.p1[2], txt: String((60 + rnd() * 90) | 0), age: 0 });
      } else explode(r.p1[0], r.p1[1], r.p1[2], 1.3, { rad: 3.4, shake: 0.8 });
      continue;
    }
    const x = r.p0[0] + (r.p1[0] - r.p0[0]) * u, y = r.p0[1] + (r.p1[1] - r.p0[1]) * u + 1.6 * Math.sin(Math.PI * u), z = r.p0[2] + (r.p1[2] - r.p0[2]) * u;
    const dx = (r.p1[0] - r.p0[0]), dy = (r.p1[1] - r.p0[1]), dz = (r.p1[2] - r.p0[2]), dd = Math.hypot(dx, dy, dz);
    const vx = dx / dd * 46, vy = dy / dd * 46, vz = dz / dd * 46;
    fx.streak({ x, y, z, vx, vy, vz, len: 0.9, w: 0.26, life: DT * 1.2, r: 1, g: 0.95, b: 0.6, a0: 1 });
    fx.streak({ x, y, z, vx, vy, vz, len: 3.0, w: 0.36, life: DT * 1.2, r: 1, g: 0.55, b: 0.2, a0: 0.8 });
    fx.bb({ x, y, z, vx: rr(-0.3, 0.3), vy: 0.3, vz: rr(-0.3, 0.3), s0: 0.3, s1: 1.2, life: 0.7, ramp: 'smoke', a0: 0.5, c0: 0.8, frame: 1, rot: rr(0, 6), additive: false });
  }
  // boss
  if (!S.bossSpawned && t >= 19.2) { S.bossSpawned = true; boss.root.visible = true; events.push({ t, k: 'roar', s: 1 }); }
  if (S.bossSpawned && !S.bossDead) {
    boss0.z = 70 - (t - 19.2) * 8.5; boss0.z = Math.max(boss0.z, 28); boss0.x = 0.25 * Math.sin(t * 1.2);
    const ph = Math.floor((t - 19.2) / 0.58); if (ph !== S.bossStep && boss0.z > 28.1) { S.bossStep = ph; S.shake = Math.max(S.shake, 0.5); events.push({ t, k: 'step', s: 1 }); }
    if (t >= 24.5) {
      S.bossDead = true; S.flash = 0.85; S.shake = 3.2;
      for (let i = 0; i < 6; i++) setTimeout0.push([t + i * 0.08, boss0.x + rr(-1.3, 1.3), rr(2, 8), boss0.z + rr(-0.8, 0.8), 2.4 + rnd() * 0.8]);
    }
  }
  for (let i = setTimeout0.length - 1; i >= 0; i--) { const e = setTimeout0[i]; if (t >= e[0]) { setTimeout0.splice(i, 1); explode(e[1], e[2], e[3], e[4], { kill: false, shake: 1.5, debCol: [0.7, 0.28, 0.22] }); } }
  if (S.bossDead && S.victory < 0 && t >= 24.9) { S.victory = t; events.push({ t, k: 'victory', s: 1 }); }
  for (const d of dmg) d.age += DT; while (dmg.length && dmg[0].age > 0.7) dmg.shift();
  fx.step(DT);
  S.shake *= 0.86; S.flash = Math.max(0, S.flash - DT * 2.2);
  t += DT; fi++;
}
const setTimeout0 = [];

/* ---------------- draw ---------------- */
const _m = new THREE.Matrix4(), _m2 = new THREE.Matrix4(), _m3 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _v = new THREE.Vector3(), _s = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1);
function rigM(x, y, z, rx, ry, rz, sc) { _e.set(rx, ry, rz, 'YXZ'); _q.setFromEuler(_e); _v.set(x, y, z); _s.set(sc, sc, sc); return _m.compose(_v, _q, _s); }
function putLegs(a, b, i, rig, hx, hy, sw) {
  _e.set(sw, 0, 0); _q.setFromEuler(_e); _v.set(-hx, hy, 0); _m2.compose(_v, _q, ONE); _m3.multiplyMatrices(rig, _m2); a.setMatrixAt(i, _m3);
  _e.set(-sw, 0, 0); _q.setFromEuler(_e); _v.set(hx, hy, 0); _m2.compose(_v, _q, ONE); _m3.multiplyMatrices(rig, _m2); b.setMatrixAt(i, _m3);
}
const popE = (u) => u >= 1 ? 1 : (u <= 0 ? 0.2 : 0.2 + 0.8 * (1 - Math.pow(1 - u, 3)) + 0.25 * Math.sin(u * Math.PI));
function updateModels() {
  const bd = S.rocket ? sBodyL : sBodyR, off = S.rocket ? sBodyR : sBodyL; off.count = 0; bd.count = soldiers.length; sLegA.count = sLegB.count = soldiers.length;
  for (let i = 0; i < soldiers.length; i++) {
    const s = soldiers[i]; const w = t * 11 + s.ph; const sw = Math.sin(w) * 0.6; const bob = Math.abs(Math.sin(w)) * 0.06;
    const sc = popE((t - s.born) / 0.4) * 1.3;
    const rig = rigM(s.x, bob, s.z, 0.05, 0, Math.sin(w) * 0.03, sc);
    bd.setMatrixAt(i, rig); putLegs(sLegA, sLegB, i, rig, 0.12, 0.92, sw);
  }
  bd.instanceMatrix.needsUpdate = sLegA.instanceMatrix.needsUpdate = sLegB.instanceMatrix.needsUpdate = true;
  const n = zombies.length; zBody.count = zLegA.count = zLegB.count = n;
  for (let i = 0; i < n; i++) {
    const z = zombies[i]; let rig, sw = 0;
    if (z.state === 0) { const w = t * 9 + z.ph; sw = Math.sin(w) * 0.7; rig = rigM(z.x, Math.abs(Math.sin(w)) * 0.07, z.z, z.lean, Math.PI, Math.sin(w) * 0.08 + z.sway * 0.1, z.sc); }
    else if (z.state === 1) { sw = 0.5; rig = rigM(z.x, z.y, z.z, z.rx, z.ry, z.rz, z.sc); }
    else { sw = 0.2; rig = rigM(z.x, z.y, z.z, z.rx, z.ry, 0, z.sc); }
    zBody.setMatrixAt(i, rig); putLegs(zLegA, zLegB, i, rig, 0.11, 0.92, sw);
  }
  zBody.instanceMatrix.needsUpdate = zLegA.instanceMatrix.needsUpdate = zLegB.instanceMatrix.needsUpdate = true;
  // boss
  if (boss.root.visible) {
    const w = t * 5.6; const bd0 = S.bossDead ? Math.min(1, (t - 24.5) / 0.8) : 0;
    boss.root.position.set(boss0.x, Math.abs(Math.sin(w)) * 0.22 - bd0 * 3.2, boss0.z);
    boss.root.rotation.x = -bd0 * 1.1; boss.root.rotation.z = Math.sin(w) * 0.03;
    boss.legs[0].rotation.x = Math.sin(w) * 0.55; boss.legs[1].rotation.x = -Math.sin(w) * 0.55;
    boss.arms[0].rotation.x = -Math.sin(w) * 0.5 - 0.25; boss.arms[1].rotation.x = Math.sin(w) * 0.5 - 0.25;
    const hp = bossHP(t); const dmgF = 1 - hp / 999; const fl = Math.max(0, 1 - (t - S.bossHit) / 0.12);
    boss.mat.emissiveIntensity = dmgF * 0.12 + fl * 0.32;
    boss.wounds.forEach((wd, i) => wd.visible = dmgF > (i + 1) / 7.5);
    if (t > 25.6) boss.root.visible = false;
  }
}
const tmpV = new THREE.Vector3();
function scr(x, y, z) { tmpV.set(x, y, z).project(cam); return [(tmpV.x * 0.5 + 0.5) * W, (-tmpV.y * 0.5 + 0.5) * H]; }
function txt(s, x, y, size, fill, stroke, sw, weight = 700) {
  g2.font = `${weight} ${size}px Poppins, sans-serif`; g2.textAlign = 'center'; g2.textBaseline = 'middle'; g2.lineJoin = 'round';
  if (sw) { g2.strokeStyle = stroke; g2.lineWidth = sw; g2.strokeText(s, x, y); }
  g2.fillStyle = fill; g2.fillText(s, x, y);
}
function drawVictory(tv) {
  const k = W / 1080;
  g2.fillStyle = `rgba(4,6,14,${0.55 * Math.min(1, tv / 0.3)})`; g2.fillRect(0, 0, W, H);
  const p = Math.min(1, tv / 0.4); const sc = (1 + 2.2 * Math.pow(p - 1, 3) + 1.6 * Math.pow(p - 1, 2)) * k;
  const cx = W / 2, cy = H * 0.43;
  g2.save(); g2.translate(cx, cy); g2.scale(sc, sc);
  let gr = g2.createRadialGradient(0, 0, 10, 0, 0, 520); gr.addColorStop(0, 'rgba(255,200,60,0.55)'); gr.addColorStop(1, 'rgba(255,170,20,0)'); g2.fillStyle = gr; g2.fillRect(-540, -540, 1080, 1080);
  for (let i = 0; i < 16; i++) { const a = i / 16 * 6.283 + tv * 0.5; g2.fillStyle = 'rgba(255,214,90,0.10)'; g2.beginPath(); g2.moveTo(0, 0); g2.lineTo(Math.cos(a - 0.07) * 700, Math.sin(a - 0.07) * 700); g2.lineTo(Math.cos(a + 0.07) * 700, Math.sin(a + 0.07) * 700); g2.closePath(); g2.fill(); }
  const tri = (r, lw, col, fill) => { g2.beginPath(); g2.moveTo(-r * 1.05, -r * 0.82); g2.lineTo(r * 1.05, -r * 0.82); g2.lineTo(0, r * 1.0); g2.closePath(); g2.lineJoin = 'round'; if (fill) { g2.fillStyle = fill; g2.fill(); } g2.strokeStyle = col; g2.lineWidth = lw; g2.stroke(); };
  g2.shadowColor = 'rgba(255,190,40,0.9)'; g2.shadowBlur = 40;
  tri(330, 18, '#ffcf4a', 'rgba(255,190,40,0.14)'); g2.shadowBlur = 0;
  tri(290, 5, 'rgba(255,238,160,0.85)', null); tri(250, 3, 'rgba(255,214,90,0.55)', null);
  g2.shadowColor = 'rgba(255,170,30,0.95)'; g2.shadowBlur = 36;
  const tg = g2.createLinearGradient(0, -80, 0, 80); tg.addColorStop(0, '#fff3b0'); tg.addColorStop(0.5, '#ffd24a'); tg.addColorStop(1, '#f0a020');
  txt('VICTORY', 0, -150, 150, tg, '#6b3a00', 14, 800);
  g2.restore();
}
function draw() {
  updateModels();
  const sh = S.shake;
  const n1 = Math.sin(t * 41.3) * 0.6 + Math.sin(t * 23.1 + 1.3) * 0.4, n2 = Math.sin(t * 37.7 + 2.1) * 0.6 + Math.sin(t * 19.3 + 0.4) * 0.4, n3 = Math.sin(t * 29.9 + 4.2) * 0.6 + Math.sin(t * 17.1 + 2.2) * 0.4;
  cam.position.set(CAM.pos[0] + S.sx * 0.15 + n1 * sh * 0.32, CAM.pos[1] + n2 * sh * 0.26, CAM.pos[2] + n3 * sh * 0.26);
  cam.lookAt(CAM.look[0] + S.sx * 0.1 + n2 * sh * 0.2, CAM.look[1], CAM.look[2] + n1 * sh * 0.2);
  renderer.render(scene, cam);
  g2.drawImage(renderer.domElement, 0, 0);
  const k = W / 1080;
  // squad badge
  { const fz = soldiers.reduce((a, s) => Math.max(a, s.z), 0); const [bx, by] = scr(S.sx, 3.6, fz - 0.4); const pulse = 1 + 0.35 * Math.max(0, 1 - (t - S.badge) / 0.3); const s = String(S.N); const w = (54 + 30 * s.length) * k * pulse, h = 50 * k * pulse;
    g2.fillStyle = 'rgba(28,98,235,0.95)'; g2.beginPath(); g2.roundRect(bx - w / 2, by - h / 2, w, h, h / 2); g2.fill(); g2.strokeStyle = 'rgba(210,230,255,0.9)'; g2.lineWidth = 3 * k; g2.stroke();
    txt(s, bx, by + 2 * k, 38 * k * pulse, '#fff', 'rgba(8,30,90,0.9)', 6 * k); }
  // boss HP
  if (boss.root.visible && !S.bossDead) { const [bx, by] = scr(boss0.x, 10.6, boss0.z); const f = Math.max(0, 1 - (t - S.bossHit) / 0.1); txt(String(bossHP(t)), bx, by, (76 + 10 * f) * k, '#fff', '#000', 12 * k, 700); }
  for (const d of dmg) { const [dx, dy] = scr(d.x, d.y + d.age * 3, d.z); txt(d.txt, dx, dy, 34 * k, '#ffe45a', 'rgba(70,30,0,0.9)', 7 * k); }
  if (S.bossDead && t < 25.1) { const [bx, by] = scr(boss0.x, 10.6, boss0.z); txt('0', bx, by, 76 * k, '#fff', '#000', 12 * k, 700); }
  if (S.flash > 0.01) { g2.fillStyle = `rgba(255,240,220,${Math.min(0.9, S.flash)})`; g2.fillRect(0, 0, W, H); }
  if (S.victory >= 0) drawVictory(t - S.victory);
  return outc.toDataURL('image/jpeg', 0.93);
}


/* ---------------- state export for Blender ---------------- */
const R3 = (v) => Math.round(v * 1000) / 1000;
function camSet() {
  const sh = S.shake;
  const n1 = Math.sin(t * 41.3) * 0.6 + Math.sin(t * 23.1 + 1.3) * 0.4, n2 = Math.sin(t * 37.7 + 2.1) * 0.6 + Math.sin(t * 19.3 + 0.4) * 0.4, n3 = Math.sin(t * 29.9 + 4.2) * 0.6 + Math.sin(t * 17.1 + 2.2) * 0.4;
  const p = [CAM.pos[0] + S.sx * 0.15 + n1 * sh * 0.32, CAM.pos[1] + n2 * sh * 0.26, CAM.pos[2] + n3 * sh * 0.26];
  const l = [CAM.look[0] + S.sx * 0.1 + n2 * sh * 0.2, CAM.look[1], CAM.look[2] + n1 * sh * 0.2];
  cam.position.set(...p); cam.lookAt(...l); cam.updateMatrixWorld(); return { p, l };
}
function nscr(x, y, z) { tmpV.set(x, y, z).project(cam); return [R3(tmpV.x * 0.5 + 0.5), R3(-tmpV.y * 0.5 + 0.5)]; }
function getState() {
  const c = camSet();
  const st = { t: R3(t), f: fi, cam: c, flash: R3(S.flash), vic: S.victory >= 0 ? R3(t - S.victory) : -1, rocket: S.rocket ? 1 : 0, upT: R3(t - S.upgradeT) };
  st.sold = soldiers.map(s => [R3(s.x), R3(s.z), R3((t * 11 + s.ph) % 6.2832), R3(popE((t - s.born) / 0.4))]);
  st.zomb = zombies.map(z => [z.state, R3(z.x), R3(z.y), R3(z.z), R3(z.rx), R3(z.ry), R3(z.rz), R3(z.sc), R3((t * 9 + z.ph) % 6.2832), R3(z.lean), R3(z.sway), z.hitT !== undefined ? R3(t - z.hitT) : 9, (z.ph * 1000 | 0) % 7]);
  if (boss.root.visible) {
    const hp = bossHP(t);
    st.boss = { x: R3(boss0.x), z: R3(boss0.z), w: R3(t * 5.6), dead: S.bossDead ? R3(t - 24.5) : -1, dmg: R3(1 - hp / 999), hit: R3(t - S.bossHit), hp };
  }
  st.rk = rockets.map(r => { const u = (t - r.t0) / (r.t1 - r.t0); const x = r.p0[0] + (r.p1[0] - r.p0[0]) * u, y = r.p0[1] + (r.p1[1] - r.p0[1]) * u + 1.6 * Math.sin(Math.PI * u), z = r.p0[2] + (r.p1[2] - r.p0[2]) * u; const u2 = Math.min(1, u + 0.02); const x2 = r.p0[0] + (r.p1[0] - r.p0[0]) * u2, y2 = r.p0[1] + (r.p1[1] - r.p0[1]) * u2 + 1.6 * Math.sin(Math.PI * u2), z2 = r.p0[2] + (r.p1[2] - r.p0[2]) * u2; return [R3(x), R3(y), R3(z), R3(x2 - x), R3(y2 - y), R3(z2 - z)]; });
  st.gates = []; for (const g of GATES) for (const side of ['L', 'R']) { const o = g[side + 'o']; st.gates.push([g[side][0], g[side][2] ? 1 : 0, R3(o.position.x), R3(o.position.z), o.visible ? 1 : 0, R3(o.scale.x)]); }
  st.bar = world.barrels.map(b => [b.alive === false ? 0 : 1, b.hp, b.pickup ? (b.pickup.visible ? 1 : 0) : -1]);
  // fx
  const pb = (pool) => { const n = pool.g.instanceCount, a = pool.arrs, o = []; for (let i = 0; i < n; i++) o.push([R3(a.iPos.array[i * 3]), R3(a.iPos.array[i * 3 + 1]), R3(a.iPos.array[i * 3 + 2]), R3(a.iData.array[i * 4]), R3(a.iData.array[i * 4 + 1]), a.iData.array[i * 4 + 2], R3(a.iCol.array[i * 4]), R3(a.iCol.array[i * 4 + 1]), R3(a.iCol.array[i * 4 + 2]), R3(a.iCol.array[i * 4 + 3])]); return o; };
  st.pa = pb(fx.alp); st.pd = pb(fx.add);
  { const n = fx.str.g.instanceCount, a = fx.str.arrs, o = []; for (let i = 0; i < n; i++) o.push([R3(a.iP0.array[i * 3]), R3(a.iP0.array[i * 3 + 1]), R3(a.iP0.array[i * 3 + 2]), R3(a.iP1.array[i * 3]), R3(a.iP1.array[i * 3 + 1]), R3(a.iP1.array[i * 3 + 2]), R3(a.iW.array[i]), R3(a.iCol.array[i * 4]), R3(a.iCol.array[i * 4 + 1]), R3(a.iCol.array[i * 4 + 2]), R3(a.iCol.array[i * 4 + 3]), fx.sGoo[i]]); st.st = o; }
  st.deb = fx.D.map(p => { const fade = Math.min(1, (p.life - p.age) / 0.4); const k = p.sz * fade; return [R3(p.x), R3(p.y), R3(p.z), R3(p.rx), R3(p.rz), R3(k * p.ax), R3(k * p.ay), R3(k * p.az), R3(p.r), R3(p.g), R3(p.b)]; });
  st.flat = []; for (const [arr, k] of [[fx.gl, 0], [fx.rg, 1], [fx.sc, 2]]) for (const f of arr) if (f.on) st.flat.push([k, R3(f.m.position.x), R3(f.m.position.y), R3(f.m.position.z), R3(f.m.scale.x), R3(f.m.material.opacity), R3(f.col.r), R3(f.col.g), R3(f.col.b), R3(f.m.rotation.z)]);
  // HUD (normalized screen coords)
  const fz = soldiers.reduce((a, s) => Math.max(a, s.z), 0);
  st.hud = { badge: [...nscr(S.sx, 3.6, fz - 0.4), S.N, R3(Math.max(0, 1 - (t - S.badge) / 0.3))], dmg: dmg.map(d => [...nscr(d.x, d.y + d.age * 3, d.z), d.txt, R3(d.age)]) };
  if (boss.root.visible && (!S.bossDead || t < 25.1)) st.hud.boss = [...nscr(boss0.x, 10.6, boss0.z), S.bossDead ? 0 : bossHP(t), R3(Math.max(0, 1 - (t - S.bossHit) / 0.1))];
  return st;
}
window.nextState = () => { updateModels(); const s = JSON.stringify(getState()); step(); return s; };
window.worldInfo = () => JSON.stringify({ barrels: world.barrels.map(b => ({ side: b.side, row: b.row, x: b.x, y: b.y, z: b.z, pick: b.pickup ? (b.pickup.children.length > 6 ? 'turret' : 'launcher') : null, pyaw: b.pickup ? b.pickup.rotation.y : 0 })), cam: CAM });

/* ---------------- API ---------------- */
window.nextFrame = () => { const u = draw(); step(); return u; };
window.seek = (n) => { while (fi < n) step(); return fi; };
window.drawNow = () => draw();
window.getEvents = () => JSON.stringify({ events, gun });
window._r = renderer; window._scene = scene; window._fx = fx; window._dbg = () => JSON.stringify({P: fx.P.length, S: fx.S.length, add: fx.add.g.instanceCount, alp: fx.alp.g.instanceCount, str: fx.str.g.instanceCount, deb: fx.D.length, t, N: S.N, z: zombies.length, rk: rockets.length});
window.ready = true;
