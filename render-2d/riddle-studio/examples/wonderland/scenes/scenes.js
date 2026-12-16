/* The Wonderland riddle: the sinking temple riddle recast in Wonderland (Lewis Carroll, 1865; the cast drawn from
   John Tenniel's original illustrations and his 1890 coloured "Nursery Alice", never from film versions).
   The hall of doors, three doors, a pool of tears rising (chapter 2), the Hatter, the Cheshire Cat and the Queen of
   Hearts at the doors, and you are Alice, seen from behind. The way out opens onto the garden.
   World: 1080x1920 units. Doors at x = 200 / 540 / 880 (top 700, floor 1340). Feet at 1372, the waterline starts
   there and rises 150 by the escape. */
const P = Paint;
window.LETTERING = "fell";                         // storybook print lettering for this world
window.THEME = "bright";                           // daylight: the coloured-edition look (the kit default)
const DX = { hatter: 200, cat: 540, queen: 880 };
const NAMES = ["hatter", "cat", "queen"];
const FEET = 1372;
const HEADY = { hatter: 1090, cat: 1000, queen: 1110 };   // where each face is (for lights and close-ups)
const CLAIM = {
  hatter: ["THE WAY OUT IS", "NOT MY DOOR."],
  cat: ["THE WAY OUT IS", "THE HATTER'S DOOR."],
  queen: ["THE CAT", "IS LYING."],
};
const LABEL = { hatter: "THE HATTER", cat: "THE CAT", queen: "THE QUEEN" };
const NAMECOL = { hatter: "#6b2f5f", cat: "#2f6f62", queen: "#b0302a" };
const RULE = "EXACTLY ONE TELLS THE TRUTH", QUESTION = "WHICH DOOR LEADS OUT?";
const ESCAPE = 49.3;                                // the clock stops when you step out
const C = {
  paper: "#f6ecd6", paper2: "#d9ecdf", wood: "#9a6a3e", wood2: "#c89a62", trim: "#fbf6ea", brass: "#c99a45",
  lamp: "#ffcf86", tear: "#bfe3ea", hatCol: "#2a2a30", coat: "#5b3550", check1: "#8a7656", check2: "#5d4c36",
  skin: "#efd8bd", skin2: "#d9b897", tabby: "#8f806a", stripe: "#4d4236", grin: "#fbf8ee", eye: "#d6e06a",
  red: "#ad2a2a", ivory: "#efe6d1", gold: "#d7ab4a", dress: "#e6c25a", hair: "#e2c27c", ribbon: "#3f6fb0",
};
window.FIT78 = {
  S_board: { zoom: 0.66, lift: -64 }, S_pause: { zoom: 0.66, lift: -64 },
  S_hatter: { zoom: 0.72, lift: -20 }, S_cat: { zoom: 0.72, lift: -20 }, S_queen: { zoom: 0.72, lift: -20 },
  S_hatterlie: { zoom: 0.72, lift: -20 }, S_end: { zoom: 0.72, lift: -20 },
};

const level = (gt) => 1385 - 150 * P.ease.sine(Math.min(1, gt / 52));
const secsLeft = (gt) => 59.4 - Math.min(gt, ESCAPE);
let CAMNOW = { x: 540, y: 960, z: 1 };
function camera(ctx, c) { CAMNOW = Array.isArray(c) ? { x: c[0], y: c[1], z: c[2] } : c; return P.cam(ctx, CAMNOW); }

