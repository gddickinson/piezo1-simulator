// Minimal WebGL viewer for coarse-grained (one bead per residue) models: shaded sphere impostors drawn as point
// sprites, optional backbone bonds as lines, an orbit camera (drag / touch / arrow keys / wheel or +/-), and picking
// by nearest projected bead. No library: about 250 lines of plain WebGL 1.
//
// const v = createViewer(canvas, { onPick: i => ... });
// v.setModel({ positions: Float32Array(3n), colors: Float32Array(3n), sizes: Float32Array(n), bonds: Uint32Array(2m) });
// v.updatePositions(Float32Array(3n)); v.setColors(...); v.setSizes(...); v.dispose();

const VS_POINTS = `attribute vec3 aPos; attribute vec3 aCol; attribute float aSize;
uniform mat4 uMV; uniform mat4 uP; uniform float uScale; varying vec3 vCol; varying float vDepth;
void main() { vec4 p = uMV * vec4(aPos, 1.0); gl_Position = uP * p; gl_PointSize = max(2.0, aSize * uScale / -p.z);
  vCol = aCol; vDepth = -p.z; }`;
const FS_POINTS = `precision mediump float; varying vec3 vCol; varying float vDepth; uniform vec2 uFog;
void main() { vec2 c = gl_PointCoord * 2.0 - 1.0; c.y = -c.y; float r2 = dot(c, c); if (r2 > 1.0) discard;
  vec3 n = vec3(c, sqrt(1.0 - r2)); vec3 L = normalize(vec3(0.4, 0.5, 0.8));
  float diff = max(dot(n, L), 0.0); float spec = pow(max(dot(reflect(-L, n), vec3(0.0, 0.0, 1.0)), 0.0), 24.0);
  vec3 col = vCol * (0.28 + 0.78 * diff) + vec3(0.35) * spec;
  float fog = clamp((vDepth - uFog.x) / (uFog.y - uFog.x), 0.0, 0.75); col = mix(col, vec3(0.02, 0.03, 0.06), fog);
  gl_FragColor = vec4(col, 1.0); }`;
const VS_LINES = `attribute vec3 aPos; attribute vec3 aCol; uniform mat4 uMV; uniform mat4 uP; varying vec3 vCol;
void main() { gl_Position = uP * uMV * vec4(aPos, 1.0); vCol = aCol; }`;
const FS_LINES = `precision mediump float; varying vec3 vCol; void main() { gl_FragColor = vec4(vCol * 0.75, 1.0); }`;

function shader(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
function program(gl, vs, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, shader(gl, gl.VERTEX_SHADER, vs)); gl.attachShader(p, shader(gl, gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}

// 4x4 column-major helpers
const mul = (a, b) => { const o = new Float32Array(16);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; o[i * 4 + j] = s; }
  return o; };
const persp = (fov, asp, n, f) => { const t = 1 / Math.tan(fov / 2);
  return new Float32Array([t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) / (n - f), -1, 0, 0, 2 * f * n / (n - f), 0]); };
const rotX = a => { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]); };
const trans = (x, y, z) => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]);

export function webglAvailable() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl') || c.getContext('experimental-webgl')); }
  catch { return false; }
}

