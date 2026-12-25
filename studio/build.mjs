import { CLOUD_SHADES } from '../LUMIS/data/cloud.js';
import { legacyImages, legacyTypes } from './legacy.mjs';
import { build } from 'esbuild';
import { mkdirSync, cpSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { openStore, statuses } from './database.mjs';
process.chdir(fileURLToPath(new URL('.', import.meta.url)));
const url = process.env.SUPABASE_URL?.trim().replace(/\/$/, '');
const key = process.env.SUPABASE_PUBLISHABLE_KEY?.trim();
if (
  !/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url || '') ||
  !/^sb_publishable_[A-Za-z0-9_-]+$/.test(key || '')
)
  throw Error('Provide SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY (sb_publishable_...)');
const store = openStore(':memory:');
rmSync('dist', { recursive: true, force: true });
mkdirSync('dist/img', { recursive: true });
for (const p of store.list()) cpSync(p.image, 'dist/' + p.image);
for (const { image } of CLOUD_SHADES) cpSync('../LUMIS/' + image, 'dist/' + image);
for (const image of legacyImages) cpSync('../LUMIS/' + image, 'dist/' + image);
for (const font of ['manrope-variable.woff2', 'bodoni-latin.woff2', 'OFL-Manrope.txt'])
  cpSync('../LUMIS/fonts/' + font, 'dist/' + font);
for (const css of ['style', 'costs']) cpSync('public/' + css + '.css', 'dist/' + css + '.css');
for (const [page, module] of [
  ['index', 'app'],
  ['costs', 'costs'],
]) {
  let html = readFileSync('public/' + page + '.html', 'utf8');
  html = html
    .replace('<header>', readFileSync('login.html', 'utf8') + '<div id="workspace" hidden><header>')
    .replace(
      '<script type="module" src="/' + module + '.js">',
      '</div><script type="module" src="/cloud.js">',
    );
  writeFileSync('dist/' + page + '.html', html);
}
await build({
  entryPoints: ['cloud.js'],
  outfile: 'dist/cloud.js',
  format: 'esm',
  bundle: true,
  minify: true,
  define: {
    STUDIO_URL: JSON.stringify(url),
    STUDIO_KEY: JSON.stringify(key),
    LEGACY_TYPES: JSON.stringify(legacyTypes),
    STUDIO_TYPES: JSON.stringify(store.types),
    STUDIO_STATUSES: JSON.stringify(statuses),
  },
});
store.close();
writeFileSync(
  'dist/_headers',
  `/*
  Content-Security-Policy: default-src 'self'; connect-src 'self' ${url}; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'
  Referrer-Policy: no-referrer
  X-Content-Type-Options: nosniff
  X-Robots-Tag: noindex
  Cache-Control: no-store
`,
);