// ------------------------------------------------------------------ the hall of doors
function wallpaper() {
  return P.tex("wonder_wall_bright", 2400, 2000, (x, w, h) => {
    const R = P.rng(31);
    x.fillStyle = C.paper; x.fillRect(0, 0, w, h);
    // mint and cream stripes with a climbing rose in every other stripe (the coloured editions' parlour)
    for (let sx = 0; sx < w; sx += 120) {
      x.fillStyle = (sx / 120) % 2 ? "#e3f1e4" : "#f8efdc"; x.fillRect(sx, 0, 120, h);
      x.fillStyle = "rgba(160,190,150,0.35)"; x.fillRect(sx, 0, 3, h);
    }
    for (let sx = 60; sx < w; sx += 240) for (let sy = 40; sy < h; sy += 150) {
      const yy = sy + (R() - 0.5) * 20;
      x.strokeStyle = "rgba(96,140,92,0.55)"; x.lineWidth = 3;
      x.beginPath(); x.moveTo(sx, yy - 60); x.quadraticCurveTo(sx + 16, yy - 20, sx, yy + 30); x.stroke();
      x.fillStyle = "rgba(110,160,100,0.6)";
      for (const [lx, ly, a] of [[-14, -30, -0.6], [14, -6, 0.6]]) { x.save(); x.translate(sx + lx, yy + ly); x.rotate(a); x.beginPath(); x.ellipse(0, 0, 12, 6, 0, 0, 7); x.fill(); x.restore(); }
      x.fillStyle = R() < 0.5 ? "rgba(214,92,96,0.8)" : "rgba(236,160,168,0.85)";
      x.beginPath(); x.arc(sx, yy - 62, 13, 0, 7); x.fill();
      x.fillStyle = "rgba(255,255,255,0.35)"; x.beginPath(); x.arc(sx - 4, yy - 66, 5, 0, 7); x.fill();
    }
    const im = x.getImageData(0, 0, w, h), d = im.data;
    for (let i = 0; i < d.length; i += 4) { const v = (R() - 0.5) * 10; d[i] += v; d[i + 1] += v; d[i + 2] += v; }
    x.putImageData(im, 0, 0);
  });
}
function hallWall(ctx, gt) {
  P.wall(ctx, wallpaper(), -420, -260, 1500, 1360);
  ctx.save();
  // a light ceiling with a cornice, and a picture rail
  const gv = ctx.createLinearGradient(0, -260, 0, 420); gv.addColorStop(0, "#fffaf0"); gv.addColorStop(1, "rgba(255,250,240,0)");
  ctx.fillStyle = gv; ctx.fillRect(-420, -260, 1920, 680);
  ctx.fillStyle = "#efe2c6"; ctx.fillRect(-420, 150, 1920, 26); ctx.fillStyle = "rgba(150,110,60,0.25)"; ctx.fillRect(-420, 174, 1920, 5);
  ctx.fillStyle = C.wood2; ctx.fillRect(-420, 610, 1920, 12); ctx.fillStyle = "rgba(255,255,255,0.4)"; ctx.fillRect(-420, 610, 1920, 3);
  // wainscot: honey wood panels below the chair rail
  const gw = ctx.createLinearGradient(0, 1150, 0, 1345); gw.addColorStop(0, "#d9b07a"); gw.addColorStop(1, "#b98a55");
  ctx.fillStyle = gw; ctx.fillRect(-420, 1150, 1920, 195);
  ctx.fillStyle = "#e6c58f"; ctx.fillRect(-420, 1140, 1920, 16); ctx.fillStyle = "rgba(255,255,255,0.45)"; ctx.fillRect(-420, 1140, 1920, 3);
  ctx.strokeStyle = "rgba(110,70,30,0.35)"; ctx.lineWidth = 4;
  for (let x = -400; x < 1500; x += 150) ctx.strokeRect(x + 14, 1176, 122, 140);
  ctx.restore();
}
// the floor: black and white tiles running back to the wall (seen through the pool)
function floor(ctx) {
  ctx.save();
  const vx = 540, vy = 860, y0 = 1342, y1 = 2300;
  for (let r = 0; r < 26; r++) {
    const a = y0 + (y1 - y0) * Math.pow(r / 26, 1.7), b = y0 + (y1 - y0) * Math.pow((r + 1) / 26, 1.7);
    for (let c = -14; c < 14; c++) {
      const xa = c * 120, xb = (c + 1) * 120;
      const px = (yy, xx) => vx + (xx + 60) * (yy - vy) / (y0 - vy) * 0.5;
      ctx.fillStyle = (r + c) % 2 ? "#fbf6ec" : "#3b3a40";
      ctx.beginPath(); ctx.moveTo(px(a, xa), a); ctx.lineTo(px(a, xb), a); ctx.lineTo(px(b, xb), b); ctx.lineTo(px(b, xa), b); ctx.closePath(); ctx.fill();
    }
  }
  ctx.restore();
}
// a hanging oil lamp
function lamp(ctx, x, y, t, k = 1) {
  // a round window high on the wall: blue sky, a cloud, sunlight streaming in
  ctx.save();
  ctx.fillStyle = "#efe2c6"; ctx.beginPath(); ctx.arc(x, y, 92, 0, 7); ctx.fill();
  ctx.beginPath(); ctx.arc(x, y, 76, 0, 7); ctx.clip();
  const g = ctx.createLinearGradient(0, y - 76, 0, y + 76); g.addColorStop(0, "#8fd0f5"); g.addColorStop(1, "#d7f0fb");
  ctx.fillStyle = g; ctx.fillRect(x - 80, y - 80, 160, 160);
  ctx.fillStyle = "rgba(255,255,255,0.95)"; const cx = x - 40 + 20 * Math.sin(t * 0.2 + x);
  for (const [dx, dy, r] of [[0, 10, 22], [22, 4, 26], [46, 12, 20]]) { ctx.beginPath(); ctx.arc(cx + dx, y + dy, r, 0, 7); ctx.fill(); }
  ctx.restore();
  ctx.save(); ctx.strokeStyle = "#c9a15f"; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(x, y, 76, 0, 7); ctx.stroke();
  ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(x - 76, y); ctx.lineTo(x + 76, y); ctx.moveTo(x, y - 76); ctx.lineTo(x, y + 76); ctx.stroke(); ctx.restore();
  P.shaft(ctx, x, y, 1380, 120, 360, 0.16 * k, "#fff2c8", (540 - x) * 0.25);
}
// a sign over each door: the Hatter's hat, the Cat's grin, the Queen's heart
function sign(ctx, kind, x, y, k = 0) {
  ctx.save(); ctx.translate(x, y);
  ctx.fillStyle = "#fbf3df"; ctx.strokeStyle = C.brass; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.ellipse(0, 0, 46, 34, 0, 0, 7); ctx.fill(); ctx.stroke();
  ctx.fillStyle = C.brass;
  if (kind === "hatter") { ctx.fillStyle = "#2c2b30"; ctx.fillRect(-16, -22, 32, 30); ctx.fillRect(-26, 6, 52, 7); }
  else if (kind === "cat") { ctx.fillStyle = "#6a5a8a"; ctx.beginPath(); ctx.arc(0, -6, 26, 0.15 * Math.PI, 0.85 * Math.PI); ctx.lineTo(-18, 6); ctx.arc(0, -12, 20, 0.85 * Math.PI, 0.15 * Math.PI, true); ctx.fill(); }
  else { ctx.beginPath(); ctx.moveTo(0, 18); ctx.bezierCurveTo(-34, -6, -18, -30, 0, -12); ctx.bezierCurveTo(18, -30, 34, -6, 0, 18); ctx.fillStyle = "#b63a32"; ctx.fill(); }
  ctx.restore();
  if (k > 0) P.glow(ctx, x, y, 120, C.lamp, 0.25 * k);
}
// the garden behind the way out: sky, hedges, red and white roses, sun
function garden(ctx, x0, y0, w, h, t) {
  const g = ctx.createLinearGradient(0, y0, 0, y0 + h); g.addColorStop(0, "#fff3cf"); g.addColorStop(0.45, "#cfe6f0"); g.addColorStop(1, "#8fc27a");
  ctx.fillStyle = g; ctx.fillRect(x0, y0, w, h);
  const R = P.rng(77);
  ctx.fillStyle = "#3f7a3a";
  for (let i = 0; i < 9; i++) { ctx.beginPath(); ctx.arc(x0 + R() * w, y0 + h * (0.55 + R() * 0.2), 40 + R() * 50, 0, 7); ctx.fill(); }
  ctx.fillStyle = "#4f8f45"; ctx.fillRect(x0, y0 + h * 0.72, w, h * 0.28);
  for (let i = 0; i < 26; i++) {
    const rx = x0 + R() * w, ry = y0 + h * (0.5 + R() * 0.35), rr = 7 + R() * 7;
    ctx.fillStyle = R() < 0.55 ? "#c8302c" : "#f5efe2"; ctx.beginPath(); ctx.arc(rx, ry + 2 * Math.sin(t * 1.5 + i), rr, 0, 7); ctx.fill();
  }
}
// a Victorian door: frame, four panels, brass knob; open 0..1 swings it inward, light 0..1 floods the garden light out
function door(ctx, x, y0, y1, w, o = {}) {
  const open = P.clamp(o.open || 0), light = P.clamp(o.light || 0), r = w / 2;
  const shape = (c, rr, top) => { c.beginPath(); c.moveTo(x - rr, y1); c.lineTo(x - rr, top + rr * 0.6); c.quadraticCurveTo(x - rr, top, x, top); c.quadraticCurveTo(x + rr, top, x + rr, top + rr * 0.6); c.lineTo(x + rr, y1); c.closePath(); };
  ctx.save();
  shape(ctx, r + 26, y0 - 26);
  const gf = ctx.createLinearGradient(x - r - 26, 0, x + r + 26, 0); gf.addColorStop(0, "#e9dcc0"); gf.addColorStop(0.5, C.trim); gf.addColorStop(1, "#d8c8a6");
  ctx.fillStyle = gf; ctx.fill(); ctx.strokeStyle = "rgba(120,90,50,0.45)"; ctx.lineWidth = 3; ctx.stroke();
  shape(ctx, r, y0); ctx.fillStyle = "#3a2a1e"; ctx.fill();
  if (open > 0) { ctx.save(); shape(ctx, r, y0); ctx.clip(); garden(ctx, x - r, y0, w, y1 - y0, o.t || 0); ctx.restore(); }
  // the door leaf: hinged on the left, swings in (gets narrower and darker)
  const lw = w * (1 - 0.82 * P.ease.inout(open));
  ctx.save(); shape(ctx, r, y0); ctx.clip();
  const DC = { hatter: ["#4f8a6a", "#3f7558", "#2f5e45"], cat: ["#8a6ab0", "#755aa0", "#5c4585"], queen: ["#c4463c", "#ad3a31", "#8e2d26"] }[o.sign] || ["#5a3825", "#4a2d1d", "#331f14"];
  const gl = ctx.createLinearGradient(x - r, 0, x - r + lw, 0); gl.addColorStop(0, DC[0]); gl.addColorStop(0.5, DC[1]); gl.addColorStop(1, DC[2]);
  ctx.fillStyle = gl; ctx.fillRect(x - r, y0, lw, y1 - y0);
  ctx.globalAlpha = 1 - open * 0.6;
  ctx.strokeStyle = "rgba(0,0,0,0.28)"; ctx.lineWidth = 5;
  const pw = lw * 0.34, ph = (y1 - y0) * 0.3;
  for (const [px, py] of [[0.1, 0.18], [0.56, 0.18], [0.1, 0.56], [0.56, 0.56]]) ctx.strokeRect(x - r + lw * px, y0 + (y1 - y0) * py, pw, ph);
  ctx.fillStyle = C.brass; ctx.beginPath(); ctx.arc(x - r + lw * 0.86, y0 + (y1 - y0) * 0.55, 10, 0, 7); ctx.fill();
  ctx.restore();
  ctx.restore();
  if (light > 0) { P.glow(ctx, x, (y0 + y1) / 2, 520, "#fff0c8", 0.35 * light); }
  sign(ctx, o.sign, x, y0 - 70, o.signGlow || 0);
}

// ------------------------------------------------------------------ the cast (after Tenniel, 1865)
/* The Hatter: big top hat with its "10/6" price ticket, a large head, a spotted bow tie, a plum frock coat, checked
   trousers, a teacup. talk 0..1 opens his mouth; lit 0..1 warms him; mood "liar" makes him sweat and look sideways. */
