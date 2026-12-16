// paper.js : cut-paper drawing toolkit (canvas 2D, units = centimetres, y up)
export const PXCM = 56;
// Hand lettering. The look must not hang on one system font, so this is a stack of casual hand-lettered faces that look alike:
// Segoe Print (Windows), Bradley Hand and Chalkboard SE (macOS, iOS), Comic Neue and Patrick Hand (often on Linux), Comic Sans MS, then any cursive face.
// Every letter is also drawn on its own with a small wobble and turn, and every line is fitted to its width, so the layout holds with any of them.
export const FONT = '"Segoe Print","Bradley Hand","Chalkboard SE","Comic Neue","Patrick Hand","Comic Sans MS",cursive';

export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function hashStr(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }

export function hex2rgb(h) { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); const n = parseInt(h, 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
export function mix(c1, c2, t) { const a = hex2rgb(c1), b = hex2rgb(c2); return '#' + [0, 1, 2].map(i => Math.round(a[i] + (b[i] - a[i]) * t).toString(16).padStart(2, '0')).join(''); }
export const lighten = (c, t) => mix(c, '#fff8ea', t);
export const darken = (c, t) => mix(c, '#2a1810', t);

// ---------- grain: one noise texture, used as colour overlay and as bump map ----------
let _grain = null;
export function grain() {
  if (_grain) return _grain;
  const S = 512, r = mulberry32(771234);
  const lat = n => { const a = new Float32Array(n * n); for (let i = 0; i < n * n; i++) a[i] = r(); return a; };
  const L1 = lat(6), L2 = lat(24), L3 = lat(96);
  const samp = (L, n, u, v) => {
    const x = u * n, y = v * n, x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0;
    const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
    const g = (i, j) => L[(((j % n) + n) % n) * n + (((i % n) + n) % n)];
    return (g(x0, y0) * (1 - sx) + g(x0 + 1, y0) * sx) * (1 - sy) + (g(x0, y0 + 1) * (1 - sx) + g(x0 + 1, y0 + 1) * sx) * sy;
  };
  const h = new Float32Array(S * S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const u = x / S, v = y / S;
    h[y * S + x] = 0.5 + (samp(L1, 6, u, v) - 0.5) * 0.09 + (samp(L2, 24, u, v) - 0.5) * 0.08 + (samp(L3, 96, u, v) - 0.5) * 0.18 + (r() - 0.5) * 0.30;
  }
  for (let k = 0; k < 1100; k++) { // paper fibres
    let x = r() * S, y = r() * S; const ang = r() * Math.PI * 2, len = 5 + r() * 20, amp = (r() < 0.55 ? -1 : 1) * (0.06 + r() * 0.10);
    const dx = Math.cos(ang), dy = Math.sin(ang), bend = (r() - 0.5) * 0.08;
    for (let i = 0; i < len; i++) {
      const xi = ((Math.round(x + dx * i + bend * i * i * -dy) % S) + S) % S, yi = ((Math.round(y + dy * i + bend * i * i * dx) % S) + S) % S;
      const f = Math.sin(Math.PI * i / len); h[yi * S + xi] += amp * f; h[yi * S + ((xi + 1) % S)] += amp * f * 0.5;
    }
  }
  const mk = () => { const c = document.createElement('canvas'); c.width = c.height = S; return c; };
  const gray = mk(), over = mk();
  const gx = gray.getContext('2d'), ox = over.getContext('2d');
  const gd = gx.createImageData(S, S), od = ox.createImageData(S, S);
  for (let i = 0; i < S * S; i++) {
    const v = Math.max(0, Math.min(1, h[i])), d = v - 0.5;
    gd.data[i * 4] = gd.data[i * 4 + 1] = gd.data[i * 4 + 2] = Math.round(v * 255); gd.data[i * 4 + 3] = 255;
    if (d < 0) { od.data[i * 4] = 52; od.data[i * 4 + 1] = 30; od.data[i * 4 + 2] = 16; } else { od.data[i * 4] = 255; od.data[i * 4 + 1] = 250; od.data[i * 4 + 2] = 236; }
    od.data[i * 4 + 3] = Math.round(Math.min(1, Math.abs(d) * 2.0) * 0.28 * 255);
  }
  gx.putImageData(gd, 0, 0); ox.putImageData(od, 0, 0);
  _grain = { gray, over, S };
  return _grain;
}

// ---------- geometry helpers (arrays of [x,y]) ----------
export function curve(pts, seg = 6) {
  const out = [], n = pts.length;
  for (let i = 0; i < n - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(n - 1, i + 2)];
    for (let j = 0; j < seg; j++) {
      const t = j / seg, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map(k => 0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)));
    }
  }
  out.push(pts[n - 1].slice());
  return out;
}
export function rectPts(x, y, w, h) { return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]; }
export function ellPts(cx, cy, rx, ry, n = 26, a0 = 0, a1 = Math.PI * 2) { const o = []; const full = Math.abs(a1 - a0 - Math.PI * 2) < 1e-6; const m = full ? n : n + 1; for (let i = 0; i < m; i++) { const a = a0 + (a1 - a0) * i / n; o.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]); } return o; }
// arch: rectangle with a round (k=1) or pointed (k>1) top
export function archPts(x, y, w, h, k = 1, n = 12) {
  const o = [[x, y], [x + w, y]], r = w / 2, sy = y + h - r * k;
  for (let i = 0; i <= n; i++) { const a = Math.PI * i / n; let px = x + r + Math.cos(a) * r, py = sy + Math.sin(a) * r * k; if (k > 1) { const t = Math.abs(Math.cos(a)); py = sy + (1 - Math.pow(t, 1.35)) * r * k; } o.push([px, py]); }
  return o;
}
export function blobPts(cx, cy, rx, ry, r, irr = 0.14, n = 15) { const o = []; const a0 = r() * 6.28; for (let i = 0; i < n; i++) { const a = a0 + Math.PI * 2 * i / n, f = 1 + (r() - 0.5) * 2 * irr; o.push([cx + Math.cos(a) * rx * f, cy + Math.sin(a) * ry * f]); } return o; }
export function cloudPts(cx, cy, w, h, r, n = 5) {
  const yb = cy - h / 2, bumps = [];
  for (let i = 0; i < n; i++) { const t = (i + 0.5) / n; const rad = h * (0.36 + 0.30 * Math.sin(Math.PI * t) + (r() - 0.5) * 0.10); const bx = cx - w / 2 + rad * 0.92 + (w - rad * 1.84) * t; bumps.push([bx, yb + rad * 0.70, rad]); }
  const pts = [], N = 52;
  for (let i = 0; i <= N; i++) { const x = cx - w / 2 + w * i / N; let y = yb; for (const b of bumps) { const d = x - b[0]; if (Math.abs(d) < b[2]) y = Math.max(y, b[1] + Math.sqrt(b[2] * b[2] - d * d)); } pts.push([x, y]); }
  return pts;
}
// leaf along a direction: pointed ellipse with droop; notch>0 gives a torn banana-leaf edge
export function leafPts(x0, y0, ang, len, wid, droop = 0, notch = 0, r = null) {
  const L = [], R = [], N = 12, ca = Math.cos(ang), sa = Math.sin(ang);
  for (let i = 0; i <= N; i++) {
    const t = i / N, cx = x0 + len * t * ca, cy = y0 + len * t * sa - droop * t * t;
    const tx = len * ca, ty = len * sa - 2 * droop * t, tl = Math.hypot(tx, ty), nx = -ty / tl, ny = tx / tl;
    let w = wid * 0.5 * Math.pow(Math.sin(Math.PI * Math.min(1, t * 0.94 + 0.03)), 0.75);
    const wl = (notch && i % 2 && r) ? w * (1 - notch * (0.5 + r() * 0.5)) : w, wr = (notch && i % 2 === 0 && r) ? w * (1 - notch * (0.5 + r() * 0.5)) : w;
    L.push([cx + nx * wl, cy + ny * wl]); R.push([cx - nx * wr, cy - ny * wr]);
  }
  return L.concat(R.reverse());
}

