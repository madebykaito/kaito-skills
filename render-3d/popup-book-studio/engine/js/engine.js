// engine.js : table, side-bound book, spreads, camera, depth of field. window.setT(t) draws the exact frame for time t.
// The book is bound at the side. Leaves 0..N lie on the "start" side and turn over to the "end" side about the spine
// (leaf 0 = front cover, 1..N-1 = pages, N = back cover; N = the number of spreads in book.json). book.json "turn" sets the direction:
// "right-to-left" = spine on the left when shut, pages go from right to left (a book in English); "left-to-right" mirrors all of it.
// book.json "wing" sets how the scenes stand up (see vfold below): they open sideways with the page, like a real side-bound pop-up book.
// You should not need to edit this file for a new book: the book is book.json plus the art files in ../../art/.
import * as THREE from 'three';
import { Paper, grain, hashStr } from './paper.js';
import { ART } from './artkit.js';
import { drawGround, halfCanvas, drawTag, tagSize, drawCover, drawBackCover, coverCols, drawWood, drawEdges, drawPlaneTex, drawProps, solid, softRect } from './pages.js';

THREE.ColorManagement.enabled = false;
const Q = new URLSearchParams(location.search);
const RENDER = Q.get('render') === '1';
const FMT = Q.get('fmt') === '7x8' ? '7x8' : '9x16';
const SCALE = parseFloat(Q.get('s') || '1'), SS = parseFloat(Q.get('ss') || '1.5'), MSAA = parseInt(Q.get('msaa') || '4');
const OUT = FMT === '7x8' ? [1008, 1152] : [1080, 1920];
const W = Math.round(OUT[0] * SCALE), H = Math.round(OUT[1] * SCALE);

// ---------- timeline ----------
// Each spread gets P = 4.8 s; the film is 0.05 + 4.8 x spreads + 2.35 s long (5 spreads = 26.4 s, 6 = 31.2 s, 7 = 36.0 s, 8 = 40.8 s).
let N = 7, T_END = 0, TOTAL = 0;      // set in boot() from book.json
const T_OPEN = 0.05, P = 4.8, TURN0 = 0.55, TURN = 1.0, CLOSE = 1.3;
const T = k => T_OPEN + k * P;
const dur = j => (j === 0 ? TURN0 : j === N ? CLOSE : TURN);
// a layer that spans the fold can only stand up once its two pages lie flat, so the rise starts as the page comes down
const RISE_T = 0.34, rise0 = s => dur(s) - 0.12, riseD = s => (s === 0 ? 0.045 : 0.065);
// ---------- book ----------
// Both pages of an open spread lie on one level, Y0, at every spread, so a layer that spans the fold is one unbroken sheet.
// (A real book sits a little higher on its thicker side; here the pages are thin card and the difference is taken up inside the covers.)
const PW = 18, PD = 32, thC = 0.4, thL = 0.04, OVH = 0.3, SINK = 0.2;
let Y0 = thC + 6 * thL, TOPH = Y0 + thC, TOPH_END = 2 * Y0;   // set in boot(): the pages lie on a board plus one thin leaf per spread
let DIR = 1; // +1: leaves start on the right (+x) and turn to the left
const axisY = j => (j === 0 || j === N ? Y0 : Y0 - thL / 2), faceOff = j => Y0 - axisY(j);  // a leaf turns about the line where its page face meets the fold
const baseY = s => Y0;
// room for a page that turns: the side it will land on sinks a little, the page it uncovers lies a little lower until it is free
const sinkEnd = (j, th) => (j >= 1 && j < N ? -SINK * sstep(0.02 * Math.PI, 0.45 * Math.PI, th) : 0);
const sinkStart = (j, th) => (j >= 1 && j < N ? -SINK * (1 - sstep(0.55 * Math.PI, 0.98 * Math.PI, th)) : 0);
const TAG = FMT === '7x8' ? { small: true, prop: 46 } : { small: false, prop: 50 };
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const easeLeaf = u => 0.5 - 0.5 * Math.cos(Math.PI * clamp(u));
const spring = u => (u <= 0 ? 0 : 1 - Math.exp(-2.53 * u) * (Math.cos(Math.PI * u) + 0.805 * Math.sin(Math.PI * u)));
const leafTheta = (j, t) => Math.PI * easeLeaf((t - T(j)) / dur(j));

// ---------- how a scene stands up ----------
// Every layer is a folded card glued across the spine, as in a real side-bound pop-up book, and it opens WITH the page.
// While the two pages of a spread are at an angle, each half of a layer keeps its bottom edge on its own page and the fold between
// the two halves stays in the plane halfway between the pages. So as the cover or a page comes over, the card rises out of the spine
// and its two halves swing open sideways like wings; it is standing, flat, exactly when the page lands. Closing is the same backwards.
// book.json "wing" = the wings' largest angle off flat, in degrees:
//   38  the tested default: the scene opens along the whole turn
//   64  the "double doors" look: it arrives folded almost shut and opens late
//   0   the first engine's motion: layers lie flat on the pages until the page is down, then tilt up from the page, back layers first
let POP = 'vfold', WING = 38 * Math.PI / 180, WA = 1.2, WC = 1;   // set in boot() by setWing()
const WB = 0.5;                                                   // the wings close with the square root of what is left of the turn: they stop dead as the page lands
function setWing(deg) {
  POP = deg > 0 ? 'vfold' : 'flat'; if (POP === 'flat') return;
  WING = Math.min(deg, 70) * Math.PI / 180; WA = lerp(1.2, 0.9, clamp((deg - 38) / 26));   // wider wings also reach their widest earlier in the turn
  WC = 1 / (Math.pow(WA / (WA + WB), WA) * Math.pow(WB / (WA + WB), WB));
}
// phi = the angle between the spread's two pages, 0 (shut) to PI (flat). Returns [wing, lean]:
// wing = how far each half is swung back from flat (0 when shut, so the folded card fits between the pages, and 0 when open);
// lean = how far the fold line leans toward the reader from upright. The two are tied: tan(lean) = cos(phi / 2) / tan(wing),
// which is what keeps both bottom edges on their pages and every card inside the wedge between the pages (so nothing can show through a page).
function vfold(phi) {
  const u = clamp(phi / Math.PI); if (u >= 1) return [0, 0];
  const wing = WING * WC * Math.pow(u, WA) * Math.pow(1 - u, WB);
  return [wing, Math.atan2(Math.cos(wing) * Math.cos(phi / 2), Math.sin(wing))];
}
const rockOf = j => Math.PI * Math.PI / (4 * WING * WC) / dur(j) / 14;   // the small rock back after landing starts at the speed the fold arrives with
const side = (a, b, sgn) => (sgn > 0 ? [a, b] : [-b, -a]);