function hatter(ctx, x, y, s, o = {}) {
  const talk = o.talk || 0, t = o.t || 0, look = o.mood === "liar" ? 6 : 0;
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.fillStyle = "rgba(60,40,20,0.12)"; ctx.beginPath(); ctx.ellipse(18, -250, 120, 260, 0, 0, 7); ctx.fill();
  // legs: checked trousers, big shoes
  for (const lx of [-26, 26]) {
    ctx.fillStyle = C.check1; ctx.fillRect(lx - 17, -170, 34, 160);
    ctx.strokeStyle = C.check2; ctx.lineWidth = 3;
    for (let k = -160; k < -10; k += 22) { ctx.beginPath(); ctx.moveTo(lx - 17, k); ctx.lineTo(lx + 17, k); ctx.stroke(); }
    for (const kx of [-8, 8]) { ctx.beginPath(); ctx.moveTo(lx + kx, -170); ctx.lineTo(lx + kx, -10); ctx.stroke(); }
    ctx.fillStyle = "#15110e"; ctx.beginPath(); ctx.ellipse(lx + (lx < 0 ? -10 : 10), -6, 30, 12, 0, 0, 7); ctx.fill();
  }
  // frock coat
  const gc = ctx.createLinearGradient(-100, 0, 100, 0); gc.addColorStop(0, "#3a2034"); gc.addColorStop(0.35, C.coat); gc.addColorStop(1, "#2c1828");
  ctx.fillStyle = gc; ctx.beginPath();
  ctx.moveTo(-62, -330); ctx.quadraticCurveTo(-92, -250, -96, -120); ctx.lineTo(-40, -112); ctx.lineTo(0, -230); ctx.lineTo(40, -112); ctx.lineTo(96, -120); ctx.quadraticCurveTo(92, -250, 62, -330); ctx.quadraticCurveTo(0, -350, -62, -330); ctx.fill();
  // waistcoat and shirt front
  ctx.fillStyle = "#c9a95c"; ctx.beginPath(); ctx.moveTo(-30, -320); ctx.lineTo(30, -320); ctx.lineTo(22, -205); ctx.lineTo(0, -225); ctx.lineTo(-22, -205); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#f2ede0"; ctx.beginPath(); ctx.moveTo(-14, -325); ctx.lineTo(14, -325); ctx.lineTo(0, -270); ctx.closePath(); ctx.fill();
  // arms: left on the hip, right holding the teacup out
  ctx.strokeStyle = C.coat; ctx.lineCap = "round"; ctx.lineWidth = 30;
  ctx.beginPath(); ctx.moveTo(-60, -310); ctx.quadraticCurveTo(-110, -250, -70, -200); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(60, -310); ctx.quadraticCurveTo(110, -270, 128, -225); ctx.stroke();
  ctx.fillStyle = C.skin; ctx.beginPath(); ctx.arc(130, -220, 15, 0, 7); ctx.fill();
  ctx.fillStyle = "#f6f2ea"; ctx.beginPath(); ctx.ellipse(132, -230, 34, 7, 0, 0, 7); ctx.fill();          // saucer
  ctx.beginPath(); ctx.moveTo(114, -262); ctx.lineTo(150, -262); ctx.lineTo(144, -234); ctx.lineTo(120, -234); ctx.closePath(); ctx.fill();   // cup
  ctx.strokeStyle = "#f6f2ea"; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(154, -250, 8, -1.2, 1.2); ctx.stroke();
  if (talk > 0.1 || o.steam) P.glow(ctx, 132, -280, 30, "#ffffff", 0.15);
  // bow tie (red, white spots)
  ctx.fillStyle = "#b8352e"; ctx.beginPath(); ctx.moveTo(0, -330); ctx.lineTo(-44, -350); ctx.lineTo(-44, -308); ctx.closePath(); ctx.moveTo(0, -330); ctx.lineTo(44, -350); ctx.lineTo(44, -308); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#f2ede0"; for (const [bx, by] of [[-30, -340], [-22, -318], [30, -340], [22, -318], [-38, -326], [38, -326]]) { ctx.beginPath(); ctx.arc(bx, by, 3.5, 0, 7); ctx.fill(); }
  // head: big, pale, with tufts of hair under the hat
  ctx.save(); ctx.translate(0, -400); ctx.rotate((o.nod || 0) + 0.03 * Math.sin(t * 1.3));
  ctx.fillStyle = "#8a7350"; for (const hx of [-58, 58]) { ctx.beginPath(); ctx.ellipse(hx, -18, 20, 30, hx < 0 ? 0.4 : -0.4, 0, 7); ctx.fill(); }
  const gh = ctx.createRadialGradient(-14, -20, 10, 0, 0, 70); gh.addColorStop(0, "#f7e6cf"); gh.addColorStop(1, C.skin2);
  ctx.fillStyle = gh; ctx.beginPath(); ctx.ellipse(0, 0, 56, 64, 0, 0, 7); ctx.fill();
  ctx.fillStyle = "#e7b99a"; ctx.beginPath(); ctx.ellipse(4, 6, 17, 22, 0, 0, 7); ctx.fill();                // the big nose
  ctx.fillStyle = "#1a1410";
  for (const ex of [-22, 22]) { ctx.beginPath(); ctx.ellipse(ex + look, -12, 6, o.mood === "liar" ? 3.5 : 7, 0, 0, 7); ctx.fill(); }
  ctx.strokeStyle = "#5b4630"; ctx.lineWidth = 4;
  for (const ex of [-22, 22]) { ctx.beginPath(); ctx.moveTo(ex - 12, -30 - (o.mood === "liar" ? 0 : 4)); ctx.quadraticCurveTo(ex, -38, ex + 12, -30); ctx.stroke(); }
  ctx.fillStyle = "#5a1f1a";
  if (talk > 0.05) { ctx.beginPath(); ctx.ellipse(2, 36, 18, 4 + 12 * talk, 0, 0, 7); ctx.fill(); }
  else { ctx.strokeStyle = "#5a1f1a"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-18, 34); ctx.quadraticCurveTo(2, 46, 22, 32); ctx.stroke(); }
  if (o.mood === "liar") { ctx.fillStyle = "rgba(190,230,240,0.85)"; ctx.beginPath(); ctx.ellipse(48, -30, 6, 10, 0, 0, 7); ctx.fill(); }
  // the hat: tall, tilted, with the 10/6 ticket
  ctx.save(); ctx.translate(0, -48); ctx.rotate(-0.08);
  const gt2 = ctx.createLinearGradient(-60, 0, 60, 0); gt2.addColorStop(0, "#151417"); gt2.addColorStop(0.3, "#46454d"); gt2.addColorStop(0.45, C.hatCol); gt2.addColorStop(1, "#111013");
  ctx.fillStyle = gt2; ctx.beginPath(); ctx.ellipse(0, 0, 84, 18, 0, 0, 7); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-52, -4); ctx.lineTo(-62, -170); ctx.quadraticCurveTo(0, -186, 62, -170); ctx.lineTo(52, -4); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#d8ccae"; ctx.beginPath(); ctx.moveTo(-53, -22); ctx.lineTo(53, -22); ctx.lineTo(54, -46); ctx.lineTo(-54, -46); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#f6f1e3"; ctx.save(); ctx.translate(26, -58); ctx.rotate(0.12); ctx.fillRect(-20, -14, 40, 28);
  ctx.fillStyle = "#2a2a2a"; ctx.font = "16px Georgia, serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText("10/6", 0, 1); ctx.restore();
  ctx.restore();
  ctx.restore();
  ctx.restore();
}
/* The Cheshire Cat: a striped tabby (not the film's pink) floating in the air, curled, with the enormous grin.
   fade 0..1 vanishes everything but the grin, as in chapter 6. talk opens the grin a little; mood "smug" narrows the eyes. */
function cheshire(ctx, x, y, s, o = {}) {
  const t = o.t || 0, fade = P.clamp(o.fade || 0), talk = o.talk || 0, bob = 8 * Math.sin(t * 1.4);
  ctx.save(); ctx.translate(x, y + bob); ctx.scale(s, s);
  ctx.globalAlpha = 1 - fade;
  // tail
  ctx.strokeStyle = C.tabby; ctx.lineWidth = 26; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(110, 110); ctx.bezierCurveTo(200, 90, 210, -10, 160, -40 + 10 * Math.sin(t * 2)); ctx.stroke();
  ctx.strokeStyle = C.stripe; ctx.lineWidth = 26; ctx.setLineDash([12, 16]);
  ctx.beginPath(); ctx.moveTo(110, 110); ctx.bezierCurveTo(200, 90, 210, -10, 160, -40 + 10 * Math.sin(t * 2)); ctx.stroke(); ctx.setLineDash([]);
  // body, curled
  const gb = ctx.createRadialGradient(-20, 70, 20, 0, 90, 170); gb.addColorStop(0, "#a8987f"); gb.addColorStop(1, "#6d604f");
  ctx.fillStyle = gb; ctx.beginPath(); ctx.ellipse(10, 100, 150, 72, 0, 0, 7); ctx.fill();
  ctx.strokeStyle = C.stripe; ctx.lineWidth = 9;
  for (let k = -3; k <= 3; k++) { ctx.beginPath(); ctx.arc(10 + k * 38, 40, 70, 0.35 * Math.PI, 0.65 * Math.PI); ctx.stroke(); }
  for (const px of [-90, -40]) { ctx.fillStyle = "#b3a58f"; ctx.beginPath(); ctx.ellipse(px, 160, 30, 16, 0, 0, 7); ctx.fill(); }
  // head
  for (const sx of [-1, 1]) {
    ctx.fillStyle = C.tabby; ctx.beginPath(); ctx.moveTo(sx * 30, -78); ctx.lineTo(sx * 92, -120); ctx.lineTo(sx * 84, -40); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#d4a39b"; ctx.beginPath(); ctx.moveTo(sx * 44, -76); ctx.lineTo(sx * 84, -102); ctx.lineTo(sx * 78, -52); ctx.closePath(); ctx.fill();
  }
  const gh = ctx.createRadialGradient(-20, -30, 10, 0, -10, 110); gh.addColorStop(0, "#b4a48a"); gh.addColorStop(1, "#7a6c58");
  ctx.fillStyle = gh; ctx.beginPath(); ctx.ellipse(0, -10, 100, 86, 0, 0, 7); ctx.fill();
  ctx.fillStyle = "#c9bca5"; for (const sx of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sx * 74, 22, 34, 30, 0, 0, 7); ctx.fill(); }   // cheek fluff
  ctx.strokeStyle = C.stripe; ctx.lineWidth = 7;
  for (const sx of [-14, 0, 14]) { ctx.beginPath(); ctx.moveTo(sx, -94); ctx.lineTo(sx * 1.4, -62); ctx.stroke(); }
  // eyes
  const ey = -34, smug = o.mood === "smug";
  for (const sx of [-1, 1]) {
    ctx.fillStyle = C.eye; ctx.beginPath();
    if (smug) ctx.ellipse(sx * 38, ey + 4, 22, 8, 0, Math.PI, 0); else ctx.ellipse(sx * 38, ey, 22, 16, sx * 0.15, 0, 7);
    ctx.fill();
    ctx.fillStyle = "#121008"; ctx.beginPath(); ctx.ellipse(sx * 38, ey + (smug ? 2 : 0), 4, smug ? 5 : 13, 0, 0, 7); ctx.fill();
  }
  ctx.fillStyle = "#c98f88"; ctx.beginPath(); ctx.moveTo(-10, -4); ctx.lineTo(10, -4); ctx.lineTo(0, 8); ctx.closePath(); ctx.fill();   // nose
  ctx.strokeStyle = "rgba(240,235,220,0.7)"; ctx.lineWidth = 2;
  for (const sx of [-1, 1]) for (const k of [-10, 0, 10]) { ctx.beginPath(); ctx.moveTo(sx * 60, 16 + k * 0.4); ctx.lineTo(sx * 140, 4 + k * 1.4); ctx.stroke(); }
  ctx.globalAlpha = 1;
  // the grin stays even when the cat fades
  const gw = 92, open = 10 + 14 * talk;
  ctx.fillStyle = "#2a0d0d"; ctx.beginPath(); ctx.moveTo(-gw, 22); ctx.quadraticCurveTo(0, 70 + open, gw, 22); ctx.quadraticCurveTo(0, 40, -gw, 22); ctx.fill();
  ctx.fillStyle = C.grin;
  for (let k = -7; k <= 7; k++) {
    const tx = k * 12, ty = 22 + (Math.abs(k) < 8 ? (1 - (k / 8) ** 2) * 22 : 0);
    ctx.beginPath(); ctx.moveTo(tx - 5, ty); ctx.lineTo(tx + 5, ty); ctx.lineTo(tx, ty + 12 + 4 * (1 - Math.abs(k) / 8)); ctx.closePath(); ctx.fill();
  }
  ctx.strokeStyle = C.grin; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-gw, 22); ctx.quadraticCurveTo(0, 70 + open, gw, 22); ctx.stroke();
  ctx.restore();
  if (o.lit) P.glow(ctx, x, y - 20 * s + bob, 120 * s, C.eye, 0.12 * o.lit * (1 - fade));
}
/* The Queen of Hearts: a playing-card queen (Tenniel's), crown, red and ivory robe with hearts, a heart sceptre.
   talk opens her mouth, point 0..1 swings her arm to point left (at the Cat), mood "smug" narrows her eyes. */
function queen(ctx, x, y, s, o = {}) {
  const talk = o.talk || 0, t = o.t || 0, point = P.clamp(o.point || 0);
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.fillStyle = "rgba(60,40,20,0.12)"; ctx.beginPath(); ctx.ellipse(18, -200, 140, 230, 0, 0, 7); ctx.fill();
  // robe: a stiff card shape, red sides, ivory front with hearts, gold trim
  ctx.fillStyle = C.red; ctx.beginPath(); ctx.moveTo(-70, -300); ctx.lineTo(-130, 0); ctx.lineTo(130, 0); ctx.lineTo(70, -300); ctx.closePath(); ctx.fill();
  const gi = ctx.createLinearGradient(-50, 0, 50, 0); gi.addColorStop(0, "#d9cfb8"); gi.addColorStop(0.5, C.ivory); gi.addColorStop(1, "#cdbf9f");
  ctx.fillStyle = gi; ctx.beginPath(); ctx.moveTo(-34, -290); ctx.lineTo(-62, 0); ctx.lineTo(62, 0); ctx.lineTo(34, -290); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = C.gold; ctx.lineWidth = 6; ctx.stroke();
  const heart = (hx, hy, r, col) => { ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(hx, hy + r); ctx.bezierCurveTo(hx - r * 1.9, hy - r * 0.3, hx - r, hy - r * 1.7, hx, hy - r * 0.7); ctx.bezierCurveTo(hx + r, hy - r * 1.7, hx + r * 1.9, hy - r * 0.3, hx, hy + r); ctx.fill(); };
  for (const hy of [-230, -170, -110, -50]) heart(0, hy, 14, "#b8302c");
  for (const [hx, hy] of [[-96, -60], [96, -60], [-84, -150], [84, -150]]) heart(hx, hy, 11, C.gold);
  // shoulders and collar
  ctx.fillStyle = C.gold; ctx.beginPath(); ctx.ellipse(0, -300, 84, 22, 0, 0, 7); ctx.fill();
  ctx.fillStyle = "#f4ecd8"; ctx.beginPath(); ctx.ellipse(0, -318, 64, 18, 0, 0, 7); ctx.fill();
  // sceptre arm (right)
  ctx.strokeStyle = C.red; ctx.lineWidth = 30; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(70, -290); ctx.quadraticCurveTo(116, -240, 104, -190); ctx.stroke();
  ctx.strokeStyle = C.gold; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(104, -190); ctx.lineTo(118, -380); ctx.stroke();
  heart(119, -400, 20, "#c8302c");
  ctx.fillStyle = C.skin; ctx.beginPath(); ctx.arc(104, -194, 15, 0, 7); ctx.fill();
  // pointing arm (left): from resting to pointing at the Cat
  const ang = P.lerp(1.9, 3.05, P.ease.out(point));
  ctx.strokeStyle = C.red; ctx.lineWidth = 30;
  const ax = -70 + Math.cos(ang) * 110, ay = -290 + Math.sin(ang) * 110 * (point > 0 ? 0.55 : 1);
  ctx.beginPath(); ctx.moveTo(-70, -290); ctx.lineTo(ax, ay); ctx.stroke();
  ctx.fillStyle = C.skin; ctx.beginPath(); ctx.arc(ax, ay, 15, 0, 7); ctx.fill();
  if (point > 0.3) { ctx.strokeStyle = C.skin; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(ax - 26 * point, ay - 2); ctx.stroke(); }
  // head: round, heavy-jawed, stern
  ctx.save(); ctx.translate(0, -380); ctx.rotate(0.03 * Math.sin(t * 1.1));
  ctx.fillStyle = "#2a1a14"; ctx.beginPath(); ctx.ellipse(0, -30, 62, 40, 0, Math.PI, 0); ctx.fill();
  const gh = ctx.createRadialGradient(-14, -14, 10, 0, 6, 76); gh.addColorStop(0, "#f6e2c8"); gh.addColorStop(1, C.skin2);
  ctx.fillStyle = gh; ctx.beginPath(); ctx.ellipse(0, 4, 58, 64, 0, 0, 7); ctx.fill();
  ctx.fillStyle = "#e8b8a0"; ctx.beginPath(); ctx.ellipse(0, 44, 46, 20, 0, 0, Math.PI); ctx.fill();    // jowls
  ctx.fillStyle = "#e3a58c"; for (const sx of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sx * 34, 18, 12, 8, 0, 0, 7); ctx.fill(); }
  ctx.fillStyle = "#1a1410"; const smug = o.mood === "smug";
  for (const sx of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sx * 22, -6, 6, smug ? 2.5 : 6, 0, 0, 7); ctx.fill(); }
  ctx.strokeStyle = "#3a2418"; ctx.lineWidth = 5;
  for (const sx of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sx * 8, -20); ctx.lineTo(sx * 36, -28 + (smug ? 4 : 0)); ctx.stroke(); }   // angry brows
  ctx.fillStyle = "#e7b99a"; ctx.beginPath(); ctx.ellipse(0, 10, 9, 13, 0, 0, 7); ctx.fill();
  ctx.fillStyle = "#6a1f1a";
  if (talk > 0.05) { ctx.beginPath(); ctx.ellipse(0, 36, 16, 4 + 13 * talk, 0, 0, 7); ctx.fill(); }
  else { ctx.strokeStyle = "#6a1f1a"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-16, 40); ctx.quadraticCurveTo(0, 30 + (smug ? 14 : 0), 16, 40); ctx.stroke(); }
  // crown
  ctx.fillStyle = C.gold; ctx.beginPath(); ctx.moveTo(-46, -52); ctx.lineTo(-52, -104); ctx.lineTo(-26, -78); ctx.lineTo(0, -116); ctx.lineTo(26, -78); ctx.lineTo(52, -104); ctx.lineTo(46, -52); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#c8302c"; for (const cx of [-26, 0, 26]) { ctx.beginPath(); ctx.arc(cx, -62, 6, 0, 7); ctx.fill(); }
  ctx.restore();
  ctx.restore();
}
/* You, as Alice from behind: long fair hair, a blue ribbon, the yellow dress and white pinafore bow of the 1890
   coloured edition. */
