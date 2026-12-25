import { CLOUD_SHADES } from '../LUMIS/data/cloud.js';
import { createServer } from 'node:http';
import { mkdirSync, readFileSync } from 'node:fs';
import { openStore, statuses, Invalid } from './database.mjs';

const root = new URL('./', import.meta.url);
mkdirSync(new URL('data/', root), { recursive: true });
const store = openStore(process.env.STUDIO_DB || new URL('data/studio.sqlite', root));
const host = '127.0.0.1:' + (process.env.PORT || 4177);
const files = new Map([
  ['/', ['public/index.html', 'text/html; charset=utf-8']],
  ...['bundles.js', 'api.js', 'costs.html', 'costs.js', 'estimate.mjs', 'costs.css'].map((name) => [
    '/' + name,
    [
      'public/' + name,
      name.endsWith('html')
        ? 'text/html; charset=utf-8'
        : name.endsWith('css')
          ? 'text/css'
          : 'text/javascript',
    ],
  ]),
  ['/app.js', ['public/app.js', 'text/javascript']],
  ['/style.css', ['public/style.css', 'text/css']],
  ...['manrope-variable', 'bodoni-latin'].map((f) => [
    '/' + f + '.woff2',
    ['../LUMIS/fonts/' + f + '.woff2', 'font/woff2'],
  ]),
]);
for (const name of ['js/cloud.js', 'data/cloud.js'])
  files.set('/LUMIS/' + name, ['../LUMIS/' + name, 'text/javascript']);
for (const { image } of CLOUD_SHADES) files.set('/' + image, ['../LUMIS/' + image, 'image/png']);
for (const { image } of store.list())
  if (/^img\/[\w-]+\.png$/.test(image))
    files.set('/' + image, [image, 'image/png']);

createServer(async (req, res) => {
  function send(code, body, type = 'application/json') {
    res.writeHead(code, {
      'Content-Type': type,
      'Cache-Control': 'no-store',
      'Content-Security-Policy':
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
    });
    res.end(Buffer.isBuffer(body) ? body : JSON.stringify(body));
  }
  try {
    if (req.headers.host !== host) return send(403, {});
    if (req.method === 'GET' && files.has(req.url)) {
      const [path, type] = files.get(req.url);
      return send(200, readFileSync(new URL(path, root)), type);
    }
    const materials = req.url === '/api/materials';
    const simulations = req.url === '/api/simulations';
    if (!simulations && !materials && req.url !== '/api/products') return send(404, {});
    if (req.method === 'POST') {
      if (
        req.headers.origin !== 'http://' + host ||
        req.headers['content-type'] !== 'application/json'
      )
        return send(403, {});
      let body = '';
      req.setEncoding('utf8');
      for await (const chunk of req) {
        body += chunk;
        if (body.length > 32000) return send(413, { error: 'Date prea mari.' });
      }
      const input = JSON.parse(body);
      if (simulations)
        return send(200, { id: store.saveSimulation(input), simulations: store.simulations() });
      if (materials)
        return send(200, { id: store.saveMaterial(input), materials: store.materials() });
      store.save(input);
    } else if (req.method !== 'GET') return send(405, {});
    if (simulations) return send(200, { simulations: store.simulations() });
    if (materials) return send(200, { materials: store.materials() });
    send(200, { products: store.list(), types: store.types, statuses });
  } catch (e) {
    if (e instanceof Invalid || e instanceof SyntaxError) return send(400, { error: e.message });
    console.error(e);
    send(500, { error: 'Eroare internă.' });
  }
}).listen(Number(host.split(':')[1]), '127.0.0.1', () =>
  console.log('LUMIS Studio http://' + host),
);
