# GAD-OS v3 design system

Version 3 keeps the v2 laboratory and tightens it. The same charcoal, cyan, teal, violet, and amber world. A shorter page. A single emblem. Real public data.

## Emblem

The GAD-OS mark is a point-up hexagon, an inner ring, one bearing spoke, and a diamond core.

It is not a monogram, a brain, or a stock robot. The hexagon is the silhouette that has to read at 16 pixels. The spoke keeps the mark from becoming a plain hexagon. Files:

| File | Use |
| --- | --- |
| `assets/brand/emblem.svg` | Primary, cyan on transparent |
| `assets/brand/emblem-mono.svg` | Same geometry in white |
| `assets/brand/wordmark.svg` | Emblem plus the words GAD-OS |
| `assets/brand/wordmark.png` | Rajdhani wordmark, baked so GitHub does not need the font |
| `assets/brand/emblem-icon.png` | 64 pixel icon |
| `assets/brand/emblem-lit.png` | Beveled, glowing version of the same geometry |

`draw_emblem` in `scripts/compose_universe.py` and `_emblem_svg` in `scripts/generate_contributions.py` use this geometry. The lit file is a drawn bevel with a soft glow, not a path-traced render.

The mark appears on GADI's chest, the hero, section headings, project cards, the city header, and the connect buttons.

## Color

| Token | Hex | Use |
| --- | --- | --- |
| Laboratory black | `#0d1117` | Image backgrounds, matched to GitHub dark |
| Panel | `#101820` | Chips and buttons |
| Text | `#e8eef6` | Names and sentences |
| Muted | `#b0c2d2` | Supporting lines |
| Cyan | `#67e8f9` | GADI, city, primary marks |
| Teal | `#2dd4bf` | Connect, feed |
| Emerald | `#34d399` | Neighborly |
| Violet | `#c084fc` | ArchAI, arsenal |
| Amber | `#fbbf24` | SOE, mission record |

## Type

Rajdhani, set in the composer. Section titles are bold. Labels are semibold. The city SVG uses Segoe UI, Helvetica, or Arial because an SVG image cannot load the repo fonts.

On a 720 pixel project card the name is 44 pixels. In a half-width GitHub column that lands near 28 pixels. On a phone the baked type gets small. The text index and the live feed are real text for that case.

## Layout

Images that span the page are 1280 pixels wide. Pair cards and the two dashboards are 720 pixels wide and sit in a two-column table:

1. Hero, full width.
2. GADI status loop, full width, one line.
3. Project universe. Row 1 Neighborly and Kynovar. Row 2 SOE and Andy-8. Row 3 ArchAI, panoramic.
4. Beyond the Code beside the Technology Arsenal.
5. City of Progress, full width.
6. Live Engineering Feed, a short text block under a slim heading.
7. Four connect buttons.

This is the length cut. v2 stacked five full-width worlds and two full-width dashboards. v3 puts four worlds in two rows and the two dashboards in one row.

Safe type inset is 24 pixels on a card and 40 pixels on the hero.

## Light, camera, materials

The hero and the worlds are the existing cinematic plates: high three-quarter view, dusk practicals, cyan and violet light, metal and glass. New frames crop those plates to the new proportions. They are not a new Blender scene. Blender is not installed in this environment, and replacing those plates with flat procedural graphics would be a downgrade.

GADI is the same graphite and titanium companion. The chest now carries the emblem. The close-up and the smaller robot painted into the original hero are still the same character at two fidelities.

## Motion

GADI's loop is 8 frames at 180 ms. Float is 4 pixels. The eyes dim on frames 6 and 7. The line in the loop is the same line as the feed, chosen from five messages by the day of the year so it is stable for a day and not random. No boot sequence.

## City scale

Every day is one building, in calendar order.

- A day with zero contributions is a 4 pixel plinth.
- Any other day is `10 + round(96 * min(1, count / peak) ^ 0.62)`.
- Peak is the 95th percentile of days that have at least one contribution.

Color runs cyan to violet across the year. Tall days gain a setback and, above 78 pixels, an antenna. Windows are drawn only on active days. The hexagon in the header and on the plaza is the emblem, not a day. The displayed total is the sum of the daily counts. If GitHub's `totalContributions` differs, the sum is shown and the difference is stored in `summary.json`. A failed fetch does not replace the file.

## Feed

`scripts/generate_feed.py` reads public data only.

- Recent project: the most recently pushed public repository that is not this profile.
- Latest release: the newest public release across those repositories, or a plain statement that none exists.
- Milestone: the newest merged pull request outside this profile.
- City line: the sum and timestamp already in `summary.json`.
- Public repository count.
- GADI's message for the current America/New_York date.

A failed user query keeps the last `feed.json` and does not blank the README. The profile repository is excluded so the daily city commit cannot become the featured project.

## Responsive behavior

Tables are the GitHub-supported way to put two images on a row. They stay side by side on a phone and get narrow, which is why names are short and the text index repeats the facts. Connect buttons are 23 percent wide.

## Rebuild

```bash
python3 scripts/compose_universe.py
GH_TOKEN=... python3 scripts/generate_contributions.py
GH_TOKEN=... python3 scripts/generate_feed.py
python3 scripts/compose_universe.py --status-only
```

Scene sources live in `design/concept.png` and `design/v2/`. Fonts are SIL Open Font License.

## Limits

GitHub still draws the sidebar, navigation, and page background. Laboratory black connects in dark mode. In light mode the dark images sit on white, and table borders show. The city is a drawn isometric skyline driven by real counts, not a camera you can orbit. The arsenal is a photographed bay plus labeled chips, so the names stay readable. The lit emblem is a bevel, not a film render.
