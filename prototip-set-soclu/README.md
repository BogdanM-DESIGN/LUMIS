# LUMIS lamps on one walnut base

**Pe scurt:** celelalte 9 lămpi LUMIS, refăcute în stilul [lămpilor Pernă](https://github.com/BogdanM-DESIGN/LUMIS/tree/claude/lumis-lampa-perna/prototip-lampa-perna): același soclu din PLA cu lemn, cu patru piciorușe, linia subțire deschisă la culoare pe marginea de sus și textura de puncte pe abajurul alb. Folosesc un bec LED mic E14. Fișierele lămpilor originale nu sunt schimbate. Nimic nu a fost printat încă.

Made on 2026-12-24. Pictures are computer renders, not photos.

![All nine lamps, in the evening and by day](imagini/00_all_lamps.jpg)

## The lamps
| Lamp | Folder in `lampi/` | Height | Widest | Base | Bulb to shade | Picture |
|---|---|---|---|---|---|---|
| Wave | `wave` | 224 mm | 128 mm | A | 26 mm | [see](imagini/01_wave.jpg) |
| Twist | `twist` | 224 mm | 128 mm | A | 28 mm | [see](imagini/02_twist.jpg) |
| Ribbed | `ribbed` | 224 mm | 128 mm | A | 31 mm | [see](imagini/03_ribbed.jpg) |
| Litofanie | `litofanie` | 224 mm | 128 mm | A | 29 mm | [see](imagini/04_litofanie.jpg) |
| Twist with cap (v008) | `twist-cap` | 263 mm | 128 mm | A | 24 mm | [see](imagini/05_twist-cap.jpg) |
| Globe | `globe` | 252 mm | 217 mm | C | 74 mm | [see](imagini/06_globe.jpg) |
| Sphere Wave | `sphere-wave` | 204 mm | about 208 mm | B | about 66 mm | [see](imagini/07_sphere-wave.jpg) |
| Sphere Twist | `sphere-twist` | 204 mm | about 208 mm | B | about 66 mm | [see](imagini/08_sphere-twist.jpg) |
| Sphere Ribbed | `sphere-ribbed` | 204 mm | about 208 mm | B | about 66 mm | [see](imagini/09_sphere-ribbed.jpg) |

Lamps with the same letter share the same base, plate and light line, so their shades can be swapped. The bulb holder is the same for all nine. [Trio](imagini/10_trio.jpg) is the three spheres as a set.

## Colours
| Part | Filament |
|---|---|
| Shade, bulb holder, fixed part of the cap | Bambu PLA Matte, Ivory White |
| Base, bottom plate, turning part of the cap | Bambu PLA Wood, Black Walnut |
| Thin line between them | Bambu PLA Wood, White Oak |

## Files
| Path | What it is |
|---|---|
| `lampi/NAME/lumis-table-NAME_v001.blend` | Blender 5.3 file with the real separate parts, in real size, with bulb, light and camera |
| `lampi/NAME/print/*.3mf` | One file per printed part, already turned the way it prints. Only the shapes, without slicer settings |
| `source/` | Python scripts that build everything |
| `imagini/` | One page per lamp, plus the whole set and Trio |

To rebuild a lamp: run `python3 source/litho_map.py` once (needs Pillow), then `OUT_DIR=new/ blender -b --factory-startup --python source/save.py -- KIND`. KIND is one of wave, twist, ribbed, litho, swirl, globe, bwave, btwist, bribbed. The script never overwrites a finished lamp file.

## What changed from the originals
- **Light:** a frosted E14 LED globe on a ready-made cable, as in the pillow lamps. The site's table lamps used a USB LED strip.
- **Ribs:** 1.2 to 2 times deeper on Twist, Ribbed, Globe and the spheres, so they still show under the 1.2 mm dots.
- **Spheres:** the hanging lamps became table lamps. The foot opening is 136 mm instead of 110, the top opening 128 mm instead of 104, and there is no cord collar.
- **Litofanie:** the photo relief is on the inside and covers 190 degrees instead of 223. The dots there are 0.6 mm deep. In the evening picture its brightness is calculated from the wall thickness.
- **Twist with cap:** the lowest 23 mm run out into a circle, so it stands on the same base.

## Parts to buy, for each lamp
- Ready-made E14 cable with socket, switch and plug. Socket up to 27.6 mm wide, cable up to 6.5 mm.
- Frosted E14 LED globe, 45 mm, 2.5 to 3 W. Never a halogen or incandescent bulb.
- Screws: 4 x M3 x 12 (feet), 4 x M3 x 10 (shade), 3 x M3 x 6 (bulb holder). 1 cable tie, 4 felt pads of 10 mm.

Assembly is the same as for the [vertical pillow lamp](https://github.com/BogdanM-DESIGN/LUMIS/blob/claude/lumis-lampa-perna/prototip-lampa-perna/README.md#assembly), without its top pillow.

## Checked and not checked
- Calculated: closed meshes, the parts do not run into each other, and the thinnest shade wall is 1.0 mm (0.8 mm on Twist with cap). On Globe and the spheres, small areas near the foot lean more than 56 degrees, up to about 4300 mm² on Sphere Twist. The self-intersection test was skipped on the shades because those meshes are too large for it.
- Not done: slicing, print time, a test print and heat. The bulb is only 24 to 31 mm from the shade on the five slim lamps, so test the heat on one of those first and stay nearby for about 4 hours. PLA starts to soften at about 55 to 60 °C. The socket size is assumed.
