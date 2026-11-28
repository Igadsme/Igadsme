# GAD-OS profile setup

The public profile is the default branch of `Igadsme/Igadsme`. GitHub renders `README.md` from that branch only.

## Refresh the contribution chart

The chart is real GitHub data, drawn by `scripts/generate_contributions.py` into:

- `assets/telemetry/contributions.svg`
- `assets/telemetry/summary.json`

GitHub Actions runs it every day at 06:17 UTC and whenever **Refresh contribution telemetry** is started manually.

The workflow uses `secrets.PROFILE_TOKEN` when that secret exists, and the default `github.token` otherwise. The token is never written to the repository. If the default token cannot read the contribution calendar, add a repository secret named `PROFILE_TOKEN` with a personal access token that can read your own contribution data, and give Actions permission to write repository contents.

When the API call fails, the script exits without replacing the last successful SVG.

## Rebuild the artwork

`scripts/generate_assets.py` rebuilds the hero, project cards, dashboards, and link buttons from `design/concept.png` plus the illustrations in `design/illustrations/`. It needs Pillow. Fonts under `scripts/fonts/` are included so the rebuild does not depend on system fonts.

```bash
python3 scripts/generate_assets.py
```

## Links

Verified destinations used in the profile:

- Portfolio: https://imanigad.com
- LinkedIn: https://www.linkedin.com/in/igad/
- GitHub: https://github.com/Igadsme
- Email: the address published on https://imanigad.com/contact
- Neighborly: https://github.com/Igadsme/neighborly
- Kynovar: https://github.com/Igadsme/Kynovar
- SOE: https://github.com/Igadsme/soe
- Andy-8 mesh routing: https://github.com/Drones-dev/ANDY-8-mesh-routing
- ArchAI: https://github.com/Igadsme/archai

Project cards say in development, research, or prototype. They do not say a project is launched.

## What GitHub cannot show

The concept image includes a custom sidebar, page background, profile photo, and GitHub navigation. A profile README cannot replace those. The README is the mission-control canvas inside the normal profile column. There is no embedded website, JavaScript, or WebGL scene.
