// node learn.test.mjs: the Learn page rendered without a browser, against the
// same /api/tutorials payload the site serves (built by scripts/build_static.py
// into site/api/tutorials.json, or written here by the Python test).
//
// What it guards: that the page renders every tutorial and worksheet, that no
// answer column arrives filled in, and that a step whose number the desktop
// application measures says so on this page instead of going quiet.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { learnHtml, tutorialHtml, entryLine, sheetHtml } from './learn_view.js';
import { esc } from './core.js';
import { equal, ok, done } from './test_util.mjs';

// No committed fixture: the payload is written by the Python test (or by a
// site build) so this page is always checked against the tutorials as they
// are now, not as they were when a fixture was last refreshed.
const here = p => fileURLToPath(new URL(p, import.meta.url));
const path = process.env.PIEZO1_TUTORIALS_JSON
  || here('../../../site/api/tutorials.json');
if (!fs.existsSync(path)) {
  console.log(`SKIP: ${path} missing; run it through pytest tests/test_web.py, `
    + 'or set PIEZO1_TUTORIALS_JSON to a built site\'s api/tutorials.json');
  process.exit(0);
}
const d = JSON.parse(fs.readFileSync(path, 'utf8'));

const page = learnHtml(d);
equal('tutorials in the picker', (page.match(/data-t="/g) || []).length, d.tutorials.length);
// Titles are escaped on the page, so the expectation is escaped too.
for (const t of d.tutorials) ok(`picker names ${t.key}`, page.includes(esc(t.title)));
for (const inv of d.investigations) {
  ok(`worksheet ${inv.key} is on the page`, page.includes(esc(inv.question)));
  for (const row of inv.rows) ok(`${inv.key} row ${row.step}`, page.includes(esc(row.record)));
}
equal('blanks, one per worksheet row', (page.match(/__________/g) || []).length,
  d.investigations.reduce((n, i) => n + i.rows.length, 0));
ok('no unrendered marker reaches the page', !page.includes('[['));

// Every tutorial renders, and every step that the desktop application measures
// says so rather than ending on nothing.
let measured = 0, unshipped = 0;
for (const t of d.tutorials) {
  const html = tutorialHtml(t, d.shipped);
  for (const s of t.steps) {
    ok(`${t.key}/${s.key} has its title`, html.includes(esc(s.title)));
    const line = entryLine(s, d.shipped);
    if (s.measures) {
      measured++;
      ok(`${t.key}/${s.key} says where its number comes from`,
        line.includes('desktop application'));
    }
    if (s.structure && !d.shipped.includes(s.structure)) {
      unshipped++;
      ok(`${t.key}/${s.key} says this site lacks ${s.structure}`,
        line.includes('does not ship'));
    }
  }
}
ok('some steps are measured ones', measured > 20);
ok('some steps need an entry this site does not ship', unshipped > 0);

// A worksheet printed here carries no answer, ours or the reader's.
for (const inv of d.investigations) {
  const html = sheetHtml(inv);
  ok(`${inv.key} prints no answer of its own`, !/<td>[0-9]+\.[0-9]+ (nm|A)/.test(html));
}

done('learn page');
