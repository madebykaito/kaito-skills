import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import * as T from './tex.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion, E = THREE.Euler, M4 = THREE.Matrix4;
const UP = new V3(0, 1, 0);

/* ---------------- geometry helpers (vertex-coloured, non-indexed) ---------------- */
function paint(g, col) {
  const n = g.attributes.position.count, a = new Float32Array(n * 3), c = new THREE.Color(col);
  for (let i = 0; i < n; i++) { a[3 * i] = c.r; a[3 * i + 1] = c.g; a[3 * i + 2] = c.b; }
  g.setAttribute('color', new THREE.BufferAttribute(a, 3));
  return g.index ? g.toNonIndexed() : g;
}
const xf = (g, p, r = [0, 0, 0], s = [1, 1, 1]) => { g.applyMatrix4(new M4().compose(new V3(...p), new Q().setFromEuler(new E(...r)), new V3(...s))); return g; };
export const box = (w, h, d, col, p, r) => paint(xf(new THREE.BoxGeometry(w, h, d), p, r), col);
export const ell = (rx, ry, rz, col, p, r, seg = [10, 8]) => paint(xf(new THREE.SphereGeometry(1, seg[0], seg[1]), p, r || [0, 0, 0], [rx, ry, rz]), col);
export const cone = (rad, h, col, p, r, seg = 6) => paint(xf(new THREE.ConeGeometry(rad, h, seg), p, r), col);
export function limb(p0, p1, r, col, seg = 5, rings = 2) {
  const a = new V3(...p0), b = new V3(...p1), len = a.distanceTo(b);
  const g = new THREE.CapsuleGeometry(r, Math.max(0.001, len - 2 * r), rings, seg);
  const q = new Q().setFromUnitVectors(UP, b.clone().sub(a).normalize());
  g.applyMatrix4(new M4().compose(a.clone().add(b).multiplyScalar(0.5), q, new V3(1, 1, 1)));
  return paint(g, col);
}
export const merge = (list) => { const m = mergeGeometries(list); if (!m) throw new Error('merge failed'); m.computeVertexNormals(); return m; };

/* ---------------- soldier ---------------- */
const BLUE = 0x2f6df0, NAVY = 0x14224f, DBLUE = 0x1d3f9a, SKIN = 0xd9a98a, GUN = 0x24262c;
export function soldierBody(launcher) {
  const L = [
    box(0.46, 0.54, 0.28, BLUE, [0, 1.24, 0]),
    box(0.50, 0.36, 0.33, NAVY, [0, 1.30, 0.01]),
    box(0.16, 0.12, 0.05, 0x3a4a7a, [-0.1, 1.16, 0.19]), box(0.16, 0.12, 0.05, 0x3a4a7a, [0.1, 1.16, 0.19]),
    box(0.50, 0.08, 0.30, 0x101420, [0, 0.98, 0]),
    box(0.42, 0.22, 0.26, DBLUE, [0, 0.88, 0]),
    box(0.36, 0.40, 0.15, NAVY, [0, 1.28, -0.22]),
    ell(0.12, 0.12, 0.12, BLUE, [-0.27, 1.46, 0]), ell(0.12, 0.12, 0.12, BLUE, [0.27, 1.46, 0]),
    ell(0.12, 0.13, 0.13, SKIN, [0, 1.66, 0.02]),
    ell(0.18, 0.17, 0.19, 0x1a2147, [0, 1.71, 0.0]),
    box(0.26, 0.07, 0.1, 0x0c0f1c, [0, 1.67, 0.13]),
    box(0.30, 0.04, 0.22, 0x2e4aa8, [0, 1.78, 0.02]),
  ];
  if (!launcher) {
    L.push(limb([-0.28, 1.42, 0.02], [-0.18, 1.3, 0.34], 0.07, BLUE), limb([-0.18, 1.3, 0.34], [-0.05, 1.32, 0.62], 0.06, SKIN));
    L.push(limb([0.28, 1.42, 0.02], [0.2, 1.28, 0.3], 0.07, BLUE), limb([0.2, 1.28, 0.3], [0.08, 1.36, 0.5], 0.06, SKIN));
    L.push(box(0.08, 0.11, 0.95, GUN, [0.02, 1.36, 0.62], [-0.14, 0, 0]));
    L.push(box(0.06, 0.06, 0.18, 0xff9a2a, [0.02, 1.43, 1.12], [-0.14, 0, 0]));
    L.push(box(0.07, 0.2, 0.1, GUN, [0.02, 1.2, 0.5], [0.1, 0, 0]));
    L.push(box(0.07, 0.09, 0.2, 0x3a3d46, [0.02, 1.4, 0.2]));
  } else {
    L.push(limb([-0.28, 1.44, 0.02], [-0.14, 1.34, 0.3], 0.07, BLUE), limb([-0.14, 1.34, 0.3], [0.02, 1.5, 0.45], 0.06, SKIN));
    L.push(limb([0.28, 1.44, 0.02], [0.24, 1.5, -0.1], 0.07, BLUE), limb([0.24, 1.5, -0.1], [0.1, 1.62, 0.1], 0.06, SKIN));
    L.push(paint(xf(new THREE.CylinderGeometry(0.085, 0.085, 0.95, 8), [0.1, 1.64, 0.32], [Math.PI / 2 - 0.12, 0, 0]), 0x3b3f49));
    L.push(paint(xf(new THREE.CylinderGeometry(0.12, 0.085, 0.18, 8), [0.1, 1.7, 0.85], [Math.PI / 2 - 0.12, 0, 0]), 0xffa31f));
    L.push(paint(xf(new THREE.CylinderGeometry(0.115, 0.115, 0.16, 8), [0.1, 1.58, -0.2], [Math.PI / 2 - 0.12, 0, 0]), 0xffc233));
    L.push(box(0.07, 0.1, 0.22, 0x23252b, [0.1, 1.78, 0.35]));
  }
  return merge(L);
}
export function soldierLeg(side) {
  const x = 0;
  return merge([
    limb([x, 0, 0], [x, -0.45, 0.04], 0.11, DBLUE, 5, 1),
    limb([x, -0.45, 0.04], [x, -0.84, 0], 0.09, 0x1a3585, 5, 1),
    box(0.15, 0.1, 0.3, 0x0d0f16, [x, -0.88, 0.07]),
    ell(0.1, 0.07, 0.1, 0x0d0f16, [x, -0.42, 0.1], [0, 0, 0], [6, 4]),
  ]);
}

