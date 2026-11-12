// Modes page, part 2: a reduced elastic network re-solved in the browser. Every stride-th residue of the same
// 7WLT/7WLU sites, a dense Hessian and a full eigensolve in a worker (anm_engine.js, node-tested against
// physics.anm on these coordinates). Fewer beads need longer springs to stay rigid; too short a cutoff leaves
// zero-energy (floppy) modes, which the page flags rather than labelling them as motions.
import { esc, $, $$, animate } from './core.js';
import { createViewer, webglAvailable } from './gl_viewer.js';
import { PROTOMER_RGB, onLeaveAll } from './model.js';

const STRIDES = { 16: '~1 s', 12: '~3 s', 8: '~10 s' };

export function renderReduced(host, m, P) {
  host.innerHTML = `
  <h2>Re-solve a reduced network yourself</h2>
  <p>The full ${m.n_sites}-site model is too large to diagonalise densely in a browser, so it was solved in Python. Here every
  <i>k</i>-th residue of the same sites is kept (identically in each protomer, so the symmetry labels stay valid) and the
  network is rebuilt and solved in your browser with the project's own spring models and symmetry test. The JavaScript is
  checked against <code>physics.anm</code> on these coordinates for strides 12 and 16 at 40 Å: eigenvalues to 10<sup>-6</sup>,
  identical A/E labels, identical A-mode overlaps.</p>
  <div class="row">
    <div><label for="stride">Keep every k-th residue</label><select id="stride">${Object.entries(STRIDES).map(([k, t]) => `<option value="${k}" ${k === '12' ? 'selected' : ''}>k = ${k} (${t})</option>`).join('')}</select></div>
    <div><label for="cut">Spring cutoff (Å)</label><input id="cut" type="number" min="10" max="60" step="1" value="40"></div>
    <div><label for="spring">Spring model</label><select id="spring"><option value="inverse_square" selected>inverse square (default)</option><option value="uniform">uniform</option><option value="inverse_sixth">inverse sixth</option></select></div>
    <div><button id="go">Solve</button></div>
  </div>
  <p class="small mute">Symmetry tolerance ${P['anm.symmetry_tolerance'].value} and d₀ = ${P['anm.d0'].value} Å from the parameter registry.
  The full model uses a ${P['anm.cutoff'].value} Å cutoff (${esc(P['anm.cutoff'].citation)}); a reduced model needs a longer one because its beads are further apart.</p>
  <div id="rstatus" class="small" role="status"></div>
  <div class="two">
    <div class="viewer" id="rwrap"><canvas id="rgl" aria-label="Reduced elastic network, animating the selected mode"></canvas><div class="hud" id="rhud"></div></div>
    <div class="tbl-wrap" style="max-height:min(62vh,560px)"><table><thead><tr><th>Mode</th><th>λ</th><th>Sym.</th><th>Overlap</th><th>Cum.</th></tr></thead><tbody id="rtab"></tbody></table></div>
  </div>`;

  const curved = pts(m.curved_xyz), flat = pts(m.flat_fitted_xyz);
  let worker = null, viewer = null, res = null, sel = 0, base = null;
  const gl = webglAvailable();
  if (gl) { viewer = createViewer($('#rgl', host)); onLeaveAll(() => viewer.dispose()); }
  else $('#rwrap', host).innerHTML = '<p class="err" style="padding:20px">WebGL is not available; the table still shows the result.</p>';
  onLeaveAll(() => worker && worker.terminate());

  function solve() {
    const opts = { stride: +$('#stride', host).value, cutoff: +$('#cut', host).value, spring: $('#spring', host).value,
      d0: P['anm.d0'].value, gamma: P['anm.gamma'].value, tolerance: P['anm.symmetry_tolerance'].value, nModes: 20 };
    if (worker) worker.terminate();
    worker = new Worker(new URL('./anm_worker.js', import.meta.url), { type: 'module' });
    $('#go', host).disabled = true;
    $('#rstatus', host).textContent = `Solving a ${3 * Math.ceil(curved.length / 3 / opts.stride)}-site network...`;
    worker.onmessage = ({ data }) => {
      $('#go', host).disabled = false;
      if (!data.ok) { $('#rstatus', host).innerHTML = `<span class="err">${esc(data.error)}</span>`; return; }
      res = data.result; show(opts, data.ms);
    };
    worker.onerror = e => { $('#go', host).disabled = false; $('#rstatus', host).innerHTML = `<span class="err">${esc(e.message || 'worker failed')}</span>`; };
    worker.postMessage({ curved, flat, opts });
  }

  function show(opts, ms) {
    const ev = res.eigenvalues, scale = Math.max(...ev.map(Math.abs)) || 1;
    const floppy = ev.filter(v => Math.abs(v) < 1e-9 * scale || v < 1e-12).length;
    sel = res.bestA >= 0 ? res.bestA : 0;
    $('#rstatus', host).innerHTML = `${res.nSites} sites, ${res.nContacts} springs, ${res.nComponents} component${res.nComponents > 1 ? 's' : ''},
      solved in ${(ms / 1000).toFixed(1)} s. ` + (floppy
      ? `<span class="err">${floppy} of the 20 lowest modes have zero energy: the network is not rigid at this cutoff, so those are
         floppy beads rather than motions, and the A/E labels and overlaps below are not meaningful. Lengthen the cutoff.</span>`
      : res.bestA >= 0
        ? `Best symmetric mode: <b>${res.bestA + 1}</b>, overlap <b>${res.overlap[res.bestA].toFixed(3)}</b> with the observed flattening
           (full model: mode ${m.best_A_mode + 1}, ${m.best_A_overlap.toFixed(3)}).`
        : 'No A mode among the 20 lowest.');
    $('#rtab', host).innerHTML = ev.map((e, i) => `<tr class="click${i === sel ? ' sel' : ''}" data-i="${i}" tabindex="0"><td class="mono">${i + 1}</td>
      <td class="mono">${e.toExponential(2)}</td><td><span class="tag ${res.symmetry[i] === 'A' ? 'a' : ''}">${res.symmetry[i]}</span></td>
      <td class="mono">${res.overlap[i].toFixed(3)}</td><td class="mono">${res.cumulative[i].toFixed(3)}</td></tr>`).join('');
    $$('#rtab tr', host).forEach(tr => {
      const pick = () => { sel = +tr.dataset.i; $$('#rtab tr', host).forEach(r => r.classList.toggle('sel', r === tr)); hud(); };
      tr.onclick = pick; tr.onkeydown = e => { if (e.key === 'Enter') pick(); };
    });
    if (!viewer) return;
    base = Float32Array.from(res.coords.flat());
    const n = res.nSites, per = n / 3, col = new Float32Array(3 * n), b = [];
    for (let i = 0; i < n; i++) col.set(PROTOMER_RGB[Math.floor(i / per)], 3 * i);
    for (let p = 0; p < 3; p++) for (let i = 1; i < per; i++) b.push(p * per + i - 1, p * per + i);
    viewer.setModel({ positions: base.slice(), colors: col, sizes: new Float32Array(n).fill(10), bonds: new Uint32Array(b) });
    hud();
  }
  function hud() { if (res) $('#rhud', host).innerHTML = `<b>reduced mode ${sel + 1}</b> · ${res.symmetry[sel]} · overlap ${res.overlap[sel].toFixed(3)}`; }

  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (viewer) {
    const stop = animate(t => {
      if (!res || !base) return;
      const v = res.vectors[sel];
      let peak = 0;
      for (let i = 0; i < v.length; i += 3) peak = Math.max(peak, Math.hypot(v[i], v[i + 1], v[i + 2]));
      const s = (still ? 0.6 : Math.sin(t / 600)) * 12 / (peak || 1), pos = new Float32Array(base.length);
      for (let i = 0; i < pos.length; i++) pos[i] = base[i] + s * v[i];
      viewer.updatePositions(pos);
    });
    onLeaveAll(stop);
  }
  $('#go', host).onclick = solve;
  solve();
}

function pts(flat) { const o = []; for (let i = 0; i < flat.length; i += 3) o.push([flat[i], flat[i + 1], flat[i + 2]]); return o; }
