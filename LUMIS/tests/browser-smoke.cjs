// Browser regression checks for bugs found during review. Needs Playwright with Chromium.
// Run: node tests/browser-smoke.cjs   (serves the site itself on a local port)
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
// the same policy netlify.toml sends, so a blocked resource fails the test
const CSP = fs.readFileSync(path.join(ROOT, 'netlify.toml'), 'utf8').match(/Content-Security-Policy = "([^"]+)"/)[1];
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.woff2': 'font/woff2', '.json': 'application/json', '.avif': 'image/avif' };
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
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (/Content Security Policy|Refused to/.test(m.text())) errors.push(m.text()); });
  page.on('response', (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto(url, { waitUntil: 'networkidle' });

  const root = () => page.evaluate(() => [...document.documentElement.classList]);
  await page.waitForFunction(() => ['has-3d', 'no-3d'].some((c) => document.documentElement.classList.contains(c)), null, { timeout: 120000 });
  check('the live photographs start (WebGL 2)', (await root()).includes('has-3d'), await page.evaluate(() => document.documentElement.dataset.backend));

  // the cord works from the keyboard and lights the headline
  await page.focus('.cord');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('.cord').getAttribute('aria-pressed') === 'true', null, { timeout: 8000 });
  await page.waitForFunction(() => Number(document.querySelector('.scene-first .ch').style.getPropertyValue('--l')) > 0.6, null, { timeout: 30000 });
  const lum = await page.evaluate(() => { const c = document.querySelector('.scene-first .ch'); return [c.style.getPropertyValue('--l'), c.closest('h1').getAttribute('aria-label') || c.closest('h1').textContent]; });
  check('pull cord (Enter) lights lamp and headline', Number(lum[0]) > 0.6 && /Lumin/.test(lum[1]), lum.join(' | '));

  // scrolling walks through the rooms; a lit lamp stays lit; the switch works
  await page.evaluate(() => document.getElementById('lustre').scrollIntoView());
  await page.waitForFunction(() => window.LUMIS && Math.abs(window.LUMIS.house.where - 1) < 0.02 && window.LUMIS.house.ready.includes('masa'), null, { timeout: 30000 });
  await page.evaluate(() => { const b = document.querySelector('#lustre [data-switch]'); if (b.getAttribute('aria-pressed') !== 'true') b.click(); });
  const lit = await page.evaluate(() => window.LUMIS.rooms.lit());
  check('the camera reaches the dining room, lamps stay on', lit.includes('salon') && lit.includes('masa'), lit.join());

  // the rest is about the page itself, on the version without WebGL
  const flat = url + '?no3d';
  await page.goto(flat, { waitUntil: 'networkidle' });

  // collection images must take up space (an inline wrapper once collapsed them to 0 px)
  await page.evaluate(() => document.getElementById('colectie').scrollIntoView());
  await page.waitForTimeout(700);
  const heights = await page.$$eval('.card-media', (els) => els.map((e) => e.getBoundingClientRect().height));
  check('collection images are visible', heights.length === 8 && heights.every((h) => h > 100), heights.map(Math.round).join(','));

  // filters: "Lustre" leaves only the pendants, "Toate" brings everything back
  const visible = () => page.$$eval('.card', (els) => els.filter((e) => !e.hidden).map((e) => e.dataset.tags));
  await page.evaluate(() => document.querySelector('[data-filter="pendant"]').click());
  await page.waitForTimeout(900);
  const shown = await visible();
  await page.evaluate(() => document.querySelector('[data-filter="foto"]').click());
  await page.waitForTimeout(900);
  const photo = await visible();
  await page.evaluate(() => document.querySelector('[data-filter="toate"]').click());
  await page.waitForTimeout(900);
  const all = await visible();
  check('filters show only pendants, the photo lamp, then all', shown.length === 4 && shown.every((t) => t.includes('pendant')) && photo.length === 1 && all.length === 8, `${shown.length}/${photo.length}/${all.length}`);

  // pendant sheet: the 3D preview starts and a Trio goes into the cart with its three shades
  await page.evaluate(() => { localStorage.clear(); });
  await page.evaluate(() => document.querySelector('.card-open[data-pendant="trio"]').click());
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
    await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 30000 });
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
    await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 30000 });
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

  // mouse wheel: eases, and lands where the wheel asked for
  await page.goto(flat, { waitUntil: 'networkidle' });
  await page.evaluate(() => scrollTo(0, 400));
  await page.waitForTimeout(400);
  await page.mouse.move(600, 400);
  await page.mouse.wheel(0, 300);
  const mid = await page.evaluate(() => scrollY);
  await page.waitForTimeout(2500);
  const end = await page.evaluate(() => scrollY);
  check('mouse wheel eases to the requested distance', mid < 700 && Math.abs(end - 700) < 4, `${mid} -> ${end}`);

  // typography: Fraunces to be lit, Instrument Sans to be read, Bodoni only for the wordmark; true comma-below letters
  const fonts = await page.evaluate(async () => {
    await document.fonts.ready;
    const f = (s) => getComputedStyle(document.querySelector(s)).fontFamily.split(',')[0].replace(/"/g, '');
    return { title: f('.lit-title'), h2: f('.h2'), btn: f('.btn'), text: f('.scene-text'), mark: f('.wordmark'),
      ro: document.fonts.check('40px Fraunces', 'șțȘȚăâî') && document.fonts.check('16px "Instrument Sans"', 'șțȘȚăâî'), cedilla: /[şţŞŢ]/.test(document.body.textContent) };
  });
  check('typography and Romanian letters', fonts.title === 'Fraunces' && fonts.h2 === 'Fraunces' && fonts.btn === 'Instrument Sans' && fonts.text === 'Instrument Sans' && fonts.mark === 'Bodoni Moda' && fonts.ro && !fonts.cedilla, JSON.stringify(fonts));

  // the collection and the cart are one click away from anywhere
  await page.evaluate(() => document.querySelector('.menu [data-go="colectie"]').click());
  await page.waitForTimeout(1800);
  const land = await page.evaluate(() => {
    const t = document.getElementById('h-col').getBoundingClientRect(), c = document.getElementById('cartBtn').getBoundingClientRect();
    return { top: Math.round(t.top), cartRight: Math.round(innerWidth - c.right), cartTop: Math.round(c.top), header: getComputedStyle(document.querySelector('header.bar')).position };
  });
  check('links land under the header; cart always in the top right', land.header === 'fixed' && land.top > 40 && land.top < 260 && land.cartRight < 90 && land.cartTop < 40, JSON.stringify(land));

  // the dimmer is remembered
  await page.evaluate(() => { const b = document.getElementById('dimBright'); b.value = 70; b.dispatchEvent(new Event('input')); });
  await page.reload({ waitUntil: 'networkidle' });
  const dim = await page.evaluate(() => document.getElementById('dimBright').value);
  check('the dimmer is remembered', dim === '70', dim);

  // the customer's photo is gone after the sheet closes and does not come back on reopening
  await page.evaluate(() => document.querySelector('[data-open="litofanie"]').click());
  await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 30000 });
  const sample = fs.readFileSync(path.join(ROOT, 'img', 'litofanie-mostra.webp'));
  await page.setInputFiles('#photoInput', { name: 'test.png', mimeType: 'image/webp', buffer: sample });
  await page.waitForFunction(() => !document.getElementById('photoClear').hidden, null, { timeout: 5000 });
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('[data-open="litofanie"]').click());
  await page.waitForFunction(() => document.getElementById('studioLoading').hidden, null, { timeout: 30000 });
  const after = await page.evaluate(() => ({ clear: document.getElementById('photoClear').hidden, place: document.getElementById('placeField').hidden,
    label: document.getElementById('photoLabel').textContent, stored: JSON.stringify(localStorage).includes('test.png') }));
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => location.hash === '');
  check('the photo is cleared when the sheet closes', after.clear && after.place && after.label === 'Încarcă o fotografie' && !after.stored, JSON.stringify(after));

  // direct links: a link opens the configured lamp, choices update it, closing removes it
  await page.goto(flat + '#lampa/twist/con/grafit/lumina', { waitUntil: 'networkidle' });
  await page.waitForFunction(() => document.getElementById('productDlg').open && document.getElementById('studioLoading').hidden, null, { timeout: 30000 });
  const opened = await page.evaluate(() => [document.getElementById('pName').textContent, document.getElementById('vBase').textContent, document.getElementById('vColor').textContent].join('/'));
  check('a direct link opens the configured lamp', opened === 'Twist/Con/Grafit', opened);
  await page.evaluate(() => document.getElementById('base-galet').click());
  const h1 = await page.evaluate(() => location.hash);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(200);
  await page.waitForFunction(() => location.hash === '');
  const h2 = await page.evaluate(() => location.hash);
  check('the link follows the configuration and clears on close', h1 === '#lampa/twist/galet/grafit/lumina' && h2 === '', `${h1} -> "${h2}"`);
  await page.goto(flat + '#lampa/nu-exista', { waitUntil: 'networkidle' });
  check('an unknown link leaves the sheet closed', !(await page.evaluate(() => document.getElementById('productDlg').open)));

  // no sideways scrolling on small and large screens
  const wide = [];
  for (const [w, h] of [[360, 740], [390, 844], [768, 1024], [1440, 900]]) {
    await page.setViewportSize({ width: w, height: h });
    await page.goto(flat, { waitUntil: 'networkidle' });
    if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) wide.push(w);
  }
  check('no sideways scrolling at 360, 390, 768 and 1440 px', wide.length === 0, wide.join());

  // without WebGL the cord still turns the light on (rendered pictures); without JavaScript the page is complete
  await page.goto(flat, { waitUntil: 'networkidle' });
  await page.focus('.cord');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.documentElement.classList.contains('salon-lit'), null, { timeout: 8000 });
  check('without WebGL the cord switches the pictures', true);
  const plain = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 1280, height: 800 } });
  const p2 = await plain.newPage();
  await p2.goto(url, { waitUntil: 'load' });
  const bare = await p2.locator('.card').count();
  const text = await p2.locator('h1').innerText();
  check('without JavaScript: headline and all eight products', bare === 8 && /Lumin/.test(text), `${bare}, ${text.replace(/\s+/g, ' ')}`);
  await plain.close();

  check('no page errors or failed requests', errors.length === 0, errors.join(' | '));
  await browser.close();
  server.close();
  process.exit(checks.every((c) => c.ok) ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(1); });
