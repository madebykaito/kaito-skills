// engine.js : the map-story renderer. window.setT(t) draws the frame for time t (seconds).
// Everything is drawn in code on one canvas: the paper, the engraved sea lines, the coast, the fills,
// the tags, notes, cut-out letters, icons and the caption card. Nothing animates on its own, so every
// frame is the same each time it is drawn, whichever browser tab draws it.
(function () {
"use strict";
const S = window.STORY, WD = window.WORLD;
const W = S.format.w, H = S.format.h, VERT = H > W;
const U = Math.min(W, H) / 1080;              // size unit: 1 on 1920x1080 and on 1080x1920
const D2R = Math.PI / 180, R_KM = 6371;
const TAU = Math.PI * 2;
const ST = Object.assign({
  paper: "#e8e4da", ink: "#1a1815", yellow: "#d6a22a", tag: "#e5b52f", hatch: [58, 54, 48],
  seaLines: 1, landLines: 1, rings: 5, grid: 1, vignette: 0.16,
}, S.style || {});

// ---------------------------------------------------------------- small helpers
function rng(seed) { let a = seed >>> 0; return function () { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function hash(s) { let h = 2166136261; s = String(s); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const lerp = (a, b, u) => a + (b - a) * u;
const ease = u => u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u);
const easeOut = u => u <= 0 ? 0 : u >= 1 ? 1 : 1 - Math.pow(1 - u, 3);
const easeInOut = u => u <= 0 ? 0 : u >= 1 ? 1 : (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
function backOut(u, s) { s = s || 1.7; if (u <= 0) return 0; if (u >= 1) return 1; u -= 1; return u * u * ((s + 1) * u + s) + 1; }
function mk(w, h) { const c = document.createElement("canvas"); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; }
function rgba(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }

// ---------------------------------------------------------------- projection (Mercator, own code)
const PX = lon => lon * D2R;
const PY = lat => { lat = clamp(lat, -85, 85); return Math.log(Math.tan(Math.PI / 4 + lat * D2R / 2)); };
const ILAT = y => (2 * Math.atan(Math.exp(y)) - Math.PI / 2) / D2R;
function projRing(flat) {
  const n = flat.length >> 1, a = new Float64Array(n * 2);
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (let i = 0; i < n; i++) { const x = PX(flat[2 * i]), y = PY(flat[2 * i + 1]); a[2 * i] = x; a[2 * i + 1] = y;
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  return { a, n, x0, x1, y0, y1 };
}
const COUNTRIES = {}, LAND = [];
for (const c of WD.countries) {
  const polys = c.p.map(P => P.map(projRing));
  COUNTRIES[c.id] = { id: c.id, name: c.name, polys, lx: c.lx, ly: c.ly };
  for (const P of polys) LAND.push(P);
}
const COAST = WD.coast.map(projRing), BORDERS = WD.borders.map(projRing);

// custom shapes: {poly:[[lon,lat]..]} or {polys:[[[lon,lat]..]..]}, {line:[[lon,lat]..]}, {country:"DEU"}, + clip:[ids]
const SHAPES = {};
function lonlatRing(pts) { const f = []; for (const p of pts) f.push(p[0], p[1]); return projRing(f); }
for (const id in (S.shapes || {})) {
  const s = S.shapes[id], o = { id, clip: s.clip || null };
  if (s.country) o.polys = COUNTRIES[s.country].polys;
  if (s.countries) o.polys = [].concat(...s.countries.map(c => COUNTRIES[c].polys));
  if (s.poly) o.polys = [[lonlatRing(s.poly)]];
  if (s.polys) o.polys = s.polys.map(p => [lonlatRing(p)]);
  if (s.line) o.line = lonlatRing(s.line);
  SHAPES[id] = o;
}
function shapeOf(id) {
  if (SHAPES[id]) return SHAPES[id];
  if (COUNTRIES[id]) return { id, polys: COUNTRIES[id].polys };
  throw new Error("unknown shape or country id: " + id);
}
function bboxOf(id) {
  const s = shapeOf(id); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  const rings = s.polys ? [].concat(...s.polys) : [s.line];
  // a country's bbox = its largest polygon's bbox (so far-off islands don't zoom the camera out)
  let best = null, bestA = -1;
  if (s.polys && !SHAPES[id]) { for (const P of s.polys) { const r = P[0], ar = (r.x1 - r.x0) * (r.y1 - r.y0); if (ar > bestA) { bestA = ar; best = [r]; } } }
  for (const r of (best || rings)) { x0 = Math.min(x0, r.x0); x1 = Math.max(x1, r.x1); y0 = Math.min(y0, r.y0); y1 = Math.max(y1, r.y1); }
  return { x0, x1, y0, y1 };
}

// ---------------------------------------------------------------- camera
// a view is {x, y, k}: projected centre and pixels per projected unit
function viewOf(cam) {
  const pad = cam.fill || 0.74;
  const focus = cam.focus || (VERT ? [0.5, 0.55] : [0.56, 0.54]);
  let v;
  if (cam.center) {
    const x = PX(cam.center[0]), y = PY(cam.center[1]);
    const km = cam.km || 1000, cosl = Math.cos(cam.center[1] * D2R);
    const units = km / (R_KM * cosl);
    v = { x, y, k: W / units };
  } else {
    let b;
    if (typeof cam.fit === "string") b = bboxOf(cam.fit);
    else if (Array.isArray(cam.fit) && typeof cam.fit[0] === "string") { b = { x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9 };
      for (const id of cam.fit) { const c = bboxOf(id); b.x0 = Math.min(b.x0, c.x0); b.x1 = Math.max(b.x1, c.x1); b.y0 = Math.min(b.y0, c.y0); b.y1 = Math.max(b.y1, c.y1); } }
    else { const f = cam.fit; b = { x0: PX(f[0][0]), x1: PX(f[1][0]), y0: PY(f[0][1]), y1: PY(f[1][1]) }; }
    const bw = Math.max(1e-6, b.x1 - b.x0), bh = Math.max(1e-6, b.y1 - b.y0);
    const k = Math.min(W * pad / bw, H * pad / bh);
    v = { x: (b.x0 + b.x1) / 2, y: (b.y0 + b.y1) / 2, k };
  }
  // put the centre at the focus point of the frame instead of the middle
  v.x -= (focus[0] - 0.5) * W / v.k;
  v.y += (focus[1] - 0.5) * H / v.k;
  if (cam.zoom) v.k *= cam.zoom;
  return v;
}
const SHOTS = [];
(function buildShots() {
  for (let i = 0; i < S.beats.length; i++) {
    const b = S.beats[i];
    if (b.camera || !SHOTS.length) {
      const cam = b.camera || { fit: [[-170, -60], [170, 75]] };
      SHOTS.push({ t0: b.t, v: viewOf(cam), drift: cam.drift != null ? cam.drift : 0.045, pan: cam.pan || [0, 0],
                   move: cam.move != null ? cam.move : 1.1, style: cam.style || "fly" });
    }
  }
  for (let i = 0; i < SHOTS.length; i++) SHOTS[i].t1 = i + 1 < SHOTS.length ? SHOTS[i + 1].t0 : S.duration;
})();
function shotState(s, t) {
  const u = clamp((t - s.t0) / Math.max(0.5, s.t1 - s.t0), 0, 1);
  const k = s.v.k * (1 + s.drift * u);
  return { x: s.v.x + s.pan[0] * W / s.v.k * u, y: s.v.y - s.pan[1] * H / s.v.k * u, k };
}
function fly(a, b, s, rho) {   // smooth zoom-and-pan path between two views (van Wijk and Nuij, 2003)
  rho = rho || 1.3;
  const w0 = W / a.k, w1 = W / b.k, dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy, d1 = Math.sqrt(d2);
  const r2 = rho * rho, r4 = r2 * r2;
  if (d1 < 1e-9) { const S_ = Math.log(w1 / w0) / rho; return { x: a.x, y: a.y, k: W / (w0 * Math.exp(rho * s * S_)) }; }
  const b0 = (w1 * w1 - w0 * w0 + r4 * d2) / (2 * w0 * r2 * d1), b1 = (w1 * w1 - w0 * w0 - r4 * d2) / (2 * w1 * r2 * d1);
  const q0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0), q1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1);
  const S_ = (q1 - q0) / rho, si = s * S_, c0 = Math.cosh(q0);
  const u = w0 / (r2 * d1) * (c0 * Math.tanh(rho * si + q0) - Math.sinh(q0));
  return { x: a.x + u * dx, y: a.y + u * dy, k: W / (w0 * c0 / Math.cosh(rho * si + q0)) };
}
function camAt(t) {
  let i = 0; while (i + 1 < SHOTS.length && SHOTS[i + 1].t0 <= t) i++;
  const s = SHOTS[i];
  if (i > 0 && t < s.t0 + s.move) {
    const a = shotState(SHOTS[i - 1], s.t0), b = shotState(s, s.t0 + s.move);
    const u = easeInOut((t - s.t0) / s.move);
    if (s.style === "cut") return shotState(s, t);
    if (s.style === "pan") return { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), k: Math.exp(lerp(Math.log(a.k), Math.log(b.k), u)) };
    return fly(a, b, u);
  }
  return shotState(s, t);
}
function shotEnd(t) { let i = 0; while (i + 1 < SHOTS.length && SHOTS[i + 1].t0 <= t + 1e-6) i++; return SHOTS[i].t1; }
window.__shotEnd = shotEnd;

// ---------------------------------------------------------------- canvases
const main = document.getElementById("c"); main.width = W; main.height = H;
const ctx = main.getContext("2d");
const HW = W >> 1, HH = H >> 1;
const maskC = mk(HW, HH), maskX = maskC.getContext("2d", { willReadFrequently: true });
const inkC = mk(W, H), inkX = inkC.getContext("2d");
const inkImg = inkX.createImageData(W, H);
const DT = new Float64Array(HW * HH), DIST = new Float32Array(HW * HH);
const FF = new Float64Array(Math.max(HW, HH)), DD = new Float64Array(Math.max(HW, HH));
const VV = new Int32Array(Math.max(HW, HH)), ZZ = new Float64Array(Math.max(HW, HH) + 1);

// smooth value noise (world-anchored by the callers, so lines never swim on the paper)
const NT = new Float32Array(1024);
(function () { const r = rng(4242); for (let i = 0; i < 1024; i++) NT[i] = r() * 2 - 1; })();
function vn(x) { const i = Math.floor(x), f = x - i, a = NT[i & 1023], b = NT[(i + 1) & 1023]; return a + (b - a) * f * f * (3 - 2 * f); }
function vn2(x, y) { return vn(x + 2.7 * vn(y * 0.83 + 11.3) + 0.37 * y); }
// paper: made once, the same on every frame
const paperC = mk(W, H);
(function makePaper() {
  const x = paperC.getContext("2d"), img = x.createImageData(W, H), d = img.data, r = rng(hash(S.slug || "paper"));
  const base = [232, 228, 219];
  // low-frequency blotches from a coarse random grid, smoothly upsampled
  function grid(cell) { const gw = Math.ceil(W / cell) + 2, gh = Math.ceil(H / cell) + 2, g = new Float32Array(gw * gh);
    for (let i = 0; i < g.length; i++) g[i] = r() * 2 - 1; return { g, gw, cell }; }
  const g1 = grid(420), g2 = grid(130), g3 = grid(38);
  function samp(G, px_, py_) { const fx = px_ / G.cell, fy = py_ / G.cell, ix = fx | 0, iy = fy | 0, ux = ease(fx - ix), uy = ease(fy - iy), gw = G.gw, g = G.g;
    const a = g[iy * gw + ix], b = g[iy * gw + ix + 1], c = g[(iy + 1) * gw + ix], e = g[(iy + 1) * gw + ix + 1];
    return lerp(lerp(a, b, ux), lerp(c, e, ux), uy); }
  for (let yy = 0; yy < H; yy++) for (let xx = 0; xx < W; xx++) {
    const n = samp(g1, xx, yy) * 5 + samp(g2, xx, yy) * 3 + samp(g3, xx, yy) * 1.5 + (r() - 0.5) * 9;
    const i = (yy * W + xx) * 4;
    d[i] = base[0] + n; d[i + 1] = base[1] + n * 0.97; d[i + 2] = base[2] + n * 0.9; d[i + 3] = 255;
  }
  x.putImageData(img, 0, 0);
  // fibres and specks
  for (let i = 0; i < 900 * (W * H) / (1920 * 1080); i++) {
    const fx = r() * W, fy = r() * H, len = 6 + r() * 26, ang = r() * TAU;
    x.strokeStyle = "rgba(90,80,60," + (0.04 + r() * 0.07) + ")"; x.lineWidth = 0.6 + r() * 0.6;
    x.beginPath(); x.moveTo(fx, fy); x.quadraticCurveTo(fx + Math.cos(ang + 0.6) * len * 0.5, fy + Math.sin(ang + 0.6) * len * 0.5, fx + Math.cos(ang) * len, fy + Math.sin(ang) * len); x.stroke();
  }
  for (let i = 0; i < 260; i++) { x.fillStyle = "rgba(70,60,45," + (0.05 + r() * 0.15) + ")"; x.beginPath(); x.arc(r() * W, r() * H, 0.4 + r() * 1.3, 0, TAU); x.fill(); }
  if (ST.age === 0) return;
  const age = ST.age == null ? 1 : ST.age;
  // foxing: small brown age spots, a few with a darker rim, and two or three large faint stains
  for (let i = 0; i < 26; i++) {
    const fx = r() * W, fy = r() * H, rad = (2 + Math.pow(r(), 2.2) * 20) * U, al = (0.05 + r() * 0.09) * age;
    const g = x.createRadialGradient(fx, fy, 0, fx, fy, rad); g.addColorStop(0, "rgba(150,108,55," + al + ")"); g.addColorStop(0.7, "rgba(150,108,55," + al * 0.6 + ")"); g.addColorStop(1, "rgba(150,108,55,0)");
    x.fillStyle = g; x.beginPath(); x.arc(fx, fy, rad, 0, TAU); x.fill();
    if (r() < 0.35) { x.strokeStyle = "rgba(125,88,45," + al * 0.9 + ")"; x.lineWidth = 0.8 * U; x.beginPath(); x.arc(fx, fy, rad * 0.62, 0, TAU); x.stroke(); }
    for (let j = 0; j < 4; j++) { x.fillStyle = "rgba(120,85,40," + al * 1.4 + ")"; x.beginPath(); x.arc(fx + (r() - 0.5) * rad * 2.2, fy + (r() - 0.5) * rad * 2.2, (0.4 + r() * 0.9) * U, 0, TAU); x.fill(); }
  }
  for (let i = 0; i < 3; i++) { const fx = r() * W, fy = r() * H, rad = (90 + r() * 140) * U;
    const g = x.createRadialGradient(fx, fy, rad * 0.2, fx, fy, rad); g.addColorStop(0, "rgba(160,125,70," + 0.035 * age + ")"); g.addColorStop(0.85, "rgba(160,125,70," + 0.05 * age + ")"); g.addColorStop(1, "rgba(160,125,70,0)");
    x.fillStyle = g; x.fillRect(fx - rad, fy - rad, rad * 2, rad * 2); }
  // fold creases: a pale ridge with a soft shadow beside it, not quite straight
  function crease(vertical, at, strength) {
    const n = 40, pts = [];
    for (let i = 0; i <= n; i++) { const u = i / n, wob = (vn(u * 3.1 + at * 0.01) * 2.2 + vn(u * 17 + at) * 0.6) * U;
      pts.push(vertical ? [at + wob, u * H] : [u * W, at + wob]); }
    const path = (off) => { x.beginPath(); pts.forEach((q, i) => { const px_ = q[0] + (vertical ? off : 0), py_ = q[1] + (vertical ? 0 : off); i ? x.lineTo(px_, py_) : x.moveTo(px_, py_); }); };
    for (let k = 1; k <= 7; k++) { path(-k * 1.6 * U); x.strokeStyle = "rgba(80,62,35," + (0.022 * strength * (1 - k / 8)) + ")"; x.lineWidth = 1.8 * U; x.stroke(); }
    path(0.8 * U); x.strokeStyle = "rgba(255,252,242," + 0.5 * strength + ")"; x.lineWidth = 1.4 * U; x.stroke();
    path(-0.6 * U); x.strokeStyle = "rgba(90,72,45," + 0.12 * strength + ")"; x.lineWidth = 0.9 * U; x.stroke();
  }
  crease(true, W * (VERT ? 0.5 : 0.618), age); crease(false, H * (VERT ? 0.41 : 0.47), age * 0.7);
})();
const paperPat = ctx.createPattern(paperC, "repeat");

// ---------------------------------------------------------------- the engraved map layer
function kmPerPx(cam) { return R_KM * Math.cos(ILAT(cam.y) * D2R) / cam.k; }
function detail(cam) { return clamp(Math.pow(1 / Math.max(1e-4, kmPerPx(cam)), 0.32), 0.62, 3.6); }
function ringsInView(cam, list, cb) {      // calls cb(ring, xoffset) for every ring that can show, with world wrap
  const hw = W / 2 / cam.k + 0.02, hh = H / 2 / cam.k + 0.02;
  const vx0 = cam.x - hw, vx1 = cam.x + hw, vy0 = cam.y - hh, vy1 = cam.y + hh;
  for (const r of list) {
    if (r.y1 < vy0 || r.y0 > vy1) continue;
    for (const o of [0, -TAU, TAU]) { if (r.x1 + o < vx0 || r.x0 + o > vx1) continue; cb(r, o); }
  }
}
function tracePath(c, r, o, cam, close, scale) {
  scale = scale || 1;
  const a = r.a, n = r.n, k = cam.k * scale, ox = (W / 2) * scale - cam.x * k, oy = (H / 2) * scale + cam.y * k;
  let lx = -1e9, ly = -1e9;
  for (let i = 0; i < n; i++) {
    const sx = (a[2 * i] + o) * k + ox, sy = oy - a[2 * i + 1] * k;
    if (i === 0) c.moveTo(sx, sy);
    else if (i === n - 1 || Math.abs(sx - lx) + Math.abs(sy - ly) > 0.6) c.lineTo(sx, sy); else continue;
    lx = sx; ly = sy;
  }
  if (close) c.closePath();
}
function landMask(cam) {
  maskX.setTransform(1, 0, 0, 1, 0, 0); maskX.clearRect(0, 0, HW, HH);
  maskX.fillStyle = "#000"; maskX.beginPath();
  for (const P of LAND) ringsInView(cam, [P[0]], (r, o) => { for (const rr of P) tracePath(maskX, rr, o, cam, true, 0.5); });
  maskX.fill("evenodd");
  return maskX.getImageData(0, 0, HW, HH).data;
}
function dt1(f, n, d, v, z) {
  let k = 0; v[0] = 0; z[0] = -1e20; z[1] = 1e20;
  for (let q = 1; q < n; q++) {
    let s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
    while (s <= z[k]) { k--; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); }
    k++; v[k] = q; z[k] = s; z[k + 1] = 1e20;
  }
  k = 0;
  for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; const dq = q - v[k]; d[q] = dq * dq + f[v[k]]; }
}
function distanceField(mask) {      // exact distance (in full-size pixels) from every sea pixel to the nearest land
  const INF = 1e10;
  for (let i = 0; i < HW * HH; i++) DT[i] = mask[i * 4 + 3] > 110 ? 0 : INF;
  for (let x = 0; x < HW; x++) { for (let y = 0; y < HH; y++) FF[y] = DT[y * HW + x]; dt1(FF, HH, DD, VV, ZZ); for (let y = 0; y < HH; y++) DT[y * HW + x] = DD[y]; }
  for (let y = 0; y < HH; y++) { const o = y * HW; for (let x = 0; x < HW; x++) FF[x] = DT[o + x]; dt1(FF, HW, DD, VV, ZZ); for (let x = 0; x < HW; x++) DT[o + x] = DD[x]; }
  for (let i = 0; i < HW * HH; i++) DIST[i] = Math.sqrt(DT[i]) * 2;
}
function lineSeed(v) { const s = Math.sin(v * 129898.37) * 43758.5453; return (s - Math.floor(s)) * 700; }
function levels(spPx, k) {         // world-anchored line families: spacing between sp and 2sp, in-between lines fade in
  const w = spPx / k, L = Math.log2(1 / w), fl = Math.floor(L), f = L - fl;
  const wl = Math.pow(2, -fl);
  return { half: wl / 2, minor: ease(clamp((f - 0.1) / 0.8, 0, 1)), f };
}
// a noise value that stays put on the map while zooming: two octaves tied to the line family, blended by zoom level
function wn(x, y, half, f, scale, seed) {
  const a = vn2(x / (scale * 2 * half) + seed, y / (scale * 2 * half)), b = vn2(x / (scale * half) + seed * 1.7, y / (scale * half));
  return a + (b - a) * f;
}
const WAVE = new Float32Array(1), WAVEX = { a: null };
function inkLayer(cam) {
  const mask = landMask(cam); distanceField(mask);
  const d = inkImg.data, ds = detail(cam), k = cam.k;
  const hc = ST.hatch;
  // sea lines: long, fine, gently wavy horizontal lines that bend away from the coasts (like engraved water lines)
  const seaSp = 10 * ds * U, sea = levels(seaSp, k), seaH = sea.half;
  const seaW = 0.62 * U;
  const ringN = ST.rings, ringR = [], ringA = [], dsr = Math.pow(ds, 0.85);
  for (let i = 0; i < ringN; i++) { ringR.push((4.6 + 5.5 * i + 0.18 * i * i) * dsr * U); ringA.push(0.8 - 0.09 * i); }
  const seaStart = ringR[ringN - 1] + 5 * dsr * U, seaFade = 6 * dsr * U;
  // land lines: steep fine diagonals
  const landSp = 9.5 * Math.min(ds, 1.6) * U, land = levels(landSp, k), landH = land.half;
  // land lines fade in as the camera comes closer, light on the wide views so the sea and the labels still read
  const landA = ST.landLines * 0.82 * ease(clamp((ds - 0.62) / 0.2, 0, 1)) * (0.4 + 0.6 * ease(clamp((ds - 0.9) / 0.6, 0, 1)));
  const ang = 71 * D2R, ca = Math.cos(ang), sa = Math.sin(ang);
  const x0w = cam.x - W / 2 / k, y0w = cam.y + H / 2 / k;  // world coords of pixel (0,0)
  if (!WAVEX.a || WAVEX.a.length !== W) WAVEX.a = new Float32Array(W);
  const WV = WAVEX.a;
  for (let x = 0; x < W; x++) { const wx = x0w + x / k;
    WV[x] = (wn(wx, 0, seaH, sea.f, 26, 3.1) * 0.34 + wn(wx, 0, seaH, sea.f, 6.5, 8.7) * 0.07) * seaH; }
  const coastW = 0.8 * Math.pow(ds, 0.6) * U;
  const ink = 0.94;
  for (let y = 0; y < H; y++) {
    const fy = (y + 0.5) / 2 - 0.5, iy = clamp(fy | 0, 0, HH - 2), uy = clamp(fy - iy, 0, 1);
    const rowY = y0w - y / k, o = y * W * 4;
    const r0 = iy * HW, r1 = r0 + HW;
    for (let x = 0; x < W; x++) {
      const fx = (x + 0.5) / 2 - 0.5, ix = fx < 0 ? 0 : (fx | 0) >= HW - 1 ? HW - 2 : fx | 0, ux = clamp(fx - ix, 0, 1);
      const a0 = DIST[r0 + ix], a1 = DIST[r0 + ix + 1], b0 = DIST[r1 + ix], b1 = DIST[r1 + ix + 1];
      const ta = a0 + (a1 - a0) * ux, tb = b0 + (b1 - b0) * ux;
      const D = ta + (tb - ta) * uy;
      let A = 0;
      const wx = x0w + x / k;
      if (D < 1.0) {
        if (landA > 0) {
          const along = wx * ca + rowY * sa;
          let u = (wx * sa - rowY * ca) / landH;
          const n0 = Math.round(u);
          u += wn(along, n0, landH, land.f, 22, lineSeed(n0 * landH)) * 0.1;
          const n = Math.round(u), dp = Math.abs(u - n) * landH * k;
          if (dp < 1.6 * U) {
            const pr = 0.5 + 0.5 * wn(along, 0, landH, land.f, 30, lineSeed(n * landH + 0.5));
            const hw = (0.42 + 0.5 * pr) * U;
            let a = clamp(1 - (dp - hw) / 0.8, 0, 1); if (a > 0) { if (n & 1) a *= land.minor; A = a * landA * (0.72 + 0.28 * pr); }
          }
        }
      } else {
        // the coast swells a little on the sea side, by an uneven amount (a pen, not a vector line)
        if (D < 3.2 * coastW + 1.2) {
          const cw = coastW * (0.35 + 1.25 * (0.5 + 0.5 * wn(wx, rowY, seaH, sea.f, 9, 5.5)));
          const a = clamp(1 - (D - cw) / 0.9, 0, 1); if (a > A) A = a;
        }
        if (D < ringR[ringN - 1] + 3) {
          const jit = wn(wx, rowY, seaH, sea.f, 14, 2.2) * 0.9 * U;
          for (let i = 0; i < ringN; i++) { const dd = Math.abs(D + jit - ringR[i]); const hw = (0.5 - 0.03 * i) * U;
            if (dd < hw + 0.9) { const a = clamp(1 - (dd - hw) / 0.9, 0, 1) * ringA[i]; if (a > A) A = a; } }
        }
        if (ST.seaLines && D > seaStart) {
          const vy = rowY + WV[x];
          const v = vy / seaH, n = Math.round(v), dp = Math.abs(v - n) * seaH * k;
          if (dp < 1.8 * U) {
            const pr = 0.5 + 0.5 * wn(wx, 0, seaH, sea.f, 18, lineSeed(n * seaH));
            const hw = seaW * (0.85 + 0.3 * pr);
            let a = clamp(1 - (dp - hw) / 0.85, 0, 1);
            if (a > 0) {
              if (n & 1) a *= sea.minor;
              a *= (0.75 + 0.25 * pr) * clamp((D - seaStart) / seaFade, 0, 1) * 0.8;
              if (a > A) A = a;
            }
          }
        }
      }
      const i4 = o + x * 4;
      d[i4] = hc[0]; d[i4 + 1] = hc[1]; d[i4 + 2] = hc[2]; d[i4 + 3] = A > 0 ? A * ink * 255 : 0;
    }
  }
  inkX.putImageData(inkImg, 0, 0);
}

function graticule(cam) {
  if (!ST.grid) return;
  const kmpp = kmPerPx(cam), degW = W / cam.k / D2R;   // degrees of longitude across the frame
  const steps = [30, 20, 10, 5, 2, 1, 0.5, 0.25, 0.1, 0.05, 0.02, 0.01, 0.005];
  let st = steps[0]; for (const s of steps) { if (degW / s <= 6.5) st = s; }
  const gd = detail(cam); ctx.save(); ctx.strokeStyle = "rgba(30,28,24," + clamp(0.5 + 0.12 * gd, 0.55, 0.8) + ")"; ctx.lineWidth = clamp(0.8 + 0.5 * gd, 1.1, 2.5) * U;
  ctx.setLineDash([clamp(8 + 6 * gd, 11, 24) * U, clamp(6 + 2 * gd, 7, 11) * U]);
  const lonL = (cam.x - W / 2 / cam.k) / D2R, lonR = (cam.x + W / 2 / cam.k) / D2R;
  ctx.beginPath();
  for (let lon = Math.ceil(lonL / st) * st; lon <= lonR; lon += st) { const sx = (lon * D2R - cam.x) * cam.k + W / 2; ctx.moveTo(sx, 0); ctx.lineTo(sx, H); }
  const latT = ILAT(cam.y + H / 2 / cam.k), latB = ILAT(cam.y - H / 2 / cam.k);
  const lst = st;
  for (let lat = Math.ceil(latB / lst) * lst; lat <= latT; lat += lst) { const sy = H / 2 - (PY(lat) - cam.y) * cam.k; ctx.moveTo(0, sy); ctx.lineTo(W, sy); }
  ctx.stroke(); ctx.restore();
}
function coastAndBorders(cam) {
  const ds = detail(cam);
  ctx.save(); ctx.lineJoin = "round"; ctx.lineCap = "round";
  ctx.strokeStyle = "rgba(26,24,21,0.75)"; ctx.lineWidth = (0.9 + 0.35 * ds) * U; ctx.setLineDash([7 * U * Math.sqrt(ds), 5 * U * Math.sqrt(ds)]);
  ctx.beginPath(); ringsInView(cam, BORDERS, (r, o) => tracePath(ctx, r, o, cam, false)); ctx.stroke();
  ctx.setLineDash([]); ctx.strokeStyle = ST.ink; ctx.lineWidth = clamp(1.25 * Math.pow(ds, 1.05), 1.3, 5.2) * U;
  ctx.beginPath(); ringsInView(cam, COAST, (r, o) => tracePath(ctx, r, o, cam, false)); ctx.stroke();
  ctx.restore();
}

// ---------------------------------------------------------------- screen positions
function toScreen(lon, lat, cam) {
  let x = PX(lon); const d = x - cam.x; if (d > Math.PI) x -= TAU; else if (d < -Math.PI) x += TAU;
  return [(x - cam.x) * cam.k + W / 2, H / 2 - (PY(lat) - cam.y) * cam.k];
}
function screenFrac(f) {
  if (!VERT) return [f[0] * W, f[1] * H];
  return [clamp(f[0], 0.1, 0.9) * W, (0.22 + f[1] * 0.56) * H];
}
function posOf(it, cam) {
  let p;
  if (VERT && it.screen_v) p = [it.screen_v[0] * W, it.screen_v[1] * H];
  else if (it.screen) p = screenFrac(it.screen);
  else if (it.pos) p = toScreen(it.pos[0], it.pos[1], cam);
  else p = [W / 2, H / 2];
  if (it.offset) { p[0] += it.offset[0] * U; p[1] += it.offset[1] * U; }
  return p;
}
function keepIn(p, hw, hh) {       // keep an element's box inside the frame (matters most for the vertical cut)
  const m = 24 * U;
  return [clamp(p[0], hw + m, W - hw - m), clamp(p[1], hh + m + (VERT ? 120 * U : 0), H - hh - m - (VERT ? 260 * U : 0))];
}

// ---------------------------------------------------------------- torn paper shapes
function tornRect(w, h, seed, amp) {
  const r = rng(seed), p = new Path2D(), pts = [];
  amp = amp == null ? 3 : amp;
  function edge(x0, y0, x1, y1, nx, ny) {
    const len = Math.hypot(x1 - x0, y1 - y0), n = Math.max(2, Math.round(len / (4 + r() * 3)));
    for (let i = 0; i < n; i++) { const u = i / n, j = (r() * r()) * amp * (r() < 0.08 ? 2.2 : 1);
      pts.push([lerp(x0, x1, u) + nx * j, lerp(y0, y1, u) + ny * j]); }
  }
  edge(0, 0, w, 0, 0, 1); edge(w, 0, w, h, -1, 0); edge(w, h, 0, h, 0, -1); edge(0, h, 0, 0, 1, 0);
  pts.forEach((q, i) => i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])); p.closePath();
  return p;
}
const PAPER_LIGHT = "#f1eee7", PAPER_CARD = "#f3f0e9", RED = "#b3322a";
function paperFill(c, path, tint, ox, oy) {
  c.fillStyle = tint || PAPER_CARD; c.fill(path);
  c.save(); c.shadowColor = "rgba(0,0,0,0)"; c.clip(path); c.globalAlpha = 0.32; c.globalCompositeOperation = "multiply";
  c.translate(ox || 0, oy || 0); c.fillStyle = paperPat; c.fillRect(-2000, -2000, 4000, 4000); c.restore();
}
function shadowed(c, fn, blur, dy, alpha) {
  c.save(); c.shadowColor = "rgba(20,15,5," + (alpha == null ? 0.32 : alpha) + ")"; c.shadowBlur = (blur == null ? 10 : blur) * U;
  c.shadowOffsetX = 2 * U; c.shadowOffsetY = (dy == null ? 4 : dy) * U; fn(); c.restore();
}

