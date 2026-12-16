// artkit.js : shared drawing helpers for layer art, and the library of small moving paper parts (ART.m_*).
// A book's own art files (art/*.js) import ART from here and add one function per layer: ART.<name> = (p, C, L) => { ... }.
import { E, curve, rectPts, ellPts, archPts, blobPts, cloudPts, leafPts, mix, lighten, darken } from './paper.js';

export const ART = {};
const DARK = '#3d2a20';

// ---------- shared helpers ----------
export function skyCard(p, col) {
  const W = p.w, H = p.h, r = 1.5, pts = [[0, 0], [W, 0], [W, H - r]];
  for (let i = 1; i <= 6; i++) { const a = Math.PI / 2 * i / 6; pts.push([W - r + Math.cos(a) * r, H - r + Math.sin(a) * r]); }
  for (let i = 1; i <= 6; i++) { const a = Math.PI / 2 + Math.PI / 2 * i / 6; pts.push([r + Math.cos(a) * r, H - r + Math.sin(a) * r]); }
  p.poly(pts, col, { sh: 0, rim: 0.05, jit: 0.008, grad: 0.06 });
}
export function band(p, y, amp, col, o = {}) { const n = o.n ?? 7, c = [], W = p.w; for (let i = 0; i <= n; i++) c.push([-0.6 + (W + 1.2) * i / n, y + (p.r() - 0.5) * 2 * amp]); return p.ridge(c, col, { sh: 0.2, ...o }); }
export function along(c, step, fn, start) { let dist = 0, next = start ?? step / 2; for (let i = 1; i < c.length; i++) { const a = c[i - 1], b = c[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]); while (next <= dist + d) { const t = (next - dist) / d; fn(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); next += step; } dist += d; } }
export function crestY(c, x) { for (let i = 1; i < c.length; i++) if (x <= c[i][0]) { const a = c[i - 1], b = c[i], t = (x - a[0]) / Math.max(1e-6, b[0] - a[0]); return a[1] + (b[1] - a[1]) * Math.max(0, Math.min(1, t)); } return c[c.length - 1][1]; }
export function stripAlong(p, c, th, col, o = {}) { const low = c.map(q => [q[0], q[1] - th]).reverse(); p.poly(c.concat(low), col, { rim: 0.025, jit: 0.006, sh: 0.22, ...o }); }
export function wall(p, c, th, col, o = {}) {
  stripAlong(p, c, th, col, { rim: 0.03, sh: 0.3 });
  const sc = c.map(q => [q[0], q[1] - th * 0.7]), sl = c.map(q => [q[0], q[1] - th]).reverse();
  p.poly(sc.concat(sl), o.shade ?? darken(col, 0.17), { rim: 0, sh: 0, jit: 0, grad: 0 });
  const mw = o.mw ?? th * 0.4, mh = o.mh ?? th * 0.34;
  along(c, mw * 1.9, (x, y) => p.rect(x - mw / 2, y - 0.03, mw, mh, col, { rim: 0.02, sh: 0.14, jit: 0.005 }));
}
export function tower(p, x, y, w, h, col, o = {}) {
  const dk = darken(col, 0.22), lt = lighten(col, 0.2), bh = h * 0.8, dc = o.dark ?? '#5a3d2b';
  p.poly([[x + w * 0.47, y], [x + w * 0.72, y + w * 0.06], [x + w * 0.66, y + bh + w * 0.05], [x + w * 0.43, y + bh]], dk, { rim: 0.02, sh: 0.2 });
  p.poly([[x - w * 0.5, y], [x + w * 0.5, y], [x + w * 0.45, y + bh], [x - w * 0.45, y + bh]], col, { rim: 0.035 });
  for (let i = 0; i < (o.bricks ?? 7); i++) { const bx = x - w * 0.38 + p.r() * w * 0.62, by = y + bh * (0.06 + 0.84 * p.r()); p.rect(bx, by, w * 0.15, Math.max(0.035, h * 0.016), dk, { rim: 0, sh: 0, jit: 0, grad: 0 }); }
  const nw = o.win ?? 3; for (let i = 0; i < nw; i++) { const wx = x - w * 0.28 + (w * 0.56) * (nw === 1 ? 0.5 : i / (nw - 1)); p.arch(wx - w * 0.075, y + bh * 0.5, w * 0.15, h * 0.2, dc, { rim: 0.015, sh: 0, grad: 0 }); }
  if (o.door) p.arch(x - w * 0.11, y, w * 0.22, h * 0.24, dc, { rim: 0.015, sh: 0, grad: 0 });
  p.poly([[x - w * 0.56, y + bh - 0.02], [x + w * 0.56, y + bh - 0.02], [x + w * 0.56, y + bh + h * 0.07], [x - w * 0.56, y + bh + h * 0.07]], lt, { rim: 0.03, sh: 0.3 });
  const n = o.merlons ?? 5, mw = w * 1.12 / (n * 2 - 1); for (let i = 0; i < n; i++) p.rect(x - w * 0.56 + i * 2 * mw, y + bh + h * 0.06, mw, h * 0.13, lt, { rim: 0.025, sh: 0.2, jit: 0.005 });
}
export function facets(p, list, col, o = {}) { for (const pts of list) p.poly(pts, col, { rim: 0.02, sh: 0.1, jit: 0.04, ...o }); }
export function tinyFolk(p, xs, y, h, cols) { xs.forEach((x, i) => E.person(p, x, y, h * (0.9 + 0.2 * p.r()), { top: cols[i % cols.length], bot: i % 2 ? '#3B4A6B' : '#5A4636', flip: i % 2 })); }
export function stepPts(cx, y0, baseW, tiers, th, inset, batter = 0.12) { const L = [], R = []; for (let i = 0; i < tiers; i++) { const w = baseW - 2 * inset * i, y = y0 + th * i; L.push([cx - w / 2, y], [cx - w / 2 + batter, y + th]); R.push([cx + w / 2, y], [cx + w / 2 - batter, y + th]); } return L.concat(R.reverse()); }