// ---------- camera plan (each format has its own framing) ----------
const CAM = {
  '9x16': { start: [[9.15, 92, 48], [9.15, 1, 15.8], 30], mid: [[-1.8, 40, 87], [0.3, 9.4, 9], 30.2], high: [[0, 94, 90], [0, 1, 16.5], 30], lowA: [[-2.4, 25.6, 80.5], [0.42, 9.0, 8], 30.4], lowB: [[2.0, 24.6, 78.5], [-0.34, 8.9, 8], 30.4], end: [[-9.15, 92, 48], [-9.15, 1, 15.8], 30] },
  '7x8': { start: [[9.15, 80, 44], [9.15, 1, 15.8], 26], mid: [[-1.8, 30, 96], [0.25, 9.6, 9], 21], high: [[0, 74, 92], [0, 1.5, 16], 22], lowA: [[-2.4, 18.2, 90], [0.35, 9.8, 8], 20], lowB: [[2.0, 17.6, 88], [-0.29, 9.7, 8], 20], end: [[-9.15, 80, 44], [-9.15, 1, 15.8], 26] },
}[FMT];
function camKeys() {
  const K = [], key = (t, pose, o = {}) => { const sg = o.sg ?? 1, dy = o.dy ?? 0, up = o.up ?? 0; K.push({ t, v: [pose[0][0] * sg + (o.side ?? 0), pose[0][1] + dy + up, pose[0][2] + up * 0.5, pose[1][0] * sg, pose[1][1] + dy, pose[1][2], pose[2], o.fz ?? -40] }); };
  key(0, CAM.start, { sg: DIR }); key(0.95, CAM.mid, { fz: -6, dy: baseY(0) - 1.85 });
  for (let s = 0; s < N; s++) {
    const sg = s % 2 ? -1 : 1, dy = baseY(s) - 1.85; // the low poses were framed for a page 1.85 cm above the table
    key(T(s) + 2.05, CAM.lowA, { sg, dy, fz: 4.6 }); key(T(s) + 3.95, CAM.lowB, { sg, dy, fz: 4.6 });
    // pulled back over the whole open book before the page lifts, and a little to the side so the page is seen standing as it turns
    if (s < N - 1) { key(T(s + 1) - 0.05, CAM.high, { fz: -34, side: 7 * DIR }); key(T(s + 1) + 0.6, CAM.high, { fz: -34, side: 16 * DIR }); }
  }
  key(T_END - 0.05, CAM.high, { fz: -34, side: 5 * DIR }); key(T_END + 0.65, CAM.high, { fz: -34, side: -3 * DIR }); key(T_END + 1.75, CAM.end, { sg: DIR, up: 8 }); key(TOTAL, CAM.end, { sg: DIR });
  return K;
}
// monotone cubic through keys: no overshoot, continuous speed
function evalKeys(K, t) {
  const n = K.length; if (t <= K[0].t) return K[0].v.slice(); if (t >= K[n - 1].t) return K[n - 1].v.slice();
  let i = 0; while (i < n - 2 && t >= K[i + 1].t) i++;
  const k1 = K[i], k2 = K[i + 1], k0 = K[Math.max(i - 1, 0)], k3 = K[Math.min(i + 2, n - 1)], dt = k2.t - k1.t, u = (t - k1.t) / dt, u2 = u * u, u3 = u2 * u;
  const h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2;
  return k1.v.map((_, c) => {
    const d1 = (k2.v[c] - k1.v[c]) / dt, d0 = i > 0 ? (k1.v[c] - k0.v[c]) / (k1.t - k0.t) : d1, d2 = i < n - 2 ? (k3.v[c] - k2.v[c]) / (k3.t - k2.t) : d1;
    const m1 = d0 * d1 <= 0 ? 0 : 2 * d0 * d1 / (d0 + d1), m2 = d1 * d2 <= 0 ? 0 : 2 * d1 * d2 / (d1 + d2);
    return h00 * k1.v[c] + h10 * dt * m1 + h01 * k2.v[c] + h11 * dt * m2;
  });
}
function catmull(K, t) {
  const n = K.length; if (t <= K[0].t) return K[0].v.slice(); if (t >= K[n - 1].t) return K[n - 1].v.slice();
  let i = 0; while (i < n - 2 && t >= K[i + 1].t) i++;
  const k1 = K[i], k2 = K[i + 1], k0 = K[Math.max(i - 1, 0)], k3 = K[Math.min(i + 2, n - 1)], dt = k2.t - k1.t, u = (t - k1.t) / dt, u2 = u * u, u3 = u2 * u;
  const h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2;
  return k1.v.map((_, c) => { const m1 = (k2.v[c] - k0.v[c]) / (k2.t - k0.t), m2 = (k3.v[c] - k1.v[c]) / (k3.t - k1.t); return h00 * k1.v[c] + h10 * dt * m1 + h01 * k2.v[c] + h11 * dt * m2; });
}

