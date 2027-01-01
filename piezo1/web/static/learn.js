// Learn: the desktop application's tutorials and worksheets, readable here.
// The prose is the same prose; what this site cannot do is finish a step's
// measured sentence, because it ships three C-alpha traces and no measurement
// engine. Every such step says so in its own box rather than being quietly
// shortened. The HTML itself is built in learn_view.js, which node renders in
// learn.test.mjs without a browser.
import { route, app, api, $ } from './core.js';
import { learnHtml, tutorialHtml } from './learn_view.js';

route('learn', async () => {
  const d = await api('/tutorials');
  app().innerHTML = learnHtml(d);
  const show = i => {
    $('#tutorial').innerHTML = tutorialHtml(d.tutorials[i], d.shipped);
    $('#picker').querySelectorAll('a').forEach((a, j) => a.classList.toggle('on', j === i));
  };
  $('#picker').onclick = e => {
    const link = e.target.closest('a[data-t]');
    if (link) { e.preventDefault(); show(+link.dataset.t); }
  };
  show(0);
});
