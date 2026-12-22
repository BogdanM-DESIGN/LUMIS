> **Skill-uri pentru Claude:** [ghid de instalare și utilizare](docs/skills/README.md) · [pachet pentru Claude.ai](livrare/LUMIS-skills-Claude.zip?raw=true). Instrucțiunile proiectului sunt în [CLAUDE.md](CLAUDE.md). Pentru video în Claude Code: `python tools/install_video_skills.py`.

# LUMIS

Lămpi decorative printate 3D: site de prezentare cu configurator și fișierele pentru lampa reală, din aceeași sursă.

## Ce e nou: casa la amurg (`redesign/light`, 22 decembrie 2026)

- Pagina e o casă seara: tragi de șnur și se aprinde lampa, apoi treci prin camere derulând. Fiecare lampă aprinsă rămâne aprinsă, iar la final vezi casa din stradă.
- Toate imaginile sunt randate din nou, cu lămpile din fișierele CAD, în camere cu mobilă și texturi scanate CC0 ([surse](LUMIS/CREDITS.md)). Rămân randări: lista de fotografii reale de făcut e în [`LUMIS/docs/FOTOGRAFII.md`](LUMIS/docs/FOTOGRAFII.md).
- Laborator de lumină: schimbi lampa, o tragi în sus sau în jos, îi reglezi intensitatea și temperatura.
- Catalogul, configuratorul 3D, coșul și linkurile directe funcționează ca înainte.
- Designul anterior, luminos, e pe `main`: `git checkout main`.

## Versiunea luminoasă: lustre (`claude/lumis-v4`, 21 decembrie 2026)

- Lustre LUMIS: sferele Twist, Ribbed și Wave (Ø 20,5 cm) și Trio (3 sfere pe o rozetă). Fișiere de print în `LUMIS/lampa/print/lustra/`, generate de `LUMIS/lampa/lustra.py`; ghid în `LUMIS/lampa/GHID-LUSTRA.md`. Nimic nu a fost printat.
- Site refăcut în stil luminos: carduri mari cu „Personalizează”, filtre, configurator 3D pentru lustre (compoziție, abajur pe fiecare lampă, înălțimi, inel), secțiunea zi/seară și „Făcută în România”.
- Randările lustrelor se refac cu `LUMIS/tools/randari_lustre.py` (aceeași geometrie ca fișierele de print).

## Versiunea anterioară (21 decembrie 2026, `claude/lumis-v3`)

- Litofania arată o familie pe plajă în loc de munți: pe site, în randări și în configuratorul 3D.
- „Vezi poza ta pe lampă”: vizitatorul își încarcă fotografia direct din prima pagină și o vede imediat pe lampă, în 3D.
- Secțiune nouă „Un cadou care se aprinde” și eticheta „Cu fotografia ta” pe Litofanie.
- Piese de test mici în `LUMIS/lampa/print/teste/` (baioneta abajur + soclu, litofanie plată): printează-le înaintea pieselor mari. Detalii în `LUMIS/lampa/GHID-PRINT.md`.

**Stadiu: prelansare.** Nu există prețuri, firmă, plată sau fotografii ale produselor fabricate. Toate imaginile sunt randări digitale, iar site-ul spune asta. Nicio piesă nu a fost încă printată.

## Ce e aici

| Cale | Ce conține |
|---|---|
| [`LUMIS/`](LUMIS/) | **sursa principală**: site-ul, generatorul de piese, fișierele de print, testele și documentația. Începe cu [`LUMIS/README.md`](LUMIS/README.md). |
| [`LUMIS/lampa/`](LUMIS/lampa/) | lampa reală: `spec.json` (dimensiunile), generatorul, fișierele 3MF gata de print și [ghidul de print și asamblare](LUMIS/lampa/GHID-PRINT.md) |
| [`LUMIS/VERIFICARE.md`](LUMIS/VERIFICARE.md) | ce a fost verificat și ce nu |
| [`LUMIS/docs/`](LUMIS/docs/) | lista de fotografii reale de făcut, ciornele juridice (de verificat de un avocat) și randările soclurilor |
| `LUMIS-deschide.html` | tot site-ul într-un singur fișier, pentru prezentare: se deschide cu dublu-clic într-un browser |
| [`PREDARE-CHATGPT.md`](PREDARE-CHATGPT.md) | context și reguli pentru analiza făcută de ChatGPT |
| [`PROMPT-PENTRU-CLAUDE.md`](PROMPT-PENTRU-CLAUDE.md) | brieful de rafinare a site-ului |
| `imagini-noi-master/`, `original/` | imaginile master și pachetul inițial, păstrate pentru referință |

## Istoric și propuneri

- **Auditul și propunerea ChatGPT/Codex din 26 octombrie 2026** (ramura [`codex/lumis-audit-design-2026-10-26`](https://github.com/BogdanM-DESIGN/LUMIS/tree/codex/lumis-audit-design-2026-10-26/propuneri/chatgpt-2026-10-26)): corecțiile tehnice, designul cu Manrope, textele, imaginile noi și testele de regresie sunt integrate în `LUMIS/`, după verificare. Ce s-a preluat și ce s-a ajustat e descris în PR.
- `actualizari/claude-2026-10-26/` și `livrare/`: copia pachetului trimis pentru analiza ChatGPT, păstrată pentru istoric. Sursa curentă e `LUMIS/`.
- `original/` și `imagini-noi-master/`: pachetul inițial și imaginile lui master.

## Rulare și teste

```
cd LUMIS
python3 -m http.server 8080          # site-ul, la http://localhost:8080
node --test tests/*.test.mjs         # 22 de teste: coș, linkuri, potrivirea formelor site / piese
node tests/browser-smoke.cjs         # 22 de verificări în Chromium (necesită Playwright)
python tests/audit-regressions.py URL # 6 regresii în browser (Playwright pentru Python)
python lampa/generate.py             # regenerează piesele (necesită trimesh, manifold3d, shapely)
python lampa/overhang.py             # pante de print și pereți
python lampa/fit.py                  # lampa asamblată în calculator, cu LED, cablu și șuruburi
```

## Cum lucrăm

- **Claude:** programare, design, piesele lămpii.
- **ChatGPT:** cerințe, analiză și verificarea rezultatelor.
- **Proprietarul:** decizii, print de test și aprobarea finală.

Fiecare etapă vine ca **pull request draft**, pe care proprietarul îl verifică înainte de unirea în `main`. Observațiile se scriu ca comentarii la PR sau ca issue.