// ---------- Paper: one layer's canvas ----------
export class Paper {
  constructor(w, h, seed, px = PXCM) {
    this.w = w; this.h = h; this.px = px;
    const c = document.createElement('canvas'); c.width = Math.max(4, Math.round(w * px)); c.height = Math.max(4, Math.round(h * px));
    this.c = c; const x = c.getContext('2d'); this.x = x;
    x.setTransform(px, 0, 0, -px, 0, c.height); x.lineJoin = 'round'; x.lineCap = 'round';
    this.r = mulberry32(seed >>> 0);
  }
  rnd(a = 1, b) { return b === undefined ? this.r() * a : a + this.r() * (b - a); }
  pick(arr) { return arr[Math.floor(this.r() * arr.length) % arr.length]; }
  _path(pts, jit) {
    const P = new Path2D(), r = this.r; let q = pts;
    if (jit > 0) {
      q = []; const n = pts.length;
      for (let i = 0; i < n; i++) {
        const a = pts[i], b = pts[(i + 1) % n];
        q.push([a[0] + (r() - 0.5) * 2 * jit, a[1] + (r() - 0.5) * 2 * jit]);
        const d = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (d > 2.4) { const k = Math.floor(d / 1.7); for (let j = 1; j <= k; j++) { const t = j / (k + 1); q.push([a[0] + (b[0] - a[0]) * t + (r() - 0.5) * jit * 1.5, a[1] + (b[1] - a[1]) * t + (r() - 0.5) * jit * 1.5]); } }
      }
    }
    P.moveTo(q[0][0], q[0][1]); for (let i = 1; i < q.length; i++) P.lineTo(q[i][0], q[i][1]); P.closePath();
    return P;
  }
  // one glued paper piece: soft shadow under it, tonal gradient, light cut rim
  poly(pts, col, o = {}) {
    const x = this.x, px = this.px, jit = o.jit ?? 0.03;
    const P = this._path(pts, jit);
    if (o.holes) for (const hp of o.holes) P.addPath(this._path(hp, jit));
    const sh = o.sh ?? 0.30;
    x.save();
    if (sh > 0) { x.shadowColor = `rgba(34,16,8,${sh})`; x.shadowBlur = (o.sb ?? 0.085) * px; x.shadowOffsetX = (o.sx ?? 0.05) * px; x.shadowOffsetY = (o.sy ?? 0.07) * px; }
    x.fillStyle = col; x.fill(P, 'evenodd'); x.restore();
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const q of pts) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); }
    x.save(); x.clip(P, 'evenodd');
    const gr = o.grad ?? 0.09;
    if (gr > 0) { const g = x.createLinearGradient(x0, y1, x1, y0); g.addColorStop(0, `rgba(255,250,235,${gr})`); g.addColorStop(1, `rgba(40,20,10,${gr * 0.9})`); x.fillStyle = g; x.fillRect(x0 - 1, y0 - 1, x1 - x0 + 2, y1 - y0 + 2); }
    const rim = (o.rim ?? 0.04) * 1.2; // the light core of the paper shows where it is cut
    if (rim > 0) { x.lineWidth = rim * 2; x.strokeStyle = o.rimCol ?? lighten(col, 0.62); x.stroke(P); }
    x.restore();
    return this;
  }
  rect(x, y, w, h, col, o) { return this.poly(rectPts(x, y, w, h), col, o); }
  circ(cx, cy, r, col, o = {}) { return this.poly(ellPts(cx, cy, r, r, o.n ?? Math.max(10, Math.min(34, Math.round(r * 14)))), col, { jit: Math.min(0.03, r * 0.05), ...o }); }
  ell(cx, cy, rx, ry, col, o = {}) { return this.poly(ellPts(cx, cy, rx, ry, o.n ?? 24), col, { jit: 0.02, ...o }); }
  arch(x, y, w, h, col, o = {}) { return this.poly(archPts(x, y, w, h, o.k ?? 1), col, { jit: 0.015, ...o }); }
  // band from a curve down to the bottom of the sheet; ctrl x should run past both sides
  ridge(ctrl, col, o = {}) { const c = o.raw ? ctrl : curve(ctrl, o.seg ?? 6); const yb = o.yb ?? -0.6; return this.poly([[c[0][0], yb], ...c, [c[c.length - 1][0], yb]], col, { jit: 0.035, ...o }); }
  // thin strip between two points
  line(x1, y1, x2, y2, w, col, o = {}) { const dx = x2 - x1, dy = y2 - y1, l = Math.hypot(dx, dy) || 1, nx = -dy / l * w / 2, ny = dx / l * w / 2; return this.poly([[x1 + nx, y1 + ny], [x2 + nx, y2 + ny], [x2 - nx, y2 - ny], [x1 - nx, y1 - ny]], col, { jit: 0, rim: 0, sh: 0.18, grad: 0, ...o }); }
  // a true hole through the paper, with the light cut rim around it
  cut(pts, o = {}) {
    const x = this.x, P = this._path(pts, o.jit ?? 0.02);
    x.save(); x.lineWidth = (o.rim ?? 0.05) * 2; x.strokeStyle = o.rimCol ?? 'rgba(255,248,232,0.8)'; x.stroke(P);
    x.globalCompositeOperation = 'destination-out'; x.fillStyle = '#000'; x.fill(P); x.restore();
    return this;
  }
  // upright text (hand-lettered: every letter gets a small wobble)
  // cx, y (baseline) and size are in cm; drawn in pixel space so the font is rasterised at its real size
  text(str, cx, y, size, col, o = {}) {
    const x = this.x, r = this.r, px = this.px, S = size * px;
    x.save(); x.setTransform(1, 0, 0, 1, 0, 0);
    x.font = `${o.weight ?? 700} ${S}px ${o.font ?? FONT}`; x.textBaseline = 'alphabetic'; x.lineJoin = 'round';
    const ls = (o.ls ?? 0) * S; let total = 0; const ws = []; for (const ch of str) { const w = x.measureText(ch).width + ls; ws.push(w); total += w; }
    let k = 1; if (o.maxW && total > o.maxW * px) k = o.maxW * px / total;
    let px0 = cx * px - total * k / 2; const Y = this.c.height - y * px; let i = 0;
    for (const ch of str) {
      const w = ws[i] * k; x.save(); x.translate(px0 + w / 2, Y + (r() - 0.5) * S * (o.wob ?? 0.05)); x.scale(k, k); x.rotate((r() - 0.5) * (o.rot ?? 0.07));
      if (o.shadow) { x.shadowColor = `rgba(20,10,6,${o.shadow})`; x.shadowBlur = 0.1 * px; x.shadowOffsetX = 0.07 * px; x.shadowOffsetY = 0.09 * px; }
      if (o.stroke) { x.lineWidth = o.stroke * S; x.strokeStyle = o.strokeCol ?? col; x.strokeText(ch, -(ws[i] - ls) / 2, 0); x.shadowColor = 'rgba(0,0,0,0)'; }
      x.fillStyle = col; x.fillText(ch, -(ws[i] - ls) / 2, 0); x.restore(); px0 += w; i++;
    }
    x.restore(); return total * k / px;
  }
  // width of a line in cm, measured the way text() sets it
  measure(str, size, o = {}) { const x = this.x, S = size * this.px; x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.font = `${o.weight ?? 700} ${S}px ${o.font ?? FONT}`; let w = 0; for (const ch of str) w += x.measureText(ch).width + (o.ls ?? 0) * S; x.restore(); return w / this.px; }
  // run fn with drawing clipped to a shape
  clip(pts, fn) { const x = this.x; x.save(); x.clip(this._path(pts, 0)); fn(); x.restore(); return this; }
  // grain over everything that is paper, soft darkening toward the hinge
  finish(o = {}) {
    const x = this.x, c = this.c; x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-atop';
    const g = grain(), pat = x.createPattern(g.over, 'repeat'); pat.setTransform(new DOMMatrix([0.6, 0, 0, 0.6, 0, 0])); const ox = Math.floor(this.r() * 512), oy = Math.floor(this.r() * 512);
    x.translate(-ox, -oy); x.fillStyle = pat; x.globalAlpha = o.grain ?? 1; x.fillRect(ox, oy, c.width, c.height); x.translate(ox, oy); x.globalAlpha = 1;
    const ao = o.ao ?? 0.2;
    if (ao > 0) { const gh = Math.min(c.height, (o.aoH ?? 2.4) * this.px); const gr = x.createLinearGradient(0, c.height - gh, 0, c.height); gr.addColorStop(0, 'rgba(30,15,10,0)'); gr.addColorStop(1, `rgba(30,15,10,${ao})`); x.fillStyle = gr; x.fillRect(0, c.height - gh, c.width, gh); }
    x.restore(); return c;
  }
}

