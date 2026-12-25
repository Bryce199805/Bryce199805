import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

# Ensure repo root is importable
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def test_compute_streaks_active_today():
    from scripts.generate_analytics import compute_streaks

    days = [
        ("2026-12-20", 3),
        ("2026-12-21", 5),
        ("2026-12-22", 0),
        ("2026-12-23", 2),
        ("2026-12-24", 4),
        ("2026-12-25", 1),
    ]
    total, current, longest = compute_streaks(days, today_str="2026-12-25")
    assert total == 15
    assert current == 3
    assert longest == 3


def test_compute_streaks_zero_today_active_yesterday():
    from scripts.generate_analytics import compute_streaks

    days = [
        ("2026-12-21", 1),
        ("2026-12-22", 2),
        ("2026-12-23", 3),
        ("2026-12-24", 4),
        ("2026-12-25", 0),
    ]
    total, current, longest = compute_streaks(days, today_str="2026-12-25")
    assert total == 10
    assert current == 4
    assert longest == 4


def test_compute_streaks_year_boundary_and_empty():
    from scripts.generate_analytics import compute_streaks

    assert compute_streaks([], today_str="2026-12-25") == (0, 0, 0)

    days = [
        ("2025-12-30", 2),
        ("2025-12-31", 4),
        ("2026-01-01", 3),
        ("2026-01-02", 0),
        ("2026-01-03", 1),
    ]
    total, current, longest = compute_streaks(days, today_str="2026-01-03")
    assert total == 10
    assert current == 1
    assert longest == 3


def test_aggregate_languages_top_n_and_empty():
    from scripts.generate_analytics import aggregate_languages

    assert aggregate_languages([]) == []
    assert aggregate_languages([{"languages": {"edges": []}}]) == []

    repos = [
        {
            "languages": {
                "edges": [
                    {"size": 500, "node": {"name": "Python", "color": "#3572A5"}},
                    {"size": 200, "node": {"name": "TypeScript", "color": "#3178C6"}},
                    {"size": 100, "node": {"name": "Go", "color": "#00ADD8"}},
                ]
            }
        },
        {
            "languages": {
                "edges": [
                    {"size": 500, "node": {"name": "Python", "color": "#3572A5"}},
                    {"size": 150, "node": {"name": "Vue", "color": "#41b883"}},
                    {"size": 120, "node": {"name": "Shell", "color": "#89e051"}},
                    {"size": 80, "node": {"name": "C++", "color": "#f34b7d"}},
                    {"size": 50, "node": {"name": "HTML", "color": "#e34c26"}},
                ]
            }
        },
    ]
    langs = aggregate_languages(repos, top_n=6)
    assert len(langs) == 6
    assert langs[0]["name"] == "Python"
    assert langs[0]["bytes"] == 1000
    assert pytest.approx(sum(x["percent"] for x in langs), abs=0.2) == 100.0


def test_render_analytics_svg_dark_and_light_valid_xml():
    from scripts.generate_analytics import build_mock_stats, render_analytics_svg

    stats = build_mock_stats("Bryce<>&199805")
    dark_svg = render_analytics_svg(stats, theme="dark")
    light_svg = render_analytics_svg(stats, theme="light")

    for svg, canvas in ((dark_svg, "#0D1117"), (light_svg, "#FFFFFF")):
        root = ET.fromstring(svg)
        assert root.attrib["viewBox"] == "0 0 900 310"
        assert canvas in svg
        assert "<script" not in svg.lower()
        assert "@import" not in svg.lower()
        assert "Bryce&lt;&gt;&amp;199805" in svg


def test_render_analytics_svg_all_zero_activity_and_empty_langs():
    from scripts.generate_analytics import render_analytics_svg

    stats = {
        "username": "Bryce199805",
        "updated_utc": "2026-12-25",
        "total_contributions": 0,
        "current_streak": 0,
        "longest_streak": 0,
        "public_repos": 0,
        "total_stars": 0,
        "recent_days": [(f"2026-11-{d:02d}", 0) for d in range(1, 31)],
        "languages": [],
    }
    svg = render_analytics_svg(stats, theme="dark")
    root = ET.fromstring(svg)
    assert root.attrib["viewBox"] == "0 0 900 310"
    assert "No language data" in svg


def test_cli_mock_generates_both_svgs_and_missing_token_fails(tmp_path, monkeypatch):
    from scripts.generate_analytics import main

    rc = main(["--mock", "--username", "Bryce199805", "--output-dir", str(tmp_path)])
    assert rc == 0

    dark_file = tmp_path / "github-analytics-dark.svg"
    light_file = tmp_path / "github-analytics-light.svg"
    assert dark_file.exists()
    assert light_file.exists()
    ET.parse(dark_file)
    ET.parse(light_file)

    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    rc_fail = main(["--username", "Bryce199805", "--output-dir", str(tmp_path)])
    assert rc_fail != 0


def test_render_analytics_svg_escapes_truncated_language_and_attribute_quotes():
    from scripts.generate_analytics import build_mock_stats, render_analytics_svg

    stats = build_mock_stats('Bryce"199805')
    stats["languages"] = [
        {"name": "1234567&890", "color": '#3572A5" onload="x', "bytes": 100, "percent": 100.0},
    ]
    svg = render_analytics_svg(stats, theme="dark")
    ET.fromstring(svg)
    assert "&am…" not in svg
    assert 'onload="x' not in svg

