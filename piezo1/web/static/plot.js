// Small canvas line/scatter plot for the analysis pages: axes, ticks, labelled series, optional reference lines.
// plot(canvas, { series: [{ x, y, color, label, points? }], xlabel, ylabel, xlim?, ylim?, hlines?, vlines? })
export function plot(canvas, { series, xlabel = '', ylabel = '', xlim = null, ylim = null, hlines = [], vlines = [], equal = false }) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2), W = canvas.clientWidth, H = canvas.clientHeight;
  canvas.width = W * dpr; canvas.height = H * dpr;
  const g = canvas.getContext('2d');
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
  const xs = series.flatMap(s => s.x).filter(Number.isFinite), ys = series.flatMap(s => s.y).filter(Number.isFinite);
  let [x0, x1] = xlim || [Math.min(...xs), Math.max(...xs)], [y0, y1] = ylim || [Math.min(...ys), Math.max(...ys)];
  if (x0 === x1) { x0 -= 1; x1 += 1; } if (y0 === y1) { y0 -= 1; y1 += 1; }
  if (!ylim) { const pad = (y1 - y0) * 0.06; y0 -= pad; y1 += pad; }
  const m = { l: 54, r: 12, t: 12, b: 38 }, pw = W - m.l - m.r, ph = H - m.t - m.b;
  if (equal) {   // same scale on both axes (for cross-sections)
    const sx = pw / (x1 - x0), sy = ph / (y1 - y0), s = Math.min(sx, sy);
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    x0 = cx - pw / s / 2; x1 = cx + pw / s / 2; y0 = cy - ph / s / 2; y1 = cy + ph / s / 2;
  }
  const X = x => m.l + (x - x0) / (x1 - x0) * pw, Y = y => m.t + (1 - (y - y0) / (y1 - y0)) * ph;
  const css = getComputedStyle(document.documentElement);
  const ink = css.getPropertyValue('--mute').trim() || '#94a3c6', line = css.getPropertyValue('--line').trim() || '#212c4c';
  g.font = '11px ui-monospace, Menlo, monospace'; g.fillStyle = ink; g.strokeStyle = line; g.lineWidth = 1;
  for (const [t, isX] of [...ticks(x0, x1).map(t => [t, true]), ...ticks(y0, y1).map(t => [t, false])]) {
    g.beginPath();
    if (isX) { g.moveTo(X(t), m.t); g.lineTo(X(t), m.t + ph); g.stroke(); g.textAlign = 'center'; g.fillText(fmt(t), X(t), H - m.b + 14); }
    else { g.moveTo(m.l, Y(t)); g.lineTo(m.l + pw, Y(t)); g.stroke(); g.textAlign = 'right'; g.fillText(fmt(t), m.l - 6, Y(t) + 4); }
  }
  g.textAlign = 'center'; g.fillText(xlabel, m.l + pw / 2, H - 6);
  g.save(); g.translate(12, m.t + ph / 2); g.rotate(-Math.PI / 2); g.fillText(ylabel, 0, 0); g.restore();
  g.save(); g.beginPath(); g.rect(m.l, m.t, pw, ph); g.clip();
  for (const h of hlines) dashed(g, X(x0), Y(h.y), X(x1), Y(h.y), h.color || ink);
  for (const v of vlines) dashed(g, X(v.x), Y(y0), X(v.x), Y(y1), v.color || ink);
  for (const s of series) {
    g.strokeStyle = g.fillStyle = s.color; g.lineWidth = s.width || 2;
    if (s.points) { s.x.forEach((x, i) => { if (Number.isFinite(s.y[i])) { g.beginPath(); g.arc(X(x), Y(s.y[i]), s.r || 3, 0, 7); g.fill(); } }); continue; }
    g.beginPath(); let pen = false;
    s.x.forEach((x, i) => { const y = s.y[i]; if (!Number.isFinite(y)) { pen = false; return; } pen ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)); pen = true; });
    g.stroke();
  }
  g.restore();
  let lx = m.l + 8, ly = m.t + 14;
  for (const s of series.filter(s => s.label)) {
    g.fillStyle = s.color; g.fillRect(lx, ly - 8, 10, 3); g.fillStyle = ink; g.textAlign = 'left'; g.fillText(s.label, lx + 14, ly - 4); ly += 15;
  }
}
function dashed(g, a, b, c, d, color) { g.save(); g.setLineDash([4, 4]); g.strokeStyle = color; g.beginPath(); g.moveTo(a, b); g.lineTo(c, d); g.stroke(); g.restore(); }
function ticks(a, b) {
  const step = 10 ** Math.floor(Math.log10((b - a) / 5)), mult = [1, 2, 5, 10].find(k => (b - a) / (step * k) <= 6) || 10, s = step * mult;
  const out = []; for (let t = Math.ceil(a / s) * s; t <= b + 1e-9; t += s) out.push(+t.toPrecision(12)); return out;
}
function fmt(t) { return Math.abs(t) >= 1e4 || (Math.abs(t) < 1e-3 && t !== 0) ? t.toExponential(0) : String(+t.toPrecision(4)); }
