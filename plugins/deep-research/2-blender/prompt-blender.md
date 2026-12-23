# Deep research: the best Blender workflow for LUMIS

You are a senior Blender artist and Python developer with experience in product visualisation and 3D printing.

**The decision this report must support:** which Blender workflow, add-ons and skills are worth our time and money in the next three months.

## Project context (as of 22 December 2026)

LUMIS is a small Romanian brand in pre-launch. We design decorative lamps, print them ourselves and assemble them by hand.

- **Table lamps:** Twist, Ribbed and Wave shades on a shared round base, plus a photo lamp (lithophane) made from the customer's picture.
- **Pendants:** printed spheres of 20.5 cm and 16.5 cm in the same three patterns, sold as one sphere or as a group of three.
- **Printer:** Bambu Lab P2S, 0.4 mm nozzle, build volume 256 x 256 x 256 mm, white and black PLA.
- **First prototype:** the Twist V1 table lamp. White shade 115 mm wide and 184 mm tall, wall 0.82 mm, black base 128 mm wide, 5 V USB LED strip of about 3 W inside. Slicer estimate: 12.5 hours, 155 g white and 110 g black.
- **Not done yet:** as of this date no part has been printed and measured. There are no real photos, prices, registered company, sales or customer data. All images are renders.

## What we already have in Blender

- The Twist V1 lamp is one Python script with all dimensions at the top. It runs in Blender 4.2 and 5.2, builds closed meshes and exports STL files. Guide: https://github.com/BogdanM-DESIGN/LUMIS/blob/claude/lumis-twist-v1/prototip-v1-twist/README.md
- Room pictures are rendered in Cycles with CC0 furniture and textures. Each room is rendered twice from the same camera, lamp off and lamp on. Scripts: https://github.com/BogdanM-DESIGN/LUMIS/tree/redesign/light/LUMIS/tools/blender
- The design rules for those pictures are here: https://github.com/BogdanM-DESIGN/LUMIS/blob/redesign/light/LUMIS/DESIGN.md
- The look of light through white PLA is calculated. It has not been compared with a printed piece.
- We do not know yet which computer will render. Give options for a laptop without a dedicated graphics card, a mid-range RTX card and paid online rendering.
- Assume the person using Blender is a beginner.

## Research questions

1. **Version.** What are the current stable and long-term support versions? What changed since 4.2 for Geometry Nodes, Cycles, colour management, STL and 3MF files and the Python API?
2. **Printable shapes.** For twisted, ribbed and wavy shades, compare Geometry Nodes, Python scripts and CAD tools such as Fusion, build123d and OpenSCAD. When should we leave Blender? How do professionals check closed meshes, wall thickness and scale before export?
3. **Real-looking PLA.** How do you build a convincing material for a thin white printed wall, with layer lines and light passing through? Look for published measurements of light transmission in PLA. Explain how to calibrate the material with one photo of a printed sample.
4. **Light.** How do you set lamp power, colour temperature and exposure so that the lamp-off and lamp-on pictures match reality?
5. **Interiors.** Which model and texture libraries allow commercial use? Quote the licence name and link to its page.
6. **Short product videos.** What is the fastest reliable way to make vertical clips of 6 to 15 seconds: camera move, lamp turning on, parts assembling?
7. **3D on the website.** What is the current best way to export a light model for a three.js viewer on phones?
8. **AI tools connected to Blender.** Which ones work today, what do they cost, what data do they send out, and what evidence exists beyond the maker's demo?

## Evidence rules

1. Open the page itself. Do not rely on search snippets or on AI summaries of a page.
2. Give every number a link, a date, a country and a currency. Show prices in RON and say whether VAT is included.
3. Label each finding: **confirmed** (two independent sources), **one source**, **seller's claim** or **our inference**.
4. If a page will not open or no data exists, write that down and tell us where to check by hand. Never replace missing data with an estimate that looks like a fact.
5. Prefer sources from the last 18 months. Mark anything older.
6. For every tutorial, add-on or code example, state the Blender version it was made for. Mark code you have not run as untested.

Do not ask clarifying questions first. If something is unclear, state your assumption at the top and continue.

## Report format

Write the report **in Romanian**, in plain language, for a reader without a technical background. Keep it under 3,000 words, not counting tables and sources.

1. **Decision page:** the recommended workflow for each job (printable shape, room picture, short video, website model) and what to ignore for now.
2. Add-on table: name, price, licence, last update, supported version, and a verdict of needed, optional or skip.
3. A step-by-step recipe for the white PLA material, with starting values and the calibration method.
4. Hardware options with typical render times from cited benchmarks.
5. The 10 most useful tutorials for our jobs, with length, date and version.
6. A four-week learning plan at four hours a week, where each week ends with a usable LUMIS file.
7. Five tests to run on our own .blend file, with a clear pass or fail result.
8. Open questions and sources.