// ---------------------------------------------------------------- fonts
const F = {
  caption: "Newsreader", label: "Newsreader", sea: "Instrument Serif", tag: "IBM Plex Mono", note: "Caveat Brush",
};
const RANSOM_FONTS = [["900", "Fraunces"], ["400", "Anton"], ["700", "Oswald"], ["800", "Newsreader"], ["700", "Cinzel"],
                      ["400", "IM Fell English SC"], ["400", "Caveat Brush"], ["600", "IBM Plex Mono"], ["600", "Fraunces"], ["500", "Oswald"]];
function font(weight, px, fam) { return weight + " " + px + "px \"" + fam + "\""; }

// ---------------------------------------------------------------- elements
const Z = { fill: 0, line: 1, route: 2, label: 3, landmark: 3, night: 3.8, marker: 4, circle: 4, compass: 4, pulse: 4.2, measure: 4.4, stream: 4.5, flow: 4.5, bar: 8.5, strike: 9.5, callout: 6, icon: 5, tag: 6, note: 7, clipping: 8, ransom: 9 };
const ITEMS = [];
for (const b of S.beats) for (const it of (b.items || [])) ITEMS.push(it);
ITEMS.forEach((it, i) => { it._i = i; it._seed = hash((S.slug || "") + ":" + i + ":" + (it.text || it.type)); });
ITEMS.sort((a, b) => (Z[a.type] - Z[b.type]) || (a.t - b.t));
function life(it, t) {       // 0..1 alpha for fade in/out, -1 when not on screen
  const t0 = it.t, t1 = it.end;
  if (t < t0 || t > t1) return -1;
  const fo = it.fadeout != null ? it.fadeout : 0.22;
  return clamp((t1 - t) / fo, 0, 1);
}

