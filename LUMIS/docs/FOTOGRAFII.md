# LUMIS: lista de fotografii reale

Site-ul folosește acum doar randări și spune asta în pagină. Când lămpile există fizic, fotografiile de mai jos le pot înlocui pe rând. Fiecare fotografie se folosește doar dacă arată produsul real, fără retușuri care schimbă forma, culoarea sau lumina.

## Reguli comune

- Aparat sau telefon pe trepied, ISO cât mai mic, balans de alb fix **4000 K**, ca toate cadrele să aibă aceeași culoare.
- Format RAW sau cea mai mare calitate JPEG. Livrează originalul: minimum 4000 px pe latura lungă. Exportul pentru site (AVIF și WebP, mai multe lățimi) se face cu `tools/blender/developare.py`.
- Fără oameni, fără obiecte cu marcă, fără documente sau fotografii personale vizibile în cadru.
- Pentru litofanie: o fotografie **a ta** sau una pentru care ai drepturi, niciodată poza unui client fără acordul lui scris.
- Șterge datele GPS (EXIF) înainte de publicare.

## Regula de aur: două cadre identice

Pentru fiecare lampă: **o poză stinsă și una aprinsă, fără să miști trepiedul**. Site-ul trece dintr-una în alta, iar
diferența dintre ele e chiar lumina lămpii: din ea se fac reglajul de intensitate și cel de căldură. Deci:

- trepied, declanșare cu temporizator, focus manual, expunere manuală **aceeași în ambele cadre** (dacă abajurul se arde,
  fă un al treilea cadru, mai închis cu 3 trepte, doar pentru abajur);
- ora albastră: la 20–40 de minute după apus, cu celelalte becuri din casă stinse;
- obiectiv de 35–85 mm (pe telefon: camera 2x sau 3x, nu cea lată); aparatul drept, nu înclinat;
- f/4–f/5,6, ISO cel mult 400.

## 1. Camerele (înlocuiesc `foto/salon-*`, `masa-*`, `pat-*`, `citit-*`)

Câte un cadru lat (minimum 2560 × 1440) și unul înalt, separat, pentru telefon (minimum 1200 × 2400).

| Cameră | Lampa | Unghi | Loc liber pentru text |
|---|---|---|---|
| Colț de luat masa | Sfera Twist Ø20, la 60 cm deasupra mesei | 40 mm, la 2,5 m de lampă, aparatul la 1,25 m | peretele din stânga (lat); sus (telefon) |
| Masă lungă | Trio, în trepte | 40 mm, la 3 m, aparatul la 1,3 m | peretele din stânga; sus |
| Lângă pat | Twist, soclu Monolit negru, linie de lumină | 45 mm, la 2,2 m, aparatul la 0,95 m | peretele de deasupra patului; sus |
| Colț de citit | Litofanie, soclu Galet alb, inel champagne, poza spre aparat | 50 mm, la 2 m, aparatul la 0,9 m | peretele din stânga; sus |
| Casa din stradă | câte o lampă aprinsă în patru ferestre; 5 cadre: toate stinse, apoi câte o fereastră aprinsă | 42 mm, de peste drum, la 12 m | fațada din stânga |

## 2. Catalogul (înlocuiește `foto/c_*-card-*`), 8 lămpi × 2 cadre

Format 4:5, minimum 2400 × 3000. Lampa la mijloc, ceva mai jos de jumătate. 60 mm, la 1,1 m pentru lămpile de masă și la
2,1 m pentru lustre. Fiecare în alt loc din casă, cu 2–3 lucruri de zi cu zi lângă ea. Configurația exact ca în
`data/catalog.js` → `defaults`: Litofanie și Wave pe Galet alb cu inel champagne; Twist și Ribbed pe Monolit negru cu
linie de lumină; lustrele albe, cu inel champagne și cablu negru.

## 3. Laboratorul de lumină (înlocuiește `foto/lab-*`)

Fiecare lampă, la 30 cm în fața unui perete alb mat, fără nimic altceva: un cadru aprins cu lampa, unul cu pata de lumină
de pe perete (lampa ascunsă cu un carton mic), unul cu lampa stinsă.

## 4. Atelier (umple `ATELIER[].photo` din `data/catalog.js`), 3 cadre 4:5

1. Abajurul pe imprimantă, la jumătatea printului, cu straturile vizibile.
2. Soclul întors, cu capacul de jos, înainte de închidere.
3. Mâna care pune abajurul pe soclu (fără inele, ceas sau tatuaje recognoscibile).

## 5. Detalii, pentru fișa de produs

- Straturile printului de aproape, din lateral (macro sau camera de 3x la distanța minimă).
- Marginea de jos a unei sfere aprinse, cu becul.
- Linia de umbră de sub soclu și ieșirea cablului USB.
