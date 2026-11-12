// Variant map: the 68 curated and 232 ClinVar variants, placed on human 8YEZ wherever 8YEZ resolves the residue in
// all three protomers, with each record's classification, evidence and source exactly as committed.
import { route, app, api, esc, $, $$ } from './core.js';
import { createViewer, webglAvailable } from './gl_viewer.js';
import { loadStructure, positions, bonds, onLeaveAll } from './model.js';

const CLS = { GoF: ['gof', [1, 0.42, 0.55]], LoF: ['lof', [0.37, 0.66, 1]], VUS: ['vus', [0.8, 0.8, 0.8]],
  engineered: ['eng', [1, 0.71, 0.28]], 'blood-group': ['bg', [0.48, 0.89, 0.56]] };
const badge = c => `<span class="badge ${(CLS[c] || ['vus'])[0]}">${esc(c)}</span>`;

route('variants', async (args, query) => {
  const [V, d] = await Promise.all([api('/variants'), loadStructure('8YEZ')]);
  const rows = [
    ...V.curated.map(v => ({ set: 'curated', id: v.id, label: v.hgvs_protein, residue: v.residue, cls: v.classification, on: v.on_8yez,
      domain: v.domain, rec: v })),
    ...V.clinvar.map(v => ({ set: 'clinvar', id: v.accession, label: v.label, residue: v.residue, cls: v.classification, on: v.on_8yez,
      domain: '', rec: v })),
  ];
  const counts = s => rows.filter(r => r.set === s), onCount = s => counts(s).filter(r => r.on).length;
  app().innerHTML = `
  <p class="kicker">Variants · provenance as committed</p>
  <h1>Where the variants sit</h1>
  <p class="lead">${counts('curated').length} curated variants, each with its wild-type residue verified against UniProt Q92508, and
  ${counts('clinvar').length} ClinVar pathogenic and likely-pathogenic variants. Human numbering throughout. A variant is drawn on 8YEZ
  only where 8YEZ resolves that residue in all three protomers (${onCount('curated')} curated, ${onCount('clinvar')} ClinVar); the
  rest are listed and say so, rather than being placed somewhere approximate.</p>
  <div class="warnbox"><b>What a position on this map is not.</b> ${V.caveats.slice(0, 2).map(esc).join(' ')}
    <a href="#/record">The full record</a>.</div>
  <div class="row">
    <div><label>Set</label><div class="seg" id="set"><button data-s="curated" class="on">Curated</button><button data-s="clinvar">ClinVar</button><button data-s="both">Both</button></div></div>
    <div><label for="cls">Classification</label><select id="cls"><option value="">all</option>${Object.keys(CLS).map(c => `<option>${c}</option>`).join('')}</select></div>
    <div><label for="q">Search</label><input id="q" placeholder="R2456H, xerocytosis, THU..."></div>
  </div>
  <div class="viewer" id="vwrap"><canvas id="gl" aria-label="Human PIEZO1 8YEZ with variant positions highlighted; click a highlighted bead to select it"></canvas><div class="hud" id="hud"></div></div>
  <div class="legend">${Object.entries(CLS).map(([k, [, rgb]]) => `<span><i style="background:rgb(${rgb.map(x => Math.round(x * 255))})"></i>${k}</span>`).join('')}<span><i style="background:#3a4058"></i>not a variant position</span></div>
  <div class="two">
    <div class="tbl-wrap"><table><thead><tr><th>Variant</th><th>Class</th><th>On 8YEZ</th><th>Domain / condition</th></tr></thead><tbody id="tab"></tbody></table></div>
    <div class="panel" id="det"><h3>Selected variant</h3><p class="mute small">Choose a row or click a highlighted bead.</p></div>
  </div>
  <p class="small mute">${esc(V.curated_note)}<br>${esc(V.clinvar_note)} Source: ${esc(V.clinvar_source)}.</p>`;

  let set = 'curated', sel = query.v || null;
  const n = d.residues.length, idx = new Map(d.residues.map((r, i) => [r, i]));
  const base = positions(d);
  let viewer = null;
  if (webglAvailable()) {
    viewer = createViewer($('#gl'), { onPick: i => { const r = d.residues[i % n], hit = visible().find(x => x.residue === r && x.on); if (hit) select(hit.id); } });
    onLeaveAll(() => viewer.dispose());
    viewer.setModel({ positions: base, colors: new Float32Array(base.length), sizes: new Float32Array(base.length / 3), bonds: bonds(d) });
  } else $('#vwrap').innerHTML = '<p class="err" style="padding:20px">WebGL is not available; the table and records below still work.</p>';
  if (sel && rows.find(r => r.id === sel && r.set === 'clinvar')) set = 'clinvar';
  $$('#set button').forEach(b => b.classList.toggle('on', b.dataset.s === set));

  function visible() {
    const c = $('#cls').value, q = $('#q').value.trim().toLowerCase();
    return rows.filter(r => (set === 'both' || r.set === set) && (!c || r.cls === c)
      && (!q || JSON.stringify(r.rec).toLowerCase().includes(q) || r.label.toLowerCase().includes(q)));
  }
  function paint() {
    const vis = visible();
    $('#tab').innerHTML = vis.map(r => `<tr class="click${r.id === sel ? ' sel' : ''}" data-id="${esc(r.id)}" tabindex="0">
      <td class="mono">${esc(r.label)}${r.set === 'clinvar' ? ' <span class="mute small">ClinVar</span>' : ''}</td><td>${badge(r.cls)}</td>
      <td>${r.on ? '<span class="ok">yes</span>' : '<span class="mute">no</span>'}</td>
      <td class="small">${esc(r.domain || (r.rec.conditions || []).join('; '))}</td></tr>`).join('') || '<tr><td colspan="4" class="mute">No variant matches.</td></tr>';
    $$('#tab tr[data-id]').forEach(tr => { tr.onclick = () => select(tr.dataset.id); tr.onkeydown = e => { if (e.key === 'Enter') select(tr.dataset.id); }; });
    if (!viewer) return;
    const col = new Float32Array(base.length), sz = new Float32Array(base.length / 3).fill(3.2);
    for (let i = 0; i < col.length; i += 3) col.set([0.23, 0.25, 0.34], i);
    const selRes = rows.find(r => r.id === sel)?.residue;
    for (const r of vis) {
      if (!r.on) continue;
      const k = idx.get(r.residue);
      for (let p = 0; p < 3; p++) { col.set((CLS[r.cls] || CLS.VUS)[1], 3 * (p * n + k)); sz[p * n + k] = r.residue === selRes ? 16 : 9; }
    }
    viewer.setColors(col); viewer.setSizes(sz);
    $('#hud').innerHTML = `<b>${vis.filter(r => r.on).length}</b> of ${vis.length} shown variants resolved on 8YEZ`;
  }
  function select(id) {
    sel = id;
    const r = rows.find(x => x.id === id);
    if (!r) return;
    $('#det').innerHTML = r.set === 'curated' ? curatedCard(r.rec) : clinvarCard(r.rec);
    paint();
  }
  $$('#set button').forEach(b => { b.onclick = () => { $$('#set button').forEach(x => x.classList.toggle('on', x === b)); set = b.dataset.s; paint(); }; });
  $('#cls').onchange = paint; $('#q').oninput = paint;
  if (sel) select(sel); else paint();
});

