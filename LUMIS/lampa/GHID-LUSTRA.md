# Ghid lustre LUMIS (sfere Twist, Ribbed, Wave)

Fișierele sunt în `print/lustra/` și se generează cu `python lampa/lustra.py`. Toate dimensiunile sunt în `spec.json` → `pendant`. **Nimic de aici nu a fost printat încă.** Cifrele din `dimensiuni-lustra.txt` sunt calculate din geometrie, nu din slicer.

## Piese

| Fișier | Ce e | Mărime | Cum se printează |
|---|---|---|---|
| `sfera-twist.3mf`, `sfera-ribbed.3mf`, `sfera-wave.3mf` | abajurul, Ø 205 mm, înalt 169 mm | perete 1,6 mm, margini 2,6 mm | în picioare, pe deschiderea de jos, fără suporturi |
| `sfera-…-16cm.3mf` (3 fișiere) | varianta mică, Ø 165 mm, înaltă 135 mm (calculat); cea mai abruptă zonă ~75–77° față de verticală, puțin mai abruptă decât la sfera mare | ca mai sus | ca mai sus; printează întâi un test de margine |
| `inel-dulie-16cm.3mf` | inelul pentru sfera mică | Ø 86 mm, gaură Ø 42 mm | cu fața plată pe placă |
| `inel-dulie.3mf` | inelul care închide deschiderea de sus și se strânge cu inelul duliei E27 | Ø 107 mm, gaură Ø 42 mm | cu fața plată pe placă |
| `rozeta-1.3mf`, `rozeta-3.3mf` | capacul de tavan pentru 1 sau 3 lămpi | Ø 120 / Ø 230 mm, înalt 30 mm | cu fața pe placă, peretele în sus |
| `test-sfera-margine.3mf` | primii 30 mm ai sferei Twist: zona cea mai abruptă | Ø 175 mm | ca sfera |

## Setări Bambu Studio (P2S, duză 0,4)

- Sfere: strat 0,2 mm, **4 pereți**, umplere 0 % (peretele e plin), fără suporturi, viteza peretelui exterior ~60 mm/s, ventilator 100 % după primele straturi, brim de 5 mm. Filament alb mat sau „ivory”.
- Inel și rozete: strat 0,2 mm, 3 pereți, umplere 15 %. Inelul în filamentul champagne de la lămpile de masă.

## Înainte de prima sferă întreagă

Lângă deschideri, peretele sferei se înclină ~54° față de verticală, mai mult decât cei 45° folosiți la lămpile de masă. La o coajă de 1,6 mm contează cât iese fiecare strat peste cel de dedesubt: calculul dă maximum ~0,44 mm pe strat de 0,2 mm, adică peste 70 % din fiecare linie stă pe cea de sub ea. De obicei asta se printează curat, dar **o confirmă doar previzualizarea din Bambu Studio și inelul de test**:

1. Printează `test-sfera-margine.3mf` (~40 min). Dacă marginea iese curată, fără fire atârnate, printează sfera.
2. Dacă se lasă: mărește `bottom_opening_r` și `top_opening_r` în `spec.json` cu 3–5 mm, rulează `python lampa/lustra.py` și printează din nou inelul de test.

## Partea electrică

Abajurul, inelul și rozeta sunt piese pasive. Partea electrică vine dintr-un **kit de suspensie gata făcut, cu marcaj CE**: cablu textil, dulie E27 cu inel filetat pentru abajur, presetupă M10 și suport (traversă) de tavan cu găuri alungite. Nu modifica și nu reface cablajul kitului.

- Inelul (gaura Ø 42 mm) se prinde între dulie și inelul ei filetat. Verifică diametrul filetului la kitul ales înainte de comandă; dacă diferă, schimbă `collar.socket_hole_d`.
- Rozeta se prinde de traversă cu 2 șuruburi M4 (distanță 64 mm); cablurile trec prin găurile Ø 10,3 mm, fiecare cu presetupa M10 din kit.
- **Doar bec LED** (recomandat ≤ 9 W, alb cald). Un bec cu incandescență încălzește PLA-ul până se deformează.
- Montajul la rețea îl face un electrician autorizat.
- Nu am măsurat temperatura în sferă. Înainte de vânzare: lasă lampa aprinsă 2–3 ore și măsoară temperatura inelului și a sferei lângă bec.

## Ce rămâne de verificat fizic

- Inelul de test și o sferă întreagă: margini, cusătură, timp real de print și greutate.
- Potrivirea inelului pe deschiderea de sus și pe dulia kitului ales.
- Temperatura cu becul LED ales, după câteva ore.
- Cum arată aprinsă: pozele aprinse de pe site sunt randări.
