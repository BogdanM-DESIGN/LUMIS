// Draws each large headline once, letter by letter, exactly where the browser put it, as a mask for the wall (plates.js).
// The words stay ordinary HTML: selectable, read aloud, found by search. Only their paint moves into the picture.
import { STOPS } from './plates.js';

export function initHeadlines({ house, rooms }) {
  const cv = document.createElement('canvas'), ctx = cv.getContext('2d', { willReadFrequently: false });
  const list = [...rooms.rooms.values()].filter((r) => r.root.dataset.wall !== undefined);
  function draw(r) {
    const h = house.current;
    if (!h?.setInk) return;
    const pin = r.root.querySelector('.scene-pin').getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1, 2560 / innerWidth);
    cv.width = Math.round(innerWidth * k); cv.height = Math.round(innerHeight * k);
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = '#fff'; ctx.textBaseline = 'alphabetic';
    const cs = getComputedStyle(r.title);
    ctx.font = `${cs.fontWeight} ${parseFloat(cs.fontSize) * k}px ${cs.fontFamily}`;
    const m = ctx.measureText('H'), up = m.fontBoundingBoxAscent, down = m.fontBoundingBoxDescent;
    for (const c of r.chars) {
      const b = c.getBoundingClientRect();
      if (!b.width) continue;
      ctx.fillText(c.textContent, (b.left - pin.left) * k, (b.top - pin.top) * k + (b.height * k - up - down) / 2 + up);
    }
    h.setInk(r.id, cv);
  }
  const all = () => list.forEach(draw);
  let queued = 0;
  addEventListener('resize', () => { clearTimeout(queued); queued = setTimeout(all, 120); });
  return { all, painted: list.map((r) => r.id).filter((id) => STOPS.includes(id)) };
}
