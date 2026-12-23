// The way in needs a moment to load. Meanwhile a Sfera Twist is printed in the corner of the first picture, layer by layer
// from the bottom, each new layer lit. It never covers the page and never keeps anybody waiting.
const LAYERS = 34, RIBS = 14, R = 30, W = 84, H = 78;

export function initLoader(root) {
  const none = { follow() {}, done() {} };
  if (!root) return none;
  const svg = root.querySelector('svg'), say = root.querySelector('span'), lines = [];
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  // the lamp's own profile (a sphere cut open at the bottom), seen from a little above: every layer is a ring with 14 ribs,
  // turned a little further than the one below it
  for (let i = 0; i < LAYERS; i++) {
    const z = i / (LAYERS - 1), a = -0.93 + z * 1.78, r = R * Math.sqrt(Math.max(0, 1 - a * a)), y = H / 2 - a * R;
    let d = '';
    for (let k = 0; k <= 60; k++) {
      const t = Math.PI * (k / 60), q = r * (1 + 0.035 * Math.cos(RIBS * t + z * Math.PI * 7));
      d += `${k ? 'L' : 'M'}${(W / 2 - q * Math.cos(t)).toFixed(2)} ${(y + q * Math.sin(t) * 0.13).toFixed(2)}`;
    }
    const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', d);
    svg.append(p); lines.push(p);
  }
  let shown = 0, goal = 0, raf = 0;
  const step = () => {                                    // one layer after another, never a jump
    raf = 0;
    if (shown < goal) { lines[shown++].classList.add('on'); }
    if (shown < goal) raf = requestAnimationFrame(step);
    else if (shown === LAYERS) { root.classList.add('ready'); say.textContent = say.dataset.ready; }
  };
  const to = (p) => { goal = Math.max(goal, Math.round(p * LAYERS)); if (!raf && shown < goal) raf = requestAnimationFrame(step); };
  // once it is lit and the visitor is on the way, the lamp has done its job
  const leave = () => { root.style.opacity = shown === LAYERS ? Math.max(0, 1 - scrollY / (innerHeight * 0.22)).toFixed(3) : ''; };
  addEventListener('scroll', leave, { passive: true });
  return {
    follow(flight) { to(0.06); if (!flight.onProgress) { to(1); return; } flight.onProgress(to); to(flight.progress); },
    done() { to(1); }
  };
}