// ---------- paper material ----------
const VS = `varying vec2 vUv; varying vec3 vN; varying vec3 vW;
void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.0); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`;
// Both sides of a sheet are the same solid coloured paper: a layer lying flat shows its full picture, never a pale ghost of it.
const FS = `precision highp float;
uniform sampler2D map; uniform sampler2D grainT; uniform vec2 rep; uniform vec2 uvRep; uniform float aTest; uniform float bump; uniform vec3 L; uniform vec3 L2; uniform float dim; uniform float a2c;
varying vec2 vUv; varying vec3 vN; varying vec3 vW;
void main(){
  vec4 c=texture2D(map,vUv*uvRep);
  float cov=1.0;
  if(aTest>0.0){
    if(a2c>0.5){ cov=clamp((c.a-aTest)/max(fwidth(c.a),0.0001)+0.5,0.0,1.0); if(cov<0.01) discard; } // coverage for the multisample mask: a soft, stable cut edge
    else if(c.a<aTest) discard;
    c.rgb/=max(c.a,0.02);
  }
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N;
  vec2 g=vUv*rep; float h=texture2D(grainT,g).r; float hx=texture2D(grainT,g+vec2(0.0045,0.0)).r; float hy=texture2D(grainT,g+vec2(0.0,0.0045)).r;
  vec3 dpx=dFdx(vW), dpy=dFdy(vW); vec2 dux=dFdx(g), duy=dFdy(g);
  vec3 Tn=dpx*duy.t-dpy*dux.t; vec3 Bn=-dpx*duy.s+dpy*dux.s; float tl=length(Tn), bl=length(Bn);
  vec3 n=N; if(tl>1e-9 && bl>1e-9) n=normalize(N+bump*((h-hx)*Tn/tl+(h-hy)*Bn/bl));
  float d=max(dot(n,L),0.0), f=max(dot(n,L2),0.0), bk=max(dot(n,-L),0.0); // bk: light bounced off the table onto faces that look away from the key
  vec3 col=c.rgb*(vec3(0.50,0.51,0.54)+vec3(1.0,0.94,0.84)*0.84*d+vec3(0.85,0.9,1.0)*0.12*f+vec3(1.0,0.9,0.78)*0.42*bk)*dim;
  gl_FragColor=vec4(col,cov);
}`;
const U_L = new THREE.Vector3(-0.5, 0.78, 0.6).normalize(), U_L2 = new THREE.Vector3(0.7, 0.25, 0.65).normalize();
let grainTex;
function canvasTex(canvas, o = {}) {
  const t = new THREE.CanvasTexture(canvas); t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
  if (o.premul) t.premultiplyAlpha = true; if (o.repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; } return t;
}
function paperMat(tex, o = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, grainT: { value: grainTex }, rep: { value: new THREE.Vector2(o.rx ?? 1, o.ry ?? 1) }, uvRep: { value: new THREE.Vector2(o.ux ?? 1, o.uy ?? 1) }, aTest: { value: o.aTest ?? 0.5 }, bump: { value: o.bump ?? 1.0 }, L: { value: U_L }, L2: { value: U_L2 }, dim: { value: o.dim ?? 0.97 }, a2c: { value: MSAA > 0 && (o.aTest ?? 0.5) > 0 ? 1 : 0 } },
    vertexShader: VS, fragmentShader: FS, side: o.side ?? THREE.DoubleSide, alphaToCoverage: MSAA > 0 && (o.aTest ?? 0.5) > 0,
  });
}
function planeGeo(w, h, pivot) { const g = new THREE.PlaneGeometry(w, h); if (pivot === 'bottom') g.translate(0, h / 2, 0); else if (pivot === 'left') g.translate(w / 2, 0, 0); return g; }
function rectGeo(xa, xb, ya, yb, ua, ub) { // upright piece of a sheet, facing +z
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([xa, ya, 0, xb, ya, 0, xb, yb, 0, xa, ya, 0, xb, yb, 0, xa, yb, 0], 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute([ua, 0, ub, 0, ub, 1, ua, 0, ub, 1, ua, 1], 2));
  g.computeVertexNormals(); return g;
}
function faceGeo(xa, xb, za, zb, flipU) { // flat piece facing up; the top of the picture is at the far edge; flipU for a face that is seen after the leaf has turned over
  const g = new THREE.BufferGeometry(), u0 = flipU ? 1 : 0, u1 = 1 - u0;
  g.setAttribute('position', new THREE.Float32BufferAttribute([xa, 0, zb, xb, 0, zb, xb, 0, za, xa, 0, zb, xb, 0, za, xa, 0, za], 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute([u0, 0, u1, 0, u1, 1, u0, 0, u1, 1, u0, 1], 2));
  g.computeVertexNormals(); return g;
}
function shadowTex(src, w, h, m, pxcm = 16, blur = 0.15) {
  const c = document.createElement('canvas'); c.width = Math.max(4, Math.round((w + 2 * m) * pxcm)); c.height = Math.max(4, Math.round((h + 2 * m) * pxcm));
  const x = c.getContext('2d'); x.filter = `blur(${blur * pxcm}px)`; x.drawImage(src, m * pxcm, m * pxcm, w * pxcm, h * pxcm); x.filter = 'none'; x.globalCompositeOperation = 'source-in'; x.fillStyle = '#1c0f08'; x.fillRect(0, 0, c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; return t;
}
function softCopy(canvas, w, h, o) { // the soft dark copy that sits just behind and below a paper piece
  const m = 0.6, st = shadowTex(canvas, w, h, m), sg = planeGeo(w + 2 * m, h + 2 * m, 'center');
  const sm = new THREE.MeshBasicMaterial({ map: st, transparent: true, opacity: o.shOp ?? 0.4, depthWrite: false, side: THREE.DoubleSide });
  const sh = new THREE.Mesh(sg, sm); sh.position.set(o.shX ?? 0.22, o.shY ?? -0.26, o.shZ ?? -0.32); sh.renderOrder = 2;
  return { sh, sg, st, sm };
}
function sheet(canvas, w, h, pivot, o = {}) { // one paper piece
  const tex = canvasTex(canvas, { premul: true }), g = new THREE.Group();
  const mesh = new THREE.Mesh(planeGeo(w, h, pivot), paperMat(tex, { rx: w / 5.6, ry: h / 5.6, ...o })); g.add(mesh);
  const c = softCopy(canvas, w, h, o); if (pivot === 'bottom') c.sg.translate(0, h / 2, 0); else if (pivot === 'left') c.sg.translate(w / 2, 0, 0); g.add(c.sh);
  return { g, mesh, sh: c.sh, shOp: o.shOp ?? 0.4, dispose() { tex.dispose(); c.st.dispose(); mesh.geometry.dispose(); mesh.material.dispose(); c.sg.dispose(); c.sm.dispose(); } };
}
function splitSheet(canvas, w, h, x0, o = {}) { // a paper layer that spans the centre fold: creased there, one half on each page
  const tex = canvasTex(canvas, { premul: true }), mat = paperMat(tex, { rx: w / 5.6, ry: h / 5.6, ...o });
  const xg = clamp(-x0, -w / 2, w / 2), ug = (xg + w / 2) / w, gN = new THREE.Group(), gP = new THREE.Group(), geos = [];
  if (ug > 0.002) { const g = rectGeo(-w / 2, xg, 0, h, 0, ug); geos.push(g); gN.add(new THREE.Mesh(g, mat)); }
  if (ug < 0.998) { const g = rectGeo(xg, w / 2, 0, h, ug, 1); geos.push(g); gP.add(new THREE.Mesh(g, mat)); }
  const c = softCopy(canvas, w, h, o); c.sg.translate(0, h / 2, 0); (ug < 0.998 ? gP : gN).add(c.sh); // only seen while the layer stands, when both pages are flat
  return { gN, gP, sh: c.sh, shOp: o.shOp ?? 0.4, dispose() { tex.dispose(); c.st.dispose(); geos.forEach(g => g.dispose()); mat.dispose(); c.sg.dispose(); c.sm.dispose(); } };
}

// ---------- scene ----------
let renderer, scene, camera, BOOK, rtA, rtB, quadScene, quadCam, blurMat, finalMat, quad;
const book = {}, spreads = new Map(), pages = { start: [], end: [] };
let plane, planeK, camK;

function setBoxR(m, xa, xb, y0, y1, za, zb) { if (y1 - y0 <= 0.0005) { m.visible = false; return; } m.visible = true; m.scale.set(xb - xa, y1 - y0, zb - za); m.position.set((xa + xb) / 2, (y0 + y1) / 2, (za + zb) / 2); }

function buildStatic() {
  // table
  const wood = canvasTex(drawWood(), { repeat: true }), tw = 640;
  const table = new THREE.Mesh(new THREE.PlaneGeometry(tw, tw), paperMat(wood, { aTest: 0, ux: tw / 80, uy: tw / 80, rx: tw / 9.14, ry: tw / 9.14, bump: 1.0, dim: 0.9, side: THREE.FrontSide }));
  table.rotation.x = -Math.PI / 2; table.position.set(0, 0, 40); scene.add(table);
  const wallT = canvasTex(solid('#C9B08C'));
  const back = new THREE.Mesh(new THREE.PlaneGeometry(1200, 500), paperMat(wallT, { aTest: 0, rx: 60, ry: 25, dim: 0.86, side: THREE.FrontSide })); back.position.set(0, 240, -270); scene.add(back);
  const props = sheet(drawProps(), 36, 13, 'center', { shX: 0.12, shY: -0.14, shZ: -0.035, shOp: 0.4 }); props.g.rotation.x = -Math.PI / 2; props.g.position.set(0.5, 0.07, 42.6); scene.add(props.g);
  // soft shadows of the two halves of the book on the table
  const sT = new THREE.CanvasTexture(softRect(256, 256, 48, 1)); sT.colorSpace = THREE.NoColorSpace;
  const mk = sgn => { const m = new THREE.Mesh(new THREE.PlaneGeometry((PW + OVH) * 1.6 + 3, (PD + 2 * OVH) * 1.6 + 3), new THREE.MeshBasicMaterial({ map: sT, transparent: true, opacity: 0.5, depthWrite: false })); m.rotation.x = -Math.PI / 2; m.renderOrder = 1; m.position.set(sgn * (PW + OVH) / 2 + 0.9, 0.02 + (sgn > 0 ? 0 : 0.004), PD / 2 + 0.9); scene.add(m); return m; };
  book.shS = mk(DIR); book.shE = mk(-DIR);
  // the two halves of the book and the leaf in the air
  const boardT = canvasTex(solid(coverCols(BOOK).board)), edgeT = canvasTex(drawEdges(), { repeat: true }), unit = new THREE.BoxGeometry(1, 1, 1);
  const boardM = () => paperMat(boardT, { aTest: 0, rx: 3, ry: 0.3, side: THREE.FrontSide }), pagesM = () => paperMat(edgeT, { aTest: 0, rx: 3, ry: 0.3, bump: 0.6, side: THREE.FrontSide });
  const box = mat => new THREE.Mesh(unit, mat);
  const face = (r, za, zb, flip, tex) => new THREE.Mesh(faceGeo(r[0], r[1], za, zb, flip), paperMat(tex ?? null, { aTest: 0, rx: (r[1] - r[0]) / 9.14, ry: (zb - za) / 9.14 }));
  const sp = side(0, PW, DIR), sc = side(0, PW + OVH, DIR), ep = side(0, PW, -DIR), ec = side(0, PW + OVH, -DIR);
  book.coverTex = canvasTex(drawCover(BOOK, DIR)); book.backTex = canvasTex(drawBackCover(BOOK, DIR));
  for (let s = 0; s < N; s++) { const g = drawGround(BOOK.spreads[s], s, tagSize(BOOK.spreads[s], TAG.small).w + 0.4), l = canvasTex(halfCanvas(g, false)), r = canvasTex(halfCanvas(g, true)); pages.start.push(DIR > 0 ? r : l); pages.end.push(DIR > 0 ? l : r); }
  const b = book;
  b.sG = new THREE.Group(); b.sBoard = box(boardM()); b.sPages = box(pagesM()); b.sCover = box(boardM()); b.sPageTop = face(sp, 0, PD, false); b.sCoverTop = face(sc, -OVH, PD + OVH, false, b.coverTex);
  b.sG.add(b.sBoard, b.sPages, b.sCover, b.sPageTop, b.sCoverTop); scene.add(b.sG);
  b.eG = new THREE.Group(); b.eBoard = box(boardM()); b.ePages = box(pagesM()); b.eCover = box(boardM()); b.ePageTop = face(ep, 0, PD, false); b.eCoverTop = face(ec, -OVH, PD + OVH, false, b.backTex);
  b.eG.add(b.eBoard, b.ePages, b.eCover, b.ePageTop, b.eCoverTop); scene.add(b.eG);
  b.leaf = new THREE.Group(); b.lBoard = box(boardM()); b.lPages = box(pagesM());
  b.lTopPage = face(sp, 0, PD, false); b.lTopCover = face(sc, -OVH, PD + OVH, false, b.coverTex); b.lBotPage = face(sp, 0, PD, true); b.lBotCover = face(sc, -OVH, PD + OVH, true, b.backTex);
  b.leaf.add(b.lBoard, b.lPages, b.lTopPage, b.lTopCover, b.lBotPage, b.lBotCover); scene.add(b.leaf);
  b.spine = box(boardM()); scene.add(b.spine);   // the cloth spine, seen while the book is shut
  b.sp = sp; b.sc = sc; b.ep = ep; b.ec = ec;
  // the traveller: a folded paper plane
  const P0 = [0, 0, 2.3], Tc = [0, 0, -2.0], Lw = [-1.75, 0.62, -2.0], Rw = [1.75, 0.62, -2.0], Kb = [0, -0.78, -1.9];
  const pos = [P0, Lw, Tc, P0, Tc, Rw, P0, Tc, Kb].flat(), uv = [0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0.1, 1, 0.1, 0, 0.5, 0];
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); pg.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); pg.computeVertexNormals();
  plane = new THREE.Mesh(pg, paperMat(canvasTex(drawPlaneTex()), { aTest: 0, rx: 0.4, ry: 0.5, bump: 1.2, dim: 1.0 })); plane.matrixAutoUpdate = false; scene.add(plane);
}

