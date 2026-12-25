import re
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"

EXPECTED_SVGS = [
    ("hero-dark.svg", "0 0 900 280"),
    ("hero-light.svg", "0 0 900 280"),
    ("pub-cocars-dark.svg", "0 0 900 156"),
    ("pub-cocars-light.svg", "0 0 900 156"),
    ("pub-jcrd-survey-dark.svg", "0 0 900 156"),
    ("pub-jcrd-survey-light.svg", "0 0 900 156"),
    ("divider-dark.svg", "0 0 900 16"),
    ("divider-light.svg", "0 0 900 16"),
]


def test_all_handcrafted_svgs_exist_and_parse():
    for filename, expected_viewbox in EXPECTED_SVGS:
        path = ASSETS_DIR / filename
        assert path.exists(), f"Missing asset: {path}"
        tree = ET.parse(path)
        root = tree.getroot()
        assert root.attrib.get("viewBox") == expected_viewbox, (
            f"{filename} viewBox={root.attrib.get('viewBox')} != {expected_viewbox}"
        )


def test_svgs_comply_with_github_csp():
    for filename, _ in EXPECTED_SVGS:
        content = (ASSETS_DIR / filename).read_text(encoding="utf-8")
        lowered = content.lower()
        assert "<script" not in lowered, f"{filename} must not contain <script>"
        assert "@import" not in lowered, f"{filename} must not contain @import"
        # Strip standard SVG XML namespace declarations before checking remote URLs
        without_xmlns = re.sub(r'xmlns(?::\w+)?="https?://[^"]+"', "", content)
        assert "http://" not in without_xmlns and "https://" not in without_xmlns, (
            f"{filename} must not load remote external URLs"
        )


def test_hero_svgs_content_and_palette():
    for theme, canvas, primary in (("dark", "#0D1117", "#58A6FF"), ("light", "#FFFFFF", "#0969DA")):
        content = (ASSETS_DIR / f"hero-{theme}.svg").read_text(encoding="utf-8")
        assert canvas in content
        assert primary in content
        assert "Hi, I'm Bryce" in content
        assert "Bryce Yu" not in content
        assert 'font-size="44"' not in content
        assert "Harbin Engineering University" in content
        assert "Knowledge Distillation" in content
        assert "heterogeneous" not in content.lower()
        assert "Compress the model, not the ambition." in content
        assert 'xmlns:xlink="http://www.w3.org/1999/xlink"' in content
        assert 'xlink:href="#kdPathTop"' in content


def test_pub_cocars_svgs_content_and_palette():
    for theme, canvas, primary in (("dark", "#0D1117", "#58A6FF"), ("light", "#FFFFFF", "#0969DA")):
        content = (ASSETS_DIR / f"pub-cocars-{theme}.svg").read_text(encoding="utf-8")
        assert canvas in content
        assert primary in content
        assert "AAAI 2027" in content
        assert "CoCaRS" in content
        assert "Heterogeneous Knowledge Distillation" in content


def test_pub_jcrd_survey_svgs_content_and_palette():
    for theme, canvas, accent in (("dark", "#0D1117", "#3FB950"), ("light", "#FFFFFF", "#1A7F37")):
        content = (ASSETS_DIR / f"pub-jcrd-survey-{theme}.svg").read_text(encoding="utf-8")
        assert canvas in content
        assert accent in content
        assert "JCRD 2026" in content
        assert "Knowledge Distillation in Visual Algorithms: A Survey" in content
        assert "EI Indexed" in content
        assert "10.7544/issn1000-1239.202440694" in content
        assert not re.search(r"[\u4e00-\u9fff]", content), "Survey card must stay pure English"


def test_unified_workflow_replaces_snake_yml():
    workflows_dir = REPO_ROOT / ".github" / "workflows"
    new_wf = workflows_dir / "profile-assets.yml"
    old_wf = workflows_dir / "snake.yml"

    assert new_wf.exists(), "Missing .github/workflows/profile-assets.yml"
    assert not old_wf.exists(), "Old .github/workflows/snake.yml must be removed"

    content = new_wf.read_text(encoding="utf-8")
    assert "Platane/snk/svg-only@v3" in content
    assert "dist/github-snake-dark.svg" in content
    assert "dist/github-snake-light.svg" in content
    assert "color_snake=#58a6ff" in content
    assert "color_snake=#0969da" in content
    assert "scripts/generate_analytics.py" in content
    assert "secrets.PROFILE_TOKEN || github.token" in content
    assert "target_branch: output" in content


def test_readme_links_and_constraints():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    # All 6 local assets referenced via absolute raw GitHub URLs for profile README reliability
    for filename, _ in EXPECTED_SVGS:
        assert f"https://raw.githubusercontent.com/Bryce199805/Bryce199805/main/assets/{filename}" in readme, (
            f"README missing raw main asset URL for {filename}"
        )

    # All 4 generated output-branch assets referenced
    for generated in (
        "github-analytics-dark.svg",
        "github-analytics-light.svg",
        "github-snake-dark.svg",
        "github-snake-light.svg",
    ):
        assert f"Bryce199805/Bryce199805/output/{generated}" in readme

    # Required 6:4 projects present
    for repo in (
        "CoCaRS",
        "Awesome-Distillation",
        "ccf-journal",
        "paper-skills",
        "MemoPad",
        "shell-tools-lite",
        "technicalDoc",
        "copilot-api-monitor",
    ):
        assert f"https://github.com/Bryce199805/{repo}" in readme

    assert "https://crad.ict.ac.cn/article/doi/10.7544/issn1000-1239.202440694" in readme

    # Regression check: <source srcset="..."> must never contain unencoded commas
    # because HTML parsers split srcset candidates on ',' (truncating skillicons.dev URLs).
    for srcset_val in re.findall(r'srcset="([^"]+)"', readme):
        assert "," not in srcset_val, f"Unencoded comma in srcset breaks GitHub rendering: {srcset_val}"

    # Forbidden legacy/excluded items absent
    for forbidden in (
        "RSD",
        "/rsd",
        "UHKD",
        "RAKD",
        "activity-graph",
        "capsule-render",
        "giphy.com",
        "visualstudiocode",
        "streak-stats.demolab.com",
    ):
        assert forbidden not in readme, f"Forbidden legacy reference found: {forbidden}"


