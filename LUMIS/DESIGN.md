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

1. **Hero, living room** — bottle-green plaster, dark walnut sideboard, linen, a tall French window to the garden.
   Sfera Twist over a round side table, a pull cord. Live light and shadows.
2. **Dining** — ochre plaster, dark oak table. Lustra Trio. (phase 3)
3. **Bedroom** — oxblood plaster, linen bed, walnut nightstand. Twist table lamp. (phase 3)
4. **Reading corner** — ink-blue plaster, armchair, shelf. Litofanie. (phase 3)
5. **Finale** — the camera leaves through a window; the house at night, the visited rooms glowing. (phase 3)

## Light

Baked in Blender 5.3 (bpy) with Cycles, real scale in metres, light in watts. Per room: `dusk` (sky only) and
`lamp` (that room's lamp only). The browser adds them in linear space: `dusk + lamp × intensity × colour(K)`.
The hero room also has an `albedo` map: its lamp is a live, shadowed point light (it swings when the cord is pulled,
so the shadows sweep), and its baked map holds only the indirect light. Tone mapping is AgX in both Blender and
three.js with the same exposure, so posters and live frames match.

## Cameras

Defined once in `data/scenes.json` (Blender coordinates) and used by both Blender (posters) and the site:
separate shots for portrait phones (aspect < 0.85), laptops and ultrawide (> 2.0). Walk-through cameras follow a
spline between room shots, driven by ScrollTrigger (phase 3).

## Motion rules

- One signature moment: the cord. The lamp warms 1800 → 2700 K in ~1 s, the light front travels across the
  headline. If nobody touches the cord for 4 s, the lamp turns itself on.
- No fade-up on every section, no marquees, no cursor followers, no particles.
- Reduced motion: no swing, no camera moves (crossfades instead), the lamp switches without a ramp.
- Nothing flashes: lamps ramp, never strobe.
- Lenis smooth scrolling only with a mouse and without reduced motion; never on touch.
