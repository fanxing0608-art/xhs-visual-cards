#!/usr/bin/env python3
"""Zero-dependency JSON -> HTML -> 2x Retina PNG renderer for xhs-visual-cards.

Locked clean gallery-white editorial aesthetic (#FCFCFC) with zero nested AI card boxes,
hand-lettered Hannotate SC typography, Pine Green (#146350) brand headers paired with
Coral-Orange (#EA582A) highlighter topic accents, and crisp hairline layout rhythm.

Supports 5 built-in themes:
  - gallery-food     (1080x1440 3:4 frameless studio food/ingredient plate atlas)
  - medical-poster   (1080x2000 de-boxed editorial science/health long-scroll guide)
  - mint-card        (1080x1440 3:4 de-boxed visual contrast card)
  - swiss-compare    (1080x1440 3:4 zero-illustration editorial A/B comparison card)
  - editorial-cover  (5x2 X Articles 1500x600 / 16x9 1600x900 / 3x4 1080x1440)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

SUPPORTED_THEMES = (
    "gallery-food",
    "medical-poster",
    "mint-card",
    "swiss-compare",
    "editorial-cover",
)

EDITORIAL_VARIANTS: dict[str, tuple[int, int]] = {
    "5x2": (1500, 600),
    "16x9": (1600, 900),
    "3x4": (1080, 1440),
}

# Locked Xiaohongshu clean gallery-white editorial palette
XHS_BG = "#fcfcfc"
XHS_LINE = "#e5e7eb"
XHS_LINE_LIGHT = "#eef0f3"
XHS_PRIMARY = "#146350"
XHS_ACCENT = "#ea582a"
XHS_RED = "#d93829"
XHS_BLUE = "#2b6cb0"
XHS_INK = "#182026"
XHS_BODY = "#475569"
XHS_BODY_DARK = "#334155"
XHS_MUTED = "#94a3b8"
XHS_BRAND_FOOT = "#64748b"

FONT_DISPLAY = "'HannotateBold', 'PingFang SC', 'Noto Sans CJK SC', -apple-system, sans-serif"
FONT_HAND = "'HannotateReg', 'HiraW3', 'PingFang SC', 'Noto Sans CJK SC', -apple-system, sans-serif"
FONT_CLEAN = "'HiraW3', 'PingFang SC', 'Noto Sans CJK SC', -apple-system, sans-serif"


def esc(value: Any) -> str:
    """Escape arbitrary values safely for HTML text nodes."""
    return html.escape(str(value or ""), quote=True)


def _find_font_file(patterns: tuple[str, ...]) -> Path | None:
    """Locate a local font asset matching filename patterns across OS font roots."""
    roots = (
        Path("/System/Library/AssetsV2/com_apple_MobileAsset_Font7"),
        Path("/System/Library/Fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library/Fonts",
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local/share/fonts",
    )
    lower_patterns = tuple(p.lower() for p in patterns)
    for root in roots:
        if not root.exists():
            continue
        for candidate in root.rglob("*"):
            if not candidate.is_file():
                continue
            name = candidate.name.lower()
            if any(pat in name for pat in lower_patterns):
                return candidate
    return None


def build_font_faces() -> str:
    """Generate @font-face declarations using exact PostScript local() resolution."""
    rules: list[str] = [
        "@font-face { font-family: 'HannotateBold'; src: local('HannotateSC-W7'), local('Hannotate SC Bold'); }",
        "@font-face { font-family: 'HannotateReg'; src: local('HannotateSC-W5'), local('Hannotate SC Regular'); }",
        "@font-face { font-family: 'HiraW6'; src: local('HiraginoSansGB-W6'), local('Hiragino Sans GB W6'); }",
        "@font-face { font-family: 'HiraW3'; src: local('HiraginoSansGB-W3'), local('Hiragino Sans GB W3'); }",
        "@font-face { font-family: 'SongtiBlack'; src: local('STSongti-SC-Black'), local('Songti SC Black'); }",
    ]
    weibei = _find_font_file(("weibeisc-bold.otf", "weibeisc"))
    if weibei is not None:
        rules.append(
            f"@font-face {{ font-family: 'WeibeiCustom'; "
            f"src: local('WeibeiSC-Bold'), url('{weibei.resolve().as_uri()}') format('opentype'); font-weight: 700; }}"
        )
    else:
        rules.append(
            "@font-face { font-family: 'WeibeiCustom'; src: local('WeibeiSC-Bold'), local('Weibei SC Bold'); font-weight: 700; }"
        )
    return "\n  ".join(rules)


def resolve_image_uri(raw_path: str | None, base_dir: Path | None) -> str:
    """Resolve an image path or URL to a browser-loadable URI."""
    if not raw_path:
        return ""
    stripped = raw_path.strip()
    if not stripped:
        return ""
    if stripped.startswith(("http://", "https://", "file://", "data:")):
        return stripped
    path = Path(stripped).expanduser()
    if not path.is_absolute() and base_dir is not None:
        path = (base_dir / path).resolve()
    else:
        path = path.resolve()
    return path.as_uri()


def find_browser_binary() -> str:
    """Discover a local headless-capable Chromium/Chrome/Edge executable."""
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin

    candidates = (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "msedge",
    )
    for item in candidates:
        if os.path.isabs(item):
            if Path(item).exists():
                return item
        else:
            found = shutil.which(item)
            if found:
                return found
    raise RuntimeError(
        "No Chrome/Chromium/Edge binary found. Install Google Chrome or set CHROME_BIN."
    )


def _format_body_with_highlight(body: str, highlight: str) -> str:
    escaped_body = esc(body)
    if not highlight:
        return escaped_body
    escaped_hl = esc(highlight)
    if escaped_hl in escaped_body:
        return escaped_body.replace(escaped_hl, f"<strong>{escaped_hl}</strong>", 1)
    return escaped_body


def _split_brand_topic(
    raw_brand: str | None,
    raw_topic: str | None = None,
    default_brand: str = "循证营养手帐",
) -> tuple[str, str]:
    """Split masthead into (brand, topic) for Pine-Green brand + Coral-Orange topic styling."""
    brand_str = str(raw_brand or "").strip()
    topic_str = str(raw_topic or "").strip()
    if brand_str and topic_str:
        return brand_str, topic_str
    if brand_str and "·" in brand_str:
        left, right = brand_str.split("·", 1)
        return left.strip(), right.strip()
    if brand_str:
        return brand_str, topic_str
    return default_brand, topic_str


def _render_masthead_html(brand: str, topic: str, right_tag: str) -> str:
    """Render unified Scheme-2 masthead: Pine-Green brand + Coral-Orange highlighted topic."""
    topic_part = (
        f'<span class="mh-sep">·</span><span class="mh-topic">{esc(topic)}</span>'
        if topic
        else ""
    )
    return (
        '<div class="masthead">'
        f'<div class="mh-left"><span class="mh-brand">{esc(brand)}</span>{topic_part}</div>'
        f'<span class="mh-tag">{esc(right_tag)}</span>'
        "</div>"
    )


MASTHEAD_CSS = f"""
  .masthead {{
    display: flex; justify-content: space-between; align-items: baseline;
    padding-bottom: 14px; border-bottom: 1.5px solid {XHS_LINE};
    font-family: {FONT_DISPLAY}; font-size: 22px; letter-spacing: 0.06em;
  }}
  .mh-left {{ display: inline-flex; align-items: baseline; flex-wrap: nowrap; }}
  .mh-brand {{ color: {XHS_PRIMARY}; }}
  .mh-sep {{ color: {XHS_MUTED}; margin: 0 10px; font-weight: 400; }}
  .mh-topic {{
    color: {XHS_ACCENT}; font-family: {FONT_DISPLAY};
    background: linear-gradient(transparent 62%, rgba(234, 88, 42, 0.13) 62%);
    padding: 0 6px 2px;
  }}
  .mh-tag {{
    color: {XHS_MUTED}; font-family: {FONT_HAND}; font-size: 20px; letter-spacing: 0.08em;
  }}