/* ---------------- zombie ---------------- */
const ZSKIN = 0x7d8473, ZSHIRT = 0x4a3a34, ZPANT = 0x2e2c32;
export function zombieBody() {
  return merge([
    ell(0.26, 0.34, 0.17, ZSHIRT, [0, 1.25, 0], [0, 0, 0], [8, 6]),
    ell(0.22, 0.14, 0.17, ZPANT, [0, 0.92, 0], [0, 0, 0], [6, 4]),
    ell(0.14, 0.16, 0.15, ZSKIN, [0, 1.66, 0.1], [0, 0, 0], [8, 6]),
    box(0.1, 0.05, 0.08, 0x2a1214, [0, 1.6, 0.22]),
    limb([-0.27, 1.45, 0.02], [-0.3, 1.38, 0.78], 0.065, ZSKIN, 5, 1),
    limb([0.27, 1.45, 0.02], [0.3, 1.62, 0.7], 0.065, ZSKIN, 5, 1),
    box(0.4, 0.3, 0.1, 0x2f2a28, [0, 1.35, -0.14], [0.1, 0, 0]),
  ]);
}
export function zombieLeg() {
  return merge([
    limb([0, 0, 0], [0, -0.45, 0.03], 0.1, ZPANT, 5, 1),
    limb([0, -0.45, 0.03], [0, -0.86, 0], 0.085, ZPANT, 5, 1),
    box(0.13, 0.08, 0.26, 0x1c1b1e, [0, -0.88, 0.06]),
  ]);
}

