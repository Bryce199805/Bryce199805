# GitHub Profile Redesign Design Document (`Bryce199805`)

**Date:** 2026-12-25  
**Repository:** `Bryce199805/Bryce199805`  
**Status:** Draft (Pending Review & Approval)

---

## 1. Intent & Why

The current GitHub profile (`README.md`) is an outdated template with multiple broken or stale elements:
- `github-readme-activity-graph.vercel.app` returns `HTTP 402 Payment Required` (broken image in both dark and light modes).
- The `VS Code` Shields badge is missing its icon (`logo=visualstudiocode` was removed from Simple Icons).
- `UHKD` and `RAKD` links return `404`; `ResearchNotes` silently redirects to `Awesome-Distillation`.
- The contribution snake only renders a dark variant (`github-snake-dark.svg`) with no light-mode counterpart.
- The content does not reflect Bryce's recent top-tier academic publication (`CoCaRS`, AAAI 2027) or recent engineering tools (`ccf-journal`, `paper-skills`, `MemoPad`, `copilot-api-monitor`, expanded `technicalDoc`).

This redesign starts from a clean slate to build a **modern, visually striking ("炫酷")** GitHub profile with a **60% Research / 40% Engineering** balance, unified dark/light visual identity, and zero fragile third-party analytics dependencies.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- **Research-led 6:4 positioning:** Establish Bryce immediately as a Ph.D. Candidate at Harbin Engineering University focusing on Knowledge Distillation, Model Compression, and Representation Learning, headlined by **CoCaRS (AAAI 2027)**, supported by research tooling and solid full-stack/Linux engineering projects.
- **High-craft, distinctive visual polish:** Replace generic template widgets (`capsule-render`, Giphy GIFs, mismatched cards) with custom animated SVGs tailored to the Knowledge Distillation theme and a cohesive dark/light palette.
- **Reliability by architecture:** Eliminate external analytics services that can rate-limit or return `402` by self-generating analytics SVGs via GitHub Actions on the `output` branch alongside the dual-theme contribution snake.
- **Complete dark/light mode fidelity:** Every SVG visual (Hero Banner, Publication Card, Analytics Dashboard, Contribution Snake, Tech Stack icons) adapts seamlessly to `prefers-color-scheme: dark` and `prefers-color-scheme: light`.

### Non-Goals
- Do **not** include `RSD` (explicitly confirmed not Bryce's work), legacy `CAE2_*` repos, or 404 repos (`UHKD`, `RAKD`).
- Do **not** add external social/academic links (Google Scholar, ORCID, blog, etc.) in this pass—keep contact minimal (Email + GitHub) with an easy-to-extend structure for future additions.
- Do **not** preserve legacy sections from the old `README.md` (old YAML bio block, Quick Facts, Profile Views counter, Giphy icon, Capsule Render waves).
- Do **not** delete or alter unrelated files (`LICENSE`, `dummy_update.md`).

### Anti-Goals
- Depending on public third-party Vercel card renderers (`github-readme-activity-graph`, `github-readme-stats`, `streak-stats.demolab.com`) for core analytics.
- Using SVG `<script>` or remote `@import` Google Fonts (blocked by GitHub's `<img>` / Camo CSP).
- Polluting `main` branch commit history with automated 12-hour SVG update commits (all generated assets must continue targeting the `output` branch).

---

## 3. Platform & Technical Constraints

1. **GitHub Markdown Sanitization:** No inline `<style>` tags, `<script>`, or arbitrary CSS classes in `README.md`. Layout relies on Markdown + safe HTML (`<div>`, `<picture>`, `<source>`, `<img>`, `<table>`, `<a>`, `<sub>`, `<sup>`).
2. **GitHub SVG Rendering Rules:** SVGs embedded via `<img>` / `<picture>` support inline `<style>` with CSS `@keyframes`, SMIL `<animate>`/`<animateTransform>`, `<linearGradient>`, `<radialGradient>`, and `<filter>` glow effects. They **cannot** execute JavaScript or load external fonts—all typography must use reliable system/monospace font stacks (`'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif` and `'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace`).
3. **GitHub Actions Permissions & Auth:**
   - Default `GITHUB_TOKEN` can query GitHub GraphQL API for public contributions (`contributionsCollection`) and owned public repository metadata (`stargazerCount`, `languages`) without extra user setup.
   - To allow optional private-contribution inclusion later without code changes, the workflow passes `${{ secrets.PROFILE_TOKEN || github.token }}`.
   - Single workflow pushes all generated assets atomically to the `output` branch via `crazy-max/ghaction-github-pages@v4` to prevent branch push races or accidental deletion of sibling generated SVGs.
4. **Asset Paths:**
   - Handcrafted static animated SVGs live on `main` under `assets/` and are referenced with relative paths (`./assets/...`).
   - Auto-generated SVGs live on the `output` branch and are referenced via `https://raw.githubusercontent.com/Bryce199805/Bryce199805/output/<filename>.svg`.
   - Note: First run of the updated workflow on GitHub will populate the new `output` branch SVGs (`github-analytics-dark.svg`, `github-analytics-light.svg`, `github-snake-dark.svg`, `github-snake-light.svg`).

---

## 4. Approaches Considered

### Approach 1: Custom Repo Animated SVGs + GitHub Actions Self-Generated Analytics *(Selected)*
- **How:** Handcraft dual-theme animated SVGs in `assets/` (Knowledge Distillation Hero Banner + AAAI 2027 CoCaRS Showcase Card) and build a zero-dependency Python 3 script in `scripts/generate_analytics.py` invoked by a unified GitHub Action alongside dual-theme `Platane/snk` to publish unified-theme analytics & snake SVGs to `output`. Use `skillicons.dev` (verified `HTTP/2 200`, Cloudflare-backed, dark/light aware) for tech stack icons.
- **Trade-offs:** Highest visual uniqueness, 100% consistent color system, and virtually zero external failure risk; adds `assets/` and a small Python generator script to maintain.

### Approach 2: Custom Hero SVG + Third-Party Hosted Analytics
- **How:** Custom Hero Banner in `assets/`, but keep hosted third-party services (`streak-stats.demolab.com`, `github-profile-summary-cards`) for stats.
- **Trade-offs:** Less code in repo, but leaves core profile charts exposed to future third-party rate limits / `402` errors and mismatched visual styles.

### Approach 3: Pure Geek Dashboard (`lowlighter/metrics` + Actions Plugins)
- **How:** Rely on off-the-shelf GitHub Action renderers (e.g., 3D isometric calendar) without custom visual branding SVGs.
- **Trade-offs:** Zero handcrafted SVG maintenance, but feels like a generic developer dashboard rather than a distinctive research-led profile.

**Decision:** User selected **Approach 1** for maximum visual impact ("搞炫酷一点") and long-term reliability.

---

## 5. Detailed Design

### 5.1 Unified Visual System

All handcrafted SVGs, generated analytics SVGs, and snake palettes share one cohesive "Cyber-Research / Tokyo-Night Inspired" color system:

| Token | Dark Mode | Light Mode | Usage |
| :--- | :--- | :--- | :--- |
| Canvas | `#0D1117` | `#FFFFFF` | Outer background matching GitHub UI |
| Card Surface | `#161B22` | `#F6F8FA` | Card containers & KPI tiles |
| Border | `#30363D` | `#D0D7DE` | Crisp 1px card strokes |
| Primary Accent | `#58A6FF` | `#0969DA` | Primary highlights, chart line, active links |
| Secondary Accent | `#A371F7` | `#8250DF` | Distillation glow, AAAI venue highlight |
| Tertiary Accent | `#3FB950` | `#1A7F37` | Live status pulse, streak/positive indicator |
| Warm Accent | `#F78166` | `#BC4C00` | Secondary highlight / language contrast |
| Text Primary | `#E6EDF3` | `#1F2328` | Headings & primary metrics |
| Text Muted | `#8B949E` | `#57606A` | Subtitles, labels, axes |

### 5.2 Page Structure & 6:4 Content Hierarchy (`README.md`)

1. **Hero Banner (`assets/hero-dark.svg` & `assets/hero-light.svg`)**
   - `viewBox="0 0 900 280"`, full-width `<picture>`.
   - **Left (~58%):**
     - Pulsing emerald status badge: `● PH.D. CANDIDATE · HARBIN ENGINEERING UNIVERSITY`
     - Bold gradient display title: `Bryce Yu` with subtle monospace handle `@Bryce199805`
     - Research focus pills: `Knowledge Distillation` · `Model Compression` · `Representation Learning`
     - Motto line in terminal style: `> Compress the model, not the ambition.` (with subtle blinking cursor animation).
   - **Right (~42%):**
     - Custom animated **Knowledge Distillation** vector illustration: a dense multi-node "Teacher" neural graph (cyan/violet glow) streaming animated light packets along curved bezier pathways (via SVG `<animateMotion>` / `stroke-dashoffset` CSS animation) into a sleek, compact geometric "Student" core.
   - Subtle technical grid backdrop + soft radial glow corners, crisp in both dark and light modes.

2. **Selected Publication Showcase — Research Centerpiece (`assets/pub-cocars-dark.svg` & `assets/pub-cocars-light.svg`)**
   - Wrapped in `<a href="https://github.com/Bryce199805/CoCaRS">` so the entire showcase card is clickable.
   - `viewBox="0 0 900 156"`.
   - Left glowing gradient accent bar + `AAAI 2027` high-contrast venue pill + animated subtle shimmer/pulse indicator.
   - Paper Title: **CoCaRS: Correlation Calibration-Based Redundancy Suppression for Heterogeneous Knowledge Distillation**.
   - Metadata chips: `Heterogeneous KD` · `Redundancy Suppression` · `Official Repository ↗`.

3. **Research & Academic Workflow (Part of 60% Research)**
   - Clean 3-column HTML table (`width="33%"` each) with concise titles, role tags, and 1–2 line descriptions:
     - **[Awesome-Distillation](https://github.com/Bryce199805/Awesome-Distillation)** — Curated Knowledge Distillation papers, reading notes & Ph.D. research archive.
     - **[ccf-journal](https://github.com/Bryce199805/ccf-journal)** — Searchable CCF journal & conference directory with Impact Factor, CAS/JCR partitions & cross-device sync *(React 19 · TypeScript · Tailwind v4)*.
     - **[paper-skills](https://github.com/Bryce199805/paper-skills)** — Portable AI CLI skill bundle for structured CV/ML/DL paper reading & peer-review workflows *(Python · SKILL.md)*.

4. **Engineering & Dev Tools (40% Engineering)**
   - Clean 2×2 HTML card table (`width="50%"` each):
     - **[MemoPad](https://github.com/Bryce199805/MemoPad)** — Cross-platform desktop widget & web manager for todos and countdowns with multi-device sync *(Go · Vue 3 · Tauri 2)*.
     - **[shell-tools-lite](https://github.com/Bryce199805/shell-tools-lite)** — Lightweight, portable Linux shell utilities for GPU monitoring, process filtering & job control *(Shell)*.
     - **[technicalDoc](https://github.com/Bryce199805/technicalDoc)** — 130+ structured engineering notes across 9 topics covering Linux, C++, Node.js & infrastructure.
     - **[copilot-api-monitor](https://github.com/Bryce199805/copilot-api-monitor)** — Unified dark-themed dashboard for monitoring multi-account Copilot API quotas & models *(Vue 3 · Node.js · Docker)*.

5. **Tech Stack**
   - Dual-theme `<picture>` blocks powered by `skillicons.dev` (`theme=dark` / `theme=light`), organized into two crisp rows to echo the 6:4 split:
     - **Research & Core:** `py,pytorch,cpp,go,bash,latex`
     - **Engineering & Web:** `ts,react,vue,tauri,nodejs,linux,docker,git,vscode`
   - *(Note: Builder should verify all listed icon IDs return `200 OK` on `skillicons.dev` and drop/substitute any unsupported ID, e.g. `latex` if absent.)*

6. **GitHub Analytics & Contribution Snake (Self-Hosted via `output` Branch)**
   - **Analytics Dashboard (`github-analytics-dark.svg` & `github-analytics-light.svg`)**
     - Generated by `scripts/generate_analytics.py` (`viewBox="0 0 900 310"`).
     - **Header strip:** `GITHUB ANALYTICS · @Bryce199805` + `Updated YYYY-MM-DD UTC`.
     - **KPI Row (4 cards):**
       1. `Total Contributions` (all-time sum across all contribution years returned by GraphQL)
       2. `Current Streak` (days, computed in `Asia/Shanghai` UTC+8 so late-night commits match Bryce's timezone)
       3. `Longest Streak` (all-time longest consecutive active days)
       4. `Public Repos / Stars` (non-fork public repo count & total star count)
     - **Bottom-Left Panel (~62% width): 60-Day Contribution Activity Curve**
       - Smooth SVG polyline/path with translucent cyan-to-transparent vertical area gradient, glowing stroke, peak marker, horizontal subtle grid lines, and sparse date ticks.
     - **Bottom-Right Panel (~38% width): Top Languages**
       - Stacked rounded progress bar + top 6 languages (by byte size across non-fork owned public repos) with color dots and percentage labels.
   - **Dual-Theme Contribution Snake (`github-snake-dark.svg` & `github-snake-light.svg`)**
     - Rendered below analytics via `<picture>` using unified dark/light palettes matching Section 5.1.

7. **Connect Footer**
   - Clean, centered minimal links: **Email** (`mailto:bryce199805@gmail.com`) and **GitHub** (`https://github.com/Bryce199805`), styled to match the unified accent palette and ready for future additions (Google Scholar, ORCID, personal site).

### 5.3 Automation & Script Specification

- **Script:** `scripts/generate_analytics.py`
  - Uses Python 3 standard library only (`urllib.request`, `json`, `datetime`, `argparse`, `pathlib`, `xml.sax.saxutils`).
  - CLI interface:
    - `--username <login>` (default: `Bryce199805`)
    - `--output-dir <path>` (default: `dist`)
    - `--timezone-offset <hours>` (default: `8` for `Asia/Shanghai`)
    - `--mock` (optional flag: generates deterministic sample data locally without network/token for visual testing and unit tests)
  - Data fetching via GitHub GraphQL API (`https://api.github.com/graphql`) using `GITHUB_TOKEN` env var:
    1. Query `contributionYears` + public non-fork owned repos (`stargazerCount`, `languages(first: 10)`).
    2. For each year in `contributionYears`, fetch `contributionsCollection(from, to)` daily calendar days.
    3. Deduplicate/sort calendar days, compute `total_contributions`, `current_streak` (counting today or yesterday if today has 0 commits yet, aligned to UTC+8), `longest_streak`, and the trailing 60-day daily series.
    4. Aggregate language byte sizes across non-fork owned public repos and compute top 6 percentages.
  - Pure calculation functions (`compute_streaks`, `aggregate_languages`, `render_analytics_svg`) separated from HTTP I/O so unit tests (`tests/test_generate_analytics.py`) can thoroughly verify streak edge cases, zero-contribution handling, XML escaping, and valid SVG output.

- **Workflow:** `.github/workflows/profile-assets.yml` (replaces `.github/workflows/snake.yml` so one atomic workflow owns the `output` branch)
  - Triggers: `schedule` (`0 */12 * * *`), `workflow_dispatch`, and `push` to `main`.
  - Permissions: `contents: write`.
  - Steps:
    1. `actions/checkout@v4`
    2. `Platane/snk/svg-only@v3` generating `dist/github-snake-dark.svg` and `dist/github-snake-light.svg` with theme-matched dot/snake colors.
    3. `actions/setup-python@v5` (Python 3.12) and run `python3 scripts/generate_analytics.py --username ${{ github.repository_owner }} --output-dir dist` with `GITHUB_TOKEN: ${{ secrets.PROFILE_TOKEN || github.token }}`.
    4. `crazy-max/ghaction-github-pages@v4` deploying `dist` to `output` branch.

---

## 6. Builder Discretion

The following details are explicitly left to the builder:
- Exact SVG path coordinates, node positions, glow blur radii, and animation durations/easings for the Knowledge Distillation Hero Banner and CoCaRS Showcase Card (as long as they adhere to Section 5.1 palette, Section 3 CSP rules, and visually clean dark/light rendering).
- Exact spacing, border radius, and font sizes within the analytics SVG panels (keeping legibility high at GitHub's ~830–900px README container width).
- Whether `skillicons.dev` icon ordering or `perline` parameter is tuned for cleanest visual balance on desktop and mobile.
- Optional subtle animated SVG divider between major sections if it enhances visual cohesion without clutter.

---

## 7. Verification Criteria

Before considering implementation complete:
1. All unit tests for `scripts/generate_analytics.py` pass (streak calculation including today-0/yesterday-active, year boundaries, empty repos, language aggregation, valid well-formed XML/SVG parsing).
2. All handcrafted SVGs (`assets/*.svg`) and mock-generated analytics SVGs parse cleanly as valid XML with zero `<script>` or external `@import` font references, and are visually inspected (rendered via headless browser or image check) in both dark and light backgrounds.
3. Every external URL in `README.md` (repo links, `skillicons.dev` URLs) is verified `HTTP 200` (note: `output` branch new SVGs become `200` once the workflow runs on GitHub after push; the existing `github-snake-dark.svg` path stays compatible).
4. Workflow YAML syntax is valid and `.github/workflows/snake.yml` is cleanly superseded without duplicate `output`-branch pushers.