function updateBook(t) {
  let c = 0, f = 0; for (let j = 0; j <= N; j++) { if (t >= T(j)) c++; if (t >= T(j) + dur(j)) f++; } // leaves that have left the start side / landed on the end side
  const b = book, { sp, sc, ep, ec } = b;
  const j = c > f ? c - 1 : -1, th = j >= 0 ? leafTheta(j, t) : 0, offS = j >= 0 ? sinkStart(j, th) : 0, offE = j >= 0 ? sinkEnd(j, th) : 0;
  // start side: the back board, the pages not yet turned (their edges show as a cream band), and the front cover on top while the book is shut
  const sOn = c <= N; b.sG.visible = sOn;
  if (sOn) {
    const top = Y0 + offS, cream = thL * (N - Math.max(c, 1));
    setBoxR(b.sBoard, sc[0], sc[1], 0, top - cream, -OVH, PD + OVH); setBoxR(b.sPages, sp[0], sp[1], top - cream, top, 0, PD);
    if (c === 0) { setBoxR(b.sCover, sc[0], sc[1], Y0, TOPH, -OVH, PD + OVH); b.sCoverTop.visible = true; b.sCoverTop.position.y = TOPH + 0.002; b.sPageTop.visible = false; }
    else { b.sCover.visible = false; b.sCoverTop.visible = false; b.sPageTop.visible = true; b.sPageTop.position.y = top + 0.002; b.sPageTop.material.uniforms.map.value = pages.start[c - 1]; }
  }
  // end side: the front board, the pages already turned, and the back cover on top once the book is shut again
  const eOn = f >= 1; b.eG.visible = eOn;
  if (eOn) {
    const top = Y0 + offE, cream = thL * (Math.min(f, N) - 1);
    setBoxR(b.eBoard, ec[0], ec[1], 0, top - cream, -OVH, PD + OVH); setBoxR(b.ePages, ep[0], ep[1], top - cream, top, 0, PD);
    if (f > N) { setBoxR(b.eCover, ec[0], ec[1], Y0, TOPH_END, -OVH, PD + OVH); b.eCoverTop.visible = true; b.eCoverTop.position.y = TOPH_END + 0.002; b.ePageTop.visible = false; }
    else { b.eCover.visible = false; b.eCoverTop.visible = false; b.ePageTop.visible = true; b.ePageTop.position.y = top + 0.002; b.ePageTop.material.uniforms.map.value = pages.end[f - 1]; }
  }
  // the leaf in the air: its front face is the start-side page of the spread that closes, its back the end-side page of the one that opens.
  // Leaf 0 is the front cover board; leaf N is the whole back half of the book, which lands as the top of the shut book.
  if (j >= 0) {
    b.leaf.visible = true; b.leaf.position.set(0, axisY(j), 0); b.leaf.rotation.z = DIR * th;
    const cover = j === 0 || j === N, y1 = j === 0 ? thC : j === N ? 0 : thL / 2, y0 = j === 0 ? 0 : j === N ? -Y0 : -thL / 2;   // heights from the leaf's own axis
    b.lBoard.visible = cover; b.lPages.visible = !cover;
    if (cover) setBoxR(b.lBoard, sc[0], sc[1], y0, y1, -OVH, PD + OVH); else setBoxR(b.lPages, sp[0], sp[1], y0, y1, 0, PD);
    b.lTopCover.visible = j === 0; b.lTopPage.visible = j !== 0; b.lBotCover.visible = j === N; b.lBotPage.visible = j !== N;
    b.lTopCover.position.y = b.lTopPage.position.y = y1 + 0.004; b.lBotCover.position.y = b.lBotPage.position.y = y0 - 0.004;
    if (j !== 0) b.lTopPage.material.uniforms.map.value = pages.start[j - 1];
    if (j !== N) b.lBotPage.material.uniforms.map.value = pages.end[j];
  } else b.leaf.visible = false;
  if (c === 0 || f > N) { const r = side(-0.14, 0.02, c === 0 ? DIR : -DIR); setBoxR(b.spine, r[0], r[1], 0, c === 0 ? TOPH : TOPH_END, -OVH, PD + OVH); } else b.spine.visible = false;
  b.shS.material.opacity = sOn ? 0.5 : (j === N ? 0.5 * (1 - sstep(0, 0.5, th / Math.PI)) : 0);
  b.shE.material.opacity = eOn ? 0.5 : (j === 0 ? 0.5 * sstep(0.5, 1, th / Math.PI) : 0);
}

