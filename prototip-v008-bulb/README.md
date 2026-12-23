# LUMIS Twist v008, bulb version

**Pe scurt:** lampă de masă cu abajur alb ondulat și răsucit, soclu jos cu marginea înclinată și un capac care se rotește pentru mai multă sau mai puțină lumină. Folosește un bec LED mic E14. Nimic nu a fost printat încă.

Made on 2026-12-23. Pictures are computer renders, not photos.

## Design rules from the owner
- Keep the wavy, twisted white cylinder that glows.
- The base stays low and gentle, with one slanted edge that follows the waves. Final material: wood-filled PLA. The black in the print files is only for the test print.
- Avoid large wood areas, spiky edges, the shade's ribs copied onto the base, and plain rounded, flared, cone or drum bases.
- The cap continues the lamp's own twisted waves to the centre. You turn it by the waves to open or close the light. No flower pattern and no visible button.

## Files
| Path | What it is |
|---|---|
| `lampa-twist_v008.blend` | Blender 5.3 file with the real separate parts, in real size |
| `print/*_FAST.3mf` | Bambu Studio project, P2S, 0.4 mm nozzle, 2 beds. About 4 h 45 white and 2 h 55 black |
| `print/*_QUALITY.3mf` | Same parts with finer layers. About 8 h 30 white and 5 h black |
| `source/` | Python scripts that build the lamp: `blender -b --factory-startup --python source/save8.py` |
| `imagini/` | All parts with names, and the whole lamp |

## Main sizes
Height 262 mm, 18 waves, twist 114 degrees over the height, shade about 109 mm wide with a 0.85 mm wall. The cap gap is 0.2 mm, so both cap parts print in 0.10 mm layers.

## Printed parts
- White: shade, bulb holder, fixed part of the cap.
- Black (test) or wood PLA (final): base, bottom plate, turning part of the cap.

## Parts to buy
- Ready-made E14 cable with socket, switch and plug. Socket 26.5 to 28.5 mm wide, cable up to 6.5 mm.
- Frosted E14 LED bulb, 2.5 to 4 W, globe 45 mm or candle 35 mm. Never a halogen or incandescent bulb.
- 3 screws M3 x 6 (bulb holder), 3 screws M3 x 25 (from below), 2 cable ties. Optional: 2 magnets 6 x 2 mm, felt feet, about 140 g of steel weight.

## Assembly
1. Put the socket in the bulb holder, cable through the open side, and close the top with a cable tie.
2. Screw the holder to the bottom plate with the three short screws. Lay the cable in its channel and tie it.
3. Put in the bulb. Turn the shade into the base from above.
4. Lower the base over the bulb and fasten it with the three long screws from below. Put the cap on top.

To change the bulb, unplug the lamp and remove the three long screws. The bottom comes off with the bulb.

## Checked and not checked
- Calculated: the parts do not collide, the cap turns fully and stops at both ends, and Bambu Studio slices both beds without errors.
- Not tested: nothing is printed, and the heat is not measured. The socket size is assumed. PLA starts to soften at about 55 to 60 °C, so the first use needs someone nearby for about 4 hours.
