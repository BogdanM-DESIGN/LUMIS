// The small dimmer in the header: brightness and warmth of the scene and of the page, remembered.
const KEY = 'lumis.dimmer.v1';

export function initDimmer({ onChange }) {
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { saved = {}; }
  const st = { bright: clamp(saved.bright ?? 1, 0.35, 1.25), warm: clamp(saved.warm ?? 0, -500, 700) };
  const btn = document.getElementById('dimBtn');
  const pop = document.getElementById('dimPop');
  const b = document.getElementById('dimBright');
  const w = document.getElementById('dimWarm');
  const doc = document.documentElement;
  function apply(save) {
    doc.style.setProperty('--dim-bright', st.bright.toFixed(2));
    doc.style.setProperty('--dim-warm', (st.warm / 700).toFixed(2));
    if (b) { b.value = Math.round(st.bright * 100); b.setAttribute('aria-valuetext', `${Math.round(st.bright * 100)}%`); }
    if (w) { w.value = st.warm; w.setAttribute('aria-valuetext', st.warm < -100 ? 'mai rece' : st.warm > 100 ? 'mai caldă' : 'neutru'); }
    onChange(st.bright, -st.warm);   // warmer = lower colour temperature
    if (save) { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch { /* private mode */ } }
  }
  b?.addEventListener('input', () => { st.bright = clamp(b.value / 100, 0.35, 1.25); apply(true); });
  w?.addEventListener('input', () => { st.warm = clamp(Number(w.value), -500, 700); apply(true); });
  btn?.addEventListener('click', () => {
    const open = pop.hidden;
    pop.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    if (open) b?.focus();
  });
  document.addEventListener('click', (e) => {
    if (pop && !pop.hidden && !e.target.closest('.dimmer')) { pop.hidden = true; btn.setAttribute('aria-expanded', 'false'); }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && pop && !pop.hidden) { pop.hidden = true; btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
  });
  apply(false);
  return st;
}

function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }
