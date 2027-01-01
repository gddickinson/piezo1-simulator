// Shared helpers for the node engine tests (not shipped to the static site).
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
const here = p => fileURLToPath(new URL(p, import.meta.url));
export const fixture = () => JSON.parse(fs.readFileSync(here('../../../tests/fixtures/web_engine_fixture.json'), 'utf8'));
// The structure export is built from RCSB downloads (python -m piezo1.web.structure_cache), not committed.
const exportDir = process.env.PIEZO1_WEB_CACHE ? `${process.env.PIEZO1_WEB_CACHE}/structures` : here('../../../web_cache/structures');
export function structure(name) {
  const path = `${exportDir}/${name}`;
  if (!fs.existsSync(path)) {
    console.log(`SKIP: ${path} missing; build the structure export first (python -m piezo1.web.structure_cache)`);
    process.exit(0);
  }
  return JSON.parse(fs.readFileSync(path, 'utf8'));
}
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
export function ok(name, condition) {
  checks++;
  if (!condition) { failures++; console.error(`FAIL ${name}`); }
}
export function done(label) {
  console.log(`${label}: ${checks - failures}/${checks} checks passed`);
  if (failures) process.exit(1);
}
