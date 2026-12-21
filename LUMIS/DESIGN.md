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
  (`js/pendant-geometry.js`, `js/geometry.js`). Every lamp in the house is generated from this geometry.
- **Photos:** none of printed lamps yet. Everything is a render and is labelled so.
- **Cart and "checkout":** `js/cart.js` (localStorage) and the cart dialog, which exports the selection as text for a
  pre-launch request. There is no payment and none is added. Product sheets are dialogs with a direct link
  (`#lampa/...`); these URLs keep working.
- **No backend** in this repository; nothing server-side is touched.

## Concept

One continuous house at blue hour, drawn on a fixed full-window canvas behind real HTML. Each LUMIS lamp lights its
room and the page: the headline, the header and a warm pool on the page follow the lamp's projected position.

## Palette (taken from the rooms)

| token | hex | use |
|---|---|---|
| `--night` | `#070B16` | page ground, outside at night |
| `--dusk` | `#0C1324` | panels |
| `--dim` | `#A3B2D3` | text before the lamp is on (8:1 on `--dusk`) |
| `--dim-2` | `#8494B8` | secondary text (5.6:1) |
| `--lit` | `#FFEBCC` | text in lamplight |
| `--brass` | `#D2A964` | details, focus on dark |
| plaster | `#356B56` bottle green (hero), ochre and oxblood (later rooms) | rooms only |

## Type

- **Fraunces** (variable, OFL, self-hosted, Latin + Latin Extended: true ș ț with comma below), optical size 144,
  weight ~320, SOFT 60, for display. Large enough for light to travel across the letters.
- **Instrument Sans** (variable, OFL, self-hosted) for text and controls.
- **Bodoni Moda** stays for the LUMIS wordmark only.

## Rooms (in walking order)

All in one Blender file (`tools/blender/casa.py`), real scale, four rooms in a row joined by doorways.

| k | id | room | lamp | link |
|---|---|---|---|---|
| 0 | `salon` | living room, bottle-green plaster, sideboard, French window | Sfera Twist with a pull cord | pendants |
| 1 | `masa` | dining room, ochre plaster, oak table | Lustra Trio | `trio` |
| 2 | `pat` | bedroom, oxblood plaster, linen bed | Twist table lamp | `twist` |
| 3 | `citit` | reading corner, ink-blue plaster, armchair, books | Litofanie | `litofanie` |
| 4 | `afara` | the house from the garden, at night | the four rooms, as the visitor left them | collection |

After the walk: the light lab (`#lumina`, inside the third-to-fourth room break), the collection, the photo lamp,
the workshop, the finale.

## Light

Baked with Cycles, light only, for a **white** lamp: `dusk` (sky only) and `lamp` (that room's lamp only), plus
`albedo` and `normal`. `tools/blender/export_house.py` denoises the two light bakes (OpenImageDenoise, guided by
albedo and normals), multiplies them by the albedo and writes 8-bit WebP with a linear scale in `scene/house.json`.
The browser adds them: `dusk + lamp × level × colour(K)`. So one bake serves every brightness and temperature.

Live light, with real shadows, exists only where something moves: the hero pendant (it swings when the cord is
pulled) and the light lab. Bloom and light shafts are restrained; ambient occlusion is in the bakes.

**Not used, and why:** GLB with Meshopt and KTX2 textures. Their decoders are WebAssembly in workers, which the
site's strict security policy (`script-src 'self'`) and the one-file version do not allow. Geometry is quantised
buffers in JSON instead; maps are WebP with a half-size tier for phones.

## Files

- `js/casa/app.js` starts everything; `house.js` is the renderer; `rooms.js` the switches and the light on the page;
  `cord.js`, `walk.js`, `dimmer.js`, `lab.js` one interaction each; `stills.js` the version without WebGL.
- `data/scenes.json`: the camera path, three versions (portrait, laptop, ultrawide), Blender coordinates.
- `tools/posters.py`: pictures of each room, taken from the live scene, used before 3D loads and without WebGL or JS.
- `tools/blender/catalog.py`: the catalogue pictures, unlit and lit, same camera.
- Address switches for checking: `?webgl` (skip WebGPU), `?no3d` (pictures only).

## Motion rules

- One signature moment: the cord. The lamp warms 1800 → 2700 K in about a second and the light front crosses the
  headline. If nobody touches the cord for 4 s, the lamp comes on by itself.
- In the other rooms the lamp comes on after 1.3 s if the visitor has not used its switch. Lit lamps stay lit.
- No fade-up on every section, no marquees, no cursor followers, no particles.
- Reduced motion: no swing, no camera flight (crossfades instead), lamps switch without a ramp.
- Nothing flashes: lamps ramp, never strobe.
- Lenis softens only a mouse wheel; never on touch or with reduced motion. The page scroll is never captured.