function alice(ctx, x, y, h, o = {}) {
  const s = h / 300, wk = o.walk || 0, step = wk ? Math.sin(wk * 6) : 0;
  ctx.save(); ctx.translate(x, y - Math.abs(step) * 4 * s); ctx.scale(s, s);
  ctx.strokeStyle = "#e9e2d2"; ctx.lineWidth = 16; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(-14, -90); ctx.lineTo(-16 - step * 12, 0); ctx.moveTo(14, -90); ctx.lineTo(16 + step * 12, 0); ctx.stroke();
  const gd = ctx.createLinearGradient(-60, 0, 60, 0); gd.addColorStop(0, "#b8932e"); gd.addColorStop(0.45, C.dress); gd.addColorStop(1, "#a8862a");
  ctx.fillStyle = gd; ctx.beginPath(); ctx.moveTo(-34, -210); ctx.quadraticCurveTo(-70, -130, -66, -80); ctx.lineTo(66, -80); ctx.quadraticCurveTo(70, -130, 34, -210); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = C.dress; ctx.lineWidth = 14;
  ctx.beginPath(); ctx.moveTo(-30, -200); ctx.quadraticCurveTo(-48, -160, -44, -120); ctx.moveTo(30, -200); ctx.quadraticCurveTo(48, -160, 44, -120); ctx.stroke();
  ctx.strokeStyle = "#f4f0e6"; ctx.lineWidth = 7;                                                     // pinafore straps
  ctx.beginPath(); ctx.moveTo(-22, -212); ctx.lineTo(16, -140); ctx.moveTo(22, -212); ctx.lineTo(-16, -140); ctx.stroke();
  ctx.fillStyle = "#f4f0e6"; ctx.beginPath(); ctx.ellipse(-20, -140, 20, 12, -0.5, 0, 7); ctx.ellipse(20, -140, 20, 12, 0.5, 0, 7); ctx.fill();   // the bow
  ctx.beginPath(); ctx.arc(0, -140, 7, 0, 7); ctx.fill();
  const gh = ctx.createLinearGradient(0, -280, 0, -150); gh.addColorStop(0, "#d6b26a"); gh.addColorStop(1, "#b9924c");
  ctx.fillStyle = gh; ctx.beginPath(); ctx.ellipse(0, -248, 36, 40, 0, 0, 7); ctx.fill();
  ctx.beginPath(); ctx.moveTo(-34, -248); ctx.quadraticCurveTo(-46, -190, -30, -158); ctx.lineTo(30, -158); ctx.quadraticCurveTo(46, -190, 34, -248); ctx.fill();
  ctx.strokeStyle = C.ribbon; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(0, -252, 36, Math.PI * 1.08, Math.PI * 1.92); ctx.stroke();
  ctx.restore();
}

// ------------------------------------------------------------------ the room and the light
function drops(ctx, t, lv) {
  const R = P.rng(5);
  for (let i = 0; i < 4; i++) {
    const x = -100 + R() * 1280, rate = 0.45 + R() * 0.25, ph = (t * rate + R()) % 1;
    if (ph < 0.75) {
      const y = P.lerp(-80, lv, (ph / 0.75) ** 2), r = 12;
      ctx.save(); ctx.fillStyle = "rgba(120,190,215,0.8)"; ctx.beginPath(); ctx.moveTo(x, y - r * 2.6); ctx.quadraticCurveTo(x + r, y - r * 0.3, x, y + r); ctx.quadraticCurveTo(x - r, y - r * 0.3, x, y - r * 2.6); ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.8)"; ctx.beginPath(); ctx.arc(x - 3, y - 2, 3, 0, 7); ctx.fill(); ctx.restore();
    } else {
      const k = (ph - 0.75) / 0.25;
      ctx.save(); ctx.strokeStyle = `rgba(255,255,255,${0.8 * (1 - k)})`; ctx.lineWidth = 3;
      for (const m of [1, 0.6]) { ctx.beginPath(); ctx.ellipse(x, lv + 2, 70 * k * m + 6, 10 * k * m + 2, 0, 0, 7); ctx.stroke(); }
      ctx.restore();
    }
  }
}
/* The hall. o: lit {hatter, cat, queen} 0..1, talk {..}, mood {..}, open + light (the Hatter's door), catFade,
   point (the Queen's arm), nod {hatter}, figure {x, y, h, walk} or false. */