/* ---------------- boss ---------------- */
export function buildBoss() {
  const FLESH = 0x8c5446, FLESH2 = 0x70392f, PANT = 0x3d3030, DARK = 0x2a2226;
  const root = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.05, emissive: new THREE.Color(0xff5a1a), emissiveIntensity: 0.0 });
  const mk = (geo, parent = root) => { const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.receiveShadow = true; parent.add(m); return m; };
  // torso + head merged
  const torso = merge([
    ell(1.35, 1.05, 0.95, PANT, [0, 3.05, 0.0], [0, 0, 0], [12, 8]),
    ell(1.55, 1.35, 1.05, FLESH, [0, 4.55, 0.15], [0.12, 0, 0], [14, 10]),
    ell(0.9, 0.7, 0.55, FLESH2, [-0.78, 4.95, 0.78], [0.2, 0, 0], [12, 8]), ell(0.9, 0.7, 0.55, FLESH2, [0.78, 4.95, 0.78], [0.2, 0, 0], [12, 8]),
    ell(0.95, 0.8, 0.75, FLESH2, [0, 3.85, 0.62], [0, 0, 0], [12, 8]),
    ell(0.95, 0.85, 0.9, FLESH, [-1.75, 5.45, 0.1], [0, 0, 0], [12, 8]), ell(0.95, 0.85, 0.9, FLESH, [1.75, 5.45, 0.1], [0, 0, 0], [12, 8]),
    ell(1.1, 0.55, 0.8, FLESH2, [0, 5.75, -0.2], [0.3, 0, 0], [12, 8]),
    ell(0.62, 0.64, 0.62, 0xa86552, [0, 6.05, 1.0], [0, 0, 0], [12, 10]),
    box(0.8, 0.28, 0.7, 0x5a2b27, [0, 5.62, 1.22]),
    box(0.62, 0.1, 0.1, 0xf1e6c8, [0, 5.74, 1.52]),
    ell(0.13, 0.1, 0.1, 0xffe14a, [-0.28, 6.12, 1.55], [0, 0, 0], [6, 5]), ell(0.13, 0.1, 0.1, 0xffe14a, [0.28, 6.12, 1.55], [0, 0, 0], [6, 5]),
    cone(0.24, 0.9, DARK, [-0.45, 6.55, 0.7], [-0.3, 0, 0.3]), cone(0.24, 0.9, DARK, [0.45, 6.55, 0.7], [-0.3, 0, -0.3]),
    cone(0.28, 1.1, DARK, [0, 5.6, -1.0], [-0.9, 0, 0]), cone(0.28, 1.0, DARK, [0, 4.6, -1.15], [-1.1, 0, 0]), cone(0.28, 0.9, DARK, [0, 3.7, -1.1], [-1.2, 0, 0]),
    cone(0.25, 0.7, DARK, [-1.75, 6.25, 0.0], [0, 0, 0.35]), cone(0.25, 0.7, DARK, [1.75, 6.25, 0.0], [0, 0, -0.35]),
  ]);
  mk(torso);
  // arms (pivot at shoulder)
  const arms = [];
  for (const s of [-1, 1]) {
    const g = new THREE.Group(); g.position.set(s * 1.85, 5.3, 0.1); root.add(g);
    const arm = merge([
      limb([0, 0, 0], [s * 0.3, -1.7, 0.45], 0.62, FLESH, 8, 3),
      limb([s * 0.3, -1.7, 0.45], [s * 0.15, -3.2, 1.1], 0.55, FLESH2, 8, 3),
      ell(0.82, 0.78, 0.82, FLESH, [s * 0.1, -3.55, 1.25], [0, 0, 0], [10, 8]),
    ]);
    mk(arm, g); arms.push(g);
  }
  const legs = [];
  for (const s of [-1, 1]) {
    const g = new THREE.Group(); g.position.set(s * 0.8, 3.0, 0); root.add(g);
    const leg = merge([
      limb([0, 0, 0], [s * 0.1, -1.55, 0.2], 0.62, PANT, 8, 3),
      limb([s * 0.1, -1.55, 0.2], [0, -2.95, 0.05], 0.5, FLESH2, 8, 3),
      box(0.95, 0.35, 1.5, DARK, [0, -3.0, 0.4]),
    ]);
    mk(leg, g); legs.push(g);
  }
  // glowing wounds
  const wounds = [];
  const wm = new THREE.MeshBasicMaterial({ color: 0xff8a2a });
  for (const p of [[-0.6, 4.7, 1.12], [0.7, 4.2, 1.2], [0.1, 5.05, 1.15], [-0.9, 3.9, 1.0], [0.9, 5.0, 1.05], [-0.2, 4.0, 1.3]]) {
    const w = new THREE.Mesh(new THREE.SphereGeometry(0.2, 8, 6), wm); w.position.set(...p); w.scale.set(1.2, 0.9, 0.35); w.visible = false; root.add(w); wounds.push(w);
  }
  return { root, arms, legs, mat, wounds };
}