// fills
const hatchTile = (function () { const c = mk(16, 16), x = c.getContext("2d"); x.strokeStyle = "rgba(60,38,8,0.55)"; x.lineWidth = 1.05;
  x.beginPath(); for (const o of [-16, 0, 16]) { x.moveTo(o, 16); x.lineTo(o + 16, 0); x.moveTo(o, 0); x.lineTo(o + 16, 16); } x.stroke(); return c; })();
const greyTile = (function () { const c = mk(16, 16), x = c.getContext("2d"); x.strokeStyle = "rgba(35,32,28,0.42)"; x.lineWidth = 0.9;
  x.beginPath(); for (const o of [-16, 0, 16]) { x.moveTo(o, 16); x.lineTo(o + 16, 0); x.moveTo(o, 0); x.lineTo(o + 16, 16); } x.stroke(); return c; })();
const hatchPat = ctx.createPattern(hatchTile, "repeat"), greyPat = ctx.createPattern(greyTile, "repeat");
const streakTile = (function () { const c = mk(512, 160), x = c.getContext("2d"), r = rng(909);
  for (let i = 0; i < 170; i++) { const y = r() * 160, x0 = r() * 512, l = 30 + r() * 220, al = 0.02 + r() * 0.055;
    x.strokeStyle = (r() < 0.75 ? "rgba(110,70,8," : "rgba(255,236,170,") + al + ")"; x.lineWidth = 0.6 + r() * 1.4;
    x.beginPath(); x.moveTo(x0, y); x.bezierCurveTo(x0 + l * 0.3, y + (r() - 0.5) * 2, x0 + l * 0.7, y + (r() - 0.5) * 2, x0 + l, y + (r() - 0.5) * 2); x.stroke();
    if (x0 + l > 512) { x.beginPath(); x.moveTo(x0 - 512, y); x.lineTo(x0 + l - 512, y); x.stroke(); } }
  return c; })();
const streakPat = ctx.createPattern(streakTile, "repeat");
function shapePath(id, cam) {
  const s = shapeOf(id), p = new Path2D();
  for (const P of s.polys) ringsInView(cam, [P[0]], (r, o) => { for (const rr of P) tracePath(p, rr, o, cam, true); });
  return p;
}
function clipTo(ids, cam) { if (!ids) return; const p = new Path2D(); for (const id of ids) for (const P of shapeOf(id).polys) ringsInView(cam, [P[0]], (r, o) => { for (const rr of P) tracePath(p, rr, o, cam, true); }); ctx.clip(p, "evenodd"); }
function drawFill(it, t, cam, a) {
  const s = shapeOf(it.shape), path = shapePath(it.shape, cam), ds = detail(cam);
  for (const id of (it.cut || [])) path.addPath(shapePath(id, cam));
  const dur = it.dur || 0.75, u = it.wipe === "none" ? 1 : easeInOut((t - it.t) / dur);
  // screen bbox for the wipe
  const bb = bboxOf(it.shape), p0 = [(bb.x0 - cam.x) * cam.k + W / 2, H / 2 - (bb.y1 - cam.y) * cam.k], p1 = [(bb.x1 - cam.x) * cam.k + W / 2, H / 2 - (bb.y0 - cam.y) * cam.k];
  ctx.save(); ctx.globalAlpha = a;
  clipTo(s.clip, cam);
  const wipe = it.wipe || "up";
  if (wipe === "up") { const y = lerp(p1[1] + 4, p0[1] - 4, u); ctx.beginPath(); ctx.rect(-10, y, W + 20, H + 20 - y); ctx.clip(); }
  else if (wipe === "right") { const x = lerp(p0[0] - 4, p1[0] + 4, u); ctx.beginPath(); ctx.rect(-10, -10, x + 10, H + 20); ctx.clip(); }
  else if (wipe === "fade") ctx.globalAlpha = a * u;
  const style = it.style || "yellow";
  const tr = new DOMMatrix().translateSelf((-cam.x * cam.k) % 4096, (cam.y * cam.k) % 4096).scaleSelf(clamp(0.42 * ds, 0.32, 0.72) * (it.hatch || 1) * U);    // "hatch": 2 = coarser engraving, so a big fill still reads as lines
  if (style === "yellow") {
    // the yellow plate prints a hair off the black plate (misregistration), with brushed streaks in it
    const mr = (ST.misregister == null ? 1 : ST.misregister) * U;
    ctx.save(); ctx.translate(1.6 * mr, -1.1 * mr); ctx.fillStyle = ST.yellow; ctx.fill(path, "evenodd");
    streakPat.setTransform(new DOMMatrix().translateSelf((-cam.x * cam.k) % 512, (cam.y * cam.k) % 160).scaleSelf(U));
    ctx.globalCompositeOperation = "multiply"; ctx.fillStyle = streakPat; ctx.fill(path, "evenodd"); ctx.restore();
    hatchPat.setTransform(tr); ctx.fillStyle = hatchPat; ctx.fill(path, "evenodd");
    if (it.hatch > 1.2) { ctx.save(); ctx.globalAlpha *= 0.55; hatchPat.setTransform(tr.rotate(90)); ctx.fill(path, "evenodd"); ctx.restore(); hatchPat.setTransform(tr); }
    ctx.save(); ctx.clip(path, "evenodd"); ctx.globalCompositeOperation = "multiply"; ctx.globalAlpha *= 0.35; ctx.fillStyle = paperPat; ctx.fillRect(0, 0, W, H); ctx.restore();
  } else if (style === "pending") {
    ctx.fillStyle = "rgba(226,222,213,0.92)"; ctx.fill(path, "evenodd");
    greyPat.setTransform(tr); ctx.fillStyle = greyPat; ctx.fill(path, "evenodd");
  } else if (style === "dark") {
    ctx.fillStyle = "rgba(40,36,30,0.55)"; ctx.fill(path, "evenodd");
  } else if (style === "paper") {
    ctx.fillStyle = ST.paper; ctx.fill(path, "evenodd");
  }
  ctx.restore();
  // the outline: drawn on by pen as the colour comes in (already there when the fill carries over from a shot before)
  if (it.outline !== false) {
    ctx.save(); ctx.globalAlpha = a; clipTo(s.clip, cam);
    const drawOn = it.wipe !== "none" && it.draw !== false, uo = drawOn ? easeInOut((t - it.t) / (it.draw_dur || 1.0)) : 1;
    ctx.strokeStyle = ST.ink; const lw = clamp(1.25 * ds, 1.4, 4.4) * U;
    if (uo > 0) for (const id of [it.shape].concat(it.cut || [])) for (const ring of shapeRingsScreen(id, cam)) penStroke(uo < 1 ? partial(ring, uo) : ring, lw, it._seed + ring.length, { nib: uo < 1 });
    ctx.restore();
    if (s.clip && uo > 0) {      // a shape cut to countries: also ink the countries' own edges where they bound it (its coast and borders)
      ctx.save(); ctx.globalAlpha = a; ctx.clip(shapePath(it.shape, cam), "evenodd"); ctx.strokeStyle = ST.ink;
      for (const cid of s.clip) for (const ring of shapeRingsScreen(cid, cam)) penStroke(uo < 1 ? partial(ring, uo) : ring, lw * 1.8, it._seed + 7 + ring.length, { nib: uo < 1 });
      ctx.restore();
    }
  }
}
function ringPts(r, o, cam) {
  const a = r.a, n = r.n, k = cam.k, ox = W / 2 - cam.x * k, oy = H / 2 + cam.y * k, out = []; let lx = -1e9, ly = -1e9;
  for (let i = 0; i < n; i++) { const sx = (a[2 * i] + o) * k + ox, sy = oy - a[2 * i + 1] * k;
    if (i === 0 || i === n - 1 || Math.abs(sx - lx) + Math.abs(sy - ly) > 0.8) { out.push([sx, sy]); lx = sx; ly = sy; } }
  return out;
}
function shapeRingsScreen(id, cam) {
  const s = shapeOf(id), out = [];
  if (s.line) { out.push(polyScreen(s.line, cam)); return out; }
  for (const P of s.polys) ringsInView(cam, [P[0]], (r, o) => { for (const rr of P) { const q = ringPts(rr, o, cam); q.push(q[0]); out.push(q); } });
  return out;
}
// a pen line: the width swells and thins along the stroke, with a blot of ink at the tip while it is being drawn
function penStroke(pts, w, seed, opt) {
  opt = opt || {};
  if (!pts || pts.length < 2) return;
  const s0 = ((seed >>> 0) % 997) * 0.731, chunk = 18 * U, var_ = opt.vary == null ? 0.42 : opt.vary;
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  let acc = 0, len = 0, cur = [pts[0]];
  const flush = () => { if (cur.length < 2) return; const pr = 0.5 + 0.5 * vn(s0 + (acc - len * 0.5) / (95 * U));
    ctx.lineWidth = w * (1 - var_ / 2 + var_ * pr); if (opt.dash) ctx.lineDashOffset = acc - len;
    ctx.beginPath(); cur.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.stroke(); };
  for (let i = 1; i < pts.length; i++) {
    const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); cur.push(pts[i]); len += l; acc += l;
    if (len >= chunk) { flush(); cur = [pts[i]]; len = 0; }
  }
  flush();
  if (opt.nib) { const q = pts[pts.length - 1]; ctx.save(); ctx.setLineDash([]); ctx.fillStyle = ctx.strokeStyle; ctx.beginPath(); ctx.arc(q[0], q[1], w * 0.72, 0, TAU); ctx.fill(); ctx.restore(); }
}

