---
name: xhs-visual-cards
description: >-
  Generate high-CTR, publication-grade Xiaohongshu (Rednote) visual knowledge cards,
  modular medical/science long-scroll infographics, and matching X Articles 5:2 / 16:9
  editorial covers using a hybrid text-free 2D/3D illustration + 2x Retina HTML/CSS
  rendering pipeline. Use when the user asks to design or batch-render Xiaohongshu
  infographics, health/science posters, comparison cards, or dual-platform X/Rednote
  title covers with crisp zero-distortion CJK typography.
---

# XHS Visual Cards (`xhs-visual-cards`)

Hybrid visual card engine designed for Xiaohongshu (Rednote) and cross-platform X Articles creators. Combines **text-free AI 2D/2.5D/3D illustrations** with **deterministic 2x Retina HTML/CSS rendering** so every poster achieves high visual appeal with zero distorted Chinese characters, zero misrendered numbers, and zero template watermarks.

## Why Hybrid Rendering

- **Pure AI raster cards** often distort dense Chinese text, decimals, and scientific terms.
- **Pure plain-text cards** lack visual warmth and scroll-stopping density in Xiaohongshu feeds.
- **This skill separates concerns**: generate text-free illustrations on exact matching pastel/ivory backgrounds, then composite crisp native typography and structured layout blocks through headless Chrome/Chromium via [scripts/render.py](./scripts/render.py).

## Built-in Themes & Ratios

Load [references/themes-and-palettes.md](./references/themes-and-palettes.md) for full color tokens and JSON schemas. All Xiaohongshu themes default to a **de-boxed Clean Gallery White (`#FCFCFC`)** editorial aesthetic with **hand-lettered Hannotate SC typography**, **Pine Green (`#146350`) brand header + Coral-Orange (`#EA582A`) highlighted topic**, thin hairline dividers, and zero nested AI card frames or heavy solid pill bars.

| Theme ID | Output Ratio (2x Retina) | Best For | Visual Structure |
|---|---|---|---|
| `gallery-food` | `1080×1440` 3:4 (`2160×2880`) | Food pairings, ingredient guides, anti-inflammatory plates | Frameless `#FCFCFC` gallery white + dual-color masthead + centered overhead white porcelain real-food platter + numbered side callouts |
| `medical-poster` | `1080×2000` (`2160×4000`) | In-depth medium posts, step-by-step science & health guides | De-boxed `#FCFCFC` editorial journal + hand-lettered display title + frameless hero art + hairline sections (`01`/`02`/`03`) + watercolor-halo 2-column comparison + open 2×2 action tips |
| `mint-card` | `1080×1440` 3:4 (`2160×2880`) | High-frequency short posts, single-point data contrasts | De-boxed `#FCFCFC` canvas + hand-lettered headline + hairline-divided A/B stats over seamless 2D/watercolor art + open 3-column action steps |
| `editorial-cover` | `1080×1440` (3:4), `1500×600` (5:2 X Articles), `1600×900` (16:9) | Long-form article covers (X Articles & Xiaohongshu) | Gallery-white `#FCFCFC` hand-lettered 3D cover for Xiaohongshu 3:4; warm-ivory alpha-masked Weibei 3D masthead for X Articles 5:2 / 16:9 |
| `swiss-compare` | `1080×1440` 3:4 (`2160×2880`) | Fast A/B myth-vs-fact or habit comparisons (zero AI art needed) | De-boxed `#FCFCFC` editorial split grid + highlighter tags + dashed verdicts + pine-green left-bar takeaway |

## Standard Workflow

### 1. Plan Content & Select Theme

1. Compress source copy into scannable modules before touching layout:
   - **Main Title**: 2 crisp lines, 6–9 Chinese characters per line (avoid orphan single-character wraps).
   - **Key Data / Evidence**: front-load exact Arabic numerals (`-8.24 mmHg`, `30%–50%`, `270 项 RCT`).
   - **Action Steps**: 3 to 4 concise points (each under 36 Chinese characters) with clear safety boundaries when covering health topics.
2. Pick the matching theme from the table above (`medical-poster`, `mint-card`, `editorial-cover`, or `swiss-compare`).

### 2. Generate Matching Text-Free Illustrations (When Theme Uses Art)

Read [references/illustration-prompts.md](./references/illustration-prompts.md) before prompting any image backend.

- Always enforce **zero text, zero letters, zero numbers, zero watermarks**.
- Match the visual asset's solid background hex to `#ffffff` / `#fcfcfc` so `mix-blend-mode: multiply` fuses edges cleanly into the gallery-white page:
  - `gallery-food` overhead plate photo: pure seamless `#fcfcfc` studio white (3:4 vertical)
  - `medical-poster` hero art & left/right spot icons: pure `#ffffff` / `#fcfcfc` (1:1 square)
  - `mint-card` center illustration: pure `#ffffff` paper backdrop (1:1 or 4:3 with clean centered composition)
  - `editorial-cover` 3D visual: clean bright studio backdrop (`3:4` vertical for Xiaohongshu; warm ivory `16:9` horizontal for X Articles `5:2`)

### 3. Build Spec JSON & Render 2x Retina PNG

Write a structured JSON spec (see [examples/](./examples/) for complete schemas for all 4 themes) and run:

```bash
python3 scripts/render.py \
  --spec examples/medical_poster_coffee.json \
  --output /path/to/output.png
```

Useful flags:
- `--theme <id>`: override the `theme` field inside JSON.
- `--variant <3x4|5x2|16x9>`: select aspect ratio variant for `editorial-cover`.
- `--html-out <path>`: save the generated standalone HTML for manual tweaking or debugging.
- `--scale 2`: device pixel ratio (default `2` for crisp Retina exports).
- `--dry-run`: emit HTML without invoking Chrome/Chromium (useful for CI/testing).

### 4. Mandatory Visual QA Before Delivery

Always open the exported PNG and inspect every item in [references/qa-checklist.md](./references/qa-checklist.md):

1. Zero single-character orphan line wraps in headlines or footers.
2. Zero badges, pills, or captions overlapping faces or focal parts of illustrations.
3. Zero bottom clipping or vertical overflow.
4. Zero mismatched background seams between embedded illustrations and card panels.
5. Exact numbers, units, and scientific terms verified against primary sources.

If any check fails, adjust copy length, container height, or image framing in JSON/HTML and re-render before delivering.
