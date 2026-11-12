// Home: hero, real counts from the committed resources, the headline record, and cards to each page.
import { route, app, api, esc, onLeave } from './core.js';

route('home', async () => {
  const [info, cl] = await Promise.all([api('/info'), api('/claims')]);
  const c = info.counts, byKey = Object.fromEntries(cl.claims.map(x => [x.key, x]));
  const num = (k, d = 2) => (byKey[k] ? `${(+byKey[k].expected).toFixed(d)} ${esc(byKey[k].unit)}` : 'n/a');
  const nulls = cl.preregistered;
  app().innerHTML = `
  <section class="hero">
    <p class="kicker">Mechanosensitive ion channel · physics, not animation</p>
    <h1 class="glow">PIEZO1, measured from its own coordinates</h1>
    <p class="lead">PIEZO1 turns membrane tension into an ionic current. Its three curved blades bend the membrane into a dome;
    tension flattens it and the pore opens. This site puts the project's coarse-grained machinery in your browser: the
    trimer in 3-D, the dome measured from deposited coordinates, the elastic-network modes and how much of the real
    gating motion one of them captures, and every curated variant with where it came from.</p>
    <a class="btn" href="#/structure">Open the structure</a><a class="btn alt" href="#/modes">Watch the gating mode</a>
  </section>
  <div class="tiles">
    <div class="tile"><b>${c.deposited}</b><span>deposited entries catalogued (+${c.predicted} AlphaFold)</span></div>
    <div class="tile"><b>${c.curated_variants}</b><span>curated variants, wild type verified</span></div>
    <div class="tile"><b>${c.clinvar_variants}</b><span>ClinVar P/LP variants (direction inferred)</span></div>
    <div class="tile"><b>${c.parameters}</b><span>registered parameters, each with a source</span></div>
    <div class="tile"><b>${c.claims}</b><span>documented numbers under a drift guard</span></div>
    <div class="tile"><b>${c.preregistered_tests}</b><span>pre-registered tests of the central claim</span></div>
  </div>
  <div class="callout">
    <b>Read this first.</b> The structural machinery reproduces published measurements: dome radius of curvature
    ${num('dome.radius_7wlt')} on 7WLT (published 10.2 nm), one symmetric mode capturing ${num('anm.gating_overlap', 3)}
    of the curved-to-flat transition. The variant-effect prediction the project was built for <b>does not work</b>:
    ${nulls.length} pre-registered tests, ${nulls.length} nulls (Cliff's δ ${nulls.map(n => (n.cliffs_delta >= 0 ? '+' : '') + n.cliffs_delta.toFixed(3)).join(', ')}).
    Nothing here is validated for diagnosis. <a href="#/record">The record</a>.
  </div>
  <h2>Explore</h2>
  <div class="grid wide">
    <a class="card" href="#/structure"><b>Structure</b><small>WebGL · 8YEZ, 7WLT, 7WLU</small>
      <span>The C-alpha trace of each trimer, coloured by curated domain, protomer or sequence; click a bead to identify it.</span></a>
    <a class="card" href="#/dome"><b>Membrane dome</b><small>live in JS · node-tested against Python</small>
      <span>Fit the dome to the transmembrane surface yourself, then Guo &amp; MacKinnon's idealised dome and the two-state gating curve.</span></a>
    <a class="card" href="#/modes"><b>Elastic-network modes</b><small>full model precomputed · reduced model live</small>
      <span>The lowest modes of 7WLT labelled A or E by symmetry, their overlap with the observed flattening, and a reduced network you can re-solve.</span></a>
    <a class="card" href="#/variants"><b>Variant map</b><small>${c.curated_variants} curated + ${c.clinvar_variants} ClinVar</small>
      <span>Every variant on human 8YEZ where it is resolved, with its classification, evidence level and source.</span></a>
    <a class="card" href="#/record"><b>The record</b><small>${c.claims} claims · ${c.parameters} parameters</small>
      <span>Each documented number with its tolerance (the closed-form ones recomputed now), the five nulls, and the parameter registry.</span></a>
    <a class="card" href="#/about"><b>About</b><small>how to run it · credits</small>
      <span>What this site is and is not, the desktop application, and where the structures come from.</span></a>
  </div>`;
  drawBackground();
});

// Subtle membrane ripple behind the page; off under prefers-reduced-motion.
function drawBackground() {
  const cv = document.getElementById('bg');
  if (!cv || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const g = cv.getContext('2d');
  let alive = true, t = 0;
  const tick = () => {
    if (!alive) return;
    cv.width = innerWidth; cv.height = innerHeight; g.clearRect(0, 0, cv.width, cv.height);
    g.strokeStyle = 'rgba(56,232,255,0.35)'; g.lineWidth = 1;
    for (let k = 0; k < 6; k++) {
      g.beginPath();
      for (let x = 0; x <= cv.width; x += 8) {
        const u = (x - cv.width / 2) / (cv.width / 2), dome = -90 * Math.exp(-u * u * 6) * (0.75 + 0.25 * Math.sin(t / 90));
        const y = cv.height * 0.62 + k * 9 + dome + 4 * Math.sin(x / 70 + t / 40 + k);
        x ? g.lineTo(x, y) : g.moveTo(x, y);
      }
      g.stroke();
    }
    t++; requestAnimationFrame(tick);
  };
  tick();
  onLeave(() => { alive = false; g.clearRect(0, 0, cv.width, cv.height); });
}
