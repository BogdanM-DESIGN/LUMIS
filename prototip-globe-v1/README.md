# LUMIS Globe, prototipul 1

Glob alb cu 72 de falduri fine răsucite, într-un soclu jos cu marginea înclinată, care urcă spre dreapta. Făcut pe 24 decembrie 2026, pentru Bambu Lab P2S cu duză de 0,4 mm.

**Nimic nu a fost printat încă.** Imaginile sunt randări, nu fotografii. Potrivirea pieselor este calculată.

![Lampa aprinsă](pictures/globe_on.jpg)

## Ce printezi

Printează în ordinea asta. Setările sunt deja în proiecte: le deschizi în Bambu Studio, alegi placa și apeși Slice.

| Pas | Fișier | Ce conține | Material | Timp și cantitate estimate |
|---|---|---|---|---|
| 1 | [`print/LUMIS_globe_v1_bulb_holder_PETG.3mf`](print/LUMIS_globe_v1_bulb_holder_PETG.3mf) | suportul de bec | PETG | 1 h, 22 g |
| 2 | [`print/LUMIS_globe_v1_white_black_FAST.3mf`](print/LUMIS_globe_v1_white_black_FAST.3mf) | 3 plăci: abajur alb, soclu negru, placa de jos neagră | PLA alb și negru | abajur 13 h, 242 g; soclu 3 h 30, 133 g; placă 1 h 25, 33 g |

- Suportul de bec se printează primul, ca să verifici dacă intră dulia ta. Dacă nu intră, nu printa încă restul.
- FAST are straturi de 0,20 mm și e bun pentru prima probă.
- [`LUMIS_globe_v1_white_black_QUALITY.3mf`](print/LUMIS_globe_v1_white_black_QUALITY.3mf) are straturi de 0,16 mm și e mai lent: abajurul durează cam 22 h.
- [`LUMIS_globe_v1_base_wood.3mf`](print/LUMIS_globe_v1_base_wood.3mf) are soclul și placa de jos în PLA cu lemn, ca în imagine. Îl folosești după ce proba iese bine.
- `print/stl/` are aceleași piese ca STL, fără setări.

Timpii și cantitățile sunt estimați cu PrusaSlicer, la vitezele din profilurile Bambu. Bambu Studio îți arată cifrele lui, care pot fi diferite.

Setări importante, deja puse:

- **Abajur:** 4 pereți Arachne, umplere 100%, brim de 5 mm, fără suporturi.
- **Soclu:** 3 pereți, umplere 15%, suporturi doar de pe masă. Ele stau în golul de dedesubt și nu ating partea vizibilă.
- **Placa de jos:** se printează întoarsă, cu locașurile șuruburilor în sus.

![Piesele](pictures/parts.jpg)

## Ce cumperi

- Cablu gata făcut, cu dulie E14, întrerupător și ștecher. Dulia are cel mult 28,5 mm lățime și cam 56 mm înălțime, iar cablul cel mult 6,5 mm grosime.
- Bec LED E14 mat, glob de 45 mm, **cel mult 4 W**. Niciodată halogen sau incandescent.
- 3 șuruburi M3 × 20 (placă, soclu, abajur) și 3 șuruburi M3 × 6 (suportul de bec).
- 2 coliere de plastic, late de cel mult 3,6 mm.
- 4 picioare de pâslă sau cauciuc, de cel puțin 3 mm. Sunt obligatorii: pe sub lampă intră aerul care răcește becul.

## Asamblare

![Secțiune](pictures/section.png)

Lampa stă scoasă din priză până la final. Cablul nu se taie și nu se desface.

1. Pune dulia în suportul de bec, cu cablul prin partea deschisă. Strânge sus un colier, în șanț.
2. Prinde suportul pe placa de jos cu cele 3 șuruburi scurte, cu partea deschisă spre fantele pentru colier.
3. Întinde cablul între fante și prinde-l cu al doilea colier. Dacă tragi de cablu, dulia nu trebuie să se miște.
4. Înșurubează becul.
5. Așază abajurul în soclu, cu cele 3 găuri peste găurile soclului.
6. Coboară soclul cu abajurul peste bec, cu cablul în canalul din spate. Pune cele 3 șuruburi lungi pe dedesubt și strânge-le ușor.
7. Lipește picioarele de pâslă pe marginea soclului, fără să acoperi găurile de aer.

Ca să schimbi becul, scoți lampa din priză și desfaci cele 3 șuruburi lungi.

## Prima pornire: test de 4 ore

PLA începe să se înmoaie pe la 55–60 °C, iar căldura din lampă nu a fost măsurată. Stai lângă lampă tot timpul testului.

1. Măsoară temperatura camerei, apoi aprinde lampa.
2. Măsoară la 15, 30 și 60 de minute, apoi din oră în oră, până la 4 ore. Scoate lampa din priză înainte să pui mâna înăuntru.
3. Puncte de măsurare: suportul lângă dulie, interiorul abajurului la nivelul becului, marginea de sus a abajurului, soclul în interior și cablul la ieșire.
4. **Oprește testul** dacă o piesă din PLA trece de 45 °C, dacă suportul din PETG trece de 60 °C, dacă miroase a ars sau dacă ceva se deformează.

Lampa este un prototip. Nu este certificată și nu e pregătită de vânzare.

## Verificat și neverificat

- **Calculat:** toate piesele sunt închise și nu se lovesc între ele. Abajurul intră în soclu, iar soclul trece peste bec. De la bec la abajur sunt 75 mm. Rezultatele sunt în [`source/checks.txt`](source/checks.txt).
- **Feliat:** toate piesele, cu PrusaSlicer, fără erori. Proiectele nu au fost deschise încă în Bambu Studio.
- **Nemăsurat:** printarea, potrivirea reală, dulia ta, lumina și căldura.

## Mărimi

Înălțime 214 mm, lățime cel mult 219 mm, gura abajurului 116 mm. Peretele abajurului are de la 0,9 la 2,3 mm. Lampa cântărește cam 500 g (calculat).

## Refacere din cod

```
python3 source/globe_parts.py                  # piesele STL și verificările (numpy, scipy, trimesh, manifold3d)
python3 source/bambu_projects.py <BambuStudio>/resources/profiles/BBL    # proiectele 3MF
python3 source/section_drawing.py              # desenul în secțiune (matplotlib)
python3 source/globe_picture.py <LUMIS/tools/blender din ramura redesign/light> <folder> 1200 56   # randările
```

Toate dimensiunile sunt la începutul fișierelor `source/globe_shape.py` și `source/globe_parts.py`.
