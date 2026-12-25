#!/usr/bin/env python3
"""Generate self-hosted dark & light GitHub Analytics SVGs for Bryce199805.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"

PALETTES = {
    "dark": {
        "canvas": "#0D1117",
        "card": "#161B22",
        "subcard": "#11161D",
        "border": "#30363D",
        "grid": "#21262D",
        "primary": "#58A6FF",
        "secondary": "#A371F7",
        "tertiary": "#3FB950",
        "warm": "#F78166",
        "text": "#E6EDF3",
        "muted": "#8B949E",
        "glow_opacity": "0.18",
        "area_top_opacity": "0.35",
        "area_bot_opacity": "0.02",
    },
    "light": {
        "canvas": "#FFFFFF",
        "card": "#F6F8FA",
        "subcard": "#FFFFFF",
        "border": "#D0D7DE",
        "grid": "#E5E9F0",
        "primary": "#0969DA",
        "secondary": "#8250DF",
        "tertiary": "#1A7F37",
        "warm": "#BC4C00",
        "text": "#1F2328",
        "muted": "#57606A",
        "glow_opacity": "0.10",
        "area_top_opacity": "0.24",
        "area_bot_opacity": "0.02",
    },
}

FONT_SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def compute_streaks(days: list[tuple[str, int]], today_str: str) -> tuple[int, int, int]:
    """Compute (total_contributions, current_streak, longest_streak).

    `days` is a sequence of (YYYY-MM-DD, count). Dates strictly after `today_str`
    are ignored. If `today_str` has 0 commits, `current_streak` is evaluated
    ending at yesterday so an active streak is not prematurely reset.
    """
    if not days:
        return (0, 0, 0)

    today = dt.date.fromisoformat(today_str)
    by_date: dict[dt.date, int] = {}
    for date_str, count in days:
        d = dt.date.fromisoformat(date_str)
        if d > today:
            continue
        by_date[d] = max(by_date.get(d, 0), max(0, int(count)))

    if not by_date:
        return (0, 0, 0)

    total = sum(by_date.values())
    sorted_dates = sorted(by_date.keys())

    longest = 0
    run = 0
    prev_date: dt.date | None = None
    for d in sorted_dates:
        if by_date[d] > 0:
            if prev_date is not None and (d - prev_date).days == 1:
                run += 1
            else:
                run = 1
            if run > longest:
                longest = run
        else:
            run = 0
        prev_date = d

    anchor = today if by_date.get(today, 0) > 0 else today - dt.timedelta(days=1)
    current = 0
    cursor = anchor
    while by_date.get(cursor, 0) > 0:
        current += 1
        cursor -= dt.timedelta(days=1)

    return (total, current, longest)


def aggregate_languages(repos: list[dict], top_n: int = 6) -> list[dict]:
    """Aggregate language byte totals across repositories and return top N."""
    totals: dict[str, int] = {}
    colors: dict[str, str] = {}

    for repo in repos:
        edges = (repo.get("languages") or {}).get("edges") or []
        for edge in edges:
            size = int(edge.get("size") or 0)
            node = edge.get("node") or {}
            name = node.get("name")
            if not name or size <= 0:
                continue
            totals[name] = totals.get(name, 0) + size
            if name not in colors and node.get("color"):
                colors[name] = node["color"]

    if not totals:
        return []

    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    top_total = sum(size for _, size in ranked)
    if top_total <= 0:
        return []

    result = []
    for name, size in ranked:
        result.append(
            {
                "name": name,
                "color": colors.get(name, "#8B949E"),
                "bytes": size,
                "percent": round((size / top_total) * 100.0, 1),
            }
        )
    return result


def _graphql_request(query: str, variables: dict, token: str) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Bryce199805-Profile-Analytics",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data and data["errors"]:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]


def fetch_github_stats(username: str, token: str, tz_offset_hours: int = 8) -> dict:
    """Fetch contribution history, streaks, stars, and language stats via GraphQL."""
    user_query = """
    query($login: String!, $after: String) {
      user(login: $login) {
        contributionsCollection {
          contributionYears
        }
        repositories(
          first: 100
          after: $after
          ownerAffiliations: OWNER
          isFork: false
          privacy: PUBLIC
        ) {
          pageInfo {
            hasNextPage
            endCursor
          }
          nodes {
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node {
                  name
                  color
                }
              }
            }
          }
        }
      }
    }
    """

    repos: list[dict] = []
    years: list[int] = []
    cursor: str | None = None
    while True:
        data = _graphql_request(user_query, {"login": username, "after": cursor}, token)
        user = data.get("user")
        if not user:
            raise RuntimeError(f"GitHub user not found: {username}")
        if not years:
            years = user["contributionsCollection"].get("contributionYears") or []
        repo_conn = user["repositories"]
        repos.extend(repo_conn.get("nodes") or [])
        if repo_conn["pageInfo"]["hasNextPage"]:
            cursor = repo_conn["pageInfo"]["endCursor"]
        else:
            break

    year_query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """

    all_days: dict[str, int] = {}
    for yr in sorted(set(years)):
        ydata = _graphql_request(
            year_query,
            {
                "login": username,
                "from": f"{yr}-01-01T00:00:00Z",
                "to": f"{yr}-12-31T23:59:59Z",
            },
            token,
        )
        weeks = (
            ydata["user"]["contributionsCollection"]["contributionCalendar"].get("weeks")
            or []
        )
        for week in weeks:
            for day in week.get("contributionDays") or []:
                d_str = day["date"]
                cnt = int(day["contributionCount"])
                all_days[d_str] = max(all_days.get(d_str, 0), cnt)

    now_utc = dt.datetime.now(dt.timezone.utc)
    local_today = (now_utc + dt.timedelta(hours=tz_offset_hours)).date()
    today_str = local_today.isoformat()

    day_list = sorted(all_days.items())
    total_contrib, curr_streak, long_streak = compute_streaks(day_list, today_str=today_str)

    # Build contiguous trailing 60-day window ending at local_today
    recent_days: list[tuple[str, int]] = []
    for offset in range(59, -1, -1):
        d = (local_today - dt.timedelta(days=offset)).isoformat()
        recent_days.append((d, all_days.get(d, 0)))

    total_stars = sum(int(r.get("stargazerCount") or 0) for r in repos)
    languages = aggregate_languages(repos, top_n=6)

    return {
        "username": username,
        "updated_utc": now_utc.strftime("%Y-%m-%d"),
        "total_contributions": total_contrib,
        "current_streak": curr_streak,
        "longest_streak": long_streak,
        "public_repos": len(repos),
        "total_stars": total_stars,
        "recent_days": recent_days,
        "languages": languages,
    }