"""


def render_gallery_food(
    spec: dict[str, Any], base_dir: Path | None, font_css: str
) -> tuple[str, int, int]:
    """Frameless pure gallery-white food & ingredient plate atlas (3:4)."""
    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1440))
    bg = esc(spec.get("bg_color", XHS_BG))

    brand, topic = _split_brand_topic(
        spec.get("brand") or spec.get("kicker"),
        spec.get("topic"),
        default_brand="循证营养手帐",
    )
    masthead_html = _render_masthead_html(
        brand, topic, str(spec.get("top_tag", "食材搭配图鉴"))
    )

    plate_uri = resolve_image_uri(spec.get("plate_image"), base_dir)
    plate_scale = float(spec.get("plate_scale", 1.24))
    plate_html = (
        f'<div class="plate-wrap"><img src="{esc(plate_uri)}" /></div>'
        if plate_uri
        else '<div class="plate-wrap empty"></div>'
    )

    legend_colors = (XHS_PRIMARY, XHS_ACCENT, XHS_RED, XHS_BLUE, "#7c5cbf")
    legends_parts: list[str] = []
    for idx, item in enumerate(spec.get("legends", [])):
        dot_color = legend_colors[idx % len(legend_colors)]
        legends_parts.append(
            f'<span class="lg-item"><span class="lg-dot" style="background:{dot_color}"></span>'
            f"{esc(item)}</span>"
        )
    legends_html = "".join(legends_parts)

    dot_palette = (XHS_PRIMARY, XHS_ACCENT, XHS_BLUE, XHS_RED, "#7c5cbf", "#c97a16")

    def _render_side_items(items: list[dict[str, Any]], offset: int) -> str:
        parts: list[str] = []
        for idx, entry in enumerate(items):
            color = dot_palette[(idx + offset) % len(dot_palette)]
            num = esc(entry.get("num", str(idx + offset + 1)))
            badge_html = (
                f'<div class="item-badge" style="color:{color};'
                f'background:linear-gradient(transparent 58%, {color}20 58%);">'
                f'{esc(entry.get("badge", ""))}</div>'
                if entry.get("badge")
                else ""
            )
            parts.append(
                '<div class="atlas-item">'
                f'<div class="item-head"><span class="item-num" style="color:{color}">0{num}</span>'
                f'<span class="item-title">{esc(entry.get("title", ""))}</span></div>'
                f"{badge_html}"
                f'<div class="item-desc">{esc(entry.get("desc", ""))}</div>'
                "</div>"
            )
        return "".join(parts)

    left_items = _render_side_items(list(spec.get("left_items", [])), 0)
    right_items = _render_side_items(
        list(spec.get("right_items", [])), len(spec.get("left_items", []))
    )

    notes_parts: list[str] = []
    for note in spec.get("bottom_notes", []):
        notes_parts.append(
            '<div class="bn-item">'
            f'<div class="bn-title">{esc(note.get("title", ""))}</div>'
            f'<div class="bn-desc">{esc(note.get("desc", ""))}</div>'
            "</div>"
        )
    notes_html = "".join(notes_parts)

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {bg}; color: {XHS_INK};
    font-family: {FONT_HAND};
    padding: 46px 46px 40px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  {MASTHEAD_CSS}
  .header {{ text-align: center; margin-top: 18px; }}
  h1 {{
    font-family: {FONT_DISPLAY};
    font-size: 72px; line-height: 1.2; font-weight: 400; color: {XHS_INK}; letter-spacing: 0.03em;
  }}
  .accent {{ color: {XHS_ACCENT}; }}
  .sub {{
    margin-top: 10px; display: inline-flex; align-items: center; gap: 16px;
    font-family: {FONT_HAND}; font-size: 24px; color: {XHS_BODY}; letter-spacing: 0.05em;
  }}
  .sub::before, .sub::after {{ content: ""; width: 30px; height: 1px; background: #cbd5e1; }}
  .legends {{ margin-top: 14px; display: flex; justify-content: center; gap: 22px; flex-wrap: wrap; }}
  .lg-item {{
    display: inline-flex; align-items: center; gap: 8px;
    font-family: {FONT_DISPLAY}; font-size: 19px; color: {XHS_BODY};
  }}
  .lg-dot {{ width: 10px; height: 10px; border-radius: 50%; }}
  .atlas-grid {{
    margin-top: 16px; display: grid; grid-template-columns: 232px 1fr 232px; gap: 14px;
    align-items: center; flex: 1;
  }}
  .side-col {{ display: flex; flex-direction: column; gap: 26px; }}
  .atlas-item {{ display: flex; flex-direction: column; gap: 6px; }}
  .item-head {{ display: flex; align-items: baseline; gap: 8px; }}
  .item-num {{
    font-family: {FONT_DISPLAY}; font-size: 24px; line-height: 1; flex-shrink: 0;
  }}
  .item-title {{
    font-family: {FONT_DISPLAY}; font-size: 23px; color: {XHS_INK};
    line-height: 1.25; white-space: nowrap;
  }}
  .item-badge {{
    align-self: flex-start; padding: 0 6px 2px;
    font-family: {FONT_DISPLAY}; font-size: 17px; white-space: nowrap;
  }}
  .item-desc {{ font-family: {FONT_HAND}; font-size: 19px; line-height: 1.54; color: {XHS_BODY}; }}
  .plate-wrap {{
    width: 100%; height: 630px; display: flex; align-items: center; justify-content: center;
    overflow: hidden;
    -webkit-mask-image: radial-gradient(ellipse 94% 90% at 50% 50%, #000 76%, transparent 98%);
    mask-image: radial-gradient(ellipse 94% 90% at 50% 50%, #000 76%, transparent 98%);
  }}
  .plate-wrap img {{
    width: 100%; height: 100%; object-fit: cover; object-position: center 50%;
    transform: scale({plate_scale});
    mix-blend-mode: multiply; filter: brightness(1.08) contrast(1.08);
  }}
  .bottom-grid {{
    margin-top: 12px; padding-top: 20px; border-top: 1.5px solid {XHS_LINE};
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 36px;
  }}
  .bn-item {{ display: flex; flex-direction: column; gap: 6px; }}
  .bn-title {{
    display: inline-flex; align-items: center; gap: 8px;
    font-family: {FONT_DISPLAY}; font-size: 22px; color: {XHS_PRIMARY};
  }}
  .bn-title::before {{ content: ""; width: 4px; height: 18px; background: {XHS_PRIMARY}; border-radius: 2px; }}
  .bn-desc {{ font-family: {FONT_HAND}; font-size: 19px; line-height: 1.55; color: {XHS_BODY}; }}
  .footer {{
    margin-top: 16px; padding-top: 12px; border-top: 1px solid {XHS_LINE_LIGHT};
    display: flex; justify-content: space-between; align-items: center;
    font-family: {FONT_CLEAN}; font-size: 18px; color: {XHS_MUTED};
  }}
  .foot-brand {{ font-family: {FONT_DISPLAY}; font-size: 19px; color: {XHS_BRAND_FOOT}; letter-spacing: 0.05em; }}
</style>
</head>
<body>
  <div>
    {masthead_html}
    <div class="header">
      <h1>{esc(spec.get("title_prefix", ""))}<span class="accent">{esc(spec.get("title_accent", ""))}</span>{esc(spec.get("title_suffix", ""))}</h1>
      <div class="sub">{esc(spec.get("subtitle", ""))}</div>
      <div class="legends">{legends_html}</div>
    </div>
  </div>
  <div class="atlas-grid">
    <div class="side-col">{left_items}</div>
    {plate_html}
    <div class="side-col">{right_items}</div>
  </div>
  <div>
    <div class="bottom-grid">{notes_html}</div>
    <div class="footer">
      <span>{esc(spec.get("footer_left", ""))}</span>
      <span class="foot-brand">{esc(spec.get("footer_right", ""))}</span>
    </div>
  </div>
</body>
</html>
"""
    return html_doc, width, height