/* ---------------- world ---------------- */
export function buildWorld(scene) {
  const out = {};
  // --- textures / materials
  const asphalt = T.mkTex(T.asphaltCanvas(2048), { repeat: true });
  const DECK_W = 12.4, DECK_L = 260, DECK_Z0 = -25;
  asphalt.repeat.set(1, DECK_L / DECK_W);
  const deckMat = new THREE.MeshStandardMaterial({ map: asphalt, bumpMap: asphalt, bumpScale: 1.4, roughness: 0.93, metalness: 0 });
  const conc = T.mkTex(T.concreteCanvas(512), { repeat: true });
  const concTop = conc.clone(); concTop.repeat.set(1, 60); concTop.needsUpdate = true;
  const concMat = new THREE.MeshStandardMaterial({ map: conc, roughness: 0.9 });
  const concTopMat = new THREE.MeshStandardMaterial({ map: concTop, roughness: 0.9 });
  const steel = new THREE.MeshStandardMaterial({ color: 0x2b66c4, roughness: 0.38, metalness: 0.55 });
  const steelDark = new THREE.MeshStandardMaterial({ color: 0x1d3f77, roughness: 0.45, metalness: 0.5 });
  const rail = new THREE.MeshStandardMaterial({ color: 0xdfe6ee, roughness: 0.4, metalness: 0.6 });
  const add = (m, cast = false, recv = true) => { m.castShadow = cast; m.receiveShadow = recv; scene.add(m); return m; };
  const zc = DECK_Z0 + DECK_L / 2;

  // deck
  const deck = new THREE.Mesh(new THREE.PlaneGeometry(DECK_W, DECK_L), deckMat); deck.rotation.x = -Math.PI / 2; deck.position.set(0, 0, zc); add(deck);
  add(new THREE.Mesh(new THREE.BoxGeometry(DECK_W + 0.6, 1.6, DECK_L), new THREE.MeshStandardMaterial({ color: 0x4d5056, roughness: 0.9 })), false, true).position.set(0, -0.84, zc);
  // outer jersey barriers + railing
  for (const s of [-1, 1]) {
    add(new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.8, DECK_L), concMat), true).position.set(s * (DECK_W / 2 - 0.1), 0.4, zc);
    const post = new THREE.InstancedMesh(new THREE.BoxGeometry(0.1, 1.0, 0.1), steel, 100); const d = new THREE.Object3D();
    for (let i = 0; i < 100; i++) { d.position.set(s * (DECK_W / 2 - 0.1), 1.3, DECK_Z0 + i * 2.6); d.updateMatrix(); post.setMatrixAt(i, d.matrix); }
    post.castShadow = true; scene.add(post);
    for (const y of [1.35, 1.75]) add(new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.07, DECK_L), rail)).position.set(s * (DECK_W / 2 - 0.1), y, zc);
  }
  // platforms with lane walls
  const PZ0 = 25.5, PL = 220, PX = 4.0, PW = 4.0;
  for (const s of [-1, 1]) {
    const mats = [steel, steel, concTopMat, steelDark, steel, steel];
    add(new THREE.Mesh(new THREE.BoxGeometry(PW, 0.95, PL), mats), true).position.set(s * PX, 0.475, PZ0 + PL / 2);
    add(new THREE.Mesh(new THREE.BoxGeometry(0.3, 1.6, PL), steel), true).position.set(s * 2.12, 0.8, PZ0 + PL / 2);
    const strip = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.08, PL), new THREE.MeshBasicMaterial({ color: 0x9fe3ff, fog: true }));
    strip.position.set(s * 2.12, 1.62, PZ0 + PL / 2); scene.add(strip);
    // hazard blocks at platform front
    const hz = new THREE.Mesh(new THREE.BoxGeometry(PW, 0.2, 0.5), new THREE.MeshStandardMaterial({ color: 0xf3c11a, roughness: 0.6 }));
    hz.position.set(s * PX, 0.98, PZ0 + 0.3); add(hz);
  }
  // --- barrels
  const barrelTex = T.mkTex(T.barrelCanvas(), { repeat: false });
  const barrelSide = new THREE.MeshStandardMaterial({ map: barrelTex, roughness: 0.38, metalness: 0.45 });
  const barrelCap = new THREE.MeshStandardMaterial({ color: 0x9d1d24, roughness: 0.5, metalness: 0.5 });
  const barrelGeo = new THREE.CylinderGeometry(1.25, 1.25, 3.85, 24, 1); barrelGeo.rotateZ(Math.PI / 2);
  const labelMats = {};
  const labelMat = (n) => labelMats[n] || (labelMats[n] = new THREE.MeshBasicMaterial({ map: T.mkTex(T.numberCanvas(String(n)), { aniso: 4 }), transparent: true, depthWrite: false, depthTest: false, fog: false }));
  const labelGeo = new THREE.PlaneGeometry(2.5, 1.56);
  out.labelMat = labelMat;
  out.barrels = [];
  const ROW0 = 28.0, ROWS = 34, SP = 2.62;
  for (const s of [-1, 1]) for (let i = 0; i < ROWS; i++) {
    const z = ROW0 + i * SP, y = 0.95 + 1.25;
    const m = new THREE.Mesh(barrelGeo, [barrelSide, barrelCap, barrelCap]); m.position.set(s * PX, y, z); add(m, true);
    const lab = new THREE.Mesh(labelGeo, labelMat(12)); lab.position.set(s * PX, y + 1.45, z - 1.05); lab.renderOrder = 6; lab.material.depthTest = false; scene.add(lab);
    out.barrels.push({ side: s, row: i, z, x: s * PX, y, hp: 12, alive: true, mesh: m, label: lab });
  }
  // --- weapon pickups with green outlines
  const outline = (grp) => {
    const green = new THREE.MeshBasicMaterial({ color: 0x66ff3a, side: THREE.BackSide, fog: false });
    const extra = [];
    grp.traverse(o => { if (o.isMesh) { const m = new THREE.Mesh(o.geometry, green); m.position.copy(o.position); m.rotation.copy(o.rotation); m.scale.copy(o.scale).multiplyScalar(1.16); extra.push([o.parent, m]); } });
    for (const [p, m] of extra) p.add(m);
    return grp;
  };
  const gold = new THREE.MeshStandardMaterial({ color: 0xd5a74a, roughness: 0.35, metalness: 0.8 });
  const olive = new THREE.MeshStandardMaterial({ color: 0x6d7442, roughness: 0.5, metalness: 0.5 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x2a2d33, roughness: 0.5, metalness: 0.6 });
  const launcher = () => {
    const g = new THREE.Group();
    const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 2.6, 12), olive); tube.rotation.x = Math.PI / 2; g.add(tube);
    const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.2, 0.5, 12), gold); tip.rotation.x = Math.PI / 2; tip.position.z = 1.4; g.add(tip);
    const sc = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.24, 0.8), dark); sc.position.set(0, 0.3, 0.2); g.add(sc);
    const gr = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.5, 0.2), dark); gr.position.set(0, -0.35, 0.1); g.add(gr);
    return outline(g);
  };
  const turret = () => {
    const g = new THREE.Group();
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.7, 0.5, 14), gold); base.position.y = 0.2; g.add(base);
    const body = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.7, 1.0), olive); body.position.y = 0.8; g.add(body);
    for (const dx of [-0.3, 0, 0.3]) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 1.6, 8), dark); b.rotation.x = Math.PI / 2; b.position.set(dx, 0.9, 1.0); g.add(b); }
    return outline(g);
  };
  const pick = (side, row, mk, yaw) => {
    const b = out.barrels.find(o => o.side === side && o.row === row); const g = mk(); g.position.set(b.x + 0.4, b.y + 1.25 + 0.25, b.z + 0.1); g.rotation.y = yaw; g.scale.setScalar(1.45); scene.add(g); b.pickup = g; return g;
  };
  pick(1, 2, launcher, -0.2); pick(-1, 5, turret, 0.15); pick(1, 7, launcher, 0.2); pick(-1, 9, launcher, -0.1);
  // --- city
  const winTex = T.mkTex(T.windowCanvas(), { repeat: true });
  T.seed(4242);
  const geos = [];
  const palette = [[0.86, 0.9, 0.97], [0.66, 0.74, 0.88], [0.97, 0.93, 0.85], [0.55, 0.64, 0.8], [0.8, 0.84, 0.9], [0.9, 0.78, 0.7], [0.62, 0.78, 0.82]];
  const pushBox = (cx, cz, w, d, top, bot, col, roof) => {
    const h = top - bot; const g = new THREE.BoxGeometry(w, h, d); g.translate(cx, bot + h / 2, cz);
    const uv = g.attributes.uv; const off = T.rnd();
    const sizes = [[d, h], [d, h], null, null, [w, h], [w, h]];
    for (let f = 0; f < 6; f++) for (let v = 0; v < 4; v++) {
      const i = f * 4 + v;
      if (!sizes[f]) { uv.setXY(i, 0.02 + 0.01 * v, 0.02); }
      else uv.setXY(i, uv.getX(i) * sizes[f][0] / 9 + off, uv.getY(i) * sizes[f][1] / 14);
    }
    const n = g.attributes.position.count, ca = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { const isRoof = (Math.floor(i / 4) === 2); const k = isRoof ? 0.78 : 1; ca[3 * i] = col[0] * k; ca[3 * i + 1] = col[1] * k; ca[3 * i + 2] = col[2] * k; }
    g.setAttribute('color', new THREE.BufferAttribute(ca, 3));
    geos.push(g);
  };
  for (let gx = -300; gx < 300; gx += T.R(13, 20)) {
    for (let gz = -90; gz < 430; gz += T.R(13, 20)) {
      if (Math.abs(gx) < 12 || T.rnd() < 0.10) continue;
      const w = T.R(7, 14), d = T.R(7, 14);
      const near = Math.abs(gx) < 60;
      const top = near ? T.R(-62, -24) : T.R(-48, 6) + (T.rnd() < 0.07 ? T.R(10, 34) : 0);
      const c = palette[(T.rnd() * palette.length) | 0], k = T.R(0.82, 1.0);
      const col = [c[0] * k, c[1] * k, c[2] * k];
      pushBox(gx + T.R(-3, 3), gz + T.R(-3, 3), w, d, top, -140, col, true);
      if (T.rnd() < 0.85) pushBox(gx + T.R(-2, 2), gz + T.R(-2, 2), w * T.R(0.25, 0.5), d * T.R(0.25, 0.5), top + T.R(1, 4), top, [0.55, 0.57, 0.62], true);
    }
  }
  const cityGeo = mergeGeometries(geos.map(g => g.index ? g.toNonIndexed() : g));
  const city = new THREE.Mesh(cityGeo, new THREE.MeshStandardMaterial({ map: winTex, vertexColors: true, roughness: 0.8, metalness: 0.05 }));
  city.receiveShadow = false; scene.add(city);
  // haze layers
  for (const [y, op] of [[-16, 0.26], [-32, 0.30], [-52, 0.32]]) {
    const h = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200), new THREE.MeshBasicMaterial({ color: 0xd6e4f2, transparent: true, opacity: op, depthWrite: false, fog: false }));
    h.rotation.x = -Math.PI / 2; h.position.set(0, y, 150); h.renderOrder = 1; scene.add(h);
  }
  out.deckW = DECK_W;
  return out;
}

