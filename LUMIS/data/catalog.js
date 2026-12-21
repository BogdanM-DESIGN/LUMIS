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
    use: 'Pentru cei dragi: copiii, părinții, bunicii, animalul tău de companie sau o zi pe care vrei s-o păstrezi aproape.',
    photoAlt: 'Lampă Litofanie pe soclu Galet alb cu inel champagne, cu fotografia unei pisici în abajur',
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
    thumb: 'img/lustra-trio-living-zi-800.webp',
    day: { src: 'img/lustra-trio-living-zi-1600.webp', srcset: 'img/lustra-trio-living-zi-800.webp 800w, img/lustra-trio-living-zi-1600.webp 1600w' },
    night: { src: 'img/lustra-trio-seara-1160.webp', srcset: 'img/lustra-trio-seara-640.webp 640w, img/lustra-trio-seara-1160.webp 1160w' }
  },
  twist: {
    thumb: 'img/lustra-twist-dormitor-zi-800.webp',
    day: { src: 'img/lustra-twist-dormitor-zi-1600.webp', srcset: 'img/lustra-twist-dormitor-zi-800.webp 800w, img/lustra-twist-dormitor-zi-1600.webp 1600w' },
    night: { src: 'img/lustra-twist-seara-1160.webp', srcset: 'img/lustra-twist-seara-640.webp 640w, img/lustra-twist-seara-1160.webp 1160w' }
  },
  ribbed: {
    thumb: 'img/lustra-ribbed-dining-zi-800.webp',
    day: { src: 'img/lustra-ribbed-dining-zi-1600.webp', srcset: 'img/lustra-ribbed-dining-zi-800.webp 800w, img/lustra-ribbed-dining-zi-1600.webp 1600w' },
    night: { src: 'img/lustra-ribbed-seara-1160.webp', srcset: 'img/lustra-ribbed-seara-640.webp 640w, img/lustra-ribbed-seara-1160.webp 1160w' }
  },
  wave: {
    thumb: 'img/lustra-wave-living-zi-800.webp',
    day: { src: 'img/lustra-wave-living-zi-1600.webp', srcset: 'img/lustra-wave-living-zi-800.webp 800w, img/lustra-wave-living-zi-1600.webp 1600w' },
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

// Pendant options beyond the shape. Shade colours are matte PLA colours; the cord, holder and canopy colours
// are those of the ready-made, CE-marked cord set chosen for production.
export const PSIZES = [
  { id: 'm', name: 'Ø 20 cm', note: 'Pentru masă, living sau un hol înalt.' },
  { id: 's', name: 'Ø 16 cm', note: 'Mai discretă: dormitor, noptieră, colț de citit.' }
];
export const PCOLORS = [
  { id: 'alb', name: 'Alb', hex: '#F1EDE6' },
  { id: 'nisip', name: 'Nisip', hex: '#D9C3A4' },
  { id: 'gri', name: 'Gri piatră', hex: '#B9B5AE' },
  { id: 'teracota', name: 'Teracotă', hex: '#C07A5A' }
];
export const CORDS = [
  { id: 'negru', name: 'Negru', hex: '#161616' },
  { id: 'alb', name: 'Alb', hex: '#ECEAE6' },
  { id: 'bej', name: 'Bej textil', hex: '#C8B79C' }
];
export const CANOPIES = [
  { id: 'alb', name: 'Albă', hex: '#F3F0EB' },
  { id: 'negru', name: 'Neagră', hex: '#1F1E1D' }
];
export const LENGTHS = [
  { id: '150', name: '1,5 m', note: 'Tavan obișnuit, până la ~2,7 m.' },
  { id: '300', name: '3 m', note: 'Tavan înalt sau casa scării.' }
];
export const PENDANT_DEFAULTS = { size: 'm', color: 'alb', cord: 'negru', canopy: 'alb', length: '150' };

export const PENDANTS = [
  {
    id: 'sfera', name: 'Sfera', lamps: 1, price: null,
    short: 'O sferă de 20 cm, cu textura la alegere.',
    long: 'O sferă printată 3D, de 16 sau 20 cm, deschisă jos ca lumina să cadă și pe masă. Ziua textura prinde lumina din cameră; seara abajurul se aprinde cald, iar nervurile apar în tonuri diferite.',
    defaults: { shades: ['twist'], collar: 'champagne' }
  },
  {
    id: 'trio', name: 'Trio', lamps: 3, price: null,
    short: 'Trei sfere pe o rozetă rotundă, la înălțimi diferite.',
    long: 'Trei sfere de 16 sau 20 cm, fiecare cu textura ei, agățate de o rozetă rotundă de 23 cm. Lungimea fiecărui cablu se potrivește la montaj, ca să alegi tu cum cad. Sferele sunt mai late decât distanța dintre cabluri, așa că atârnă mereu la înălțimi diferite.',
    defaults: { shades: ['ribbed', 'twist', 'wave'], collar: 'champagne' }
  }
];

// The cards on the page, in order: a pendant with a preset, or a table lamp from PRODUCTS.
export const CARDS = [
  { kind: 'pendant', product: 'trio', shades: ['ribbed', 'twist', 'wave'], name: 'Trio', sub: 'Lustră · 3 sfere', rooms: ['living', 'dining'], images: PENDANT_IMAGES.trio, alt: 'lustra Trio cu sferele Ribbed, Twist și Wave deasupra unei măsuțe, într-un living cu fereastră spre copaci' },
  { kind: 'pendant', product: 'sfera', shades: ['twist'], name: 'Sfera', sub: 'Twist', rooms: ['dormitor'], images: PENDANT_IMAGES.twist, alt: 'lustra Sfera Twist în fața unor perdele de in luminate de soare' },
  { kind: 'lamp', product: 'litofanie', name: 'Litofanie', sub: 'Lampă de masă · cu fotografia ta', rooms: ['dormitor', 'living'] },
  { kind: 'pendant', product: 'sfera', shades: ['ribbed'], name: 'Sfera', sub: 'Ribbed', rooms: ['dining'], images: PENDANT_IMAGES.ribbed, alt: 'lustra Sfera Ribbed deasupra unei mese de stejar' },
  { kind: 'pendant', product: 'sfera', shades: ['wave'], name: 'Sfera', sub: 'Wave', rooms: ['living'], images: PENDANT_IMAGES.wave, alt: 'lustra Sfera Wave în fața unei ferestre, ziua' },
  { kind: 'lamp', product: 'wave', name: 'Wave', sub: 'Lampă de masă', rooms: ['dormitor', 'living'] },
  { kind: 'lamp', product: 'twist', name: 'Twist', sub: 'Lampă de masă', rooms: ['living'] },
  { kind: 'lamp', product: 'ribbed', name: 'Ribbed', sub: 'Lampă de masă', rooms: ['living', 'dining'] }
];

export const ROOMS = [
  { id: 'living', name: 'Living' },
  { id: 'dining', name: 'Dining' },
  { id: 'dormitor', name: 'Dormitor' }
];

// The same Sfera at night with three kinds of E27 bulb (renders): the bulb is the customer's choice.
export const KELVIN = [
  { id: 'cald', name: 'Cald', k: '2700 K', note: 'Seara, pentru relaxare.', img: { src: 'img/lustra-k2700-1600.webp', srcset: 'img/lustra-k2700-800.webp 800w, img/lustra-k2700-1600.webp 1600w' } },
  { id: 'neutru', name: 'Neutru', k: '4000 K', note: 'Pentru masă și conversații.', img: { src: 'img/lustra-k4000-1600.webp', srcset: 'img/lustra-k4000-800.webp 800w, img/lustra-k4000-1600.webp 1600w' } },
  { id: 'rece', name: 'Rece', k: '5000 K', note: 'Pentru lucru și citit.', img: { src: 'img/lustra-k5000-1600.webp', srcset: 'img/lustra-k5000-800.webp 800w, img/lustra-k5000-1600.webp 1600w' } }
];

export const PENDANT_SPECS = [
  ['Dimensiuni', 'Sfera Ø 20 cm: Ø aprox. 20,5 cm, înaltă aprox. 17 cm. Sfera Ø 16 cm: Ø aprox. 16,5 cm, înaltă aprox. 13,5 cm. Rozeta: Ø 12 cm (o lampă) sau Ø 23 cm (Trio).'],
  ['Culori', 'Abajurul se printează în PLA mat: alb, nisip, gri piatră sau teracotă. Culorile de pe ecran sunt aproximative.'],
  ['Lumină', 'Dulie E27: alegi tu becul, cald sau neutru, inclusiv un bec smart. Doar becuri LED; recomandăm cel mult 9 W.'],
  ['Montaj', 'Se montează pe un kit de suspensie cu marcaj CE: cablu textil, dulie și traversă de tavan. Racordarea la rețea o face un electrician autorizat. Lungimea cablului se potrivește la montaj.'],
  ['Material', 'PLA printat 3D, cu pereți de 1,6 mm. De aproape se văd liniile fine ale straturilor.'],
  ['Stadiu', 'Lustrele sunt în prototip. Imaginile sunt randări, nu fotografii.']
];
