# LUMIS Twist V1: ghid pentru primul prototip

22 decembrie 2026

Printează întâi cele două piese de test, circa 2 ore. Lampa întreagă cere încă aproximativ 12 ore și jumătate, 155 g de PLA alb și 110 g de PLA negru. Nicio piesă nu a fost încă printată, deci timpii și greutățile sunt estimări.

![Lampa Twist V1, stinsă ziua și aprinsă seara](imagini/previzualizare.jpg)

Imaginile sunt randări făcute din fișierele de print, nu fotografii.

## Descarcă

- **[Tot pachetul, într-o arhivă](../livrare/LUMIS_Twist_V1.zip?raw=true)**: proiectele Bambu Studio cu setările incluse, piesele STL, fișierul Blender, scriptul și acest ghid în PDF.
- Sau descarci doar ce printezi acum, din [`proiecte_bambu`](proiecte_bambu/). Începe cu [`1-test-guler-alb.3mf`](proiecte_bambu/1-test-guler-alb.3mf?raw=true) și [`2-test-soclu-negru.3mf`](proiecte_bambu/2-test-soclu-negru.3mf?raw=true).

Fișierul `LUMIS_Twist_V1.blend` e doar în arhivă. Scriptul `LUMIS_Twist_V1.py` îl poate reface în Blender 4.2 sau mai nou, dacă folderul `source_stl` rămâne lângă el. `proiecte_bambu.py` reface proiectele după o schimbare a pieselor.

## Ordinea printurilor

Printezi în ordinea din tabel și treci mai departe doar dacă piesa îndeplinește regula din ultima coloană.

| Proiect Bambu Studio | Piese | Culoare | Timp estimat | Filament estimat | Treci mai departe dacă |
| --- | --- | --- | --- | --- | --- |
| `1-test-guler-alb.3mf` | gulerul de test | alb | 40 min | 13 g | se desprinde fără să se rupă |
| `2-test-soclu-negru.3mf` | soclul de test | negru | 1 h 15 min | 30 g | cele două piese de test se blochează una în alta |
| `3-abajur-alb.3mf` | abajurul | alb | 4 h 40 min | 76 g | peretele e continuu, fără găuri, și abajurul intră în piesa de test neagră |
| `4-interior-alb.3mf` | stâlpul, difuzorul, inelul | alb | 3 h 25 min | 77 g | stâlpul și difuzorul stau drepte pe masă |
| `5-soclu-negru.3mf` | soclul, capacul de jos | negru | 4 h 25 min | 107 g | capacul intră în soclu fără forță |

**Cum probezi îmbinarea:** ții gulerul alb rotit puțin spre stânga, îl cobori în piesa neagră și îl rotești spre dreapta, privit de sus. La capăt trebuie să cadă cam 0,5 mm și să rămână blocat când îl ridici ușor. Ca să-l scoți, îl ridici puțin și îl rotești spre stânga.

- **Prea strâns:** în scriptul Blender pui `COLLAR_SHRINK = 0.10` și rulezi din nou.
- **Prea larg:** pui `COLLAR_SHRINK = -0.10`.
- După schimbare printezi din nou doar gulerul de test. Soclul rămâne la fel. În proiect dai clic dreapta pe piesă, alegi **Replace with STL** și fișierul nou, iar setările rămân.

## Bambu Studio, pas cu pas

Setările sunt deja în proiectele `.3mf`, făcute pentru Bambu Lab P2S cu duză de 0,4 mm. Nu ai nevoie de AMS: fiecare proiect are o singură culoare.

1. Deschizi proiectul cu dublu-clic. Dacă Bambu Studio întreabă, alegi **Open as project**, nu „Import geometry only”, altfel se pierd setările.
2. Verifici că sus scrie **Bambu Lab P2S 0.4 nozzle**. Dacă profilul nu apare, actualizezi Bambu Studio.
3. Alegi filamentul pe care îl ai. Proiectul e pus pe Bambu PLA Basic; pentru PLA Matte sau altă marcă îl schimbi din listă, iar restul setărilor rămân.
4. Verifici placa: proiectul e pus pe **Textured PEI Plate**. Dacă folosești alta, o schimbi.
5. Apeși **Slice plate**, te uiți în previzualizare la locurile de mai jos, apoi printezi.

Piesele sunt deja așezate corect, deci nu le roti și nu apăsa Auto orient.

Setările din proiecte, ca să le poți verifica sau pune de mână peste fișierele STL:

