# LUMIS Globe, varianta care se printează mai repede

Aceeași formă pe dinafară ca [prototipul 1](../prototip-globe-v1/README.md), alt interior la abajur și la soclu. Fișierele prototipului 1 nu sunt schimbate.

**Nimic nu a fost printat încă.** Imaginea este o randare, iar timpii sunt estimați de Bambu Studio 2.9.2.

![Comparație](pictures/fast_vs_v1.jpg)

| Piesă | Prototipul 1 | Varianta rapidă |
|---|---|---|
| Abajur alb | 13 h 27, 238 g | 4 h 28, 180 g |
| Soclu negru | 3 h 57, 145 g | circa 2 h 40 (de verificat în Bambu Studio) |
| Placa de jos, neagră | 1 h 27, 35 g | 42 min, 28 g |

Suportul de bec rămâne cel din prototipul 1 (PETG, 1 h 24) și se printează primul, ca să verifici dulia.

## Ce s-a schimbat

- **Abajur:** la prototipul 1 interiorul e neted, deci peretele are între 0,9 și 2,3 mm la fiecare fald, iar imprimanta se oprește de circa 141.000 de ori ca să umple golurile subțiri. Acum interiorul urmează faldurile și peretele are mereu două linii (0,84 mm în văi, circa 1,3 mm pe creste). Rămân circa 3.900 de opriri.
- **Soclu:** peretele de sub margine e mai subțire, pe partea ascunsă. Doi pereți în loc de trei. Teșitura de pe masă e mai mică, ca să nu mai apară suport pe marginea vizibilă.
- **Placa de jos:** straturi de 0,28 mm și umplere 20%, pentru că nu se vede.

## Ce pierzi

- Aprinsă, lampa e mai luminoasă, iar dungile faldurilor sunt mai slabe: contrast calculat 1,6:1 față de 3,0:1.
- Abajurul e mai subțire, deci mai puțin rigid.
- Liniile abajurului au între 0,41 și 0,68 mm, late pentru duza de 0,4. Doar o printare arată cum ies.
- Căldura nu a fost măsurată. Rămân valabile becul LED de cel mult 4 W și testul de 4 ore din ghidul prototipului 1.

## Refacere din cod

```
python3 source/globe_fast.py       # piesele STL și verificările, în source/checks.txt
python3 source/fast_project.py     # proiectul 3MF
```