export function createViewer(canvas, { onPick = null, background = [0.02, 0.03, 0.06] } = {}) {
  const gl = canvas.getContext('webgl', { antialias: true, preserveDrawingBuffer: true });
  if (!gl) throw new Error('WebGL is not available in this browser');
  const pp = program(gl, VS_POINTS, FS_POINTS), lp = program(gl, VS_LINES, FS_LINES);
  const buf = { pos: gl.createBuffer(), col: gl.createBuffer(), size: gl.createBuffer(), idx: gl.createBuffer() };
  // Camera: yaw/pitch about the model centre. The canonical frame has the C3 axis on +z, so the default view
  // (pitch -90 deg) looks at the side of the trimer with the extracellular cap up and the membrane horizontal.
  const cam = { yaw: 0, pitch: -Math.PI / 2, dist: 400, radius: 150, center: [0, 0, 0] };
  let model = null, nBonds = 0, raf = 0, alive = true, mv = null, proj = null;

  function setModel({ positions, colors, sizes, bonds = null }) {
    model = { positions, colors, sizes, n: positions.length / 3 };
    let c = [0, 0, 0], r = 0;
    for (let i = 0; i < model.n; i++) for (let a = 0; a < 3; a++) c[a] += positions[3 * i + a] / model.n;
    for (let i = 0; i < model.n; i++) r = Math.max(r, Math.hypot(positions[3 * i] - c[0], positions[3 * i + 1] - c[1], positions[3 * i + 2] - c[2]));
    cam.center = c; cam.radius = r || 50; cam.dist = cam.radius * 2.6;
    upload(gl.ARRAY_BUFFER, buf.pos, positions); upload(gl.ARRAY_BUFFER, buf.col, colors); upload(gl.ARRAY_BUFFER, buf.size, sizes);
    nBonds = bonds ? bonds.length : 0;
    if (bonds) gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buf.idx), gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, bonds, gl.STATIC_DRAW);
    draw();
  }
  function upload(target, b, arr) { gl.bindBuffer(target, b); gl.bufferData(target, arr, gl.DYNAMIC_DRAW); }
  function updatePositions(p) { model.positions = p; upload(gl.ARRAY_BUFFER, buf.pos, p); draw(); }
  function setColors(c) { model.colors = c; upload(gl.ARRAY_BUFFER, buf.col, c); draw(); }
  function setSizes(s) { model.sizes = s; upload(gl.ARRAY_BUFFER, buf.size, s); draw(); }
  let showBonds = true;
  function setBonds(on) { showBonds = on; draw(); }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  }
  function matrices() {
    const asp = canvas.width / Math.max(1, canvas.height);
    proj = persp(0.7, asp, Math.max(1, cam.dist - cam.radius * 1.5), cam.dist + cam.radius * 1.5);
    mv = mul(trans(0, 0, -cam.dist), mul(rotX(cam.pitch), mul(rotZ(cam.yaw), trans(-cam.center[0], -cam.center[1], -cam.center[2]))));
  }
  function bind(p, name, b, size) {
    const loc = gl.getAttribLocation(p, name);
    if (loc < 0) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
  }
  function draw() {
    if (!alive || raf) return;
    raf = requestAnimationFrame(() => { raf = 0; render(); });
  }
  function render() {
    resize();
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(...background, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (!model) return;
    gl.enable(gl.DEPTH_TEST);
    matrices();
    if (showBonds && nBonds) {
      gl.useProgram(lp);
      for (let i = 0; i < 3; i++) gl.disableVertexAttribArray(i);
      bind(lp, 'aPos', buf.pos, 3); bind(lp, 'aCol', buf.col, 3);
      gl.uniformMatrix4fv(gl.getUniformLocation(lp, 'uMV'), false, mv); gl.uniformMatrix4fv(gl.getUniformLocation(lp, 'uP'), false, proj);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buf.idx);
      gl.drawElements(gl.LINES, nBonds, gl.UNSIGNED_INT, 0);
    }
    gl.useProgram(pp);
    bind(pp, 'aPos', buf.pos, 3); bind(pp, 'aCol', buf.col, 3); bind(pp, 'aSize', buf.size, 1);
    gl.uniformMatrix4fv(gl.getUniformLocation(pp, 'uMV'), false, mv); gl.uniformMatrix4fv(gl.getUniformLocation(pp, 'uP'), false, proj);
    gl.uniform1f(gl.getUniformLocation(pp, 'uScale'), canvas.height / (2 * Math.tan(0.35)));
    gl.uniform2f(gl.getUniformLocation(pp, 'uFog'), cam.dist - cam.radius * 0.2, cam.dist + cam.radius * 1.2);
    gl.drawArrays(gl.POINTS, 0, model.n);
  }
  gl.getExtension('OES_element_index_uint');

  // --- interaction ---
  let drag = null;
  const down = (x, y) => { drag = { x, y, x0: x, y0: y }; };
  const move = (x, y) => {
    if (!drag) return;
    cam.yaw += (x - drag.x) * 0.008; cam.pitch += (y - drag.y) * 0.008;
    cam.pitch = Math.max(-Math.PI, Math.min(0, cam.pitch));
    drag.x = x; drag.y = y; draw();
  };
  const up = (x, y) => {
    if (drag && Math.hypot(x - drag.x0, y - drag.y0) < 4 && onPick) { const i = pick(x, y); if (i >= 0) onPick(i); }
    drag = null;
  };
  const rect = () => canvas.getBoundingClientRect();
  const onDown = e => { const r = rect(); down(e.clientX - r.left, e.clientY - r.top); canvas.setPointerCapture?.(e.pointerId); };
  const onMove = e => { const r = rect(); move(e.clientX - r.left, e.clientY - r.top); };
  const onUp = e => { const r = rect(); up(e.clientX - r.left, e.clientY - r.top); };
  const onWheel = e => { e.preventDefault(); zoom(e.deltaY > 0 ? 1.1 : 1 / 1.1); };
  const onKey = e => {
    const k = { ArrowLeft: () => (cam.yaw -= 0.1), ArrowRight: () => (cam.yaw += 0.1), ArrowUp: () => (cam.pitch = Math.max(-Math.PI, cam.pitch - 0.1)),
      ArrowDown: () => (cam.pitch = Math.min(0, cam.pitch + 0.1)), '+': () => zoom(1 / 1.15), '=': () => zoom(1 / 1.15), '-': () => zoom(1.15) }[e.key];
    if (k) { e.preventDefault(); k(); draw(); }
  };
  function zoom(f) { cam.dist = Math.max(cam.radius * 0.6, Math.min(cam.radius * 8, cam.dist * f)); draw(); }
  canvas.style.touchAction = 'none';
  canvas.tabIndex = 0;
  canvas.addEventListener('pointerdown', onDown); canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp); canvas.addEventListener('wheel', onWheel, { passive: false });
  canvas.addEventListener('keydown', onKey);
  const ro = new ResizeObserver(draw); ro.observe(canvas);

  // Nearest bead to the click among those whose projected disc contains it, front-most first.
  function pick(x, y) {
    if (!model || !mv) return -1;
    const m = mul(proj, mv), w = canvas.clientWidth, h = canvas.clientHeight;
    let best = -1, bestDepth = Infinity;
    for (let i = 0; i < model.n; i++) {
      const px = model.positions[3 * i], py = model.positions[3 * i + 1], pz = model.positions[3 * i + 2];
      const cx = m[0] * px + m[4] * py + m[8] * pz + m[12], cy = m[1] * px + m[5] * py + m[9] * pz + m[13];
      const cz = m[2] * px + m[6] * py + m[10] * pz + m[14], cw = m[3] * px + m[7] * py + m[11] * pz + m[15];
      const sx = (cx / cw * 0.5 + 0.5) * w, sy = (1 - (cy / cw * 0.5 + 0.5)) * h;
      const rpx = Math.max(4, 0.5 * model.sizes[i] * (h / (2 * Math.tan(0.35))) / cw);
      if (Math.hypot(sx - x, sy - y) <= rpx && cz / cw < bestDepth) { bestDepth = cz / cw; best = i; }
    }
    return best;
  }
  function resetView() { cam.yaw = 0; cam.pitch = -Math.PI / 2; cam.dist = cam.radius * 2.6; draw(); }
  function setView(view) { if (view === 'top') { cam.pitch = 0; cam.yaw = 0; } else resetView(); draw(); }
  function dispose() {
    alive = false; cancelAnimationFrame(raf); ro.disconnect();
    canvas.removeEventListener('pointerdown', onDown); canvas.removeEventListener('pointermove', onMove);
    canvas.removeEventListener('pointerup', onUp); canvas.removeEventListener('wheel', onWheel); canvas.removeEventListener('keydown', onKey);
    gl.getExtension('WEBGL_lose_context')?.loseContext();
  }
  return { setModel, updatePositions, setColors, setSizes, setBonds, resetView, setView, dispose, redraw: draw };
}

const rotZ = a => { const c = Math.cos(a), s = Math.sin(a); return new Float32Array([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); };

// Colour helpers shared by the pages.
export function hexToRgb(hex) {
  const h = hex.replace('#', ''), v = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
  return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255];
}
// Brighten dark annotation colours so they read on the dark viewport, keeping the hue.
export function lift(rgb, floor = 0.38) {
  const m = Math.max(...rgb);
  return m >= floor || m === 0 ? rgb : rgb.map(c => c * floor / m);
}
export function rainbow(t) {
  const a = (1 - t) * 240 / 360;   // blue (N) to red (C)
  const f = n => { const k = (n + a * 12) % 12; return 0.5 - 0.5 * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  return [f(0), f(8), f(4)];
}
