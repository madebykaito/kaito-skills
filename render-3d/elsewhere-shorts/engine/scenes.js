// Fern-style 3D documentary engine. One shotlist JSON in, frames out.
// Every scene is built from code (three.js): faceless mannequins, dark sets, red suspects,
// evidence boards, maps, counters, typewriter stamps and Shorts captions.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const W = 1080, H = 1920;
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
gl.setPixelRatio(1); gl.setSize(W, H, false);
gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.0;
gl.outputColorSpace = THREE.SRGBColorSpace;
gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap;
const PM = new THREE.PMREMGenerator(gl);
const ENV = PM.fromScene(new RoomEnvironment(), 0.04).texture;
const SPARK = (() => { const s = new THREE.Scene(); s.background = new THREE.Color(0x30333a); let q = 3; const r = () => (q = (q * 1664525 + 1013904223) % 4294967296) / 4294967296;
  for (let i = 0; i < 26; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(.6 + r(), .6 + r(), .1), new THREE.MeshBasicMaterial({ color: new THREE.Color().setHSL(.6 * r(), .15, .6 + r() * .4).multiplyScalar(4) }));
    const a = r() * 6.28, b = (r() - .3) * 2.2; m.position.set(Math.cos(a) * 6, b * 3, Math.sin(a) * 6); m.lookAt(0, 0, 0); s.add(m); }
  return PM.fromScene(s, 0).texture; })();

const out = document.createElement('canvas'); out.width = W; out.height = H; document.body.appendChild(out);
const g = out.getContext('2d');

// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = t => (t = clamp(t), t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
const easeOut = t => 1 - Math.pow(1 - clamp(t), 3);
const rng = s => () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;
const V = (a) => new THREE.Vector3(...a);
const vlerp = (a, b, t) => V(a).lerp(V(b), t);
function mat(color, rough = .7, metal = 0, extra = {}) { return new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra }); }
function tex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }
function glowTex(color) { return tex(256, 256, (c, w) => { const gr = c.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); gr.addColorStop(0, color); gr.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = gr; c.fillRect(0, 0, w, w); }); }
function shadowy(o) { o.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } }); return o; }
function spot(sc, color, intensity, pos, target, angle = .5, shadow = true) {
  const l = new THREE.SpotLight(color, intensity, 0, angle, .6, 1.2); l.position.set(...pos); l.target.position.set(...target);
  l.castShadow = shadow; l.shadow.mapSize.set(1024, 1024); l.shadow.bias = -0.0005; sc.add(l, l.target); return l;
}

