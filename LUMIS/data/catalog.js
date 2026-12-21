// Product catalogue: the single place for names, options, prices and images.
// Prices are not set yet. Leave `price: null` until the owner decides; the UI shows "Preț la lansare".

export const CURRENCY = 'lei';
export const MAX_QTY = 10;

export const BASES = [
  { id: 'galet', name: 'Galet', note: 'Bombat, ca o piatră de râu. Cel mai moale contur.' },
  { id: 'monolit', name: 'Monolit', note: 'Cilindru drept, cu muchii rotunjite.' },
  { id: 'con', name: 'Con', note: 'Mai lat jos, cu flancuri drepte.' }
];

export const COLORS = [
  { id: 'alb', name: 'Alb mat', hex: '#E2DFD8' },
  { id: 'negru', name: 'Negru mat', hex: '#222120' },
  { id: 'grafit', name: 'Grafit', hex: '#48484A' },
  { id: 'champagne', name: 'Champagne', hex: '#CDB68C' }
];

export const RINGS = [
  { id: 'champagne', name: 'Champagne' },
  { id: 'lumina', name: 'Linie de lumină' }
];

export const SPECS = [
  ['Dimensiuni', 'Înălțime aprox. 20,8 cm. Soclu aprox. Ø129 mm (Galet), Ø128 mm (Monolit) sau Ø133 mm (Con).'],
  ['Lumină', 'Bandă LED alb cald de 5 V, aproximativ 3 W, ascunsă sub un difuzor. Se alimentează prin cablu USB, de la un încărcător de 5 V.'],
  ['Abajur', 'Se prinde în soclu cu o răsucire scurtă și se scoate la fel, pentru curățat sau pentru altă formă.'],
  ['Material', 'PLA printat 3D. De aproape se văd liniile fine ale straturilor; fac parte din textura lămpii.'],
  ['Utilizare', 'Lampă decorativă, pentru interior. Ține-o departe de surse de căldură și de apă: PLA-ul se înmoaie la temperaturi ridicate.']
];

// Atelier: how a lamp is made. Only facts from lampa/spec.json and lampa/GHID-PRINT.md.
// photo stays null until there is a real photograph of the workshop (see FOTOGRAFII.md); then
// photo: { src, srcset, width, height, alt } and the page shows it above the text.
export const ATELIER = [
  { title: 'Textura straturilor', text: 'Forma se construiește strat cu strat. Urmele fine de print fac parte din suprafața abajurului.', photo: null },
  { title: 'Detalii discrete', text: 'Plinta retrasă desenează o umbră sub soclu. Cablul iese discret, prin spate.', photo: null },
  { title: 'Forme de schimbat', text: 'Abajurul și soclul se separă printr-o răsucire scurtă. Îmbinarea este proiectată să permită schimbarea formei.', photo: null }
];

const img = (night640, night1160, day640, day1160) => ({
  thumb: night640,
  night: { src: night1160, srcset: `${night640} 640w, ${night1160} 1160w` },
  day: { src: day1160, srcset: `${day640} 640w, ${day1160} 1160w` }
});

