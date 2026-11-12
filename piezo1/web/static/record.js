// The record: every documented number with its tolerance (analysis.claims.CLAIMS; the closed-form ones recomputed
// by the server when the site was built), the five pre-registered tests of the central claim, and the parameter
// registry with its citations.
import { route, app, api, esc, $ } from './core.js';
import { plot } from './plot.js';

route('record', async () => {
  const [cl, params] = await Promise.all([api('/claims'), api('/parameters')]);
  const live = cl.claims.filter(c => c.value !== null);
  app().innerHTML = `
  <p class="kicker">The record · analysis.claims · analysis.prediction_record</p>
  <h1>What it established, and what it could not</h1>
  <p class="lead">Every headline number in the project's documents is registered with a tolerance, the document it appears in
  and a function that recomputes it; <code>make verify</code> fails if prose and code drift apart. ${live.length} of the
  ${cl.claims.length} are closed-form and were recomputed when this page was built; the rest need downloaded structures, an
  MD-derived grid or a recorded validation run, and show their recorded value.</p>
  <h2>Five pre-registered tests, five nulls</h2>
  <p>The project set out to predict gain- versus loss-of-function from structure. Each test below was committed before its
  comparison ran. Zero means the predictor does not separate the two groups at all; in every round the interval
  around the estimate crosses zero (docs/CONCLUSION.md).</p>
  <canvas class="plot" id="forest" style="height:220px" aria-label="Cliff's delta for each pre-registered test"></canvas>
  <div class="scroll"><table><thead><tr><th>Round</th><th>Predictor</th><th>GoF / LoF</th><th>Cliff's δ</th><th>p</th><th>Conclusion</th><th>Document</th></tr></thead>
  <tbody>${cl.preregistered.map(e => `<tr><td class="mono">${e.round}</td><td>${esc(e.predictor)}</td><td class="mono">${e.n_gof} / ${e.n_lof}</td>
    <td class="mono">${e.cliffs_delta >= 0 ? '+' : ''}${e.cliffs_delta.toFixed(3)}</td><td class="mono">${e.p_value == null ? '—' : e.p_value.toFixed(3)}</td>
    <td class="small">${esc(e.conclusion)}</td><td class="small mono">${esc(e.document)}</td></tr>`).join('')}</tbody></table></div>
  <p class="small mute">Only point estimates are recorded in <code>prediction_record.py</code>; the intervals are in each round's document.</p>
  <h2>Documented numbers</h2>
  <div class="tbl-wrap"><table><thead><tr><th>Claim</th><th>Recorded</th><th>Now</th><th>Published</th><th>Document</th></tr></thead>
  <tbody>${cl.claims.map(c => `<tr><td><span class="mono small">${esc(c.key)}</span><br>${esc(c.description)}</td>
    <td class="mono">${c.expected} ± ${c.tolerance} ${esc(c.unit)}${c.frozen ? ' <span class="tag b">frozen</span>' : ''}</td>
    <td class="mono">${c.value !== null ? `<span class="${c.within ? 'ok' : 'err'}">${fmt(c.value)}</span>` : `<span class="mute small">${esc(reason(c))}</span>`}</td>
    <td class="small">${esc(c.published || '')}</td><td class="small mono">${esc(c.document)}</td></tr>`).join('')}</tbody></table></div>
  <h2>The parameter registry</h2>
  <p>Every number a calculation uses, with its unit, bounds, kind and source. A citation key that is not a paper
  (<code>method_choice</code>, <code>measured_here</code>, <code>derived</code>, <code>convention</code>, <code>unverified</code>) obliges a stated reason.</p>
  <label for="pq">Filter</label><input id="pq" placeholder="dome, anm, kappa, method_choice...">
  <div class="tbl-wrap" style="margin-top:8px"><table><thead><tr><th>Key</th><th>Value</th><th>Kind</th><th>Source</th></tr></thead><tbody id="ptab"></tbody></table></div>`;

  const rec = cl.preregistered;
  plot($('#forest'), { series: [{ x: rec.map(e => e.cliffs_delta), y: rec.map((e, i) => rec.length - i), color: '#ffb547', points: true, r: 5, label: "Cliff's δ (point estimate)" }],
    xlabel: "Cliff's δ (GoF vs LoF)", ylabel: 'test (top = Round 7)', xlim: [-0.6, 0.6], ylim: [0, rec.length + 1], vlines: [{ x: 0 }] });
  const ptab = () => {
    const q = $('#pq').value.trim().toLowerCase();
    $('#ptab').innerHTML = params.filter(p => !q || JSON.stringify(p).toLowerCase().includes(q)).map(p => `<tr>
      <td><span class="mono small">${esc(p.key)}</span><br><span class="small">${esc(p.name || '')}</span></td>
      <td class="mono">${esc(p.value)} ${esc(p.unit || '')}<br><span class="mute small">[${esc(p.minimum)}, ${esc(p.maximum)}]</span></td>
      <td class="small">${esc(p.kind)}</td>
      <td class="small"><span class="mono">${esc(p.citation)}</span>${p.reference ? `: ${esc(p.reference.title)} (${esc(p.reference.year)})` : ''}<br><span class="mute">${esc(p.source_note || '')}</span></td></tr>`).join('');
  };
  $('#pq').oninput = ptab; ptab();
});

const fmt = v => (Math.abs(v) >= 100 ? v.toFixed(2) : Math.abs(v) >= 1 ? v.toFixed(3) : v.toPrecision(4));
function reason(c) {
  if (c.frozen) return 'frozen validation record';
  if (c.error) return c.error;
  return c.cost === 'fast' ? 'not recomputed' : `needs downloads (${c.cost})`;
}
