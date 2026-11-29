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


def _emblem_svg(cx: float, cy: float, r: float) -> str:
    """Same hexagon, chevron, and sensor as the GAD-OS emblem."""
    import math

    points = []
    for index in range(6):
        angle = math.radians(-90 + index * 60)
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    ring = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in points) + " Z"
    inner = r * 0.46
    angle = math.radians(-55)
    spoke = f"M {cx:.1f} {cy:.1f} L {cx + math.cos(angle) * inner:.1f} {cy + math.sin(angle) * inner:.1f}"
    core = r * 0.12
    diamond = (
        f"{cx:.1f},{cy - core:.1f} {cx + core:.1f},{cy:.1f} "
        f"{cx:.1f},{cy + core:.1f} {cx - core:.1f},{cy:.1f}"
    )
    return (
        f'<g fill="none" stroke="#67e8f9" stroke-width="1.4" stroke-linejoin="round">'
        f'<path d="{ring}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{inner:.1f}"/>'
        f'<path d="{spoke}"/>'
        f'<polygon points="{diamond}" fill="#67e8f9" stroke="none"/>'
        f"</g>"
    )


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
    """Documented scale. Zero days stay visible as 4px plinths.

    Active days use 10 + round(96 * min(1, count/peak) ** 0.62).
    Peak is the 95th percentile of days that have at least one contribution,
    so a single outlier does not flatten the rest of the year.
    """
    if count <= 0:
        return 4
    strength = min(1.0, count / peak) ** 0.62
    return 10 + int(round(96 * strength))


def building_markup(x: int, y: int, h: int, side: str, wall: str, roof: str, window: str, count: int) -> str:
    """Isometric block with a setback, windows, and an antenna on tall days."""

    def box(bx: int, by: int, bw: int, bh: int) -> str:
        return (
            f'<path d="M{bx} {by - bh} h{bw} v{bh} h-{bw} Z" fill="{wall}"/>'
            f'<path d="M{bx + bw} {by - bh} l5 -3 v{bh} l-5 3 Z" fill="{side}"/>'
            f'<path d="M{bx} {by - bh} l5 -3 h{bw} l-5 3 Z" fill="{roof}"/>'
        )

    parts = []
    if count <= 0 or h < 64:
        parts.append(box(x, y, 10, h))
        top = y - h
    else:
        upper = max(16, int(h * 0.38))
        lower = h - upper
        parts.append(box(x, y, 10, lower))
        parts.append(box(x + 2, y - lower, 6, upper))
        top = y - h
        if h >= 78:
            parts.append(f'<path d="M{x + 5} {top} v-6" stroke="{window}" stroke-width="1.2"/>')
    if count > 0 and h >= 20:
        rows = 1 if h < 42 else 2 if h < 68 else 3
        for index in range(rows):
            wy = y - h + 7 + index * 9
            if wy > y - 5:
                continue
            parts.append(f'<rect x="{x + 2}" y="{wy}" width="2" height="2.5" fill="{window}"/>')
            if h < 64 or wy > y - (h - int(h * 0.38)) :
                parts.append(f'<rect x="{x + 6}" y="{wy}" width="2" height="2.5" fill="{window}"/>')
    return "".join(parts)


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
        f"<desc>Isometric city for {html.escape(days[0]['date'])} through {html.escape(days[-1]['date'])}. Each building is one day. Zero-count days are 4px plinths. Active days are 10 + round(96 * min(1, count/peak)^0.62), where peak is the 95th percentile of days with contributions. The plaza mark is the GAD-OS emblem, not an extra day. Color runs from cyan to violet across the year.</desc>",
        f'<rect width="{width}" height="{height}" fill="#0d1117"/>',
        _emblem_svg(30, 34, 11),
        '<text x="50" y="42" fill="#67e8f9" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="13" letter-spacing="2">GAD-OS // CITY OF PROGRESS</text>',
        f'<text x="36" y="78" fill="#e8eef6" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="32" font-weight="700">{total:,}</text>',
        '<text x="150" y="78" fill="#c5d4e2" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="16">contributions built this skyline</text>',
    ]

    # Street grid under the blocks, far edge first.
    for row in range(7):
        y = origin_y + row * depth_y + 6
        x0 = origin_x + row * depth_x - 8
        x1 = origin_x + (columns - 1) * dx + row * depth_x + 28
        parts.append(f'<path d="M{x0} {y} H{x1}" stroke="#163042" stroke-width="3"/>')

    # Plaza mark at mid-year. It is the emblem, not a contribution day.
    plaza_col = columns // 2
    plaza_x = origin_x + plaza_col * dx + 3 * depth_x
    plaza_y = origin_y + 3 * depth_y
    parts.append(_emblem_svg(plaza_x, plaza_y - 8, 7))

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
            parts.append(
                f"<g><title>{label}</title>"
                + building_markup(x, y, h, side, wall, roof, window, count)
                + "</g>"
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
        side, wall, roof, window = building_faces(count, peak, int(step / 3 * (columns - 1)), columns)
        x = legend_x + step * 36
        sample = 4 if count <= 0 else 12 + step * 6
        parts.append(building_markup(x, 92, sample, side, wall, roof, window, count))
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
        "scale": "zero days are 4px plinths; active days are 10 + round(96 * min(1, count/peak)^0.62); peak is the 95th percentile of positive days",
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