// ---------- the faceless mannequin ----------
function mannequin(o = {}) {
  const skin = mat(o.skin ?? 0xe9e7e2, .32, 0, { envMap: ENV, envMapIntensity: .6 });
  const coat = mat(o.coat ?? 0x1b1e24, .85), pants = mat(o.pants ?? 0x141619, .9), shoe = mat(0x0a0a0a, .4);
  const cap = (r, l, m) => new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 6, 16), m);
  const root = new THREE.Group(), hips = new THREE.Group(); hips.position.y = .95; root.add(hips);
  const limb = (parent, x, y, r1, l1, r2, l2, m1, m2, endMesh) => {
    const p1 = new THREE.Group(); p1.position.set(x, y, 0); parent.add(p1);
    const a = cap(r1, l1, m1); a.position.y = -(l1 / 2 + r1 * .6); p1.add(a);
    const p2 = new THREE.Group(); p2.position.y = -(l1 + r1 * 1.1); p1.add(p2);
    const b = cap(r2, l2, m2); b.position.y = -(l2 / 2 + r2 * .5); p2.add(b);
    if (endMesh) { endMesh.position.y = -(l2 + r2 * 1.6); p2.add(endMesh); }
    return [p1, p2];
  };
  const foot = new THREE.Mesh(new THREE.BoxGeometry(.1, .07, .24), shoe); foot.geometry.translate(0, 0, .05);
  const [legL, kneeL] = limb(hips, .1, 0, .078, .34, .066, .36, pants, pants, foot);
  const [legR, kneeR] = limb(hips, -.1, 0, .078, .34, .066, .36, pants, pants, foot.clone());
  const torso = cap(.17, .3, coat); torso.scale.set(1.15, 1, .72); torso.position.y = .32; hips.add(torso);
  if (o.longCoat !== false) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.2, .26, .78, 20), coat); c.scale.z = .74; c.position.y = .14; hips.add(c); }
  const neckP = new THREE.Group(); neckP.position.y = .6; hips.add(neckP);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(.045, .05, .1, 12), skin); neck.position.y = .03; neckP.add(neck);
  const head = new THREE.Mesh(new THREE.SphereGeometry(.118, 32, 24), skin); head.scale.set(.88, 1.16, .96); head.position.y = .19; neckP.add(head);
  if (o.hat) { const h = new THREE.Mesh(new THREE.CylinderGeometry(.1, .11, .08, 20), mat(o.hatColor ?? 0x111318, .6)); h.position.y = .3; const b = new THREE.Mesh(new THREE.CylinderGeometry(.13, .13, .012, 20), h.material); b.position.set(0, .265, .03); neckP.add(h, b); }
  const hand = new THREE.Mesh(new THREE.SphereGeometry(.048, 16, 12), skin);
  const [armL, elbowL] = limb(hips, .235, .5, .056, .25, .05, .23, coat, coat, hand);
  const [armR, elbowR] = limb(hips, -.235, .5, .056, .25, .05, .23, coat, coat, hand.clone());
  armL.rotation.z = .08; armR.rotation.z = -.08;
  shadowy(root);
  const J = { root, hips, legL, legR, kneeL, kneeR, armL, armR, elbowL, elbowR, neckP, torso };
  J.walk = (ph, amp = 1) => {
    const s = Math.sin(ph);
    legL.rotation.x = -.42 * s * amp; legR.rotation.x = .42 * s * amp;
    kneeL.rotation.x = (.08 + .55 * Math.max(0, Math.sin(ph + 1.7))) * amp; kneeR.rotation.x = (.08 + .55 * Math.max(0, Math.sin(ph + 1.7 + Math.PI))) * amp;
    armL.rotation.x = .32 * s * amp; armR.rotation.x = -.32 * s * amp; elbowL.rotation.x = elbowR.rotation.x = -.22;
    hips.position.y = .95 + .022 * Math.abs(Math.cos(ph)) * amp;
  };
  J.stand = () => { J.walk(0, 0); elbowL.rotation.x = elbowR.rotation.x = -.08; };
  J.sit = () => { hips.position.y = .5; legL.rotation.x = legR.rotation.x = -Math.PI / 2; kneeL.rotation.x = kneeR.rotation.x = Math.PI / 2;
    armL.rotation.x = armR.rotation.x = -.55; elbowL.rotation.x = elbowR.rotation.x = -.9; neckP.rotation.x = .35; torso.rotation.x = .1; };
  J.stand();
  return J;
}
// silhouette version: black body, red outline, red haze behind
function suspect(o = {}) {
  const J = mannequin({ ...o, coat: 0x050505, pants: 0x050505, skin: 0x070707 });
  const red = new THREE.MeshBasicMaterial({ color: o.glow ?? 0xff1a12, side: THREE.BackSide });
  const shells = [];
  J.root.traverse(m => { if (m.isMesh) shells.push(m); });
  shells.forEach(m => { const s = new THREE.Mesh(m.geometry, red); s.scale.setScalar(1.07); m.add(s); });
  const haze = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex('rgba(255,30,20,0.55)'), blending: THREE.AdditiveBlending, depthWrite: false }));
  haze.scale.set(2.2, 3.2, 1); haze.position.set(0, 1.1, -.5); J.root.add(haze);
  return J;
}