// lines along a shape or a list of points, drawn on over `dur`
function polyScreen(ring, cam) {
  const pts = []; const o = (() => { const d = (ring.x0 + ring.x1) / 2 - cam.x; return d > Math.PI ? -TAU : d < -Math.PI ? TAU : 0; })();
  for (let i = 0; i < ring.n; i++) pts.push([(ring.a[2 * i] + o - cam.x) * cam.k + W / 2, H / 2 - (ring.a[2 * i + 1] - cam.y) * cam.k]);
  return pts;
}
function partial(pts, u) {          // the first u (0..1) of a polyline, by length
  let L = 0; const seg = [];
  for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(l); L += l; }
  let want = L * u; const out = [pts[0]];
  for (let i = 1; i < pts.length; i++) { if (want >= seg[i - 1]) { out.push(pts[i]); want -= seg[i - 1]; } else { const f = seg[i - 1] ? want / seg[i - 1] : 0;
    out.push([lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)]); break; } }
  return out;
}
function strokePts(pts) { ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); }
function drawLine(it, t, cam, a) {
  const s = shapeOf(it.shape); let pts;
  if (s.line) pts = polyScreen(s.line, cam); else { pts = polyScreen(s.polys[0][0], cam); pts.push(pts[0]); }
  const u = easeInOut((t - it.t) / (it.dur || 1.2)), part = partial(pts, u), style = it.style || "ink", ds = detail(cam);
  ctx.save(); ctx.globalAlpha = a; ctx.lineJoin = "round"; ctx.lineCap = "round";
  const nib = u > 0 && u < 1;
  if (style === "wall") {
    const w = (it.width || 7) * U;
    // which side the second rule and the ticks go: outside a closed shape, or `side` (1 / -1) for an open line
    let side = it.side || 1;
    if (!s.line && pts.length > 2) { let A = 0; for (let i = 1; i < pts.length; i++) A += pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1]; side = A > 0 ? -1 : 1; }
    const off = offsetPts(part, w * 0.78 * side);
    ctx.strokeStyle = "rgba(240,236,226,0.9)"; ctx.lineWidth = w * 1.9; strokePts(offsetPts(part, w * 0.45 * side));
    ctx.strokeStyle = ST.ink; penStroke(part, w * 0.5, it._seed, { nib, vary: 0.3 });
    penStroke(off, w * 0.17, it._seed + 1, { vary: 0.3 });
    ctx.lineWidth = w * 0.15; ctx.beginPath(); let acc = 0; const step = (it.tick || w / U * 0.95) * U;
    for (let i = 1; i < off.length; i++) { const x0 = off[i - 1][0], y0 = off[i - 1][1], x1 = off[i][0], y1 = off[i][1], l = Math.hypot(x1 - x0, y1 - y0);
      if (!l) continue; const nx = -(y1 - y0) / l * side, ny = (x1 - x0) / l * side; let d = step - acc;
      while (d <= l) { const px_ = x0 + (x1 - x0) * d / l, py_ = y0 + (y1 - y0) * d / l; ctx.moveTo(px_, py_); ctx.lineTo(px_ + nx * w * 0.62, py_ + ny * w * 0.62); d += step; }
      acc = (acc + l) % step; }
    ctx.stroke();
  } else if (style === "strip") {
    // the guarded strip beside a wall: a hatched band on the far side, closed by a thin rule, with small tower marks
    // (a map symbol: its width is not to scale)
    let side = it.side || 1;
    if (!s.line && pts.length > 2) { let A = 0; for (let i = 1; i < pts.length; i++) A += pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1]; side = A > 0 ? -1 : 1; }
    const gap = (it.gap != null ? it.gap : 5) * U, bw = (it.band || 13) * U;
    const inner = offsetPts(part, gap * side), outer = offsetPts(part, (gap + bw) * side);
    if (part.length > 1) {
      const band = new Path2D(); inner.concat(outer.slice().reverse()).forEach((q, i) => i ? band.lineTo(q[0], q[1]) : band.moveTo(q[0], q[1])); band.closePath();
      ctx.save(); ctx.globalAlpha = a * 0.9; ctx.fillStyle = it.color === "grey" ? "rgba(200,194,182,1)" : ST.yellow; ctx.fill(band, "nonzero");
      ctx.clip(band, "nonzero"); ctx.globalAlpha = a; ctx.strokeStyle = "rgba(45,32,10,0.6)"; ctx.lineWidth = 1.05 * U; ctx.beginPath();
      const sp = 5.5 * U, ox = ((-cam.x * cam.k) % sp + sp) % sp;
      for (let d = -H + ox; d < W + H; d += sp) { ctx.moveTo(d, 0); ctx.lineTo(d + H * 0.75, H); } ctx.stroke(); ctx.restore();
      ctx.strokeStyle = ST.ink; penStroke(outer, 1.5 * U, it._seed + 3, { nib, vary: 0.4 });
      if (it.towers !== false) {      // small square tower marks along the strip (decoration, not a count)
        const mid = offsetPts(part, (gap + bw * 0.5) * side), step = (it.tower_every || 70) * U; let acc = step * 0.5;
        ctx.fillStyle = PAPER_LIGHT; ctx.lineWidth = 1.5 * U; const r = Math.min(bw * 0.42, 5.5 * U);
        for (let i = 1; i < mid.length; i++) { const x0 = mid[i - 1][0], y0 = mid[i - 1][1], x1 = mid[i][0], y1 = mid[i][1], l = Math.hypot(x1 - x0, y1 - y0);
          let d = acc; while (d <= l) { const q = [x0 + (x1 - x0) * d / l, y0 + (y1 - y0) * d / l];
            ctx.beginPath(); ctx.rect(q[0] - r, q[1] - r, r * 2, r * 2); ctx.fill(); ctx.stroke(); ctx.fillStyle = ST.ink; ctx.beginPath(); ctx.arc(q[0], q[1], r * 0.4, 0, TAU); ctx.fill(); ctx.fillStyle = PAPER_LIGHT; d += step; }
          acc = d - l; }
      }
    }
  } else if (style === "border") {
    ctx.strokeStyle = ST.ink; ctx.setLineDash([12 * U, 7 * U]); penStroke(part, (it.width || 3.2) * U, it._seed, { dash: true, nib });
  } else if (style === "dashed") {
    ctx.strokeStyle = ST.ink; ctx.setLineDash([16 * U, 10 * U]); penStroke(part, (it.width || 4) * U, it._seed, { dash: true, nib });
  } else { ctx.strokeStyle = ST.ink; penStroke(part, (it.width || 3) * U, it._seed, { nib }); }
  ctx.restore();
  if (it.counter && part.length > 1) {      // a running number riding at the pen tip while the line draws, e.g. 0 -> 155 KM
    const c = it.counter, hold = c.hold != null ? c.hold : 1.2, dt = t - it.t - (it.dur || 1.2);
    const fa = dt < hold ? 1 : clamp(1 - (dt - hold) / 0.3, 0, 1);
    if (fa > 0 && u > 0) { const q = part[part.length - 1], off = c.offset || [34, -34];
      yTag(countText(c, u), q[0] + off[0] * U, q[1] + off[1] * U, c.size || 30, a * fa); }
  }
}
function countText(c, u) {      // "{prefix}{number}{suffix}" for a counter going from c.from to c.to
  const v = (c.from || 0) + ((c.to != null ? c.to : 100) - (c.from || 0)) * clamp(u, 0, 1);
  const r = c.step ? Math.round(v / c.step) * c.step : Math.round(v);
  const n = c.plain ? String(r) : r.toLocaleString("en-US");
  return (c.prefix || "") + n + (c.suffix || "");
}
// a small yellow typewriter tag centred on (cx, cy)
function yTag(txt, cx, cy, size, a, rot) {
  const px_ = (size || 30) * U; ctx.save(); ctx.font = font("600", px_, F.tag); ctx.letterSpacing = (0.06 * px_) + "px";
  txt = String(txt).toUpperCase(); const w = ctx.measureText(txt).width + 22 * U, h = px_ * 1.55;
  [cx, cy] = keepIn([cx, cy], w / 2, h / 2);
  ctx.globalAlpha = a; ctx.translate(cx, cy); ctx.rotate((rot || 0) * D2R);
  shadowed(ctx, () => { ctx.fillStyle = ST.tag; ctx.fillRect(-w / 2, -h / 2, w, h); }, 3, 1.5, 0.22);
  ctx.fillStyle = "#1b1712"; ctx.textBaseline = "middle"; ctx.textAlign = "center"; ctx.fillText(txt, 0, 1 * U); ctx.restore();
}
function offsetPts(pts, d) {        // the same polyline moved sideways by d pixels (normals averaged at the corners)
  const n = pts.length, out = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    out.push([pts[i][0] - dy / l * d, pts[i][1] + dx / l * d]);
  }
  return out;
}
function curvePts(p0, p1, bend, n) {
  const mx = (p0[0] + p1[0]) / 2, my = (p0[1] + p1[1]) / 2, dx = p1[0] - p0[0], dy = p1[1] - p0[1];
  const cx = mx - dy * bend, cy = my + dx * bend, out = [];
  for (let i = 0; i <= n; i++) { const u = i / n; out.push([(1 - u) * (1 - u) * p0[0] + 2 * u * (1 - u) * cx + u * u * p1[0], (1 - u) * (1 - u) * p0[1] + 2 * u * (1 - u) * cy + u * u * p1[1]]); }
  return out;
}
function arrowHead(p, q, size) {
  const ang = Math.atan2(p[1] - q[1], p[0] - q[0]);
  ctx.beginPath(); ctx.moveTo(p[0] - Math.cos(ang - 0.45) * size, p[1] - Math.sin(ang - 0.45) * size); ctx.lineTo(p[0], p[1]);
  ctx.lineTo(p[0] - Math.cos(ang + 0.45) * size, p[1] - Math.sin(ang + 0.45) * size); ctx.stroke();
}
function drawRoute(it, t, cam, a) {
  const P = it.screen_points ? it.screen_points.map(q => [q[0] * W, q[1] * H]) : (it.points || [it.from, it.to]).map(q => toScreen(q[0], q[1], cam));
  let pts = [];
  if (P.length === 2) pts = curvePts(P[0], P[1], it.bend != null ? it.bend : 0.18, 60); else pts = P;
  const u = easeInOut((t - it.t) / (it.dur || 0.9)), part = partial(pts, u), style = it.style || "dashed";
  ctx.save(); ctx.globalAlpha = a; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = ST.ink;
  if (style === "arrow") { penStroke(part, (it.width || 2.6) * U, it._seed, { nib: u < 1 }); ctx.lineWidth = (it.width || 2.6) * U; if (part.length > 1 && u > 0.97) arrowHead(part[part.length - 1], part[Math.max(0, part.length - 4)], 22 * U); }
  else { ctx.setLineDash([15 * U, 10 * U]); penStroke(part, (it.width || 4.2) * U, it._seed, { dash: true, nib: u < 1 }); ctx.lineWidth = (it.width || 4.2) * U;
    if (it.arrow && u > 0.98) { ctx.setLineDash([]); arrowHead(part[part.length - 1], part[Math.max(0, part.length - 4)], 22 * U); } }
  ctx.restore();
}
function drawCircle(it, t, cam, a) {
  const p = posOf(it, cam), rx = (it.rx || it.r || 90) * U, ry = (it.ry || (it.r || 90) * 0.72) * U, r = rng(it._seed);
  const u = easeOut((t - it.t) / (it.dur || 0.6)), pts = [], turns = 1.12, n = 90;
  const a0 = -2.2 + r() * 0.4;
  for (let i = 0; i <= n * turns; i++) { const th = a0 + i / n * TAU, wob = 1 + 0.035 * Math.sin(i * 0.21 + r() * 0.2) + i / n * 0.05;
    pts.push([p[0] + Math.cos(th) * rx * wob, p[1] + Math.sin(th) * ry * wob]); }
  ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = ST.ink; ctx.lineWidth = (it.width || 3.2) * U; ctx.lineCap = "round";
  ctx.translate(p[0], p[1]); ctx.rotate((it.rot || -8) * D2R); ctx.translate(-p[0], -p[1]);
  penStroke(partial(pts, u), (it.width || 3.2) * U, it._seed, { nib: u < 1, vary: 0.5 }); ctx.restore();
}
function drawMarker(it, t, cam, a, pOverride) {
  const p = pOverride || posOf(it, cam), s = easeOut((t - it.t) / 0.18), kind = it.marker || it.kind || "dot";
  ctx.save(); ctx.globalAlpha = a;
  // "size" on a marker item is a scale (1 = normal); pins default a little bigger so they read on wide shots
  const ms = it.type === "marker" ? (it.size || (kind === "pin" ? 1.6 : 1)) : 1;
  if (ms !== 1) { ctx.translate(p[0], p[1]); ctx.scale(ms, ms); ctx.translate(-p[0], -p[1]); }
  if (kind === "dot") { ctx.fillStyle = ST.paper; ctx.beginPath(); ctx.arc(p[0], p[1], 9 * U * s, 0, TAU); ctx.fill(); ctx.fillStyle = ST.ink; ctx.beginPath(); ctx.arc(p[0], p[1], 6 * U * s, 0, TAU); ctx.fill(); }
  else if (kind === "x") { ctx.strokeStyle = ST.ink; ctx.lineWidth = 4 * U; ctx.lineCap = "round"; const r = 14 * U * s;
    ctx.beginPath(); ctx.moveTo(p[0] - r, p[1] - r); ctx.lineTo(p[0] + r, p[1] + r); ctx.moveTo(p[0] + r, p[1] - r); ctx.lineTo(p[0] - r, p[1] + r); ctx.stroke(); }
  else if (kind === "crossing") {    // a border crossing: a small gatehouse box with a bar through it
    const r = 8 * U * s; ctx.fillStyle = PAPER_LIGHT; ctx.strokeStyle = ST.ink; ctx.lineWidth = 2.2 * U;
    ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, TAU); ctx.fill(); ctx.stroke();
    ctx.fillStyle = ST.ink; ctx.beginPath(); ctx.arc(p[0], p[1], r * 0.38, 0, TAU); ctx.fill(); }
  else if (kind === "pin") {
    const r = 5 * U * s; ctx.fillStyle = ST.ink; ctx.beginPath(); ctx.arc(p[0], p[1] - r * 2.2, r, 0, TAU); ctx.fill();
    ctx.lineWidth = 1.6 * U; ctx.strokeStyle = ST.ink; ctx.beginPath(); ctx.moveTo(p[0], p[1] - r * 2.2); ctx.lineTo(p[0], p[1]); ctx.stroke(); }
  else if (kind === "ring") { ctx.strokeStyle = ST.ink; ctx.lineWidth = 2.5 * U; ctx.beginPath(); ctx.ellipse(p[0], p[1], 22 * U * s, 17 * U * s, -0.2, 0, TAU); ctx.stroke();
    ctx.fillStyle = ST.ink; ctx.beginPath(); ctx.arc(p[0], p[1], 6 * U * s, 0, TAU); ctx.fill(); }
  ctx.restore();
}