export const PRODUCTS = [
  {
    id: 'litofanie', name: 'Litofanie', shade: 'litho', price: null, personal: true,
    short: 'Fotografia ta, ascunsă în relief, apare când aprinzi lampa.',
    long: 'Ziua pare o lampă albă, cu un relief fin pe care abia îl observi. Seara, când o aprinzi, relieful devine fotografia ta. Abajurul are pereți între 0,8 și 3 mm: lumina trece ușor prin zonele subțiri și greu prin cele groase, așa că apar luminile, umbrele și detaliile imaginii. O amintire care stă discret pe noptieră și se arată când vrei tu.',
    off: 'Un abajur alb, cu un relief fin în care fotografia abia se ghicește.',
    on: 'Fotografia apare în lumină caldă, cu umbrele și detaliile ei.',
    use: 'Pentru oamenii tăi: copiii, părinții, bunicii, o zi pe care vrei s-o păstrezi aproape.',
    photoAlt: 'Lampă Litofanie pe soclu Galet alb cu inel champagne, cu o familie pe plajă în abajur',
    defaults: { base: 'galet', color: 'alb', ring: 'champagne' }, images: img('img/litofanie-seara-640.webp', 'img/litofanie-seara-1160.webp', 'img/litofanie-zi-640.webp', 'img/litofanie-zi-1160.webp')
  },
  {
    id: 'wave', name: 'Wave', shade: 'wave', price: null,
    short: 'Șase valuri largi, rotite ușor pe înălțime.',
    long: 'Cel mai moale contur din colecție. Cele șase valuri se rotesc cu 140° de jos până sus, așa că silueta se schimbă când treci pe lângă lampă.',
    off: 'Valurile prind lumina din cameră și desenează umbre largi.',
    on: 'Crestele și adânciturile apar în tonuri diferite de lumină.',
    use: 'Pe noptieră sau pe o comodă, unde vrei o formă liniștită.',
    photoAlt: 'Lampă Wave pe soclu Galet alb cu inel champagne',
    defaults: { base: 'galet', color: 'alb', ring: 'champagne' }, images: img('img/wave-seara-640.webp', 'img/wave-seara-1160.webp', 'img/wave-zi-640.webp', 'img/wave-zi-1160.webp')
  },
  {
    id: 'twist', name: 'Twist', shade: 'twist', price: null,
    short: '14 nervuri ascuțite, într-o spirală de 180°.',
    long: 'Cea mai grafică formă din colecție: 14 nervuri cu muchie fină, răsucite pe jumătate de tură de la soclu până sus.',
    off: 'Muchiile trasează diagonale fine de lumină și umbră.',
    on: 'Spirala rămâne vizibilă ca un șir de benzi luminoase.',
    use: 'Pe un birou sau pe un raft, lângă obiecte cu linii drepte.',
    photoAlt: 'Lampă Twist pe soclu Monolit negru cu linie de lumină',
    defaults: { base: 'monolit', color: 'negru', ring: 'lumina' }, images: img('img/twist-seara-640.webp', 'img/twist-seara-1160.webp', 'img/twist-zi-640.webp', 'img/twist-zi-1160.webp')
  },
  {
    id: 'ribbed', name: 'Ribbed', shade: 'ribbed', price: null,
    short: '36 de nervuri fine, pe o siluetă de vază.',
    long: 'Un profil de vază: se strânge puțin deasupra soclului și se lărgește spre partea de sus. Cele 36 de nervuri verticale dau textură și când lampa e stinsă.',
    off: 'Nervurile fac o textură regulată, ca o țesătură.',
    on: 'Lumina se așază în dungi verticale, mai calme decât la Twist.',
    use: 'Într-un living sau pe o consolă, unde vrei un obiect de privit.',
    photoAlt: 'Lampă Ribbed pe soclu Monolit negru cu linie de lumină',
    defaults: { base: 'monolit', color: 'negru', ring: 'lumina' }, images: img('img/ribbed-seara-640.webp', 'img/ribbed-seara-1160.webp', 'img/ribbed-zi-640.webp', 'img/ribbed-zi-1160.webp')
  }
];

export const byId = (list, id) => list.find((x) => x.id === id);

// Pendants (lustre): sphere shades hung from a ready-made, CE-marked E27 cord set. Shapes in lampa/lustra.py.
// Prices are not set yet: `price: null` shows "Preț la lansare".
// Written out in full (no templates) so tools/build_standalone.py can find and inline every image.
export const PENDANT_IMAGES = {
  trio: {
    thumb: 'img/lustra-trio-zi-640.webp',
    day: { src: 'img/lustra-trio-zi-1160.webp', srcset: 'img/lustra-trio-zi-640.webp 640w, img/lustra-trio-zi-1160.webp 1160w' },
    night: { src: 'img/lustra-trio-seara-1160.webp', srcset: 'img/lustra-trio-seara-640.webp 640w, img/lustra-trio-seara-1160.webp 1160w' }
  },
  twist: {
    thumb: 'img/lustra-twist-zi-640.webp',
    day: { src: 'img/lustra-twist-zi-1160.webp', srcset: 'img/lustra-twist-zi-640.webp 640w, img/lustra-twist-zi-1160.webp 1160w' },
    night: { src: 'img/lustra-twist-seara-1160.webp', srcset: 'img/lustra-twist-seara-640.webp 640w, img/lustra-twist-seara-1160.webp 1160w' }
  },
  ribbed: {
    thumb: 'img/lustra-ribbed-zi-640.webp',
    day: { src: 'img/lustra-ribbed-zi-1160.webp', srcset: 'img/lustra-ribbed-zi-640.webp 640w, img/lustra-ribbed-zi-1160.webp 1160w' },
    night: { src: 'img/lustra-ribbed-seara-1160.webp', srcset: 'img/lustra-ribbed-seara-640.webp 640w, img/lustra-ribbed-seara-1160.webp 1160w' }
  },
  wave: {
    thumb: 'img/lustra-wave-zi-640.webp',
    day: { src: 'img/lustra-wave-zi-1160.webp', srcset: 'img/lustra-wave-zi-640.webp 640w, img/lustra-wave-zi-1160.webp 1160w' },
    night: { src: 'img/lustra-wave-seara-1160.webp', srcset: 'img/lustra-wave-seara-640.webp 640w, img/lustra-wave-seara-1160.webp 1160w' }
  }
};

