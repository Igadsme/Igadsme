# GAD-OS v2

The public profile is the default branch of `Igadsme/Igadsme`. GitHub renders `README.md` from that branch only.

## City of Progress

`scripts/generate_contributions.py` reads the GitHub contribution calendar and writes:

- `assets/telemetry/city.svg`
- `assets/telemetry/contributions.svg` (the same city, kept so older links still resolve)
- `assets/telemetry/summary.json`

Actions runs it every day at 06:17 UTC, on a manual **Refresh contribution telemetry** dispatch, and when `scripts/generate_contributions.py` or the workflow file changes on `main`.

The workflow uses `secrets.PROFILE_TOKEN` when that secret exists, otherwise `github.token`. The token is never committed. A failed request leaves the last successful city in place.

## Artwork

`scripts/compose_universe.py` rebuilds the hero type, project worlds, mission record, arsenal, GADI loop, and connect images. It needs Pillow. Scene sources are in `design/v2/`. The hero environment is still the original concept crop at `assets/hero/hero.png`.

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
- Andy-8: https://github.com/Drones-dev/ANDY-8-mesh-routing
- ArchAI: https://github.com/Igadsme/archai

## What a README cannot change

GitHub's sidebar, navigation, and page background stay under GitHub's control. The city is a generated image. There is no embedded site and no WebGL scene.