def build_mock_stats(username: str = "Bryce199805") -> dict:
    """Deterministic sample dataset for offline local preview and testing."""
    end_date = dt.date(2026, 12, 25)
    recent_days: list[tuple[str, int]] = []
    for i in range(60):
        d = end_date - dt.timedelta(days=59 - i)
        val = int(max(0, round(6 + 5 * math.sin(i * 0.35) + 3 * math.cos(i * 0.8))))
        recent_days.append((d.isoformat(), val))

    return {
        "username": username,
        "updated_utc": "2026-12-25",
        "total_contributions": 5853,
        "current_streak": 12,
        "longest_streak": 164,
        "public_repos": 12,
        "total_stars": 14,
        "recent_days": recent_days,
        "languages": [
            {"name": "Python", "color": "#3572A5", "bytes": 420000, "percent": 42.0},
            {"name": "TypeScript", "color": "#3178C6", "bytes": 195000, "percent": 19.5},
            {"name": "Vue", "color": "#41B883", "bytes": 135000, "percent": 13.5},
            {"name": "Go", "color": "#00ADD8", "bytes": 110000, "percent": 11.0},
            {"name": "Shell", "color": "#89E051", "bytes": 85000, "percent": 8.5},
            {"name": "C++", "color": "#F34B7D", "bytes": 55000, "percent": 5.5},
        ],
    }


