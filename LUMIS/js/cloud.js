import { CLOUD_SETS, CLOUD_SHADES, cloudBundle, cloudNames, cloudShade } from '../data/cloud.js';

// Viewports and silhouettes in the original paired renders. The unlit half
// starts 558 pixels to the right. Raindrops uses the unobstructed lower lamp.
const outlines = {
  cloud: [273, 126, 400, 'M160 199 Q131 128 273 127 Q415 128 387 200 L386 204 Q436 235 408 284 Q448 326 410 365 Q449 411 410 446 Q438 496 397 523 Q273 529 147 523 Q105 493 135 444 Q96 407 136 363 Q99 325 139 283 Q110 236 161 204Z'],
  bud: [273, 211, 298, 'M168 280 Q141 213 273 212 Q408 213 379 280 L379 289 Q397 299 421 335 Q440 352 435 379 Q445 400 433 430 Q434 456 408 479 Q391 502 381 504 Q273 513 164 504 Q118 464 117 441 Q103 412 111 383 Q106 353 132 326 Q154 298 168 289Z'],
  wave: [273, 187, 333, 'M168 256 Q141 189 273 188 Q407 189 379 256 L379 262 C409 283 449 296 434 352 Q466 388 433 432 Q440 494 406 514 Q273 524 142 514 Q102 498 116 462 Q78 425 114 367 C95 301 145 277 168 261Z'],
  raindrops: [173, 435, 186, 'M132 464 Q112 436 173 436 Q235 436 215 464 L216 470 Q231 514 244 533 Q254 548 251 576 Q254 597 218 618 Q174 623 126 618 Q92 595 98 584 Q86 559 103 536 Q119 500 132 469Z']
};

let serial = 0;
export function cloudPreview(shades, lit) {
  const width = shades.length === 1 ? 570 : shades.length === 2 ? 760 : 940;
  const height = width * .8;
  const lamps = shades.map((id, i) => {
    const [cx, top, h, path] = outlines[id];
    const scale = id === 'raindrops' ? 1.45 : .72;
    const x = width / 2 + (i - (shades.length - 1) / 2) * 295;
    const y = height * (shades.length === 3 && i === 1 ? .57 : .47) - h * scale / 2;
    const clip = 'cloud-cut-' + serial++;
    return `<path d="M${x} 0V${y+4}" stroke="${lit ? '#35291f' : '#81786e'}" stroke-width="4"/>
      <g transform="translate(${x} ${y}) scale(${scale}) translate(${-cx} ${-top})">
        <clipPath id="${clip}"><path d="${path}"/></clipPath>
        <image clip-path="url(#${clip})" href="${cloudShade(id).image}" width="1104" height="666" preserveAspectRatio="xMinYMin meet" x="${lit ? 0 : -558}"/>
      </g>`;
  });
  return `<svg class="cloud-art ${lit ? 'lit' : ''}" aria-hidden="true" viewBox="0 0 ${width} ${height}">${lamps.join('')}</svg>`;
}

export function initCloud(root, add) {
  const get = id => root.querySelector('#cloud-' + id);
  const choices = ['cloud', 'bud', 'wave'];
  let count = 3, slot = 0, lit = true;
  const counts = get('count'), slots = get('slots'), shapes = get('shapes');
  counts.innerHTML = CLOUD_SETS.map((set, i) => `<button type="button">${i+1} · ${set.name.split(' ')[1]}</button>`).join('');
  slots.innerHTML = choices.map(() => '<button type="button"></button>').join('');
  shapes.innerHTML = CLOUD_SHADES.map(s => `<button type="button">${cloudPreview([s.id], false)}${s.name}</button>`).join('');

  function render() {
    const item = cloudBundle(choices.slice(0, count));
    get('view').innerHTML = cloudPreview(item.shades, lit);
    get('light').setAttribute('aria-pressed', lit);
    get('light').textContent = lit ? 'Lumină aprinsă' : 'Lumină stinsă';
    get('summary').textContent = cloudNames(item).join(' · ') + ' — Preț la lansare';
    Array.from(counts.children).forEach((button, i) => {
      button.setAttribute('aria-pressed', count === i+1);
      const position = slots.children[i];
      position.hidden = i >= count;
      position.textContent = `${i+1}. ${cloudShade(choices[i]).name}`;
      position.setAttribute('aria-pressed', slot === i);
    });
    Array.from(shapes.children).forEach((button, i) => {
      button.setAttribute('aria-pressed', CLOUD_SHADES[i].id === choices[slot]);
    });
  }

  function bind(group, change) {
    Array.from(group.children).forEach((button, i) => button.addEventListener('click', () => {
      change(i);
      render();
    }));
  }
  bind(counts, i => { count = i+1; slot = Math.min(slot, i); });
  bind(slots, i => { slot = i; });
  bind(shapes, i => { choices[slot] = CLOUD_SHADES[i].id; });
  get('light').addEventListener('click', () => { lit = !lit; render(); });
  get('add').addEventListener('click', () => add(cloudBundle(choices.slice(0, count))));
  render();
}