function buildSpread(s) {
  const spec = BOOK.spreads[s], C = spec.colors, parts = [], n = spec.layers.length;
  const frame = j => { const g = new THREE.Group(); g.position.set(0, axisY(j), 0); scene.add(g); return g; };
  const fE = frame(s), fS = frame(s + 1);                            // the end-side page (back of leaf s) and the start-side page (front of leaf s + 1)
  const fN = DIR > 0 ? fE : fS, fP = DIR > 0 ? fS : fE;              // which page carries the half at x < 0 and the half at x > 0
  const lvN = faceOff(DIR > 0 ? s : s + 1), lvP = faceOff(DIR > 0 ? s + 1 : s);   // height of the page face above its leaf's axis
  const layers = spec.layers.map((L, i) => {
    const w = L.w ?? 25.4, h = L.h, x0 = (L.x ?? 12.7) - 12.7, p = new Paper(w, h, hashStr(`${s}:${L.art}`));
    ART[L.art](p, C, L); const sh = splitSheet(p.finish(L.fin || {}), w, h, x0); parts.push(sh); fN.add(sh.gN); fP.add(sh.gP);
    const mechs = (L.mechs || []).map((M, k) => {
      const mp = new Paper(M.w, M.h, hashStr(`${s}:${L.art}:${M.art}:${k}`)); ART[M.art](mp, C, M);
      const pivot = M.pivot ?? (M.type === 'spin' || M.type === 'flap' ? 'center' : M.type === 'flutter' ? 'left' : 'bottom');
      const ms = sheet(mp.finish({ ao: 0 }), M.w, M.h, pivot, { shX: 0.2, shY: -0.24, shZ: -0.18, shOp: 0.3 }); parts.push(ms);
      const mx = M.x - (L.stage ? 12.7 : w / 2); ms.g.position.set(mx, M.y, M.dz ?? 0.4); if (M.rotz) ms.g.rotation.z = M.rotz;
      const onP = !(x0 + mx < 0 && sh.gN.children.length); (onP ? sh.gP : sh.gN).add(ms.g);  // a moving part rides with the half its middle is on
      return { g: ms.g, M, x0: mx, y0: M.y, sh: ms.sh, mesh: ms.mesh, shOp: ms.shOp, onP, lo: pivot === 'left' ? 0 : -M.w / 2, hi: pivot === 'left' ? M.w : M.w / 2 };
    });
    const gap = i ? L.z - spec.layers[i - 1].z : 9;
    return { gN: sh.gN, gP: sh.gP, sh: sh.sh, shOp: sh.shOp, mechs, z0: L.z, zFlat: Math.min(L.z, PD - 0.6 - h), x0, h, yFlat: 0.006 * (n - i), ov: clamp(((gap - 0.5) / h) / 0.125) };
  });
  const ts = tagSize(spec, TAG.small), tg = splitSheet(drawTag(spec, s, TAG.small), ts.w, ts.h, 0, { shOp: 0.3, shX: 0.16, shY: -0.2, shZ: -0.2 }); parts.push(tg); fN.add(tg.gN); fP.add(tg.gP);
  return { s, fE, fS, lvN, lvP, layers, tag: tg, tagH: ts.h, n, dispose() { scene.remove(fE); scene.remove(fS); parts.forEach(q => q.dispose()); } };
}

