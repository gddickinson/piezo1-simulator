// The Learn page's HTML, built from /api/tutorials and nothing else.
// Kept apart from learn.js so node can render it without a browser:
// learn.test.mjs checks the output against the same payload the site serves.
import { esc } from './core.js';

// The page: what this site can show, the tutorial picker, and the worksheets.
export function learnHtml(d) {
  const steps = d.tutorials.reduce((n, t) => n + t.steps.length, 0);
  const measured = d.tutorials.reduce((n, t) => n + t.steps.filter(s => s.measures).length, 0);
  return `
  <p class="kicker">Learn \u00b7 piezo1.tutorials \u00b7 piezo1.investigations</p>
  <h1>${d.tutorials.length} tutorials and ${d.investigations.length} worksheets, read here and measured there</h1>
  <p class="lead">${steps} steps of teaching text from the desktop application, unchanged. ${measured} of them end on a
  number it measures on the entry it has loaded; this site has C-alpha traces of ${d.shipped.map(esc).join(', ')} and no
  measurement engine, so those sentences are marked below rather than filled in.</p>
  <h2>Pick a tutorial</h2>
  <nav class="groups" id="picker">${d.tutorials.map((t, i) =>
    `<a href="#" data-t="${i}">${esc(t.title)}</a>`).join('')}</nav>
  <div id="tutorial"></div>
  <h2 id="sheets">Worksheets to print</h2>
  <p>A worksheet is a question, the steps that answer it, and a blank for your own answer. It is meant to be filled in
  against the desktop application, which measures each line; here it prints as it stands.</p>
  ${d.investigations.map(sheetHtml).join('')}`;
}

// One tutorial, step by step, each step saying what this site cannot finish.
export function tutorialHtml(t, shipped) {
  return `
      <h3>${esc(t.title)}</h3><p>${esc(t.summary)}</p>
      ${t.steps.map((s, n) => `<div class="card">
        <h4>${n + 1}. ${esc(s.title)}</h4>
        ${s.body}
        ${s.try_this ? `<p><b>Try this.</b> ${esc(s.try_this)}</p>` : ''}
        <p class="small mute">${entryLine(s, shipped)}</p>
      </div>`).join('')}`;
}

// One worksheet, printable as it stands: the answer column is blank on purpose.
export function sheetHtml(inv) {
  return `
    <h3>${esc(inv.question)}</h3>
    <p>${esc(inv.aim)} Worked on ${inv.entries.map(esc).join(', ')}.</p>
    <div class="scroll"><table><thead><tr><th>Step</th><th>Do this</th><th>Record</th><th>Where</th><th>Your answer</th></tr></thead>
    <tbody>${inv.rows.map(r => `<tr><td class="mono">${r.step}</td><td>${esc(r['do this'])}</td>
      <td>${esc(r.record)}</td><td class="small mono">${esc(r.control)}</td><td class="mute">__________</td></tr>`).join('')}
    </tbody></table></div>
    <p class="small mute">${esc(inv.closing)}</p>`;
}

// What this site can and cannot do for one step, said in the step's own box.
export function entryLine(s, shipped) {
  const bits = [];
  if (s.structure) {
    bits.push(shipped.includes(s.structure)
      ? `Entry ${esc(s.structure)}, whose C-alpha trace this site ships \u2014 open it on the Structure page.`
      : `Entry ${esc(s.structure)}, which this site does not ship; the desktop application downloads it.`);
  }
  if (s.measures) {
    bits.push(s.runs
      ? `This step ends on a ${esc(s.runs)} measurement, run in the desktop application.`
      : 'This step ends on a number the desktop application measures as the step runs.');
  }
  return bits.join(' ');
}