| Piesa | Profil | Wall loops | Wall generator | Seam position | Brim type | Brim width |
| --- | --- | --- | --- | --- | --- | --- |
| Abajur, guler de test | 0.16mm High Quality | 2 | Arachne | Back | Outer brim only | 6 mm |
| Stâlp, difuzor, inel | 0.20mm High Quality | 2 | Arachne | Back | Outer brim only | 5 mm |
| Soclu, capac de jos, soclu de test | 0.20mm High Quality | 3 | Classic | Back | Auto | implicit |

Restul e ca în profilul oficial: umplere 15% gyroid, fără suporturi, perete exterior la 60 mm/s, duză 220 °C, pat 55 °C.

**Seam position: Back** e setarea cea mai importantă la abajur. Varianta implicită, Aligned, urmează nervura și duce cusătura în jurul lămpii, până în față.

**Ce verifici în previzualizare:**

- Abajurul, între 20 și 170 mm: două linii lipite, fără spațiu între ele.
- Abajurul, între 5 și 9 mm: canalele au tavanul în pantă și nicio linie nu pornește din gol.
- Cusătura abajurului: rămâne pe spate, în partea de sus a plăcii.
- Capacul de jos, primele straturi: singurele punți sunt la cele patru locașuri rotunde, de 10 mm, și la șuruburi.

## Ce cumperi

Pentru o lampă îți trebuie:

- [ ] Bandă LED de 5 V cu mufă USB, alb cald (2700–3000 K), lată de 8 mm, lungă de 50 cm, 60 LED/m, grosime cel mult 2,6 mm
- [ ] Încărcător USB de 5 V, minimum 1 A
- [ ] 3 șuruburi pentru plastic, 3 × 8 mm, cu capul de cel mult 5,6 mm
- [ ] Colier de plastic îngust, de 2,5 mm
- [ ] Lipici instant, câteva picături
- [ ] 4 picioare de pâslă autoadezive, Ø 10 mm
- [ ] Opțional: circa 170 g de alice de oțel, ca greutate în soclu

Cablul benzii trebuie să aibă cel mult 4 mm grosime. Altfel nu încape sub soclu.

## Asamblare

Aprinzi banda înainte să închizi lampa, la pasul 4. Așa nu desfaci totul dacă un LED nu merge.

![Lampa tăiată la jumătate, cu piesele numite](imagini/sectiune.jpg)

Desenul arată lampa tăiată la jumătate, cu spatele în dreapta. Difuzorul e albastru și inelul auriu doar ca să se distingă.

1. Pui stâlpul alb pe inelul din mijlocul capacului negru. Îl rotești până când capătul de jos al nervurii ajunge lângă canalul pentru cablu, apoi îl fixezi cu două picături de lipici.
2. Lipești banda LED chiar deasupra nervurii, de jos în sus, cu mufa în jos. Spre vârf turele sunt mai dese intenționat.
3. Cobori cablul pe lângă stâlp și îl așezi în canal. Strângi colierul pe cablu, în dreptul locașului lat, și tai capătul. Colierul oprește cablul dacă cineva trage de el.
4. Conectezi banda la încărcător și verifici că toate LED-urile se aprind. Apoi o scoți din priză.
5. Opțional: pui alicele în tava rotundă și le fixezi cu lipici.
6. Cobori difuzorul peste stâlp, cu decupajul deasupra cablului, până intră în șanț.
7. Lipești inelul alb în locașul din partea de sus a soclului.
8. Cobori soclul peste difuzor, potrivești cele trei găuri și strângi șuruburile cu mâna. Cablul iese prin spate, pe sub soclu.
9. Lipești picioarele de pâslă în cele patru locașuri.
10. Pui abajurul rotit puțin spre stânga, îl cobori și îl rotești spre dreapta până cade în locaș.

Abajurul intră în trei poziții. Alege-o pe cea în care cusătura ajunge deasupra cablului.

## Prima pornire

Stai lângă lampă toată prima oră și n-o lăsa aprinsă nesupravegheată până nu știi cât se încălzește. PLA-ul începe să se înmoaie pe la 55–60 °C, iar temperatura din lampă nu a fost măsurată.

| Moment | Ce măsori sau verifici |
| --- | --- |
| La pornire | temperatura camerei, lumina, mirosul |
| 15 minute | partea de sus a difuzorului și abajurul în dreptul LED-urilor |
| 30 de minute | aceleași locuri |
| 60 de minute | aceleași locuri, plus stâlpul, după ce ai scos lampa din priză |

O scoți imediat din priză dacă miroase a plastic, dacă o piesă se înmoaie sau dacă ceva trece de 45 °C. Pragul de 45 °C e o limită prudentă aleasă pentru prototip, nu o normă. Testul acesta nu înlocuiește verificările cerute înainte de vânzare.