// map labels (country / sea / big)
function drawLabel(lb, t, cam) {
  if (lb.t != null && t < lb.t) return;
  if (lb.end != null && t > lb.end) return;
  const p = toScreen(lb.pos[0], lb.pos[1], cam);
  const viewKm = W * kmPerPx(cam), sc = clamp(Math.pow((lb.km || viewKm) / viewKm, 0.5), 0.45, 2.4);
  let vis = 1;
  if (lb.km) { const ratio = Math.max(viewKm / lb.km, lb.km / viewKm); vis = clamp((1.8 - ratio) / 0.4, 0, 1); if (vis <= 0) return; }
  let px_ = (lb.size || 34) * U * sc;
  if (px_ < 9 * U) return;
  const kind = lb.kind || "land";
  const fa = (lb.t != null ? clamp((t - lb.t) / 0.4, 0, 1) : 1) * (lb.end != null ? clamp((lb.end - t) / 0.3, 0, 1) : 1);
  ctx.save(); ctx.globalAlpha = vis * fa * (lb.alpha || (kind === "sea" || kind === "water" ? 0.8 : 0.88)); ctx.fillStyle = ST.ink; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  if (kind === "sea" || kind === "water") { ctx.font = font("400", px_, F.sea); ctx.letterSpacing = (0.22 * px_) + "px"; }
  else if (kind === "district") { ctx.font = font("500", px_, F.label); ctx.letterSpacing = (0.34 * px_) + "px"; ctx.globalAlpha *= 0.78; }
  else if (kind === "big") { ctx.font = font("400", px_, F.label); ctx.letterSpacing = (0.42 * px_) + "px"; }
  else if (kind === "city") { ctx.font = font("500", px_, F.label); ctx.letterSpacing = (0.16 * px_) + "px"; }
  else { ctx.font = font("450", px_, F.label); ctx.letterSpacing = (0.3 * px_) + "px"; }
  const lines = String(lb.text).toUpperCase().split("\n");
  lines.forEach((ln, i) => ctx.fillText(ln, p[0] + (ctx.letterSpacing ? 0.5 * parseFloat(ctx.letterSpacing) : 0), p[1] + (i - (lines.length - 1) / 2) * px_ * 1.25));
  ctx.restore();
}

// yellow typewriter tags pinned to a place
function drawTag(it, t, cam, a) {
  const anchor = posOf(Object.assign({}, it, { offset: null }), cam);
  if (it.marker !== "none") drawMarker(it, t, cam, a, anchor);
  const txt = String(it.text).toUpperCase(), px_ = (it.size || 30) * U;     // 30 px at 1080p: still readable when the video plays small on a phone
  ctx.save(); ctx.font = font("600", px_, F.tag); ctx.letterSpacing = (0.06 * px_) + "px";
  const tw = ctx.measureText(txt).width, w = tw + 22 * U, h = px_ * 1.55;
  const off = it.offset || [18, -10];
  const side = off[0] < 0 ? -1 : 1;
  let x = anchor[0] + off[0] * U + (side < 0 ? -w : 0), y = anchor[1] + off[1] * U - h / 2;
  [x, y] = (([cx, cy]) => [cx - w / 2, cy - h / 2])(keepIn([x + w / 2, y + h / 2], w / 2, h / 2));
  const u = easeOut((t - it.t - 0.06) / 0.22);
  if (u <= 0) { ctx.restore(); return; }
  const tx = clamp(anchor[0], x, x + w), ty = clamp(anchor[1], y, y + h), gap = Math.hypot(tx - anchor[0], ty - anchor[1]);
  if (gap > 22 * U && it.leader !== false) {
    const ul = easeOut((t - it.t) / 0.2), q0 = [anchor[0] + (tx - anchor[0]) * (8 * U / gap), anchor[1] + (ty - anchor[1]) * (8 * U / gap)];
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = ST.ink; penStroke(partial([q0, [tx, ty]], ul), 1.5 * U, it._seed, { vary: 0.2 }); ctx.restore();
  }
  const path = it._path || (it._path = tornRect(w, h, it._seed, 1.6));
  ctx.globalAlpha = a; ctx.translate(x, y); ctx.rotate((it.rot || 0) * D2R);
  ctx.beginPath(); ctx.rect(-4, -6, (w + 8) * u, h + 12); ctx.clip();
  shadowed(ctx, () => { ctx.save(); ctx.translate(1.2 * U, -0.8 * U); ctx.fillStyle = ST.tag; ctx.fill(path); ctx.restore(); }, 3, 1.5, 0.22);
  ctx.save(); ctx.clip(path); ctx.globalCompositeOperation = "multiply"; ctx.globalAlpha = a * 0.4; ctx.fillStyle = paperPat; ctx.fillRect(0, 0, w, h); ctx.restore();
  ctx.fillStyle = "#1b1712"; ctx.textBaseline = "middle"; ctx.fillText(txt, 11 * U, h / 2 + 1 * U);
  ctx.restore();
}

// handwritten marker notes, written on letter by letter
function drawNote(it, t, cam, a) {
  const txt = String(it.text), px_ = (it.size || 62) * U;
  ctx.save(); ctx.font = font("400", px_, F.note); ctx.letterSpacing = (0.03 * px_) + "px";
  const lines = txt.split("\n"), tw = Math.max(...lines.map(l => ctx.measureText(l).width)), th = px_ * 1.05 * lines.length;
  let p = keepIn(posOf(it, cam), tw / 2, th / 2);
  const dur = it.dur || clamp(txt.length * 0.055, 0.3, 1.2), u = clamp((t - it.t) / dur, 0, 1);
  ctx.globalAlpha = a; ctx.translate(p[0], p[1]); ctx.rotate((it.rot != null ? it.rot : -4) * D2R);
  ctx.fillStyle = ST.ink; ctx.textBaseline = "middle"; ctx.textAlign = "left";
  const total = lines.reduce((s, l) => s + l.length, 0); let shown = u * total;
  lines.forEach((ln, i) => {
    const y = (i - (lines.length - 1) / 2) * px_ * 1.05, lw = ctx.measureText(ln).width, x = -tw / 2;
    const frac = clamp(shown / Math.max(1, ln.length), 0, 1); shown -= ln.length;
    if (frac <= 0) return;
    ctx.save(); ctx.beginPath(); ctx.rect(x - 10, y - px_, (lw + 20) * frac, px_ * 2); ctx.clip();
    ctx.fillText(ln, x, y); ctx.restore();
  });
  ctx.restore();
}

