import html
import json
import os
import ssl
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "NadilLokuhetti")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OUT_DIR = Path(__file__).resolve().parents[2] / "assets"

LANG_COLORS = {
    "Python": "#3572A5",
    "Java": "#b07219",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "C#": "#178600",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "PHP": "#4F5D95",
    "SCSS": "#c6538c",
    "R": "#198CE7",
    "Shell": "#89e051",
    "Vue": "#41b883",
    "Jupyter Notebook": "#DA5B0B",
    "Blade": "#f7523f",
    "Other": "#8b949e",
}

THEMES = {
    "dark": {
        "bg1": "#0d1117",
        "bg2": "#161b22",
        "border": "#30363d",
        "title": "#58a6ff",
        "text": "#f0f6fc",
        "muted": "#8b949e",
        "accent": "#3b82f6",
        "track": "#21262d",
        "icon": "#58a6ff",
    },
    "light": {
        "bg1": "#ffffff",
        "bg2": "#f6f8fa",
        "border": "#d0d7de",
        "title": "#1a6fdb",
        "text": "#111111",
        "muted": "#57606a",
        "accent": "#1a6fdb",
        "track": "#eaeef2",
        "icon": "#1a6fdb",
    },
}


def api_request(url: str, data: bytes | None = None) -> dict | list:
    headers = {
        "User-Agent": "NadilLokuhetti-Stats-Generator",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data() -> tuple[dict, list[tuple[str, float]]]:
    user = api_request(f"https://api.github.com/users/{USERNAME}")
    repos = api_request(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner"
    )

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    public_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)

    lang_bytes: dict[str, int] = {}
    for repo in own_repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        try:
            repo_langs = api_request(lang_url)
            for lang, count in repo_langs.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + int(count)
        except Exception:
            primary = repo.get("language")
            if primary:
                lang_bytes[primary] = lang_bytes.get(primary, 0) + 1

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)
    top_langs = [
        (lang, (cnt / total_bytes) * 100.0) for lang, cnt in sorted_langs[:6]
    ]

    contributions_year = None
    total_prs = None
    if TOKEN:
        query = {
            "query": """
            query($login: String!) {
              user(login: $login) {
                contributionsCollection {
                  contributionCalendar { totalContributions }
                  totalPullRequestContributions
                }
              }
            }
            """,
            "variables": {"login": USERNAME},
        }
        try:
            gql = api_request(
                "https://api.github.com/graphql",
                data=json.dumps(query).encode("utf-8"),
            )
            cc = gql["data"]["user"]["contributionsCollection"]
            contributions_year = cc["contributionCalendar"]["totalContributions"]
            total_prs = cc["totalPullRequestContributions"]
        except Exception:
            pass

    stats = {
        "total_stars": total_stars,
        "public_repos": public_repos,
        "own_repos": len(own_repos),
        "followers": followers,
        "contributions_year": contributions_year,
        "total_prs": total_prs,
    }
    return stats, top_langs


