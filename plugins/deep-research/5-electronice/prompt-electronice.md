# Deep research: electronic parts for LUMIS lamps

You are a lighting electronics engineer who takes small products from prototype to legal sale in the European Union.

**The decision this report must support:** what we buy now for one prototype, what we use for the first 10 lamps and what changes at 100 lamps.

## Project context (as of 22 December 2026)

LUMIS is a small Romanian brand in pre-launch. We design decorative lamps, print them ourselves and assemble them by hand.

- **Table lamps:** Twist, Ribbed and Wave shades on a shared round base, plus a photo lamp (lithophane) made from the customer's picture.
- **Pendants:** printed spheres of 20.5 cm and 16.5 cm in the same three patterns, sold as one sphere or as a group of three.
- **Printer:** Bambu Lab P2S, 0.4 mm nozzle, build volume 256 x 256 x 256 mm, white and black PLA.
- **First prototype:** the Twist V1 table lamp. White shade 115 mm wide and 184 mm tall, wall 0.82 mm, black base 128 mm wide, 5 V USB LED strip of about 3 W inside. Slicer estimate: 12.5 hours, 155 g white and 110 g black.
- **Not done yet:** as of this date no part has been printed and measured. There are no real photos, prices, registered company, sales or customer data. All images are renders.

## Limits set by the design

**Table lamp** (guide: https://github.com/BogdanM-DESIGN/LUMIS/blob/claude/lumis-twist-v1/prototip-v1-twist/README.md)
- The LED strip winds up a white printed post about 38 mm wide and 184 mm tall, under a 56 mm printed diffuser.
- Strip: 5 V with USB plug, 2700 to 3000 K, 8 mm wide, 50 cm long, 60 LEDs per metre, at most 2.6 mm thick including the LEDs.
- Cable: at most 4 mm thick. It leaves through the back of the base and is held by a 2.5 mm cable tie.
- Three screws for plastic, 3 x 8 mm, head at most 5.6 mm wide.

**Pendant** (guide: https://github.com/BogdanM-DESIGN/LUMIS/blob/redesign/light/LUMIS/lampa/GHID-LUSTRA.md)
- We use a ready-made, CE-marked E27 suspension kit and never change its wiring.
- The printed ring has a 42 mm hole and is clamped by the threaded ring of the lamp holder.
- LED bulb of at most 9 W. A licensed electrician does the installation.

## Research questions

1. **Prototype list.** Find three buyable options for every part above, in stock in Romania or with fast EU delivery. Give exact product name, price, measured thickness or data sheet, delivery time and link. Say which fits our limits and which does not.
2. **Light source.** Compare the 2835 strip with COB strip, Bambu Lab LED lamp kits and other low-voltage modules. Look at light output, colour accuracy (CRI), visible dots, thickness, heat, lifetime and price.
3. **Dimming.** Compare a cable switch, cable dimmer, touch sensor and remote. Check flicker, memory after unplugging and ease of assembly.
4. **Smart control.** Is ESP32 with WLED, Zigbee or Matter worth it for a decorative lamp at our stage? Include the effect on cost, support and certification.
5. **Power.** Compare USB-A and USB-C at 5 V, voltage drop, charger included or not, and a rechargeable version with a protected battery pack.
6. **Heat.** From data sheets and published tests, what temperatures should we expect around a 3 W strip inside a closed printed post, and at what temperature does PLA start to deform? Give a measuring plan with sensor points, times and stop limits. Compare PLA with PETG for the post.
7. **Pendant kits.** Find at least three CE-marked E27 kits whose holder ring fits a 42 mm hole. Check the bracket hole spacing against our 64 mm and the M10 cable grips.
8. **Selling legally.** For a USB lamp and for a pendant built around a CE-marked kit, which EU rules apply: low voltage, EMC, RoHS, general product safety, ecodesign and energy labelling of light sources, electrical waste registration and packaging? Who counts as the manufacturer when we assemble bought parts? What documents, labels and lab tests are needed in Romania, and at what cost? Present this as a list to confirm with a specialist.

## Evidence rules

1. Open the page itself. Do not rely on search snippets or on AI summaries of a page.
2. Give every number a link, a date, a country and a currency. Show prices in RON and say whether VAT is included.
3. Label each finding: **confirmed** (two independent sources), **one source**, **seller's claim** or **our inference**.
4. If a page will not open or no data exists, write that down and tell us where to check by hand. Never replace missing data with an estimate that looks like a fact.
5. Prefer sources from the last 18 months. Mark anything older.
6. Prefer data sheets and official EU or Romanian pages over shop descriptions. A CE mark in a shop photo is a seller claim until a declaration of conformity is found.

Do not ask clarifying questions first. If something is unclear, state your assumption at the top and continue.

## Report format

Write the report **in Romanian**, in plain language, for a reader without a technical background. Keep it under 3,500 words, not counting tables and sources.

1. **Decision page:** exactly what to buy this week for one lamp, with the total in RON.
2. Three parts lists, for 1, 10 and 100 lamps: part, exact model, supplier, unit price, delivery, alternative and risk.
3. Light source comparison table.
4. Simple block diagram of the low-voltage table lamp, in words.
5. Heat test plan on one page, with a results table to fill in.
6. Pendant kit table with the dimensions that matter to our printed parts.
7. Rules table: rule, whether it applies to each product, what we must do, cost and official source.
8. Things we must not do, open questions and sources.

Do not give instructions for wiring mains voltage or for building battery packs from loose cells.