export const SHADES = [
  { id: 'twist', name: 'Twist', note: '22 de nervuri ascuțite, în spirală.' },
  { id: 'ribbed', name: 'Ribbed', note: '40 de nervuri verticale, fine.' },
  { id: 'wave', name: 'Wave', note: 'Nervuri care se unduiesc pe înălțime.' }
];

export const COLLARS = [
  { id: 'champagne', name: 'Champagne', hex: '#C9AE7C' },
  { id: 'alb', name: 'Alb', hex: '#ECE8E1' },
  { id: 'negru', name: 'Negru', hex: '#1F1E1D' }
];

export const PENDANTS = [
  {
    id: 'sfera', name: 'Sfera', lamps: 1, price: null,
    short: 'O sferă de 20 cm, cu textura la alegere.',
    long: 'O sferă printată 3D, de aproximativ 20 cm, deschisă jos ca lumina să cadă și pe masă. Ziua textura prinde lumina din cameră; seara abajurul se aprinde cald, iar nervurile apar în tonuri diferite.',
    defaults: { shades: ['twist'], collar: 'champagne' }
  },
  {
    id: 'trio', name: 'Trio', lamps: 3, price: null,
    short: 'Trei sfere pe o rozetă rotundă, la înălțimi diferite.',
    long: 'Trei sfere de aproximativ 20 cm, fiecare cu textura ei, agățate de o rozetă rotundă de 23 cm. Lungimea fiecărui cablu se potrivește la montaj, ca să alegi tu cum cad. Sferele sunt mai late decât distanța dintre cabluri, așa că atârnă mereu la înălțimi diferite.',
    defaults: { shades: ['ribbed', 'twist', 'wave'], collar: 'champagne' }
  }
];

// The cards on the page, in order: a pendant with a preset, or a table lamp from PRODUCTS.
export const CARDS = [
  { kind: 'pendant', product: 'trio', shades: ['ribbed', 'twist', 'wave'], name: 'Trio', sub: 'Lustră · 3 sfere', images: PENDANT_IMAGES.trio, alt: 'lustra Trio cu trei sfere Ribbed, Twist și Wave, ziua, cu umbra unei ferestre pe perete' },
  { kind: 'pendant', product: 'sfera', shades: ['twist'], name: 'Sfera', sub: 'Twist', images: PENDANT_IMAGES.twist, alt: 'lustra Sfera Twist, ziua' },
  { kind: 'lamp', product: 'litofanie', name: 'Litofanie', sub: 'Lampă de masă · cu fotografia ta' },
  { kind: 'pendant', product: 'sfera', shades: ['ribbed'], name: 'Sfera', sub: 'Ribbed', images: PENDANT_IMAGES.ribbed, alt: 'lustra Sfera Ribbed, ziua' },
  { kind: 'pendant', product: 'sfera', shades: ['wave'], name: 'Sfera', sub: 'Wave', images: PENDANT_IMAGES.wave, alt: 'lustra Sfera Wave, ziua' },
  { kind: 'lamp', product: 'wave', name: 'Wave', sub: 'Lampă de masă' },
  { kind: 'lamp', product: 'twist', name: 'Twist', sub: 'Lampă de masă' },
  { kind: 'lamp', product: 'ribbed', name: 'Ribbed', sub: 'Lampă de masă' }
];

export const PENDANT_SPECS = [
  ['Dimensiuni', 'Sfera: Ø aprox. 20,5 cm, înaltă aprox. 17 cm. Rozeta: Ø 12 cm (o lampă) sau Ø 23 cm (Trio).'],
  ['Lumină', 'Dulie E27: alegi tu becul, cald sau neutru, inclusiv un bec smart. Doar becuri LED; recomandăm cel mult 9 W.'],
  ['Montaj', 'Se montează pe un kit de suspensie cu marcaj CE: cablu textil, dulie și traversă de tavan. Racordarea la rețea o face un electrician autorizat. Lungimea cablului se potrivește la montaj.'],
  ['Material', 'PLA printat 3D, cu pereți de 1,6 mm. De aproape se văd liniile fine ale straturilor.'],
  ['Stadiu', 'Lustrele sunt în prototip. Imaginile sunt randări, nu fotografii.']
];
