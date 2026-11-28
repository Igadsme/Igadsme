# GAD-OS design notes

The visual source is `design/concept.png`, a cinematic mission-control profile: charcoal glass, cyan, teal, violet, and amber, with isometric 3D artwork.

## What is taken from the concept

- The hero is a direct crop of the concept illustration: GAD-OS, Imani Gad, the role line, the holographic globe centered on Africa, the monitor wall, the robot, the skyline, and the patterned textile on the chair.
- Neighborly, Kynovar, and SOE use the concept's own 3D objects. Original captions and status pills are cropped out because those pills said "LIVE" and similar states the repositories do not claim.
- Section headings keep the `///` mark, the wide rule, and the right-hand aside.

## What is redrawn

- Project cards are separate images so each one can be a link. Status labels match the repositories: Neighborly and Andy-8 are in development, Kynovar and ArchAI are research, SOE is a prototype.
- Andy-8's concept tile showed the same robot as the hero. The card uses a quadcopter render so the illustration matches a multi-drone mesh project. The robot remains in the hero.
- ArchAI is not in the concept's four-card row. Its card uses a glass neural-stack illustration in the same lighting.
- Now Building lists six engineering areas. Tech Stack lists fourteen tools that show up in the public repositories or in published experience, inside one glass panel instead of badge images.
- The contribution chart is generated SVG. Block height follows daily counts. Color runs from cyan to purple across the year. The number is the sum of those days.
- The boot strip under the hero is a short looping GIF: a status dot and a cursor. The hero GIF pulses the mission-control indicator and briefly dims the robot's eyes and the prompt cursor.

## Reading it on GitHub

Images carry their own dark panels and light type, so the same files stay readable on GitHub's light and dark themes. Project cards, the two dashboards, and the connect buttons use fixed widths so they wrap instead of shrinking into an unreadable strip on a phone.

Rajdhani and JetBrains Mono are under `scripts/fonts/` for regeneration. Both are SIL Open Font License (`scripts/fonts/OFL-Rajdhani.txt` and `scripts/fonts/OFL-JetBrainsMono.txt`).

## Out of reach

GitHub's profile sidebar, navigation, and page background stay under GitHub's control. The chart is an image, not a rotatable 3D scene. SMIL inside an SVG can be dropped by GitHub's image proxy, so motion that has to survive is baked into the GIFs.
