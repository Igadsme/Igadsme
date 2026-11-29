#!/usr/bin/env python3
"""Build The City of Progress from Igadsme's real GitHub contribution calendar.

Each day becomes one building. Height follows that day's count. On any
failure the last successful city is left untouched.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "assets" / "telemetry"
SVG_PATH = OUT_DIR / "city.svg"
LEGACY_PATH = OUT_DIR / "contributions.svg"
META_PATH = OUT_DIR / "summary.json"
API = "https://api.github.com/graphql"

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{
          contributionDays{
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def fail(message: str) -> None:
    print(f"contribution telemetry: {message}", file=sys.stderr)
    if SVG_PATH.exists() and SVG_PATH.stat().st_size > 800:
        print("preserving the last successful visualization", file=sys.stderr)
    sys.exit(1)


def fetch(login: str, token: str) -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        API,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "gad-os-profile",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        fail(f"GitHub API HTTP {exc.code}: {detail}")
    except urllib.error.URLError as exc:
        fail(f"GitHub API request failed: {exc.reason}")
    if payload.get("errors"):
        fail(f"GraphQL error: {payload['errors']}")
    user = (payload.get("data") or {}).get("user")
    if not user:
        fail("GitHub returned no user for this login.")
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar.get("weeks") or []
    if not weeks:
        fail("GitHub returned an empty contribution calendar.")
    return calendar


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hex_color(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def building_faces(count: int, peak: int, column: int, columns: int) -> tuple[str, str, str, str]:
    """Cyan early in the year, violet later. Brightness follows activity."""
    span = max(1, columns - 1)
    hue = mix((64, 214, 206), (176, 120, 255), column / span)
    if count <= 0:
        plinth = mix((16, 28, 36), hue, 0.22)
        return hex_color(plinth), hex_color(plinth), hex_color(mix(plinth, (255, 255, 255), 0.08)), "none"
    strength = min(1.0, count / peak) ** 0.62
    wall = mix((22, 36, 48), hue, 0.45 + 0.55 * strength)
    side = mix(wall, (0, 0, 0), 0.28)
    roof = mix(wall, (255, 255, 255), 0.18)
    window = hex_color(mix((186, 250, 255), hue, 0.35))
    return hex_color(side), hex_color(wall), hex_color(roof), window


def building_height(count: int, peak: int) -> int:
    if count <= 0:
        return 4
    strength = min(1.0, count / peak) ** 0.62
    return 10 + int(round(96 * strength))


def render(calendar: dict) -> tuple[str, dict]:
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    if not days:
        fail("Contribution calendar did not include any days.")
    counted = sum(int(day["contributionCount"]) for day in days)
    reported = int(calendar["totalContributions"])
    # The blocks are the source of truth. Display their sum, never a second invented total.
    total = counted
    positive = sorted(int(day["contributionCount"]) for day in days if int(day["contributionCount"]) > 0)
    if positive:
        peak_index = min(len(positive) - 1, int(round(0.95 * (len(positive) - 1))))
        peak = max(1, positive[peak_index])
    else:
        peak = 1

    width, height = 1280, 520
    columns = len(weeks)
    dx, depth_x, depth_y = 16, 10, 8
    origin_x, origin_y = 86, 390
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        f"<title>The City of Progress. {total:,} GitHub contributions in the past year.</title>",
        f"<desc>Isometric city for {html.escape(days[0]['date'])} through {html.escape(days[-1]['date'])}. Each building is one day. Height is that day's real contribution count. Empty days stay as low plinths. Color runs from cyan to violet across the year.</desc>",
        f'<rect width="{width}" height="{height}" fill="#0d1117"/>',
        '<text x="36" y="42" fill="#67e8f9" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="13" letter-spacing="2">GAD-OS // CITY OF PROGRESS</text>',
        f'<text x="36" y="78" fill="#e8eef6" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="32" font-weight="700">{total:,}</text>',
        '<text x="150" y="78" fill="#c5d4e2" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="16">contributions built this skyline</text>',
    ]

    # Street grid under the blocks, far edge first.
    for row in range(7):
        y = origin_y + row * depth_y + 6
        x0 = origin_x + row * depth_x - 8
        x1 = origin_x + (columns - 1) * dx + row * depth_x + 28
        parts.append(f'<path d="M{x0} {y} H{x1}" stroke="#163042" stroke-width="3"/>')

    for row in range(7):
        for col, week in enumerate(weeks):
            day = next((item for item in week["contributionDays"] if int(item["weekday"]) == row), None)
            if day is None:
                continue
            count = int(day["contributionCount"])
            x = origin_x + col * dx + row * depth_x
            y = origin_y + row * depth_y
            h = building_height(count, peak)
            side, wall, roof, window = building_faces(count, peak, col, columns)
            label = html.escape(f"{day['date']}: {count} contribution" + ("s" if count != 1 else ""))
            windows = ""
            if count > 0 and h >= 22:
                windows = (
                    f'<rect x="{x + 2}" y="{y - h + 6}" width="2" height="3" fill="{window}"/>'
                    f'<rect x="{x + 6}" y="{y - h + 6}" width="2" height="3" fill="{window}"/>'
                )
                if h >= 48:
                    windows += (
                        f'<rect x="{x + 2}" y="{y - h + 14}" width="2" height="3" fill="{window}"/>'
                        f'<rect x="{x + 6}" y="{y - h + 14}" width="2" height="3" fill="{window}"/>'
                    )
            parts.append(
                f'<g><title>{label}</title>'
                f'<path d="M{x} {y - h} h10 v{h} h-10 Z" fill="{wall}"/>'
                f'<path d="M{x + 10} {y - h} l6 -4 v{h} l-6 4 Z" fill="{side}"/>'
                f'<path d="M{x} {y - h} l6 -4 h10 l-6 4 Z" fill="{roof}"/>'
                f"{windows}</g>"
            )

    last_month = None
    last_label_x = -100
    for col, week in enumerate(weeks):
        if not week["contributionDays"]:
            continue
        date = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if date.month == last_month:
            continue
        x = origin_x + col * dx
        if x - last_label_x < 36:
            continue
        parts.append(
            f'<text x="{x}" y="468" fill="#9fb4c6" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="14">{date.strftime("%b")}</text>'
        )
        last_month = date.month
        last_label_x = x

    start = days[0]["date"]
    end = days[-1]["date"]
    parts.append(
        f'<text x="36" y="100" fill="#8eabc0" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="13">{html.escape(start)}  –  {html.escape(end)}  ·  live GitHub data  ·  GADI is walking the streets</text>'
    )
    legend_x = 860
    parts.append(
        '<text x="860" y="42" fill="#8eabc0" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="12">ACTIVITY</text>'
    )
    for step, count in enumerate((0, max(1, peak // 3), max(1, (2 * peak) // 3), peak)):
        _, wall, roof, _window = building_faces(count, peak, int(step / 3 * (columns - 1)), columns)
        x = legend_x + step * 28
        parts.append(
            f'<path d="M{x} 78 h10 v-14 h-10 Z" fill="{wall}"/>'
            f'<path d="M{x} 64 l4 -3 h10 l-4 3 Z" fill="{roof}"/>'
        )
    parts.append(
        '<text x="980" y="78" fill="#8eabc0" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="12">quiet  →  active</text>'
    )
    parts.append("</svg>")
    svg = "\n".join(parts)
    meta = {
        "login": os.getenv("PROFILE_LOGIN", "Igadsme"),
        "from": start,
        "to": end,
        "displayed_contributions": total,
        "api_total_contributions": reported,
        "days": len(days),
        "active_days": len(positive),
        "peak_day_used_for_scale": peak,
        "max_day": positive[-1] if positive else 0,
        "fetched_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "source": "github-graphql-contributionCalendar",
        "visualization": "city-of-progress",
    }
    if reported != counted:
        meta["note"] = "Displayed total is the sum of daily blocks. It differs from totalContributions, so the API total was not shown."
    return svg, meta


def validate(svg: str) -> None:
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        fail(f"generated SVG is not valid XML: {exc}")
    if not root.tag.endswith("svg"):
        fail("generated document is not an SVG.")
    lowered = svg.lower()
    for banned in ("<script", "foreignobject", "javascript:", "onload=", "onerror="):
        if banned in lowered:
            fail("generated SVG contains an unsupported active element.")


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def main() -> None:
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token:
        fail("GH_TOKEN is not set.")
    login = os.getenv("PROFILE_LOGIN", "Igadsme")
    calendar = fetch(login, token)
    svg, meta = render(calendar)
    validate(svg)
    rendered = svg + "\n"
    if SVG_PATH.exists() and SVG_PATH.read_text(encoding="utf-8") == rendered:
        print("contribution city unchanged; leaving the last render in place")
        return
    write_atomic(SVG_PATH, rendered)
    write_atomic(LEGACY_PATH, rendered)
    write_atomic(META_PATH, json.dumps(meta, indent=2) + "\n")
    print(
        f"wrote {SVG_PATH.relative_to(ROOT)} "
        f"({meta['displayed_contributions']} contributions, {meta['from']} to {meta['to']})"
    )


if __name__ == "__main__":
    main()