## Cum judeci lampa

O privești stinsă, ziua, lângă o fereastră, apoi aprinsă, seara, de la 30 cm și de la 2 m. Faci pentru V2 aceste poze, fără bliț:

- [ ] toată lampa, stinsă, ziua
- [ ] toată lampa, aprinsă, seara, din același loc
- [ ] marginea de sus, de aproape
- [ ] cusătura, din spate
- [ ] îmbinarea dintre abajur și soclu
- [ ] orice defect de print

Completezi apoi tabelul:

| Întrebare | Răspuns |
| --- | --- |
| Îmbinarea: strânsă, bună sau largă? |  |
| Se văd punctele LED prin abajur? De la ce distanță? |  |
| Lumina e egală de jos până sus? |  |
| Nervurile se văd bine cu lampa aprinsă? |  |
| Marginea de sus arată finisată? |  |
| Soclul e stabil sau prea ușor? |  |
| Temperatura maximă după 60 de minute (°C) |  |
| Timpul real de print, pe plăci |  |
| Greutatea reală, alb și negru (g) |  |
| Ce ai schimba prima dată? |  |

## Ce s-a schimbat față de varianta veche

Două piese rămân identice, soclul și inelul, deci celelalte abajururi LUMIS se potrivesc în continuare pe soclu.

| Piesa | Problema | Înainte | Acum |
| --- | --- | --- | --- |
| Îmbinarea abajurului | trei porțiuni se printau în aer | tavan drept de 22 mm | tavan în pantă de 45°, sprijinit pe perete |
| Îmbinarea abajurului | banda de sub canal se putea rupe | 1,4 mm, prinsă doar la un capăt | 2,9 mm, prinsă pe toată lungimea |
| Blocarea abajurului | nimic nu îl ținea la capătul rotirii | fără oprire | cade 0,5 mm și se blochează |
| Marginea de sus | tăietură subțire | 0,9 mm | bandă netedă de 6 mm, groasă de 1,6 mm, rotunjită |
| Nervurile | se pierdeau când lampa era aprinsă | adâncime 3,7 mm | adâncime 6,5 mm |
| Peretele abajurului | grosimea nu era un număr întreg de linii | 0,90 mm | 0,82 mm, exact două linii |
| Stâlpul LED | scund și negru, absorbea lumina | 112 mm, negru, parte din capac | 188 mm, alb, piesă separată |
| Difuzorul | prea aproape de LED-uri | Ø 46 mm, până la 116 mm | Ø 56 mm, până la 192 mm |
| Capacul de jos | locașul șurubului ieșea prin margine | Ø 112 mm | Ø 114,4 mm |
| Cablul | nimic nu prelua tragerea | canal liber | locaș pentru colier |

Capacul mai mare face linia de umbră de sub soclu mai puțin adâncă: 1,4 mm în loc de 2,6 mm.

![Îmbinarea dintre abajur și soclu, înainte și acum](imagini/imbinare.png)

Îmbinarea văzută din lateral: abajurul e bej, soclul e negru.

![Varianta veche și V1, aprinse](imagini/vechi-nou.jpg)

În simulare, jumătatea de sus a abajurului ajunge la circa 80% din lumina maximă, față de circa 20% înainte. Prin abajur iese cu aproximativ 75% mai multă lumină. Valorile depind de filamentul real.

## Ce e verificat și ce nu

Toate cele 65 de verificări automate au trecut, dar numai în calculator.

**Verificat:**

- Scriptul rulează în Blender 4.2 și 5.2 și dă aceleași fișiere STL.
- Fiecare piesă e închisă, dintr-o singură bucată, și încape pe P2S. Un al doilea program a confirmat asta.
- Nicio porțiune din abajur nu pornește din gol. Același test găsește defectul de 22 mm din varianta veche.
- Piesele nu se ating unde nu trebuie, nici montate, nici în timpul rotirii.
- Proiectele au fost citite cu codul Bambu Studio 2.9 care deschide fișierele: profilurile oficiale P2S sunt recunoscute, iar setările ajung la locul lor.
- Piesele au fost feliate în PrusaSlicer, cu vitezele și temperaturile din profilul oficial P2S. **Aplicația Bambu Studio nu a fost pornită**, deci timpii ei vor fi diferiți.

**Rămâne de aflat din print:**

- cât de strânsă e îmbinarea reală
- cât se încălzește lampa
- cât de egală e lumina cu banda LED cumpărată
- dacă abajurul înalt de 184 mm se printează fără vibrații vizibile
