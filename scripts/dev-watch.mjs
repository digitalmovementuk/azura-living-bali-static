#!/usr/bin/env node
// dev-watch.mjs v1.0 (29.11.2026)
// Local preview helper: rebuilds public/ whenever a build input in scripts/
// changes (seo-patch.mjs, invest-css.mjs, seo-copy.json, build-guide.mjs,
// guide-copy.json, .pristine-index.html). Pair it with browser-sync serving
// public/ so the open page reloads by itself after each rebuild.
//
//   nohup node scripts/dev-watch.mjs > /tmp/azura-dev-watch.log 2>&1 &
//   nohup npx -y browser-sync@3.0.3 start --server public --port 5501 \
//     --files "public/**/*.html,public/**/*.css,public/**/*.js" \
//     --no-open --no-notify --no-ui > /tmp/azura-preview.log 2>&1 &
//
// Stop both:  pkill -f "scripts/dev-watch.mjs"; pkill -f "browser-sync.*5501"
//
// Changelog
// - v1.0 (29.11.2026): first version.

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const SCRIPTS = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(SCRIPTS);
const INPUTS = new Set([
  'seo-patch.mjs', 'invest-css.mjs', 'seo-copy.json',
  'build-guide.mjs', 'guide-copy.json', '.pristine-index.html',
]);
const STEPS = [['scripts/seo-patch.mjs'], ['scripts/build-guide.mjs']];

let timer = null;
let running = false;
let again = false;

function build(reason) {
  if (running) { again = true; return; }
  running = true;
  const t0 = Date.now();
  let ok = true;
  for (const args of STEPS) {
    const r = spawnSync(process.execPath, args, { cwd: ROOT, encoding: 'utf8' });
    if (r.status !== 0) {
      ok = false;
      console.log(`[${new Date().toLocaleTimeString()}] ${args[0]} FAILED\n${r.stdout}${r.stderr}`);
      break;
    }
  }
  if (ok) console.log(`[${new Date().toLocaleTimeString()}] rebuilt (${reason}) in ${Date.now() - t0} ms`);
  running = false;
  if (again) { again = false; build('queued change'); }
}

fs.watch(SCRIPTS, (event, file) => {
  if (!file || !INPUTS.has(file)) return;
  clearTimeout(timer);
  timer = setTimeout(() => build(file), 250);
});

console.log(`watching ${SCRIPTS} for build inputs`);
build('start');
