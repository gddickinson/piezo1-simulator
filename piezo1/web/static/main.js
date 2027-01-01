// Entry point: registers the lazily loaded pages, sets the footer mode text and starts the router.
import { start, route, lazy, app, isStatic, $ } from './core.js';

const PAGES = { 'home.js': ['home'], 'structure.js': ['structure'], 'dome.js': ['dome'], 'modes.js': ['modes'],
  'variants.js': ['variants'], 'record.js': ['record'], 'learn.js': ['learn'],
  'about.js': ['about'] };
lazy(Object.fromEntries(Object.entries(PAGES).flatMap(([file, names]) => names.map(n => [n, () => import('./' + file)]))));

route('notfound', () => { app().innerHTML = '<h1>Not found</h1><p><a href="#/">Back to the start</a></p>'; });

$('#mode').textContent = isStatic()
  ? 'static site: geometry, gating and the reduced elastic network run in your browser; full-model modes precomputed in Python'
  : 'local app: Python server on this machine';
start();
