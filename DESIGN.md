# GAD-OS v2 design system

The profile is one laboratory, not a stack of unrelated cards. Version 2 keeps the original concept's charcoal, cyan, teal, violet, and amber lighting, and adds a named companion, destination worlds, and a data-built city.

## Color

| Token | Hex | Use |
| --- | --- | --- |
| Laboratory black | `#0d1117` | Page background, matched to GitHub dark so section edges disappear |
| Panel | `#101820` | Chips and buttons |
| Text | `#e8eef6` | Names and sentences |
| Muted | `#9cb0c2` | Supporting lines |
| Cyan | `#67e8f9` | GADI, city, primary marks |
| Teal | `#2dd4bf` | Connect, databases |
| Emerald | `#34d399` | Neighborly |
| Violet | `#c084fc` | ArchAI, arsenal |
| Amber | `#fbbf24` | SOE, mission record |

Do not introduce a second neon palette.

## Typography

Rajdhani, set in `scripts/compose_universe.py`. Headings are bold. Labels are semibold, tracked by using short uppercase lines. Body lines stay in one or two rows. JetBrains Mono remains available for telemetry labels inside SVG, which must use fonts a browser already has, so the city uses Segoe UI / Helvetica / Arial.

## Space and grid

Every composed image is 1280 pixels wide and uses the laboratory black background. Display them at `width="100%"` with no extra caption between sections. Project worlds, the mission record, the arsenal, and the city are full-width strips, so a phone and a desktop get the same stacking order and no empty grid cell.

Safe inset for type is 40 pixels from the left edge.

## Light, camera, materials

Scenes share one isometric camera: high three-quarter view, dusk practicals, cyan and violet practical lights, soft contact shadows. Materials are metal, glass, and stone. GADI is graphite and titanium with cyan eyes and a triangular chest mark.

The hero is the original concept laboratory with new type set on an opaque left panel. The original painting remains the environment. New worlds were rendered against that same reference.

## Mascot

GADI is the compact floating robot in `design/v2/gadi-mascot.jpg`. Use that file, keyed off black, wherever a portrait is needed. Do not invent a second character. The in-scene robot in the original hero is the same companion; the portrait is the canonical close-up.

Motion is a short loop, `assets/animations/gadi.gif`: a few pixels of float and a two-frame eye dim. No flashing UI, no boot sequence.

## Sections

1. Hero — name, role, the personal statement, the published philosophy.
2. GADI status loop.
3. Project universe — one strip per repository, same scale, district name, honest status, repository link.
4. Beyond the Code — verified mission record beside the journal scene.
5. Technology arsenal — categorized, labeled tools over the equipment wall.
6. City of Progress — procedural SVG from the GitHub contribution calendar.
7. Connect — four verified destinations.

## Project accents

| World | Accent | Status |
| --- | --- | --- |
| Neighborly, Community District | Emerald | In development |
| Kynovar, Scientific Discovery Laboratory | Cyan | Research |
| SOE, Autonomous Media Factory | Amber | Prototype |
| Andy-8, Autonomous Drone Hangar | Cyan | In development |
| ArchAI, Neural Architecture Foundry | Violet | Research |

## City

`scripts/generate_contributions.py` writes `assets/telemetry/city.svg` and keeps `contributions.svg` as the same file. Height is the day's count, scaled with a square root and a 95th-percentile peak so one outlier does not flatten the year. Zero-count days are 4-pixel plinths. Color runs cyan to violet across the year. The displayed total is the sum of the days. If it disagrees with GitHub's `totalContributions`, the sum is shown and the difference is recorded in `summary.json`. A failed fetch does not replace the file.

## Animation timing

GADI's loop is 8 frames at 160 ms. Eyes dim on frames 6 and 7. The hero and the worlds stay still so the painting does not strobe.

## Responsive behavior

Full-width images scale with the column. Type is set at 1280 pixels wide; on a phone it becomes smaller, and the text index under the images carries the same sentences. Connect buttons are 23% wide so four fit on a desktop column and wrap on a narrow one.

## Rebuild

```bash
python3 scripts/compose_universe.py
GH_TOKEN=... python3 scripts/generate_contributions.py
```

Source paintings live in `design/concept.png` and `design/v2/`. Fonts are SIL Open Font License (`scripts/fonts/OFL-Rajdhani.txt`, `scripts/fonts/OFL-JetBrainsMono.txt`).

## Limits

GitHub still draws the sidebar, navigation, and page background. On a light theme, the laboratory black images sit on white, so the continuous background only fully connects in dark mode. The city is an image, not a camera you can orbit. GADI's close-up and the smaller robot inside the original hero are the same character drawn at two fidelities, not a single shared 3D file.
