// node tools/prerender.mjs  ->  writes the collection cards into index.html, so they exist without JavaScript.
import { readFileSync, writeFileSync } from 'node:fs';
import { cardsHtml } from '../js/cards.js';
const file = new URL('../index.html', import.meta.url);
const html = readFileSync(file, 'utf8');
const out = html.replace(/<!-- cards:start -->[\s\S]*<!-- cards:end -->/, `<!-- cards:start -->\n${cardsHtml()}\n<!-- cards:end -->`);
if (out === html && !html.includes('class="card"')) throw new Error('markers not found');
writeFileSync(file, out);
console.log('cards:', (out.match(/<li class="card"/g) || []).length);