// ---------- moving paper parts (each is its own small sheet; put them in a layer's "mechs" list in book.json) ----------
const WIRE = '#8f8378';
ART.m_sun = (p, C, o) => { E.sun(p, p.w / 2, p.h / 2, p.w / 2 / 1.72, o.col ?? '#FFD24A', { rays: o.rays ?? 12, rayCol: o.rayCol }); };
ART.m_cloud = (p, C, o) => { const ch = o.ch ?? 2.0; p.line(p.w / 2, 0, p.w / 2, p.h - ch * 0.6, 0.05, WIRE, { sh: 0.1 }); E.cloud(p, p.w / 2, p.h - ch / 2 - 0.08, p.w - 0.3, ch, o.col ?? '#ffffff', { two: o.two ?? '#EAF2F4' }); };
ART.m_bird = (p, C, o) => { p.line(p.w / 2, 0, p.w / 2, p.h - 0.5, 0.04, WIRE, { sh: 0.1 }); E.bird(p, p.w / 2, p.h - 0.45, p.w - 0.3, o.col ?? '#3d3d44'); };
ART.m_flag = (p, C, o) => {
  const w = p.w, h = p.h, S = { rim: 0.025, sh: 0.2, jit: 0.006 };
  if (o.kind === 'tri') { for (let i = 0; i < 3; i++) p.rect(i * w / 3, 0.05, w / 3 + 0.01, h - 0.1, ['#3B9A5A', '#FBF7EC', '#D8432F'][i], { ...S, sh: i ? 0 : 0.2, rim: 0.012 }); }
  else if (o.kind === 'pennant') p.poly([[0, 0.05], [w - 0.05, h / 2], [0, h - 0.05]], o.col ?? '#D8432F', S);
  else { p.rect(0, 0.05, w - 0.05, h - 0.1, o.col ?? '#F4C542', S); p.rect(0, h * 0.4, w - 0.05, h * 0.2, o.col2 ?? '#D8432F', { rim: 0, sh: 0, jit: 0.004 }); }
};
ART.m_strip = (p, C, o) => {
  const w = p.w, h = p.h;
  if (o.kind === 'mist') { p.poly(cloudPts(w / 2, h / 2, w - 0.2, h - 0.2, p.r, 9), '#FBFDFB', { rim: 0.04, sh: 0.18, jit: 0.01 }); p.poly(cloudPts(w * 0.42, h * 0.38, w * 0.6, h * 0.5, p.r, 6), '#EDF4F1', { rim: 0.02, sh: 0.1, jit: 0.01 }); return; }
  const top = []; for (let i = 0; i <= 40; i++) { const x = -0.2 + (w + 0.4) * i / 40; top.push([x, h - 0.32 + 0.24 * Math.abs(Math.sin(i * Math.PI / 4))]); }
  p.poly([[-0.2, -0.4], ...top, [w + 0.2, -0.4]], o.col ?? '#3FA8A2', { rim: 0.04, sh: 0.2, jit: 0 });
  for (let i = 0; i < Math.floor(w / 1.1); i++) p.rect(0.3 + i * 1.1 + p.rnd(0, 0.3), p.rnd(0.15, h - 0.7), p.rnd(0.4, 0.8), 0.07, o.col2 ?? '#BFEDE4', { rim: 0, sh: 0, jit: 0.004, grad: 0 });
};
ART.m_camel = (p, C, o) => { E.camel(p, p.w * (o.flip ? 0.58 : 0.42), 0.05, o.ch ?? 5.2, o.col ?? '#D9A866', { rider: o.rider ? { top: o.riderTop ?? '#2E9C97', hat: 'scarf', hatCol: o.scarf ?? '#D8432F' } : null, flip: o.flip, blanket: o.blanket, stripe2: C.teal }); };
ART.m_llama = (p, C, o) => { E.llama(p, p.w * 0.45, 0.05, o.ch ?? 5.4, o.col ?? '#F3EBDD', { blanket: o.blanket ?? '#D5493A', flip: o.flip }); };
ART.m_toucan = (p, C, o) => { E.toucan(p, p.w * (o.flip ? 0.62 : 0.38), p.h * 0.26, p.h * 0.72, { flip: o.flip, body: o.body, chest: o.chest, beak: o.beak }); };
ART.m_peacock = (p, C, o) => { E.peacock(p, p.w * 0.82, 0.05, p.h * 0.84, {}); };
ART.m_pigeon = (p, C, o) => { E.pigeon(p, p.w * 0.5, 0.05, p.h * 0.9, o.col ?? '#8E97A6', { flip: o.flip }); };
ART.m_vespa = (p, C, o) => {
  const S = { rim: 0.025, sh: 0.22, jit: 0.008 }, c = o.col ?? '#7FCFC0';
  p.circ(0.75, 0.55, 0.5, '#2f2f33', { rim: 0.02, sh: 0.2, n: 12 }); p.circ(3.35, 0.55, 0.5, '#2f2f33', { rim: 0.02, sh: 0.2, n: 12 }); p.circ(0.75, 0.55, 0.2, '#cfcfcf', { rim: 0, sh: 0, n: 8 }); p.circ(3.35, 0.55, 0.2, '#cfcfcf', { rim: 0, sh: 0, n: 8 });
  E.person(p, 1.75, 1.25, 3.3, { top: '#D8432F', bot: '#3B4A6B', hat: 'cap', hatCol: '#F7F1E1' });
  p.poly(curve([[0.15, 0.7], [0.3, 1.5], [1.2, 1.75], [2.3, 1.5], [2.5, 0.9], [2.0, 0.5], [0.6, 0.45]], 3), c, S); p.poly([[2.3, 0.5], [3.0, 0.5], [3.55, 1.2], [3.3, 2.5], [3.0, 2.5], [3.05, 1.3], [2.5, 0.9]], c, S); p.rect(2.75, 2.45, 0.8, 0.14, '#3d3d44', { rim: 0, sh: 0.15, jit: 0 }); p.rect(0.5, 1.7, 1.5, 0.22, '#5A4636', { rim: 0.01, sh: 0.15, jit: 0.004 }); p.circ(3.5, 1.9, 0.16, '#FFE9A8', { rim: 0.01, sh: 0.1, n: 7 });
};
ART.m_boat = (p, C, o) => { const S = { rim: 0.02, sh: 0.2, jit: 0.006 }; p.poly([[0.1, 0.5], [p.w - 0.1, 0.5], [p.w - 0.4, 0.05], [0.4, 0.05]], o.col ?? '#D8432F', S); p.rect(p.w / 2 - 0.03, 0.5, 0.06, p.h - 0.7, DARK, { rim: 0, sh: 0, jit: 0 }); p.poly([[p.w / 2 + 0.08, 0.65], [p.w / 2 + 0.08, p.h - 0.15], [p.w - 0.15, 0.65]], '#fff', S); p.poly([[p.w / 2 - 0.08, 0.65], [p.w / 2 - 0.08, p.h - 0.45], [0.25, 0.65]], '#F7F1E1', S); };
ART.m_train = (p, C, o) => { const S = { rim: 0.02, sh: 0.22, jit: 0.006 }; for (const x of [0.05, 1.5]) { p.rect(x, 0.2, 1.35, 0.72, '#D8432F', S); p.rect(x + 0.02, 0.86, 1.31, 0.12, '#F7F1E1', { rim: 0, sh: 0.1, jit: 0.004 }); for (let i = 0; i < 3; i++) p.rect(x + 0.15 + i * 0.4, 0.45, 0.26, 0.26, '#DFF1F6', { rim: 0, sh: 0, jit: 0, grad: 0 }); p.circ(x + 0.3, 0.16, 0.13, '#2f2f33', { rim: 0, sh: 0, n: 7 }); p.circ(x + 1.05, 0.16, 0.13, '#2f2f33', { rim: 0, sh: 0, n: 7 }); } };
ART.m_bolt = (p, C, o) => {
  const w = p.w, h = p.h; p.line(w / 2, 0, w / 2, h - 2.6, 0.07, WIRE, { sh: 0.1 });
  p.poly([[w / 2 + 0.2, h - 1.9], [w / 2 - 0.75, h - 3.9], [w / 2 - 0.1, h - 3.8], [w / 2 - 0.7, h - 5.6], [w / 2 + 0.85, h - 3.3], [w / 2 + 0.15, h - 3.4], [w / 2 + 0.9, h - 1.9]], '#FFD23F', { rim: 0.035, sh: 0.26, jit: 0.01 });
  E.cloud(p, w / 2, h - 1.15, w - 0.3, 2.1, o.col ?? '#6B7C93', { two: o.two ?? '#8795AB' });
};
ART.m_butterfly = (p, C, o) => { const c = o.col ?? '#F28C3A', w = p.w, h = p.h, S = { rim: 0.018, sh: 0.18, jit: 0.006 }; p.poly([[w * 0.5, h * 0.45], [w * 0.08, h * 0.95], [w * 0.02, h * 0.5]], c, S); p.poly([[w * 0.5, h * 0.45], [w * 0.92, h * 0.95], [w * 0.98, h * 0.5]], c, S); p.poly([[w * 0.5, h * 0.45], [w * 0.2, h * 0.05], [w * 0.1, h * 0.38]], lighten(c, 0.2), S); p.poly([[w * 0.5, h * 0.45], [w * 0.8, h * 0.05], [w * 0.9, h * 0.38]], lighten(c, 0.2), S); p.rect(w * 0.47, h * 0.12, w * 0.06, h * 0.7, DARK, { rim: 0, sh: 0, jit: 0 }); };
ART.m_parrot = (p, C, o) => { const w = p.w, h = p.h, S = { rim: 0.02, sh: 0.2, jit: 0.008 }, c = o.col ?? '#E2445B'; p.poly([[w * 0.5, h * 0.55], [w * 0.05, h * 0.95], [w * 0.2, h * 0.45]], c, S); p.poly([[w * 0.5, h * 0.55], [w * 0.95, h * 0.95], [w * 0.8, h * 0.45]], c, S); p.poly([[w * 0.2, h * 0.6], [w * 0.08, h * 0.9], [w * 0.32, h * 0.62]], '#2F6FD0', { ...S, sh: 0.1 }); p.poly([[w * 0.8, h * 0.6], [w * 0.92, h * 0.9], [w * 0.68, h * 0.62]], '#2F6FD0', { ...S, sh: 0.1 }); p.poly([[w * 0.42, h * 0.7], [w * 0.58, h * 0.7], [w * 0.56, h * 0.2], [w * 0.5, 0.02], [w * 0.44, h * 0.2]], '#F4C542', S); p.circ(w * 0.5, h * 0.72, w * 0.09, c, { rim: 0.012, sh: 0.12, n: 8 }); };
ART.m_moon = (p, C, o) => {
  const w = p.w, h = p.h, R = w / 2 - 0.2, cx = w / 2, cy = h - R - 0.15, ang = o.ang ?? 0.55, bx = cx + Math.cos(ang) * R * 0.46, by = cy + Math.sin(ang) * R * 0.46, rb = R * 0.84, A = [], B = [];
  for (let i = 0; i < 72; i++) { const a = ang + Math.PI * 2 * i / 72, x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * R; if (Math.hypot(x - bx, y - by) > rb) A.push([x, y]); }
  for (let i = 72; i > 0; i--) { const a = ang + Math.PI * 2 * i / 72, x = bx + Math.cos(a) * rb, y = by + Math.sin(a) * rb; if (Math.hypot(x - cx, y - cy) < R) B.push([x, y]); }
  p.line(cx - R * 0.45, 0, cx - R * 0.45, cy - R * 0.6, 0.05, WIRE, { sh: 0.1 });
  p.poly(A.concat(B), o.col ?? '#FFE9A8', { rim: 0.045, sh: 0.3, jit: 0.006 });
};
ART.m_star = (p, C, o) => {
  const w = p.w, h = p.h, r = w / 2 - 0.08, cx = w / 2, cy = h - r - 0.08, pts = [];
  for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + Math.PI * i / 5, rr = i % 2 ? r * 0.44 : r; pts.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); }
  p.line(cx, 0, cx, cy - r * 0.3, 0.04, WIRE, { sh: 0.1 }); p.poly(pts, o.col ?? '#FFF3C4', { rim: 0.03, sh: 0.26, jit: 0.006 });
};
ART.m_disc = (p, C, o) => { // a low sun: plain disc with paper rings, short rays if asked
  const cx = p.w / 2, cy = p.h / 2, r = p.w / 2 / (o.rays ? 1.32 : 1.06), c = o.col ?? '#FFE9B0';
  if (o.rays) { const st = []; for (let i = 0; i < o.rays * 2; i++) { const a = Math.PI * i / o.rays, rr = i % 2 ? r * 1.06 : r * 1.28; st.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); } p.poly(st, o.rayCol ?? darken(c, 0.12), { rim: 0.035, jit: 0.012 }); }
  p.circ(cx, cy, r, c, { rim: 0.05, n: 40 }); p.circ(cx, cy, r * 0.74, o.col2 ?? lighten(c, 0.35), { rim: 0.035, sh: 0.16, n: 34 }); p.circ(cx, cy, r * 0.44, o.col3 ?? lighten(c, 0.6), { rim: 0.03, sh: 0.12, n: 26 });
  for (let i = 0; i < 4; i++) { const a = 0.4 + i * Math.PI / 2; p.circ(cx + Math.cos(a) * r * 0.59, cy + Math.sin(a) * r * 0.59, r * 0.045, o.dot ?? darken(c, 0.16), { rim: 0, sh: 0, n: 7, grad: 0 }); }
};