// ransom-note cut-out letters
function ransomLayout(it) {
  if (it._lay) return it._lay;
  const r = rng(it._seed), size = (it.size || 118) * U, lines = String(it.text).toUpperCase().split("\n");
  const tiles = []; let prevBg = -1, idx = 0, maxW = 0;
  const m = document.createElement("canvas").getContext("2d");
  lines.forEach((ln, li) => {
    let x = 0;
    for (const ch of ln) {
      if (ch === " ") { x += size * 0.32; continue; }
      let bg; do { const x = r(); bg = x < 0.32 ? 0 : x < 0.74 ? 1 : 2; } while (bg === prevBg && r() < 0.7);
      prevBg = bg;
      let fi = Math.floor(r() * RANSOM_FONTS.length); if (/[0-9]/.test(ch) && RANSOM_FONTS[fi][1] === "IM Fell English SC") fi = 0;   // old-style figures read as letters
      const fnt = RANSOM_FONTS[fi], fs = size * (0.7 + r() * 0.22) * (r() < 0.2 && !/[0-9]/.test(ch) ? 0.78 : 1) * (fnt[1] === "Anton" || fnt[1] === "Oswald" ? 1.05 : 0.92);
      m.font = font(fnt[0], fs, fnt[1]); const gw = m.measureText(ch).width;
      const isPunct = /[.,!?:;'"]/.test(ch);
      const tw = isPunct ? Math.max(gw + size * 0.18, size * 0.36) : Math.max(gw + size * (0.16 + r() * 0.14), size * 0.52);
      const th = isPunct ? size * (0.62 + r() * 0.2) : size * (0.86 + r() * 0.22);
      const fg = bg === 0 ? (r() < 0.4 ? ST.yellow : "#f1ede4") : "#16130f";
      tiles.push({ ch, x: x + tw / 2, line: li, w: tw, h: th, bg, fg, fnt, fs, rot: (r() - 0.5) * 11, dy: (r() - 0.5) * size * 0.14 + (isPunct ? size * 0.18 : 0),
                   path: tornRect(tw, th, it._seed + idx * 7919, bg === 0 ? 3.4 : 2.4), i: idx++ });
      x += tw + size * (0.02 + r() * 0.06);
    }
    maxW = Math.max(maxW, x);
    tiles.filter(q => q.line === li).forEach(q => q.lw = x);
  });
  const lh = size * 1.12;
  tiles.forEach(q => { q.cx = q.x - q.lw / 2 + (it.align === "left" ? (q.lw - maxW) / 2 : 0); q.cy = (q.line - (lines.length - 1) / 2) * lh + q.dy; });
  it._lay = { tiles, w: maxW, h: lh * lines.length, size, back: tornRect(maxW + size * 0.5, lh * lines.length + size * 0.4, it._seed + 3, 3) };
  return it._lay;
}
const TILE_BG = ["#151310", PAPER_LIGHT, "#dcab2e"];
function drawRansom(it, t, cam, a) {
  const L = ransomLayout(it);
  let sc = Math.min(1, (W * 0.9) / (L.w + L.size * 0.5));
  let p = keepIn(posOf(it, cam), (L.w * sc) / 2 + L.size * 0.2, (L.h * sc) / 2);
  const stagger = it.stagger || 0.075;
  ctx.save(); ctx.globalAlpha = a; ctx.translate(p[0], p[1]); ctx.rotate((it.rot || -1.5) * D2R); ctx.scale(sc, sc);
  if (it.backing) {
    const u = backOut(clamp((t - it.t + 0.08) / 0.22, 0, 1), 1.4);
    if (u > 0) { ctx.save(); ctx.scale(lerp(0.85, 1, u), lerp(0.85, 1, u)); ctx.globalAlpha = a * clamp(u * 2, 0, 1);
      ctx.translate(-(L.w + L.size * 0.5) / 2, -(L.h + L.size * 0.4) / 2);
      shadowed(ctx, () => paperFill(ctx, L.back, PAPER_LIGHT), 10, 4, 0.28);
      if (it.tape !== false) tape(ctx, 0, (L.h + L.size * 0.4) * 0.5, L.size * 0.55, L.size * 0.24, 82, it._seed + 5);
      ctx.restore(); }
  }
  for (const q of L.tiles) {
    const ti = it.t + q.i * stagger; if (t < ti) continue;
    const u = clamp((t - ti) / 0.14, 0, 1), s = lerp(1.35, 1, easeOut(u));
    const bo = ST.boil == null ? 1 : ST.boil, br = rng(hash(it._seed + ":" + q.i + ":" + Math.floor(t * 8)));
    const jx = (br() - 0.5) * 1.6 * U * bo, jy = (br() - 0.5) * 1.6 * U * bo, jr = (br() - 0.5) * 0.9 * bo;
    ctx.save(); ctx.globalAlpha = a * clamp(u * 2.5, 0, 1);
    ctx.translate(q.cx + jx, q.cy + jy); ctx.rotate((q.rot + jr) * D2R); ctx.scale(s, s); ctx.translate(-q.w / 2, -q.h / 2);
    shadowed(ctx, () => { ctx.fillStyle = TILE_BG[q.bg]; ctx.fill(q.path); }, 5, 2.5, 0.35);
    if (q.bg === 0) { ctx.save(); ctx.clip(q.path); ctx.strokeStyle = "rgba(226,219,200,0.5)"; ctx.lineWidth = 2.2 * U; ctx.stroke(q.path); ctx.restore(); }
    if (q.bg !== 0) { ctx.save(); ctx.clip(q.path); ctx.globalCompositeOperation = "multiply"; ctx.globalAlpha *= 0.6; ctx.fillStyle = paperPat; ctx.fillRect(-q.x, -q.cy, 3000, 3000); ctx.restore(); }
    ctx.font = font(q.fnt[0], q.fs, q.fnt[1]); ctx.fillStyle = q.fg; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(q.ch, q.w / 2, q.h / 2 + q.fs * 0.04);
    ctx.restore();
  }
  if (it.highlight) {
    const t2 = it.t + L.tiles.length * stagger + 0.1, u = easeInOut((t - t2) / 0.4);
    if (u > 0) { ctx.save(); ctx.globalCompositeOperation = "multiply"; ctx.globalAlpha = a * 0.85; ctx.fillStyle = "#e2b33a";
      const y = L.h / 2 - L.size * 0.08, x0 = -L.w / 2 - L.size * 0.05, x1 = lerp(x0, L.w / 2 + L.size * 0.05, u), r = rng(it._seed + 11);
      ctx.beginPath(); ctx.moveTo(x0, y); for (let x = x0; x <= x1; x += 14) ctx.lineTo(x, y + (r() - 0.5) * 3); ctx.lineTo(x1, y + L.size * 0.15);
      for (let x = x1; x >= x0; x -= 14) ctx.lineTo(x, y + L.size * 0.15 + (r() - 0.5) * 4); ctx.closePath(); ctx.fill(); ctx.restore(); }
  }
  ctx.restore();
}

// newspaper clippings that slide in
function drawClipping(it, t, cam, a) {
  const w = (it.width || 620) * U, px_ = 19 * U;
  const r = rng(it._seed);
  ctx.save();
  ctx.font = font("700", 46 * U, F.caption);
  const head = String(it.headline || "").toUpperCase();
  const body = String(it.body || "");
  // lay out the body in two justified columns
  ctx.font = font("400", px_, F.caption);
  const colW = (w - 70 * U) / 2, words = body.split(/\s+/).filter(Boolean), lines = []; let ln = [];
  for (const wd of words) { const tryL = ln.concat([wd]).join(" "); if (ctx.measureText(tryL).width > colW && ln.length) { lines.push(ln); ln = [wd]; } else ln.push(wd); }
  if (ln.length) lines.push(ln);
  const perCol = Math.ceil(lines.length / 2), bodyH = perCol * px_ * 1.45;
  const h = 26 * U + 52 * U + (it.sub ? 40 * U : 0) + 24 * U + bodyH + 30 * U;
  const path = it._path || (it._path = tornRect(w, h, it._seed, 4));
  const dur = 0.5, u = backOut(clamp((t - it.t) / dur, 0, 1), 1.2);
  const from = it.from || "right", dist = 900 * U;
  let p = keepIn(posOf(it, cam), w / 2, h / 2);
  const dx = from === "right" ? dist : from === "left" ? -dist : 0, dy = from === "top" ? -dist : from === "bottom" ? dist : 0;
  ctx.globalAlpha = a; ctx.translate(p[0] + dx * (1 - u), p[1] + dy * (1 - u)); ctx.rotate(((it.rot != null ? it.rot : (r() - 0.5) * 6) + (1 - u) * 8) * D2R); ctx.translate(-w / 2, -h / 2);
  shadowed(ctx, () => paperFill(ctx, path, "#e9e4d8"), 12, 5, 0.3);
  if (it.tape !== false) { tape(ctx, 30 * U, 14 * U, 92 * U, 30 * U, -38, it._seed + 1); tape(ctx, w - 26 * U, h - 12 * U, 92 * U, 30 * U, -34, it._seed + 2); }
  ctx.fillStyle = "#1b1814"; ctx.strokeStyle = "#1b1814";
  let y = 26 * U; ctx.lineWidth = 2 * U; ctx.beginPath(); ctx.moveTo(26 * U, y); ctx.lineTo(w - 26 * U, y); ctx.stroke();
  y += 50 * U; ctx.font = font("700", 46 * U, F.caption); ctx.textBaseline = "alphabetic";
  let hp = 46 * U; while (ctx.measureText(head).width > w - 52 * U && hp > 20 * U) { hp -= 2 * U; ctx.font = font("700", hp, F.caption); }
  ctx.fillText(head, 26 * U, y);
  if (it.sub) { y += 38 * U; ctx.font = font("400", 30 * U, F.sea); ctx.fillText(it.sub, 26 * U, y); }
  y += 16 * U; ctx.lineWidth = 1.2 * U; ctx.beginPath(); ctx.moveTo(26 * U, y); ctx.lineTo(w - 26 * U, y); ctx.stroke();
  ctx.font = font("400", px_, F.caption); y += px_ * 1.3;
  lines.forEach((l, i) => {
    const col = i < perCol ? 0 : 1, row = i - col * perCol, x0 = 26 * U + col * (colW + 18 * U), yy = y + row * px_ * 1.45;
    const last = i === lines.length - 1 || i === perCol - 1;
    if (last || l.length < 2) { ctx.fillText(l.join(" "), x0, yy); return; }
    const ww = l.map(s => ctx.measureText(s).width), gap = (colW - ww.reduce((s, v) => s + v, 0)) / (l.length - 1);
    let x = x0; l.forEach((s, j) => { ctx.fillText(s, x, yy); x += ww[j] + gap; });
  });
  ctx.restore();
}

// icons: cut-out stickers drawn in code (renderer/icons.js)
const iconCache = {};
function iconCanvas(name, size, params, seed) {
  const key = name + "|" + Math.round(size) + "|" + JSON.stringify(params || {});
  if (iconCache[key]) return iconCache[key];
  const pad = Math.ceil(size * 0.12), c = mk(size + pad * 2, size + pad * 2), x = c.getContext("2d");
  const fn = window.ICONS[name]; if (!fn) throw new Error("unknown icon: " + name);
  const art = mk(size, size), ax = art.getContext("2d"); ax.save(); ax.scale(size / 100, size / 100); fn(ax, params || {}, rng(seed)); ax.restore();
  // halftone dots over the art (newsprint look)
  const dots = mk(size, size), dx = dots.getContext("2d"); dx.fillStyle = "rgba(0,0,0,0.22)";
  const st = Math.max(3, size / 42);
  for (let yy = 0; yy < size; yy += st) for (let xx = (yy / st) % 2 ? st / 2 : 0; xx < size; xx += st) { dx.beginPath(); dx.arc(xx, yy, st * 0.28, 0, TAU); dx.fill(); }
  if (!fn.engraved) { ax.globalCompositeOperation = "source-atop"; ax.drawImage(dots, 0, 0); }
  // white sticker border: the art's silhouette, grown in every direction
  const sil = mk(size + pad * 2, size + pad * 2), sx = sil.getContext("2d"), br = Math.max(3, size * 0.04);
  for (let i = 0; i < 16; i++) { const th = i / 16 * TAU; sx.drawImage(art, pad + Math.cos(th) * br, pad + Math.sin(th) * br); }
  sx.globalCompositeOperation = "source-in"; sx.fillStyle = "#f3f0e8"; sx.fillRect(0, 0, sil.width, sil.height);
  x.save(); x.shadowColor = "rgba(20,15,5,0.35)"; x.shadowBlur = size * 0.05; x.shadowOffsetY = size * 0.02; x.drawImage(sil, 0, 0); x.restore();
  x.drawImage(art, pad, pad);
  iconCache[key] = c; return c;
}
function drawIcon(it, t, cam, a) {
  const size = (it.size || 150) * U, params = Object.assign({}, it.params || {});
  if (it.anim) for (const k in it.anim) { const an = it.anim[k], u = easeInOut((t - (an.t != null ? an.t : it.t)) / (an.dur || 0.8)); params[k] = typeof an.from === "number" ? lerp(an.from, an.to, u) : (u < 1 ? an.from : an.to);
    if (typeof params[k] === "number") params[k] = Math.round(params[k] * 40) / 40; }
  const c = iconCanvas(it.icon, size, params, it._seed);
  let p = keepIn(posOf(it, cam), c.width / 2, c.height / 2);
  const u = clamp((t - it.t) / 0.32, 0, 1), s = u < 1 ? backOut(u, 2.2) : 1;
  ctx.save(); ctx.globalAlpha = a * clamp(u * 3, 0, 1); ctx.translate(p[0], p[1]);
  ctx.rotate(((it.rot || 0) + (it.sway ? Math.sin((t - it.t) * 2.1) * it.sway : 0)) * D2R); ctx.scale(s, s);
  ctx.drawImage(c, -c.width / 2, -c.height / 2); ctx.restore();
}

// landmarks: small engraved buildings at their true places, with a small name under them (quiet map furniture)
const LANDMARKS = {
  gate(c) {         // a gate of six columns with a block and a small statue group on top
    c.fillStyle = PAPER_LIGHT; c.fillRect(-50, -100, 100, 100);
    c.lineWidth = 3; c.strokeStyle = ST.ink; c.fillStyle = ST.ink;
    c.strokeRect(-50, -9, 100, 9); c.strokeRect(-48, -74, 96, 14);
    for (let i = 0; i < 6; i++) { const x = -42 + i * 16.8; c.strokeRect(x - 3.5, -60, 7, 51); c.beginPath(); c.moveTo(x, -58); c.lineTo(x, -11); c.lineWidth = 1.4; c.stroke(); c.lineWidth = 3; }
    for (let y = -71; y < -60; y += 3) { c.beginPath(); c.moveTo(-46, y); c.lineTo(46, y); c.lineWidth = 1; c.stroke(); } c.lineWidth = 3;
    c.strokeRect(-22, -86, 44, 12); c.beginPath(); c.moveTo(-12, -86); c.lineTo(-8, -97); c.lineTo(2, -99); c.lineTo(10, -93); c.lineTo(13, -86); c.closePath(); c.fill();
  },
  dome(c) {         // a long building with corner towers and a dome
    c.fillStyle = PAPER_LIGHT; c.fillRect(-52, -95, 104, 95);
    c.lineWidth = 3; c.strokeStyle = ST.ink; c.fillStyle = ST.ink;
    c.strokeRect(-48, -48, 96, 48); c.strokeRect(-52, -60, 16, 60); c.strokeRect(36, -60, 16, 60);
    c.beginPath(); c.moveTo(-20, -48); c.lineTo(0, -60); c.lineTo(20, -48); c.stroke();
    for (let x = -30; x <= 30; x += 10) { c.beginPath(); c.moveTo(x, -38); c.lineTo(x, -8); c.lineWidth = 1.4; c.stroke(); } c.lineWidth = 3;
    c.beginPath(); c.arc(0, -60, 17, Math.PI, 0); c.stroke(); for (let x = -12; x <= 12; x += 6) { c.beginPath(); c.moveTo(x, -60); c.lineTo(x * 0.5, -76); c.lineWidth = 1.2; c.stroke(); }
  },
  tower(c) {        // a tall needle with a ball near the top
    c.fillStyle = PAPER_LIGHT; c.beginPath(); c.rect(-15, -104, 30, 104); c.fill();
    c.lineWidth = 3; c.strokeStyle = ST.ink; c.fillStyle = ST.ink;
    c.beginPath(); c.moveTo(-9, 0); c.lineTo(-3, -50); c.lineTo(3, -50); c.lineTo(9, 0); c.closePath(); c.stroke();
    c.beginPath(); c.moveTo(0, -4); c.lineTo(0, -48); c.lineWidth = 1.2; c.stroke();
    c.beginPath(); c.arc(0, -61, 11, 0, TAU); c.lineWidth = 3; c.stroke();
    c.save(); c.beginPath(); c.arc(0, -61, 11, 0, TAU); c.clip(); for (let x = -12; x < 12; x += 3) { c.beginPath(); c.moveTo(x, -73); c.lineTo(x + 8, -49); c.lineWidth = 1; c.stroke(); } c.restore();
    c.fillRect(-11, -63, 22, 3.5); c.beginPath(); c.moveTo(0, -72); c.lineTo(0, -103); c.lineWidth = 2.6; c.stroke();
    for (let y = -98; y < -74; y += 7) { c.fillRect(-2.2, y, 4.4, 3.5); }
  },
  airport(c) {      // a curved terminal and a small plane over the field
    c.fillStyle = PAPER_LIGHT; c.fillRect(-55, -80, 110, 80);
    c.lineWidth = 3; c.strokeStyle = ST.ink; c.fillStyle = ST.ink;
    c.beginPath(); c.arc(0, 30, 70, Math.PI * 1.17, Math.PI * 1.83); c.lineWidth = 9; c.stroke(); c.lineWidth = 3;
    c.beginPath(); c.arc(0, 30, 58, Math.PI * 1.2, Math.PI * 1.8); c.stroke();
    c.save(); c.translate(0, -58); c.rotate(-0.35); c.beginPath();
    c.moveTo(-26, 0); c.lineTo(20, -2); c.quadraticCurveTo(28, 0, 20, 2); c.lineTo(-26, 2); c.closePath(); c.fill();
    c.beginPath(); c.moveTo(-2, 0); c.lineTo(-12, -17); c.lineTo(-6, -17); c.lineTo(8, 0); c.lineTo(-6, 17); c.lineTo(-12, 17); c.closePath(); c.fill();
    c.beginPath(); c.moveTo(-24, 0); c.lineTo(-30, -8); c.lineTo(-27, -8); c.lineTo(-19, 0); c.lineTo(-27, 8); c.lineTo(-30, 8); c.closePath(); c.fill(); c.restore();
    for (let x = -40; x <= 40; x += 16) { c.beginPath(); c.moveTo(x, -4); c.lineTo(x + 8, -4); c.lineWidth = 2; c.stroke(); }
  },
  booth(c) {        // a small guard hut on sandbags with a sign on a pole
    c.fillStyle = PAPER_LIGHT; c.fillRect(-36, -96, 72, 96);
    c.lineWidth = 3; c.strokeStyle = ST.ink; c.fillStyle = ST.ink;
    for (let i = 0; i < 3; i++) for (let j = 0; j < 4 - (i % 2); j++) { c.beginPath(); c.ellipse(-24 + j * 16 + (i % 2) * 8, -5 - i * 8, 8, 4, 0, 0, TAU); c.stroke(); }
    c.strokeRect(-18, -62, 36, 34); c.strokeRect(-11, -55, 22, 12); c.beginPath(); c.moveTo(-23, -62); c.lineTo(0, -72); c.lineTo(23, -62); c.closePath(); c.fill();
    c.beginPath(); c.moveTo(28, -28); c.lineTo(28, -92); c.lineWidth = 2.4; c.stroke(); c.strokeRect(14, -94, 28, 14);
  },
  watchtower(c) {   // a round tower with a lookout box on top
    c.fillStyle = PAPER_LIGHT; c.fillRect(-20, -100, 40, 100);
    c.lineWidth = 3; c.strokeStyle = ST.ink; c.fillStyle = ST.ink;
    c.strokeRect(-7, -62, 14, 62); c.beginPath(); c.moveTo(-17, -62); c.lineTo(17, -62); c.lineTo(14, -84); c.lineTo(-14, -84); c.closePath(); c.stroke();
    c.fillRect(-12, -78, 24, 8); c.beginPath(); c.moveTo(-18, -84); c.lineTo(18, -84); c.lineTo(0, -97); c.closePath(); c.fill();
  },
};
function drawLandmark(it, t, cam, a) {
  const fn = LANDMARKS[it.icon] || LANDMARKS.gate, p = posOf(it, cam), u = clamp((t - it.t) / 0.4, 0, 1);
  const sz = (it.size || 52) * U * (u < 1 ? backOut(u, 1.8) : 1), sc = sz / 100;
  ctx.save(); ctx.globalAlpha = a * clamp(u * 2.5, 0, 1); ctx.translate(p[0], p[1]); ctx.scale(sc, sc);
  ctx.lineJoin = "round"; ctx.lineCap = "round"; fn(ctx);
  ctx.restore();
  if (it.label) {
    ctx.save(); ctx.globalAlpha = a * clamp(u * 2, 0, 1); const fs = (it.label_size || 24) * U;
    ctx.font = font("italic 400", fs, F.sea); ctx.textAlign = "center"; ctx.textBaseline = "top";
    const lx = p[0] + (it.label_dx || 0) * U, ly = p[1] + 5 * U + (it.label_dy || 0) * U;
    ctx.lineJoin = "round"; ctx.strokeStyle = "rgba(241,238,231,0.92)"; ctx.lineWidth = 5 * U; ctx.strokeText(it.label, lx, ly);
    ctx.fillStyle = ST.ink; ctx.fillText(it.label, lx, ly); ctx.restore();
  }
}
// night: the map darkens like a print inked for night, with fine level lines, and a small moon
function drawNight(it, t, cam, a) {
  const u = easeInOut((t - it.t) / (it.dur || 1.4)) * a * (it.strength != null ? it.strength : 1);
  if (u <= 0) return;
  ctx.save(); ctx.globalCompositeOperation = "multiply"; ctx.fillStyle = "rgba(112,118,138," + (0.32 * u).toFixed(3) + ")"; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = "source-over"; ctx.strokeStyle = "rgba(24,26,36," + (0.1 * u).toFixed(3) + ")"; ctx.lineWidth = 1 * U; ctx.beginPath();
  const sp = 6 * U, oy = ((cam.y * cam.k) % sp + sp) % sp; for (let y = oy; y < H; y += sp) { ctx.moveTo(0, y); ctx.lineTo(W, y); } ctx.stroke();
  if (it.moon !== false) {
    const m = it.moon || [0.93, 0.13], mx = m[0] * W, my = m[1] * H, r = (it.moon_size || 42) * U;
    ctx.globalAlpha = clamp(u * 1.4, 0, 1);
    const moon = new Path2D(); moon.arc(mx, my, r, 0, TAU); const bite = new Path2D(); bite.arc(mx + r * 0.55, my - r * 0.25, r * 0.9, 0, TAU);
    ctx.save(); ctx.clip(moon); ctx.fillStyle = "#efe9d8"; ctx.fillRect(mx - r, my - r, r * 2, r * 2); ctx.fillStyle = "rgba(60,64,80,0.95)"; ctx.fill(bite); ctx.restore();
    ctx.save(); ctx.clip(moon); ctx.strokeStyle = "rgba(30,28,24,0.55)"; ctx.lineWidth = 1 * U; ctx.beginPath();
    for (let y = my - r; y < my + r; y += 3.2 * U) { ctx.moveTo(mx - r, y); ctx.lineTo(mx + r, y); } ctx.stroke(); ctx.restore();
    ctx.strokeStyle = ST.ink; ctx.lineWidth = 2 * U; ctx.beginPath(); ctx.arc(mx, my, r, 0, TAU); ctx.stroke();
    ctx.fillStyle = "#efe9d8"; const r2 = rng(it._seed);
    for (let i = 0; i < 7; i++) { const sx = mx - r * 4 + r2() * r * 5, sy = my - r * 1.2 + r2() * r * 3, ss = (1.6 + r2() * 1.6) * U;
      ctx.beginPath(); for (let k = 0; k < 8; k++) { const ang = k * Math.PI / 4, rr_ = k % 2 ? ss * 0.4 : ss * 1.6; ctx.lineTo(sx + Math.cos(ang) * rr_, sy + Math.sin(ang) * rr_); } ctx.closePath(); ctx.fill(); }
  }
  ctx.restore();
}
// a stream of small walking figures along a path (people crossing), drawn in ink with a paper edge
function drawStream(it, t, cam, a) {
  const P = (it.points || [it.from, it.to]).map(q => toScreen(q[0], q[1], cam));
  const pts = P.length === 2 ? curvePts(P[0], P[1], it.bend != null ? it.bend : 0.1, 60) : P;
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const tot = L[L.length - 1]; if (!tot) return;
  const at = d => { let i = 1; while (i < L.length - 1 && L[i] < d) i++; const f = (d - L[i - 1]) / ((L[i] - L[i - 1]) || 1);
    return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f, Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])]; };
  ctx.save(); ctx.globalAlpha = a;
  if (it.path !== false) { const u = easeInOut((t - it.t) / 0.6); ctx.strokeStyle = ST.ink; ctx.setLineDash([9 * U, 7 * U]); ctx.lineWidth = 2.2 * U; ctx.lineCap = "round"; strokePts(partial(pts, u)); ctx.setLineDash([]); }
  const n = it.n || 24, per = it.every || 3.2, sc = (it.size || 1) * U, r = rng(it._seed), el = t - it.t;
  for (let i = 0; i < n; i++) {
    const start = i * per / n, jit = (r() - 0.5) * 2, spd = 0.85 + r() * 0.3, ph = r();
    if (el < start) continue;
    const f = ((el - start) / per * spd) % 1, q = at(f * tot), nx = -Math.sin(q[2]), ny = Math.cos(q[2]);
    const x = q[0] + nx * jit * 9 * sc, y = q[1] + ny * jit * 9 * sc, fa = clamp(Math.min(f, 1 - f) * 10, 0, 1), step = Math.sin((el * 7 + ph * 6) ) * 2.2 * sc;
    ctx.globalAlpha = a * fa; ctx.lineCap = "round";
    for (const pass of [0, 1]) {
      ctx.strokeStyle = pass ? ST.ink : "rgba(241,238,231,0.95)"; ctx.fillStyle = ctx.strokeStyle; const ex = pass ? 0 : 1.6 * sc;
      ctx.lineWidth = 2.4 * sc + ex * 2; ctx.beginPath(); ctx.moveTo(x, y - 12 * sc); ctx.lineTo(x, y - 5 * sc); ctx.moveTo(x, y - 5 * sc); ctx.lineTo(x - step, y); ctx.moveTo(x, y - 5 * sc); ctx.lineTo(x + step, y); ctx.stroke();
      ctx.beginPath(); ctx.arc(x, y - 15 * sc, 3 * sc + ex, 0, TAU); ctx.fill();
    }
  }
  ctx.restore();
}

