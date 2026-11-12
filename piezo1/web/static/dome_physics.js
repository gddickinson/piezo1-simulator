// Dome page, parts 2 and 3: Guo & MacKinnon's idealised dome (physics.dome_idealised) and the two-state gating
// model (physics.dome), both closed-form and both node-tested against the Python. Every slider starts at its
// registered value and is bounded by the registry's own bounds; moving one is a sensitivity, not a measurement.
import { esc, $, slider } from './core.js';
import { idealisedDome, flatteningSeries, openProbability, halfActivationMNm, mnmToKtPerNm2, KT_PER_NM2_IN_MNM } from './dome_engine.js';
import { plot } from './plot.js';

const ref = r => (r ? `${esc((r.authors || '').split(',')[0])} et al. ${esc(r.year || '')}, ${esc(r.journal || '')}` : '');
const param = p => `<span class="mute small" title="${esc(p.source_note || '')}">${esc(p.key)} = ${p.value} ${esc(p.unit || '')}; ${esc(p.citation)}${p.reference ? ' (' + ref(p.reference) + ')' : ''}</span>`;

export function renderPhysics(host, ep) {
  const P = ep.parameters, F = ep.published_figure7;
  host.innerHTML = `
  <h2>Guo &amp; MacKinnon's idealised dome</h2>
  <p>Figure 7 of Guo &amp; MacKinnon (eLife 2017) idealises the dome as a spherical cap: a mid-plane sphere of radius R whose
  centre sits a height c above the membrane plane. Two lengths fix everything else by closed-form geometry. At the paper's
  values this reproduces every number it quotes, to its own rounding.</p>
  <div class="two">
    <div id="idctl"></div>
    <canvas class="plot" id="capplot" aria-label="Cross-section of the idealised dome"></canvas>
  </div>
  <div class="scroll"><table id="idtab"></table></div>
  <h3>Flattening at constant membrane area (Figure 7c)</h3>
  <p class="small">The cap flattens without gaining or losing bilayer: as its polar angle falls, area moves from the curved dome
  into the plane. The bending energy released and the projected area gained, both relative to the closed dome, are what the
  paper's free-energy argument rests on; tension times that projected area is the work tension does.</p>
  <div class="two"><div id="flctl"></div><canvas class="plot" id="flplot" aria-label="Energy terms along the flattening"></canvas></div>
  <h2>Two-state gating</h2>
  <p>The simplest tension-gated channel: ΔG(T) = ΔG₀ − T·ΔA, P<sub>open</sub> = 1 / (1 + e<sup>ΔG/k<sub>B</sub>T</sup>).
  The defaults are Cox et al.'s functionally fitted values, which reproduce measured tension–response curves; they are not the
  structural area changes, which the desktop application compares route by route (<code>DomeModel.compare_gating_area_routes</code>).</p>
  <div class="two"><div id="gtctl"></div><canvas class="plot" id="gtplot" aria-label="Open probability against membrane tension"></canvas></div>
  <p id="gtout" class="num"></p>`;

  // --- idealised dome ---
  const s = { R: P['dome.published_radius_closed'].value, c: P['dome.idealised_center_height'].value,
    kappa: P['membrane.kappa'].value, thick: P['membrane.thickness'].value };
  const ctl = $('#idctl', host);
  slider(ctl, { id: 'R', label: 'Mid-plane radius R (nm)', min: 6, max: 20, step: 0.1, value: s.R, fmt: v => v.toFixed(1) }, v => { s.R = v; idealised(); });
  slider(ctl, { id: 'c', label: 'Centre height c above the plane (nm)', min: 0, max: 15, step: 0.1, value: s.c, fmt: v => v.toFixed(1) }, v => { s.c = v; idealised(); });
  slider(ctl, { id: 'k', label: 'Bending modulus κ (k_BT)', min: P['membrane.kappa'].minimum, max: P['membrane.kappa'].maximum, step: 1, value: s.kappa }, v => { s.kappa = v; idealised(); });
  ctl.insertAdjacentHTML('beforeend', `<p>${param(P['dome.published_radius_closed'])}<br>${param(P['dome.idealised_center_height'])}<br>${param(P['membrane.kappa'])}</p>`);
  let dome = null;
  function idealised() {
    if (s.c >= s.R) { $('#idtab', host).innerHTML = '<tr><td class="err">c must be smaller than R, or the sphere never reaches the plane (the Python raises rather than clamping).</td></tr>'; return; }
    dome = idealisedDome(s.R, s.c, s.thick, s.kappa);
    const rows = [['opening_diameter_nm', 'Opening diameter', 'nm'], ['depth_nm', 'Depth', 'nm'], ['dome_area_nm2', 'Mid-plane area', 'nm²'],
      ['projected_area_nm2', 'Projected area', 'nm²'], ['delta_area_nm2', 'Area released if flattened', 'nm²'],
      ['bending_energy_kT', 'Bending energy of the cap', 'k_BT'], ['contact_angle_deg', 'Contact angle at the rim', '°']];
    $('#idtab', host).innerHTML = `<thead><tr><th>Quantity</th><th>This model</th><th>Paper (Figure 7)</th><th>Where the paper says it</th></tr></thead><tbody>${rows.map(([k, label, u]) => {
      const pub = F[k];
      return `<tr><td>${label}</td><td class="num">${dome[k].toFixed(1)} ${u}</td><td>${pub ? `${pub.value}${pub.tolerance ? ' ± ' + pub.tolerance : ''} ${u}` : '<span class="mute">not stated</span>'}</td><td class="small mute">${pub ? esc(pub.where) : ''}</td></tr>`;
    }).join('')}</tbody>`;
    const a = dome.rim_radius_nm, xs = Array.from({ length: 121 }, (_, i) => -a * 1.5 + 3 * a * i / 120);
    const cap = xs.map(x => (Math.abs(x) <= a ? s.c - Math.sqrt(s.R ** 2 - x * x) : 0));
    const [rin, rout] = dome.leaflet_radii_nm, leaf = r => xs.map(x => (Math.abs(x) <= a * r / s.R ? s.c - Math.sqrt(Math.max(r * r - x * x, 0)) : NaN));
    plot($('#capplot', host), { series: [
      { x: xs, y: cap, color: '#38e8ff', label: 'mid-plane', width: 2.5 },
      { x: xs, y: leaf(rin), color: '#b18cff', width: 1, label: 'leaflets (±thickness/2)' }, { x: xs, y: leaf(rout), color: '#b18cff', width: 1 },
    ], xlabel: 'in-plane distance (nm)', ylabel: 'height (nm)', hlines: [{ y: 0 }], equal: true });
    flattening();
  }

  // --- flattening ---
  let gamma = 1.0;
  slider($('#flctl', host), { id: 'gam', label: 'Membrane tension (mN/m)', min: 0, max: 10, step: 0.1, value: gamma, fmt: v => v.toFixed(1) }, v => { gamma = v; flattening(); });
  $('#flctl', host).insertAdjacentHTML('beforeend', '<p class="small mute">The paper uses one tenth of the lytic tension for its 42 k_BT estimate; the tension here is yours to move.</p><p id="flout" class="small"></p>');
  function flattening() {
    if (!dome) return;
    const ser = flatteningSeries(dome), t = mnmToKtPerNm2(gamma), th = ser.map(p => p.polar_angle_deg);
    const bend = ser.map(p => p.delta_bending_kT), work = ser.map(p => -t * p.delta_projected_nm2);
    plot($('#flplot', host), { series: [
      { x: th, y: bend, color: '#b18cff', label: 'ΔE bend (k_BT)' },
      { x: th, y: work, color: '#38e8ff', label: '−γ·ΔA_proj (k_BT)' },
      { x: th, y: bend.map((b, i) => b + work[i]), color: '#ffb547', label: 'sum (excluding ΔG_prot)' },
    ], xlabel: 'polar angle of the cap (degrees; closed at the right, flat at the left)', ylabel: 'k_BT relative to closed', hlines: [{ y: 0 }] });
    const last = ser.at(-1);
    $('#flout', host).innerHTML = `Fully flattened: projected area +${last.delta_projected_nm2.toFixed(0)} nm², bending energy ${last.delta_bending_kT.toFixed(0)} k_BT,
      tension work ${(-t * last.delta_projected_nm2).toFixed(1)} k_BT at ${gamma.toFixed(1)} mN/m. The protein's own term ΔG_prot is not known and is not drawn.`;
  }

  // --- two-state gating ---
  const g = { dA: P['dome.delta_area'].value, dG: P['dome.delta_g0'].value };
  const gc = $('#gtctl', host);
  slider(gc, { id: 'dA', label: 'Area change on opening ΔA (nm²)', min: P['dome.delta_area'].minimum, max: 40, step: 0.5, value: g.dA }, v => { g.dA = v; gating(); });
  slider(gc, { id: 'dG', label: 'Closed-state bias ΔG₀ (k_BT)', min: P['dome.delta_g0'].minimum, max: P['dome.delta_g0'].maximum, step: 0.1, value: g.dG, fmt: v => v.toFixed(1) }, v => { g.dG = v; gating(); });
  gc.insertAdjacentHTML('beforeend', `<p>${param(P['dome.delta_area'])}<br>${param(P['dome.delta_g0'])}</p>`);
  function gating() {
    const T = Array.from({ length: 241 }, (_, i) => i * 0.05), t50 = halfActivationMNm(g.dA, g.dG);
    const def = { x: T, y: T.map(x => openProbability(x, P['dome.delta_area'].value, P['dome.delta_g0'].value)), color: '#5b6788', label: 'registry defaults', width: 1.5 };
    plot($('#gtplot', host), { series: [def, { x: T, y: T.map(x => openProbability(x, g.dA, g.dG)), color: '#38e8ff', label: 'these values' }],
      xlabel: 'membrane tension (mN/m)', ylabel: 'P open', ylim: [0, 1], vlines: Number.isFinite(t50) && t50 <= 12 ? [{ x: t50, color: '#ffb547' }] : [] });
    $('#gtout', host).textContent = `T50 = ${Number.isFinite(t50) ? t50.toFixed(2) : '∞'} mN/m · slope at T50 = ${(g.dA / 4 / KT_PER_NM2_IN_MNM).toFixed(3)} per mN/m (DomeModel.sensitivity)`;
  }
  idealised(); gating();
}