function updateSpread(S, t) {
  const s = S.s, tr = T(s), tc = T(s + 1), rad = Math.PI / 180, n = S.n;
  const thE = leafTheta(s, t), thS = leafTheta(s + 1, t);
  S.fE.rotation.z = DIR * (thE - Math.PI); S.fS.rotation.z = DIR * thS;      // each half lies on its own page while a leaf is in the air
  S.fE.position.y = axisY(s) + (thE >= Math.PI ? sinkEnd(s + 1, thS) : 0);    // makes room when the next page comes down on it
  S.fS.position.y = axisY(s + 1) + (thS <= 0 ? sinkStart(s, thE) : 0);        // lies lower under the page that uncovers it
  const left = (Math.PI - thE) / rad, lim = left > 0.001 ? 90 * (1 - clamp(left / 12)) : 400; // degrees before the page is down
  const phiP = thE - thS, [wing, lean] = POP === 'vfold' ? vfold(phiP) : [0, 0];               // phiP: the angle between this spread's two pages
  const tau = t - (tr + dur(s)), rock = POP === 'vfold' && tau > 0 && thS <= 0 ? -Math.exp(-7 * tau) * Math.sin(14 * tau) * rockOf(s) : 0;
  const ca = Math.sin(wing), sa = Math.cos(wing), ch = Math.cos(phiP / 2), sh = Math.sin(phiP / 2);
  S.layers.forEach((L, i) => {
    let sf, sm;
    if (POP === 'vfold') {
      const ps = lean + rock * L.ov, cp = Math.cos(ps), sp = Math.sin(ps), k = clamp(cp);
      sf = k * sa * sa; sm = k * k * (3 - 2 * k);                       // sf: 1 = standing and flat, 0 = folded away
      const y = lerp(L.yFlat, 0, sf), z = lerp(L.zFlat, L.z0, sm);
      // the half on the page at x > 0, in that page's own frame: its bottom edge (ex) on the page, its fold edge (ey) halfway to the other page
      _ex.set(sa, 0, -ca); _ey.set(cp * ch, cp * sh, sp); _ez.crossVectors(_ex, _ey);
      L.gP.quaternion.setFromRotationMatrix(_mb.makeBasis(_ex, _ey, _ez)); L.gP.position.set(L.x0 * _ex.x, S.lvP + y + L.x0 * _ex.y, z + L.x0 * _ex.z);
      // the half on the page at x < 0: the mirror image
      _ex.set(sa, 0, ca); _ey.set(-cp * ch, cp * sh, sp); _ez.crossVectors(_ex, _ey);
      L.gN.quaternion.setFromRotationMatrix(_mb.makeBasis(_ex, _ey, _ez)); L.gN.position.set(L.x0 * _ex.x, S.lvN + y + L.x0 * _ex.y, z + L.x0 * _ex.z);
    } else {                                                            // "wing": 0, the first engine: flat until the page is down, then up, back layers first
      let x = spring((t - (tr + rise0(s) + riseD(s) * i)) / RISE_T); if (x > 1) x = 1 + (x - 1) * L.ov;
      let phi = Math.min(90 * x, lim);
      const u = (t - (tc - 0.82 + 0.048 * (n - 1 - i))) / 0.3; if (u > 0) phi *= 1 - Math.pow(clamp(u), 2.2);
      sf = Math.sin(Math.min(phi, 90) * rad); sm = sf * sf * (3 - 2 * sf);
      const y = lerp(L.yFlat, 0, sf), z = lerp(L.zFlat, L.z0, sm), rx = (90 - phi) * rad;
      L.gN.position.set(L.x0, S.lvN + y, z); L.gN.rotation.x = rx;   // the same move for both halves, each on its own page
      L.gP.position.set(L.x0, S.lvP + y, z); L.gP.rotation.x = rx;
    }
    // the soft shadow sheet behind a layer is one flat piece, so with the fold it only shows while the layer stands flat:
    // it fades in once the page has landed and out just before the next page lifts
    const vis = POP === 'vfold' ? sstep(0.6, 0.97, sf) * sstep(0, 0.16, tau) * sstep(0, 0.12, tc - t) : sstep(0.6, 0.97, sf);
    L.sh.material.opacity = L.shOp * vis; L.sh.visible = vis > 0.01;
    for (const m of L.mechs) {
      const dz0 = m.M.dz ?? 0.4; m.g.position.z = dz0 * sf + Math.sign(dz0) * 0.004 * (1 - sf); // flush on the layer while it lies flat
      m.g.position.x = m.x0;
      const M = m.M, w = 2 * Math.PI * (M.f ?? 0.4) * t + (M.ph ?? 0);
      if (M.type === 'spin') m.g.rotation.z = (M.speed ?? 0.4) * t;
      else if (M.type === 'sway') m.g.rotation.z = (M.amp ?? 0.05) * Math.sin(w);
      else if (M.type === 'bob') { m.g.position.y = m.y0 + (M.amp ?? 0.1) * Math.sin(w); m.g.rotation.z = (M.rot ?? 0.02) * Math.sin(w + 1.2); }
      else if (M.type === 'slide') { const dx = (M.amp ?? 1) * Math.sin(w); m.g.position.x = m.x0 + dx; m.g.position.y = m.y0 + (M.slope ?? 0) * dx; }
      else if (M.type === 'drive') m.g.position.x = m.x0 + (M.v ?? 1.5) * (t - tr - 2.4);
      else if (M.type === 'rise') m.g.position.y = m.y0 + (M.v ?? 0.25) * (t - tr - 1.6);
      else if (M.type === 'flutter') { m.g.rotation.y = sf * (M.amp ?? 0.45) * (0.75 * Math.sin(w) + 0.25 * Math.sin(2.3 * w + 1)); m.g.rotation.z = 0.05 * Math.sin(w * 0.7); }
      else if (M.type === 'flap') { m.mesh.scale.x = 0.5 + 0.5 * Math.abs(Math.sin(w * 3)); m.g.position.y = m.y0 + (M.amp ?? 0.2) * Math.sin(w); m.g.position.x = m.x0 + (M.amp ?? 0.2) * 1.6 * Math.sin(w * 0.6 + 1); }
      // a part that would reach over the centre fold slides onto its own page as its layer folds flat, and back as the layer rises
      const kf = 1 - sstep(0, 0.85, sf);
      if (kf > 0) { const cx = L.x0 + m.g.position.x; if (m.onP) { const ov = 0.2 - (cx + m.lo); if (ov > 0) m.g.position.x += ov * kf; } else { const ov = cx + m.hi + 0.2; if (ov > 0) m.g.position.x -= ov * kf; } }
      m.sh.material.opacity = m.shOp * vis; m.sh.visible = vis > 0.01;
    }
  });
  // the tag slides up out of a slot in the page, last of all, and back down into it before the page turns:
  // while it is down it is inside the book, so only one tag is ever seen and it never lies on a page as a flat picture
  let out = spring((t - (POP === 'vfold' ? tr + dur(s) + 0.22 : tr + rise0(s) + riseD(s) * n + 0.12)) / 0.34); if (out > 1) out = 1 + (out - 1) * 0.25;
  const u = (t - (tc - 0.85)) / 0.3; if (u > 0) out *= 1 - sstep(0, 1, u);
  if (left > 0.001) out = 0;
  const psi = TAG.prop * rad, d = (1 - out) * (S.tagH + 0.4), ty = 0.02 - d * Math.sin(psi), tz = 30.4 + d * Math.cos(psi), rxt = -(Math.PI / 2 - psi), on = out > 0.004;
  S.tag.gN.position.set(0, S.lvN + ty, tz); S.tag.gN.rotation.x = rxt; S.tag.gP.position.set(0, S.lvP + ty, tz); S.tag.gP.rotation.x = rxt;
  S.tag.gN.visible = S.tag.gP.visible = on;
  S.tag.sh.material.opacity = S.tag.shOp * sstep(0.5, 1, out); S.tag.sh.visible = out > 0.5;
}