// ---------- 2D overlays ----------
const F = { type: '"Special Elite", monospace', bold: '"Archivo Black", Impact, sans-serif' };
function paperTag(text, x, y, rot, a, size = 38) {
  if (a <= 0) return;
  g.save(); g.translate(x, y); g.rotate(rot); const s = .6 + .4 * easeOut(a); g.scale(s, s); g.globalAlpha = clamp(a * 2);
  g.font = `${size}px ${F.type}`; const w = g.measureText(text).width + size * 1.1, h = size * 1.55;
  g.fillStyle = '#e3dcae'; g.beginPath(); const r = rng(text.length * 97);
  g.moveTo(-w / 2, -h / 2); for (let i = 0; i <= 10; i++) g.lineTo(-w / 2 + w * i / 10, -h / 2 + (r() - .5) * 5);
  for (let i = 0; i <= 4; i++) g.lineTo(w / 2 + (r() - .5) * 6, -h / 2 + h * i / 4);
  for (let i = 10; i >= 0; i--) g.lineTo(-w / 2 + w * i / 10, h / 2 + (r() - .5) * 5);
  for (let i = 4; i >= 0; i--) g.lineTo(-w / 2 + (r() - .5) * 6, -h / 2 + h * i / 4);
  g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 18; g.shadowOffsetY = 6; g.fill(); g.shadowColor = 'transparent';
  g.fillStyle = '#16140f'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 0, 3);
  g.restore();
}
function typewriter(lines, x, y, lt, start = .2, size = 44) {
  g.save(); g.font = `${size}px ${F.type}`; g.textBaseline = 'alphabetic'; g.shadowColor = 'rgba(0,0,0,.9)'; g.shadowBlur = 12;
  let chars = Math.floor((lt - start) * 22);
  lines.forEach((ln, i) => { const shown = ln.slice(0, clamp(chars, 0, ln.length)); chars -= ln.length + 4;
    g.fillStyle = i === 0 ? '#f2efe6' : '#ff3b2f'; g.fillText(shown, x, y + i * size * 1.35); });
  g.restore();
}
function bigCounter(txt, sub, y, a) {
  if (a <= 0) return; g.save(); g.globalAlpha = clamp(a * 3); g.textAlign = 'center';
  const bg = g.createRadialGradient(W / 2, y - 20, 0, W / 2, y - 20, 460); bg.addColorStop(0, 'rgba(0,0,0,.75)'); bg.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = bg; g.fillRect(0, y - 300, W, 500);
  g.font = `150px ${F.bold}`; g.lineWidth = 14; g.strokeStyle = 'rgba(0,0,0,.85)'; g.strokeText(txt, W / 2, y); g.fillStyle = '#fff'; g.fillText(txt, W / 2, y);
  if (sub) { g.font = `44px ${F.type}`; g.fillStyle = '#ff3b2f'; g.fillText(sub, W / 2, y + 70); }
  g.restore();
}
function captions(shot, lt) {
  const words = shot._words; if (!words?.length) return;
  let i = -1; for (let k = 0; k < words.length; k++) if (lt >= words[k][1]) i = k;
  if (i < 0 || lt > shot._capEnd) return;
  const c0 = Math.floor(i / 3) * 3, chunk = words.slice(c0, c0 + 3);
  const age = lt - words[c0][1], s = 1 + .12 * (1 - easeOut(age / .12));
  g.save(); g.translate(W / 2, 1250); g.scale(s, s); g.font = `76px ${F.bold}`; g.textAlign = 'left'; g.textBaseline = 'middle';
  const parts = chunk.map(w => w[0].toUpperCase()); const sp = 22;
  const total = parts.reduce((a, p) => a + g.measureText(p).width, 0) + sp * (parts.length - 1);
  if (total > W - 140) { const k = (W - 140) / total; g.scale(k, k); }
  let x = -total / 2;
  parts.forEach((p, k) => { g.lineWidth = 16; g.lineJoin = 'round'; g.strokeStyle = '#000'; g.strokeText(p, x, 0);
    g.fillStyle = (c0 + k === i) ? '#ffffff' : 'rgba(255,255,255,.72)'; if (shot.redWords?.includes(p.replace(/[^A-Z0-9$,]/g, ''))) g.fillStyle = '#ff3b2f';
    g.fillText(p, x, 0); x += g.measureText(p).width + sp; });
  g.restore();
}
function project(cam, at) { const v = V(at).project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H, v.z]; }

