# Ce a fost verificat și ce nu

Actualizat: 22 decembrie 2026.

## Verificat automat, la fiecare rulare

- `node --test tests/*.test.mjs` (19 teste): coșul (îmbinare, limite, date corupte, export fără date personale); potrivirea razelor între site și piesele printate (aceleași eșantioane din `lampa/generate.py`); linkurile directe (dus-întors, coduri necunoscute, linkuri stricate).
- `node tests/browser-smoke.cjs` (14 verificări, Chromium headless, cu politica CSP din `netlify.toml`): imaginile din colecție se văd; aprinderea din secțiunea zi/seară are histerezis; previzualizarea 3D pornește la fiecare deschidere; coșul se păstrează după reîncărcare și ignoră datele corupte; linkurile directe deschid configurația corectă și se șterg la închidere; rotița mouse-ului are inerție, touchpad-ul rămâne nativ; turul automat nu mai există, iar linkurile din meniu aduc titlul secțiunii sub bara de navigare; o fotografie încărcată dispare după închiderea fișei și nu apare în localStorage; butoanele, etichetele și meniul folosesc Manrope, titlurile Bodoni; nicio eroare în pagină și nicio cerere eșuată.
- `python lampa/overhang.py`: nicio piesă nu are pante peste 45° care să ceară suporturi, în orientarea din fișiere.
- Tot `lampa/overhang.py`: nimic din interiorul soclului nu iese prin peretele exterior. Verificarea a fost adăugată după ce randarea a arătat o adâncitură: bosajele pentru șuruburi ieșeau cu până la 2 mm prin perete, la baza corpului, pe toate cele trei socluri. Problema e reparată, iar acum e 0,00 mm.
- `lampa/generate.py`: fiecare piesă e un solid închis (watertight).
- Exportul autonom `LUMIS-deschide.html`, deschis din `file://` în Chromium: pagina, fonturile, colecția, Atelierul și modelul 3D se încarcă, fără erori.

- `python lampa/fit.py`: lampa asamblată în calculator, pentru fiecare soclu, cu componentele cumpărate modelate după dimensiunile tipice (bandă LED de 2,6 mm grosime, cablu Ø3,8 mm, șuruburi M3 × 8 cu cap Ø5,6 mm): nicio coliziune, iar șuruburile prind 6,4 mm în bosaje. Testul a fost verificat și invers: o bandă de 5 mm sau un șurub de 12 mm sunt semnalate ca probleme.

- `python tests/audit-regressions.py` (6 regresii, scrise de Codex în auditul din 26 octombrie): o fotografie decodată după închiderea fișei nu reapare; un link schimbat cu fișa deschisă păstrează noul model și linkul; un `close` întârziat nu distruge fișa redeschisă; importul 3D întârziat nu pornește pe un canvas detașat; fișierele de alt tip sau peste 12 MB sunt respinse înainte de decodare; controalele 3D nu acoperă nota la 360, 390 și 768 px.
- `python tests/lamp-audit.py` (2 teste): litofania aplică orientarea EXIF înainte de alegerea așezării; o punte lungă (disc Ø90 pe stâlp Ø10) e semnalată pentru revizuire.
- `lampa/overhang.py` verifică și cel mai subțire perete de lângă inel (minimum 0,8 mm). Înainte de corectură era 0,20 mm pe toate soclurile; acum e 0,85 mm (Galet), 3,65 mm (Monolit), 1,21 mm (Con). Punțile: cea mai lungă are 6,9 mm (locașurile din capac).
- Perechile de imagini zi/seară din colecție sunt aliniate la cel mult 1 px, deci trecerea la hover nu sare.

## Casa la amurg (22 decembrie 2026, `redesign/light`)

**Imaginile.** Toate sunt randări Blender Cycles, nu fotografii. Lămpile vin din `lampa/geom.py` și `lampa/lustra.py`, adică din aceleași forme care se printează. Fiecare cameră are două stări, stinsă și aprinsă, din același cadru. Au fost privite la 100% și refăcute unde aveau defecte (obiecte care pluteau, colțuri de ramă, lămpi ascunse după tocul ferestrei). Lumina abajururilor e **calculată** din grosimea peretelui printat, nu măsurată pe o lampă.

**Verificat în Chromium headless, cu WebGL 2 prin software:**

