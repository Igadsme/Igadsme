# GAD-OS v3

The public profile is the default branch of `Igadsme/Igadsme`.

## What regenerates

`scripts/generate_contributions.py` writes the City of Progress:

- `assets/telemetry/city.svg`
- `assets/telemetry/contributions.svg` (the same city)
- `assets/telemetry/summary.json`

`scripts/generate_feed.py` writes `assets/telemetry/feed.json` and replaces the block between `<!-- FEED:START -->` and `<!-- FEED:END -->` in `README.md`. It uses public repositories only and skips this profile when it picks a project or a milestone.

`scripts/compose_universe.py` rebuilds the hero, cards, dashboards, emblem, and GADI loop. `--status-only` rewrites the loop when the day's GADI line changed.

Actions runs all three every day at 06:17 UTC, on **Refresh engineering telemetry**, and when one of those files changes on `main`. The workflow uses `secrets.PROFILE_TOKEN` when that secret exists, otherwise `github.token`. The token is never committed. A failed city request leaves the last city in place. A failed feed request leaves the last feed in place.

## Artwork

Scene sources are `design/concept.png` and `design/v2/`. The emblem geometry is drawn by the composer and saved under `assets/brand/`.

```bash
python3 scripts/compose_universe.py
```

## Links

- Portfolio: https://imanigad.com
- LinkedIn: https://www.linkedin.com/in/igad/
- GitHub: https://github.com/Igadsme
- Email: the address published on https://imanigad.com/contact
- Neighborly: https://github.com/Igadsme/neighborly
- Kynovar: https://github.com/Igadsme/Kynovar
- SOE: https://github.com/Igadsme/soe
- Andy-8: https://github.com/Drones-dev/ANDY-8-monorepo
- ArchAI: https://github.com/Igadsme/archai

## Education line

The about page says B.S. Computer Science at Kennesaw State University, in progress, with a mathematics minor. Applied AI is a focus. It does not list an AI concentration. The profile follows that page.

## What a README cannot change

GitHub's sidebar, navigation, and page background stay under GitHub's control. There is no embedded site and no WebGL scene.
