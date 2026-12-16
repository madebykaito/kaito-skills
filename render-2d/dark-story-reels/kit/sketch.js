/* sketch.js: a small SVG kit for greyscale horror sketches (loose ink lines, construction strokes, 3-4 flat greys, one
   accent colour). Every drawing is 1024 x 1536 (2:3 portrait); the video crops 9:16 and 7:8 frames out of it.

   A story's scenes.js defines  SCENES = { d01: () => K.scene(...), ... }  and draw.py screenshots each one.

   Units: y grows downward. A head is drawn around its eye line: K.head({x, y, s, ...}) puts the point between the eyes at
   (x, y); s = 1 is a head about 300 px wide and 440 px tall. Every part takes `rot` (degrees) where it makes sense.
*/
(function () {
  const C = {                       // the palette: ink, four greys, paper white, the accent
    ink: "#151515", dark: "#2f2f2f", shade: "#9e9e9e", bg: "#4d4d4d", mid: "#6f6f6f", cloth: "#8a8a8a", light: "#a9a9a9",
    skin: "#c9c9c9", pale: "#dadada", white: "#efefef", accent: "#d01818"
  };
  let uid = 0;
  const id = (p) => p + (++uid);
  const f = (n) => (Math.round(n * 10) / 10).toString();

  const DEFS = `<defs>
    <filter id="rough" filterUnits="userSpaceOnUse" x="-3000" y="-3000" width="8000" height="8000">
      <feTurbulence type="fractalNoise" baseFrequency="0.024" numOctaves="2" seed="4" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="8" xChannelSelector="R" yChannelSelector="G"/></filter>
    <filter id="rough2" filterUnits="userSpaceOnUse" x="-3000" y="-3000" width="8000" height="8000">
      <feTurbulence type="fractalNoise" baseFrequency="0.016" numOctaves="2" seed="11" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="16" xChannelSelector="G" yChannelSelector="R"/></filter>
    <filter id="glow" x="-200%" y="-200%" width="500%" height="500%">
      <feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>`;

  /* ---------- primitives: every shape = flat fill + wobbly ink line + a thin construction stroke ---------- */
  function shape(d, o = {}) {
    const fill = o.fill || "none", w = (o.w == null ? 4 : o.w) * 1.3, st = o.stroke || C.ink;
    let s = `<path d="${d}" fill="${fill}" stroke="${w ? st : "none"}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)"${o.op ? ` opacity="${o.op}"` : ""}/>`;
    if (w && o.sketch !== false)
      s += `<path d="${d}" fill="none" stroke="${st}" stroke-width="${Math.max(1.4, w * 0.42)}" stroke-linecap="round" opacity="0.75" filter="url(#rough2)" transform="translate(${o.sx || 4},${o.sy || -3})"/>`;
    return s;
  }
  function line(x1, y1, x2, y2, o = {}) {           // a stroke that overshoots both ends a little, like a quick pen line
    const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1, e = o.over == null ? 6 : o.over;
    const ux = dx / L * e, uy = dy / L * e;
    return shape(`M${f(x1 - ux)},${f(y1 - uy)} L${f(x2 + ux)},${f(y2 + uy)}`, Object.assign({ w: 3.5 }, o));
  }
  function ell(cx, cy, rx, ry, o = {}) {
    return shape(`M${f(cx - rx)},${f(cy)} A${f(rx)},${f(ry)} 0 1,0 ${f(cx + rx)},${f(cy)} A${f(rx)},${f(ry)} 0 1,0 ${f(cx - rx)},${f(cy)} Z`, o);
  }
  function rect(x, y, w, h, o = {}) {
    return shape(`M${f(x)},${f(y)} L${f(x + w)},${f(y)} L${f(x + w)},${f(y + h)} L${f(x)},${f(y + h)} Z`, o);
  }
  function poly(pts, o = {}, closed = true) {
    return shape("M" + pts.map(p => f(p[0]) + "," + f(p[1])).join(" L") + (closed ? " Z" : ""), o);
  }
  function curveD(pts, closed = false) {           // the path of a smooth line through points (Catmull-Rom -> Bezier)
    const P = closed ? [pts[pts.length - 1], ...pts, pts[0], pts[1]] : [pts[0], ...pts, pts[pts.length - 1]];
    let d = `M${f(P[1][0])},${f(P[1][1])}`;
    for (let i = 1; i < P.length - 2; i++) {
      const [x0, y0] = P[i - 1], [x1, y1] = P[i], [x2, y2] = P[i + 1], [x3, y3] = P[i + 2];
      d += ` C${f(x1 + (x2 - x0) / 6)},${f(y1 + (y2 - y0) / 6)} ${f(x2 - (x3 - x1) / 6)},${f(y2 - (y3 - y1) / 6)} ${f(x2)},${f(y2)}`;
    }
    return d + (closed ? " Z" : "");
  }
  function curve(pts, o = {}, closed = false) { return shape(curveD(pts, closed), o); }
  function shaded(d, fill, dx, dy, o = {}) {        // flat cel shading: the part of the shape a shifted copy doesn't cover
    const m = id("m");
    return shape(d, { fill, w: 0 }) +
      `<mask id="${m}"><path d="${d}" fill="#fff"/><path d="${d}" fill="#000" transform="translate(${f(dx)},${f(dy)})"/></mask>` +
      `<path d="${d}" fill="${o.shade || C.shade}" mask="url(#${m})"/>` + shape(d, { w: o.w == null ? 4.4 : o.w });
  }
  const g = (inner, t = "") => `<g${t ? ` transform="${t}"` : ""}>${inner}</g>`;
  function hatch(x, y, len, n, gap, ang = -60, o = {}) { // short parallel strokes: blush marks, shading
    const a = ang * Math.PI / 180;
    let s = "";
    for (let i = 0; i < n; i++) {
      const cx = x + i * gap, cy = y;
      s += line(cx - Math.cos(a) * len / 2, cy - Math.sin(a) * len / 2, cx + Math.cos(a) * len / 2, cy + Math.sin(a) * len / 2, Object.assign({ w: 2.6, over: 0, sketch: false }, o));
    }
    return s;
  }
  function drop(x, y, s = 1, o = {}) {              // a sweat drop or a tear
    return shape(`M${f(x)},${f(y - 22 * s)} C${f(x + 4 * s)},${f(y - 8 * s)} ${f(x + 12 * s)},${f(y)} ${f(x + 11 * s)},${f(y + 8 * s)} C${f(x + 10 * s)},${f(y + 16 * s)} ${f(x - 10 * s)},${f(y + 16 * s)} ${f(x - 11 * s)},${f(y + 8 * s)} C${f(x - 12 * s)},${f(y)} ${f(x - 4 * s)},${f(y - 8 * s)} ${f(x)},${f(y - 22 * s)} Z`,
      Object.assign({ fill: C.white, w: 2.6 }, o));
  }
  const symm = (half) => half.concat(half.slice(0, -1).reverse().map(([x, y]) => [-x, y]));

  /* ---------- the head ---------- */
  const EXPR = {    // brow inner/outer lift, eye openness, pupil size, mouth
    neutral: { bi: 0, bo: 0, open: 1, pup: 10, mouth: "flat" },
    tired: { bi: 6, bo: -6, open: 0.45, pup: 10, mouth: "droop" },
    scared: { bi: 26, bo: -6, open: 1.12, pup: 7, mouth: "grimace" },
    terror: { bi: 30, bo: -4, open: 1.2, pup: 6, mouth: "scream" },
    angry: { bi: -22, bo: 14, open: 0.9, pup: 9, mouth: "grimace" },
    grin: { bi: 12, bo: 14, open: 1.05, pup: 8, mouth: "grin" },          // a forced, too-wide smile
    creepy: { bi: -6, bo: 18, open: 1.15, pup: 6, mouth: "biggrin" },      // the reflection's grin
    whisper: { bi: -14, bo: 8, open: 0.95, pup: 8, mouth: "small" },
    happy: { bi: 10, bo: 6, open: 0.8, pup: 10, mouth: "smile" },
    sad_smile: { bi: 28, bo: -8, open: 1.1, pup: 7, mouth: "tremble" }     // forcing a smile while terrified
  };

  function head(o = {}) {
    const e = Object.assign({}, EXPR[o.expr || "neutral"], o.e || {});
    const s = o.s || 1, flip = o.flip ? -1 : 1;
    const shape_ = o.shape || "long";
    const skin = o.skin || C.skin;
    let out = "";
    // skull outline (right half, then mirrored)
    const halves = {
      long: [[0, -248], [92, -238], [150, -178], [166, -80], [160, 20], [146, 92], [118, 150], [78, 196], [34, 216], [0, 220]],
      round: [[0, -232], [110, -222], [172, -160], [188, -60], [184, 40], [168, 116], [130, 172], [72, 206], [0, 216]],
      soft: [[0, -240], [96, -228], [150, -168], [160, -70], [154, 26], [136, 102], [104, 160], [60, 196], [0, 206]]
    };
    const H = symm(halves[shape_]);
    // hair behind the head (bob)
    if (o.hair === "bob") out += curve([[-200, -60], [-190, -220], [-90, -300], [60, -300], [180, -230], [205, -60], [200, 110], [150, 120], [150, 0], [-150, 0], [-150, 120], [-200, 110]], { fill: C.dark, w: 4 }, true);
    // ears
    for (const sx of [-1, 1]) {
      const ex = sx * (halves[shape_][4][0] - 4);
      out += curve([[ex, -36], [ex + sx * 32, -52], [ex + sx * 40, 4], [ex + sx * 20, 52], [ex, 46]], { fill: skin, w: 3.6 });
      out += curve([[ex + sx * 8, -18], [ex + sx * 24, -16], [ex + sx * 16, 18]], { w: 2.4, sketch: false });
    }
    out += shaded(curveD(H, true), skin, -52, -18, { shade: o.shade || C.shade });
    // neck shadow line under the jaw
    // cheek hollows and jaw stubble
    if (o.gaunt !== false) for (const sx of [-1, 1]) out += curve([[sx * 118, 40], [sx * 100, 88], [sx * 92, 128]], { w: 2.4, sketch: false });
    if (o.stubble !== false && shape_ !== "soft") {
      let dots = "";
      for (let i = 0; i < 26; i++) {
        const t = i / 25, ang = Math.PI * (0.12 + 0.76 * t), r = 150 + 10 * Math.sin(i * 7.3);
        const x = Math.cos(ang) * r * 0.82, y = 120 + Math.sin(ang) * 80;
        dots += `<circle cx="${f(x)}" cy="${f(y)}" r="2.2" fill="${C.ink}" opacity="0.55"/>`;
      }
      out += dots;
    }
    // forehead strain lines
    if (e.bi > 15 || o.wrinkles) out += curve([[-60, -150], [0, -160], [60, -150]], { w: 2.4, sketch: false }) + curve([[-46, -180], [0, -188], [46, -180]], { w: 2.2, sketch: false });
    // eyes
    const ey = 0, ex = 74, rx = 50 * (o.eyeScale || 1), ry0 = 58 * (o.eyeScale || 1);
    const look = o.look || [0, 0];
    for (const sx of [-1, 1]) {
      const big = sx > 0 ? 1.08 : 1, cx = sx * ex, ry = ry0 * big * Math.min(1.2, e.open), rx_ = rx * big, ey_ = ey - (sx > 0 ? 5 : 0);
      const rx0 = rx; { const rx = rx_, ey = ey_;
      // eye bags (two crescents)
      out += shape(`M${f(cx - rx * 0.9)},${f(ey + ry * 0.75)} Q${f(cx)},${f(ey + ry * 1.55)} ${f(cx + rx * 0.9)},${f(ey + ry * 0.75)}`, { fill: C.light, w: 2.8 });
      out += shape(`M${f(cx - rx * 0.7)},${f(ey + ry * 1.25)} Q${f(cx)},${f(ey + ry * 1.75)} ${f(cx + rx * 0.7)},${f(ey + ry * 1.25)}`, { w: 2.2, sketch: false });
      out += ell(cx, ey, rx, ry0 * Math.min(1.2, Math.max(e.open, 0.95)), { fill: C.white, w: 4 });
      // pupil
      const px = cx + look[0] * rx * 0.5, py = ey + look[1] * ry * 0.5, pr = e.pup * (o.pupScale || 1);
      if (o.glow) {
        out += `<circle cx="${f(px)}" cy="${f(py)}" r="${f(pr * 2.2)}" fill="${C.accent}" filter="url(#glow)" opacity="0.95"/>`;
        out += `<circle cx="${f(px)}" cy="${f(py)}" r="${f(pr * 0.9)}" fill="#ff8a7a"/>`;
      } else {
        out += `<circle cx="${f(px)}" cy="${f(py)}" r="${f(pr)}" fill="${C.ink}"/>`;
      }
      // a heavy lid for tired / angry eyes
      if (e.open < 0.95) {
        const ly = ey - ry0 + 2 * ry0 * (0.95 - e.open) * 1.05;
        out += shape(`M${f(cx - rx - 3)},${f(ey)} A${f(rx + 3)},${f(ry0 + 3)} 0 0,1 ${f(cx + rx + 3)},${f(ey)} L${f(cx + rx)},${f(ly)} Q${f(cx)},${f(ly + 10)} ${f(cx - rx)},${f(ly)} Z`, { fill: skin, w: 3.6 });
      }
      // brow
      const bin = -88 - e.bi, bout = -86 - e.bo;
      out += shape(`M${f(sx * 26)},${f(bin)} Q${f(sx * 70)},${f((bin + bout) / 2 - 16)} ${f(sx * 128)},${f(bout)}`, { w: 13, sketch: false });
      if (o.tears) out += curve([[cx - sx * 10, ey + ry * 0.9], [cx - sx * 4, ey + ry * 1.8], [cx - sx * 12, ey + ry * 2.6]], { w: 3, stroke: C.white, sketch: false }) + drop(cx - sx * 12, ey + ry * 2.8, 0.9);
    } }
    // nose
    out += shape("M10,-30 C22,20 46,62 50,88 C52,104 36,112 18,110 C30,96 30,80 22,64 C16,40 12,10 10,-30 Z", { fill: C.shade, w: 0 });
    out += curve([[8, -36], [20, 26], [46, 72], [44, 100], [20, 112], [-4, 104]], { w: 4 });
    out += curve([[-30, 90], [-18, 106], [-4, 106]], { w: 2.8, sketch: false }) + curve([[14, 96], [22, 104]], { w: 2.4, sketch: false });
    // mole
    if (o.mole !== false) out += `<circle cx="${f((o.moleX || -84))}" cy="${f(o.moleY || 96)}" r="7" fill="${C.ink}"/>`;
    // blush hatching
    if (o.blush !== false && /grin|creepy|scared|terror|sad_smile|angry/.test(o.expr || "")) for (const sx of [-1, 1]) out += hatch(sx * 104 - 20, 98, 30, 4, 12, -62);
    // mouth
    out += mouth(e.mouth, o.mouthW || 1);
    if (o.stache) out += curve([[-70, 132], [-40, 112], [0, 118], [40, 112], [70, 132], [40, 128], [0, 134], [-40, 128]], { fill: C.dark, w: 3.4 }, true);
    // hair on top
    out += hair(o.hair || "part", skin);
    // sweat
    const nsw = o.sweat == null ? 0 : o.sweat;
    const spots = [[128, -150, 1.2], [-138, -96, 1], [150, -40, 0.9], [-30, -200, 0.9]];
    for (let i = 0; i < nsw; i++) out += drop(spots[i][0], spots[i][1], spots[i][2] * 1.3);
    const t = `translate(${f(o.x || 0)},${f(o.y || 0)}) rotate(${f(o.rot || 0)}) scale(${f(s * flip)},${f(s)})`;
    return g(out, t);
  }

  function mouth(type, k) {
    const my = 150, W = 92 * k;
    switch (type) {
      case "grin": case "biggrin": {
        const w = type === "biggrin" ? W * 1.35 : W * 1.12, up = type === "biggrin" ? 34 : 22, low = type === "biggrin" ? 76 : 56;
        const top = `M${f(-w)},${f(my - up)} Q0,${f(my - 2)} ${f(w)},${f(my - up)}`;
        let s = shape(`${top} Q${f(w * 0.6)},${f(my + low)} 0,${f(my + low)} Q${f(-w * 0.6)},${f(my + low)} ${f(-w)},${f(my - up)} Z`, { fill: C.white, w: 4 });
        s += curve([[-w * 0.92, my - up * 0.55], [0, my + low * 0.42], [w * 0.92, my - up * 0.55]], { w: 2.6, sketch: false });
        for (let i = -4; i <= 4; i++) {
          const x = i * w / 5.2, yt = my - up + (1 - Math.cos(i / 5 * Math.PI / 2)) * up * 0.2 + up * 0.75 * (1 - Math.abs(i) / 5);
          s += line(x, yt, x * 0.96, my + low * 0.9 - Math.abs(i) * 8, { w: 2.4, over: 0, sketch: false });
        }
        s += curve([[-w - 8, my - up - 18], [-w - 16, my - up + 6], [-w - 6, my - up + 26]], { w: 2.6, sketch: false });
        s += curve([[w + 8, my - up - 18], [w + 16, my - up + 6], [w + 6, my - up + 26]], { w: 2.6, sketch: false });
        return s;
      }
      case "grimace": {
        let s = shape(`M${f(-W * 0.82)},${f(my + 8)} Q${f(-W * 0.8)},${f(my - 22)} ${f(-W * 0.4)},${f(my - 20)} L${f(W * 0.4)},${f(my - 20)} Q${f(W * 0.8)},${f(my - 22)} ${f(W * 0.82)},${f(my + 8)} Q${f(W * 0.8)},${f(my + 40)} ${f(W * 0.4)},${f(my + 36)} L${f(-W * 0.4)},${f(my + 36)} Q${f(-W * 0.8)},${f(my + 40)} ${f(-W * 0.82)},${f(my + 8)} Z`, { fill: C.white, w: 4 });
        s += line(-W * 0.8, my + 8, W * 0.8, my + 8, { w: 2.6, over: 0, sketch: false });
        for (let i = -3; i <= 3; i++) s += line(i * W * 0.2, my - 18, i * W * 0.2, my + 34, { w: 2.2, over: 0, sketch: false });
        return s;
      }
      case "scream": {
        let s = shape(`M${f(-W * 0.55)},${f(my - 12)} Q0,${f(my - 34)} ${f(W * 0.55)},${f(my - 12)} Q${f(W * 0.7)},${f(my + 70)} 0,${f(my + 108)} Q${f(-W * 0.7)},${f(my + 70)} ${f(-W * 0.55)},${f(my - 12)} Z`, { fill: C.dark, w: 4 });
        s += shape(`M${f(-W * 0.5)},${f(my - 10)} Q0,${f(my - 30)} ${f(W * 0.5)},${f(my - 10)} L${f(W * 0.46)},${f(my + 8)} Q0,${f(my - 8)} ${f(-W * 0.46)},${f(my + 8)} Z`, { fill: C.white, w: 2.4, sketch: false });
        s += curve([[-W * 0.3, my + 86], [0, my + 62], [W * 0.3, my + 86]], { fill: C.mid, w: 2.4, sketch: false });
        return s;
      }
      case "small": return ell(4, my + 4, 18 * k, 13, { fill: C.dark, w: 3.4 });
      case "droop": return curve([[-W * 0.55, my + 12], [0, my + 2], [W * 0.55, my + 14]], { w: 4 });
      case "smile": return curve([[-W * 0.6, my - 6], [0, my + 26], [W * 0.6, my - 6]], { w: 4.2 });
      case "tremble": {
        const pts = [];
        for (let i = 0; i <= 12; i++) { const x = -W * 0.7 + i * W * 1.4 / 12; pts.push([x, my + 8 - 12 * Math.cos(x / W * 1.6) + (i % 2 ? 5 : -5)]); }
        let s = curve(pts, { w: 4 });
        s += shape(`M${f(-W * 0.4)},${f(my + 4)} L${f(W * 0.4)},${f(my + 4)} L${f(W * 0.36)},${f(my + 20)} L${f(-W * 0.36)},${f(my + 20)} Z`, { fill: C.white, w: 2.6, sketch: false });
        return s;
      }
      default: return curve([[-W * 0.5, my + 4], [0, my + 8], [W * 0.5, my + 2]], { w: 4 });
    }
  }

  function hair(type, skin) {
    switch (type) {
      case "part": {   // neat dark hair parted on the viewer's left (a mirror flips it)
        let s = shape("M-168,-70 C-178,-190 -110,-272 -10,-276 C100,-280 178,-214 172,-80 C160,-130 140,-160 112,-176 C70,-150 20,-168 -18,-196 C-52,-170 -70,-150 -96,-150 C-128,-146 -150,-112 -168,-70 Z", { fill: C.dark, w: 4 });
        s += curve([[-60, -268], [-40, -232], [-22, -198]], { w: 3, stroke: C.mid, sketch: false });
        s += curve([[-10, -262], [40, -230], [100, -184]], { w: 2.2, stroke: C.mid, sketch: false }) + curve([[-8, -242], [60, -214], [130, -150]], { w: 2.2, stroke: C.mid, sketch: false });
        s += curve([[-70, -250], [-110, -220], [-140, -150]], { w: 2.2, stroke: C.mid, sketch: false });
        for (const [x, y, dx, dy] of [[-156, -150, -30, 6], [118, -236, 34, -14], [158, -140, 26, 22], [44, -176, 30, 52], [96, -168, 22, 50]])
          s += shape(`M${x - 18},${y} Q${x + dx * 0.2 - 6},${y + dy * 0.8} ${x + dx},${y + dy} Q${x + dx * 0.5 + 10},${y + dy * 0.3} ${x + 18},${y} Z`, { fill: C.dark, w: 2.6 });
        return s;
      }
      case "bald": return curve([[-170, -60], [-178, -110], [-150, -120]], { fill: C.dark, w: 3 }) + curve([[170, -60], [178, -110], [150, -120]], { fill: C.dark, w: 3 }) + curve([[-40, -200], [0, -214], [40, -200]], { w: 2.2, stroke: C.light, sketch: false });
      case "bob": return shape("M-168,-40 C-180,-200 -100,-270 0,-272 C110,-272 180,-200 168,-40 C150,-120 110,-170 40,-176 C10,-150 -40,-140 -90,-150 C-130,-140 -158,-100 -168,-40 Z", { fill: C.dark, w: 4 });
      default: return "";
    }
  }

  /* ---------- bodies, hands, props ---------- */
  function person(o = {}) {      // a torso + head, both placed by the head's eye line (x, y) and scale s
    return torso(Object.assign({}, o, { rot: o.bodyRot || 0 })) + head(o);
  }

  function torso(o = {}) {       // shoulders + shirt + tie, under a head whose eye line is at (x, y) with scale s
    const s = o.s || 1, shirt = o.shirt || C.pale;
    let out = shape("M-64,150 L-70,300 L70,300 L64,150", { fill: o.skin || C.skin, w: 3.6 }, false);
    out += shape("M-64,200 Q0,250 64,200 L66,270 Q0,300 -66,270 Z", { fill: C.shade, w: 0 });
    out += shape("M-70,262 C-160,276 -300,300 -330,380 L-370,820 L370,820 L330,380 C300,300 160,276 70,262 L0,320 Z", { fill: o.jacket || shirt, w: 4.2 });
    if (o.tie !== false) {
      out += poly([[-74, 256], [0, 330], [-30, 372], [-104, 300]], { fill: C.white, w: 3.4 }) + poly([[74, 256], [0, 330], [30, 372], [104, 300]], { fill: C.white, w: 3.4 });
      out += poly([[-20, 330], [20, 330], [34, 360], [44, 640], [0, 700], [-44, 640], [-34, 360]], { fill: C.dark, w: 3.6 });
    } else {
      out += poly([[-80, 256], [0, 336], [-60, 360], [-120, 300]], { fill: shirt, w: 3.4 }) + poly([[80, 256], [0, 336], [60, 360], [120, 300]], { fill: shirt, w: 3.4 });
    }
    if (o.cardigan) out += line(-80, 330, -120, 820, { w: 3 }) + line(80, 330, 120, 820, { w: 3 });
    out += shape("M90,300 C200,300 310,330 330,400 L370,820 L190,820 C210,640 200,450 90,300 Z", { fill: "#000", w: 0, op: 0.16 });
    out += curve([[-200, 380], [-210, 520], [-190, 700]], { w: 2.4, sketch: false }) + curve([[220, 400], [232, 560], [210, 720]], { w: 2.4, sketch: false });
    return g(out, `translate(${f(o.x || 0)},${f(o.y || 0)}) rotate(${f(o.rot || 0)}) scale(${f(s * (o.flip ? -1 : 1))},${f(s)})`);
  }

  function hand(o = {}) {        // an open hand, palm towards the viewer (fingers up at rot 0)
    const s = o.s || 1;
    let out = shape("M-70,40 C-80,-20 -70,-70 -40,-80 L50,-82 C80,-70 88,-20 78,40 C70,110 40,140 0,142 C-40,140 -66,100 -70,40 Z", { fill: o.skin || C.skin, w: 4 });
    const fingers = [[-58, -78, -10, 92], [-22, -86, -3, 112], [16, -86, 3, 116], [52, -78, 9, 100]];
    for (const [x, y, a, L] of fingers)
      out += g(shape(`M-14,0 L-15,${-L} Q0,${-L - 18} 15,${-L} L14,0 Z`, { fill: o.skin || C.skin, w: 3.6 }) + line(-10, -L * 0.45, 10, -L * 0.45, { w: 2, over: 0, sketch: false }), `translate(${x},${y}) rotate(${a})`);
    out += g(shape("M-14,0 L-15,-74 Q0,-90 15,-74 L14,0 Z", { fill: o.skin || C.skin, w: 3.6 }), "translate(-74,24) rotate(-48)");
    out += curve([[-40, 20], [0, 40], [40, 18]], { w: 2.2, sketch: false });
    return g(out, `translate(${f(o.x || 0)},${f(o.y || 0)}) rotate(${f(o.rot || 0)}) scale(${f(s * (o.flip ? -1 : 1))},${f(s)})`);
  }

  function backHead(o = {}) {    // the back of a head and shoulders, for over-the-shoulder shots
    const s = o.s || 1;
    let out = shape("M-330,520 C-300,340 -170,300 -80,286 L80,286 C170,300 300,340 330,520 L340,900 L-340,900 Z", { fill: o.shirt || C.pale, w: 4.2 });
    out += shape("M-60,200 L-64,300 L64,300 L60,200 Z", { fill: C.skin, w: 3.6 });
    out += ell(-166, 20, 34, 52, { fill: C.skin, w: 3.6 }) + ell(166, 20, 34, 52, { fill: C.skin, w: 3.6 });
    out += shape("M-170,40 C-190,-160 -100,-270 0,-272 C100,-270 190,-160 170,40 C150,150 80,220 0,224 C-80,220 -150,150 -170,40 Z", { fill: C.dark, w: 4.2 });
    out += curve([[-40, -250], [-30, -120], [-50, 60]], { w: 2.2, stroke: C.mid, sketch: false }) + curve([[40, -250], [60, -100], [50, 80]], { w: 2.2, stroke: C.mid, sketch: false });
    return g(out, `translate(${f(o.x || 0)},${f(o.y || 0)}) rotate(${f(o.rot || 0)}) scale(${f(s * (o.flip ? -1 : 1))},${f(s)})`);
  }

  function wall(o = {}) {        // a flat wall, optionally tiled
    let s = `<rect x="-50" y="-50" width="1124" height="1636" fill="${o.fill || C.bg}"/>`;
    if (o.tiles) {
      const t = o.tiles;
      for (let y = (o.ty || 0); y < 1536; y += t) s += line(-20, y, 1044, y + 3, { w: 2, stroke: o.line || C.mid, over: 0, sketch: false });
      for (let x = (o.tx || 0); x < 1024; x += t) s += line(x, -20, x - 3, 1556, { w: 2, stroke: o.line || C.mid, over: 0, sketch: false });
    }
    return s;
  }

  function mirror(o = {}) {      // a framed mirror; o.inner = what the glass shows (drawn clipped to the glass)
    const { x, y, w, h } = o, fr = o.frame == null ? 26 : o.frame, cid = id("clip");
    let s = `<clipPath id="${cid}"><rect x="${f(x + fr)}" y="${f(y + fr)}" width="${f(w - 2 * fr)}" height="${f(h - 2 * fr)}"/></clipPath>`;
    s += rect(x, y, w, h, { fill: o.frameFill || C.dark, w: 4.4 });
    s += rect(x + fr, y + fr, w - 2 * fr, h - 2 * fr, { fill: o.glass || C.light, w: 3.6 });
    if (o.inner) s += `<g clip-path="url(#${cid})">${o.inner}</g>`;
    if (o.shine !== false) s += `<g clip-path="url(#${cid})" opacity="0.4">${line(x + w * 0.62, y + fr, x + w * 0.22, y + h * 0.55, { w: 7, stroke: C.white, sketch: false })}${line(x + w * 0.8, y + fr, x + w * 0.42, y + h * 0.6, { w: 3, stroke: C.white, sketch: false })}</g>`;
    if (o.crack) s += curve([[x + w * 0.5, y + h * 0.3], [x + w * 0.56, y + h * 0.42], [x + w * 0.48, y + h * 0.5], [x + w * 0.6, y + h * 0.62]], { w: 3, stroke: C.white });
    return s;
  }

  function towel(o = {}) {       // a towel hanging over something; o.bumps = fingertips pushing from behind
    const { x, y, w, h } = o;
    let s = shape(`M${f(x - 20)},${f(y)} L${f(x + w + 20)},${f(y)} L${f(x + w + 26)},${f(y + h)} Q${f(x + w * 0.75)},${f(y + h + 22)} ${f(x + w * 0.5)},${f(y + h + 4)} Q${f(x + w * 0.25)},${f(y + h + 24)} ${f(x - 26)},${f(y + h)} Z`, { fill: o.fill || C.pale, w: 4.2 });
    for (let i = 1; i < 6; i++) s += curve([[x + w * i / 6, y + 30], [x + w * i / 6 + (i % 2 ? 14 : -10), y + h * 0.5], [x + w * i / 6 + (i % 2 ? -6 : 12), y + h - 10]], { w: 2.4, stroke: C.mid, sketch: false });
    s += line(x - 20, y + 40, x + w + 20, y + 44, { w: 2.4, stroke: C.mid, over: 0, sketch: false });
    for (const b of (o.bumps || [])) {          // fingertips pushing the cloth out from behind
      const r = o.bump || 1;
      for (const a of [-2.4, -1.6, -0.8, 0.8, 1.6, 2.4]) s += line(b[0] + Math.sin(a) * 60 * r, b[1] + Math.cos(a) * 80 * r, b[0] + Math.sin(a) * 150 * r, b[1] + Math.cos(a) * 200 * r, { w: 2.4, stroke: C.mid, over: 0, sketch: false });
      s += ell(b[0], b[1], 58 * r, 78 * r, { fill: C.white, w: 3.4 }) + curve([[b[0] - 40 * r, b[1] + 50 * r], [b[0], b[1] + 70 * r], [b[0] + 40 * r, b[1] + 50 * r]], { w: 2.6, stroke: C.light, sketch: false });
    }
    return s;
  }

  function tape(x1, y1, x2, y2, o = {}) {  // a strip of tape between two points
    const w = o.w || 46, a = Math.atan2(y2 - y1, x2 - x1), nx = -Math.sin(a) * w / 2, ny = Math.cos(a) * w / 2;
    let s = poly([[x1 + nx, y1 + ny], [x2 + nx, y2 + ny], [x2 - nx, y2 - ny], [x1 - nx, y1 - ny]], { fill: o.fill || C.pale, w: 3.4 });
    s += line(x1, y1, x2, y2, { w: 1.6, stroke: C.light, over: -10, sketch: false });
    return s;
  }

  function watch(o = {}) {       // a wristwatch with ticks only (no digits); o.min / o.sec hand angles in minutes and seconds
    const { x, y } = o, r = o.r || 180, L = o.strap || 2.4;
    let s = shape(`M${f(x - r * 0.62)},${f(y - r * L)} L${f(x + r * 0.62)},${f(y - r * L)} L${f(x + r * 0.62)},${f(y + r * L)} L${f(x - r * 0.62)},${f(y + r * L)} Z`, { fill: C.dark, w: 4 });
    s += ell(x, y, r * 1.12, r * 1.12, { fill: C.mid, w: 4.4 }) + ell(x, y, r, r, { fill: C.white, w: 4 });
    for (let i = 0; i < 60; i++) {
      const a = i / 60 * 2 * Math.PI, L = i % 5 ? 0.08 : 0.17;
      s += line(x + Math.sin(a) * r * 0.9, y - Math.cos(a) * r * 0.9, x + Math.sin(a) * r * (0.9 - L), y - Math.cos(a) * r * (0.9 - L), { w: i % 5 ? 2 : 5, over: 0, sketch: false });
    }
    const hand_ = (v, len, w) => { const a = v / 60 * 2 * Math.PI; return line(x, y, x + Math.sin(a) * r * len, y - Math.cos(a) * r * len, { w, over: 0 }); };
    s += hand_(o.hour == null ? 40 : o.hour, 0.5, 9) + hand_(o.min == null ? 10 : o.min, 0.74, 6) + hand_(o.sec == null ? 0 : o.sec, 0.86, 2.6);
    s += `<circle cx="${f(x)}" cy="${f(y)}" r="9" fill="${C.ink}"/>`;
    return s;
  }

  function motion(x, y, len, ang, n = 3, gap = 30, stroke) {   // speed lines
    const a = ang * Math.PI / 180;
    let s = "";
    for (let i = 0; i < n; i++) {
      const ox = -Math.sin(a) * gap * (i - (n - 1) / 2), oy = Math.cos(a) * gap * (i - (n - 1) / 2);
      s += line(x + ox, y + oy, x + ox + Math.cos(a) * len, y + oy + Math.sin(a) * len, { w: 4, over: 0, sketch: false, stroke: stroke || C.ink });
    }
    return s;
  }

  function desk(o = {}) {        // a desk edge across the frame from y down
    const y = o.y;
    return rect(-40, y, 1104, 1640 - y, { fill: o.fill || C.mid, w: 4.4 }) + line(-40, y + 46, 1064, y + 50, { w: 2.4, stroke: C.dark, over: 0, sketch: false });
  }
  function monitor(o = {}) {     // a computer monitor seen from the front or (back: true) from behind
    const { x, y, w, h } = o;
    let s = rect(x + w / 2 - 34, y + h - 10, 68, 90, { fill: C.dark, w: 3.6 }) + rect(x + w / 2 - 120, y + h + 74, 240, 26, { fill: C.dark, w: 3.6 });
    s += rect(x, y, w, h, { fill: o.back ? C.cloth : C.dark, w: 4.4 });
    if (!o.back) s += rect(x + 20, y + 20, w - 40, h - 40, { fill: o.screen || C.pale, w: 3 });
    return s;
  }
  function sink(o = {}) {        // a bathroom sink rim at (x, y), w wide, with a tap
    const { x, y, w } = o;
    let s = rect(x + w / 2 - 16, y - 90, 32, 92, { fill: C.light, w: 3.4 }) + rect(x + w / 2 - 16, y - 96, 90, 28, { fill: C.light, w: 3.4 });
    s += shape(`M${f(x)},${f(y)} L${f(x + w)},${f(y)} Q${f(x + w - 30)},${f(y + 190)} ${f(x + w / 2)},${f(y + 200)} Q${f(x + 30)},${f(y + 190)} ${f(x)},${f(y)} Z`, { fill: C.pale, w: 4.4 });
    s += ell(x + w / 2, y + 24, w * 0.36, 30, { fill: C.light, w: 3 });
    return s;
  }
  function bed(o = {}) {         // top-down: a pillow behind the head, a blanket pulled up to the chin
    const { x, y } = o, s_ = o.s || 1;
    let s = g(shape("M-330,-330 Q-340,-380 -280,-386 L280,-386 Q340,-380 330,-330 L340,60 Q340,110 280,112 L-280,112 Q-340,110 -340,60 Z", { fill: C.white, w: 4.4 }) +
      curve([[-250, -300], [-120, -340], [60, -320], [240, -350]], { w: 2.4, stroke: C.light, sketch: false }), `translate(${f(x)},${f(y)}) scale(${f(s_)})`);
    return s;
  }
  function blanket(o = {}) {
    const { x, y } = o, s_ = o.s || 1;
    let s = shape("M-520,170 Q-260,120 0,150 Q260,120 520,170 L560,1300 L-560,1300 Z", { fill: C.cloth, w: 4.6 });
    for (const [a, b] of [[-300, 220], [-120, 200], [80, 210], [260, 230]]) s += curve([[a, b], [a + 40, b + 300], [a - 20, b + 700]], { w: 2.6, stroke: C.dark, sketch: false });
    s += shape("M-520,170 Q-260,120 0,150 Q260,120 520,170 L520,240 Q260,190 0,220 Q-260,190 -520,240 Z", { fill: C.light, w: 4 });
    return g(s, `translate(${f(x)},${f(y)}) scale(${f(s_)})`);
  }
  function pile(o = {}) {        // a pile of towels on the floor
    const { x, y } = o;
    let s = "";
    for (const [dx, dy, w, h, fill] of [[-200, 0, 300, 90, C.pale], [-40, -30, 280, 100, C.light], [60, 20, 260, 90, C.white], [-120, -70, 240, 80, C.cloth]])
      s += shape(`M${f(x + dx)},${f(y + dy + h)} Q${f(x + dx + 10)},${f(y + dy)} ${f(x + dx + w / 2)},${f(y + dy + 6)} Q${f(x + dx + w - 10)},${f(y + dy)} ${f(x + dx + w)},${f(y + dy + h)} Z`, { fill, w: 3.8 });
    return s;
  }

  function night(inner, k = 0.42) { return inner + `<rect x="-50" y="-50" width="1124" height="1636" fill="#000" opacity="${k}"/>`; }
  function scene(...parts) { uid = 0; return DEFS + parts.join(""); }

  window.K = { C, scene, shape, shaded, curveD, person, line, ell, rect, poly, curve, g, hatch, drop, head, torso, hand, backHead, wall, mirror, towel, tape, watch, motion, night, desk, monitor, sink, bed, blanket, pile, EXPR };
})();
