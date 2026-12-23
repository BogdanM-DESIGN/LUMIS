// One lamp comes apart. The five printed parts, straight from the print files, were rendered as a row of pictures
// (tools/blender/desfacut.py); the page only chooses which one to show. Nothing is fetched until the section is close, and
// only the few pictures around the visitor are kept unpacked.
import { asset, canAvif } from './plates.js';

const N = 84, KEEP = 14, COARSE = 7;
const clamp = (x) => Math.min(1, Math.max(0, x));

export function initParts({ reduce }) {
  const root = document.getElementById('piese');
  if (!root) return;
  const cv = root.querySelector('canvas'), still = root.querySelector('.parts-still'), list = [...root.querySelectorAll('.part')];
  if (reduce || !('IntersectionObserver' in window) || typeof createImageBitmap !== 'function') { root.classList.add('resting'); return; }
  const ctx = cv.getContext('2d', { alpha: false });
  const frames = Array.from({ length: N }, () => ({ blob: null, bmp: null, busy: false }));
  let want = 0, shown = -1, going = 0, begun = false, raf = 0;

  const file = (i) => asset(`foto/desfacut/${String(i).padStart(3, '0')}.avif`);
  async function begin() {
    if (begun) return;
    begun = true;
    if (!(await canAvif())) { root.classList.add('resting'); return; }
    const order = [...frames.keys()].sort((a, b) => (a % COARSE ? 1 : 0) - (b % COARSE ? 1 : 0) || a - b);
    const line = async () => { while (order.length) { const i = order.shift(); try { const r = await fetch(file(i)); if (r.ok) frames[i].blob = await r.blob(); } catch { /* the neighbours stand in */ } if (Math.abs(i - want) < KEEP) ahead(); } };
    await Promise.all([line(), line(), line()]);
  }
  function ahead() {
    if (going >= 2) return;
    const i = [...frames.keys()].filter((k) => frames[k].blob && !frames[k].bmp && !frames[k].busy && Math.abs(k - want) <= KEEP / 2).sort((a, b) => Math.abs(a - want) - Math.abs(b - want))[0];
    if (i === undefined) return;
    going++; frames[i].busy = true;
    createImageBitmap(frames[i].blob).then((b) => { frames[i].bmp = b; draw(); }).catch(() => { frames[i].blob = null; }).finally(() => {
      going--; frames[i].busy = false;
      const live = [...frames.keys()].filter((k) => frames[k].bmp).sort((a, b) => Math.abs(b - want) - Math.abs(a - want));
      while (live.length > KEEP) { const k = live.shift(); frames[k].bmp.close(); frames[k].bmp = null; }
      ahead();
    });
  }
  function draw() {
    const i = [...frames.keys()].filter((k) => frames[k].bmp).sort((a, b) => Math.abs(a - want) - Math.abs(b - want))[0];
    if (i === undefined || i === shown) return;
    const b = frames[i].bmp;
    if (cv.width !== b.width) { cv.width = b.width; cv.height = b.height; }
    ctx.drawImage(b, 0, 0); shown = i; still.classList.add('gone');
  }
  function measure() {
    raf = 0;
    const r = root.getBoundingClientRect(), t = clamp(-r.top / Math.max(1, r.height - innerHeight));
    want = Math.round(t * (N - 1));
    // a caption belongs to its part: it comes when the part has left and goes when the part comes home
    const open = (t - 0.14) / 0.30, close = (t - 0.66) / 0.14, one = matchMedia('(max-aspect-ratio: 17/20)').matches;
    const turn = Math.min(list.length - 1, Math.floor(clamp((t - 0.20) / 0.48) * list.length));
    list.forEach((el, k) => {
      const v = one ? (t > 0.19 && t < 0.70 && k === turn ? 1 : 0) : clamp((open - k * 0.16) * 4) * (1 - clamp(close * 2.4 - (list.length - 1 - k) * 0.18));
      el.style.setProperty('--v', v.toFixed(3));
    });
    root.style.setProperty('--t', t.toFixed(4));
    draw(); ahead();
  }
  const later = () => { raf ||= requestAnimationFrame(measure); };
  new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) begin(); }), { rootMargin: '150% 0px' }).observe(root);
  new IntersectionObserver((es) => es.forEach((e) => { (e.isIntersecting ? addEventListener : removeEventListener)('scroll', later, { passive: true }); if (e.isIntersecting) later(); }), { rootMargin: '10% 0px' }).observe(root);
  addEventListener('resize', later);
  measure();
}