// ---------- scenes ----------
// Mildly-Elsewhere-style daylight cutaways. Claude writes new scenes per story with the same helpers.
const SCENES = {};
const SUN = (sc) => { const s = new THREE.DirectionalLight(0xfff3dd, 3.2); s.position.set(8, 14, 6); s.castShadow = true; s.shadow.mapSize.set(2048, 2048); const c = s.shadow.camera; c.left = c.bottom = -12; c.right = c.top = 12; sc.add(s, new THREE.HemisphereLight(0xbfdcff, 0x6b5a3a, 1.1)); return s; };
function bigTitle(lines, a) { if (!lines || a <= 0) return; g.save(); g.globalAlpha = clamp(a * 3); g.textAlign = 'center'; g.font = `150px ${F.bold}`; g.lineJoin = 'round';
  lines.forEach((t, i) => { const y = 760 + i * 160; g.lineWidth = 22; g.strokeStyle = '#000'; g.strokeText(t, W / 2, y); g.fillStyle = i === lines.length - 1 ? '#ffd21f' : '#fff'; g.fillText(t, W / 2, y); }); g.restore(); }

SCENES.cutaway = (s) => {
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0x9fd3ff); sc.fog = new THREE.Fog(0x9fd3ff, 25, 70);
  const cam = new THREE.PerspectiveCamera(42, W / H, .1, 200); SUN(sc);
  const grass = mat(0x5fa83c, .95), soils = [0x6b4a2b, 0x8a6a45, 0xa98b5f, 0x7d7f84];
  const depth = s.depth ?? 6, R = s.radius ?? 2.2, size = 16;
  // ground block cut in half along x so we see the layers
  let y = 0; soils.forEach((c, i) => { const h = i === 3 ? depth + 2 - y : (depth + 2) / 4; const b = new THREE.Mesh(new THREE.BoxGeometry(size, h, size / 2), mat(c, .95)); b.position.set(0, -y - h / 2, -size / 4); b.receiveShadow = true; sc.add(b); y += h; });
  const lawn = new THREE.Mesh(new THREE.BoxGeometry(size, .12, size / 2), grass); lawn.position.set(0, .06, -size / 4); lawn.receiveShadow = true; sc.add(lawn);
  // cross-section of the hole on the cut face + the opening on the lawn
  const hole = new THREE.Mesh(new THREE.PlaneGeometry(2 * R, 1), new THREE.MeshStandardMaterial({ color: 0x2a1c10, roughness: 1 })); hole.position.z = .02; sc.add(hole);
  const water = new THREE.Mesh(new THREE.PlaneGeometry(2 * R * .96, 1), new THREE.MeshStandardMaterial({ color: 0x2f9be0, roughness: .1, emissive: 0x0b3a66, emissiveIntensity: .4 })); water.position.z = .03; sc.add(water);
  const lip = new THREE.Mesh(new THREE.CircleGeometry(R, 40, 0, Math.PI), new THREE.MeshStandardMaterial({ color: 0x2a1c10, roughness: 1 })); lip.rotation.x = -Math.PI / 2; lip.position.y = .125; sc.add(lip);
  const lipW = new THREE.Mesh(new THREE.CircleGeometry(R * .96, 40, 0, Math.PI), new THREE.MeshStandardMaterial({ color: 0x3aa7ea, roughness: .05, envMap: ENV })); lipW.rotation.x = -Math.PI / 2; lipW.position.y = .13; sc.add(lipW);
  if (s.house !== false) { const house = new THREE.Group(); const body = new THREE.Mesh(new THREE.BoxGeometry(5, 3, 4), mat(0xf2efe8, .8)); body.position.y = 1.5; const roof = new THREE.Mesh(new THREE.ConeGeometry(3.9, 1.8, 4), mat(0x5b5f66, .7)); roof.rotation.y = Math.PI / 4; roof.position.y = 3.9; house.add(body, roof); house.position.set(-5.2, 0, -4.5); sc.add(shadowy(house)); }
  const man = mannequin({ coat: 0x3c6fb4, pants: 0x2b2f38, longCoat: false, skin: 0xe8c3a0 }); man.root.position.set(R + 1.2, .12, -.6); man.root.rotation.y = -Math.PI / 2; sc.add(man.root);
  return { sc, cam, update(lt, p) {
    const dig = ease(clamp(p / (s.fill ? .55 : .9))), d = Math.max(.05, dig * depth);
    hole.scale.y = d; hole.position.y = -d / 2 + .12;
    const wl = s.fill ? ease(clamp((p - .55) / .4)) * d : 0; water.visible = wl > .02; water.scale.y = Math.max(.01, wl); water.position.y = -d + .12 + wl / 2; lipW.visible = wl > d * .97;
    const a = lerp(.5, 1.1, ease(p)); cam.position.set(Math.sin(a - .8) * 6, lerp(5, 2.5, p), 16); cam.lookAt(0, -2.2, -1);
    man.walk(lt * 4, .3);
  }, overlay(lt, p) { bigTitle(s.title, (1 - p * 4) + .0001); } };
};
// ---------- timeline ----------
let SHOTS = [], cur = { i: -1 };
function prep(list) {
  SHOTS = list.shots; let t = 0;
  SHOTS.forEach(sh => { sh._start = t; t += sh.dur;
    const words = (sh.vo || '').split(/\s+/).filter(Boolean);
    if (sh.words) sh._words = sh.words; else { const a = sh.voStart ?? .15, b = sh.dur - (sh.voEndPad ?? .25); sh._words = words.map((w, k) => [w, a + (b - a) * k / Math.max(1, words.length)]); }
    sh._capEnd = sh.dur - .05; });
  return t;
}
function build(i) {
  if (cur.i === i) return cur;
  if (cur.s) cur.s.sc.traverse(o => { o.geometry?.dispose?.(); });
  const sh = SHOTS[i]; const s = SCENES[sh.scene](sh); cur = { i, s, sh }; return cur;
}
function drawShot(i, lt) {
  const { s, sh } = build(i); const p = clamp(lt / sh.dur);
  s.update(lt, p); gl.render(s.sc, s.cam);
  g.globalAlpha = 1; g.drawImage(gl.domElement, 0, 0);
  s.overlay?.call(s, lt, p);
  (sh.tags || []).forEach(tg => { const [x, y, z] = project(s.cam, tg.at); if (z < 1) paperTag(tg.text, x + (tg.dx || 0), y + (tg.dy || 0), tg.rot ?? -.03, (lt - tg.t) * 4, tg.size); });
  if (sh.counter && typeof sh.counter === 'object') { const c = sh.counter; const v = Math.round(lerp(c.from, c.to, easeOut(clamp(p / (c.by || .6))))); bigCounter((c.prefix || '') + v.toLocaleString('en-US') + (c.suffix || ''), c.label, c.y || 470, p * 6); }
  if (!window.NOCAP) captions(sh, lt);
  const fin = sh.fadeIn ? clamp(lt / sh.fadeIn) : 1, fout = sh.fadeOut ? clamp((sh.dur - lt) / sh.fadeOut) : 1, a = 1 - Math.min(fin, fout);
  if (a > 0) { g.fillStyle = `rgba(0,0,0,${a})`; g.fillRect(0, 0, W, H); }
}
window.FERN = {
  async load(list) { await Promise.all([new FontFace('Special Elite', 'url(fonts/special-elite.woff2)').load(), new FontFace('Archivo Black', 'url(fonts/archivo-black.woff2)').load()]).then(fs => fs.forEach(f => document.fonts.add(f))); return prep(list); },
  frame(i, lt, q = .92) { drawShot(i, lt); return out.toDataURL('image/jpeg', q); },
  scenes: Object.keys(SCENES),
};
window.FERN_READY = true;
