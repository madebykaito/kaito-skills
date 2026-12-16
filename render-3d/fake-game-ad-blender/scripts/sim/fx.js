import * as THREE from 'three';
import * as T from './tex.js';

const BB_VERT = `
attribute vec3 iPos; attribute vec4 iData; attribute vec4 iCol;
varying vec2 vUv; varying vec4 vCol; varying float vDepth;
void main(){
  vec2 uv2 = uv; uv2.x = (uv.x + iData.z) / 3.0; vUv = uv2; vCol = iCol;
  vec4 mv = viewMatrix * vec4(iPos, 1.0);
  float c = cos(iData.y), s = sin(iData.y);
  vec2 p = position.xy;
  mv.xy += vec2(c*p.x - s*p.y, s*p.x + c*p.y) * iData.x;
  vDepth = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;
const BB_FRAG = `
uniform sampler2D map; uniform vec3 fogColor; uniform float fogNear, fogFar; uniform float additive;
varying vec2 vUv; varying vec4 vCol; varying float vDepth;
void main(){
  vec4 t = texture2D(map, vUv);
  float f = smoothstep(fogNear, fogFar, vDepth);
  float a = t.a * vCol.a;
  if (a < 0.003) discard;
  vec3 col = vCol.rgb;
  if (additive > 0.5) { gl_FragColor = vec4(col * (1.0 - f), a * (1.0 - f)); }
  else { gl_FragColor = vec4(mix(col, fogColor, f), a); }
}`;
const ST_VERT = `
attribute vec3 iP0; attribute vec3 iP1; attribute vec4 iCol; attribute float iW;
varying vec2 vUv; varying vec4 vCol; varying float vDepth;
void main(){
  vUv = uv; vCol = iCol;
  vec4 a = viewMatrix * vec4(iP0, 1.0);
  vec4 b = viewMatrix * vec4(iP1, 1.0);
  vec3 pos = mix(a.xyz, b.xyz, position.y + 0.5);
  vec2 d = b.xy - a.xy; float l = length(d);
  d = l > 1e-5 ? d / l : vec2(0.0, 1.0);
  vec2 perp = vec2(-d.y, d.x);
  pos.xy += perp * position.x * iW;
  vDepth = -pos.z;
  gl_Position = projectionMatrix * vec4(pos, 1.0);
}`;
const ST_FRAG = `
uniform sampler2D map; uniform float fogNear, fogFar;
varying vec2 vUv; varying vec4 vCol; varying float vDepth;
void main(){
  vec4 t = texture2D(map, vUv);
  float f = smoothstep(fogNear, fogFar, vDepth);
  float a = t.a * vCol.a * (1.0 - f);
  if (a < 0.003) discard;
  gl_FragColor = vec4(t.rgb * vCol.rgb, a);
}`;

function mkInstGeo(base, max, attrs) {
  const g = new THREE.InstancedBufferGeometry();
  g.index = base.index; g.attributes.position = base.attributes.position; g.attributes.uv = base.attributes.uv;
  const arrs = {};
  for (const [name, size] of Object.entries(attrs)) {
    const a = new THREE.InstancedBufferAttribute(new Float32Array(max * size), size);
    a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); arrs[name] = a;
  }
  g.instanceCount = 0;
  return { g, arrs };
}
const lerp = (a, b, t) => a + (b - a) * t;

export class FX {
  constructor(scene, fogColor, fogNear, fogFar) {
    this.scene = scene;
    this.atlas = T.mkTex(T.atlasCanvas(), { srgb: false, aniso: 1 });
    this.streakTex = T.mkTex(T.streakCanvas(), { srgb: false, aniso: 1 });
    const fc = new THREE.Color(fogColor);
    const quad = new THREE.PlaneGeometry(1, 1);
    const mkBB = (max, additive, order) => {
      const { g, arrs } = mkInstGeo(quad, max, { iPos: 3, iData: 4, iCol: 4 });
      const m = new THREE.ShaderMaterial({
        vertexShader: BB_VERT, fragmentShader: BB_FRAG, transparent: true, depthWrite: false,
        blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
        uniforms: { map: { value: this.atlas }, fogColor: { value: fc }, fogNear: { value: fogNear }, fogFar: { value: fogFar }, additive: { value: additive ? 1 : 0 } }
      });
      const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = order; scene.add(mesh);
      return { g, arrs, max, mesh };
    };
    this.alp = mkBB(1800, false, 10);
    this.add = mkBB(3000, true, 11);
    const { g, arrs } = mkInstGeo(quad, 2200, { iP0: 3, iP1: 3, iCol: 4, iW: 1 });
    const sm = new THREE.ShaderMaterial({
      vertexShader: ST_VERT, fragmentShader: ST_FRAG, transparent: true, depthWrite: false, blending: THREE.NormalBlending, side: THREE.DoubleSide,
      uniforms: { map: { value: this.streakTex }, fogNear: { value: fogNear }, fogFar: { value: fogFar } }
    });
    this.str = { g, arrs, max: 2200, mesh: new THREE.Mesh(g, sm) };
    this.str.mesh.frustumCulled = false; this.str.mesh.renderOrder = 12; scene.add(this.str.mesh);
    this.P = []; this.S = []; this.sGoo = new Uint8Array(2200);
    // debris
    this.debMax = 500;
    this.deb = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: 0.7, metalness: 0.2 }), this.debMax);
    this.deb.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.deb.count = 0; this.deb.frustumCulled = false; this.deb.castShadow = false;
    this.deb.setColorAt(0, new THREE.Color(1, 1, 1)); scene.add(this.deb);
    this.D = [];
    // flat decals (ground glow, shock rings, scorch)
    const flat = (tex, additive, n, order) => {
      const arr = [];
      for (let i = 0; i < n; i++) {
        const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending, color: 0xffffff, fog: false }));
        m.rotation.x = -Math.PI / 2; m.visible = false; m.renderOrder = order; m.frustumCulled = false; scene.add(m); arr.push({ m, on: false, age: 0, life: 1, s0: 1, s1: 1, a0: 1, col: new THREE.Color() });
      }
      return arr;
    };
    this.glowTex = (() => { const c = T.cv(256, 256), g = c.getContext('2d'); const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.4)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256); return T.mkTex(c, { srgb: false, aniso: 1 }); })();
    this.gl = flat(this.glowTex, true, 14, 3);
    this.rg = flat(T.mkTex(T.ringCanvas(), { srgb: false, aniso: 1 }), true, 14, 4);
    this.sc = flat(T.mkTex(T.scorchCanvas(), { srgb: true, aniso: 1 }), false, 40, 2);
    this.scN = 0;
  }
  // generic billboard particle
  bb(p) { p.age = 0; p.add = !!p.additive; this.P.push(p); }
  streak(p) { p.age = 0; this.S.push(p); }
  debris(p) { if (this.D.length < this.debMax) { p.age = 0; this.D.push(p); } }
  flat(arr, x, z, y, s0, s1, life, col, a0) {
    const f = arr.find(o => !o.on); if (!f) return;
    f.on = true; f.age = 0; f.life = life; f.s0 = s0; f.s1 = s1; f.a0 = a0; f.col.set(col); f.m.position.set(x, y, z); f.m.visible = true;
  }
  scorch(x, z, size) {
    const f = this.sc[this.scN++ % this.sc.length]; f.on = true; f.age = 0; f.life = 1e9; f.s0 = f.s1 = size; f.a0 = 0.5; f.m.position.set(x, 0.03 + (this.scN % 7) * 0.001, z); f.m.rotation.z = Math.random() * 6; f.m.visible = true; f.col.set(0xffffff);
  }
  step(dt) {
    // billboards
    const AL = this.alp, AD = this.add;
    let na = 0, nd = 0;
    const keep = [];
    for (const p of this.P) {
      p.age += dt;
      const u = p.age / p.life;
      if (u >= 1) continue;
      p.vx *= (1 - (p.drag || 0) * dt); p.vy *= (1 - (p.drag || 0) * dt); p.vz *= (1 - (p.drag || 0) * dt);
      p.vy -= (p.grav || 0) * dt;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      if (p.y < 0.05 && p.floor) { p.y = 0.05; p.vy = 0; }
      p.rot = (p.rot || 0) + (p.vr || 0) * dt;
      const e = 1 - Math.pow(1 - u, 2);
      const size = lerp(p.s0, p.s1, e);
      let r, g, b, a;
      switch (p.ramp) {
        case 'fire': {
          if (u < 0.15) { const k = u / 0.15; r = 1; g = lerp(1, 0.86, k); b = lerp(0.85, 0.35, k); }
          else if (u < 0.55) { const k = (u - 0.15) / 0.4; r = 1; g = lerp(0.86, 0.42, k); b = lerp(0.35, 0.08, k); }
          else { const k = (u - 0.55) / 0.45; r = lerp(1, 0.4, k); g = lerp(0.42, 0.08, k); b = lerp(0.08, 0.03, k); }
          a = (p.a0 ?? 1) * (u < 0.08 ? u / 0.08 : Math.pow(1 - (u - 0.08) / 0.92, 1.3));
          break;
        }
        case 'smoke': {
          const k = Math.min(1, u * 1.6); r = lerp(p.c0 ?? 0.16, 0.5, k); g = lerp(p.c0 ?? 0.15, 0.5, k); b = lerp(p.c0 ?? 0.16, 0.52, k);
          a = (p.a0 ?? 0.5) * (u < 0.12 ? u / 0.12 : Math.pow(1 - (u - 0.12) / 0.88, 1.2));
          break;
        }
        case 'goo': { r = 0.42; g = 0.05; b = 0.04; a = (p.a0 ?? 0.9) * Math.pow(1 - u, 1.2); break; }
        case 'dust': { r = 0.72; g = 0.64; b = 0.52; a = (p.a0 ?? 0.35) * (u < 0.15 ? u / 0.15 : 1 - (u - 0.15) / 0.85); break; }
        default: { r = p.r ?? 1; g = p.g ?? 1; b = p.b ?? 1; a = (p.a0 ?? 1) * Math.pow(1 - u, p.fade ?? 1.5); }
      }
      const pool = p.add ? AD : AL; let n = p.add ? nd : na;
      if (n < pool.max) {
        const ap = pool.arrs;
        ap.iPos.array.set([p.x, p.y, p.z], n * 3);
        ap.iData.array.set([size, p.rot, p.frame || 0, 0], n * 4);
        ap.iCol.array.set([r, g, b, a], n * 4);
        if (p.add) nd++; else na++;
      }
      keep.push(p);
    }
    this.P = keep;
    for (const pool of [AL, AD]) { const n = pool === AL ? na : nd; pool.g.instanceCount = n; pool.arrs.iPos.needsUpdate = pool.arrs.iData.needsUpdate = pool.arrs.iCol.needsUpdate = true; }
    // streaks
    const ST = this.str; let ns = 0; const ks = [];
    for (const p of this.S) {
      p.age += dt; const u = p.age / p.life; if (u >= 1) continue;
      if (p.grav) p.vy -= p.grav * dt;
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      if (p.y < 0.03 && p.grav) { p.life = 0; continue; }
      const sp = Math.hypot(p.vx, p.vy, p.vz) || 1;
      const L = p.len;
      if (ns < ST.max) {
        const a = ST.arrs;
        a.iP0.array.set([p.x - p.vx / sp * L, p.y - p.vy / sp * L, p.z - p.vz / sp * L], ns * 3);
        a.iP1.array.set([p.x, p.y, p.z], ns * 3);
        const al = (p.a0 ?? 1) * (p.fadeOut ? 1 - u : 1);
        a.iCol.array.set([p.r ?? 1, p.g ?? 1, p.b ?? 1, al], ns * 4);
        a.iW.array[ns] = p.w; this.sGoo[ns] = p.goo ? 1 : 0; ns++;
      }
      ks.push(p);
    }
    this.S = ks; ST.g.instanceCount = ns;
    ST.arrs.iP0.needsUpdate = ST.arrs.iP1.needsUpdate = ST.arrs.iCol.needsUpdate = ST.arrs.iW.needsUpdate = true;
    // debris
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), s = new THREE.Vector3(), col = new THREE.Color();
    let nb = 0; const kd = [];
    for (const p of this.D) {
      p.age += dt; if (p.age >= p.life) continue;
      p.vy -= 22 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
      if (p.y < p.sz * 0.5) { p.y = p.sz * 0.5; p.vy = Math.abs(p.vy) * 0.28; p.vx *= 0.6; p.vz *= 0.6; p.vr *= 0.6; }
      p.rx += p.vr * dt; p.rz += p.vr * 0.7 * dt;
      e.set(p.rx, 0, p.rz); q.setFromEuler(e); v.set(p.x, p.y, p.z);
      const fade = Math.min(1, (p.life - p.age) / 0.4); const k = p.sz * fade; s.set(k * p.ax, k * p.ay, k * p.az);
      m.compose(v, q, s); this.deb.setMatrixAt(nb, m); col.setRGB(p.r, p.g, p.b); this.deb.setColorAt(nb, col); nb++; kd.push(p);
    }
    this.D = kd; this.deb.count = nb; this.deb.instanceMatrix.needsUpdate = true; if (this.deb.instanceColor) this.deb.instanceColor.needsUpdate = true;
    // flats
    for (const arr of [this.gl, this.rg, this.sc]) for (const f of arr) {
      if (!f.on) continue; f.age += dt; const u = f.age / f.life;
      if (u >= 1) { f.on = false; f.m.visible = false; continue; }
      const sz = lerp(f.s0, f.s1, 1 - Math.pow(1 - u, 2)); f.m.scale.set(sz, sz, 1);
      f.m.material.color.copy(f.col);
      f.m.material.opacity = arr === this.sc ? f.a0 * (f.life > 1e8 ? 1 : 1 - u) : f.a0 * Math.pow(1 - u, 1.6);
    }
  }
}
