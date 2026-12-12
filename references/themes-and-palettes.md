# Themes, Palettes & JSON Schemas

All 5 themes are rendered at `scale = 2` (2x Retina) by default through `scripts/render.py`. Relative image paths inside JSON specs resolve relative to the JSON file's directory; absolute paths are also accepted.

## Locked Xiaohongshu Editorial Aesthetic (De-Boxed Gallery White)

All Xiaohongshu themes (`gallery-food`, `medical-poster`, `mint-card`, `swiss-compare`, and `editorial-cover --variant 3x4`) share one unified, non-AI editorial journal language:

- **Canvas backdrop**: Clean Gallery White `#fcfcfc` (customizable via `bg_color`)
- **Zero nested AI boxes**: Hairline dividers (`#e5e7eb`, `#eef0f3`), soft marker-highlighter underlines, and generous whitespace replace stacked rounded cards and solid dark pill bars
- **Typography**: Native hand-lettered **Hannotate SC** (`HannotateSC-W7` bold display + `HannotateSC-W5` body, with graceful system fallback on non-macOS hosts) paired with clean **Hiragino Sans GB W3** (`HiraginoSansGB-W3`) for compact citations
- **Unified Masthead & Footer Signature**:
  - Top-left: `brand` in Pine Green (`#146350`) + `·` + `topic` in Coral-Orange (`#ea582a`) with soft coral highlight strip (if `topic` is omitted and `brand` contains `·`, it splits automatically)
  - Top-right: muted slate category tag (`top_tag`)
  - Bottom-right: subtle account signature (`footer_right`) for organic search-back when cards are shared in chat groups
- **Brand color accents**: Deep Charcoal `#182026`, Body Slate `#475569`, Pine Green `#146350`, Coral-Orange `#ea582a`, Alert Red `#d93829`, Clinical Blue `#2b6cb0`

## 1. `gallery-food` (3:4 Frameless Real-Food & Ingredient Visual Atlas)

- **Canvas**: `1080 × 1440` (exports `2160 × 2880`, configurable via `width` / `height`)
- **Primary use**: Food pairings, nutrient lists, anti-inflammatory meal plates, and ingredient comparisons using clean overhead white porcelain plate photography on a pure `#fcfcfc` studio backdrop (`mix-blend-mode: multiply` merges edges seamlessly).
- **Required JSON Keys**:
  - `kicker` (optional), `title_prefix`, `title_accent`, `title_suffix`, `subtitle`
  - `legends`: list of 3–5 short nutrient/benefit tags
  - `plate_image`: path to text-free 3:4 overhead studio white-plate food photograph on `#fcfcfc`
  - `left_items`: list of `{ "num", "title", "badge", "desc" }` (typically 3 items aligned to the left column)
  - `right_items`: list of `{ "num", "title", "badge", "desc" }` (typically 3 items aligned to the right column)
  - `bottom_notes`: list of 2 `{ "title", "desc" }` summary cards
  - `footer_left`, `footer_right`

## 2. `medical-poster` (Modular Long-Scroll Science/Health Infographic)

- **Canvas**: `1080 × 2000` (exports `2160 × 4000`, height configurable via `"height"` in JSON)
- **Palette**:
  - Background: Clean Gallery White `#f8f9fa` (zero beige cast, zero corner glow orbs)
  - Title colors: Deep Charcoal `#182026` + Vibrant Coral-Orange `#ea582a`
  - Module headers: Coral-Orange `#ea582a`, Clinical Blue `#2b6cb0`, Pine Green `#146350`
  - Comparison tints: Soft Pine `#eef7f4` (recommended) vs Soft Coral `#fff3ef` (caution)
  - Numbered 01–04 grid tints: Soft Pine `#eef7f4`, Soft Blue `#eff6ff`, Soft Coral `#fff3ef`, Light Gray `#f3f4f6`
- **Required JSON Keys**:
  - `brand` (string), `top_tag` (string)
  - `title_line1` (string, 6–8 CJK chars), `title_line2` (string, 6–9 CJK chars), `subtitle` (string)
  - `hero_image` (optional image path; solid `#ffffff` or `#f8f9fa` background recommended)
  - `intro_module`: `{ "title", "body", "highlight", "chips": [ ... ] }`
  - `compare_module`: `{ "title", "left": { "pill", "image", "title", "subtitle", "desc" }, "right": { ... } }`
  - `tips_module`: `{ "title", "items": [ { "num", "title", "desc" }, ... ] }` (2 or 4 items)
  - `footer_slogan`, `footer_cite`

## 3. `mint-card` (3:4 Clean Gallery-White Visual Contrast Card)

- **Canvas**: `1080 × 1440` (exports `2160 × 2880`)
- **Palette**:
  - Background: Clean Gallery White `#f8f9fa` with crisp white `#ffffff` main container
  - Title colors: Pine Green `#146350` + Vibrant Coral-Orange `#ea582a` (clean vector edges, zero cartoon stroke)
  - Stat pills: Soft Pine `#eef7f4` (`#146350` border) vs Soft Coral `#fff3ef` (`#ea582a` border)
  - Art panel canvas: `#fafbfc` with `mix-blend-mode: multiply` for clean paper/illustration integration
- **Required JSON Keys**:
  - `brand`, `top_tag`
  - `title_accent` (highlighted first phrase), `title_line1_rest`, `title_line2`, `sub_capsule`
  - `compare_bar_title`, `left_stat`: `{ "title", "badge", "value", "unit" }`, `right_stat`: `{ ... }`
  - `center_image` (optional image path; solid `#ffffff` or `#f8f9fa` background recommended; `image_height_pct` & `image_offset_pct` optional for clean framing)
  - `steps_bar_title`, `steps`: list of 3 `{ "num", "title", "desc" }`
  - `footer_left`, `footer_right`

## 4. `editorial-cover` (Seamless 3D Article Title Cover)

- **Variants**:
  - `5x2`: `1500 × 600` (`3000 × 1200` @2x) — X Articles native panoramic header (warm ivory gradient `#f6f1e6` → `#e5ddcb`)
  - `16x9`: `1600 × 900` (`3200 × 1800` @2x) — X long post / YouTube / link preview (warm ivory gradient)
  - `3x4`: `1080 × 1440` (`2160 × 2880` @2x) — Xiaohongshu cover locked to Clean Gallery White `#f8f9fa` with Pine Green kicker + Charcoal/Coral-Orange headline + framed 3D art card
- **Required JSON Keys**:
  - `variant`: `"5x2" | "16x9" | "3x4"`
  - `kicker`, `title_line1`, `title_line2_prefix`, `title_line2_accent`, `subtitle`, `meta`
  - `art_image` (image path to text-free 3D art), optional `art_position` (CSS `object-position`, e.g. `"56% 50%"`)
  - `footer_caption` (optional bottom line for `3x4` variant)

## 5. `swiss-compare` (3:4 High-Contrast Swiss Comparison Grid)

- **Canvas**: `1080 × 1440` (exports `2160 × 2880`)
- **Palette**:
  - Gallery White `#f8f9fa`, Ink `#182026`, Pine Green `#146350`, Coral-Orange `#ea582a`, Alert Red `#d93829`
- **Zero illustration required**: renders in ~1.5 seconds purely from structured JSON.
- **Required JSON Keys**:
  - `top_left`, `top_badge`, `kicker`, `title_line1`, `title_highlight`, `subtitle`
  - `left_card`: `{ "tag", "title", "paragraphs": [...], "verdict" }`
  - `right_card`: `{ "tag", "title", "paragraphs": [...], "verdict" }`
  - `action_label`, `action_text`, `footer_left`, `footer_right`
