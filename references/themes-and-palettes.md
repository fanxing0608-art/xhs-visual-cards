# Themes, Palettes & JSON Schemas

All 4 themes are rendered at `scale = 2` (2x Retina) by default through `scripts/render.py`. Relative image paths inside JSON specs resolve relative to the JSON file's directory; absolute paths are also accepted.

## 1. `medical-poster` (Modular Long-Scroll Science/Health Infographic)

- **Canvas**: `1080 × 2000` (exports `2160 × 4000`, height configurable via `"height"` in JSON)
- **Palette**:
  - Background: `#faf9f4` with soft apricot corner gradients (`#f9d1bc`)
  - Title colors: Charcoal `#1f2428` + Vivid Coral-Orange `#e8622a`
  - Module headers: Orange `#ee6f36`, Ocean Blue `#4b6fb8`, Forest Green `#3e9970`
  - Comparison tints: Mint `#f1f7f3` (recommended) vs Peach `#fef3ed` (caution)
  - Numbered 01–04 grid tints: Mint `#eef8f2`, Sky `#eef4fc`, Apricot `#fff7e6`, Lavender `#f4f1fb`
- **Required JSON Keys**:
  - `brand` (string), `top_tag` (string)
  - `title_line1` (string, 6–8 CJK chars), `title_line2` (string, 6–9 CJK chars), `subtitle` (string)
  - `hero_image` (optional image path; solid `#faf9f4` background recommended)
  - `intro_module`: `{ "title", "body", "highlight", "chips": [ ... ] }`
  - `compare_module`: `{ "title", "left": { "pill", "image", "title", "subtitle", "desc" }, "right": { ... } }`
  - `tips_module`: `{ "title", "items": [ { "num", "title", "desc" }, ... ] }` (2 or 4 items)
  - `footer_slogan`, `footer_cite`

## 2. `mint-card` (3:4 Fresh Mint-Teal Visual Contrast Card)

- **Canvas**: `1080 × 1440` (exports `2160 × 2880`)
- **Palette**:
  - Background: Mint-teal sunlit gradient (`#dff4f1` → `#eaf8f5` → `#d8f0ec`)
  - Title colors: Deep Teal `#0e6f68` + Coral-Red `#e65842` with 10px white display stroke
  - Capsule bar: Teal gradient (`#0d9488` → `#14b8a6`)
  - Art panel canvas: `#f7f3e7` warm sketchbook paper
- **Required JSON Keys**:
  - `brand`, `top_tag`
  - `title_accent` (highlighted first phrase), `title_line1_rest`, `title_line2`, `sub_capsule`
  - `compare_bar_title`, `left_stat`: `{ "title", "badge", "value", "unit" }`, `right_stat`: `{ ... }`
  - `center_image` (optional image path; `#f7f3e7` background recommended; `image_height_pct` & `image_offset_pct` optional for clean framing)
  - `steps_bar_title`, `steps`: list of 3 `{ "num", "title", "desc" }`
  - `footer_left`, `footer_right`

## 3. `editorial-cover` (Seamless 3D Article Title Cover)

- **Variants**:
  - `5x2`: `1500 × 600` (`3000 × 1200` @2x) — X Articles native panoramic header
  - `16x9`: `1600 × 900` (`3200 × 1800` @2x) — X long tweet / YouTube / link preview
  - `3x4`: `1080 × 1440` (`2160 × 2880` @2x) — Xiaohongshu & vertical feed cover
- **Palette**:
  - Background: Warm sunlit ivory gradient (`#f7f0e4` → `#eee5d5` → `#e5d8c4`, customizable via `bg_start`, `bg_mid`, `bg_end`)
  - Typography: Calligraphic Serif/Weibei display headline (`#1f1b18`) + Terracotta accent (`#a64635`, customizable via `accent_color`)
- **Required JSON Keys**:
  - `variant`: `"5x2" | "16x9" | "3x4"`
  - `kicker`, `title_line1`, `title_line2_prefix`, `title_line2_accent`, `subtitle`, `meta`
  - `art_image` (image path to text-free 3D art), optional `art_position` (CSS `object-position`, e.g. `"56% 50%"`)
  - `footer_caption` (optional bottom line for `3x4` variant)

## 4. `swiss-compare` (3:4 High-Contrast Swiss Comparison Grid)

- **Canvas**: `1080 × 1440` (exports `2160 × 2880`)
- **Palette**:
  - Paper `#fafaf8`, Ink `#0e0e0e`, Safety Orange `#FF5A1F` / `#c2410c`, Forest Green `#1f6b47`
- **Zero illustration required**: renders in ~1.5 seconds purely from structured JSON.
- **Required JSON Keys**:
  - `top_left`, `top_badge`, `kicker`, `title_line1`, `title_highlight`, `subtitle`
  - `left_card`: `{ "tag", "title", "paragraphs": [...], "verdict" }`
  - `right_card`: `{ "tag", "title", "paragraphs": [...], "verdict" }`
  - `action_label`, `action_text`, `footer_left`, `footer_right`