function planeKeys() { // heights are above the page; the tall frame flies through the sky, the 7:8 frame lower so it stays in view
  const R0 = [DIR * 14.0, TOPH + 0.73, 3.9], R1 = [-DIR * 14.0, TOPH_END + 0.73, 3.9], hi = FMT === '9x16';
  const K = [{ t: -0.5, v: R0 }, { t: 0.03, v: R0 }, { t: 0.3, v: [DIR * 17.5, 8, 4.6] }, { t: 0.7, v: [DIR * 21, 20, 14] }];
  for (let s = 0; s < N; s++) {
    const sg = s % 2 ? 1 : -1, a = T(s), y = baseY(s), k = (dt, x, h, z) => K.push({ t: a + dt, v: [x, h + y, z] });
    // A spread can carry its own flight path in book.json: "plane": {"path": {"9x16": [[dt, x, h, z], ...], "7x8": [...]}}
    // (dt = seconds after the spread starts, 1.25 to 4.78; x across, h above the page, z toward the lens; start and end outside the frame).
    // Without one the plane crosses the sky above the pop-up in 9:16 and, in 7:8, at the height "plane": {"y78": 11} (cm above the page, 7 to 19).
    // In 7:8 it comes down to that height and climbs away again; from 15.4 up it flies level instead, so it stays under the top of the frame.
    const fl = BOOK.spreads[s].plane || {}, own = fl.path && fl.path[FMT];
    if (own) for (const q of own) k(q[0], q[1], q[2], q[3]);
    else if (hi) { k(1.25, -27 * sg, 31, 32); k(1.55, -15 * sg, 28, 30); k(2.35, -7 * sg, 23.2, 16); k(3.1, 0.5 * sg, 21.2, 13.6); k(3.8, 8 * sg, 22.8, 16); k(4.5, 16 * sg, 29.5, 26); k(4.78, 28 * sg, 33, 30); }
    else { const m = fl.y78 ?? 11, top = Math.max(m, 20); k(1.25, -27 * sg, 27, 32); k(1.55, -15 * sg, 23, 30); k(2.35, -8 * sg, Math.min(m + 4.6, top), 16); k(3.1, -0.5 * sg, m, 13.6); k(3.8, 7 * sg, Math.min(m + 3, top), 16); k(4.5, 16 * sg, 25.5, 26); k(4.78, 28 * sg, 30, 30); }
  }
  K.push({ t: T_END + 0.7, v: [DIR * 7, 21, 30] }, { t: T_END + 1.4, v: [-DIR * 3, 10, 17] }, { t: T_END + 1.95, v: [-DIR * 12.2, 3.4, 5.8] }, { t: TOTAL - 0.06, v: R1 }, { t: TOTAL + 0.5, v: R1 });
  return K;
}
const _m = new THREE.Matrix4(), _f = new THREE.Vector3(), _r = new THREE.Vector3(), _u = new THREE.Vector3(), _a = new THREE.Vector3();
const _ex = new THREE.Vector3(), _ey = new THREE.Vector3(), _ez = new THREE.Vector3(), _mb = new THREE.Matrix4();
function updatePlane(t) {
  const d = 0.03, p = catmull(planeK, t), p1 = catmull(planeK, t + d), p0 = catmull(planeK, t - d);
  _f.set(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]); if (_f.lengthSq() < 1e-8) _f.set(-0.3, -0.05, -1); _f.normalize();
  const l0 = 1 - sstep(0.03, 0.2, t), l1 = sstep(T_END + 1.72, T_END + 2.08, t), land = Math.max(l0, l1);
  _f.lerp(_a.set((l0 > l1 ? 0.8 : -0.8) * DIR, 0.0, -0.6), land).normalize();   // parked on the cover, nose toward the fore-edge
  _r.set(0, 1, 0).cross(_f).normalize(); // right = up x forward
  _a.set(p1[0] - 2 * p[0] + p0[0], p1[1] - 2 * p[1] + p0[1], p1[2] - 2 * p[2] + p0[2]).multiplyScalar(1 / (d * d));
  const roll = clamp(-_a.dot(_r) * 0.012, -0.75, 0.75) * (1 - land) + 0.1 * Math.sin(t * 2.3) * (1 - land) + 0.38 * land * (l0 > l1 ? DIR : -DIR);
  _u.crossVectors(_f, _r).normalize(); // up
  const cr = Math.cos(roll), sr = Math.sin(roll), rx = _r.clone().multiplyScalar(cr).addScaledVector(_u, sr), ux = _u.clone().multiplyScalar(cr).addScaledVector(_r, -sr);
  _m.makeBasis(rx, ux, _f); _m.setPosition(p[0], p[1], p[2]); plane.matrix.copy(_m); plane.matrixWorldNeedsUpdate = true;
  let vis = t < T(0) + 1.0 || t > T_END + 0.55;   // take-off and landing; in between only while it crosses a standing spread
  for (let s = 0; s < N && !vis; s++) vis = t >= T(s) + 1.27 && t <= T(s) + 4.76;
  plane.visible = vis;
}

const present = (s, t) => t >= (s === 0 ? -1e9 : T(s) - 0.05) && t <= T(s + 1) + dur(s + 1) + 0.02;
const _p = new THREE.Vector3(), _q = new THREE.Vector3(), _d = new THREE.Vector3();
function setT(t) {
  t = clamp(t, 0, TOTAL);
  for (let s = 0; s < N; s++) {
    const need = present(s, t);
    if (need && !spreads.has(s)) spreads.set(s, buildSpread(s));
    if (!need && spreads.has(s)) { spreads.get(s).dispose(); spreads.delete(s); }
  }
  updateBook(t); for (const S of spreads.values()) updateSpread(S, t); updatePlane(t);
  const v = evalKeys(camK, t);
  _p.set(v[0] + 0.28 * Math.sin(0.9 * t + 1), v[1] + 0.22 * Math.sin(1.3 * t), v[2] + 0.22 * Math.sin(0.7 * t + 2)); _q.set(v[3], v[4], v[5]);
  camera.position.copy(_p); camera.fov = v[6]; camera.lookAt(_q); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  camera.getWorldDirection(_d); const farSharp = _d.dot(_q.set(0, 4, v[7]).sub(_p));
  renderer.setRenderTarget(rtA); renderer.clear(); renderer.render(scene, camera);
  for (const m of [blurMat, finalMat]) { m.uniforms.farSharp.value = farSharp; }
  quad.material = blurMat; renderer.setRenderTarget(rtB); renderer.render(quadScene, quadCam);
  quad.material = finalMat; renderer.setRenderTarget(null); renderer.render(quadScene, quadCam);
}

