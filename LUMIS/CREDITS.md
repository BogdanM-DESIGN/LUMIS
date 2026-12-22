# Surse și licențe

Tot ce nu e făcut pentru LUMIS și ajunge pe site sau în imagini.

## Imagini

Toate fotografiile de pe site sunt **randări** (Blender Cycles), nu fotografii ale unor lămpi fabricate. Lămpile din ele
vin din fișierele CAD LUMIS (`lampa/`), aceleași care se printează. Camerele sunt aranjate din modele și suprafețe
scanate, toate CC0 (domeniu public, folosire comercială permisă):

**Poly Haven** (https://polyhaven.com/license), luate din pachetul npm `fitout-assets` 1.2.0 (CC0-1.0):

| Model sau suprafață | Autori | Sursă |
|---|---|---|
| art.frame-landscape | James Ray Cock | https://polyhaven.com/a/hanging_picture_frame_02 |
| art.frame-portrait | James Ray Cock | https://polyhaven.com/a/hanging_picture_frame_01 |
| bench.painted | Kirill Sannikov | https://polyhaven.com/a/painted_wooden_bench |
| cabinet.wood-modern | Patrik Pangerl | https://polyhaven.com/a/modern_wooden_cabinet |
| chair.arm-classic | Kirill Sannikov | https://polyhaven.com/a/ArmChair_01 |
| chair.dining | James Ray Cock | https://polyhaven.com/a/dining_chair_02 |
| chair.shell-stacking | Ethan Place | https://polyhaven.com/a/SchoolChair_01 |
| decor.books | John Malcolm | https://polyhaven.com/a/book_encyclopedia_set_01 |
| decor.vase-brass | Rico Cilliers | https://polyhaven.com/a/brass_vase_01 |
| decor.vase-ceramic | James Ray Cock | https://polyhaven.com/a/ceramic_vase_01 |
| fabric.boucle | colormass, Rico Cilliers | https://polyhaven.com/a/wool_boucle |
| fabric.linen | colormass, Rico Cilliers | https://polyhaven.com/a/rough_linen |
| floor.carpet-wool | colormass, Rico Cilliers | https://polyhaven.com/a/poly_wool_herringbone |
| floor.concrete | Dimitrios Savva | https://polyhaven.com/a/smooth_concrete_floor |
| floor.oak | Dimitrios Savva | https://polyhaven.com/a/oak_wood_planks |
| floor.oak-herringbone | Jenelle van Heerden, Sergej Majboroda | https://polyhaven.com/a/herringbone_parquet |
| plant.floor-02 | Rico Cilliers | https://polyhaven.com/a/potted_plant_02 |
| plant.floor-tall | Rico Cilliers | https://polyhaven.com/a/potted_plant_01 |
| plant.table | James Ray Cock | https://polyhaven.com/a/potted_plant_04 |
| planter.box-long | James Ray Cock | https://polyhaven.com/a/planter_box_02 |
| shelf.display-oak | James Ray Cock | https://polyhaven.com/a/wooden_display_shelves_01 |
| shelf.steel-frame | James Ray Cock | https://polyhaven.com/a/steel_frame_shelves_02 |
| shelf.steel-modern | Ulan Cabanilla | https://polyhaven.com/a/steel_frame_shelves_03 |
| table.side-low | James Ray Cock | https://polyhaven.com/a/side_table_01 |
| wall.brick-white | Charlotte Baglioni | https://polyhaven.com/a/whitewashed_brick |
| wall.plaster-clay | Amal Kumar | https://polyhaven.com/a/clay_plaster |
| wall.stone | Rob Tuytel | https://polyhaven.com/a/marble_01 |
| wall.walnut | Jenelle van Heerden | https://polyhaven.com/a/walnut_veneer |

**ambientCG** (https://ambientcg.com, CC0), din pachetul npm `aframe-enviropacks` 0.10.0: parchetul `WoodFloor041`.

**Poly Haven HDRI** (CC0), din același pachet: `autumn_hockey` (copacii și lumina de la ferestre, colorate în albastrul
serii) și `winter_lake_01` (fotografia înrămată de pe perete).

**Fotografia-exemplu de pe Litofanie:** pisica „Chelsea”, Stefan van der Walt, din scikit-image, CC0
(`lampa/mostra/pisica.png`).

Restul obiectelor (masa rotundă, masa lungă, fereastra, perdelele, patul, cănile, vasele, ramurile, prizele, fațada)
sunt modelate pentru LUMIS în `tools/blender/decor.py` și `tools/blender/camere.py`. Mobila e decor și nu e de vânzare.

## Cod și fonturi

| Ce | Unde | Licență |
|---|---|---|
| three.js r160 (modelul 3D din fișele de produs) | `vendor/three.module.min.js` | MIT, `vendor/three-LICENSE.txt` |
| GSAP 3.15 cu ScrollTrigger, Draggable, Inertia, SplitText, Flip | `vendor/motion.min.js` | licența standard GSAP, gratuită inclusiv comercial: https://gsap.com/standard-license |
| Lenis 1.3 | `vendor/motion.min.js` | MIT, © darkroom.engineering |
| Fraunces | `fonts/fraunces-*` | SIL OFL 1.1, `fonts/OFL-Fraunces.txt` |
| Instrument Sans | `fonts/instrument-sans-*` | SIL OFL 1.1, `fonts/OFL-InstrumentSans.txt` |
| Bodoni Moda (doar marca LUMIS) | `fonts/bodoni-*` | SIL OFL 1.1 |

Unelte folosite la producție, care nu ajung pe site: Blender 5.3 (Cycles, Open Image Denoise), OpenCV, OpenEXR, Pillow, esbuild.
