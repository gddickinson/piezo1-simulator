// Shared helpers for the node engine tests (not shipped to the static site).
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
const here = p => fileURLToPath(new URL(p, import.meta.url));
export const fixture = () => JSON.parse(fs.readFileSync(here('../../../tests/fixtures/web_engine_fixture.json'), 'utf8'));
export const loadJSON = rel => JSON.parse(fs.readFileSync(here(rel), 'utf8'));
export const points = flat => { const o = []; for (let i = 0; i < flat.length; i += 3) o.push([flat[i], flat[i + 1], flat[i + 2]]); return o; };
let failures = 0, checks = 0;
export function close(name, got, want, rtol = 1e-6, atol = 1e-9) {
  checks++;
  if (!(Math.abs(got - want) <= atol + rtol * Math.abs(want))) { failures++; console.error(`FAIL ${name}: got ${got}, want ${want}`); }
}
export function equal(name, got, want) {
  checks++;
  if (JSON.stringify(got) !== JSON.stringify(want)) { failures++; console.error(`FAIL ${name}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`); }
}
export function done(label) {
  console.log(`${label}: ${checks - failures}/${checks} checks passed`);
  if (failures) process.exit(1);
}