const QVS = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }`;
const DEPTH = `uniform sampler2D tD; uniform float camNear; uniform float camFar; uniform float farSharp; uniform float aper;
float distAt(vec2 uv){ float d=texture2D(tD,uv).x; return (camNear*camFar)/(camFar-(camFar-camNear)*d); }
float cocAt(vec2 uv){ float ds=distAt(uv); return clamp(aper*(1.0-farSharp/max(ds,0.001)),0.0,1.0); }`;
function buildPost() {
  rtA = new THREE.WebGLRenderTarget(Math.round(W * SS), Math.round(H * SS), { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, samples: MSAA });
  rtA.depthTexture = new THREE.DepthTexture(rtA.width, rtA.height); rtA.depthTexture.type = THREE.UnsignedIntType;
  rtB = new THREE.WebGLRenderTarget(Math.round(W / 2), Math.round(H / 2), { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
  const NK = 28, K = []; for (let i = 0; i < NK; i++) { const r = Math.sqrt((i + 0.5) / NK), a = i * 2.39996323; K.push(new THREE.Vector2(Math.cos(a) * r, Math.sin(a) * r)); }
  const common = () => ({ tC: { value: rtA.texture }, tD: { value: rtA.depthTexture }, camNear: { value: camera.near }, camFar: { value: camera.far }, farSharp: { value: 60 }, aper: { value: 6.0 } });
  blurMat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: QVS, uniforms: { ...common(), K: { value: K }, rad: { value: new THREE.Vector2(14 * SCALE / W, 14 * SCALE / H) } },
    fragmentShader: `precision highp float; varying vec2 vUv; uniform sampler2D tC; uniform vec2 K[${NK}]; uniform vec2 rad; ${DEPTH}
    void main(){ float cc=cocAt(vUv); vec3 acc=texture2D(tC,vUv).rgb*max(cc,0.03); float ws=max(cc,0.03);
      for(int i=0;i<${NK};i++){ vec2 u=vUv+K[i]*rad*cc; float cs=cocAt(u); acc+=texture2D(tC,u).rgb*cs; ws+=cs; }
      gl_FragColor=vec4(acc/ws,1.0); }` });
  finalMat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: QVS, uniforms: { ...common(), tB: { value: rtB.texture }, px: { value: new THREE.Vector2(1 / W, 1 / H) } },
    fragmentShader: `precision highp float; varying vec2 vUv; uniform sampler2D tC; uniform sampler2D tB; uniform vec2 px; ${DEPTH}
    void main(){ vec2 o=px*0.27; vec3 s=0.25*(texture2D(tC,vUv+vec2(o.x,o.y)).rgb+texture2D(tC,vUv+vec2(-o.x,o.y)).rgb+texture2D(tC,vUv+vec2(o.x,-o.y)).rgb+texture2D(tC,vUv+vec2(-o.x,-o.y)).rgb);
      float cc=cocAt(vUv); vec3 col=mix(s,texture2D(tB,vUv).rgb,smoothstep(0.02,0.26,cc));
      vec2 q=vUv-0.5; col*=1.0-dot(q,q)*0.42; col=clamp(col,0.0,1.0); col=mix(col,col*col*(3.0-2.0*col),0.22);
      gl_FragColor=vec4(col,1.0); }` });
  quadScene = new THREE.Scene(); quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blurMat); quad.frustumCulled = false; quadScene.add(quad);
}

export async function boot() {
  const BK = (Q.get('book') || '').replace(/[^A-Za-z0-9_-]/g, ''), base = BK ? BK + '/' : '';   // ?book=example draws the example book in example/
  BOOK = await (await fetch('../' + base + 'book.json')).json();
  const fail = msg => { window.ERRORS.push(msg); const d = document.getElementById('err'); if (d) d.textContent = window.ERRORS.join('\n'); };
  try { await import('../../' + base + 'art/index.js'); } catch (e) { fail('art: ' + (e && (e.message || e)) + ' (a syntax error or a bad import in art/*.js; the line is in the error above or in the browser console)'); window.READY = 'error'; return; }
  N = BOOK.spreads.length; T_END = T(N); TOTAL = T_END + 2.35; Y0 = thC + (N - 1) * thL; TOPH = Y0 + thC; TOPH_END = 2 * Y0;
  // art that book.json names but nobody has drawn yet: an error, or (with ?lenient=1, used by `make.py still`) a grey placeholder
  const LENIENT = Q.get('lenient') === '1';
  const undrawn = {};
  const need = (name, what, i) => { if (ART[name]) return; if (!LENIENT) { fail(what + ': no art function ART.' + name); return; } (undrawn[i] = undrawn[i] || []).push(name); ART[name] = p => { p.rect(-0.6, -0.6, p.w + 1.2, Math.min(p.h, 3) + 0.6, '#9A9A9A', { sh: 0, rim: 0 }); }; };
  BOOK.spreads.forEach((sp, i) => { const at = `book.json spread ${i + 1} "${sp.name}"`; for (const L of sp.layers || []) { need(L.art, `${at}, layer "${L.id}"`, i); for (const M of L.mechs || []) need(M.art, `${at}, a moving part of layer "${L.id}"`, i); } if (sp.ground && sp.ground.art) need(sp.ground.art, `${at}, the ground`, i); });
  const nu = Object.keys(undrawn); if (nu.length) console.warn('not drawn yet, shown as grey placeholders: ' + nu.map(i => `spread ${+i + 1} (${undrawn[i].length} pieces)`).join(', '));
  if (!BOOK.spreads.length) fail('book.json has no spreads yet');
  if (window.ERRORS.length) { window.READY = 'error'; return; }
  document.title = (BOOK.title || 'pop-up book') + ' : pop-up book';
  const turn = Q.get('turn') || BOOK.turn || 'right-to-left'; DIR = turn === 'left-to-right' ? -1 : 1;
  const wq = Q.get('wing'), wingDeg = wq !== null && wq !== '' && !isNaN(parseFloat(wq)) ? parseFloat(wq) : (typeof BOOK.wing === 'number' ? BOOK.wing : 38);
  setWing(wingDeg);
  try { await document.fonts.load('700 40px "Segoe Print"'); } catch (e) { }
  const canvas = document.getElementById('c'); canvas.width = W; canvas.height = H;
  renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.setClearColor(0x2b1d14, 1);
  scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(30, W / H, 6, 900);
  const g = grain(); grainTex = canvasTex(g.gray, { repeat: true });
  buildStatic(); buildPost(); camK = camKeys(); planeK = planeKeys();
  window.TIMELINE = { total: TOTAL, fps: 30, turn, per_spread: P, open: { t: T(0), dur: TURN0 }, turns: Array.from({ length: N - 1 }, (_, i) => ({ t: T(i + 1), dur: TURN })), close: { t: T_END, dur: CLOSE },
    wing: POP === 'vfold' ? wingDeg : 0,
    spreads: BOOK.spreads.map((sp, s) => POP === 'vfold'
      // the scene opens with the page: paper ticks through the second half of the turn, the pop as it locks open when the page lands,
      // the rustle of it folding away as the next page lifts
      ? { name: sp.name, t: T(s), layers: sp.layers.map((L, i) => T(s) + dur(s) * (0.5 + 0.4 * i / Math.max(1, sp.layers.length - 1)) - 0.16), pop: T(s) + dur(s) - 0.03,
          tag: T(s) + dur(s) + 0.22, fold: T(s + 1) - 0.82, rustle: T(s + 1) + 0.02, still: T(s) + 3.0, stay: [T(s) + 2.25, T(s) + 3.9] }
      : { name: sp.name, t: T(s), layers: sp.layers.map((L, i) => T(s) + rise0(s) + riseD(s) * i), pop: T(s) + rise0(s) + riseD(s) * Math.max(0, sp.layers.findIndex(L => L.landmark)) + 0.2,
          tag: T(s) + rise0(s) + riseD(s) * sp.layers.length + 0.12, fold: T(s + 1) - 0.82, rustle: T(s + 1) - 0.82, still: T(s) + 3.0, stay: [T(s) + 2.25, T(s) + 3.9] }) };
  window.TOTAL = TOTAL; window.FPS = 30; window.SPREAD_T = Array.from({ length: N }, (_, s) => T(s)); window.setT = setT;
  window.grab = (t, type, q) => { setT(t); return canvas.toDataURL(type || 'image/png', q); };
  window.NAMES = BOOK.spreads.map(s => s.name); window.BOOKINFO = { title: BOOK.title, slug: BOOK.slug, spreads: N, turn };
  const fixed = Q.get('t');
  if (RENDER || fixed !== null) setT(fixed !== null ? parseFloat(fixed) : 0);
  else { const t0 = performance.now(); const loop = () => { setT(((performance.now() - t0) / 1000) % TOTAL); requestAnimationFrame(loop); }; loop(); }
  window.READY = true;
}