// ---------- reusable paper elements ----------
const SKIN = ['#EDBE98', '#D9A074', '#B97D56', '#8E5B3E', '#F2CFAE'];
function tf(x, y, s, flip) { const f = flip ? -1 : 1; return a => a.map(q => [x + f * q[0] * s, y + q[1] * s]); }

export const E = {
  cloud(p, cx, cy, w, h, col = '#ffffff', o = {}) {
    p.poly(cloudPts(cx, cy, w, h, p.r, o.n ?? 5), col, { rim: 0.05, jit: 0.012, sh: 0.26, ...o });
    if (o.two) p.poly(cloudPts(cx - w * 0.1, cy - h * 0.16, w * 0.62, h * 0.56, p.r, 4), o.two, { rim: 0.04, jit: 0.012, sh: 0.16 });
  },
  sun(p, cx, cy, r, col, o = {}) {
    const n = o.rays ?? 12, st = []; for (let i = 0; i < n * 2; i++) { const a = Math.PI * i / n, rr = i % 2 ? r * 1.12 : r * (o.len ?? 1.62); st.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); }
    p.poly(st, o.rayCol ?? mix(col, '#F39A2B', 0.5), { rim: 0.04, jit: 0.02 }); p.circ(cx, cy, r, col, { rim: 0.05 }); p.circ(cx, cy, r * 0.68, lighten(col, 0.35), { rim: 0.03, sh: 0.14 });
  },
  pine(p, x, y, h, col, o = {}) {
    const w = h * (o.wide ?? 0.52); p.rect(x - h * 0.035, y, h * 0.07, h * 0.3, o.trunk ?? '#6B4A33', { rim: 0.015, sh: 0.15 });
    for (let i = 0; i < 4; i++) { const by = y + h * (0.12 + 0.19 * i), tw = w * (1 - 0.19 * i), th = h * (0.40 - 0.035 * i); p.poly([[x - tw / 2, by], [x + tw / 2, by], [x + tw * 0.1, by + th * 0.6], [x, by + th], [x - tw * 0.1, by + th * 0.6]], i % 2 ? lighten(col, 0.1) : col, { rim: 0.03, sh: 0.24 }); }
  },
  tree(p, x, y, h, col, o = {}) {
    const tw = h * 0.055; p.poly([[x - tw, y], [x + tw, y], [x + tw * 0.6, y + h * 0.55], [x - tw * 0.6, y + h * 0.55]], o.trunk ?? '#6B4A33', { rim: 0.015, sh: 0.15 });
    const R = h * (o.wide ?? 0.3), c2 = o.col2 ?? lighten(col, 0.14), c3 = o.col3 ?? darken(col, 0.12);
    p.poly(blobPts(x + R * 0.55, y + h * 0.52, R * 0.78, R * 0.7, p.r), c3, { rim: 0.03 }); p.poly(blobPts(x - R * 0.6, y + h * 0.5, R * 0.75, R * 0.68, p.r), col, { rim: 0.03 });
    p.poly(blobPts(x, y + h * 0.68, R, R * 0.92, p.r), col, { rim: 0.035 }); p.poly(blobPts(x - R * 0.22, y + h * 0.8, R * 0.6, R * 0.52, p.r), c2, { rim: 0.03, sh: 0.2 });
  },
  cypress(p, x, y, h, col, o = {}) {
    const w = h * (o.wide ?? 0.2); p.rect(x - w * 0.09, y, w * 0.18, h * 0.12, '#5E4330', { rim: 0.01, sh: 0.12 });
    p.poly(curve([[x - 0.16 * w, y + 0.06 * h], [x - 0.5 * w, y + 0.22 * h], [x - 0.44 * w, y + 0.55 * h], [x - 0.24 * w, y + 0.84 * h], [x, y + h], [x + 0.24 * w, y + 0.84 * h], [x + 0.44 * w, y + 0.55 * h], [x + 0.5 * w, y + 0.22 * h], [x + 0.16 * w, y + 0.06 * h]], 4), col, { rim: 0.035 });
    p.poly([[x - 0.34 * w, y + 0.22 * h], [x - 0.32 * w, y + 0.52 * h], [x - 0.16 * w, y + 0.82 * h], [x - 0.03 * w, y + 0.92 * h], [x - 0.1 * w, y + 0.52 * h], [x - 0.12 * w, y + 0.2 * h]], o.col2 ?? lighten(col, 0.16), { rim: 0.02, sh: 0.12 });
  },
  umbrella(p, x, y, h, col, o = {}) { // Roman stone pine
    const lean = o.lean ?? 0, tw = h * 0.035, tx = x + lean, ty = y + h * 0.78, tr = o.trunk ?? '#7A5238';
    p.poly([[x - tw, y], [x + tw, y], [tx + tw * 0.7, ty], [tx - tw * 0.7, ty]], tr, { rim: 0.02, sh: 0.2 });
    for (const [dx, dy] of [[-0.2, 0.1], [0.22, 0.09], [-0.09, 0.14], [0.1, 0.14]]) p.line(tx, ty - h * 0.06, tx + dx * h, ty + dy * h * 0.6, tw * 1.1, tr);
    const cw = h * (o.wide ?? 0.62), ch = h * 0.24;
    p.poly(cloudPts(tx, ty + ch * 0.42, cw, ch, p.r, 6), darken(col, 0.1), { rim: 0.04 }); p.poly(cloudPts(tx - cw * 0.08, ty + ch * 0.6, cw * 0.72, ch * 0.72, p.r, 5), col, { rim: 0.035, sh: 0.2 });
    p.poly(cloudPts(tx - cw * 0.16, ty + ch * 0.82, cw * 0.4, ch * 0.42, p.r, 4), lighten(col, 0.16), { rim: 0.03, sh: 0.14 });
  },
  palm(p, x, y, h, col, o = {}) {
    const lean = o.lean ?? h * 0.12, tw = h * 0.035, tx = x + lean, ty = y + h * 0.74, c = curve([[x, y], [x + lean * 0.35, y + h * 0.3], [x + lean * 0.8, y + h * 0.58], [tx, ty]], 5);
    const L = c.map((q, i) => [q[0] - tw * (1 - 0.35 * i / c.length), q[1]]), R = c.map((q, i) => [q[0] + tw * (1 - 0.35 * i / c.length), q[1]]).reverse();
    p.poly(L.concat(R), o.trunk ?? '#8A6242', { rim: 0.02, sh: 0.2, jit: 0.015 });
    const n = o.n ?? 7, len = h * (o.frond ?? 0.36);
    for (let i = 0; i < n; i++) { const a = Math.PI * (1.08 - 1.16 * i / (n - 1)), l = len * (0.82 + 0.3 * Math.sin(Math.PI * i / (n - 1))); p.poly(leafPts(tx, ty, a, l, l * 0.3, l * (0.55 - 0.3 * Math.sin(Math.PI * i / (n - 1))), 0.28, p.r), i % 2 ? col : (o.col2 ?? lighten(col, 0.14)), { rim: 0.025, sh: 0.22, jit: 0.01 }); }
    p.circ(tx, ty, h * 0.03, '#7A5238', { rim: 0, sh: 0.1 });
  },
  leaf(p, x, y, ang, len, wid, col, o = {}) {
    p.poly(leafPts(x, y, ang, len, wid, o.droop ?? 0, o.notch ?? 0, p.r), col, { rim: 0.035, jit: 0.012, ...o });
    if (o.rib !== 0) { const d = o.droop ?? 0; p.line(x, y, x + len * 0.86 * Math.cos(ang), y + len * 0.86 * Math.sin(ang) - d * 0.74, Math.max(0.035, wid * 0.045), o.rib ?? lighten(col, 0.3), { sh: 0 }); }
  },
  bush(p, x, y, w, h, col, o = {}) { p.poly(cloudPts(x, y + h / 2, w, h, p.r, o.n ?? 5), col, { rim: 0.035, jit: 0.015, ...o }); if (o.two) p.poly(cloudPts(x - w * 0.12, y + h * 0.42, w * 0.55, h * 0.6, p.r, 4), o.two, { rim: 0.03, sh: 0.15, jit: 0.015 }); },
  grass(p, x, y, w, h, col, o = {}) { const n = o.n ?? Math.max(3, Math.round(w / 0.32)), pts = [[x, y - 0.2]]; for (let i = 0; i < n; i++) { const bx = x + w * i / n, bw = w / n; pts.push([bx + bw * 0.5 + (p.r() - 0.5) * bw * 1.4, y + h * (0.55 + p.r() * 0.45)]); pts.push([bx + bw, y + h * 0.12 * p.r()]); } pts.push([x + w, y - 0.2]); p.poly(pts, col, { rim: 0.02, jit: 0, sh: 0.2, ...o }); },
  flower(p, x, y, r, col, o = {}) { const n = o.n ?? 5; for (let i = 0; i < n; i++) { const a = Math.PI * 2 * i / n + (o.a0 ?? 0.3); p.circ(x + Math.cos(a) * r * 0.62, y + Math.sin(a) * r * 0.62, r * 0.48, col, { rim: 0.02, sh: 0.16, n: 8 }); } p.circ(x, y, r * 0.36, o.c2 ?? '#FFD24A', { rim: 0.015, sh: 0.1, n: 8 }); },
  rock(p, x, y, w, h, col, o = {}) { p.poly([[x - w / 2, y - 0.2], [x - w * 0.46, y + h * 0.5], [x - w * 0.2, y + h * 0.95], [x + w * 0.18, y + h], [x + w * 0.45, y + h * 0.6], [x + w / 2, y - 0.2]], col, { rim: 0.035, jit: 0.05, ...o }); p.poly([[x - w * 0.36, y + h * 0.45], [x - w * 0.16, y + h * 0.84], [x + w * 0.1, y + h * 0.88], [x - w * 0.05, y + h * 0.5]], lighten(col, 0.16), { rim: 0.02, sh: 0.1, jit: 0.03 }); },
  bird(p, cx, cy, w, col, o = {}) { const s = w / 2; p.poly([[-1, 0.12], [-0.55, 0.46], [-0.12, 0.14], [0, 0.24], [0.12, 0.14], [0.55, 0.46], [1, 0.12], [0.5, 0.24], [0.12, -0.08], [0, -0.2], [-0.12, -0.08], [-0.5, 0.24]].map(q => [cx + q[0] * s, cy + q[1] * s]), col, { rim: 0.02, jit: 0.006, sh: 0.2, ...o }); },
  person(p, x, y, h, o = {}) {
    const s = h / 10, T = tf(x, y, s, o.flip), skin = o.skin ?? p.pick(SKIN), top = o.top ?? '#D9482F', bot = o.bot ?? '#3B4A6B', hair = o.hair ?? '#3A2A22', S = { rim: 0.02, sh: 0.2, jit: 0.008 };
    if (o.pack) p.poly(T([[-2.5, 4.4], [-1.0, 4.4], [-1.0, 7.9], [-2.3, 7.7]]), o.pack, S);
    if (!o.long) { p.poly(T([[-1.1, 0], [-0.12, 0], [-0.08, 4.4], [-1.15, 4.4]]), bot, S); p.poly(T([[0.12, 0], [1.1, 0], [1.15, 4.4], [0.08, 4.4]]), bot, S); p.poly(T([[-1.25, 0], [0.0, 0], [0.0, 0.45], [-1.25, 0.45]]), '#3A2A22', { ...S, rim: 0 }); p.poly(T([[0.05, 0], [1.4, 0], [1.4, 0.45], [0.05, 0.45]]), '#3A2A22', { ...S, rim: 0 }); }
    const bw = o.long ? 1.95 : 1.5, by = o.long ? 0 : 3.9;
    p.poly(T([[-bw, by], [bw, by], [1.3, 7.9], [-1.3, 7.9]]), top, { ...S, rim: 0.025 });
    if (o.sash) p.poly(T([[-1.3, 7.9], [-0.5, 7.9], [bw * 0.9, by + 1.2], [bw * 0.7, by + 0.2], [-1.45, 6.2]]), o.sash, S);
    if (o.arm === 'up') p.poly(T([[0.9, 7.6], [1.5, 7.2], [3.3, 9.9], [2.7, 10.3]]), top, S); else if (o.arm === 'out') { p.poly(T([[0.9, 7.7], [1.2, 6.9], [4.0, 7.3], [3.9, 8.0]]), top, S); p.poly(T([[-0.9, 7.7], [-1.2, 6.9], [-4.0, 7.3], [-3.9, 8.0]]), top, S); }
    else if (o.arm === 'cam') { p.poly(T([[0.9, 7.5], [1.4, 6.9], [2.7, 8.3], [2.2, 8.8]]), top, S); p.poly(T([[1.9, 8.2], [3.3, 8.2], [3.3, 9.2], [1.9, 9.2]]), '#33363C', S); }
    else p.poly(T([[1.0, 7.6], [1.6, 7.4], [1.9, 4.4], [1.3, 4.3]]), darken(top, 0.12), S);
    p.poly(T([[-0.35, 7.7], [0.35, 7.7], [0.35, 8.3], [-0.35, 8.3]]), skin, { ...S, rim: 0 });
    p.circ(x, y + 9.0 * s, 1.08 * s, skin, { rim: 0.02, sh: 0.18, n: 12 });
    if (o.hat === 'brim') { p.poly(T([[-1.9, 9.45], [1.9, 9.45], [1.9, 9.8], [-1.9, 9.8]]), o.hatCol ?? '#E9D2A0', S); p.poly(T([[-1.0, 9.75], [1.0, 9.75], [0.8, 10.7], [-0.8, 10.7]]), o.hatCol ?? '#E9D2A0', S); }
    else if (o.hat === 'cap') p.poly(T([[-1.1, 9.3], [1.9, 9.3], [1.9, 9.6], [1.05, 9.7], [0.8, 10.3], [-0.8, 10.3], [-1.1, 9.8]]), o.hatCol ?? '#D9482F', S);
    else if (o.hat === 'chullo') { p.poly(T([[-1.15, 9.2], [1.15, 9.2], [0.7, 10.6], [0, 11.1], [-0.7, 10.6]]), o.hatCol ?? '#D5493A', S); p.poly(T([[-1.25, 9.2], [-0.8, 9.2], [-1.2, 7.7], [-1.5, 7.9]]), o.hatCol ?? '#D5493A', S); p.poly(T([[0.8, 9.2], [1.25, 9.2], [1.5, 7.9], [1.2, 7.7]]), o.hatCol ?? '#D5493A', S); }
    else if (o.hat === 'scarf') { p.poly(T([[-1.25, 8.5], [-1.2, 9.9], [0, 10.35], [1.2, 9.9], [1.25, 8.5], [0.75, 9.35], [-0.75, 9.35]]), o.hatCol ?? '#fff', S); p.poly(T([[-1.2, 8.7], [-0.7, 8.6], [-1.0, 6.4], [-1.6, 6.7]]), o.hatCol ?? '#fff', S); }
    else if (o.hat === 'turban') p.poly(T([[-1.2, 9.25], [1.2, 9.25], [1.25, 10.1], [0.5, 10.7], [-0.6, 10.65], [-1.25, 10.0]]), o.hatCol ?? '#F39A3A', S);
    else p.poly(T([[-1.12, 9.1], [-1.05, 10.0], [0, 10.35], [1.05, 10.0], [1.12, 9.1], [0.7, 9.75], [-0.7, 9.75]]), hair, { ...S, rim: 0.01 });
  },
  llama(p, x, y, h, col, o = {}) {
    const s = h / 10, T = tf(x, y, s, o.flip), S = { rim: 0.03, sh: 0.22, jit: 0.02 }, dk = darken(col, 0.18);
    for (const lx of [-2.75, 1.85]) p.poly(T([[lx - 0.3, 0], [lx + 0.3, 0], [lx + 0.36, 3.8], [lx - 0.36, 3.8]]), dk, S);
    p.poly(T([[-3.9, 5.9], [-3.3, 6.3], [-3.5, 4.3], [-4.0, 4.5]]), col, S);
    p.poly(T([[-3.3, 3.5], [-3.2, 5.7], [-1.6, 6.4], [1.2, 6.3], [2.3, 5.9], [2.7, 4.2], [2.3, 3.3], [-2.6, 3.1]]), col, S);
    for (const lx of [-1.75, 0.95]) p.poly(T([[lx - 0.3, 0], [lx + 0.3, 0], [lx + 0.36, 3.6], [lx - 0.36, 3.6]]), col, S);
    if (o.graze) { p.poly(T([[1.3, 5.6], [2.6, 5.2], [4.4, 2.3], [3.4, 1.7]]), col, S); p.poly(T([[3.2, 2.4], [4.6, 2.6], [5.5, 1.3], [5.1, 0.6], [3.6, 0.9]]), col, S); p.poly(T([[3.3, 2.3], [3.0, 3.3], [3.8, 2.6]]), dk, S); p.circ(...T([[4.55, 1.75]])[0], 0.16 * s, '#2a1a14', { rim: 0, sh: 0, n: 6 }); }
    else { p.poly(T([[1.2, 5.7], [2.6, 5.4], [3.05, 8.7], [1.9, 8.9]]), col, S); p.poly(T([[1.7, 8.3], [4.0, 8.2], [4.4, 8.9], [3.2, 9.7], [1.9, 9.6]]), col, S); p.poly(T([[1.95, 9.4], [2.2, 10.6], [2.6, 9.5]]), dk, S); p.poly(T([[2.7, 9.5], [3.0, 10.5], [3.3, 9.45]]), col, S); p.circ(...T([[3.3, 9.0]])[0], 0.17 * s, '#2a1a14', { rim: 0, sh: 0, n: 6 }); }
    if (o.blanket) { p.poly(T([[-1.7, 6.5], [0.9, 6.45], [1.05, 4.5], [-1.85, 4.5]]), o.blanket, S); p.poly(T([[-1.8, 5.75], [1.0, 5.7], [1.0, 5.3], [-1.8, 5.3]]), o.stripe ?? '#F2C14A', { ...S, sh: 0.08, rim: 0.012 }); p.poly(T([[-1.85, 4.95], [1.05, 4.95], [1.05, 4.6], [-1.85, 4.6]]), o.stripe2 ?? '#2E9C97', { ...S, sh: 0.08, rim: 0.012 }); }
  },
  camel(p, x, y, h, col, o = {}) {
    const s = h / 10, T = tf(x, y, s, o.flip), S = { rim: 0.03, sh: 0.22, jit: 0.015 }, dk = darken(col, 0.16);
    for (const lx of [-3.1, 2.9]) p.poly(T([[lx - 0.28, 0], [lx + 0.34, 0], [lx + 0.3, 2.3], [lx + 0.42, 4.6], [lx - 0.4, 4.6], [lx - 0.24, 2.3]]), dk, S);
    p.poly(T([[-4.0, 6.0], [-3.7, 6.2], [-4.2, 3.6], [-4.6, 3.7]]), dk, S);
    p.poly(T([[-4.0, 4.3], [-3.7, 6.3], [-2.0, 6.7], [-0.7, 8.4], [0.8, 8.5], [2.0, 6.8], [3.5, 6.4], [4.0, 4.7], [3.2, 3.9], [-3.3, 3.8]]), col, S);
    for (const lx of [-2.1, 2.0]) p.poly(T([[lx - 0.28, 0], [lx + 0.34, 0], [lx + 0.3, 2.3], [lx + 0.42, 4.4], [lx - 0.4, 4.4], [lx - 0.24, 2.3]]), col, S);
    p.poly(T([[3.1, 6.2], [4.3, 5.2], [6.0, 8.9], [5.0, 9.4]]), col, S);
    p.poly(T([[4.8, 9.0], [7.0, 8.5], [7.5, 9.1], [6.4, 10.0], [5.1, 10.0]]), col, S); p.poly(T([[5.1, 9.9], [5.2, 10.6], [5.6, 10.0]]), dk, S); p.circ(...T([[6.2, 9.35]])[0], 0.16 * s, '#2a1a14', { rim: 0, sh: 0, n: 6 });
    p.poly(T([[-2.1, 7.2], [2.2, 7.2], [2.6, 5.0], [-2.5, 5.0]]), o.blanket ?? '#C8402F', S); p.poly(T([[-2.4, 5.9], [2.5, 5.9], [2.55, 5.45], [-2.45, 5.45]]), o.stripe ?? '#F2C14A', { ...S, sh: 0.08, rim: 0.012 });
    for (let i = 0; i < 6; i++) p.poly(T([[-2.3 + i * 0.9, 5.0], [-1.95 + i * 0.9, 5.0], [-2.1 + i * 0.9, 4.3]]), o.stripe2 ?? '#2E9C97', { ...S, sh: 0.1, rim: 0 });
    if (o.rider) { const rs = s * 5.6; E.person(p, ...T([[0.1, 7.0]])[0], rs, { ...o.rider, long: true, flip: o.flip }); }
  },
  toucan(p, x, y, h, o = {}) {
    const s = h / 10, T = tf(x, y, s, o.flip), S = { rim: 0.025, sh: 0.22, jit: 0.012 };
    p.poly(T([[-0.9, 1.9], [0.3, 1.6], [-0.3, -2.4], [-1.5, -2.2]]), '#23262B', S);
    p.poly(T([[-1.6, 1.5], [-2.0, 4.5], [-1.2, 6.8], [0.4, 7.7], [1.6, 6.7], [1.8, 4.0], [0.8, 1.8], [-0.4, 0.9]]), o.body ?? '#23262B', S);
    p.poly(T([[0.2, 7.1], [1.55, 6.4], [1.65, 4.3], [0.7, 3.5], [0.0, 5.0]]), o.chest ?? '#FFF3C9', S);
    p.poly(T([[1.2, 7.1], [4.6, 7.5], [5.7, 6.5], [5.3, 5.4], [3.2, 5.2], [1.4, 5.9]]), o.beak ?? '#F5A623', S); p.poly(T([[4.4, 7.4], [5.7, 6.5], [5.3, 5.4], [4.4, 5.3]]), '#D9482F', { ...S, sh: 0.1 }); p.poly(T([[1.4, 6.9], [4.4, 7.25], [4.4, 6.75], [1.4, 6.45]]), '#FFD86B', { ...S, sh: 0.06, rim: 0.01 });
    p.circ(...T([[0.55, 6.75]])[0], 0.42 * s, '#7FD0E8', { rim: 0.012, sh: 0.1, n: 8 }); p.circ(...T([[0.6, 6.75]])[0], 0.19 * s, '#1b1b1b', { rim: 0, sh: 0, n: 6 });
  },
  pigeon(p, x, y, h, col, o = {}) { const s = h / 10, T = tf(x, y, s, o.flip), S = { rim: 0.015, sh: 0.2, jit: 0.006 }; p.poly(T([[-6, 3.2], [-2, 6], [3, 7], [5, 5], [3.5, 2], [-1, 1.5], [-7.5, 2.2]]), col, S); p.poly(T([[-3, 5], [1.5, 6.3], [2, 3.4], [-4.5, 3]]), darken(col, 0.18), { ...S, sh: 0.1 }); p.circ(...T([[4.6, 7.6]])[0], 2.0 * s, lighten(col, 0.1), { rim: 0.012, sh: 0.15, n: 9 }); p.poly(T([[6.3, 7.9], [8.2, 7.3], [6.4, 6.9]]), '#E8A23A', S); p.poly(T([[0.5, 0], [1.1, 0], [1.1, 1.8], [0.5, 1.8]]), '#C8603F', { ...S, rim: 0 }); },
  peacock(p, x, y, h, o = {}) {
    const s = h / 10, T = tf(x, y, s, o.flip), S = { rim: 0.025, sh: 0.22, jit: 0.012 }, g = o.tail ?? '#1F9A7A';
    p.poly(T(curve([[0.4, 5.6], [-1.6, 6.4], [-6.5, 5.0], [-10.2, 1.8], [-9.6, 0.3], [-5.5, 1.1], [-2, 2.5], [0.3, 3.3]], 4)), g, S);
    p.poly(T(curve([[0.2, 5.0], [-2.2, 5.3], [-6.4, 3.8], [-8.6, 1.6], [-5.5, 2.0], [-2, 3.2], [0.2, 3.8]], 4)), lighten(g, 0.18), { ...S, sh: 0.12 });
    for (const [ex, ey] of [[-2.6, 4.6], [-4.4, 4.0], [-6.2, 3.2], [-7.8, 2.2], [-3.4, 3.4], [-5.4, 2.6], [-8.8, 1.2]]) { const c = T([[ex, ey]])[0]; p.circ(c[0], c[1], 0.52 * s, '#F2C14A', { rim: 0.01, sh: 0.1, n: 8 }); p.circ(c[0], c[1], 0.3 * s, '#2456A6', { rim: 0, sh: 0, n: 7 }); }
    p.poly(T([[0.45, 0], [0.75, 0], [0.75, 3.2], [0.45, 3.2]]), '#8A6242', { ...S, rim: 0 }); p.poly(T([[1.0, 0], [1.3, 0], [1.3, 3.2], [1.0, 3.2]]), '#8A6242', { ...S, rim: 0 });
    p.poly(T([[0, 3], [-0.7, 5.2], [0.2, 6.7], [1.3, 6.3], [1.8, 4.3], [1.1, 3.0]]), o.body ?? '#2456A6', S); p.poly(T([[0.3, 6.2], [1.15, 6.3], [1.35, 8.9], [0.7, 9.2], [0.3, 8.6]]), o.body ?? '#2456A6', S);
    p.circ(...T([[1.05, 9.35]])[0], 0.6 * s, o.body ?? '#2456A6', { rim: 0.015, sh: 0.15, n: 9 }); p.poly(T([[1.55, 9.55], [2.4, 9.25], [1.55, 9.1]]), '#E8C06A', S);
    for (const dx of [-0.35, 0.05, 0.45]) { p.line(...T([[0.9, 9.8]])[0], ...T([[0.9 + dx * 1.4, 11.0]])[0], 0.05, '#2456A6', { sh: 0 }); p.circ(...T([[0.9 + dx * 1.4, 11.1]])[0], 0.2 * s, '#1F9A7A', { rim: 0, sh: 0.1, n: 6 }); }
    p.circ(...T([[1.2, 9.45]])[0], 0.13 * s, '#fff', { rim: 0, sh: 0, n: 6 });
  },
  cat(p, x, y, h, col, o = {}) { const s = h / 10, T = tf(x, y, s, o.flip), S = { rim: 0.02, sh: 0.2, jit: 0.01 }; p.poly(T(curve([[2.2, 0.4], [4.6, 1.2], [5.0, 3.6], [4.0, 4.6], [3.6, 3.0], [2.4, 1.6]], 3)), col, S); p.poly(T([[-2.2, 0], [2.6, 0], [2.4, 3.6], [1.2, 6.2], [-0.8, 6.4], [-2.0, 4.0]]), col, S); p.circ(...T([[-0.2, 7.4]])[0], 1.75 * s, col, { rim: 0.02, sh: 0.18, n: 10 }); p.poly(T([[-1.7, 8.2], [-1.5, 10], [-0.5, 8.9]]), col, S); p.poly(T([[0.2, 8.9], [1.2, 10], [1.4, 8.2]]), col, S); },
};