def _smooth_svg_path(points: list[tuple[float, float]]) -> str:
    """Create a smooth cubic Bezier SVG path through (x, y) points."""
    if not points:
        return ""
    if len(points) == 1:
        x, y = points[0]
        return f"M {x:.2f} {y:.2f}"

    parts = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        cx = (x0 + x1) / 2.0
        parts.append(f"C {cx:.2f} {y0:.2f}, {cx:.2f} {y1:.2f}, {x1:.2f} {y1:.2f}")
    return " ".join(parts)


def _esc(value: object) -> str:
    """XML-escape text and attribute values including quotes."""
    return escape(str(value), {'"': "&quot;", "'": "&apos;"})


def render_analytics_svg(stats: dict, theme: str = "dark") -> str:
    """Render unified Cyber-Research GitHub Analytics SVG (900x310)."""
    if theme not in PALETTES:
        raise ValueError(f"Unsupported theme: {theme}")
    p = PALETTES[theme]

    username = _esc(stats.get("username", "Bryce199805"))
    updated = _esc(stats.get("updated_utc", ""))
    total_contrib = f"{int(stats.get('total_contributions', 0)):,}"
    curr_streak = f"{int(stats.get('current_streak', 0))}d"
    long_streak = f"{int(stats.get('longest_streak', 0))}d"
    repos_stars = f"{int(stats.get('public_repos', 0))} / ★{int(stats.get('total_stars', 0))}"

    # KPI card geometry: 4 cards spanning x=24..876 (width 852, gap 12 => each 204)
    kpis = [
        ("TOTAL CONTRIBUTIONS", total_contrib, p["primary"]),
        ("CURRENT STREAK", curr_streak, p["tertiary"]),
        ("LONGEST STREAK", long_streak, p["secondary"]),
        ("REPOS / STARS", repos_stars, p["warm"]),
    ]
    kpi_svg_parts: list[str] = []
    for idx, (label, value, accent) in enumerate(kpis):
        kx = 24 + idx * 216
        kpi_svg_parts.append(
            f"""
    <g transform="translate({kx}, 52)">
      <rect width="204" height="66" rx="10" fill="{p['subcard']}" stroke="{p['border']}" stroke-width="1"/>
      <rect x="1" y="1" width="202" height="3" rx="1.5" fill="{accent}" opacity="0.85"/>
      <text x="14" y="25" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="{p['muted']}">{escape(label)}</text>
      <text x="14" y="51" font-family="{FONT_SANS}" font-size="22" font-weight="700" fill="{p['text']}">{escape(value)}</text>
    </g>"""
        )

    # 60-day activity curve inside panel x=24..562, y=132..290
    chart_x0, chart_y0 = 60.0, 172.0
    chart_w, chart_h = 482.0, 92.0
    chart_bottom = chart_y0 + chart_h

    recent_days: list[tuple[str, int]] = list(stats.get("recent_days") or [])
    if not recent_days:
        recent_days = [("—", 0)]
    counts = [max(0, int(c)) for _, c in recent_days]
    max_count = max(counts) if counts else 0
    y_scale_max = max(max_count, 1)

    n_pts = len(recent_days)
    coords: list[tuple[float, float]] = []
    for i, cnt in enumerate(counts):
        x = chart_x0 + (chart_w * i / max(n_pts - 1, 1))
        ratio = cnt / y_scale_max if max_count > 0 else 0.0
        y = chart_bottom - ratio * (chart_h - 6.0)
        coords.append((x, y))

    line_d = _smooth_svg_path(coords)
    if len(coords) >= 2:
        area_d = (
            f"{line_d} L {coords[-1][0]:.2f} {chart_bottom:.2f} "
            f"L {coords[0][0]:.2f} {chart_bottom:.2f} Z"
        )
    else:
        cx, cy = coords[0]
        area_d = f"M {cx:.2f} {cy:.2f} L {cx:.2f} {chart_bottom:.2f} Z"

    # Peak marker
    peak_idx = counts.index(max_count)
    peak_x, peak_y = coords[peak_idx]
    peak_label = f"Peak: {max_count}" if max_count > 0 else "No recent commits"
    peak_text_anchor = "end" if peak_x > chart_x0 + chart_w * 0.72 else "start"
    peak_dx = -8 if peak_text_anchor == "end" else 8

    # Grid lines + Y labels
    grid_parts: list[str] = []
    for frac, val in ((0.0, max_count), (0.5, max_count // 2), (1.0, 0)):
        gy = chart_y0 + frac * chart_h
        grid_parts.append(
            f'<line x1="{chart_x0:.1f}" y1="{gy:.1f}" x2="{chart_x0 + chart_w:.1f}" y2="{gy:.1f}" '
            f'stroke="{p["grid"]}" stroke-width="1" stroke-dasharray="3 3"/>'
        )
        grid_parts.append(
            f'<text x="{chart_x0 - 8:.1f}" y="{gy + 3.5:.1f}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="9.5" fill="{p["muted"]}">{val}</text>'
        )

    # Sparse date ticks (4 labels)
    tick_indices = sorted({0, n_pts // 3, (2 * n_pts) // 3, n_pts - 1})
    tick_parts: list[str] = []
    for ti in tick_indices:
        tx = coords[ti][0]
        raw_d = recent_days[ti][0]
        lbl = escape(raw_d[5:] if len(raw_d) >= 10 else raw_d)
        anchor = "start" if ti == 0 else ("end" if ti == n_pts - 1 else "middle")
        tick_parts.append(
            f'<text x="{tx:.1f}" y="{chart_bottom + 16:.1f}" text-anchor="{anchor}" '
            f'font-family="{FONT_MONO}" font-size="9.5" fill="{p["muted"]}">{lbl}</text>'
        )

    # Top Languages panel x=578..876, y=132..290
    languages: list[dict] = list(stats.get("languages") or [])[:6]
    bar_x, bar_y, bar_w, bar_h = 596.0, 174.0, 262.0, 10.0
    lang_parts: list[str] = []
    if not languages:
        lang_parts.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
            f'rx="5" fill="{p["grid"]}"/>'
        )
        lang_parts.append(
            f'<text x="{bar_x + bar_w / 2:.1f}" y="232" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="11" fill="{p["muted"]}">No language data</text>'
        )
    else:
        cursor_x = bar_x
        total_pct = sum(max(0.0, float(l.get("percent", 0.0))) for l in languages) or 100.0
        for i, lang in enumerate(languages):
            pct = max(0.0, float(lang.get("percent", 0.0)))
            seg_w = (bar_w - (cursor_x - bar_x)) if i == len(languages) - 1 else bar_w * (pct / total_pct)
            color = _esc(lang.get("color") or p["primary"])
            lang_parts.append(
                f'<rect x="{cursor_x:.2f}" y="{bar_y:.1f}" width="{max(seg_w, 0.0):.2f}" '
                f'height="{bar_h:.1f}" fill="{color}" clip-path="url(#langBarClip)"/>'
            )
            cursor_x += seg_w

        # 2 columns x 3 rows legend
        for i, lang in enumerate(languages):
            col = i % 2
            row = i // 2
            lx = 596 + col * 134
            ly = 208 + row * 28
            color = _esc(lang.get("color") or p["primary"])
            raw_lname = str(lang.get("name", ""))
            if len(raw_lname) > 11:
                raw_lname = raw_lname[:10] + "…"
            lname = _esc(raw_lname)
            lpct = f"{float(lang.get('percent', 0.0)):.1f}%"
            lang_parts.append(
                f'<circle cx="{lx + 5}" cy="{ly - 3.5}" r="4.2" fill="{color}"/>'
                f'<text x="{lx + 15}" y="{ly}" font-family="{FONT_SANS}" font-size="11.5" '
                f'font-weight="600" fill="{p["text"]}">{lname}</text>'
                f'<text x="{lx + 124}" y="{ly}" text-anchor="end" font-family="{FONT_MONO}" '
                f'font-size="10.5" fill="{p["muted"]}">{lpct}</text>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="310" viewBox="0 0 900 310" role="img" aria-label="GitHub Analytics for {username}">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="{p['area_top_opacity']}"/>
      <stop offset="100%" stop-color="{p['primary']}" stop-opacity="{p['area_bot_opacity']}"/>
    </linearGradient>
    <linearGradient id="lineGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p['secondary']}"/>
      <stop offset="50%" stop-color="{p['primary']}"/>
      <stop offset="100%" stop-color="{p['tertiary']}"/>
    </linearGradient>
    <radialGradient id="topGlow" cx="15%" cy="0%" r="55%">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="{p['glow_opacity']}"/>
      <stop offset="100%" stop-color="{p['primary']}" stop-opacity="0"/>
    </radialGradient>
    <filter id="lineGlow" x="-10%" y="-20%" width="120%" height="140%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="langBarClip">
      <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="5"/>
    </clipPath>
    <style>
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .live-dot {{ animation: pulseDot 2.4s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Outer Card -->
  <rect width="900" height="310" rx="14" fill="{p['canvas']}"/>
  <rect x="0.75" y="0.75" width="898.5" height="308.5" rx="13.5" fill="{p['card']}" stroke="{p['border']}" stroke-width="1.2"/>
  <rect x="1" y="1" width="898" height="308" rx="13" fill="url(#topGlow)"/>

  <!-- Header -->
  <circle cx="32" cy="28" r="4.5" fill="{p['tertiary']}" class="live-dot"/>
  <text x="45" y="32" font-family="{FONT_MONO}" font-size="12" font-weight="700" letter-spacing="1.2" fill="{p['text']}">GITHUB ANALYTICS</text>
  <text x="196" y="32" font-family="{FONT_MONO}" font-size="11.5" fill="{p['muted']}">· @{username}</text>
  <text x="876" y="32" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{p['muted']}">UPDATED {updated} UTC</text>

  <!-- KPI Row -->
  {''.join(kpi_svg_parts)}

  <!-- Left Panel: 60-Day Activity Curve -->
  <rect x="24" y="132" width="538" height="158" rx="10" fill="{p['subcard']}" stroke="{p['border']}" stroke-width="1"/>
  <text x="40" y="154" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="0.9" fill="{p['text']}">60-DAY CONTRIBUTION ACTIVITY</text>
  <text x="546" y="154" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{p['primary']}">{escape(peak_label)}</text>
  {''.join(grid_parts)}
  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="url(#lineGrad)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" filter="url(#lineGlow)"/>
  <circle cx="{peak_x:.2f}" cy="{peak_y:.2f}" r="4.5" fill="{p['canvas']}" stroke="{p['primary']}" stroke-width="2.2"/>
  <text x="{peak_x + peak_dx:.2f}" y="{max(peak_y - 6, chart_y0 + 10):.2f}" text-anchor="{peak_text_anchor}" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="{p['primary']}">{max_count}</text>
  {''.join(tick_parts)}

  <!-- Right Panel: Top Languages -->
  <rect x="578" y="132" width="298" height="158" rx="10" fill="{p['subcard']}" stroke="{p['border']}" stroke-width="1"/>
  <text x="596" y="154" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="0.9" fill="{p['text']}">TOP LANGUAGES</text>
  <text x="858" y="154" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{p['muted']}">PUBLIC REPOS</text>
  {''.join(lang_parts)}
</svg>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate dark & light GitHub Analytics SVGs.")
    parser.add_argument("--username", default="Bryce199805", help="GitHub login username")
    parser.add_argument("--output-dir", default="dist", help="Directory to write SVG files")
    parser.add_argument("--timezone-offset", type=int, default=8, help="UTC offset in hours for streak anchor")
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock data instead of GitHub API")
    args = parser.parse_args(argv)

    if args.mock:
        stats = build_mock_stats(args.username)
    else:
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if not token:
            print(
                "Error: GITHUB_TOKEN environment variable is required unless --mock is set.",
                file=sys.stderr,
            )
            return 1
        try:
            stats = fetch_github_stats(
                username=args.username,
                token=token,
                tz_offset_hours=args.timezone_offset,
            )
        except (urllib.error.URLError, RuntimeError, KeyError, ValueError) as exc:
            print(f"Error fetching GitHub stats for {args.username}: {exc}", file=sys.stderr)
            return 1

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        svg = render_analytics_svg(stats, theme=theme)
        (out_dir / f"github-analytics-{theme}.svg").write_text(svg, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
