// Structure page: the shipped C-alpha trimers in WebGL, coloured by curated domain, protomer or sequence position,
// with click-to-identify and the full catalogue of entries the desktop application can load.
import { route, app, api, esc, $, $$ } from './core.js';
import { createViewer, webglAvailable } from './gl_viewer.js';
import { loadStructure, positions, bonds, colours, uniformSizes, domainLegend, css, citeLine, PROTOMER_RGB, onLeaveAll } from './model.js';

const ENTRIES = ['8YEZ', '7WLT', '7WLU'];
const MODES = { domain: 'Domain', protomer: 'Protomer', sequence: 'N → C' };

route('structure', async (args, query) => {
  const id = ENTRIES.includes(query.id) ? query.id : '8YEZ';
  const [st, d, vars] = await Promise.all([api('/structures'), loadStructure(id), api('/variants')]);
  const meta = st.shipped.find(s => s.id === id);
  app().innerHTML = `
  <p class="kicker">Structure · coarse-grained, one bead per residue</p>
  <h1>${esc(id)}: ${esc(meta.title || '')}</h1>
  <p class="lead">${esc(meta.protein)} (${esc(meta.numbering)} numbering), ${esc(meta.state)}${meta.gating ? ', ' + esc(meta.gating) : ''},
    ${meta.resolution ? meta.resolution + ' Å' : ''}. ${meta.n_residues} residues resolved in all three protomers
    (${meta.first}–${meta.last}), drawn as their C-alpha atoms in the project's canonical frame: three-fold axis vertical,
    cytosol at the bottom.</p>
  <div class="row">
    <div><label>Entry</label><div class="seg" id="ent">${ENTRIES.map(e => `<button data-id="${e}" class="${e === id ? 'on' : ''}">${e}</button>`).join('')}</div></div>
    <div><label>Colour by</label><div class="seg" id="col">${Object.entries(MODES).map(([k, v]) => `<button data-m="${k}" class="${k === 'domain' ? 'on' : ''}">${v}</button>`).join('')}</div></div>
    <div><label>View</label><div class="seg" id="view"><button data-v="side">Side</button><button data-v="top">Top</button></div></div>
  </div>
  <p class="small"><label style="display:inline"><input type="checkbox" id="bonds" checked> backbone bonds</label> ·
    <label style="display:inline"><input type="checkbox" id="tm"> transmembrane surface points (what the dome is fitted to)</label></p>
  <div class="viewer" id="vwrap"><canvas id="gl" aria-label="3-D view of ${esc(id)}; drag or use arrow keys to rotate, wheel or +/- to zoom, click a bead to identify it"></canvas>
    <div class="hud">drag / arrows: rotate · wheel / +−: zoom · click: identify</div></div>
  <div class="legend" id="legend"></div>
  <div class="two">
    <div class="panel" id="pick"><h3>Selected residue</h3><p class="mute small">Click a bead.</p></div>
    <div class="panel"><h3>Provenance</h3><dl class="kv">
      <dt>Coordinates</dt><dd>${esc(meta.source)}</dd>
      <dt>Entry</dt><dd>${esc(citeLine(meta))}${meta.emdb ? ' · ' + esc(meta.emdb.join(', ')) : ''}</dd>
      <dt>Frame</dt><dd>${esc(meta.frame)}</dd>
      <dt>Domains</dt><dd>piezo1/resources/domains.json (${esc(meta.numbering)} ranges); sub-elements not shown</dd>
      <dt>Note</dt><dd>${esc(meta.note || '')}</dd></dl></div>
  </div>
  <h2>The catalogue</h2>
  <p>The desktop application can load all ${st.catalogue.length} entries below (downloaded on demand by
    <code>python -m piezo1.io.fetch</code>; the downloads are never committed). This site ships three of them as
    C-alpha traces. States and numbering are as recorded in <code>resources/structures.json</code>.</p>
  <div class="tbl-wrap"><table><thead><tr><th>Entry</th><th>Protein</th><th>Numbering</th><th>State</th><th>Res. (Å)</th><th>Year</th><th>Title</th></tr></thead>
  <tbody>${st.catalogue.map(e => `<tr${ENTRIES.includes(e.pdb) ? ' class="sel"' : ''}><td class="mono">${ENTRIES.includes(e.pdb) ? `<a href="#/structure?id=${e.pdb}">${esc(e.pdb)}</a>` : esc(e.pdb)}</td>
    <td>${esc(e.protein)}</td><td>${esc(e.numbering)}</td><td>${esc(e.state)}${e.gating ? ' / ' + esc(e.gating) : ''}</td>
    <td>${e.resolution ?? '—'}</td><td>${e.year ?? ''}</td><td class="small">${esc(e.title || e.note || '')}</td></tr>`).join('')}</tbody></table></div>`;

  $$('#ent button').forEach(b => { b.onclick = () => { location.hash = `#/structure?id=${b.dataset.id}`; }; });
  if (!webglAvailable()) { $('#vwrap').innerHTML = '<p class="err" style="padding:20px">WebGL is not available in this browser, so the 3-D view cannot be drawn.</p>'; return; }

  const n = d.residues.length, P = d.xyz.length, base = positions(d), tm = d.tm_points;
  const variantsAt = indexVariants(vars, d.numbering);
  let mode = 'domain', showTM = false;
  const viewer = createViewer($('#gl'), { onPick: i => showPick(i) });
  onLeaveAll(() => viewer.dispose());

  function build() {
    const extra = showTM ? tm.length : 0, pos = new Float32Array(base.length + 3 * extra);
    pos.set(base);
    tm.slice(0, extra).forEach((t, k) => pos.set(t.xyz, base.length + 3 * k));
    const col = new Float32Array(pos.length), sz = uniformSizes(pos.length / 3);
    col.set(colours(d, mode));
    if (showTM) for (let i = 0; i < 3 * n * P; i++) col[i] *= 0.45;
    for (let k = 0; k < extra; k++) { col.set([1, 0.95, 0.35], base.length + 3 * k); sz[n * P + k] = 11; }
    return { positions: pos, colors: col, sizes: sz, bonds: bonds(d) };
  }
  function legend() {
    const L = mode === 'domain' ? domainLegend(d).map(x => `<span title="${esc(x.source)}"><i style="background:${css(x.rgb)}"></i>${esc(x.name)} <span class="mute">${x.range}</span></span>`)
      : mode === 'protomer' ? d.chains.map((c, p) => `<span><i style="background:${css(PROTOMER_RGB[p])}"></i>chain ${esc(c)}</span>`)
      : [`<span><i style="background:rgb(0,0,255)"></i>N-terminal (${d.residues[0]})</span><span><i style="background:rgb(255,0,0)"></i>C-terminal (${d.residues.at(-1)})</span>`];
    if (showTM) L.push(`<span><i style="background:rgb(255,242,90)"></i>TM surface point (one per helix per protomer, ${tm.length})</span>`);
    $('#legend').innerHTML = L.join('');
  }
  function refresh() { viewer.setModel(build()); legend(); }
  function showPick(i) {
    if (i >= n * P) {
      const t = tm[i - n * P];
      $('#pick').innerHTML = `<h3>Transmembrane surface point</h3><p>Helix TM${t.helix}, chain ${esc(t.chain)}: the mean C-alpha position of
        the middle third of the helix, which is how <code>structure.geometry.tm_surface_points</code> defines the mid-membrane surface.</p>`;
      return;
    }
    const p = Math.floor(i / n), k = i % n, res = d.residues[k], dom = d.domain_index[k] >= 0 ? d.domains[d.domain_index[k]] : null;
    const vs = variantsAt.get(res) || [];
    $('#pick').innerHTML = `<h3>Selected residue</h3><dl class="kv">
      <dt>Residue</dt><dd class="num">${esc(d.sequence[k])}${res} <span class="mute small">(${esc(d.numbering)} numbering)</span></dd>
      <dt>Chain</dt><dd>${esc(d.chains[p])} (protomer ${p + 1} of 3)</dd>
      <dt>Domain</dt><dd>${dom ? `${esc(dom.name)} <span class="mute small">${dom.start}–${dom.end}; ${esc(dom.source)}</span>` : '<span class="mute">none assigned</span>'}</dd>
      <dt>Variants</dt><dd>${vs.length ? vs.map(v => `<a href="#/variants?v=${encodeURIComponent(v.id)}">${esc(v.label)}</a> <span class="mute small">${esc(v.cls)}</span>`).join(', ') : '<span class="mute">none curated here</span>'}</dd></dl>`;
  }
  $$('#col button').forEach(b => { b.onclick = () => { $$('#col button').forEach(x => x.classList.toggle('on', x === b)); mode = b.dataset.m; refresh(); }; });
  $$('#view button').forEach(b => { b.onclick = () => viewer.setView(b.dataset.v); });
  $('#bonds').onchange = e => viewer.setBonds(e.target.checked);
  $('#tm').onchange = e => { showTM = e.target.checked; refresh(); };
  refresh();
});

// Curated variants by residue in this entry's numbering. Variant identities are human numbers; a mouse entry uses
// each variant's recorded mouse_residue (from the human-mouse alignment), never an offset. ClinVar records carry no
// mouse position, so they are only placed on the human entry.
function indexVariants(vars, numbering) {
  const m = new Map(), add = (r, v) => { if (r == null) return; if (!m.has(r)) m.set(r, []); m.get(r).push(v); };
  for (const v of vars.curated) add(numbering === 'human' ? v.residue : v.mouse_residue, { id: v.id, label: v.hgvs_protein, cls: v.classification });
  if (numbering === 'human') for (const v of vars.clinvar) add(v.residue, { id: v.accession, label: v.label, cls: `${v.classification} (ClinVar, inferred)` });
  return m;
}