// a measured line between two places (like a dimension line), drawn on, with its tag riding on it
function drawMeasure(it, t, cam, a) {
  const p0 = toScreen(it.from[0], it.from[1], cam), p1 = toScreen(it.to[0], it.to[1], cam);
  const pts = it.bend ? curvePts(p0, p1, it.bend, 50) : [p0, p1];
  const u = easeInOut((t - it.t) / (it.dur || 1.2)), part = partial(pts, u), w = (it.width || 3.2) * U;
  const dx = p1[0] - p0[0], dy = p1[1] - p0[1], l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l, cap = 13 * U;
  ctx.save(); ctx.globalAlpha = a; ctx.lineCap = "round"; ctx.strokeStyle = it.color === "red" ? RED : ST.ink;
  ctx.save(); ctx.globalAlpha = a * 0.55; ctx.strokeStyle = "rgba(241,238,231,1)"; ctx.lineWidth = w * 3.2; strokePts(part); ctx.restore();
  penStroke(part, w, it._seed, { nib: u < 1 });
  ctx.lineWidth = w * 0.9; ctx.beginPath(); ctx.moveTo(p0[0] - nx * cap, p0[1] - ny * cap); ctx.lineTo(p0[0] + nx * cap, p0[1] + ny * cap); ctx.stroke();
  if (u >= 0.99) { ctx.beginPath(); ctx.moveTo(p1[0] - nx * cap, p1[1] - ny * cap); ctx.lineTo(p1[0] + nx * cap, p1[1] + ny * cap); ctx.stroke(); }
  ctx.restore();
  if (it.label && u > 0.05) {
    const side = it.label_side || 1, sgn = side * (ny > 0 ? -1 : 1), px_ = (it.size || 30) * U;
    ctx.save(); ctx.font = font("600", px_, F.tag); ctx.letterSpacing = (0.06 * px_) + "px";
    const tw = ctx.measureText(String(it.label).toUpperCase()).width + 22 * U, th = px_ * 1.55; ctx.restore();
    // the tag rides to "rest" along the line; when the camera moves and that spot leaves the frame (or sits under the
    // caption card), it slides along the line toward the far end so it stays readable
    const fits = (c) => c[0] - tw / 2 > 20 * U && c[0] + tw / 2 < W - 20 * U && c[1] - th / 2 > 20 * U && c[1] + th / 2 < H - 20 * U &&
      !(c[0] - tw / 2 < CAP.x + CAP.w + 10 * U && c[1] - th / 2 < CAP.y + CAP.h + 10 * U);
    const at = (f) => { const q = partial(pts, f), h = q[q.length - 1]; return [h[0] + nx * 36 * U * sgn, h[1] + ny * 36 * U * sgn]; };
    let f = Math.min(u, it.rest != null ? it.rest : 0.5), c = at(f);
    while (!fits(c) && f < Math.min(u, 0.97)) { f = Math.min(f + 0.02, Math.min(u, 0.97)); c = at(f); }
    let ang = Math.atan2(dy, dx) / D2R; if (ang > 90) ang -= 180; if (ang < -90) ang += 180;
    yTag(it.label, c[0], c[1], it.size || 30, a, it.label_rot != null ? it.label_rot : clamp(ang, -25, 25));
  }
}
// rings pulsing out from a place (a signal, an alarm, a crowd)
function drawPulse(it, t, cam, a) {
  const p = posOf(it, cam), el = t - it.t, per = it.every || 1.5, n = it.n || 3, R = (it.r || 90) * U;
  ctx.save(); ctx.lineWidth = (it.width || 3) * U; ctx.strokeStyle = it.color === "red" ? RED : ST.ink;
  for (let i = 0; i < n; i++) { const ph = el / per - i / n; if (ph < 0) continue; const f = ph % 1;
    ctx.globalAlpha = a * (1 - f) * clamp(el * 4, 0, 1) * 0.9; ctx.beginPath(); ctx.ellipse(p[0], p[1], R * (0.15 + 0.85 * f), R * (0.15 + 0.85 * f) * (it.flat || 0.8), 0, 0, TAU); ctx.stroke(); }
  ctx.globalAlpha = a; ctx.fillStyle = it.color === "red" ? RED : ST.ink; ctx.beginPath(); ctx.arc(p[0], p[1], 5 * U, 0, TAU); ctx.fill();
  ctx.restore();
}
// a bar on a paper strip that fills while the voice speaks: a timeline, a split of a total, or a counter
function drawBar(it, t, cam, a) {
  const segs = it.segments || [{ value: it.value != null ? it.value : 1 }], tot = segs.reduce((q, sg) => q + sg.value, 0), max = it.max || tot;
  const bw = (it.width || 760) * U, bh = (it.height || 34) * U, padX = 28 * U, labH = (it.title ? 50 : 0) * U, botH = (it.segments && it.segments.some(q => q.label) ? 56 : 14) * U;
  const endH = (it.ends ? 44 : 0) * U, cw = bw + padX * 2, ch = bh + labH + botH + endH + 40 * U;
  const c = posOf(it, cam), x0 = c[0] - cw / 2, y0 = c[1] - ch / 2;
  const ui = easeOut((t - it.t) / 0.3), u = easeInOut((t - it.t - 0.25) / (it.dur || 1.6));
  if (ui <= 0) return;
  ctx.save(); ctx.globalAlpha = a * ui; ctx.translate(x0, y0 + (1 - ui) * 16 * U); ctx.rotate((it.rot || 0) * D2R);
  const card = it._card || (it._card = tornRect(cw, ch, it._seed, 2.4));
  shadowed(ctx, () => paperFill(ctx, card, PAPER_CARD), 10, 4, 0.28);
  if (it.tape !== false && ST.tape !== false) tape(ctx, 18 * U, 4 * U, 70 * U, 24 * U, -30, it._seed + 1);
  if (it.title) { ctx.font = font("600", (it.title_size || 30) * U, F.tag); ctx.letterSpacing = (1.4 * U) + "px"; ctx.fillStyle = "#1b1712"; ctx.textBaseline = "middle"; ctx.fillText(String(it.title).toUpperCase(), padX, 32 * U); ctx.letterSpacing = "0px"; }
  const bx = padX, by = 20 * U + labH + endH;
  // ticks above the bar, drawn on with the fill
  if (it.ticks) { ctx.strokeStyle = ST.ink; ctx.lineWidth = 1.6 * U; ctx.beginPath();
    for (let i = 0; i <= it.ticks; i++) { const f = i / it.ticks; if (f > u + 1e-6 && i) break; const big = it.tick_every && i % it.tick_every === 0; const tx = bx + bw * f;
      ctx.moveTo(tx, by - (big ? 12 : 7) * U); ctx.lineTo(tx, by); } ctx.stroke(); }
  // segments fill left to right
  let acc = 0; const fillTo = u * tot;
  for (let i = 0; i < segs.length; i++) {
    const sg = segs[i], sx = bx + bw * acc / max, full = Math.max(bw * sg.value / max, sg.value > 0 ? (sg.min || 3) * U : 0), part = clamp((fillTo - acc) / sg.value, 0, 1), sw = full * part;
    if (sw > 0) { ctx.fillStyle = sg.style === "grey" ? "#b9b2a4" : sg.style === "ink" ? ST.ink : sg.style === "red" ? RED : ST.yellow; ctx.fillRect(sx, by, sw, bh);
      if (sg.style !== "ink") { ctx.save(); ctx.beginPath(); ctx.rect(sx, by, sw, bh); ctx.clip(); ctx.strokeStyle = "rgba(45,32,10,0.45)"; ctx.lineWidth = 1 * U; ctx.beginPath();
        for (let d = sx - bh; d < sx + sw; d += 5 * U) { ctx.moveTo(d, by + bh); ctx.lineTo(d + bh, by); } ctx.stroke(); ctx.restore(); } }
    if (i) { ctx.strokeStyle = ST.ink; ctx.lineWidth = 2 * U; ctx.beginPath(); ctx.moveTo(sx, by - 4 * U); ctx.lineTo(sx, by + bh + 4 * U); ctx.stroke(); }
    if (sg.label && part > 0) { ctx.save(); ctx.globalAlpha *= clamp(part * 3, 0, 1); ctx.font = font("600", (it.label_size || 30) * U, F.tag); ctx.letterSpacing = (0.8 * U) + "px";
      ctx.fillStyle = "#1b1712"; ctx.textBaseline = "top"; ctx.textAlign = sg.align || (i === segs.length - 1 && segs.length > 1 ? "right" : "left");
      ctx.fillText(String(sg.label).toUpperCase(), ctx.textAlign === "right" ? sx + full : sx, by + bh + 10 * U); ctx.restore(); }
    acc += sg.value;
  }
  ctx.strokeStyle = ST.ink; penStroke([[bx, by], [bx + bw, by], [bx + bw, by + bh], [bx, by + bh], [bx, by]], 2.2 * U, it._seed + 2, {});
  if (it.ends) { ctx.font = font("600", (it.ends_size || 30) * U, F.tag); ctx.fillStyle = "#1b1712"; ctx.textBaseline = "bottom";
    ctx.textAlign = "left"; ctx.fillText(String(it.ends[0]).toUpperCase(), bx, by - 15 * U); ctx.textAlign = "right"; ctx.fillText(String(it.ends[1]).toUpperCase(), bx + bw, by - 15 * U); ctx.textAlign = "left"; }
  if (it.counter) { const hx = bx + bw * Math.min(u * tot, max) / max; ctx.restore();
    // with a title the number sits at the right end of the title row; without one it rides on the fill
    let gx = hx;
    if (it.title) { ctx.save(); ctx.font = font("600", (it.counter.size || 34) * U, F.tag); ctx.letterSpacing = (0.06 * (it.counter.size || 34) * U) + "px";
      gx = bx + bw + 8 * U - (ctx.measureText(countText(it.counter, 1).toUpperCase()).width + 22 * U) / 2; ctx.restore(); }
    const g = it.title ? new DOMPoint(gx, 30 * U) : new DOMPoint(hx, by - (it.ends ? 82 : 30) * U); const m = new DOMMatrix().translateSelf(x0, y0 + (1 - ui) * 16 * U).rotateSelf(it.rot || 0).transformPoint(g);
    yTag(countText(it.counter, u), m.x, m.y, it.counter.size || 34, a * ui); return; }
  ctx.restore();
}
// a marker line struck through something on screen (a wrong word)
function drawStrike(it, t, cam, a) {
  const c = posOf(it, cam), w = (it.width || 600) * U, u = easeOut((t - it.t) / (it.dur || 0.35)), u2 = easeOut((t - it.t - 0.18) / (it.dur || 0.35));
  ctx.save(); ctx.globalAlpha = a * 0.92; ctx.translate(c[0], c[1]); ctx.rotate((it.rot != null ? it.rot : -4) * D2R); ctx.strokeStyle = it.color === "ink" ? ST.ink : RED; ctx.lineCap = "round";
  const th = (it.thick || 11) * U;
  if (u > 0) penStroke(partial([[-w / 2, 2 * U], [w / 2, -3 * U]], u), th, it._seed, { nib: u < 1, vary: 0.35 });
  if (it.double !== false && u2 > 0) penStroke(partial([[w / 2 - 10 * U, 9 * U], [-w / 2 + 14 * U, 14 * U]], u2), th * 0.7, it._seed + 1, { nib: u2 < 1, vary: 0.35 });
  ctx.restore();
}