- `node --test tests/*.test.mjs` 22/22; `tests/browser-smoke.cjs` 22 de verificări, fără erori în pagină și fără cereri eșuate; `tests/audit-regressions.py` 6/6.
- Capturi la 390 × 844, 1440 × 900 și 2560 × 1080, în repaus, la mijlocul animațiilor și la final.
- Contrastul fiecărui text de peste fotografii, măsurat pe pixelii din spate, cu lampa aprinsă și stinsă, la cele trei mărimi: peste tot cel puțin AA (4,5:1, respectiv 3:1 la titluri).
- axe-core (WCAG 2.0–2.2 A și AA) pe pagină, pe fișele de produs și pe coș: nicio abatere.
- Doar cu tastatura: șnurul, întrerupătoarele, laboratorul, colecția, fișa, „Adaugă în coș”, coșul, Escape înapoi la cardul de unde ai plecat.
- Drumul până la ultimul pas dinainte de comandă. „Finalizează comanda” rămâne dezactivat intenționat; nu s-a trimis nicio comandă.
- Deplasarea elementelor la încărcare (CLS): 0,0003 pe telefon, 0,0002 pe laptop. Când pagina stă pe loc și lampa nu se mai leagănă, nu se mai desenează nimic. LCP și INP pe o conexiune și un telefon reale **nu** au fost măsurate.
- `LUMIS-deschide.html`, deschis din `file://`: pornește complet, fără erori.
- Fără WebGL (`?no3d`), fără JavaScript și cu „mișcare redusă”: pagina rămâne completă.

**Nu a fost verificat:** cadrele pe secundă pe un telefon sau laptop real (mediul de test nu are placă video, deci orice cifră de aici ar fi înșelătoare); Safari pe iPhone și Mac; Firefox; cititoare de ecran reale; culoarea pe un ecran calibrat.

## Lustre și design luminos (21 decembrie 2026, `claude/lumis-v4`)

- Geometria sferelor (`lampa/lustra.py`): solide închise, dintr-o bucată. Calculat, nu feliat: pereții de lângă deschideri se înclină ~54° de la verticală; deplasarea maximă pe strat de 0,2 mm e 0,39–0,44 mm la un perete de 1,6 mm. Trebuie confirmat în Bambu Studio și cu `test-sfera-margine.3mf`. **Nimic nu a fost printat.** Temperatura cu bec LED nu a fost măsurată.
- Texturile din configuratorul 3D (`js/pendant-geometry.js`) sunt comparate cu cele din Python pe 120 de puncte (`tests/geometry.test.mjs`).
- Toate imaginile lustrelor sunt randări (three.js, `tools/randari-lustre.html`), etichetate ca atare.
- Teste după modificări: `node --test` 22/22, `tests/browser-smoke.cjs` 15/15 (actualizat pentru noul design: filtre, coș cu lustre, antet), `tests/audit-regressions.py` 6/6, `tests/lamp-audit.py` 2/2. Exportul `LUMIS-deschide.html` verificat din file://.

## Actualizarea din 21 decembrie 2026

- Imaginea-exemplu a litofaniei a fost întâi o familie desenată din siluete (înlocuită tot pe 21 decembrie: arăta artificial); acum e fotografia CC0 a unei pisici, `lampa/mostra/pisica.png`, în locul peisajului montan. A fost pusă pe abajur în randările Litofanie (zi și seară), camera de seară și panorama de deschidere (desktop și telefon) de `lampa/mostra/randari.py`. Randările originale sunt păstrate în `lampa/mostra/originale/`. **Rămân randări**, etichetate ca atare.
- Butonul „Vezi poza ta pe lampă” (deschidere, personalizare, secțiunea de cadou) deschide Litofania și alegerea fotografiei în același click. Verificat în Chromium headless la 1440 × 900 și 390 × 844: fotografia aleasă apare pe lampa 3D, fără erori în pagină.
- `node --test` (toate trec), `tests/browser-smoke.cjs` (14/14), `tests/audit-regressions.py` (6/6), `tests/lamp-audit.py` (2/2) au fost rulate după modificări.
- Piese de test noi (`lampa/teste.py` → `lampa/print/teste/`): gulerul abajurului și partea de sus a soclului Monolit, tăiate din aceeași geometrie, plus o litofanie plată. Sunt solide închise, dintr-o singură bucată. **Nu au fost printate.**

## Verificat o dată, manual, în acest proiect

- Capturi la lățimi simulate de 390, 768, 1280 și 1440 px. **Simulate, nu pe telefoane sau tablete reale.**
- Știfturile baionetei cad în canale; inelul de sprijin are 5,4 mm.

## Nu a fost verificat

- **Nicio piesă nu a fost printată.** Toleranța baionetei, a buzei de centrare și a găurilor pentru șuruburi trebuie confirmate cu un print de test (`lampa/GHID-PRINT.md`, pasul 1).
- Cum arată și cât de uniform luminează lampa reală; contrastul real al litofaniei.
- Încălzirea LED-ului după funcționare îndelungată.
- Componentele reale: am modelat dimensiuni tipice, nu o bandă, un cablu sau șuruburi anume. Măsoară-le pe cele cumpărate (grosimea benzii cu LED-uri, diametrul cablului, diametrul capului de șurub).
- Safari pe iPhone/Mac, Firefox, cititoare de ecran reale (VoiceOver, TalkBack, NVDA). Structura ARIA a fost scrisă pentru ele, dar nu a fost ascultată.
- Performanța pe telefoane slabe.
- Textele juridice din `docs/legal/`: sunt ciorne, **nu au fost verificate de un avocat**.
- Randările sunt ilustrații. Culoarea filamentelor reale poate diferi.