def render_stats_svg(stats: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    rows = [
        (
            "Total Stars Earned",
            f"{stats['total_stars']:,}",
            "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
        ),
        (
            "Public Repositories",
            f"{stats['public_repos']:,}",
            "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z",
        ),
    ]

    if stats["contributions_year"] is not None:
        rows.append(
            (
                "Contributions (Last Year)",
                f"{stats['contributions_year']:,}",
                "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
            )
        )
    else:
        rows.append(
            (
                "Original Projects",
                f"{stats['own_repos']:,}",
                "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
            )
        )

    rows.append(
        (
            "Followers",
            f"{stats['followers']:,}",
            "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Z",
        )
    )

    row_svg = []
    for idx, (label, val, icon_path) in enumerate(rows):
        y = 66 + idx * 27
        row_svg.append(
            f"""  <g transform="translate(24, {y})">
    <svg y="-12" width="15" height="15" viewBox="0 0 16 16" fill="{t['icon']}">
      <path d="{icon_path}"/>
    </svg>
    <text x="24" y="0" fill="{t['muted']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="13" font-weight="500">{html.escape(label)}</text>
    <text x="372" y="0" text-anchor="end" fill="{t['text']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="13.5" font-weight="600">{html.escape(val)}</text>
  </g>"""
        )

    return f"""<svg width="420" height="172" viewBox="0 0 420 172" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Nadil Lokuhetti's GitHub Stats">
  <defs>
    <linearGradient id="stats-bg-{theme_name}" x1="0" y1="0" x2="420" y2="172" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['bg1']}"/>
      <stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="419" height="171" rx="10" fill="url(#stats-bg-{theme_name})" stroke="{t['border']}"/>
  <rect x="24" y="20" width="3.5" height="18" rx="1.75" fill="{t['accent']}"/>
  <text x="35" y="34" fill="{t['title']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="15.5" font-weight="600">GitHub Overview</text>
{chr(10).join(row_svg)}
</svg>
"""


def render_langs_svg(top_langs: list[tuple[str, float]], theme_name: str) -> str:
    t = THEMES[theme_name]
    bar_width = 372.0
    total_pct = sum(pct for _, pct in top_langs) or 100.0

    segments = []
    curr_x = 0.0
    for lang, pct in top_langs:
        w = (pct / total_pct) * bar_width
        color = LANG_COLORS.get(lang, LANG_COLORS["Other"])
        segments.append(
            f'    <rect x="{curr_x:.2f}" y="0" width="{w + 0.5:.2f}" height="9" fill="{color}"/>'
        )
        curr_x += w

    legend_items = []
    for idx, (lang, pct) in enumerate(top_langs):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 196
        y = 92 + row * 26
        color = LANG_COLORS.get(lang, LANG_COLORS["Other"])
        legend_items.append(
            f"""  <g transform="translate({x}, {y})">
    <circle cx="5" cy="-4.5" r="4.5" fill="{color}"/>
    <text x="16" y="0" fill="{t['text']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="12.5" font-weight="500">{html.escape(lang)}</text>
    <text x="176" y="0" text-anchor="end" fill="{t['muted']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="12" font-weight="500">{pct:.1f}%</text>
  </g>"""
        )

    return f"""<svg width="420" height="172" viewBox="0 0 420 172" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Nadil Lokuhetti's Top Languages">
  <defs>
    <linearGradient id="langs-bg-{theme_name}" x1="0" y1="0" x2="420" y2="172" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['bg1']}"/>
      <stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
    <clipPath id="bar-clip-{theme_name}">
      <rect x="0" y="0" width="{int(bar_width)}" height="9" rx="4.5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="419" height="171" rx="10" fill="url(#langs-bg-{theme_name})" stroke="{t['border']}"/>
  <rect x="24" y="20" width="3.5" height="18" rx="1.75" fill="{t['accent']}"/>
  <text x="35" y="34" fill="{t['title']}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="15.5" font-weight="600">Most Used Languages</text>
  <g transform="translate(24, 54)" clip-path="url(#bar-clip-{theme_name})">
    <rect x="0" y="0" width="{int(bar_width)}" height="9" fill="{t['track']}"/>
{chr(10).join(segments)}
  </g>
{chr(10).join(legend_items)}
</svg>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats, top_langs = fetch_github_data()
    for theme in ("dark", "light"):
        (OUT_DIR / f"stats-{theme}.svg").write_text(
            render_stats_svg(stats, theme), encoding="utf-8"
        )
        (OUT_DIR / f"langs-{theme}.svg").write_text(
            render_langs_svg(top_langs, theme), encoding="utf-8"
        )
    print(f"Generated stats for {USERNAME}: {stats}")
    print("Top languages:", [(l, round(p, 1)) for l, p in top_langs])


if __name__ == "__main__":
    main()
