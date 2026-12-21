// Browser regression checks for bugs found during review. Needs Playwright with Chromium.
// Run: node tests/browser-smoke.cjs   (serves the site itself on a local port)
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
// the same policy netlify.toml sends, so a blocked resource fails the test
const CSP = fs.readFileSync(path.join(ROOT, 'netlify.toml'), 'utf8').match(/Content-Security-Policy = "([^"]+)"/)[1];
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const file = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!file.startsWith(ROOT) || !fs.existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Content-Security-Policy': CSP });
  fs.createReadStream(file).pipe(res);
});

const checks = [];
const check = (name, ok, detail = '') => { checks.push({ name, ok }); console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); };

(async () => {
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const url = `http://127.0.0.1:${server.address().port}/index.html`;
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (/Content Security Policy|Refused to/.test(m.text())) errors.push(m.text()); });
  page.on('response', (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto(url, { waitUntil: 'networkidle' });

  // collection images must take up space (an inline wrapper once collapsed them to 0 px)
  await page.evaluate(() => document.getElementById('colectie').scrollIntoView());
  await page.waitForTimeout(500);
  const heights = await page.$$eval('.card-media', (els) => els.map((e) => e.getBoundingClientRect().height));
  check('collection images are visible', heights.length === 8 && heights.every((h) => h > 100), heights.map(Math.round).join(','));

  // filters: "Lustre" leaves only the pendants, "Toate" brings everything back
  await page.evaluate(() => document.querySelector('[data-filter="pendant"]').click());
  const shown = await page.$$eval('.card', (els) => els.filter((e) => !e.hidden).map((e) => e.dataset.tags));
  await page.evaluate(() => document.querySelector('[data-filter="toate"]').click());
  const all = await page.$$eval('.card', (els) => els.filter((e) => !e.hidden).length);
  await page.evaluate(() => document.querySelector('[data-filter="dormitor"]').click());
  const bed = await page.$$eval('.card', (els) => els.filter((e) => !e.hidden).map((e) => e.dataset.tags));
  await page.evaluate(() => document.querySelector('[data-filter="toate"]').click());
  check('filters show only pendants or one room, then all',
    shown.length === 4 && shown.every((t) => t.split(' ').includes('pendant')) && bed.length > 0 && bed.every((t) => t.split(' ').includes('dormitor')) && all === 8,
    JSON.stringify({ shown, bed }));

  // pendant sheet: the 3D preview starts and a Trio goes into the cart with its three shades
  await page.evaluate(() => { localStorage.clear(); });
  await page.evaluate(() => document.querySelector('.hero [data-pendant="trio"]').click());
  await page.waitForFunction(() => document.getElementById('lLoading').hidden, null, { timeout: 20000 });
  const lstarted = await page.evaluate(() => !document.getElementById('lStudio').hidden);
  await page.evaluate(() => { document.querySelector('input[name="lshade0"][value="wave"]').click(); });
  await page.evaluate(() => document.getElementById('lAdd').click());
  await page.evaluate(() => document.getElementById('lAdd').click());
  const pl = JSON.parse(await page.evaluate(() => localStorage.getItem('lumis.cart.v1')));
  check('pendant preview starts; Trio merges in the cart', lstarted && pl.length === 1 && pl[0].qty === 2 && pl[0].shades.join() === 'wave,twist,wave', JSON.stringify(pl));
  await page.keyboard.press('Escape');
  await page.waitForTimeout(200);

  // the 3D preview must start again after the sheet is closed (a released canvas cannot be reused)
  let started = 0;
  for (let i = 0; i < 3; i++) {
    await page.evaluate(() => document.querySelector('[data-open="wave"]').click());
    await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 15000 });
    if (await page.evaluate(() => !document.getElementById('litSeg').hidden)) started++;
    await page.keyboard.press('Escape');
    await page.waitForTimeout(200);
  }
  check('3D preview restarts on every opening', started === 3, `${started}/3`);

  // cart: identical lines merge, survive a reload, corrupt storage is ignored
  await page.evaluate(() => { localStorage.clear(); });
  await page.reload({ waitUntil: 'networkidle' });
  for (let i = 0; i < 2; i++) {
    await page.evaluate(() => document.querySelector('[data-open="twist"]').click());
    await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 15000 });
    await page.evaluate(() => document.getElementById('addBtn').click());
    await page.keyboard.press('Escape');
    await page.waitForTimeout(300);
  }
  const stored = JSON.parse(await page.evaluate(() => localStorage.getItem('lumis.cart.v1')));
  check('identical lines merge', stored.length === 1 && stored[0].qty === 2, JSON.stringify(stored));
  await page.reload({ waitUntil: 'networkidle' });
  check('cart restores after reload', (await page.textContent('#cartCount')) === '2');
  await page.evaluate(() => localStorage.setItem('lumis.cart.v1', '{broken'));
  await page.reload({ waitUntil: 'networkidle' });
  check('corrupt storage starts an empty cart', (await page.textContent('#cartCount')) === '0');

  // mouse wheel: eases to exactly the requested distance; small trackpad deltas stay native (instant)
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.evaluate(() => scrollTo(0, 400));
  await page.mouse.move(600, 400);
  await page.mouse.wheel(0, 300);
  const mid = await page.evaluate(() => scrollY);
  await page.waitForTimeout(900);
  const end = await page.evaluate(() => scrollY);
  await page.mouse.wheel(0, 20);
  await page.waitForTimeout(50);
  const pad = await page.evaluate(() => scrollY);
  check('mouse wheel eases to the exact distance, trackpad stays native', mid < 700 && Math.abs(end - 700) < 1 && Math.abs(pad - 720) < 1, `${mid} -> ${end}, +20 -> ${pad}`);

  // typography (light design, Dec 2026): Manrope everywhere, Bodoni only for the LUMIS wordmark
  const fonts = await page.evaluate(() => ['.btn', '.fine', '.cart', '.h2', '.wordmark'].map((s) => {
    const cs = getComputedStyle(document.querySelector(s)); return [s, cs.fontFamily.split(',')[0].replace(/"/g, ''), parseFloat(cs.fontSize)];
  }));
  const fontsOk = fonts.slice(0, 4).every(([, f]) => f === 'Manrope') && fonts[4][1] === 'Bodoni Moda';
  check('typography: Manrope for text and controls, Bodoni for the wordmark', fontsOk, fonts.map((f) => f.join(' ')).join(' | '));

  // a slim header with the cart, no tour; "Vezi colecția" brings the collection title just under the header
  await page.goto(url, { waitUntil: 'networkidle' });
  const bare = await page.evaluate(() => !document.getElementById('tour') && getComputedStyle(document.querySelector('header.bar')).position === 'sticky');
  await page.evaluate(() => document.querySelector('.hero [data-go="colectie"]').click());
  await page.waitForTimeout(1600);
  const land = await page.evaluate(() => {
    const t = document.getElementById('h-col').getBoundingClientRect(), c = document.getElementById('cartBtn').getBoundingClientRect();
    return { top: Math.round(t.top), cartRight: Math.round(innerWidth - c.right), cartTop: Math.round(c.top), fixed: getComputedStyle(document.getElementById('cartBtn')).position };
  });
  check('sticky header, no tour; links land under the header; cart in the top right', bare && land.top > 40 && land.top < 260 && land.cartRight < 80 && land.cartTop < 40, JSON.stringify(land));

  // the customer's photo is gone after the sheet closes and does not come back on reopening
  await page.evaluate(() => document.querySelector('[data-open="litofanie"]').click());
  await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 15000 });
  const sample = require('fs').readFileSync(require('path').join(__dirname, '..', 'img', 'litofanie-mostra.webp'));
  await page.setInputFiles('#photoInput', { name: 'test.png', mimeType: 'image/webp', buffer: sample });
  await page.waitForFunction(() => !document.getElementById('photoClear').hidden, null, { timeout: 5000 });
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('[data-open="litofanie"]').click());
  await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 15000 });
  const after = await page.evaluate(() => ({ clear: document.getElementById('photoClear').hidden, place: document.getElementById('placeField').hidden,
    label: document.getElementById('photoLabel').textContent, stored: JSON.stringify(localStorage).includes('test.png') }));
  await page.keyboard.press('Escape');
  check('the photo is cleared when the sheet closes', after.clear && after.place && after.label === 'Încarcă o fotografie' && !after.stored, JSON.stringify(after));

  // direct links: a link opens the configured lamp, choices update it, closing removes it
  await page.goto(url + '#lampa/twist/con/grafit/lumina', { waitUntil: 'networkidle' });
  await page.waitForFunction(() => document.getElementById('productDlg').open && document.getElementById('studioLoading').hidden, null, { timeout: 15000 });
  const opened = await page.evaluate(() => [document.getElementById('pName').textContent, document.getElementById('vBase').textContent, document.getElementById('vColor').textContent].join('/'));
  check('a direct link opens the configured lamp', opened === 'Twist/Con/Grafit', opened);
  await page.evaluate(() => document.getElementById('base-galet').click());
  const h1 = await page.evaluate(() => location.hash);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(200);
  await page.waitForFunction(() => location.hash === '');
  const h2 = await page.evaluate(() => location.hash);
  check('the link follows the configuration and clears on close', h1 === '#lampa/twist/galet/grafit/lumina' && h2 === '', `${h1} -> "${h2}"`);
  await page.goto(url + '#lampa/nu-exista', { waitUntil: 'networkidle' });
  check('an unknown link leaves the sheet closed', !(await page.evaluate(() => document.getElementById('productDlg').open)));

  check('no page errors or failed requests', errors.length === 0, errors.join(' | '));
  await browser.close();
  server.close();
  process.exit(checks.every((c) => c.ok) ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(1); });
