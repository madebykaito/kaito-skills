// sets.js: everything a lane is built from, drawn in code. Backdrops (behind, with parallax), grounds, props,
// weather and effects. Every random number is seeded, so a frame always draws the same way.
(function () {
  "use strict";
  function hash(n) { n = (n ^ 61) ^ (n >>> 16); n = n + (n << 3); n = n ^ (n >>> 4); n = Math.imul(n, 0x27d4eb2d); n = n ^ (n >>> 15); return (n >>> 0) / 4294967296; }
  function rnd(seed, i) { return hash((seed * 7919 + i * 104729 + 13) | 0); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function rgba(hex, a) {
    var h = hex.replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    return "rgba(" + parseInt(h.slice(0, 2), 16) + "," + parseInt(h.slice(2, 4), 16) + "," + parseInt(h.slice(4, 6), 16) + "," + a + ")";
  }
  function glow(ctx, x, y, r, col, a) {
    var g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, rgba(col, a)); g.addColorStop(1, rgba(col, 0));
    ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  // a stone: irregular polygon
  function stone(ctx, x, y, r, seed, fill, edge) {
    ctx.beginPath();
    var n = 6 + Math.floor(rnd(seed, 1) * 3);
    for (var i = 0; i < n; i++) {
      var a = i / n * Math.PI * 2 + rnd(seed, 2) * 0.6, rr = r * (0.72 + 0.35 * rnd(seed, i + 3));
      var px = x + Math.cos(a) * rr * 1.25, py = y + Math.sin(a) * rr * 0.85;
      if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py);
    }
    ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
    if (edge) { ctx.strokeStyle = edge; ctx.lineWidth = 1.5; ctx.stroke(); }
  }
  function ridge(ctx, w, base, amp, seed, off, step, col, capCol) {
    ctx.beginPath(); ctx.moveTo(-10, base + 60);
    var pts = [];
    for (var x = -step; x <= w + step; x += step / 4) {
      var k = (x + off) / step, i0 = Math.floor(k), f = k - i0;
      var a = rnd(seed, i0), b = rnd(seed, i0 + 1);
      var s = f * f * (3 - 2 * f);
      var y = base - amp * (a + (b - a) * s) - amp * 0.18 * Math.sin((x + off) / step * 7.1);
      pts.push([x, y]); ctx.lineTo(x, y);
    }
    ctx.lineTo(w + 10, base + 60); ctx.closePath(); ctx.fillStyle = col; ctx.fill();
    if (capCol) {
      ctx.strokeStyle = capCol; ctx.lineWidth = 2; ctx.beginPath();
      for (var j = 1; j < pts.length - 1; j++) if (pts[j][1] < pts[j - 1][1] && pts[j][1] < pts[j + 1][1] && pts[j][1] < base - amp * 0.55) {
        ctx.moveTo(pts[j][0] - 22, pts[j][1] + 14); ctx.lineTo(pts[j][0], pts[j][1]); ctx.lineTo(pts[j][0] + 24, pts[j][1] + 16);
      }
      ctx.stroke();
    }
  }

  // ---------------------------------------------------------------- backdrops (screen space; L.px = parallax offset)
  var BACK = {};
  BACK.night_mountains = function (ctx, L) {
    var w = L.w, h = L.h, g = ctx.createLinearGradient(0, 0, 0, L.gy);
    g.addColorStop(0, "#020305"); g.addColorStop(1, "#090d15");
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    for (var i = 0; i < 24; i++) {
      var sx = ((rnd(L.seed, i) * w * 1.6 - L.camX * 0.04) % (w * 1.6) + w * 1.6) % (w * 1.6), sy = rnd(L.seed, i + 99) * L.gy * 0.62;
      var tw = 0.3 + 0.45 * Math.abs(Math.sin(L.t * (0.8 + rnd(L.seed, i + 7)) + i));
      ctx.fillStyle = "rgba(220,228,255," + (tw * 0.5).toFixed(3) + ")"; ctx.fillRect(sx, sy, 2, 2);
    }
    // a cold light from above, and the moon only when the set asks for it ("moon": true)
    glow(ctx, w * 0.72 - L.camX * 0.05, -h * 0.1, h * 0.9, "#8fa6d8", 0.10);
    if (L.set.moon) {
      var mx = w * 0.8 - L.camX * 0.05, my = h * 0.22;
      glow(ctx, mx, my, 120, "#c9d6ff", 0.16);
      ctx.fillStyle = "#e9ecf2"; ctx.beginPath(); ctx.arc(mx, my, 20, 0, 7); ctx.fill();
      ctx.fillStyle = "rgba(180,186,200,0.5)"; ctx.beginPath(); ctx.arc(mx - 6, my - 4, 4, 0, 7); ctx.arc(mx + 7, my + 6, 3, 0, 7); ctx.fill();
    }
    ridge(ctx, w, L.gy - 18, h * 0.42, L.seed + 3, L.camX * 0.12, 240, "#121827", "rgba(215,225,240,0.45)");
    ridge(ctx, w, L.gy - 6, h * 0.26, L.seed + 9, L.camX * 0.28, 170, "#0b0f19", "rgba(200,210,230,0.28)");
    var f = ctx.createLinearGradient(0, L.gy - 60, 0, L.gy);
    f.addColorStop(0, "rgba(120,140,170,0)"); f.addColorStop(1, "rgba(120,140,170,0.09)");
    ctx.fillStyle = f; ctx.fillRect(0, L.gy - 60, w, 60);
  };
  BACK.cave = function (ctx, L) {
    var w = L.w, h = L.h;
    ctx.fillStyle = "#120d0a"; ctx.fillRect(0, 0, w, h);
    var off = L.camX * 0.9;
    for (var i = 0; i < 90; i++) {
      var x = ((rnd(L.seed, i) * w * 2.2 - off) % (w * 2.2) + w * 2.2) % (w * 2.2) - 40, y = rnd(L.seed, i + 300) * h;
      stone(ctx, x, y, 14 + rnd(L.seed, i + 600) * 16, L.seed * 31 + i, "#1d1611", "rgba(70,55,42,0.35)");
    }
    var top = L.h * 0.30;
    ctx.fillStyle = "#050404"; ctx.beginPath(); ctx.moveTo(0, L.gy + 4);
    for (var x2 = 0; x2 <= w + 20; x2 += 20) ctx.lineTo(x2, top + 8 * Math.sin((x2 + off) / 61) + 5 * Math.sin((x2 + off) / 23));
    ctx.lineTo(w, L.gy + 4); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "rgba(90,74,60,0.45)"; ctx.lineWidth = 2; ctx.beginPath();
    for (var x3 = 0; x3 <= w + 20; x3 += 20) { var yy = top + 8 * Math.sin((x3 + off) / 61) + 5 * Math.sin((x3 + off) / 23); if (x3) ctx.lineTo(x3, yy); else ctx.moveTo(x3, yy); }
    ctx.stroke();
  };
  BACK.brick = function (ctx, L) {
    var w = L.w, h = L.h, off = L.camX * 0.85;
    ctx.fillStyle = "#16171d"; ctx.fillRect(0, 0, w, h);
    var bw = 92, bh = 40;
    for (var r = 0; r * bh < L.gy + bh; r++) {
      var sh = (r % 2) * bw / 2 - (off % bw);
      for (var c = -1; c * bw < w + bw; c++) {
        var x = c * bw + sh, y = r * bh, k = rnd(L.seed, r * 50 + c + Math.floor(off / bw));
        ctx.fillStyle = k < 0.3 ? "#22242c" : k < 0.7 ? "#1e2028" : "#262832";
        ctx.fillRect(x + 3, y + 3, bw - 6, bh - 6);
      }
    }
    for (var i = 0; i < 2; i++) {
      var lx = ((i * 0.55 + 0.25) * w * 1.4 - off * 0.3) % (w * 1.4);
      glow(ctx, lx, h * 0.25, 190, "#ffb35a", 0.20);
      ctx.fillStyle = "#ffd9a0"; ctx.beginPath(); ctx.arc(lx, h * 0.25, 5, 0, 7); ctx.fill();
    }
  };
  BACK.city = function (ctx, L) {
    var w = L.w, h = L.h, g = ctx.createLinearGradient(0, 0, 0, L.gy);
    g.addColorStop(0, "#07080d"); g.addColorStop(1, "#17151d");
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    [[0.25, "#101117", 0.55], [0.5, "#0b0c11", 0.38]].forEach(function (lay, li) {
      var off = L.camX * lay[0];
      for (var i = -2; i < 14; i++) {
        var bx = i * 130 - (off % 130), id = i + Math.floor(off / 130), bh2 = h * (0.25 + rnd(L.seed + li, id) * lay[2]);
        ctx.fillStyle = lay[1]; ctx.fillRect(bx, L.gy - bh2, 118, bh2);
        for (var wy = L.gy - bh2 + 14; wy < L.gy - 20; wy += 26) for (var wx = bx + 12; wx < bx + 106; wx += 22)
          if (rnd(L.seed + li * 7, id * 977 + wy * 3 + wx) < 0.22) { ctx.fillStyle = "rgba(255,196,110," + (0.25 + 0.3 * li) + ")"; ctx.fillRect(wx, wy, 9, 12); }
      }
    });
  };
  BACK.forest = function (ctx, L) {
    BACK.night_mountains(ctx, L);
    [[0.35, "#0f1520", 0.55], [0.6, "#0a0e16", 0.42]].forEach(function (lay, li) {
      var off = L.camX * lay[0];
      for (var i = -2; i < 26; i++) {
        var id = i + Math.floor(off / 70), x = i * 70 - (off % 70), th = L.h * (0.22 + rnd(L.seed + li, id) * lay[2]);
        tree(ctx, x, L.gy + 4, th, lay[1], li ? "rgba(210,220,235,0.18)" : null);
      }
    });
  };
  BACK.room = function (ctx, L) {
    var w = L.w, h = L.h, off = L.camX * 0.85;
    ctx.fillStyle = "#1c1714"; ctx.fillRect(0, 0, w, h);
    for (var i = -1; i < 6; i++) {
      var x = i * 360 - (off % 360), id = i + Math.floor(off / 360);
      ctx.fillStyle = "#14100e"; ctx.fillRect(x + 160, 0, 26, L.gy);
      if (rnd(L.seed, id) < 0.6) {
        ctx.fillStyle = "#0d1220"; ctx.fillRect(x + 30, h * 0.18, 110, h * 0.34);
        ctx.strokeStyle = "#2a221d"; ctx.lineWidth = 6; ctx.strokeRect(x + 30, h * 0.18, 110, h * 0.34);
        ctx.beginPath(); ctx.moveTo(x + 85, h * 0.18); ctx.lineTo(x + 85, h * 0.52); ctx.stroke();
      } else {
        ctx.fillStyle = "#241d18"; for (var s = 0; s < 3; s++) ctx.fillRect(x + 30, h * 0.2 + s * 40, 120, 6);
      }
    }
  };
  BACK.factory = function (ctx, L) {
    var w = L.w, h = L.h, off = L.camX * 0.85;
    ctx.fillStyle = "#15171b"; ctx.fillRect(0, 0, w, h);
    for (var i = -1; i < 10; i++) {
      var x = i * 150 - (off % 150);
      ctx.fillStyle = "#1b1e23"; ctx.fillRect(x + 6, 10, 138, L.gy - 20);
      ctx.fillStyle = "#2a2e35"; for (var r = 0; r < 4; r++) { ctx.fillRect(x + 14, 22 + r * 60, 4, 4); ctx.fillRect(x + 132, 22 + r * 60, 4, 4); }
    }
    ctx.fillStyle = "#23262c"; ctx.fillRect(0, h * 0.14, w, 14);
    glow(ctx, w * 0.7 - (off * 0.2) % w, h * 0.12, 80, "#ff3b30", 0.25 + 0.2 * Math.abs(Math.sin(L.t * 3)));
  };
  BACK.void = function (ctx, L) {
    ctx.fillStyle = "#08080a"; ctx.fillRect(0, 0, L.w, L.h);
    glow(ctx, L.w * 0.5, L.gy, L.w * 0.55, "#5a5a66", 0.18);
  };

  function tree(ctx, x, y, hgt, col, snow) {
    ctx.fillStyle = col; ctx.beginPath();
    for (var k = 0; k < 4; k++) {
      var ty = y - hgt * (0.25 + k * 0.2), bw = hgt * (0.32 - k * 0.06);
      ctx.moveTo(x - bw, ty + hgt * 0.28); ctx.lineTo(x, ty - hgt * 0.06); ctx.lineTo(x + bw, ty + hgt * 0.28);
    }
    ctx.fill(); ctx.fillRect(x - hgt * 0.03, y - hgt * 0.2, hgt * 0.06, hgt * 0.2);
    if (snow) {
      ctx.strokeStyle = snow; ctx.lineWidth = 2; ctx.beginPath();
      for (var j = 0; j < 4; j++) { var ty2 = y - hgt * (0.25 + j * 0.2), bw2 = hgt * (0.32 - j * 0.06); ctx.moveTo(x - bw2 * 0.6, ty2 + hgt * 0.14); ctx.lineTo(x, ty2 - hgt * 0.06); ctx.lineTo(x + bw2 * 0.55, ty2 + hgt * 0.13); }
      ctx.stroke();
    }
  }

  // ---------------------------------------------------------------- grounds (world space, y = 0 is the floor)
  function HOLES(ctx, L) {
    var holes = L.holes || [];
    holes.forEach(function (hh) {
      if (hh.w < 2) return;
      var x0 = hh.x - hh.w / 2, x1 = hh.x + hh.w / 2, calm = Math.exp(-(hh.age || 0) * 0.6);
      ctx.fillStyle = "#020a10"; ctx.fillRect(x0, -2, hh.w, 20);
      // black water in the gap, its surface still moving
      ctx.strokeStyle = "rgba(150,200,230,0.6)"; ctx.lineWidth = 2; ctx.beginPath();
      for (var x = x0; x <= x1 + 0.1; x += 5) { var y = 6 + Math.sin(x / 8 + L.t * 7) * (1 + 4 * calm); if (x === x0) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
      ctx.stroke();
      // the broken edges, tipped into the water
      ctx.fillStyle = "rgba(200,228,242,0.92)";
      ctx.beginPath(); ctx.moveTo(x0 - 26, -2); ctx.lineTo(x0 + 6, 5); ctx.lineTo(x0 + 3, 19); ctx.lineTo(x0 - 26, 15); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(x1 + 26, -2); ctx.lineTo(x1 - 7, 6); ctx.lineTo(x1 - 4, 20); ctx.lineTo(x1 + 26, 15); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.95)"; ctx.lineWidth = 2; ctx.beginPath();
      ctx.moveTo(x0 - 26, -2); ctx.lineTo(x0 + 6, 5); ctx.moveTo(x1 + 26, -2); ctx.lineTo(x1 - 7, 6); ctx.stroke();
      // floating shards
      for (var q = 0; q < 3; q++) {
        var fx = x0 + hh.w * (0.25 + q * 0.25) + Math.sin(L.t * 1.7 + q) * 5, fy = 4 + Math.sin(L.t * 2.3 + q * 2) * (1.5 + 3 * calm), rot = Math.sin(L.t * 1.9 + q) * (0.08 + 0.3 * calm);
        ctx.save(); ctx.translate(fx, fy); ctx.rotate(rot); ctx.fillStyle = "rgba(205,230,244,0.85)";
        ctx.beginPath(); ctx.moveTo(-14, -3); ctx.lineTo(12, -4); ctx.lineTo(15, 3); ctx.lineTo(-11, 4); ctx.closePath(); ctx.fill(); ctx.restore();
      }
    });
  }
  var GROUND = {};
  function floorBand(ctx, L, top, col, line) {
    ctx.fillStyle = col; ctx.fillRect(L.x0, 0, L.x1 - L.x0, L.below);
    ctx.strokeStyle = line; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(L.x0, 0); ctx.lineTo(L.x1, 0); ctx.stroke();
  }
  GROUND.ice = function (ctx, L) {
    var a = L.X(0) - 40, b = L.X(1) + 40, below = L.below;
    var g = ctx.createLinearGradient(0, 0, 0, below);
    g.addColorStop(0, "#0b1a26"); g.addColorStop(1, "#02070c");
    ctx.fillStyle = g; ctx.fillRect(L.x0, 4, L.x1 - L.x0, below);
    ctx.strokeStyle = "rgba(120,170,200,0.16)"; ctx.lineWidth = 1.5;
    for (var r = 0; r < 4; r++) {
      ctx.beginPath();
      for (var x = Math.floor(L.x0 / 30) * 30; x <= L.x1; x += 30) { var y = 26 + r * 14 + 3 * Math.sin(x / 47 + L.t * 1.3 + r); if (x === Math.floor(L.x0 / 30) * 30) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
      ctx.stroke();
    }
    // the ice sheet
    var holes = L.holes || [];
    function iceSpan(s, e) {
      if (e <= s) return;
      var ig = ctx.createLinearGradient(0, -2, 0, 16);
      ig.addColorStop(0, "rgba(170,200,220,0.75)"); ig.addColorStop(0.25, "rgba(110,150,180,0.55)"); ig.addColorStop(1, "rgba(50,85,115,0.40)");
      ctx.fillStyle = ig; ctx.fillRect(s, -2, e - s, 18);
      ctx.fillStyle = "rgba(235,245,255,0.5)"; ctx.fillRect(s, -2, e - s, 2);
      ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 1.5; ctx.beginPath();
      for (var k = Math.floor(s / 90); k * 90 < e; k++) { var sx = k * 90 + rnd(L.seed, k) * 60; if (sx > s && sx + 30 < e) { ctx.moveTo(sx, 4); ctx.lineTo(sx + 28, 4); ctx.moveTo(sx + 12, 9); ctx.lineTo(sx + 26, 9); } }
      ctx.stroke();
      for (var gq = Math.floor(s / 70); gq * 70 < e; gq++) {
        var gx = gq * 70 + rnd(L.seed + 3, gq) * 50, gl = Math.sin(L.t * (1.3 + rnd(gq, 2)) + gq * 2.1);
        if (gx > s && gx < e && gl > 0.75) { var ga = (gl - 0.75) * 4; ctx.fillStyle = "rgba(255,255,255," + (0.9 * ga).toFixed(3) + ")"; ctx.fillRect(gx - 1, -2, 3, 3); ctx.fillRect(gx - 5, -1, 11, 1); }
      }
    }
    var cuts = holes.map(function (hh) { return [hh.x - hh.w / 2, hh.x + hh.w / 2]; }).sort(function (p, q) { return p[0] - q[0]; });
    var s0 = a;
    cuts.forEach(function (c) { iceSpan(s0, Math.min(c[0], b)); s0 = Math.max(s0, c[1]); });
    iceSpan(s0, b);
    // snowy shores: a bank with a lit top edge, drifts and a few glints
    [[L.x0 - 200, a + 30], [b - 30, L.x1 + 200]].forEach(function (sh, i) {
      if (sh[1] < L.x0 || sh[0] > L.x1) return;
      function top(x) { var edge = i ? x - sh[0] : sh[1] - x; return -6 - 7 * Math.sin(x / 60) - 4 * Math.sin(x / 23 + 1) - (edge < 60 ? edge / 60 * 6 : 6); }
      ctx.beginPath(); ctx.moveTo(sh[0], below); ctx.lineTo(sh[0], top(sh[0]));
      for (var x = sh[0]; x <= sh[1]; x += 12) ctx.lineTo(x, top(x));
      ctx.lineTo(sh[1], 6); ctx.lineTo(sh[1], below); ctx.closePath();
      var sg = ctx.createLinearGradient(0, -20, 0, below); sg.addColorStop(0, "#9aa6b3"); sg.addColorStop(0.15, "#6c7784"); sg.addColorStop(1, "#151a22");
      ctx.fillStyle = sg; ctx.fill();
      ctx.strokeStyle = "rgba(230,238,246,0.85)"; ctx.lineWidth = 2.5; ctx.beginPath();
      for (var x2 = sh[0]; x2 <= sh[1]; x2 += 12) { if (x2 === sh[0]) ctx.moveTo(x2, top(x2)); else ctx.lineTo(x2, top(x2)); }
      ctx.stroke();
      ctx.strokeStyle = "rgba(200,212,226,0.25)"; ctx.lineWidth = 2;
      for (var d = 0; d < 6; d++) { var dx = sh[0] + rnd(L.seed + i, d) * (sh[1] - sh[0]), dy = 10 + rnd(L.seed + i, d + 9) * 30; ctx.beginPath(); ctx.moveTo(dx - 26, dy); ctx.quadraticCurveTo(dx, dy - 6, dx + 26, dy); ctx.stroke(); }
      for (var g2 = 0; g2 < 8; g2++) { var gx = sh[0] + rnd(L.seed + i, g2 + 30) * (sh[1] - sh[0]), gl = Math.max(0, Math.sin(L.t * 2 + g2 * 1.7)); ctx.fillStyle = "rgba(255,255,255," + (0.7 * gl).toFixed(3) + ")"; ctx.fillRect(gx, top(gx) + 4, 2, 2); }
    });
  };
  GROUND.snow = function (ctx, L) {
    var g = ctx.createLinearGradient(0, 0, 0, L.below); g.addColorStop(0, "#cfd8e0"); g.addColorStop(1, "#1a2230");
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(L.x0, L.below);
    for (var x = Math.floor(L.x0 / 24) * 24; x <= L.x1 + 24; x += 24) ctx.lineTo(x, -3 * Math.sin(x / 80) - 2);
    ctx.lineTo(L.x1 + 24, L.below); ctx.fill();
  };
  GROUND.rock = function (ctx, L) {
    ctx.fillStyle = "#1a140f"; ctx.fillRect(L.x0, 0, L.x1 - L.x0, L.below);
    for (var i = Math.floor(L.x0 / 46); i * 46 < L.x1; i++) stone(ctx, i * 46 + rnd(L.seed, i) * 20, 18 + rnd(L.seed, i + 5) * 20, 12, L.seed + i, "#241b14", "rgba(80,62,46,0.3)");
    ctx.strokeStyle = "rgba(110,90,70,0.5)"; ctx.lineWidth = 2; ctx.beginPath();
    for (var x = Math.floor(L.x0 / 20) * 20; x <= L.x1; x += 20) { var y = 2 * Math.sin(x / 37); if (x === Math.floor(L.x0 / 20) * 20) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
    ctx.stroke();
    ctx.fillStyle = "rgba(140,120,100,0.5)";
    for (var j = Math.floor(L.x0 / 17); j * 17 < L.x1; j++) if (rnd(L.seed + 4, j) < 0.35) ctx.fillRect(j * 17, -3, 4 + rnd(L.seed, j) * 5, 3);
  };
  GROUND.concrete = function (ctx, L) {
    floorBand(ctx, L, 0, "#17181c", "rgba(150,150,160,0.5)");
    ctx.fillStyle = "rgba(255,255,255,0.04)";
    for (var i = Math.floor(L.x0 / 160); i * 160 < L.x1; i++) ctx.fillRect(i * 160, 2, 2, L.below);
  };
  GROUND.wood = function (ctx, L) {
    floorBand(ctx, L, 0, "#24180f", "rgba(190,140,90,0.45)");
    ctx.fillStyle = "rgba(0,0,0,0.35)";
    for (var i = Math.floor(L.x0 / 120); i * 120 < L.x1; i++) ctx.fillRect(i * 120 + (i % 2) * 60, 2, 3, 14);
    ctx.fillRect(L.x0, 16, L.x1 - L.x0, 2);
  };
  GROUND.water = function (ctx, L) {
    floorBand(ctx, L, 0, "#141820", "rgba(120,130,150,0.4)");
    var lvl = -(L.set.water_level || 34);
    ctx.fillStyle = "rgba(40,110,150,0.42)"; ctx.fillRect(L.x0, lvl, L.x1 - L.x0, -lvl + 6);
    ctx.strokeStyle = "rgba(200,235,255,0.8)"; ctx.lineWidth = 2; ctx.beginPath();
    for (var x = Math.floor(L.x0 / 16) * 16; x <= L.x1; x += 16) { var y = lvl + 2.5 * Math.sin(x / 30 + L.t * 3); if (x === Math.floor(L.x0 / 16) * 16) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
    ctx.stroke();
  };
  GROUND.grass = function (ctx, L) {
    floorBand(ctx, L, 0, "#0c120c", "rgba(90,130,80,0.5)");
    ctx.strokeStyle = "rgba(90,130,80,0.55)"; ctx.lineWidth = 2; ctx.beginPath();
    for (var i = Math.floor(L.x0 / 9); i * 9 < L.x1; i++) { var x = i * 9; ctx.moveTo(x, 0); ctx.lineTo(x + 2 + Math.sin(L.t * 2 + i) * 2, -6 - rnd(L.seed, i) * 8); }
    ctx.stroke();
  };
  GROUND.sand = function (ctx, L) {
    var g = ctx.createLinearGradient(0, 0, 0, L.below); g.addColorStop(0, "#6b5536"); g.addColorStop(1, "#1a140d");
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(L.x0, L.below);
    for (var x = Math.floor(L.x0 / 24) * 24; x <= L.x1 + 24; x += 24) ctx.lineTo(x, -4 * Math.sin(x / 120));
    ctx.lineTo(L.x1 + 24, L.below); ctx.fill();
  };
  GROUND.none = function () {};

  // ---------------------------------------------------------------- props (world space; p.x already in px)
  var PROP = {};
  PROP.pine = function (ctx, p, L) { tree(ctx, p.x, (p.y || 0) - 4, p.h || 150, p.color || "#0d131c", "rgba(225,235,245,0.75)"); };
  PROP.flag = function (ctx, p, L) {
    var h = p.h || 150, x = p.x;
    ctx.strokeStyle = "#c8ccd2"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x, -4); ctx.lineTo(x, -h); ctx.stroke();
    ctx.fillStyle = p.color || L.accent; ctx.beginPath(); ctx.moveTo(x, -h);
    for (var i = 0; i <= 8; i++) ctx.lineTo(x + i * 9, -h + 6 * Math.sin(L.t * 6 - i * 0.7) * i / 8);
    for (var j = 8; j >= 0; j--) ctx.lineTo(x + j * 9, -h + 42 + 6 * Math.sin(L.t * 6 - j * 0.7) * j / 8);
    ctx.closePath(); ctx.fill();
  };
  PROP.campfire = function (ctx, p, L) {
    glow(ctx, p.x, -30, 190, "#ff9a3c", 0.30 + 0.05 * Math.sin(L.t * 9));
    ctx.strokeStyle = "#5a3a22"; ctx.lineWidth = 7; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(p.x - 30, -2); ctx.lineTo(p.x + 26, -12); ctx.moveTo(p.x + 30, -2); ctx.lineTo(p.x - 26, -12); ctx.stroke();
    flames(ctx, p.x, -8, 46, L.t, p.seed || 3);
  };
  function flames(ctx, x, y, s, t, seed) {
    for (var k = 0; k < 3; k++) {
      var col = ["#ff6a1a", "#ffae2e", "#ffe7a0"][k], sc = 1 - k * 0.3;
      ctx.fillStyle = col; ctx.beginPath();
      for (var i = 0; i < 3; i++) {
        var fx = x + (i - 1) * s * 0.35 * sc, fh = s * sc * (0.8 + 0.35 * Math.sin(t * (9 + i * 2) + seed + i)), fw = s * 0.28 * sc;
        ctx.moveTo(fx - fw, y); ctx.quadraticCurveTo(fx - fw * 0.6, y - fh * 0.6, fx + Math.sin(t * 7 + i) * 5, y - fh);
        ctx.quadraticCurveTo(fx + fw * 0.6, y - fh * 0.6, fx + fw, y); ctx.closePath();
      }
      ctx.fill();
    }
  }
  PROP.fire = function (ctx, p, L) {
    var w = p.w || 160, n = Math.max(1, Math.round(w / 55));
    glow(ctx, p.x, -40, w * 0.9, "#ff7a2a", 0.35);
    for (var i = 0; i < n; i++) flames(ctx, p.x - w / 2 + (i + 0.5) * w / n, p.y || 0, (p.h || 60) * (0.8 + 0.3 * rnd(L.seed, i)), L.t, i * 3.1);
    for (var e = 0; e < 8; e++) { var k = (L.t * 0.6 + rnd(L.seed, e)) % 1; ctx.fillStyle = "rgba(255,170,80," + (1 - k) + ")"; ctx.fillRect(p.x - w / 2 + rnd(L.seed, e + 9) * w, -k * 160 - 20, 3, 3); }
  };
  PROP.lamp = function (ctx, p, L) {
    var h = p.h || 190;
    ctx.strokeStyle = "#2c2c30"; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(p.x, 0); ctx.lineTo(p.x, -h); ctx.lineTo(p.x + 34, -h); ctx.stroke();
    var g = ctx.createLinearGradient(0, -h, 0, 0); g.addColorStop(0, "rgba(255,190,110,0.32)"); g.addColorStop(1, "rgba(255,190,110,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(p.x + 26, -h + 6); ctx.lineTo(p.x + 42, -h + 6); ctx.lineTo(p.x + 120, 0); ctx.lineTo(p.x - 50, 0); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#ffd28a"; ctx.fillRect(p.x + 24, -h + 2, 18, 5);
  };
  PROP.sign = function (ctx, p, L) {
    var t = p.text || "DANGER", w = Math.max(90, t.length * 15 + 30);
    ctx.strokeStyle = "#4a3523"; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(p.x, 0); ctx.lineTo(p.x, -100); ctx.stroke();
    ctx.fillStyle = "#6b4c30"; ctx.fillRect(p.x - w / 2, -140, w, 46);
    ctx.strokeStyle = "#2e2014"; ctx.lineWidth = 3; ctx.strokeRect(p.x - w / 2, -140, w, 46);
    ctx.fillStyle = "#f0e6d6"; ctx.font = "600 24px Oswald"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    if (ctx.letterSpacing !== undefined) ctx.letterSpacing = "2px";
    ctx.fillText(t, p.x, -116);
    if (ctx.letterSpacing !== undefined) ctx.letterSpacing = "0px";
  };
  PROP.door = function (ctx, p, L) {
    var w = p.w || 84, h = p.h || 170, k = p.openK || 0;
    if (k > 0) {
      glow(ctx, p.x, -h * 0.5, 260 * k + 40, "#ffd56a", 0.45 * k);
      ctx.fillStyle = "rgba(255,226,140," + (0.9 * k) + ")"; ctx.fillRect(p.x - w / 2, -h, w, h);
      var g = ctx.createLinearGradient(p.x - w / 2, 0, p.x - w / 2 - 260, 0); g.addColorStop(0, "rgba(255,220,130," + 0.35 * k + ")"); g.addColorStop(1, "rgba(255,220,130,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(p.x - w / 2, -h); ctx.lineTo(p.x - w / 2 - 260, -h * 1.2); ctx.lineTo(p.x - w / 2 - 260, 0); ctx.lineTo(p.x - w / 2, 0); ctx.fill();
    }
    ctx.fillStyle = "#2a2622"; ctx.fillRect(p.x - w / 2 - 8, -h - 8, w + 16, 8); ctx.fillRect(p.x - w / 2 - 8, -h, 8, h); ctx.fillRect(p.x + w / 2, -h, 8, h);
    ctx.fillStyle = "#3a332c"; ctx.fillRect(p.x - w / 2 + w * k * 0.85, -h, w * (1 - k * 0.85), h);
    ctx.fillStyle = "#c9a45a"; ctx.beginPath(); ctx.arc(p.x + w / 2 - 14 + 0, -h * 0.48, 4, 0, 7); ctx.fill();
    if (p.label) { ctx.fillStyle = "#2f8f4e"; ctx.fillRect(p.x - 34, -h - 50, 68, 26); ctx.fillStyle = "#e8ffe8"; ctx.font = "600 18px Oswald"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(p.label, p.x, -h - 37); }
  };
  PROP.rock_face = function (ctx, p, L) {
    var top = -(L.h * 0.62), x = p.x;
    glow(ctx, x - 10, -70, 170, "#ff9a40", 0.22);
    ctx.fillStyle = "#1c1510"; ctx.beginPath(); ctx.moveTo(x, 4);
    for (var y = 0; y >= top; y -= 16) ctx.lineTo(x + 10 * Math.sin(y / 13 + x / 40) + 6 * rnd(L.seed, Math.round(y)), y);
    ctx.lineTo(L.x1 + 400, top); ctx.lineTo(L.x1 + 400, 4); ctx.closePath(); ctx.fill();
    ctx.save(); ctx.clip();
    for (var i = 0; i < 40; i++) stone(ctx, x + 20 + rnd(L.seed + 5, i) * 700, top + rnd(L.seed + 6, i) * -top, 14 + rnd(L.seed, i) * 12, i + 77, "#2a2018", "rgba(110,85,60,0.4)");
    ctx.restore();
    ctx.strokeStyle = "rgba(150,120,90,0.55)"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, 4);
    for (var y2 = 0; y2 >= top; y2 -= 16) ctx.lineTo(x + 10 * Math.sin(y2 / 13 + x / 40) + 6 * rnd(L.seed, Math.round(y2)), y2);
    ctx.stroke();
  };
  PROP.diamonds = function (ctx, p, L) {
    var w = p.w || 260, n = p.n || 18;
    for (var i = 0; i < n; i++) {
      var x = p.x + rnd(L.seed + 21, i) * w, y = -10 - rnd(L.seed + 22, i) * (p.h || 170), s = 9 + rnd(L.seed, i) * 7;
      var tw = 0.6 + 0.4 * Math.abs(Math.sin(L.t * 2.3 + i));
      ctx.fillStyle = "rgba(170,225,250," + (0.75 * tw) + ")"; ctx.strokeStyle = "rgba(235,250,255," + tw + ")"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(x - s, y - s * 0.3); ctx.lineTo(x - s * 0.5, y - s * 0.8); ctx.lineTo(x + s * 0.5, y - s * 0.8); ctx.lineTo(x + s, y - s * 0.3); ctx.lineTo(x, y + s * 0.8); ctx.closePath(); ctx.fill(); ctx.stroke();
      if (i % 5 === 0) { ctx.strokeStyle = "rgba(255,255,255," + tw + ")"; ctx.beginPath(); ctx.moveTo(x - 9, y - s); ctx.lineTo(x + 9, y - s); ctx.moveTo(x, y - s - 9); ctx.lineTo(x, y - s + 9); ctx.stroke(); }
    }
  };
  PROP.wall = function (ctx, p, L) {
    var w = p.w || 60, h = p.h || 150;
    ctx.fillStyle = "#3a2c26"; ctx.fillRect(p.x - w / 2, -h, w, h);
    ctx.strokeStyle = "rgba(0,0,0,0.45)"; ctx.lineWidth = 2;
    for (var y = -h; y < 0; y += 22) { ctx.beginPath(); ctx.moveTo(p.x - w / 2, y); ctx.lineTo(p.x + w / 2, y); ctx.stroke(); }
    ctx.strokeStyle = "rgba(255,220,190,0.25)"; ctx.strokeRect(p.x - w / 2, -h, w, h);
  };
  PROP.brick_wall = function (ctx, p, L) {
    var w = p.w || 80, h = p.h || 240, bw = 26, bh = 18, k = p.breakK || 0, bt = p.breakT || 0, x0 = p.x - w / 2;
    if (k > 0) {
      glow(ctx, p.x + w * 0.5, -h * 0.4, 260 + 200 * k, "#ffe2a0", 0.6 * Math.min(1, k * 2));
      var lb = ctx.createLinearGradient(p.x, 0, p.x - 520, 0); lb.addColorStop(0, "rgba(255,228,160," + (0.35 * k) + ")"); lb.addColorStop(1, "rgba(255,228,160,0)");
      ctx.fillStyle = lb; ctx.beginPath(); ctx.moveTo(p.x, -h * 0.78); ctx.lineTo(p.x - 520, -h * 1.1); ctx.lineTo(p.x - 520, 0); ctx.lineTo(p.x, 0); ctx.fill();
    }
    var rows = Math.ceil(h / bh), cols = Math.ceil(w / bw) + 1;
    for (var r = 0; r < rows; r++) for (var c = 0; c < cols; c++) {
      var bx = x0 + c * bw - (r % 2 ? bw / 2 : 0), by = -(r + 1) * bh, ww = bw;
      if (bx < x0) { ww -= x0 - bx; bx = x0; } if (bx + ww > x0 + w) ww = x0 + w - bx; if (ww <= 2) continue;
      var shade = 0.85 + 0.25 * rnd(L.seed + r, c), col = "rgb(" + Math.round(104 * shade) + "," + Math.round(52 * shade) + "," + Math.round(38 * shade) + ")";
      if (k > 0) {
        var dl = rnd(r, c + 5) * 0.25 + (rows - r) * 0.012, q = Math.max(0, Math.min(1, (bt - dl) / 0.55)), dir = rnd(r + 3, c) < 0.65 ? -1 : 1;
        var fx = bx + dir * (30 + 160 * rnd(r, c + 9)) * q, fy = by + (-by - bh - 4 * rnd(r, c)) * q * q;
        ctx.save(); ctx.translate(fx + ww / 2, fy + bh / 2); ctx.rotate(dir * q * (1 + 2 * rnd(r, c + 2)));
        ctx.fillStyle = col; ctx.fillRect(-ww / 2, -bh / 2, ww - 2, bh - 2); ctx.restore();
        continue;
      }
      ctx.fillStyle = col; ctx.fillRect(bx, by, ww - 2, bh - 2);
      ctx.fillStyle = "rgba(255,200,170,0.12)"; ctx.fillRect(bx, by, ww - 2, 3);
    }
    if (p.hits && k === 0) {
      ctx.strokeStyle = "rgba(20,10,6,0.9)"; ctx.lineWidth = 2.5; ctx.beginPath();
      for (var i = 0; i < Math.min(12, p.hits * 3); i++) {
        var cx = x0 + w * (0.2 + 0.6 * rnd(L.seed, i)), cy = -h * (0.25 + 0.5 * rnd(L.seed, i + 20));
        ctx.moveTo(cx, cy); ctx.lineTo(cx + (rnd(i, 1) - 0.5) * 40, cy + (rnd(i, 2) - 0.5) * 40); ctx.lineTo(cx + (rnd(i, 3) - 0.5) * 70, cy + (rnd(i, 4) - 0.5) * 70);
      }
      ctx.stroke();
    }
  };
  PROP.crate = function (ctx, p, L) {
    var s = p.s || 70;
    ctx.fillStyle = "#5a4128"; ctx.fillRect(p.x - s / 2, -s, s, s);
    ctx.strokeStyle = "#2f2114"; ctx.lineWidth = 4; ctx.strokeRect(p.x - s / 2, -s, s, s);
    ctx.beginPath(); ctx.moveTo(p.x - s / 2, -s); ctx.lineTo(p.x + s / 2, 0); ctx.stroke();
  };
  PROP.boulder = function (ctx, p, L) { stone(ctx, p.x, (p.y || 0) - (p.r || 60) * 0.8, p.r || 60, 9, "#3a352f", "rgba(200,190,170,0.35)"); };
  PROP.bar = function (ctx, p, L) {
    var w = p.w || 700, h = p.h || 240;
    ctx.strokeStyle = "#5c5f66"; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(p.x - w / 2, 0); ctx.lineTo(p.x - w / 2, -h); ctx.lineTo(p.x + w / 2, -h); ctx.lineTo(p.x + w / 2, 0); ctx.stroke();
    ctx.strokeStyle = "rgba(230,232,240,0.5)"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(p.x - w / 2, -h - 2); ctx.lineTo(p.x + w / 2, -h - 2); ctx.stroke();
  };
  PROP.ladder = function (ctx, p, L) {
    var h = p.h || 240;
    ctx.strokeStyle = "#8a6a44"; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(p.x - 24, 0); ctx.lineTo(p.x - 24, -h); ctx.moveTo(p.x + 24, 0); ctx.lineTo(p.x + 24, -h);
    for (var y = -20; y > -h; y -= 32) { ctx.moveTo(p.x - 24, y); ctx.lineTo(p.x + 24, y); }
    ctx.stroke();
  };
  PROP.rope = function (ctx, p, L) {
    var x2 = p.x2 || p.x + 400, y = p.y || -160;
    ctx.strokeStyle = "#c2a070"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(p.x, y);
    ctx.quadraticCurveTo((p.x + x2) / 2, y + (p.sag || 24), x2, y); ctx.stroke();
  };
  PROP.pit = function (ctx, p, L) {
    var w = p.w || 160;
    ctx.fillStyle = "#020203"; ctx.fillRect(p.x - w / 2, -2, w, L.below + 4);
    ctx.strokeStyle = "rgba(150,150,160,0.4)"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(p.x - w / 2, 0); ctx.lineTo(p.x - w / 2, L.below); ctx.moveTo(p.x + w / 2, 0); ctx.lineTo(p.x + w / 2, L.below); ctx.stroke();
  };
  PROP.finish = function (ctx, p, L) {
    var h = p.h || 200;
    ctx.strokeStyle = "#d8d8dc"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(p.x - 70, 0); ctx.lineTo(p.x - 70, -h); ctx.moveTo(p.x + 70, 0); ctx.lineTo(p.x + 70, -h); ctx.stroke();
    ctx.fillStyle = "#e6e6ea"; ctx.fillRect(p.x - 74, -h - 34, 148, 34);
    ctx.fillStyle = "#111"; ctx.font = "700 22px Oswald"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(p.text || "FINISH", p.x, -h - 17);
  };
  PROP.trophy = function (ctx, p, L) {
    glow(ctx, p.x, -60, 120, "#ffd36a", 0.3);
    ctx.fillStyle = "#e0b04a"; ctx.beginPath(); ctx.moveTo(p.x - 26, -90); ctx.lineTo(p.x + 26, -90); ctx.quadraticCurveTo(p.x + 24, -50, p.x, -44); ctx.quadraticCurveTo(p.x - 24, -50, p.x - 26, -90); ctx.fill();
    ctx.fillRect(p.x - 5, -46, 10, 26); ctx.fillRect(p.x - 20, -22, 40, 10); ctx.fillRect(p.x - 26, -12, 52, 12);
  };
  PROP.chest = function (ctx, p, L) {
    glow(ctx, p.x, -40, 110, "#ffd36a", 0.25);
    ctx.fillStyle = "#6a4426"; ctx.fillRect(p.x - 40, -50, 80, 50); ctx.fillStyle = "#c79a45"; ctx.fillRect(p.x - 40, -36, 80, 6); ctx.fillRect(p.x - 5, -40, 10, 14);
  };
  PROP.bench = function (ctx, p, L) { ctx.strokeStyle = "#3e3a35"; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(p.x - 50, -36); ctx.lineTo(p.x + 50, -36); ctx.moveTo(p.x - 40, -36); ctx.lineTo(p.x - 40, 0); ctx.moveTo(p.x + 40, -36); ctx.lineTo(p.x + 40, 0); ctx.stroke(); };
  PROP.fence = function (ctx, p, L) {
    var x2 = p.x2 || p.x + 600, h = p.h || 90;
    ctx.strokeStyle = "rgba(120,120,130,0.45)"; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(p.x, -h); ctx.lineTo(x2, -h);
    for (var x = p.x; x <= x2; x += 120) { ctx.moveTo(x, 0); ctx.lineTo(x, -h); }
    ctx.stroke(); ctx.strokeStyle = "rgba(120,120,130,0.16)"; ctx.lineWidth = 1; ctx.beginPath();
    for (var d = p.x; d < x2; d += 12) { ctx.moveTo(d, 0); ctx.lineTo(Math.min(x2, d + h), -h); ctx.moveTo(d, -h); ctx.lineTo(Math.min(x2, d + h), 0); }
    ctx.stroke();
  };
  PROP.bulb = function (ctx, p, L) {
    var y = -(p.h || 250);
    glow(ctx, p.x, y, 170, "#ffc070", 0.28 + 0.03 * Math.sin(L.t * 7));
    ctx.strokeStyle = "#333"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(p.x, y - 200); ctx.lineTo(p.x, y); ctx.stroke();
    ctx.fillStyle = "#ffe2a8"; ctx.beginPath(); ctx.arc(p.x, y + 6, 7, 0, 7); ctx.fill();
  };
  PROP.text = function (ctx, p, L) {
    ctx.fillStyle = p.color || "rgba(230,230,235,0.8)"; ctx.font = "600 " + (p.size || 26) + "px Oswald"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(p.text || "", p.x, p.y || -200);
  };

  // ---------------------------------------------------------------- weather (screen space)
  var WEATHER = {};
  WEATHER.snow = function (ctx, L, k) {
    for (var i = 0; i < 70 * (k || 1); i++) {
      var sp = 30 + rnd(L.seed + 40, i) * 40, x = (rnd(L.seed + 41, i) * L.w + Math.sin(L.t * 0.9 + i) * 14 - L.camX * 0.3 % L.w + L.w) % L.w;
      var y = (rnd(L.seed + 42, i) * L.h + L.t * sp) % L.h, r = 1.2 + rnd(L.seed + 43, i) * 2.2;
      ctx.fillStyle = "rgba(240,245,255," + (0.45 + 0.4 * rnd(L.seed, i)) + ")"; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
    }
  };
  WEATHER.rain = function (ctx, L, k) {
    ctx.strokeStyle = "rgba(190,200,220,0.35)"; ctx.lineWidth = 1.5; ctx.beginPath();
    for (var i = 0; i < 60 * (k || 1); i++) {
      var x = (rnd(L.seed + 50, i) * L.w * 1.2 + L.t * 90) % (L.w * 1.2) - 40, y = (rnd(L.seed + 51, i) * L.h + L.t * 900) % (L.h + 40) - 20;
      ctx.moveTo(x, y); ctx.lineTo(x - 5, y + 22);
    }
    ctx.stroke();
  };
  WEATHER.embers = function (ctx, L, k) {
    for (var i = 0; i < 26 * (k || 1); i++) {
      var q = (L.t * (0.15 + rnd(L.seed, i) * 0.2) + rnd(L.seed + 60, i)) % 1, x = rnd(L.seed + 61, i) * L.w + Math.sin(L.t * 2 + i) * 20, y = L.h - q * L.h;
      ctx.fillStyle = "rgba(255," + (140 + Math.floor(rnd(L.seed, i) * 80)) + ",60," + (1 - q) + ")"; ctx.fillRect(x, y, 3, 3);
    }
  };
  WEATHER.dust = function (ctx, L, k) {
    for (var i = 0; i < 40 * (k || 1); i++) {
      var x = (rnd(L.seed + 70, i) * L.w + L.t * (6 + rnd(L.seed, i) * 10)) % L.w, y = (rnd(L.seed + 71, i) * L.h + Math.sin(L.t + i) * 8);
      ctx.fillStyle = "rgba(220,200,170," + (0.12 + 0.2 * rnd(L.seed + 72, i)) + ")"; ctx.fillRect(x, y, 2, 2);
    }
  };
  WEATHER.fog = function (ctx, L) {
    var g = ctx.createLinearGradient(0, L.gy - 90, 0, L.gy + 10); g.addColorStop(0, "rgba(150,160,180,0)"); g.addColorStop(1, "rgba(150,160,180,0.18)");
    ctx.fillStyle = g; ctx.fillRect(0, L.gy - 90, L.w, 100);
  };
  WEATHER.none = function () {};

  window.SETS = {HOLES: HOLES,  BACK: BACK, GROUND: GROUND, PROP: PROP, WEATHER: WEATHER, rnd: rnd, glow: glow, rgba: rgba, stone: stone, flames: flames, clamp: clamp, tree: tree };
})();