function curatedCard(v) {
  const ref = v.reference;
  return `<h3>${esc(v.hgvs_protein)} · ${esc(v.id)}</h3><dl class="kv">
    <dt>Residue</dt><dd class="num">${esc(v.wt_aa)}${v.residue}${esc(v.mut_aa)} <span class="mute small">human; mouse ${esc(v.mouse_aa)}${v.mouse_residue}</span></dd>
    <dt>Classification</dt><dd>${badge(v.classification)} <span class="small mute">confidence: ${esc(v.confidence)}</span></dd>
    <dt>Domain</dt><dd>${esc(v.domain)}</dd>
    <dt>Phenotype</dt><dd>${esc(v.phenotype)}</dd>
    <dt>Functional effect</dt><dd>${esc(v.functional_effect)}${v.effect_magnitude ? ` <span class="mute small">(${esc(v.effect_magnitude)})</span>` : ''}</dd>
    <dt>Wild type verified</dt><dd>${v.sequence_verified ? 'yes, against Q92508' : '<span class="err">no</span>'}${v.conserved ? '; conserved in mouse' : ''}</dd>
    <dt>Resolved in</dt><dd>${v.modelled_in.length ? esc(v.modelled_in.join(', ')) : '<span class="mute">no human structure resolves it in all three protomers</span>'}</dd>
    <dt>Source</dt><dd>${ref ? `${esc(ref.title)} <span class="mute small">${esc(ref.journal || '')} ${esc(ref.year || '')}</span> ` : ''}${v.pmid ? `<a href="https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(v.pmid)}/" target="_blank" rel="noopener">PMID ${esc(v.pmid)}</a> ` : ''}${v.source_url ? `<a href="${esc(v.source_url)}" target="_blank" rel="noopener">record</a>` : ''}</dd></dl>`;
}
function clinvarCard(v) {
  const ref = v.mechanism_reference;
  return `<h3>${esc(v.label)} · ${esc(v.accession)}</h3><dl class="kv">
    <dt>Residue</dt><dd class="num">${esc(v.wt_aa)}${v.residue} → ${esc(v.mut_aa)} <span class="mute small">human, ${esc(v.kind)}</span></dd>
    <dt>Direction</dt><dd>${badge(v.classification)} <b>inferred</b> from the disease mechanism${v.ambiguous_direction ? ' <span class="err">(ambiguous: reported under both diseases)</span>' : ''}</dd>
    <dt>Inference source</dt><dd>${ref ? esc(ref.title) + ` <span class="mute small">${esc(ref.year || '')}</span>` : esc(v.mechanism_citation || '')}</dd>
    <dt>ClinVar</dt><dd>${esc(v.significance)}; ${esc(v.review_status)}</dd>
    <dt>Conditions</dt><dd>${esc((v.conditions || []).join('; '))}</dd>
    <dt>Record</dt><dd><a href="https://www.ncbi.nlm.nih.gov/clinvar/variation/${encodeURIComponent(v.accession.replace(/^VCV0*/, ''))}/" target="_blank" rel="noopener">${esc(v.accession)}</a></dd></dl>`;
}