def render_medical_poster(
    spec: dict[str, Any], base_dir: Path | None, font_css: str
) -> tuple[str, int, int]:
    """De-boxed editorial gallery-white long-scroll health/science infographic."""
    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 2000))
    bg = esc(spec.get("bg_color", XHS_BG))

    brand, topic = _split_brand_topic(
        spec.get("brand"),
        spec.get("topic"),
        default_brand="循证营养手帐",
    )
    masthead_html = _render_masthead_html(
        brand, topic, str(spec.get("top_tag", "一图看懂 · 科普图鉴"))
    )

    hero_uri = resolve_image_uri(spec.get("hero_image"), base_dir)
    hero_art_html = (
        f'<div class="hero-art"><img src="{esc(hero_uri)}" /></div>'
        if hero_uri
        else ""
    )

    intro = spec.get("intro_module", {})
    intro_body_html = _format_body_with_highlight(
        str(intro.get("body", "")), str(intro.get("highlight", ""))
    )
    chips_parts: list[str] = []
    for idx, chip in enumerate(intro.get("chips", [])):
        cls = "red" if idx == 0 else "green"
        chips_parts.append(
            f'<span class="meta-item {cls}"><span class="meta-dot"></span>{esc(chip)}</span>'
        )
    chips_html = "".join(chips_parts)

    compare = spec.get("compare_module", {})
    left = compare.get("left", {})
    right = compare.get("right", {})
    left_img = resolve_image_uri(left.get("image"), base_dir)
    right_img = resolve_image_uri(right.get("image"), base_dir)
    left_icon = (
        f'<div class="c-art"><img src="{esc(left_img)}" /></div>' if left_img else ""
    )
    right_icon = (
        f'<div class="c-art"><img src="{esc(right_img)}" /></div>' if right_img else ""
    )

    tips = spec.get("tips_module", {})
    tip_classes = ("t1", "t2", "t3", "t4")
    tip_parts: list[str] = []
    for idx, item in enumerate(tips.get("items", [])[:4]):
        cls = tip_classes[idx % 4]
        num = esc(item.get("num", f"{idx + 1:02d}"))
        tip_parts.append(
            f'<div class="tip-item {cls}">'
            f'<div class="tip-head"><span class="tip-num">{num}</span>'
            f'<span class="tip-title">{esc(item.get("title", ""))}</span></div>'
            f'<div class="tip-desc">{esc(item.get("desc", ""))}</div>'
            "</div>"
        )
    tips_html = "".join(tip_parts)

    footer_brand = str(spec.get("footer_right", "")).strip()
    footer_right_html = (
        f'<span class="foot-brand">{esc(footer_brand)}</span>' if footer_brand else ""
    )
    footer_bar_cls = "foot-bar" if footer_brand else "foot-bar single"

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {bg}; color: {XHS_INK};
    font-family: {FONT_HAND};
    padding: 52px 66px 46px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  {MASTHEAD_CSS}
  .hero {{
    margin-top: 24px; display: flex; align-items: center; justify-content: space-between; gap: 24px;
  }}
  .hero-left {{ flex: 1; }}
  h1 {{
    font-family: {FONT_DISPLAY};
    font-size: 70px; line-height: 1.24; font-weight: 400; letter-spacing: 0.03em;
    white-space: nowrap;
  }}
  .t-dark {{ color: {XHS_INK}; display: block; }}
  .t-orange {{ color: {XHS_ACCENT}; display: block; margin-top: 6px; }}
  .hero-sub {{
    margin-top: 22px; display: inline-flex; align-items: center; gap: 14px;
    font-family: {FONT_HAND}; font-size: 25px; color: {XHS_BODY}; letter-spacing: 0.05em;
  }}
  .hero-sub::before {{ content: ""; width: 26px; height: 2px; background: {XHS_PRIMARY}; border-radius: 2px; }}
  .hero-art {{
    width: 310px; height: 310px; flex-shrink: 0; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
  }}
  .hero-art img {{
    width: 100%; height: 100%; object-fit: contain;
    mix-blend-mode: multiply; filter: brightness(1.06) contrast(1.06); transform: scale(1.08);
  }}
  .section {{ padding-top: 30px; border-top: 1.5px solid #e8ecf0; }}
  .sec-head {{ display: flex; align-items: baseline; gap: 14px; margin-bottom: 20px; }}
  .sec-num {{ font-family: {FONT_DISPLAY}; font-size: 32px; line-height: 1; }}
  .sec-num.orange {{ color: {XHS_ACCENT}; }}
  .sec-num.green {{ color: {XHS_PRIMARY}; }}
  .sec-num.blue {{ color: {XHS_BLUE}; }}
  .sec-title {{
    font-family: {FONT_DISPLAY}; font-size: 31px; color: {XHS_INK}; letter-spacing: 0.04em;
    padding: 0 8px 3px;
  }}
  .sec-title.hl-orange {{ background: linear-gradient(transparent 64%, rgba(234, 88, 42, 0.13) 64%); }}
  .sec-title.hl-green {{ background: linear-gradient(transparent 64%, rgba(20, 99, 80, 0.13) 64%); }}
  .sec-title.hl-blue {{ background: linear-gradient(transparent 64%, rgba(43, 108, 176, 0.12) 64%); }}
  .mech-text {{
    font-family: {FONT_HAND}; font-size: 26px; line-height: 1.72; color: {XHS_BODY_DARK}; letter-spacing: 0.02em;
  }}
  .mech-text strong {{
    font-family: {FONT_DISPLAY}; font-weight: 400; color: {XHS_RED};
    background: linear-gradient(transparent 65%, rgba(217, 56, 41, 0.12) 65%);
    padding: 0 4px;
  }}
  .meta-notes {{ margin-top: 20px; display: flex; flex-wrap: wrap; gap: 28px; align-items: center; }}
  .meta-item {{
    display: inline-flex; align-items: center; gap: 10px;
    font-family: {FONT_DISPLAY}; font-size: 22px; letter-spacing: 0.03em;
  }}
  .meta-item.red {{ color: #c83e2b; }}
  .meta-item.green {{ color: {XHS_PRIMARY}; }}
  .meta-dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }}
  .meta-item.red .meta-dot {{ background: {XHS_ACCENT}; }}
  .meta-item.green .meta-dot {{ background: {XHS_PRIMARY}; }}
  .compare-grid {{
    display: grid; grid-template-columns: 1fr 1px 1fr; gap: 38px; align-items: start;
    padding-top: 6px;
  }}
  .v-divider {{ width: 1px; height: 100%; min-height: 450px; background: #e8ecf0; }}
  .c-col {{ display: flex; flex-direction: column; align-items: center; text-align: center; }}
  .c-kicker {{
    font-family: {FONT_DISPLAY}; font-size: 23px; letter-spacing: 0.06em; padding: 2px 14px 4px;
  }}
  .c-col.good .c-kicker {{
    color: {XHS_PRIMARY}; background: linear-gradient(transparent 58%, rgba(20, 99, 80, 0.14) 58%);
  }}
  .c-col.warn .c-kicker {{
    color: {XHS_RED}; background: linear-gradient(transparent 58%, rgba(217, 56, 41, 0.13) 58%);
  }}
  .c-art {{
    width: 268px; height: 268px; margin: 16px 0 12px; overflow: hidden;
    display: flex; align-items: center; justify-content: center;
    -webkit-mask-image: radial-gradient(circle at 50% 50%, #000 58%, transparent 74%);
    mask-image: radial-gradient(circle at 50% 50%, #000 58%, transparent 74%);
  }}
  .c-art img {{
    width: 100%; height: 100%; object-fit: contain;
    mix-blend-mode: multiply; filter: brightness(1.04) contrast(1.04); transform: scale(1.14);
  }}
  .c-title {{ font-family: {FONT_DISPLAY}; font-size: 32px; color: {XHS_INK}; margin-bottom: 6px; }}
  .c-methods {{ font-family: {FONT_DISPLAY}; font-size: 22px; margin-bottom: 14px; letter-spacing: 0.04em; }}
  .c-col.good .c-methods {{ color: {XHS_PRIMARY}; }}
  .c-col.warn .c-methods {{ color: {XHS_ACCENT}; }}
  .c-desc {{ font-family: {FONT_HAND}; font-size: 23px; line-height: 1.66; color: {XHS_BODY}; text-align: left; }}
  .tips-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 30px 44px; padding-top: 6px; }}
  .tip-item {{ display: flex; flex-direction: column; gap: 8px; }}
  .tip-head {{ display: flex; align-items: baseline; gap: 12px; }}
  .tip-num {{ font-family: {FONT_DISPLAY}; font-size: 32px; line-height: 1; }}
  .tip-item.t1 .tip-num {{ color: {XHS_PRIMARY}; }}
  .tip-item.t2 .tip-num {{ color: {XHS_BLUE}; }}
  .tip-item.t3 .tip-num {{ color: {XHS_ACCENT}; }}
  .tip-item.t4 .tip-num {{ color: {XHS_BODY}; }}
  .tip-title {{ font-family: {FONT_DISPLAY}; font-size: 26px; color: {XHS_INK}; }}
  .tip-desc {{ font-family: {FONT_HAND}; font-size: 22px; line-height: 1.64; color: {XHS_BODY}; }}
  .footer {{
    padding-top: 24px; border-top: 1.5px solid #e8ecf0;
    display: flex; flex-direction: column; gap: 14px;
  }}
  .foot-slogan {{
    text-align: center; font-family: {FONT_DISPLAY}; font-size: 28px; color: {XHS_ACCENT};
    letter-spacing: 0.06em;
  }}
  .foot-bar {{
    display: flex; justify-content: space-between; align-items: center;
    font-family: {FONT_CLEAN}; font-size: 18px; color: {XHS_MUTED}; letter-spacing: 0.03em;
  }}
  .foot-bar.single {{ justify-content: center; }}
  .foot-brand {{ font-family: {FONT_DISPLAY}; font-size: 19px; color: {XHS_BRAND_FOOT}; letter-spacing: 0.05em; }}
</style>
</head>
<body>
  <div>
    {masthead_html}
    <div class="hero">
      <div class="hero-left">
        <h1>
          <span class="t-dark">{esc(spec.get("title_line1", ""))}</span>
          <span class="t-orange">{esc(spec.get("title_line2", ""))}</span>
        </h1>
        <div class="hero-sub">{esc(spec.get("subtitle", ""))}</div>
      </div>
      {hero_art_html}
    </div>
  </div>
  <div class="section">
    <div class="sec-head">
      <span class="sec-num orange">01</span>
      <span class="sec-title hl-orange">{esc(intro.get("title", ""))}</span>
    </div>
    <div class="mech-text">{intro_body_html}</div>
    <div class="meta-notes">{chips_html}</div>
  </div>
  <div class="section">
    <div class="sec-head">
      <span class="sec-num green">02</span>
      <span class="sec-title hl-green">{esc(compare.get("title", ""))}</span>
    </div>
    <div class="compare-grid">
      <div class="c-col good">
        <div class="c-kicker">{esc(left.get("pill", ""))}</div>
        {left_icon}
        <div class="c-title">{esc(left.get("title", ""))}</div>
        <div class="c-methods">{esc(left.get("subtitle", ""))}</div>
        <div class="c-desc">{esc(left.get("desc", ""))}</div>
      </div>
      <div class="v-divider"></div>
      <div class="c-col warn">
        <div class="c-kicker">{esc(right.get("pill", ""))}</div>
        {right_icon}
        <div class="c-title">{esc(right.get("title", ""))}</div>
        <div class="c-methods">{esc(right.get("subtitle", ""))}</div>
        <div class="c-desc">{esc(right.get("desc", ""))}</div>
      </div>
    </div>
  </div>
  <div class="section">
    <div class="sec-head">
      <span class="sec-num blue">03</span>
      <span class="sec-title hl-blue">{esc(tips.get("title", ""))}</span>
    </div>
    <div class="tips-grid">{tips_html}</div>
  </div>
  <div class="footer">
    <div class="foot-slogan">{esc(spec.get("footer_slogan", ""))}</div>
    <div class="{footer_bar_cls}">
      <span>{esc(spec.get("footer_cite", ""))}</span>
      {footer_right_html}
    </div>
  </div>
</body>
</html>
"""
    return html_doc, width, height


def render_mint_card(
    spec: dict[str, Any], base_dir: Path | None, font_css: str
) -> tuple[str, int, int]:
    """3:4 de-boxed clean gallery-white visual contrast card with Hannotate SC."""
    width, height = 1080, 1440
    bg = esc(spec.get("bg_color", XHS_BG))

    brand, topic = _split_brand_topic(
        spec.get("brand"),
        spec.get("topic"),
        default_brand="循证营养手帐",
    )
    masthead_html = _render_masthead_html(
        brand, topic, str(spec.get("top_tag", "科普手帐"))
    )

    center_uri = resolve_image_uri(spec.get("center_image"), base_dir)
    art_fit = esc(spec.get("art_fit", "cover"))
    art_scale = float(spec.get("art_scale", 1.04))
    art_pos = esc(spec.get("art_position", "center 50%"))
    art_html = (
        f'<div class="art-stage"><img src="{esc(center_uri)}" /></div>'
        if center_uri
        else ""
    )

    left_stat = spec.get("left_stat", {})
    right_stat = spec.get("right_stat", {})
    steps_parts: list[str] = []
    for idx, step in enumerate(spec.get("steps", [])[:3]):
        num = esc(step.get("num", f"{idx + 1:02d}"))
        steps_parts.append(
            '<div class="step-item">'
            f'<div class="step-top"><span class="step-num">{num}</span>'
            f'<span class="step-title">{esc(step.get("title", ""))}</span></div>'
            f'<div class="step-desc">{esc(step.get("desc", ""))}</div>'
            "</div>"
        )
    steps_html = "".join(steps_parts)

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {bg}; color: {XHS_INK};
    font-family: {FONT_HAND};
    padding: 50px 64px 44px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  {MASTHEAD_CSS}
  .hero {{ text-align: center; margin-top: 22px; }}
  h1 {{
    font-family: {FONT_DISPLAY};
    font-size: 76px; line-height: 1.24; letter-spacing: 0.03em;
    color: {XHS_INK}; font-weight: 400;
  }}
  .hl {{ color: {XHS_ACCENT}; }}
  .sub-line {{
    margin-top: 14px; display: inline-flex; align-items: center; gap: 18px;
    font-family: {FONT_HAND}; font-size: 27px; color: {XHS_BODY}; letter-spacing: 0.05em;
  }}
  .sub-line::before, .sub-line::after {{ content: ""; width: 34px; height: 1px; background: #cbd5e1; }}
  .compare-section {{ margin-top: 24px; }}
  .section-kicker {{
    text-align: center; font-family: {FONT_HAND};
    font-size: 26px; color: {XHS_PRIMARY}; letter-spacing: 0.06em; margin-bottom: 20px;
  }}
  .section-kicker span {{
    padding: 0 14px 4px;
    background: linear-gradient(transparent 62%, rgba(20, 99, 80, 0.12) 62%);
  }}
  .vs-columns {{
    display: grid; grid-template-columns: 1fr 1px 1fr; gap: 34px; align-items: center;
    padding: 4px 6px 6px;
  }}
  .vs-divider {{ width: 1px; height: 74px; background: #e2e8f0; }}
  .vs-col {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }}
  .vs-meta {{ display: flex; flex-direction: column; gap: 6px; min-width: 0; }}
  .vs-title {{ font-family: {FONT_DISPLAY}; font-size: 25px; letter-spacing: 0.02em; white-space: nowrap; }}
  .vs-col.left .vs-title {{ color: {XHS_PRIMARY}; }}
  .vs-col.right .vs-title {{ color: #c83e2b; }}
  .vs-note {{ font-family: {FONT_HAND}; font-size: 21px; color: #64748b; letter-spacing: 0.03em; white-space: nowrap; }}
  .vs-metric {{
    font-family: {FONT_DISPLAY}; font-size: 46px; line-height: 1; white-space: nowrap; flex-shrink: 0;
  }}
  .vs-col.left .vs-metric {{ color: {XHS_PRIMARY}; }}
  .vs-col.right .vs-metric {{ color: {XHS_RED}; }}
  .vs-unit {{ font-family: {FONT_DISPLAY}; font-size: 20px; margin-left: 4px; opacity: 0.85; }}
  .art-stage {{
    width: 100%; height: 495px; overflow: hidden; margin-top: 14px;
    display: flex; align-items: center; justify-content: center;
  }}
  .art-stage img {{
    width: 100%; height: 100%; object-fit: {art_fit}; object-position: {art_pos};
    transform: scale({art_scale});
    mix-blend-mode: multiply; filter: brightness(1.07) contrast(1.10);
  }}
  .steps-wrap {{ padding-top: 24px; border-top: 1.5px solid {XHS_LINE}; }}
  .steps-head {{
    display: flex; align-items: center; gap: 12px; margin-bottom: 20px;
    font-family: {FONT_DISPLAY}; font-size: 27px; color: {XHS_ACCENT}; letter-spacing: 0.05em;
  }}
  .steps-head::before {{ content: ""; width: 5px; height: 22px; background: {XHS_ACCENT}; border-radius: 2px; }}
  .steps-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 32px; }}
  .step-item {{ display: flex; flex-direction: column; gap: 8px; }}
  .step-top {{ display: flex; align-items: baseline; gap: 10px; }}
  .step-num {{ font-family: {FONT_DISPLAY}; font-size: 32px; line-height: 1; color: {XHS_PRIMARY}; }}
  .step-item:nth-child(2) .step-num {{ color: {XHS_BLUE}; }}
  .step-item:nth-child(3) .step-num {{ color: {XHS_ACCENT}; }}
  .step-title {{ font-family: {FONT_DISPLAY}; font-size: 25px; color: {XHS_INK}; }}
  .step-desc {{ font-family: {FONT_HAND}; font-size: 21px; line-height: 1.62; color: {XHS_BODY}; }}
  .foot {{
    margin-top: 18px; padding-top: 14px; border-top: 1px solid {XHS_LINE_LIGHT};
    display: flex; justify-content: space-between; align-items: center;
    font-family: {FONT_CLEAN}; font-size: 18px; color: {XHS_MUTED}; letter-spacing: 0.03em;
  }}
  .foot-brand {{ font-family: {FONT_DISPLAY}; font-size: 19px; color: {XHS_BRAND_FOOT}; letter-spacing: 0.05em; }}
</style>
</head>
<body>
  <div>
    {masthead_html}
    <div class="hero">
      <h1><span class="hl">{esc(spec.get("title_accent", ""))}</span>{esc(spec.get("title_line1_rest", ""))}<br/>{esc(spec.get("title_line2", ""))}</h1>
      <div class="sub-line">{esc(spec.get("sub_capsule", ""))}</div>
    </div>
    <div class="compare-section">
      <div class="section-kicker"><span>{esc(spec.get("compare_bar_title", ""))}</span></div>
      <div class="vs-columns">
        <div class="vs-col left">
          <div class="vs-meta">
            <div class="vs-title">{esc(left_stat.get("title", ""))}</div>
            <div class="vs-note">{esc(left_stat.get("badge", ""))}</div>
          </div>
          <div class="vs-metric">{esc(left_stat.get("value", ""))}<span class="vs-unit">{esc(left_stat.get("unit", ""))}</span></div>
        </div>
        <div class="vs-divider"></div>
        <div class="vs-col right">
          <div class="vs-meta">
            <div class="vs-title">{esc(right_stat.get("title", ""))}</div>
            <div class="vs-note">{esc(right_stat.get("badge", ""))}</div>
          </div>
          <div class="vs-metric">{esc(right_stat.get("value", ""))}<span class="vs-unit">{esc(right_stat.get("unit", ""))}</span></div>
        </div>
      </div>
      {art_html}
    </div>
  </div>
  <div>
    <div class="steps-wrap">
      <div class="steps-head">{esc(spec.get("steps_bar_title", ""))}</div>
      <div class="steps-grid">{steps_html}</div>
    </div>
    <div class="foot">
      <span>{esc(spec.get("footer_left", ""))}</span>
      <span class="foot-brand">{esc(spec.get("footer_right", ""))}</span>
    </div>
  </div>
</body>
</html>
"""
    return html_doc, width, height


def render_editorial_cover(
    spec: dict[str, Any],
    base_dir: Path | None,
    font_css: str,
    variant_override: str | None = None,
) -> tuple[str, int, int]:
    variant = variant_override or str(spec.get("variant", "5x2"))
    if variant not in EDITORIAL_VARIANTS:
        raise ValueError(
            f"Unsupported editorial-cover variant '{variant}'. "
            f"Choose from: {', '.join(EDITORIAL_VARIANTS)}"
        )
    width, height = EDITORIAL_VARIANTS[variant]
    art_uri = resolve_image_uri(spec.get("art_image"), base_dir)
    art_pos = esc(spec.get("art_position", "56% 50%" if variant == "5x2" else "center 48%"))

    title_html = (
        f'{esc(spec.get("title_line1", ""))}<br/>'
        f'{esc(spec.get("title_line2_prefix", ""))}'
        f'<span class="accent">{esc(spec.get("title_line2_accent", ""))}</span>'
    )

    if variant == "3x4":
        bg_xhs = esc(spec.get("bg_color", XHS_BG))
        accent_xhs = esc(spec.get("accent_color_xhs", XHS_ACCENT))
        brand, topic = _split_brand_topic(
            spec.get("brand") or spec.get("kicker"),
            spec.get("topic"),
            default_brand="循证营养手帐",
        )
        masthead_html = _render_masthead_html(
            brand, topic, str(spec.get("top_tag", "深度图解"))
        )
        art_block = (
            f'<div class="art-box"><img src="{esc(art_uri)}" /></div>'
            if art_uri
            else ""
        )
        foot_left = str(spec.get("footer_caption", spec.get("meta", "")))
        foot_right = str(spec.get("footer_right", "")).strip()
        foot_right_html = (
            f'<span class="foot-brand">{esc(foot_right)}</span>' if foot_right else ""
        )
        foot_cls = "foot-bar" if foot_right else "foot-bar single"
        html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {bg_xhs}; color: {XHS_INK};
    font-family: {FONT_HAND};
    padding: 48px 58px 42px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  {MASTHEAD_CSS}
  .header {{ text-align: center; margin-top: 22px; }}
  h1 {{
    font-family: {FONT_DISPLAY};
    font-size: 76px; line-height: 1.24; color: {XHS_INK}; font-weight: 400; letter-spacing: 0.03em;
  }}
  .accent {{ color: {accent_xhs}; }}
  .sub {{
    margin-top: 14px; display: inline-flex; align-items: center; gap: 16px;
    font-family: {FONT_HAND}; font-size: 27px; color: {XHS_BODY}; letter-spacing: 0.04em;
  }}
  .sub::before, .sub::after {{ content: ""; width: 32px; height: 1px; background: #cbd5e1; }}
  .art-box {{
    margin-top: 24px; width: 100%; flex: 1; overflow: hidden; border-radius: 18px;
    background: #ffffff;
  }}
  .art-box img {{ width: 100%; height: 108%; object-fit: cover; object-position: {art_pos}; transform: translateY(-3%); }}
  .foot-bar {{
    margin-top: 20px; padding-top: 14px; border-top: 1px solid {XHS_LINE_LIGHT};
    display: flex; justify-content: space-between; align-items: center;
    font-family: {FONT_CLEAN}; font-size: 19px; color: {XHS_MUTED}; letter-spacing: 0.03em;
  }}
  .foot-bar.single {{ justify-content: center; }}
  .foot-brand {{ font-family: {FONT_DISPLAY}; font-size: 20px; color: {XHS_BRAND_FOOT}; letter-spacing: 0.05em; }}
</style>
</head>
<body>
  <div>
    {masthead_html}
    <div class="header">
      <h1>{title_html}</h1>
      <div class="sub">{esc(spec.get("subtitle", ""))}</div>
    </div>
  </div>
  {art_block}
  <div class="{foot_cls}">
    <span>{esc(foot_left)}</span>
    {foot_right_html}
  </div>
</body>
</html>
"""
        return html_doc, width, height

    # X Articles 5:2 & 16:9 panoramic editorial banner (warm ivory Weibei style)
    bg_start = esc(spec.get("bg_start", "#f6f1e6"))
    bg_mid = esc(spec.get("bg_mid", "#ede6d6"))
    bg_end = esc(spec.get("bg_end", "#e5ddcb"))
    accent = esc(spec.get("accent_color", "#a64635"))
    is_banner = variant == "5x2"
    art_w = 785 if is_banner else 790
    copy_left = 74 if is_banner else 88
    copy_w = 620 if is_banner else 710
    h1_size = 62 if is_banner else 72
    kicker_size = 20 if is_banner else 23
    sub_size = 23 if is_banner else 27
    meta_size = 18 if is_banner else 20
    art_block = (
        f'<div class="art-wrap"><img src="{esc(art_uri)}" /></div>' if art_uri else ""
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden; position: relative;
    background: linear-gradient(160deg, {bg_start} 0%, {bg_mid} 54%, {bg_end} 100%);
    font-family: {FONT_CLEAN};
  }}
  .art-wrap {{
    position: absolute; right: 0; top: 0; width: {art_w}px; height: {height}px; overflow: hidden;
    -webkit-mask-image: linear-gradient(to right, transparent 0%, rgba(0,0,0,0.3) 8%, black 22%, black 100%);
    mask-image: linear-gradient(to right, transparent 0%, rgba(0,0,0,0.3) 8%, black 22%, black 100%);
  }}
  .art-wrap img {{ width: 100%; height: 100%; object-fit: cover; object-position: {art_pos}; }}
  .copy {{ position: absolute; left: {copy_left}px; top: 50%; transform: translateY(-50%); width: {copy_w}px; z-index: 2; }}
  .kicker {{
    display: inline-flex; align-items: center; gap: 10px;
    font-size: {kicker_size}px; font-weight: 600; letter-spacing: 0.16em; color: {accent}; margin-bottom: 22px;
  }}
  .kicker::before {{ content: ""; display: inline-block; width: 28px; height: 3px; background: {accent}; border-radius: 2px; }}
  h1 {{
    font-family: 'WeibeiCustom', 'SongtiBlack', serif;
    font-size: {h1_size}px; line-height: 1.25; letter-spacing: 0.02em; color: #1f1b18; font-weight: 700; margin-bottom: 24px;
  }}
  .accent {{ color: {accent}; }}
  .sub {{ font-size: {sub_size}px; line-height: 1.5; color: #5b5248; font-weight: 500; letter-spacing: 0.03em; }}
  .divider {{ width: 50px; height: 2px; background: rgba(91, 82, 72, 0.28); margin: 24px 0 18px; }}
  .meta {{ font-size: {meta_size}px; color: #827668; letter-spacing: 0.08em; font-weight: 500; }}
</style>
</head>
<body>
  {art_block}
  <div class="copy">
    <div class="kicker">{esc(spec.get("kicker", ""))}</div>
    <h1>{title_html}</h1>
    <div class="sub">{esc(spec.get("subtitle", ""))}</div>
    <div class="divider"></div>
    <div class="meta">{esc(spec.get("meta", ""))}</div>
  </div>
</body>
</html>
"""
    return html_doc, width, height


def render_swiss_compare(
    spec: dict[str, Any], _base_dir: Path | None, font_css: str
) -> tuple[str, int, int]:
    """3:4 zero-illustration de-boxed editorial A/B comparison card."""
    width, height = 1080, 1440
    bg = esc(spec.get("bg_color", XHS_BG))

    brand, topic = _split_brand_topic(
        spec.get("brand") or spec.get("top_left"),
        spec.get("topic"),
        default_brand="循证营养手帐",
    )
    masthead_html = _render_masthead_html(
        brand, topic, str(spec.get("top_badge", "对比笔记"))
    )

    left = spec.get("left_card", {})
    right = spec.get("right_card", {})

    def _card_paragraphs(card: dict[str, Any]) -> str:
        return "".join(f"<p>{esc(p)}</p>" for p in card.get("paragraphs", []))

    def _card_title(card: dict[str, Any]) -> str:
        raw = str(card.get("title", ""))
        return "<br/>".join(esc(line) for line in raw.split("\n"))

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {bg}; color: {XHS_INK};
    font-family: {FONT_HAND};
    padding: 52px 66px 46px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  {MASTHEAD_CSS}
  .headline-block {{ margin-top: 34px; }}
  .tag-line {{
    font-family: {FONT_DISPLAY}; font-size: 25px; color: {XHS_RED}; letter-spacing: 0.06em; margin-bottom: 14px;
  }}
  h1 {{
    font-family: {FONT_DISPLAY};
    font-size: 76px; line-height: 1.22; font-weight: 400; letter-spacing: 0.02em; color: {XHS_INK};
  }}
  .highlight {{
    color: {XHS_ACCENT};
    background: linear-gradient(transparent 68%, rgba(234, 88, 42, 0.14) 68%);
    padding: 0 8px 2px; display: inline-block; margin-top: 6px;
  }}
  .subtitle {{
    margin-top: 22px; font-family: {FONT_HAND}; font-size: 27px; line-height: 1.62; color: {XHS_BODY};
  }}
  .vs-grid {{
    margin-top: 38px; padding-top: 30px; border-top: 1.5px solid {XHS_LINE};
    display: grid; grid-template-columns: 1fr 1px 1fr; gap: 38px; align-items: stretch;
  }}
  .v-divider {{ width: 1px; background: {XHS_LINE}; }}
  .col {{ display: flex; flex-direction: column; justify-content: space-between; min-height: 440px; }}
  .col-tag {{
    display: inline-block; align-self: flex-start;
    font-family: {FONT_DISPLAY}; font-size: 23px; letter-spacing: 0.06em;
    padding: 2px 10px 4px; margin-bottom: 18px;
  }}
  .col.good .col-tag {{
    color: {XHS_PRIMARY}; background: linear-gradient(transparent 58%, rgba(20, 99, 80, 0.14) 58%);
  }}
  .col.warn .col-tag {{
    color: {XHS_RED}; background: linear-gradient(transparent 58%, rgba(217, 56, 41, 0.13) 58%);
  }}
  .col h2 {{
    font-family: {FONT_DISPLAY}; font-size: 36px; line-height: 1.32; font-weight: 400;
    margin-bottom: 20px; color: {XHS_INK};
  }}
  .col p {{
    font-family: {FONT_HAND}; font-size: 25px; line-height: 1.68; color: {XHS_BODY}; margin-bottom: 18px;
  }}
  .col .verdict {{
    margin-top: auto; padding-top: 16px; border-top: 1px dashed #d5dde5;
    font-family: {FONT_DISPLAY}; font-size: 24px;
  }}
  .col.good .verdict {{ color: {XHS_PRIMARY}; }}
  .col.warn .verdict {{ color: {XHS_RED}; }}
  .bottom-rule {{
    margin-top: 34px; padding: 20px 0 6px 24px;
    border-top: 1.5px solid {XHS_LINE}; border-left: 5px solid {XHS_PRIMARY};
  }}
  .bottom-rule .label {{
    font-family: {FONT_DISPLAY}; font-size: 23px; color: {XHS_PRIMARY}; letter-spacing: 0.08em; margin-bottom: 10px;
  }}
  .bottom-rule .text {{
    font-family: {FONT_HAND}; font-size: 26px; line-height: 1.62; color: {XHS_INK};
  }}
  .meta-foot {{
    margin-top: 20px; padding-top: 14px; border-top: 1px solid {XHS_LINE_LIGHT};
    display: flex; justify-content: space-between; align-items: center;
    font-family: {FONT_CLEAN}; font-size: 18px; color: {XHS_MUTED};
  }}
  .foot-brand {{ font-family: {FONT_DISPLAY}; font-size: 19px; color: {XHS_BRAND_FOOT}; letter-spacing: 0.05em; }}
</style>
</head>
<body>
  <div>
    {masthead_html}
    <div class="headline-block">
      <div class="tag-line">{esc(spec.get("kicker", ""))}</div>
      <h1>{esc(spec.get("title_line1", ""))}<br/><span class="highlight">{esc(spec.get("title_highlight", ""))}</span></h1>
      <div class="subtitle">{esc(spec.get("subtitle", ""))}</div>
    </div>
    <div class="vs-grid">
      <div class="col good">
        <div>
          <div class="col-tag">{esc(left.get("tag", ""))}</div>
          <h2>{_card_title(left)}</h2>
          {_card_paragraphs(left)}
        </div>
        <div class="verdict">{esc(left.get("verdict", ""))}</div>
      </div>
      <div class="v-divider"></div>
      <div class="col warn">
        <div>
          <div class="col-tag">{esc(right.get("tag", ""))}</div>
          <h2>{_card_title(right)}</h2>
          {_card_paragraphs(right)}
        </div>
        <div class="verdict">{esc(right.get("verdict", ""))}</div>
      </div>
    </div>
    <div class="bottom-rule">
      <div class="label">{esc(spec.get("action_label", ""))}</div>
      <div class="text">{esc(spec.get("action_text", ""))}</div>
    </div>
  </div>
  <div class="meta-foot">
    <span>{esc(spec.get("footer_left", ""))}</span>
    <span class="foot-brand">{esc(spec.get("footer_right", ""))}</span>
  </div>
</body>
</html>
"""
    return html_doc, width, height


def build_html(
    spec: dict[str, Any],
    base_dir: Path | None = None,
    theme_override: str | None = None,
    variant_override: str | None = None,
) -> tuple[str, int, int]:
    """Build standalone HTML and target viewport dimensions from a spec dict."""
    theme = theme_override or str(spec.get("theme", ""))
    if theme not in SUPPORTED_THEMES:
        raise ValueError(
            f"Unsupported theme '{theme}'. Supported: {', '.join(SUPPORTED_THEMES)}"
        )
    font_css = build_font_faces()
    if theme == "gallery-food":
        return render_gallery_food(spec, base_dir, font_css)
    if theme == "medical-poster":
        return render_medical_poster(spec, base_dir, font_css)
    if theme == "mint-card":
        return render_mint_card(spec, base_dir, font_css)
    if theme == "editorial-cover":
        return render_editorial_cover(spec, base_dir, font_css, variant_override)
    return render_swiss_compare(spec, base_dir, font_css)


def export_png(
    html_content: str,
    width: int,
    height: int,
    output_path: Path,
    scale: int = 2,
    html_out: Path | None = None,
) -> Path:
    """Render HTML to a crisp Retina PNG via local headless Chrome/Chromium."""
    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    browser = find_browser_binary()

    temp_html: Path | None = None
    try:
        if html_out is not None:
            target_html = html_out.expanduser().resolve()
            target_html.parent.mkdir(parents=True, exist_ok=True)
            target_html.write_text(html_content, encoding="utf-8")
        else:
            fd, tmp_name = tempfile.mkstemp(prefix="xhs_card_", suffix=".html")
            os.close(fd)
            temp_html = Path(tmp_name)
            temp_html.write_text(html_content, encoding="utf-8")
            target_html = temp_html

        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            f"--force-device-scale-factor={scale}",
            f"--window-size={width},{height}",
            "--hide-scrollbars",
            f"--screenshot={output_path}",
            target_html.as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0 or not output_path.exists():
            raise RuntimeError(
                f"Headless browser export failed (exit={result.returncode}): {result.stderr.strip()}"
            )
    finally:
        if temp_html is not None and temp_html.exists():
            temp_html.unlink()

    return output_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render Xiaohongshu & X Articles visual cards from JSON specs."
    )
    parser.add_argument("--spec", required=True, help="Path to JSON card specification")
    parser.add_argument("--output", help="Output PNG path (required unless --dry-run)")
    parser.add_argument("--theme", choices=SUPPORTED_THEMES, help="Override theme ID")
    parser.add_argument(
        "--variant",
        choices=tuple(EDITORIAL_VARIANTS.keys()),
        help="Variant for editorial-cover theme",
    )
    parser.add_argument("--scale", type=int, default=2, help="Device scale factor (default: 2)")
    parser.add_argument("--html-out", help="Optional path to save generated HTML")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate HTML only without launching headless Chrome",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    html_content, width, height = build_html(
        spec,
        base_dir=spec_path.parent,
        theme_override=args.theme,
        variant_override=args.variant,
    )

    if args.dry_run:
        if args.html_out:
            out_html = Path(args.html_out).expanduser().resolve()
            out_html.parent.mkdir(parents=True, exist_ok=True)
            out_html.write_text(html_content, encoding="utf-8")
        print(f"DRY RUN OK: {width}x{height} (scale={args.scale})")
        return 0

    if not args.output:
        raise SystemExit("--output is required unless --dry-run is set.")

    out_png = export_png(
        html_content,
        width=width,
        height=height,
        output_path=Path(args.output),
        scale=args.scale,
        html_out=Path(args.html_out) if args.html_out else None,
    )
    print(f"RENDERED: {out_png} ({width * args.scale}x{height * args.scale})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