/* ---------------- gates ---------------- */
export function makeGate(label, neg) {
  const g = new THREE.Group();
  const w = 1.9, h = 2.1;
  const tex = T.mkTex(T.gateCanvas(label, neg), { aniso: 4 });
  const panel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false }));
  panel.position.y = h / 2 + 0.05; panel.rotation.y = Math.PI; g.add(panel);
  const col = neg ? 0xff8a8a : 0x8fe8ff, post = neg ? 0xd63a3a : 0x2a86ff;
  const bar = new THREE.MeshBasicMaterial({ color: col, fog: false });
  for (const sx of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.16, h + 0.1, 0.16), new THREE.MeshStandardMaterial({ color: post, emissive: post, emissiveIntensity: 0.5, roughness: 0.4, metalness: 0.4 })); p.position.set(sx * (w / 2), (h + 0.1) / 2, 0); p.castShadow = true; g.add(p); }
  const top = new THREE.Mesh(new THREE.BoxGeometry(w, 0.12, 0.14), bar); top.position.y = h + 0.1; g.add(top);
  const bot = new THREE.Mesh(new THREE.BoxGeometry(w, 0.07, 0.12), bar); bot.position.y = 0.06; g.add(bot);
  const mid = new THREE.Mesh(new THREE.BoxGeometry(w, 0.04, 0.1), bar); mid.position.y = h * 0.5; mid.visible = false; g.add(mid);
  g.userData = { panel, tex };
  return g;
}
