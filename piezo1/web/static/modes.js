// Modes page: the elastic-network modes of 7WLT (full model, computed by physics.anm and shipped), animated in
// WebGL, with each mode's overlap with the observed 7WLT -> 7WLU flattening. The reduced model below it is
// re-solved in your browser (anm_engine.js in a worker; see modes_reduced.js).
import { route, app, api, esc, $, $$, slider, animate } from './core.js';
import { createViewer, webglAvailable } from './gl_viewer.js';
import { loadModes, decodeMode, PROTOMER_RGB, onLeaveAll } from './model.js';
import { renderReduced } from './modes_reduced.js';

route('modes', async () => {
  const [m, st, ep] = await Promise.all([loadModes(), api('/structures'), api('/engine_parameters')]);
  const shipped = new Map(m.vectors.map(v => [v.mode, v.int8_b64]));
  const n = m.n_sites, per = n / 3;
  app().innerHTML = `
  <p class="kicker">Elastic network · physics.anm</p>
  <h1>One symmetric mode, most of the gating motion</h1>
  <p class="lead">An anisotropic network model joins every pair of C-alphas within ${m.cutoff_A} Å by a spring
  (${esc(m.spring.replace('_', '-'))} stiffness) and diagonalises the result. Each low-frequency mode is labelled by how it behaves
  under the channel's three-fold rotation: <b>A</b> modes are symmetric, <b>E</b> modes come in pairs and are not. Isotropic
  membrane tension is itself three-fold symmetric, so only an A mode can couple to it at first order.</p>
  <div class="tiles">
    <div class="tile"><b>${n}</b><span>sites: 7WLT residues shared with 7WLU, ×3</span></div>
    <div class="tile"><b>${m.rmsd_A.toFixed(1)} Å</b><span>RMSD between curved 7WLT and flattened 7WLU after superposition</span></div>
    <div class="tile"><b>${m.best_A_overlap.toFixed(3)}</b><span>overlap of mode ${m.best_A_mode + 1} (A) with that displacement</span></div>
  </div>
  <div class="row">
    <div><label>Show</label><div class="seg" id="what"><button data-w="mode" class="on">Mode</button><button data-w="obs">Observed 7WLT → 7WLU</button></div></div>
    <div><label>Colour by</label><div class="seg" id="col"><button data-c="amp" class="on">Displacement</button><button data-c="protomer">Protomer</button></div></div>
    <div id="amphost"></div>
  </div>
  <div class="viewer" id="vwrap"><canvas id="gl" aria-label="3-D view of 7WLT moving along the selected mode"></canvas><div class="hud" id="hud"></div></div>
  <p class="small mute" id="caption"></p>
  <h2>The spectrum</h2>
  <p class="small">The lowest ${m.eigenvalues.length} non-rigid modes (the network has ${m.n_components} connected component${m.n_components > 1 ? 's' : ''};
  ${6 * m.n_components} rigid-body modes dropped). Eigenvalues are in the arbitrary units the spring constant sets; only ratios mean anything.
  Within an E pair the split between the two members is the solver's choice of basis, so read their overlaps as a pair.
  Modes with a <b>▶</b> are shipped and can be animated.</p>
  <div class="tbl-wrap"><table><thead><tr><th>Mode</th><th>λ / λ₁</th><th>Symmetry</th><th>C3 character</th><th>Overlap</th><th>Cumulative</th><th>Collectivity</th></tr></thead>
  <tbody id="tab">${m.eigenvalues.map((e, i) => `<tr class="${shipped.has(i) ? 'click' : ''}${i === m.best_A_mode ? ' sel' : ''}" data-i="${i}" ${shipped.has(i) ? 'tabindex="0"' : ''}>
    <td class="mono">${shipped.has(i) ? '▶ ' : ''}${i + 1}</td><td class="mono">${(e / m.eigenvalues[0]).toFixed(2)}</td>
    <td><span class="tag ${m.symmetry[i] === 'A' ? 'a' : ''}">${m.symmetry[i]}</span></td><td class="mono">${m.character[i].toFixed(3)}</td>
    <td class="mono">${m.overlap[i].toFixed(3)}</td><td class="mono">${m.cumulative_overlap[i].toFixed(3)}</td><td class="mono">${m.collectivity[i].toFixed(3)}</td></tr>`).join('')}</tbody></table></div>
  <p class="small mute">Source: ${esc(m.source)}. Recomputed from the deposited coordinates each time the site is built (<code>piezo1.web.export</code>),
  which checks it against the project's recorded claim (0.705 ± 0.05) before writing; on the shipped coordinates (rounded to 0.01 Å,
  canonical frame) it comes out at ${m.best_A_overlap.toFixed(4)}.</p>
  <div id="reduced"></div>`;

  if (!webglAvailable()) { $('#vwrap').innerHTML = '<p class="err" style="padding:20px">WebGL is not available, so the modes cannot be animated here; the table still holds every number.</p>'; }
  else setupViewer();
  renderReduced($('#reduced'), m, ep.parameters);

  function setupViewer() {
    const curved = Float32Array.from(m.curved_xyz), flat = Float32Array.from(m.flat_fitted_xyz);
    const bondIdx = [];
    for (let p = 0; p < 3; p++) for (let i = 1; i < per; i++) if (m.residues[i] === m.residues[i - 1] + 1) bondIdx.push(p * per + i - 1, p * per + i);
    const viewer = createViewer($('#gl'));
    let what = 'mode', colour = 'amp', modeIdx = m.best_A_mode, amp = 12, vec = decodeMode(shipped.get(modeIdx));
    const obs = new Float32Array(curved.length);
    for (let i = 0; i < obs.length; i++) obs[i] = flat[i] - curved[i];
    viewer.setModel({ positions: curved.slice(), colors: colourBy(), sizes: new Float32Array(n).fill(5), bonds: new Uint32Array(bondIdx) });
    slider($('#amphost'), { id: 'amp', label: 'Mode amplitude, peak displacement (Å)', min: 2, max: 30, step: 1, value: amp }, v => { amp = v; });
    function field() { return what === 'obs' ? obs : vec; }
    function colourBy() {
      const c = new Float32Array(3 * n), f = field();
      let peak = 0;
      const mag = new Float32Array(n);
      for (let i = 0; i < n; i++) { mag[i] = Math.hypot(f[3 * i], f[3 * i + 1], f[3 * i + 2]); peak = Math.max(peak, mag[i]); }
      for (let i = 0; i < n; i++) {
        if (colour === 'protomer') { c.set(PROTOMER_RGB[Math.floor(i / per)], 3 * i); continue; }
        const t = mag[i] / (peak || 1);
        c.set([0.2 + 0.8 * t, 0.35 + 0.35 * (1 - Math.abs(2 * t - 1)), 1 - 0.8 * t], 3 * i);
      }
      return c;
    }
    function caption() {
      $('#caption').innerHTML = what === 'obs'
        ? 'Observed displacement: 7WLU superposed on 7WLT and the C-alpha positions <b>interpolated linearly</b> between them, for display only. This is not a trajectory; the desktop app\'s morph module offers restrained and modal paths that report their own geometry error.'
        : `Mode ${modeIdx + 1} (${m.symmetry[modeIdx]}), drawn as a sinusoidal oscillation at the chosen peak amplitude. Normal-mode amplitudes are not absolute: the size of the motion is yours to set, its direction is the model's.`;
      $('#hud').innerHTML = what === 'obs' ? '<b>7WLT ↔ 7WLU</b> (interpolated)' : `<b>mode ${modeIdx + 1}</b> · ${m.symmetry[modeIdx]} · overlap ${m.overlap[modeIdx].toFixed(3)}`;
    }
    $$('#what button').forEach(b => { b.onclick = () => { $$('#what button').forEach(x => x.classList.toggle('on', x === b)); what = b.dataset.w; viewer.setColors(colourBy()); caption(); }; });
    $$('#col button').forEach(b => { b.onclick = () => { $$('#col button').forEach(x => x.classList.toggle('on', x === b)); colour = b.dataset.c; viewer.setColors(colourBy()); }; });
    const choose = tr => {
      const i = +tr.dataset.i;
      if (!shipped.has(i)) return;
      modeIdx = i; vec = decodeMode(shipped.get(i)); what = 'mode';
      $$('#what button').forEach(x => x.classList.toggle('on', x.dataset.w === 'mode'));
      $$('#tab tr').forEach(r => r.classList.toggle('sel', r === tr));
      viewer.setColors(colourBy()); caption();
    };
    $$('#tab tr').forEach(tr => { tr.onclick = () => choose(tr); tr.onkeydown = e => { if (e.key === 'Enter') choose(tr); }; });
    caption();
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches, pos = curved.slice();
    const stop = animate(t => {
      const s = still ? 0.6 : Math.sin(t / 600), f = field();
      if (what === 'obs') { const u = still ? 1 : 0.5 + 0.5 * s; for (let i = 0; i < pos.length; i++) pos[i] = curved[i] + u * f[i]; }
      else for (let i = 0; i < pos.length; i++) pos[i] = curved[i] + amp * s * f[i];
      viewer.updatePositions(pos);
    });
    onLeaveAll(stop);
    onLeaveAll(() => viewer.dispose());
  }
});
