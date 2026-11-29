#!/usr/bin/env python3
"""Write the Live Engineering Feed from public GitHub data.

The profile repository is skipped when choosing a project or a milestone,
because this file updates itself. A failed request keeps the last feed.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
FEED_PATH = ROOT / "assets" / "telemetry" / "feed.json"
SUMMARY_PATH = ROOT / "assets" / "telemetry" / "summary.json"
README_PATH = ROOT / "README.md"
API = "https://api.github.com/graphql"
START = "<!-- FEED:START -->"
END = "<!-- FEED:END -->"
ET = ZoneInfo("America/New_York")
MESSAGES = (
    "Systems nominal. Curiosity unrestricted.",
    "Another idea. Another experiment.",
    "Building tomorrow, one commit at a time.",
    "Laboratory online. Innovation in progress.",
    "Temporary solutions detected. Proceeding anyway.",
)

USER_QUERY = """
query($login:String!){
  user(login:$login){
    repositories(privacy:PUBLIC, ownerAffiliations:OWNER){ totalCount }
    recent: repositories(privacy:PUBLIC, ownerAffiliations:OWNER, first:40, orderBy:{field:PUSHED_AT, direction:DESC}){
      nodes{
        name
        nameWithOwner
        url
        pushedAt
        isFork
        releases(first:1, orderBy:{field:CREATED_AT, direction:DESC}){
          nodes{ tagName url publishedAt }
        }
      }
    }
  }
}
"""

PR_QUERY = """
query($query:String!){
  search(query:$query, type:ISSUE, first:8){
    nodes{
      ... on PullRequest{
        title
        url
        mergedAt
        repository{ nameWithOwner }
      }
    }
  }
}
"""


def fail(message: str) -> None:
    print(f"engineering feed: {message}", file=sys.stderr)
    if FEED_PATH.exists() and FEED_PATH.stat().st_size > 40:
        print("preserving the last successful feed", file=sys.stderr)
        sys.exit(0)
    sys.exit(1)


def graphql(query: str, variables: dict, token: str, strict: bool = True) -> dict | None:
    body = json.dumps({"query": query, "variables": variables}).encode()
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
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        if strict:
            fail(f"GitHub API HTTP {exc.code}: {detail}")
        print(f"engineering feed: GitHub API HTTP {exc.code}", file=sys.stderr)
        return None
    except urllib.error.URLError as exc:
        if strict:
            fail(f"GitHub API was unreachable: {exc.reason}")
        print(f"engineering feed: GitHub API was unreachable: {exc.reason}", file=sys.stderr)
        return None
    if payload.get("errors"):
        message = payload["errors"][0].get("message", "GraphQL error")
        if strict:
            fail(message)
        print(f"engineering feed: {message}", file=sys.stderr)
        return None
    return payload["data"]


def local(iso: str) -> str:
    parsed = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return parsed.astimezone(ET).strftime("%b %-d, %Y · %-I:%M %p ET")


def message_for(today: dt.date) -> str:
    return MESSAGES[today.toordinal() % len(MESSAGES)]


def city_line() -> str:
    if not SUMMARY_PATH.exists():
        return "The city has not been generated yet."
    summary = json.loads(SUMMARY_PATH.read_text())
    when = summary.get("fetched_at")
    total = summary.get("displayed_contributions")
    if when:
        when = local(when)
    return f"{total} contributions in the skyline · last city render {when}."


def render_block(feed: dict) -> str:
    project = feed["project"]
    release = feed["release"]
    milestone = feed["milestone"]
    project_html = f'<a href="{project["url"]}">{project["name"]}</a> · pushed {project["pushed"]}'
    if release.get("url"):
        release_html = f'<a href="{release["url"]}">{release["name"]}</a> · {release["published"]}'
    else:
        release_html = release["name"]
    if milestone.get("url"):
        milestone_html = f'<a href="{milestone["url"]}">{milestone["title"]}</a> · {milestone["merged"]}'
    else:
        milestone_html = milestone["title"]
    return "\n".join(
        [
            START,
            f'<strong>Recent project.</strong> {project_html}<br>',
            f"<strong>Latest public release.</strong> {release_html}<br>",
            f"<strong>Latest merged milestone.</strong> {milestone_html}<br>",
            f'<strong>City of Progress.</strong> {feed["city"]}<br>',
            f'<strong>Public repositories.</strong> {feed["public_repositories"]}<br>',
            f'<strong>GADI.</strong> {feed["gadi"]}',
            END,
        ]
    )


def write_readme(feed: dict) -> None:
    readme = README_PATH.read_text()
    if START not in readme or END not in readme:
        fail("README is missing the feed markers.")
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    README_PATH.write_text(before + render_block(feed) + after)


def main() -> None:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    login = os.environ.get("PROFILE_LOGIN", "Igadsme")
    if not token:
        fail("GH_TOKEN is not set.")
    profile = f"{login}/{login}"
    data = graphql(USER_QUERY, {"login": login}, token)
    user = data["user"]
    if user is None:
        fail(f"No public user named {login}.")
    nodes = user["recent"]["nodes"]
    projects = [node for node in nodes if node["nameWithOwner"] != profile]
    if not projects:
        fail("No public project repository was returned.")
    project = projects[0]
    releases = []
    for node in nodes:
        for release in node["releases"]["nodes"]:
            releases.append((release["publishedAt"], node["name"], release))
    releases.sort(reverse=True)
    if releases:
        _, repo_name, release = releases[0]
        release_info = {
            "name": f"{repo_name} {release['tagName']}",
            "url": release["url"],
            "published": local(release["publishedAt"]),
        }
    else:
        release_info = {"name": "No public release is published.", "url": "", "published": ""}

    milestone = {"title": "No merged public pull request was returned.", "url": "", "merged": ""}
    search = graphql(PR_QUERY, {"query": f"author:{login} is:pr is:merged"}, token, strict=False)
    if search:
        for node in search["search"]["nodes"]:
            if not node or node["repository"]["nameWithOwner"] == profile:
                continue
            milestone = {
                "title": f'{node["repository"]["nameWithOwner"]} — {node["title"]}',
                "url": node["url"],
                "merged": local(node["mergedAt"]),
            }
            break

    today = dt.datetime.now(ET).date()
    feed = {
        "project": {
            "name": project["name"],
            "url": project["url"],
            "pushed": local(project["pushedAt"]),
        },
        "release": release_info,
        "milestone": milestone,
        "city": city_line(),
        "public_repositories": user["repositories"]["totalCount"],
        "gadi": message_for(today),
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
    }
    FEED_PATH.parent.mkdir(parents=True, exist_ok=True)
    FEED_PATH.write_text(json.dumps(feed, indent=2) + "\n")
    write_readme(feed)
    print(f"feed written ({feed['project']['name']}, {feed['public_repositories']} public repos)")


if __name__ == "__main__":
    main()
