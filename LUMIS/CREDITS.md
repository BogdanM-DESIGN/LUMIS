# Surse și licențe

Tot ce nu e făcut pentru LUMIS și ajunge pe site.

| Ce | Unde | Licență |
|---|---|---|
| three.js r188 (WebGPU, TSL, bloom, god rays) | `vendor/engine.min.js` | MIT, `vendor/three-LICENSE.txt` |
| three.js r160 (configuratoarele din fișele de produs) | `vendor/three.module.min.js` | MIT, `vendor/three-LICENSE.txt` |
| GSAP 3.15 cu ScrollTrigger, Draggable, Inertia, SplitText, Flip | `vendor/motion.min.js` | licența standard GSAP, gratuită inclusiv comercial: https://gsap.com/standard-license |
| Lenis 1.3 | `vendor/motion.min.js` | MIT, © darkroom.engineering |
| Fraunces | `fonts/fraunces-*` | SIL OFL 1.1, `fonts/OFL-Fraunces.txt` |
| Instrument Sans | `fonts/instrument-sans-*` | SIL OFL 1.1, `fonts/OFL-InstrumentSans.txt` |
| Bodoni Moda (doar marca LUMIS) | `fonts/bodoni-*` | SIL OFL 1.1 |
| Fotografia-exemplu de pe Litofanie: pisica „Chelsea”, Stefan van der Walt, din scikit-image | `lampa/mostra/pisica.png`, în randări | CC0 |

**Texturi și HDRI:** niciuna descărcată. Tencuiala, lemnul, inul, sticla, cerul și grădina sunt făcute procedural în
Blender (`tools/blender/piese.py`, `tools/blender/casa.py`). Dacă se adaugă vreodată una, doar CC0 (Poly Haven,
ambientCG), trecută aici cu link.

**Lămpile** vin din geometria proprie LUMIS (`lampa/`). Mobila și camera sunt decor desenat pentru randări și nu sunt
de vânzare.

Unelte folosite la producție, care nu ajung pe site: Blender 5.3 cu Cycles și OpenImageDenoise, esbuild, Pillow.
