# LUMIS · the house at dusk

Design record for the `redesign/light` branch. The previous site (light, shop layout) stays on `main` and
`claude/lumis-v4`.

## What the project is (phase 1 findings)

- **Framework:** none. A static site of vanilla ES modules (`index.html`, `js/`, `css/`, `data/`), served as files.
  Kept. New code lives in `js/casa/`; third-party code is bundled once into `vendor/` by `tools/vendor/build.mjs`
  (no build step at run time).
- **Language and currency:** Romanian only (`lang="ro"`), RON in `data/catalog.js` (`CURRENCY`). Every price is
  `null`, shown as "Preț la lansare". No prices, reviews, awards or certifications are invented.
- **Products** (`data/catalog.js`): pendants — Sfera (Twist, Ribbed, Wave; Ø 20 or 16 cm) and the three-sphere
  Trio; table lamps — Twist, Ribbed, Wave on three bases; Litofanie, a table lamp that carries the customer's photo.
  There are **no wall lamps and no floor lamps**, so the house has one room per category that exists.
- **Models:** the real CAD code (`lampa/lustra.py`, `lampa/geom.py`, `lampa/litofanie.py`), mirrored in JS
  (`js/pendant-geometry.js`, `js/geometry.js`). Every lamp in the pictures is generated from this geometry.
- **Photos:** none of printed lamps yet. Everything is a render and is labelled so.
- **Cart and "checkout":** `js/cart.js` (localStorage) and the cart dialog, which exports the selection as text for a
  pre-launch request. There is no payment and none is added. Product sheets are dialogs with a direct link
  (`#lampa/...`); these URLs keep working.
- **No backend** in this repository; nothing server-side is touched.

## Concept

A house at blue hour, seen in full-window photographs behind real HTML. Every photograph exists twice from the same
camera: lamp off, lamp on. The visitor's switch, the pull cord and the dimmer relight the picture, and the same light
travels over the headline. The lamps light the page.

The first build of this branch was a real-time 3D house (three.js WebGPU, baked lightmaps). It is in the history up to
`d59cec1`. It was replaced when the owner asked that every picture pass as a photograph: path-traced images with
scanned furniture do, real-time rooms on a phone do not.

## Palette (taken from the rooms)

| token | hex | use |
|---|---|---|
| `--night` | `#070B16` | page ground, outside at night |
| `--dusk` | `#0C1324` | panels |
| `--dim` | `#A3B2D3` | text before the lamp is on (8:1 on `--dusk`) |
| `--dim-2` | `#8494B8` | secondary text (5.6:1) |
| `--lit` | `#FFEBCC` | text in lamplight |
| `--brass` | `#D2A964` | details, focus on dark |
| plaster | bottle green `#36554A`, ochre `#80602F`, oxblood `#5E3833`, ink blue `#2F4A6B` | rooms only |

## Type

- **Fraunces** (variable, OFL, self-hosted, Latin + Latin Extended: true ș ț with comma below), optical size 144,
  weight ~320, SOFT 60, for display. Large enough for light to travel across the letters.
- **Instrument Sans** (variable, OFL, self-hosted) for text and controls.
- **Bodoni Moda** stays for the LUMIS wordmark only.

## Photographs

Rendered with Blender Cycles (`tools/blender/`). No photographs of real lamps exist yet; `docs/FOTOGRAFII.md` lists what
to shoot. Rules for every picture:

- The lamp is the CAD mesh that gets printed (`lampa/geom.py`, `lampa/lustra.py`), in the default configuration of its
  product sheet, never retouched. The light that leaves each shade is computed from the real wall and light source.
- 35-85 mm lens, eye or table height, verticals vertical (lens shift), f/2.8-5.6.
- Scanned CC0 furniture, plaster with trowel marks, books, a cup, a socket, a cable. Each room is a different home.
- One grade for the whole set (`developare.py`): AgX film curve, cool shadows, warm lights, slight glare and grain.
- A calm wall for the text. No dark overlay over a photograph.
- Two frames: 2560 x 1440, and a separate 1200 x 2400 composition for phones. AVIF with WebP, several widths.

| k | id | room | lamp |
|---|---|---|---|
| 0 | `salon` | dining corner, bottle-green plaster, round oak table by the window | Sfera Twist, pull cord |
| 1 | `masa` | country kitchen, ochre plaster, long table, mismatched chairs | Lustra Trio |
| 2 | `pat` | small bedroom, oxblood plaster, unmade linen bed | Twist |
| 3 | `citit` | reading corner, ink-blue plaster, old armchair with a wool throw | Litofanie |
| 4 | `noapte` | a brick house from across the street, four windows | the lamps the visitor switched on |

## Relighting in the browser

`js/casa/plates.js`, WebGL 2, no library, one draw call. In linear light: `off + (on - off) x level x colour(K)`. At
level 1 the result is exactly the rendered photograph. A depth map gives a slow lean into the room while scrolling; one
room dissolves into the next with the lit parts staying longest; the last picture pulls back out of the reading corner's
window. In the first room the lamp is also a separate cut-out over a picture taken without it, so it sways when the cord
is pulled.

The light lab (`lab.js`) puts a cut-out lamp and a rendered picture of its light on a photographed plaster wall, through
the same film curve.

## Motion rules

- One signature moment: the cord. The lamp warms 1800 to 2700 K in about a second and the light front crosses the
  headline. If nobody touches the cord for 4 s, the lamp comes on by itself.
- In the other rooms the lamp comes on after 1.3 s if the visitor has not used its switch. Lit lamps stay lit.
- No fade-up on every section, no marquees, no cursor followers, no particles.
- Reduced motion: no sway, no camera moves (crossfades instead), lamps switch without a ramp.
- Nothing flashes: lamps ramp, never strobe.
- Lenis softens only a mouse wheel; never on touch or with reduced motion. The page scroll is never captured.