// the caption card (top left), typed as the words are said
const CAP = (function () {
  const w = (VERT ? 760 : 562) * U, h = (VERT ? 250 : 245) * U, x = (VERT ? 160 : 48) * U, y = (VERT ? 150 : 45) * U;
  return { x, y, w, h, path: tornRect(w, h, 991, 3.2) };
})();
function drawCaption(t) {
  if (S.caption === false) return;
  let cur = null, n = 0;
  for (const c of S.captions) { if (c.t <= t) { cur = c; n = c.n; } }
  const appear = S.captions.length ? S.captions[0].t - 0.25 : 0;
  if (t < appear) return;
  const u0 = easeOut((t - appear) / 0.3);
  ctx.save(); ctx.globalAlpha = u0; ctx.translate(CAP.x, CAP.y - (1 - u0) * 20 * U);
  shadowed(ctx, () => paperFill(ctx, CAP.path, PAPER_CARD), 14, 5, 0.3);
  if (ST.tape !== false) tape(ctx, CAP.w - 34 * U, 6 * U, 104 * U, 32 * U, 28, 4141);
  // the FIG. tag
  const fig = "FIG. " + String(n).padStart(2, "0");
  ctx.font = font("600", 21 * U, F.tag); ctx.letterSpacing = (1.2 * U) + "px";
  const fw = ctx.measureText(fig).width + 20 * U, tagP = CAP.tagPath || (CAP.tagPath = tornRect(122 * U, 32 * U, 555, 1.3));
  ctx.save(); ctx.translate(2 * U, 12 * U); ctx.scale(fw / (122 * U), 1); ctx.fillStyle = ST.tag; ctx.fill(tagP); ctx.restore();
  ctx.fillStyle = "#1b1712"; ctx.textBaseline = "middle"; ctx.fillText(fig, 12 * U, 29 * U);
  ctx.letterSpacing = "0px";
  if (cur) {
    // typed text: each segment starts at its own time
    let shown = "";
    for (const seg of cur.segs) { if (t < seg.t) break; const k = Math.floor((t - seg.t) * (cur.cps || 26)); shown += seg.text.slice(0, Math.max(0, k)); if (k < seg.text.length) break; }
    let px_ = (VERT ? 78 : 74) * U;
    ctx.font = font("450", px_, F.caption); ctx.fillStyle = "#191613"; ctx.textBaseline = "alphabetic";
    const paras = cur.segs.map(sg => sg.text.trim());
    let lines = []; paras.forEach(pp => lines.push(...wrap(pp, CAP.w - 70 * U, px_)));
    if (lines.length > 2) { px_ *= 0.78; ctx.font = font("450", px_, F.caption); lines = []; paras.forEach(pp => lines.push(...wrap(pp, CAP.w - 70 * U, px_))); }
    let y = (lines.length > 2 ? 108 : 126) * U;
    const lh = px_ * 1.1;
    for (let k = 0; k < paras.length; k++) {
      const sg = cur.segs[k]; if (t < sg.t) break;
      let left = Math.floor((t - sg.t) * (cur.cps || 26)), off = 0;
      for (const ln of wrap(paras[k], CAP.w - 70 * U, px_)) {
        // key words: a yellow marker bar sweeps in behind them as they are typed
        for (const hl of (sg.hl || [])) {
          const s0 = clamp(hl[0] - off, 0, ln.length), e0 = clamp(Math.min(hl[1] - off, left), 0, ln.length);
          if (e0 > s0) { const xa = 32 * U + ctx.measureText(ln.slice(0, s0)).width - 6 * U, xb = 32 * U + ctx.measureText(ln.slice(0, e0)).width + 6 * U;
            ctx.save(); ctx.fillStyle = ST.tag; ctx.globalAlpha *= 0.95; ctx.beginPath(); ctx.moveTo(xa, y - px_ * 0.72); ctx.lineTo(xb + 4 * U, y - px_ * 0.76); ctx.lineTo(xb, y + px_ * 0.16); ctx.lineTo(xa - 3 * U, y + px_ * 0.2); ctx.closePath(); ctx.fill(); ctx.restore(); ctx.fillStyle = "#191613"; }
        }
        if (left > 0) ctx.fillText(ln.slice(0, left), 32 * U, y);
        left -= ln.length; off += ln.length; y += lh;
      }
    }
    if (cur.note && t >= cur.noteT) {
      ctx.font = font("400", 52 * U, F.note); const k = clamp((t - cur.noteT) / 0.5, 0, 1);
      ctx.save(); ctx.beginPath(); ctx.rect(20 * U, y - 60 * U, (CAP.w) * k, 100 * U); ctx.clip(); ctx.rotate(1.5 * D2R); ctx.fillText(cur.note, 34 * U, y + 4 * U); ctx.restore();
    }
  }
  ctx.restore();
}
function wrap(text, maxW, px_) {
  const words = text.split(" "), out = []; let ln = "";
  for (const w of words) { const tryL = ln ? ln + " " + w : w; if (ctx.measureText(tryL).width > maxW && ln) { out.push(ln + " "); ln = w; } else ln = tryL; }
  if (ln) out.push(ln);
  return out;
}

function drawCompass(it, t, cam, a) {
  const p = posOf(it, cam), R = (it.size || 70) * U, u = easeOut(clamp((t - it.t) / 0.6, 0, 1));
  ctx.save(); ctx.globalAlpha = a * u * 0.85; ctx.translate(p[0], p[1]); ctx.rotate((1 - u) * -0.6);
  ctx.strokeStyle = ST.ink; ctx.fillStyle = ST.ink; ctx.lineWidth = 1.2 * U;
  ctx.beginPath(); ctx.arc(0, 0, R * 0.62, 0, TAU); ctx.stroke(); ctx.beginPath(); ctx.arc(0, 0, R * 0.56, 0, TAU); ctx.stroke();
  for (let i = 0; i < 8; i++) { const ang = i * TAU / 8, L = i % 2 ? R * 0.55 : R, w = i % 2 ? R * 0.07 : R * 0.11;
    const c = Math.cos(ang - Math.PI / 2), s_ = Math.sin(ang - Math.PI / 2), nx = -s_, ny = c;
    ctx.beginPath(); ctx.moveTo(c * L, s_ * L); ctx.lineTo(nx * w, ny * w); ctx.lineTo(0, 0); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(c * L, s_ * L); ctx.lineTo(-nx * w, -ny * w); ctx.lineTo(0, 0); ctx.closePath(); ctx.stroke(); }
  ctx.font = font("400", R * 0.3, F.label); ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText("N", 0, -R * 1.18);
  ctx.restore();
}
function drawCallout(it, t, cam, a) {
  const target = it.pos ? toScreen(it.pos[0], it.pos[1], cam) : screenFrac(it.screen);
  const off = it.offset || [140, -120], px_ = (it.size || 56) * U, txt = String(it.text).toUpperCase(), lines = txt.split("\n");
  ctx.save(); ctx.font = font("400", px_, F.note); ctx.letterSpacing = (0.03 * px_) + "px";
  const tw = Math.max(...lines.map(l => ctx.measureText(l).width)), th = px_ * 1.05 * lines.length;
  let c = it.text_at ? screenFrac(it.text_at) : [target[0] + off[0] * U, target[1] + off[1] * U];
  c = keepIn(c, tw / 2, th / 2);
  // the leader starts at the edge of the words nearest the place
  const dx = target[0] - c[0], dy = target[1] - c[1], sx = Math.abs(dx) > 1e-3 ? (tw / 2 + 14 * U) / Math.abs(dx) : 1e9, sy = Math.abs(dy) > 1e-3 ? (th / 2 + 10 * U) / Math.abs(dy) : 1e9, f = Math.min(sx, sy, 0.9);
  const start = [c[0] + dx * f, c[1] + dy * f], end = [target[0] - dx * 0.02, target[1] - dy * 0.02];
  const ul = easeInOut((t - it.t) / (it.dur || 0.5)), pts = partial(curvePts(start, end, it.bend != null ? it.bend : 0.22, 40), ul);
  ctx.globalAlpha = a; ctx.strokeStyle = ST.ink; ctx.fillStyle = ST.ink;
  penStroke(pts, (it.width || 2.6) * U, it._seed, { nib: ul < 1, vary: 0.5 });
  if (ul >= 1) { if (it.arrow === false) { ctx.beginPath(); ctx.arc(end[0], end[1], 4.5 * U, 0, TAU); ctx.fill(); } else { ctx.lineWidth = (it.width || 2.6) * U; arrowHead(end, pts[Math.max(0, pts.length - 5)], 18 * U); } }
  // then the words are written on, left to right
  const t2 = it.t + (it.dur || 0.5) * 0.6, total = lines.reduce((q, l) => q + l.length, 0), shown0 = clamp((t - t2) / clamp(total * 0.05, 0.3, 1.0), 0, 1) * total;
  let shown = shown0; ctx.translate(c[0], c[1]); ctx.rotate((it.rot != null ? it.rot : -3) * D2R); ctx.textBaseline = "middle"; ctx.textAlign = "left";
  lines.forEach((ln, i) => { const yy = (i - (lines.length - 1) / 2) * px_ * 1.05, lw = ctx.measureText(ln).width, frac = clamp(shown / Math.max(1, ln.length), 0, 1); shown -= ln.length;
    if (frac <= 0) return; ctx.save(); ctx.beginPath(); ctx.rect(-tw / 2 - 10, yy - px_, (lw + 20) * frac, px_ * 2); ctx.clip(); ctx.fillText(ln, -tw / 2 + (tw - lw) / 2, yy); ctx.restore(); });
  ctx.restore();
}
// a strip of clear tape over a paper piece (drawn after the piece, in its own coordinates)
function tape(c, x, y, w, h, rot, seed) {
  const r = rng(seed), n = 7, pts = [];
  for (let i = 0; i <= n; i++) pts.push([(i % 2 ? 2.2 : 0) * U + r() * 1.2 * U, h * i / n]);
  for (let i = n; i >= 0; i--) pts.push([w - (i % 2 ? 2.2 : 0) * U - r() * 1.2 * U, h * i / n]);
  const q = new Path2D(); pts.forEach((v, i) => i ? q.lineTo(v[0], v[1]) : q.moveTo(v[0], v[1])); q.closePath();
  c.save(); c.translate(x, y); c.rotate(rot * D2R); c.translate(-w / 2, -h / 2);
  c.save(); c.shadowColor = "rgba(30,20,5,0.16)"; c.shadowBlur = 3 * U; c.shadowOffsetY = 1 * U; c.fillStyle = "rgba(238,231,208,0.55)"; c.fill(q); c.restore();
  c.save(); c.clip(q); c.strokeStyle = "rgba(255,255,250,0.35)"; c.lineWidth = 1 * U;
  for (let i = 0; i < 4; i++) { const yy = h * (0.18 + r() * 0.64); c.beginPath(); c.moveTo(0, yy); c.lineTo(w, yy + (r() - 0.5) * 2 * U); c.stroke(); }
  c.strokeStyle = "rgba(120,100,60,0.18)"; c.lineWidth = 0.8 * U; c.stroke(q); c.restore();
  c.restore();
}
const DRAW = { landmark: drawLandmark, night: drawNight, stream: drawStream, flow: drawStream, measure: drawMeasure, pulse: drawPulse, bar: drawBar, strike: drawStrike, callout: drawCallout, compass: drawCompass, fill: drawFill, line: drawLine, route: drawRoute, circle: drawCircle, marker: drawMarker, tag: drawTag, note: drawNote,
               ransom: drawRansom, clipping: drawClipping, icon: drawIcon };

// ---------------------------------------------------------------- one frame
let lastCamKey = "";
function frame(t) {
  const cam = camAt(t);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.letterSpacing = "0px";
  ctx.drawImage(paperC, 0, 0);
  const key = cam.x.toFixed(9) + "," + cam.y.toFixed(9) + "," + cam.k.toFixed(4);
  if (key !== lastCamKey) { inkLayer(cam); lastCamKey = key; }
  if (ST.bleed !== 0) { ctx.save(); ctx.filter = "blur(" + (1.1 * U).toFixed(2) + "px)"; ctx.globalAlpha = 0.3 * (ST.bleed == null ? 1 : ST.bleed); ctx.drawImage(inkC, 0, 0); ctx.restore(); }
  ctx.drawImage(inkC, 0, 0);
  for (const it of ITEMS) if (it.type === "fill") { const a = life(it, t); if (a >= 0) drawFill(it, t, cam, a); }
  graticule(cam);
  coastAndBorders(cam);
  for (const it of ITEMS) if (it.type === "line" || it.type === "route") { const a = life(it, t); if (a >= 0) DRAW[it.type](it, t, cam, a); }
  for (const lb of (S.labels || [])) drawLabel(lb, t, cam);
  for (const it of ITEMS) { if (it.type === "fill" || it.type === "line" || it.type === "route") continue;
    const a = life(it, t); if (a >= 0) { ctx.save(); ctx.letterSpacing = "0px"; DRAW[it.type](it, t, cam, a); ctx.restore(); } }
  drawCaption(t);
  if (ST.vignette) { const g = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.hypot(W, H) * 0.62);
    g.addColorStop(0, "rgba(70,55,30,0)"); g.addColorStop(1, "rgba(70,55,30," + ST.vignette + ")"); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); }
}
window.TOTAL = S.duration;
window.setT = function (t) { frame(t); return true; };
window.__cam = camAt;
})();
