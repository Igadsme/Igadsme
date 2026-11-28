#!/usr/bin/env python3
"""Render Igadsme's real GitHub contribution calendar as an isometric SVG.

The chart is built only from the contributionCalendar returned by GitHub's
GraphQL API. On any failure the previous SVG is left untouched.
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
SVG_PATH = OUT_DIR / "contributions.svg"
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


def cube_faces(count: int, peak: int, column: int, columns: int) -> tuple[str, str, str]:
    """Cyan on the left of the year, purple on the right. Height carries intensity."""
    span = max(1, columns - 1)
    cyan = (64, 232, 214)
    purple = (176, 112, 255)
    hue = mix(cyan, purple, column / span)
    if count <= 0:
        tone = mix((18, 32, 42), hue, 0.18)
        return hex_color(mix(tone, (0, 0, 0), 0.25)), hex_color(mix(tone, (0, 0, 0), 0.12)), hex_color(tone)
    strength = min(1.0, count / peak) ** 0.62
    top = mix((28, 48, 58), hue, 0.38 + 0.62 * strength)
    left = mix(top, (0, 0, 0), 0.34)
    right = mix(top, (0, 0, 0), 0.16)
    return hex_color(left), hex_color(right), hex_color(top)


def bar_height(count: int, peak: int) -> int:
    if count <= 0:
        return 5
    strength = min(1.0, count / peak) ** 0.62
    return 8 + int(round(108 * strength))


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

    width, height = 1080, 430
    columns = len(weeks)
    dx, depth_x, depth_y = 14, 9, 7
    origin_x, origin_y = 78, 318
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        f"<title>{total:,} GitHub contributions in the past year</title>",
        f"<desc>Isometric daily contribution chart for {html.escape(days[0]['date'])} through {html.escape(days[-1]['date'])}. Block height and brightness follow the real contribution count. Colors shift from cyan to purple across the year.</desc>",
        '<rect width="1080" height="430" rx="28" fill="#071018"/>',
        '<rect x="1" y="1" width="1078" height="428" rx="27" fill="none" stroke="#1c3d4d" stroke-width="2"/>',
        '<path d="M36 118 H520" stroke="#16485a" stroke-width="2"/>',
        '<path d="M36 118 H168" stroke="#67e8f9" stroke-width="3"/>',
    ]

    # Floor, drawn before the blocks.
    back_x = origin_x + (columns - 1) * dx
    front_x = origin_x + 6 * depth_x
    front_y = origin_y + 6 * depth_y
    far_x = back_x + 6 * depth_x
    parts.append(
        f'<path d="M{origin_x} {origin_y + 8} L{back_x + 16} {origin_y + 8} L{far_x + 22} {front_y + 8} L{front_x + 6} {front_y + 8} Z" fill="#10202c" stroke="#245066"/>'
    )

    # Far weekday row first so nearer days overlap it.
    for row in range(7):
        for col, week in enumerate(weeks):
            day = next((item for item in week["contributionDays"] if int(item["weekday"]) == row), None)
            if day is None:
                continue
            count = int(day["contributionCount"])
            x = origin_x + col * dx + row * depth_x
            y = origin_y + row * depth_y
            h = bar_height(count, peak)
            top = y - h
            left, right, roof = cube_faces(count, peak, col, columns)
            label = html.escape(f"{day['date']}: {count} contribution" + ("s" if count != 1 else ""))
            parts.append(
                f'<g><title>{label}</title>'
                f'<path d="M{x} {top} h12 v{h} h-12 Z" fill="{left}"/>'
                f'<path d="M{x + 12} {top} l7 -5 v{h} l-7 5 Z" fill="{right}"/>'
                f'<path d="M{x} {top} l7 -5 h12 l-7 5 Z" fill="{roof}"/>'
                f"</g>"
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
            f'<text x="{x}" y="392" fill="#9fb4c6" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="15">{date.strftime("%b")}</text>'
        )
        last_month = date.month
        last_label_x = x

    start = days[0]["date"]
    end = days[-1]["date"]
    parts.extend(
        [
            '<rect x="32" y="28" width="430" height="74" rx="16" fill="#0c1a24" stroke="#2dd4bf" stroke-width="1.5"/>',
            f'<text x="52" y="62" fill="#67e8f9" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="28" font-weight="700">{total:,}</text>',
            '<text x="168" y="58" fill="#d7e7f2" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="16">contributions</text>',
            f'<text x="52" y="84" fill="#8eabc0" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="13">{html.escape(start)}  –  {html.escape(end)}</text>',
            '<text x="760" y="58" fill="#8eabc0" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="13" letter-spacing="1.5">PAST 12 MONTHS</text>',
            '<text x="760" y="80" fill="#67e8f9" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="13">LIVE GITHUB DATA</text>',
        ]
    )

    # Intensity legend sampled from the same color function. Not a data claim.
    legend_x = 760
    for step, count in enumerate((0, max(1, peak // 3), max(1, (2 * peak) // 3), peak)):
        _, _, roof = cube_faces(count, peak, int(step / 3 * (columns - 1)), columns)
        x = legend_x + step * 22
        parts.append(f'<rect x="{x}" y="408" width="16" height="10" rx="2" fill="{roof}"/>')
    parts.append(
        '<text x="852" y="418" fill="#8eabc0" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="12">less  →  more</text>'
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
        print("contribution chart unchanged; leaving the last render in place")
        return
    write_atomic(SVG_PATH, rendered)
    write_atomic(META_PATH, json.dumps(meta, indent=2) + "\n")
    print(
        f"wrote {SVG_PATH.relative_to(ROOT)} "
        f"({meta['displayed_contributions']} contributions, {meta['from']} to {meta['to']})"
    )


if __name__ == "__main__":
    main()
