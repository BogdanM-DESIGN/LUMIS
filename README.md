> **Skill-uri pentru Claude:** [ghid de instalare și utilizare](docs/skills/README.md) · [pachet pentru Claude.ai](livrare/LUMIS-skills-Claude.zip?raw=true). Instrucțiunile proiectului sunt în [CLAUDE.md](CLAUDE.md). Pentru video în Claude Code: `python tools/install_video_skills.py`.

# LUMIS

Lămpi decorative printate 3D: site de prezentare cu configurator și fișierele pentru lampa reală, din aceeași sursă.

## Primul prototip: Twist V1 (`claude/lumis-twist-v1`, 22 decembrie 2026)

- **[Descarcă tot pachetul](livrare/LUMIS_Twist_V1.zip?raw=true)** (47 MB): proiecte Bambu Studio pentru P2S cu setările incluse, piesele STL, fișierul Blender și ghidul în PDF.
- [Ghidul și piesele, una câte una](prototip-v1-twist/). Se printează întâi `1-test-guler-alb.3mf` și `2-test-soclu-negru.3mf`.
- Nimic nu a fost printat încă: timpii, greutățile și lumina sunt calculate.

## Ce e nou: lustre și design luminos (`claude/lumis-v4`, 21 decembrie 2026)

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
| [`prototip-v1-twist/`](prototip-v1-twist/) | primul prototip: veioza Twist refăcută pentru print, cu ghid și script Blender |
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
node --test tests/*.test.mjs         # 19 teste: coș, linkuri, potrivirea formelor site / piese
node tests/browser-smoke.cjs         # 14 verificări în Chromium (necesită Playwright)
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
