# LUMIS pillow lamp, vertical

**Pe scurt:** lampă de masă din patru perne albe mate, cu textură fină de puncte, pe un soclu din PLA cu lemn. Folosește un bec LED mic E14. Nimic nu a fost printat încă.

Made on 2026-12-24. Pictures are computer renders, not photos.

![The lamp by day and in the evening](imagini/1_lampa.jpg)

## Colours
| Part | Filament |
|---|---|
| Shade, top pillow, bulb holder | Bambu PLA Matte, Ivory White |
| Base, bottom plate | Bambu PLA Wood, Black Walnut |
| Thin line between them | Bambu PLA Wood, White Oak |

## Files
| Path | What it is |
|---|---|
| `lumis-lampa-perna_v001.blend` | Blender 5.3 file with the real separate parts, in real size, with light and camera |
| `print/*.3mf` | One file per printed part, already turned the way it prints. Only the shapes, without slicer settings |
| `source/` | Python scripts that build everything: `blender -b --factory-startup --python source/save.py` |
| `imagini/` | The lamp, and all parts taken apart |

## Main sizes
About 173 x 173 mm and 253 mm high. Each pillow is 44 mm high, with 120 dots around. The white wall is 0.8 mm at the dots and 2 mm between them. Every part fits the 256 mm bed of a Bambu Lab P2S.

## Print time, calculated by Bambu Studio
P2S, 0.4 mm nozzle, 0.20 mm Standard, Bambu's own filament presets.

| Part | Time | Filament | Note |
|---|---|---|---|
| Base | 3 h 03 | 108 g | no support |
| Bottom plate | 1 h 09 | 44 g | no support |
| Light line | 0 h 29 | 11 g | no support |
| Bulb holder | 0 h 45 | 21 g | no support |
| Shade | 11 h 31 | 208 g | no support, two walls, 4 mm brim |
| Top pillow | 13 h 38 | 202 g with support | tree support inside, two walls, 4 mm brim |

Together about 30 h 35 and 593 g, of which about 429 g white. The shade and the top pillow were calculated from a lighter copy of the mesh. No settings were tuned for speed yet.

## Parts to buy
- Ready-made E14 cable with socket, switch and plug. Socket up to 27.6 mm wide, cable up to 6.5 mm.
- Frosted E14 LED globe, 45 mm, 2.5 to 3 W. Never a halogen or incandescent bulb.
- Screws: 4 x M3 x 12 (feet), 4 x M3 x 10 (shade), 3 x M3 x 6 (bulb holder). 1 cable tie, 4 felt pads of 10 mm.

## Assembly
1. Put the light line and the shade on the base and fasten them from below with the four M3 x 10 screws.
2. Screw the bulb holder to the bottom plate with the three M3 x 6 screws. Push the socket in from the open side, with the cable, and close it with the cable tie.
3. Put in the bulb. Lower the base and shade over it, with the cable in the notch at the back.
4. Fasten the plate with the four M3 x 12 screws through the feet, then stick on the felt pads.
5. Set the top pillow on the shade. It only rests there, so it lifts off when the bulb needs changing. Unplug the lamp first.

## Checked and not checked
- Calculated: the parts do not run into each other, the bulb stays at least 49 mm away from the white shade, walls are 0.8 mm or thicker, and Bambu Studio slices every part.
- Not tested: nothing is printed, and the heat is not measured. The socket size is assumed. PLA starts to soften at about 55 to 60 °C, so the first use needs someone nearby for about 4 hours.
