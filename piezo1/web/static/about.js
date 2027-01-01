// About: what this site is, what it leaves out, how to run the desktop and web apps, and credits from the README.
import { route, app, api, esc } from './core.js';

route('about', async () => {
  const st = await api('/structures');
  const cite = st.shipped.map(s => `<li><b>${esc(s.id)}</b>: ${esc(s.title || '')}${s.journal ? `, ${esc(s.journal)}` : ''} ${esc(s.year || '')}${s.doi ? ` (doi:${esc(s.doi)})` : ''}. ${esc(s.protein)}, ${esc(s.numbering)} numbering, ${s.resolution} Å.</li>`).join('');
  app().innerHTML = `
  <p class="kicker">About</p>
  <h1>PIEZO1 Dynamic Structural Simulator</h1>
  <p class="lead">An interactive 3-D model of the PIEZO1 mechanosensitive ion channel, driven by physics rather than animation:
  a teaching instrument and a research one. The full application is a PyQt6 + OpenGL desktop program; this site is a
  read-only window onto part of it.</p>
  <h2>What runs where</h2>
  <div class="scroll"><table><thead><tr><th>Page</th><th>In your browser</th><th>Precomputed in Python</th></tr></thead><tbody>
    <tr><td>Structure</td><td>WebGL drawing, picking, colouring</td><td>C-alpha traces in the canonical frame, domain per residue (piezo1.web.export, built at deploy)</td></tr>
    <tr><td>Dome</td><td>Sphere fit, radial profile, dome areas; idealised dome; two-state gating (node-tested against the Python)</td><td>Transmembrane surface points</td></tr>
    <tr><td>Modes</td><td>Reduced elastic network: Hessian, eigensolve, A/E labels, overlaps (node-tested against physics.anm)</td><td>Full ${st.modes.n_sites}-site 7WLT modes and the 7WLU superposition</td></tr>
    <tr><td>Variants</td><td>Filtering and mapping onto 8YEZ</td><td>Curated and ClinVar records as committed in resources/</td></tr>
    <tr><td>Record</td><td>Tables</td><td>The claims registry, with closed-form claims recomputed at build time</td></tr>
    <tr><td>Learn</td><td>Reading the tutorials and printing the worksheets</td><td>The tutorials' prose and the worksheets' steps; the number each tutorial step ends on is measured by the desktop application and is marked, not filled in, here</td></tr>
  </tbody></table></div>
  <h2>What is left out</h2>
  <p>Most of the desktop application: the pore radius profile and wetting model, ion permeation and the flux animation, the
  HaloTag fusion model, pockets, contacts, allostery, the full-length AlphaFold graft, the PIEZO family comparisons, the
  imported census, the Guo 2017 and Liu 2025 panel registries, and the morph module. Those need the full set of downloaded
  structures (and in places an MD-derived grid) and would need a server to compute; the desktop app does them.</p>
  <h2>Run it</h2>
  <h3>Desktop application</h3>
<pre>bash scripts/create_env.sh          # the piezo1 conda environment
conda activate piezo1
python -m piezo1.io.fetch           # downloads ~90 MB of structures and sequences
python -m piezo1                    # or: make gui</pre>
  <h3>This web interface, locally</h3>
<pre>pip install -r requirements-web.txt
python run_web.py                   # http://127.0.0.1:8116</pre>
  <p class="small">The coordinates and modes are not stored in the repository: the first <code>python run_web.py</code> (and every
  site build) downloads the three entries from the RCSB, exports them and checks them against the recorded claims. Rebuild with
  <code>python -m piezo1.web.structure_cache --force</code>; the JS-vs-Python fixture: <code>python scripts/make_web_fixture.py</code>.</p>
  <h2>Structures and credits</h2>
  <p>Coordinates are derived from wwPDB entries, which are public domain (CC0). Only C-alpha atoms are shipped, in the project's
  canonical frame:</p><ul>${cite}</ul>
  <p>The science rests on the literature collected in <code>docs/REFERENCES.md</code>; the dome model on Guo &amp; MacKinnon
  (eLife 2017) and Haselwandter &amp; MacKinnon (eLife 2018); the two-state parameters on Cox et al. 2016; variants on the
  papers and ClinVar records each one names. Not a clinical tool: nothing here is validated for diagnosis. Code: MIT licence.</p>`;
});