function room(ctx, f, o = {}) {
  const gt = P.time(f), t = gt, lv = level(gt);
  hallWall(ctx, gt);
  floor(ctx);
  P.caustics(ctx, -400, 1480, lv - 6, 110, t, 0.08);
  const lit = o.lit || {};
  for (const n of NAMES) door(ctx, DX[n], 700, 1340, 236, { sign: n, open: n === "hatter" ? (o.open || 0) : 0, light: n === "hatter" ? (o.light || 0) : 0, signGlow: lit[n] || 0, t });
  lamp(ctx, 370, 360, t); lamp(ctx, 710, 360, t + 2);
  const talk = o.talk || {}, mood = o.mood || {};
  const step = P.ease.inout(P.clamp(o.step || 0));   // the Hatter steps aside (with a little bow) when his door opens
  hatter(ctx, DX.hatter - 175 * step, FEET, 0.82, { talk: talk.hatter, mood: mood.hatter, nod: ((o.nod || {}).hatter || 0) + 0.16 * Math.sin(Math.PI * P.clamp(step * 1.4)), t });
  cheshire(ctx, DX.cat, HEADY.cat, 0.9, { talk: talk.cat, mood: mood.cat, fade: o.catFade || 0, lit: lit.cat, t });
  queen(ctx, DX.queen, FEET, 0.88, { talk: talk.queen, mood: mood.queen, point: o.point || 0, t });
  if (o.light) {
    P.rays(ctx, DX.hatter, 1020, Math.PI * 0.18, 1.6, 1500, 0.2 * o.light, "#fff0c8", t, 11, 4);
  }
  drops(ctx, t, lv);
  P.water(ctx, lv, t, { refl: 0.55, glint: (o.light || 0) > 0.3 ? "#ffe6a8" : P.PAL.foam });
  if (o.light) {
    ctx.save(); P.screen(ctx); ctx.globalCompositeOperation = "lighter";
    const [sx, sy] = P.toScreen(DX.hatter, lv);
    const g = ctx.createLinearGradient(0, sy, 0, P.H); g.addColorStop(0, P.rgba("#ffe0a0", 0.45 * o.light)); g.addColorStop(1, P.rgba("#ffe0a0", 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(sx - 60, sy); ctx.lineTo(sx + 60, sy); ctx.lineTo(sx + 520, P.H); ctx.lineTo(sx - 300, P.H); ctx.fill();
    ctx.restore();
  }
  if (o.figure !== false) {
    const fg = Object.assign({ x: 540, y: 1945, h: 330, walk: 0 }, o.figure || {}), s = fg.h / 300;
    const [x0, wy] = P.toScreen(fg.x - 62 * s, fg.y - fg.h * 0.36), [x1] = P.toScreen(fg.x + 62 * s, 0);
    ctx.save(); P.screen(ctx); ctx.beginPath(); ctx.rect(0, 0, P.W, wy); ctx.clip(); camera(ctx, CAMNOW);
    alice(ctx, fg.x, fg.y, fg.h, { walk: fg.walk }); ctx.restore();
    ctx.save(); P.screen(ctx); ctx.beginPath(); ctx.rect(0, wy, P.W, P.H - wy); ctx.clip(); camera(ctx, CAMNOW);
    ctx.globalAlpha = 0.3; alice(ctx, fg.x, fg.y, fg.h, { walk: fg.walk }); ctx.restore();
    ctx.save(); P.screen(ctx); ctx.strokeStyle = "rgba(207,232,236,0.5)"; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.ellipse((x0 + x1) / 2, wy, (x1 - x0) * 0.62, 8 * CAMNOW.z, 0, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
  }
}
/* darkness with warm pools (the two lamps, you, and whoever matters), the vignette and the pocket-watch clock */
function finish(ctx, f, lights, o = {}) {
  const gt = P.time(f);
  camera(ctx, CAMNOW);
  // daylight: a soft warm dimming away from whoever matters (a third of the old darkness), never a dark vault
  const L = [{ x: 370, y: 420, r: 420, k: 0.8 }, { x: 710, y: 420, r: 420, k: 0.8 }, { x: 560, y: 1820, r: 420, k: 0.9 }].concat(lights || []);
  P.darkness(ctx, L, (o.dark === undefined ? 0.6 : o.dark) * 0.28, "#6b4a2a");
  P.vignette(ctx, 0.5);
  if (o.clock !== false) watch(ctx, secsLeft(gt), o.clockA === undefined ? 1 : o.clockA);
  P.screen(ctx);
}
function watch(ctx, secs, a) {
  if (a <= 0) return;
  P.timer(ctx, secs, { alpha: 0.95 * a });
  ctx.save(); P.screen(ctx); ctx.globalAlpha = a;
  const U = P.U, x = P.W - 46 * U - P.measure(ctx, "0:00", 92 * U, 400, { font: "hand" }) - 40 * U, y = 92 * U;
  ctx.strokeStyle = "#d7ab4a"; ctx.lineWidth = 4 * U; ctx.fillStyle = "rgba(246,236,210,0.92)";
  ctx.beginPath(); ctx.arc(x, y, 26 * U, 0, 7); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.arc(x, y - 33 * U, 6 * U, 0, 7); ctx.stroke();
  ctx.strokeStyle = "#2a2018"; ctx.lineWidth = 3 * U; const ang = -Math.PI / 2 + (60 - secs) / 60 * Math.PI * 2;
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(ang) * 18 * U, y + Math.sin(ang) * 18 * U); ctx.moveTo(x, y); ctx.lineTo(x, y - 12 * U); ctx.stroke();
  ctx.restore();
}
const pool = (n, k, r = 300) => ({ x: DX[n], y: HEADY[n] + 60, r, k });
const TOPFIT = () => (P.WIDE ? 560 : P.W - 110);   // top lines clear the clock on the 7:8 cut

// ------------------------------------------------------------------ 0-3. the hook, the doors, the cast, the rule
function S_open(ctx, t, T, sh, f) {
  const b = sh.beats;
  camera(ctx, P.drift(t, T, [540, 1010, 0.9], [540, 1030, 1.0]));
  room(ctx, f, { lit: {} });
  finish(ctx, f, NAMES.map((n) => pool(n, 0.45)), { clockA: P.prog(t, b.minute, 0.3) });
  P.title(ctx, ["CAN YOU SOLVE THE", "WONDERLAND", "RIDDLE?"], f, 1);
}
function S_doors(ctx, t, T, sh, f) {
  const b = sh.beats;
  camera(ctx, P.drift(t, T, [540, 1010, 1.12], [520, 1000, 1.18]));
  room(ctx, f, { figure: { y: 1960 } });
  finish(ctx, f, NAMES.map((n) => ({ x: DX[n], y: 1010, r: 300, k: 0.6 })));
  camera(ctx, CAMNOW);
  NAMES.forEach((n, i) => {
    P.pen(ctx, P.loop(DX[n], 1020, 150, 345, 3 + i), { k: P.prog(t, [b.d1, b.d2, b.d3][i], 0.45), boil: f, w: 8, alpha: 0.9 });
    P.hand(ctx, "?", DX[n], 560, { size: 150, k: P.pop(t, b.q + i * 0.12), boil: f });
  });
  P.screen(ctx);
  P.hand(ctx, "ONE LEADS TO THE GARDEN", P.W / 2, P.H * (P.WIDE ? 0.11 : 0.16), { size: 92 * P.U, k: P.pop(t, b.garden), boil: f , fitW: TOPFIT() });
}
function S_guards(ctx, t, T, sh, f) {
  const b = sh.beats, e = { hatter: P.prog(t, b.g1, 0.35), cat: P.prog(t, b.g2, 0.35), queen: P.prog(t, b.g3, 0.35) };
  camera(ctx, P.drift(t, T, [540, 1060, 1.2], [540, 1040, 1.28]));
  room(ctx, f, { lit: e, catFade: 1 - P.ease.out(P.prog(t, b.g2 - 0.2, 0.7)), nod: { hatter: 0.12 * Math.sin(Math.PI * P.prog(t, b.g1, 0.6)) }, figure: { y: 2000 } });
  finish(ctx, f, NAMES.map((n) => pool(n, 0.2 + 0.8 * e[n])), { dark: 0.7 });
  P.screen(ctx);
  NAMES.forEach((n, i) => P.hand(ctx, LABEL[n], P.W * (0.19 + 0.31 * i), P.H * (P.WIDE ? 0.2 : 0.3), { size: 58 * P.U, color: NAMECOL[n], k: P.pop(t, [b.g1, b.g2, b.g3][i]), boil: f }));
}
function S_rule(ctx, t, T, sh, f) {
  const b = sh.beats;
  camera(ctx, P.drift(t, T, [540, 1040, 1.05], [540, 1030, 1.1]));
  room(ctx, f, { lit: { hatter: 0.6, cat: 0.6, queen: 0.6 } });
  finish(ctx, f, NAMES.map((n) => pool(n, 0.7)), { dark: 0.7 });
  const U = P.U, W = P.W, H = P.H, y = H * (P.WIDE ? 0.15 : 0.19);
  P.hand(ctx, "EXACTLY ONE", W / 2, y, { size: 150 * U, k: P.pop(t, 0), boil: f , fitW: TOPFIT() });
  P.hand(ctx, "TELLS THE TRUTH", W / 2, y + 140 * U, { size: 120 * U, k: P.pop(t, b.truth), boil: f , fitW: TOPFIT() });
  P.pen(ctx, [[W / 2 - 230 * U, y + 214 * U], [W / 2 + 230 * U, y + 206 * U]], { k: P.prog(t, b.truth + 0.3, 0.4), boil: f, w: 7 * U });
}

// ------------------------------------------------------------------ 4-6. each one speaks
function claim(ctx, n, k1, k2, f) {
  const U = P.U, W = P.W, H = P.H, y = H * (P.WIDE ? 0.15 : 0.19), size = 112 * U;
  P.hand(ctx, LABEL[n] + " SAYS:", W / 2, y - size * 0.95, { size: size * 0.55, color: NAMECOL[n], k: 1, boil: f , fitW: TOPFIT() });
  P.hand(ctx, CLAIM[n][0], W / 2, y, { size, k: k1, boil: f , fitW: TOPFIT() });
  P.hand(ctx, CLAIM[n][1], W / 2, y + size * 0.98, { size: Math.min(size, size * 900 * U / P.measure(ctx, CLAIM[n][1], size)), k: k2, boil: f + 1 , fitW: TOPFIT() });
  return { y2: y + size * 0.98, size };
}
const CLOSE = { hatter: [200, 1150, 1.75], cat: [540, 1060, 2.0], queen: [880, 1160, 1.85] };
function speaker(ctx, t, T, sh, f, n, o = {}) {
  const b = sh.beats, c = CLOSE[n];
  camera(ctx, o.cam || P.drift(t, T, c, [c[0], c[1] - 10, c[2] * 1.07]));
  const on = t >= (b.says || 0) && t < (b.end || 99), talk = {}; talk[n] = on ? 0.5 + 0.5 * Math.abs(Math.sin(t * 13)) : 0;
  const lit = {}; lit[n] = 1;
  room(ctx, f, Object.assign({ lit, talk, figure: false }, o.room || {}));
  finish(ctx, f, [pool(n, 1, 360)], { dark: 0.78 });
  return claim(ctx, n, P.pop(t, b.l1), P.pop(t, b.l2), f);
}
function underline(ctx, r, word, line, t, t0, f, col, fromRight) {
  const full = P.measure(ctx, line, r.size), w = P.measure(ctx, word, r.size), nx = fromRight ? P.W / 2 + full / 2 - w : P.W / 2 - full / 2;
  P.pen(ctx, [[nx, r.y2 + r.size * 0.4], [nx + w, r.y2 + r.size * 0.38]], { k: P.prog(t, t0, 0.25), boil: f, w: 7 * P.U, color: col });
}
function S_hatter(ctx, t, T, sh, f) { const r = speaker(ctx, t, T, sh, f, "hatter"); underline(ctx, r, "NOT", CLAIM.hatter[1], t, sh.beats.not, f, NAMECOL.hatter); }
function S_cat(ctx, t, T, sh, f) { speaker(ctx, t, T, sh, f, "cat"); }
function S_queen(ctx, t, T, sh, f) {
  const b = sh.beats;
  const r = speaker(ctx, t, T, sh, f, "queen", { room: { point: P.prog(t, b.l1, 0.4) } });
  underline(ctx, r, "LYING.", CLAIM.queen[1], t, b.lying, f, NAMECOL.queen, true);
}

// ------------------------------------------------------------------ 7-8. the board, pause, countdown
function board(ctx, t, T, sh, f, ks, o = {}) {
  camera(ctx, P.drift(t, T, o.c0 || [540, 1000, 1.0], o.c1 || [540, 990, 1.03]));
  room(ctx, f, { lit: { hatter: 0.55, cat: 0.55, queen: 0.55 }, figure: { y: 1985 } });
  finish(ctx, f, NAMES.map((n) => pool(n, 0.75, 300)), { dark: 0.62, clock: o.clock });
  camera(ctx, CAMNOW);
  const sz = P.WIDE ? 62 : 54;
  NAMES.forEach((n, i) => {
    const k = ks[i];
    P.hand(ctx, LABEL[n], DX[n], 452 - (P.WIDE ? 30 : 0), { size: sz * 0.85, color: NAMECOL[n], k, boil: f + i });
    const fit = Math.min(sz, sz * 300 / Math.max(...CLAIM[n].map((L) => P.measure(ctx, L, sz))));
    P.hand(ctx, CLAIM[n].join("\n"), DX[n], 548 - (P.WIDE ? 6 : 0), { size: fit, k, boil: f + i, lh: 1.0 });
  });
  P.screen(ctx);
  const U = P.U, W = P.W, H = P.H;
  if (!o.noRule) {
    P.hand(ctx, RULE, W / 2, H * (P.WIDE ? 0.08 : 0.115), { size: 70 * U, k: ks[0], boil: f , fitW: TOPFIT() });
    P.hand(ctx, QUESTION, W / 2, H * (P.WIDE ? 0.15 : 0.165), { size: 100 * U, k: o.q, boil: f , fitW: TOPFIT() });
  }
}
function S_board(ctx, t, T, sh, f) { const b = sh.beats; board(ctx, t, T, sh, f, [P.pop(t, b.c1), P.pop(t, b.c2), P.pop(t, b.c3)], { q: P.pop(t, b.q) }); }
function S_pause(ctx, t, T, sh, f) {
  const b = sh.beats;
  board(ctx, t, T, sh, f, [1, 1, 1], { q: 1, c0: [540, 990, 1.03], c1: [540, 985, 1.06], noRule: t >= b.c3 - 0.05 });
  const U = P.U, W = P.W, H = P.H;
  if (t < b.c3 - 0.05) {
    P.stamp(ctx, "PAUSE NOW", W / 2, H * (P.WIDE ? 0.6 : 0.62), P.pop(t, b.pause), { size: 110 * U, color: "#2b1d14", rot: -0.05 });
  } else {
    ctx.save(); P.screen(ctx);
    const gh = H * (P.WIDE ? 0.21 : 0.3), g = ctx.createLinearGradient(0, 0, 0, gh); g.addColorStop(0, "rgba(251,243,226,0.95)"); g.addColorStop(1, "rgba(251,243,226,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, gh); ctx.restore();
    const n = t < b.c2 ? 3 : t < b.c1 ? 2 : 1, t0 = n === 3 ? b.c3 : n === 2 ? b.c2 : b.c1, y = H * (P.WIDE ? 0.1 : 0.13);
    P.hand(ctx, "ANSWER IN:", W / 2 - 40 * U, y, { size: 104 * U, align: "right", boil: f , fitW: TOPFIT() });
    P.hand(ctx, String(n), W / 2 - 10 * U, y - 6 * U, { size: 230 * U, align: "left", k: P.pop(t, t0, 0.25), boil: f, font: "hand" , fitW: TOPFIT() });
  }
}

// ------------------------------------------------------------------ 9-13. the solution
const PAIR_CAM = [710, 1060, 1.42];
const TAGY = 800;
function pairScene(ctx, t, T, f, o = {}) {
  camera(ctx, P.drift(t, T, o.c0 || PAIR_CAM, o.c1 || [710, 1050, 1.47]));
  room(ctx, f, Object.assign({ lit: { cat: 0.9, queen: 0.9 }, figure: false }, o.room || {}));
  finish(ctx, f, [pool("cat", 1, 280), pool("queen", 1, 280)].concat(o.lights || []), { dark: o.dark || 0.8 });
  camera(ctx, CAMNOW);
}
function S_pair(ctx, t, T, sh, f) {
  const b = sh.beats, gk = 1 - P.prog(t, 0, 0.6);
  pairScene(ctx, t, T, f, { c0: [540, 1040, 1.05], c1: PAIR_CAM, lights: [pool("hatter", gk, 300)] });
  P.pen(ctx, [[DX.cat + 70, TAGY + 20], [710, TAGY - 50], [DX.queen - 70, TAGY + 20]], { k: P.prog(t, b.link, 0.5), boil: f, w: 7 });
  P.hand(ctx, "THE CAT", DX.cat, TAGY - 70, { size: 62, color: NAMECOL.cat, k: P.pop(t, b.pair), boil: f });
  P.hand(ctx, "THE QUEEN", DX.queen, TAGY - 70, { size: 62, color: NAMECOL.queen, k: P.pop(t, b.link), boil: f });
}
function tags(ctx, f, catTrue, queenTrue, kc, kq) {
  for (const [n, ok, k] of [["cat", catTrue, kc], ["queen", queenTrue, kq]]) {
    if (k <= 0) continue;
    P.mark(ctx, ok ? "check" : "cross", DX[n], TAGY - 60, 44, { k: Math.min(1, k * 1.4), boil: f });
    P.hand(ctx, ok ? "TRUTH" : "LIE", DX[n], TAGY + 26, { size: 66, color: ok ? "#3d7a33" : "#b8302c", k, boil: f });
  }
}
function S_if1(ctx, t, T, sh, f) {
  const b = sh.beats;
  pairScene(ctx, t, T, f);
  P.screen(ctx); P.hand(ctx, "IF THE CAT IS HONEST...", P.W / 2, P.H * (P.WIDE ? 0.09 : 0.105), { size: 90 * P.U, k: P.pop(t, 0), boil: f , fitW: TOPFIT() });
  camera(ctx, CAMNOW); tags(ctx, f, true, false, P.prog(t, b.s, 0.3), P.prog(t, b.b, 0.3));
}
function S_if2(ctx, t, T, sh, f) {
  const b = sh.beats;
  pairScene(ctx, t, T, f, { room: { point: P.prog(t, b.b - 0.3, 0.4) } });
  P.screen(ctx); P.hand(ctx, "IF THE CAT IS LYING...", P.W / 2, P.H * (P.WIDE ? 0.09 : 0.105), { size: 90 * P.U, k: P.pop(t, 0), boil: f , fitW: TOPFIT() });
  camera(ctx, CAMNOW); tags(ctx, f, false, true, P.prog(t, b.s, 0.3), P.prog(t, b.b, 0.3));
}
function S_either(ctx, t, T, sh, f) {
  const b = sh.beats;
  pairScene(ctx, t, T, f, { c0: [710, 1080, 1.42], c1: [710, 1080, 1.39] });
  P.pen(ctx, [[DX.cat - 90, 1415], [DX.cat - 80, 1460], [710, 1470], [710, 1510], [710, 1470], [DX.queen + 80, 1460], [DX.queen + 90, 1415]], { k: P.prog(t, b.brace, 0.5), boil: f, w: 8 });
  P.screen(ctx);
  P.hand(ctx, "ONE OF THESE TWO", P.W / 2, P.H * (P.WIDE ? 0.09 : 0.105), { size: 90 * P.U, k: P.pop(t, b.brace), boil: f , fitW: TOPFIT() });
  P.hand(ctx, "IS HONEST", P.W / 2, P.H * (P.WIDE ? 0.16 : 0.155), { size: 104 * P.U, k: P.pop(t, b.txt), boil: f, color: "#3d7a33" , fitW: TOPFIT() });
}
function S_only(ctx, t, T, sh, f) {
  const b = sh.beats, kg = P.prog(t, b.hat, 0.5);
  camera(ctx, P.drift(t, T, [600, 1050, 1.2], [470, 1050, 1.15], P.ease.inout));
  room(ctx, f, { lit: { cat: 0.8 * (1 - kg), queen: 0.8 * (1 - kg), hatter: kg }, figure: false });
  finish(ctx, f, [pool("cat", 1 - kg * 0.8, 300), pool("queen", 1 - kg * 0.8, 300), pool("hatter", kg, 330)], { dark: 0.8 });
  P.hand(ctx, "ONLY ONE", P.W / 2 + 120 * P.U, P.H * (P.WIDE ? 0.1 : 0.12), { size: 110 * P.U, k: P.pop(t, b.one), boil: f , fitW: TOPFIT() });
  P.hand(ctx, "SO...", P.W * 0.22, P.H * (P.WIDE ? 0.2 : 0.2), { size: 100 * P.U, k: P.pop(t, b.hat), boil: f, color: NAMECOL.hatter });
}

// ------------------------------------------------------------------ 14-15. the Hatter lies, his door opens
function S_hatterlie(ctx, t, T, sh, f) {
  const b = sh.beats, liar = t >= b.liar, c = CLOSE.hatter;
  camera(ctx, P.shake(P.drift(t, T, c, [c[0], c[1] - 10, c[2] * 1.07]), t, b.liar, 10));
  room(ctx, f, { lit: { hatter: 1 }, mood: { hatter: liar ? "liar" : undefined }, figure: false });
  finish(ctx, f, [pool("hatter", 1, 360)], { dark: 0.78 });
  P.hand(ctx, "THE HATTER IS...", P.W / 2, P.H * (P.WIDE ? 0.12 : 0.16), { size: 104 * P.U, k: P.pop(t, 0), boil: f , fitW: TOPFIT() });
  P.stamp(ctx, "LYING", P.W / 2, P.H * (P.WIDE ? 0.24 : 0.27), P.prog(t, b.liar, 0.35), { size: (P.WIDE ? 120 : 140) * P.U });
}
function S_opendoor(ctx, t, T, sh, f) {
  const b = sh.beats, open = P.prog(t, b.open, 1.4), light = P.ease.out(P.prog(t, b.open + 0.2, 1.8));
  camera(ctx, P.shake(P.drift(t, T, [420, 1080, 1.15], [330, 1060, 1.3]), t, b.open, 4));
  room(ctx, f, { lit: { hatter: 0.4, cat: 0.6, queen: 0.3 }, open, light, step: P.prog(t, b.open - 0.5, 1.1), figure: { y: 1965 } });
  finish(ctx, f, [{ x: DX.hatter, y: 1050, r: 700 * (0.3 + light), k: light }, pool("hatter", 0.5, 280)], { dark: 0.66 * (1 - 0.35 * light) });
  P.hand(ctx, "SO THE WAY OUT IS", P.W / 2, P.H * (P.WIDE ? 0.055 : 0.095), { size: 80 * P.U, k: P.pop(t, b.open), boil: f , fitW: TOPFIT() });
  P.hand(ctx, "THE HATTER'S DOOR", P.W / 2, P.H * (P.WIDE ? 0.125 : 0.15), { size: 120 * P.U, k: P.pop(t, b.light), boil: f, color: NAMECOL.hatter , fitW: TOPFIT() });
}

// ------------------------------------------------------------------ 16-17. into the garden, and the punchline
function S_escape(ctx, t, T, sh, f) {
  const b = sh.beats, k = P.ease.inout(P.prog(t, 0, T));
  camera(ctx, P.drift(t, T, [330, 1110, 1.25], [250, 1080, 1.45]));
  const fx = P.lerp(520, 230, k), fy = P.lerp(1945, 1460, k), fh = P.lerp(330, 150, k);
  room(ctx, f, { lit: { cat: 0.8 + 0.2 * P.prog(t, b.nod, 0.3) }, open: 1, light: 1, step: 1, talk: { cat: P.prog(t, b.nod, 0.2) * (1 - P.prog(t, b.nod + 0.6, 0.3)) * 0.6 }, mood: { cat: "smug" }, figure: { x: fx, y: fy, h: fh, walk: t } });
  finish(ctx, f, [{ x: DX.hatter, y: 1050, r: 1100, k: 1 }, pool("cat", 0.9, 300)], { dark: 0.5 });
  P.hand(ctx, "THE CAT TOLD THE TRUTH", P.W / 2, P.H * (P.WIDE ? 0.065 : 0.1), { size: 90 * P.U, k: P.pop(t, 0.1), boil: f, color: NAMECOL.cat , fitW: TOPFIT() });
}
function S_end(ctx, t, T, sh, f) {
  const b = sh.beats, card = P.prog(t, b.card, 0.5), c = CLOSE.queen;
  camera(ctx, P.drift(t, T, [c[0], c[1], c[2] * 0.95], [c[0], c[1] - 10, c[2] * 1.05]));
  room(ctx, f, { lit: { queen: 0.9 }, mood: { queen: t >= b.smug ? "smug" : undefined }, talk: { queen: t >= b.smug && t < b._p + 0.6 ? 0.3 + 0.4 * Math.abs(Math.sin(t * 9)) : 0 }, point: 1, open: 1, light: 0.6, figure: false });
  finish(ctx, f, [pool("queen", 1, 340)], { dark: 0.8, clock: false });
  if (card > 0) {
    ctx.save(); ctx.globalAlpha = card * 0.86; ctx.fillStyle = "#fbf3e2"; ctx.fillRect(0, 0, P.W, P.H); ctx.restore();
    P.hand(ctx, "A BRAND NEW RIDDLE", P.W / 2, P.H * 0.42, { size: 96 * P.U, k: card, boil: f , fitW: TOPFIT() });
    P.hand(ctx, "WRITTEN AND ANIMATED BY CLAUDE", P.W / 2, P.H * 0.42 + 90 * P.U, { size: 56 * P.U, k: card, boil: f, color: "#6b5a48" , fitW: TOPFIT() });
  }
}
