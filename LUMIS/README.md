# LUMIS

Site de prezentare și configurator pentru lămpile LUMIS (Litofanie, Wave, Twist, Ribbed). Site static, fără server, fără analytics și fără servicii externe.

## Structură

```
index.html              pagina (funcționează și fără JavaScript)
css/casa.css            tot stilul, cu variabile la început
data/catalog.js         singurul loc pentru produse, opțiuni, prețuri, imagini și texte de produs
foto/                   fotografiile randate: camere (lat și telefon), catalog, laborator; foto.json le descrie
js/casa/                casa la amurg: app.js pornește tot; plates.js reaprinde fotografiile (WebGL 2, fără biblioteci);
                        rooms.js întrerupătoarele și lumina de pe text; cord.js șnurul; walk.js derularea;
                        lab.js laboratorul de lumină; dimmer.js reglajul din antet; stills.js varianta fără WebGL
js/main.js, lustra.js   colecție, fișele de produs, coș
js/photo-view.js        poza „în casă” din fișa de produs
js/cart.js, links.js    coșul și linkurile directe (funcții pure, testate)
js/studio.js, pendant-studio.js, litho.js   modelul 3D configurabil și fotografia clientului (doar în browser)
vendor/                 motion.min.js (GSAP, Lenis) și three.module.min.js (doar pentru modelul 3D din fișe)
tools/blender/          studioul foto: foto.py + camere.py + decor.py + developare.py + strat.py
tools/prerender.mjs     scrie cardurile din catalog în index.html
tests/                  teste
docs/FOTOGRAFII.md      ce fotografii reale trebuie făcute ca să înlocuiască randările
CREDITS.md              sursele și licențele
docs/legal/             ciorne de termeni, confidențialitate, livrare și retur: de verificat de un avocat
VERIFICARE.md           ce a fost verificat și ce nu
lampa/                  lampa reală: spec.json, generatorul de piese, litofania, fișierele 3MF, ghidul de print
netlify.toml            antete și cache pentru publicare
```

## Rulare locală

Modulele JavaScript nu pornesc din `file://`, deci e nevoie de un server local:

```
cd LUMIS
python3 -m http.server 8080
# deschide http://localhost:8080          (?no3d arată varianta fără WebGL)
```

După ce schimbi produse sau imagini în `data/catalog.js`: `node tools/prerender.mjs`.

## Fotografiile

Se fac cu Blender ca modul Python (`pip install bpy OpenEXR opencv-python-headless pillow`), pe procesor:

```
python tools/blender/foto.py --measure sfera-twist,sfera-ribbed,sfera-wave,masa-twist,masa-ribbed,masa-wave,litofanie
python tools/blender/foto.py salon --size 960 --samples 24      # probă rapidă
tools/blender/lot.sh                                            # toate, la mărimea finală (câteva ore)
python tools/blender/foto.py salon --develop                    # doar expunerea și culoarea, fără randare
```

Modelele scanate CC0 stau despachetate în `tools/blender/out/cc0/` (nu sunt în Git; sursele sunt în `CREDITS.md`).
Lămpile vin mereu din `lampa/geom.py` și `lampa/lustra.py`: nu se modifică forma, culoarea sau finisajul lor în poze.

## Teste

```
node --test tests/*.test.mjs        # coșul, linkurile, potrivirea formelor site / piese printate, fără dependențe
node tests/browser-smoke.cjs        # verificări în Chromium; necesită Playwright (npm i -D playwright)
python tests/audit-regressions.py http://127.0.0.1:8080   # regresii: fotografie întârziată, linkuri, limite foto
python tests/lamp-audit.py          # orientarea EXIF a litofaniei, controlul negativ pentru punți
```

Testele Python cer Playwright pentru Python și Pillow; `CHROMIUM_PATH` poate indica un Chromium local. `lampa/overhang.py` iese cu codul 2 dacă o punte e mai lungă de 12 mm: piesa trebuie privită în slicer, nu e neapărat greșită.

```
```

## Ce se completează înainte de lansare

- Prețuri: `price` în `data/catalog.js` (acum `null`, pagina afișează „Preț la lansare”).
- Datele firmei, livrarea, termenii, confidențialitatea, returul: există doar ca ciorne în `docs/legal/`, nevalidate juridic și nelegate încă din pagină. Nu publica site-ul pentru vânzare până nu sunt verificate și completate.
- Plata: butonul „Finalizează comanda” e dezactivat intenționat. Când alegi procesatorul (de ex. Stripe, Shopify sau WooCommerce), integrarea se face separat. Până atunci, clientul poate copia selecția și v-o poate trimite.

## Publicare (Netlify)

1. Trage folderul `LUMIS/` în https://app.netlify.com/drop sau conectează repository-ul, cu directorul de publicare `LUMIS`.
2. `netlify.toml` setează antetele de securitate și cache-ul. Politica CSP permite doar resursele proprii (`'self'`), plus `blob:` și `data:` pentru fotografia procesată local.
3. Merge la fel pe orice găzduire statică (Vercel, Cloudflare Pages, GitHub Pages). Pe celelalte, antetele trebuie copiate în configurația lor.

## Export autonom

`python3 tools/build_standalone.py` creează `../LUMIS-deschide.html`: un singur fișier, cu imaginile, fonturile și codul incluse, care se deschide direct prin dublu-clic. E doar pentru prezentare. Sursa rămâne acest folder.

## Linkuri directe

Fiecare lampă are un link: `…/#lampa/wave` deschide foaia cu configurația standard, iar `…/#lampa/ribbed/con/champagne/lumina` deschide exact configurația aleasă. Butonul „Copiază linkul” din foaie copiază linkul configurației curente. Linkul conține doar codurile din catalog, niciodată fotografia.

## Note despre imagini și modelul 3D

- Toate imaginile sunt randări digitale, nu fotografii ale produselor fabricate. Pagina spune asta în colecție, în fișele de produs și în textele alternative.
- Fiecare imagine are două versiuni din exact același unghi, „stins” și „aprins”. Diferența dintre ele e lumina lămpii: din ea se fac reglajul de intensitate și căldura luminii. Nu înlocui o versiune fără cealaltă.
- Configuratorul 3D și piesele de printat vin din aceeași sursă: `lampa/spec.json`. `lampa/generate.py` scrie fișierele 3MF și `data/lamp-spec.js`; `tests/geometry.test.mjs` verifică faptul că site-ul și piesele au aceleași raze. Lumina din configurator e o ilustrare, nu o simulare fotometrică.
- Ghidul de print, componentele și asamblarea: `lampa/GHID-PRINT.md`.
