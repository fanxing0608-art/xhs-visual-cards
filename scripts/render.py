#!/usr/bin/env python3
"""Zero-dependency JSON -> HTML -> 2x Retina PNG renderer for xhs-visual-cards.

Supports 4 built-in themes:
  - medical-poster   (1080x2000 modular health/science long-scroll infographic)
  - mint-card        (1080x1440 3:4 fresh mint visual contrast card)
  - editorial-cover  (5x2 X Articles 1500x600 / 16x9 1600x900 / 3x4 1080x1440)
  - swiss-compare    (1080x1440 3:4 zero-illustration Swiss A/B comparison card)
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
    "medical-poster",
    "mint-card",
    "editorial-cover",
    "swiss-compare",
)

EDITORIAL_VARIANTS: dict[str, tuple[int, int]] = {
    "5x2": (1500, 600),
    "16x9": (1600, 900),
    "3x4": (1080, 1440),
}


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
    """Generate @font-face declarations for discovered local CJK display fonts."""
    font_specs = (
        ("WeibeiCustom", ("weibeisc-bold.otf", "weibeisc"), "opentype", "700"),
        ("YuantiCustom", ("yuanti.ttc", "yuanti"), "truetype", "700"),
        ("LantingCustom", ("lantinghei.ttc", "lantinghei"), "truetype", "700"),
        ("PingFangCustom", ("pingfang.ttc", "notosanscjk"), "truetype", "400"),
    )
    rules: list[str] = []
    for family, patterns, fmt, weight in font_specs:
        found = _find_font_file(patterns)
        if found is not None:
            uri = found.resolve().as_uri()
            rules.append(
                f"@font-face {{ font-family: '{family}'; "
                f"src: url('{uri}') format('{fmt}'); font-weight: {weight}; }}"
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


def render_medical_poster(
    spec: dict[str, Any], base_dir: Path | None, font_css: str
) -> tuple[str, int, int]:
    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 2000))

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
    chips_html_parts: list[str] = []
    for idx, chip in enumerate(intro.get("chips", [])):
        cls = "chip" if idx == 0 else "chip neutral"
        chips_html_parts.append(f'<span class="{cls}">{esc(chip)}</span>')
    chips_html = "".join(chips_html_parts)

    compare = spec.get("compare_module", {})
    left = compare.get("left", {})
    right = compare.get("right", {})
    left_uri = resolve_image_uri(left.get("image"), base_dir)
    right_uri = resolve_image_uri(right.get("image"), base_dir)
    left_icon = (
        f'<div class="c-icon"><img src="{esc(left_uri)}" /></div>' if left_uri else ""
    )
    right_icon = (
        f'<div class="c-icon"><img src="{esc(right_uri)}" /></div>' if right_uri else ""
    )

    tips = spec.get("tips_module", {})
    tip_classes = ("t1", "t2", "t3", "t4")
    tips_parts: list[str] = []
    for idx, item in enumerate(tips.get("items", [])):
        cls = tip_classes[idx % len(tip_classes)]
        num = esc(item.get("num", f"{idx + 1:02d}"))
        tips_parts.append(
            f'<div class="tip-item {cls}">'
            f'<span class="t-num">{num}</span>'
            f'<div><div class="t-title">{esc(item.get("title", ""))}</div>'
            f'<div class="t-desc">{esc(item.get("desc", ""))}</div></div>'
            f"</div>"
        )
    tips_html = "".join(tips_parts)

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden; position: relative;
    background: #faf9f4;
    font-family: 'PingFangCustom', 'Noto Sans CJK SC', -apple-system, sans-serif;
    color: #24292e;
    padding: 42px 48px 46px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .corner-top {{
    position: absolute; top: 0; left: 0; width: 320px; height: 110px;
    background: linear-gradient(135deg, #f9d1bc 0%, rgba(249,209,188,0) 72%);
    border-bottom-right-radius: 100%; pointer-events: none;
  }}
  .corner-bottom {{
    position: absolute; bottom: 0; right: 0; width: 420px; height: 130px;
    background: linear-gradient(315deg, #f9d1bc 0%, rgba(249,209,188,0) 72%);
    border-top-left-radius: 100%; pointer-events: none;
  }}
  .top-row {{
    display: flex; justify-content: space-between; align-items: center; position: relative; z-index: 2;
  }}
  .brand {{
    display: inline-flex; align-items: center; gap: 12px;
    font-size: 22px; font-weight: 700; color: #3a3f45; letter-spacing: 0.05em;
  }}
  .brand-mark {{
    width: 34px; height: 34px; border-radius: 50%; background: #262b30; color: #fff;
    display: inline-flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 800;
  }}
  .top-tag {{
    background: #ffffff; border: 2px solid #eb6e44; color: #d9552b;
    padding: 7px 22px; border-radius: 999px; font-size: 21px; font-weight: 700; letter-spacing: 0.06em;
  }}
  .hero {{
    margin-top: 14px; display: flex; align-items: center; justify-content: space-between; gap: 20px;
    position: relative; z-index: 2;
  }}
  .hero-left {{ flex: 1; }}
  h1 {{
    font-family: 'YuantiCustom', 'LantingCustom', 'PingFangCustom', sans-serif;
    font-size: 62px; line-height: 1.24; font-weight: 900; letter-spacing: 0.01em;
    white-space: nowrap;
  }}
  .t-dark {{ color: #1f2428; display: block; }}
  .t-orange {{ color: #e8622a; display: block; margin-top: 8px; }}
  .hero-sub {{
    margin-top: 22px; display: inline-block;
    padding: 9px 0; border-top: 2px solid rgba(31, 36, 40, 0.16); border-bottom: 2px solid rgba(31, 36, 40, 0.16);
    font-size: 24px; font-weight: 600; color: #4a5159; letter-spacing: 0.06em;
  }}
  .hero-art {{ width: 320px; height: 320px; flex-shrink: 0; overflow: hidden; }}
  .hero-art img {{ width: 100%; height: 100%; object-fit: contain; transform: scale(1.08); }}
  .modules {{ display: flex; flex-direction: column; gap: 26px; position: relative; z-index: 2; margin-top: 8px; }}
  .mod-card {{
    background: #ffffff; border-radius: 24px; overflow: hidden;
    border: 2px solid #ece8df; box-shadow: 0 10px 26px rgba(45, 38, 30, 0.05);
  }}
  .mod-head {{
    padding: 15px 30px; color: #ffffff; font-size: 27px; font-weight: 800; letter-spacing: 0.06em;
    display: flex; align-items: center; gap: 12px;
  }}
  .mod-head::before {{ content: "◆"; font-size: 18px; opacity: 0.85; }}
  .mod-head.orange {{ background: linear-gradient(90deg, #ee6f36 0%, #f58c4e 100%); }}
  .mod-head.blue {{ background: linear-gradient(90deg, #4b6fb8 0%, #6288d2 100%); }}
  .mod-head.green {{ background: linear-gradient(90deg, #3e9970 0%, #52b285 100%); }}
  .mod-body {{ padding: 26px 30px 28px; }}
  .m1-text {{ font-size: 25px; line-height: 1.66; color: #343a40; font-weight: 500; }}
  .m1-text strong {{ color: #d65221; font-weight: 800; }}
  .m1-chips {{ margin-top: 18px; display: flex; gap: 16px; flex-wrap: wrap; }}
  .chip {{
    background: #fff4ec; border: 1.5px solid #f7cfb8; color: #c74b1e;
    padding: 8px 20px; border-radius: 999px; font-size: 21px; font-weight: 700;
  }}
  .chip.neutral {{ background: #f2f5fa; border-color: #d3dff2; color: #385898; }}
  .compare-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }}
  .c-box {{
    border-radius: 20px; padding: 20px 22px 22px;
    display: flex; flex-direction: column; align-items: center; text-align: center;
  }}
  .c-box.good {{ background: #f1f7f3; border: 2px solid #bfe2cd; }}
  .c-box.warn {{ background: #fef3ed; border: 2px solid #f7cab5; }}
  .c-pill {{ padding: 6px 20px; border-radius: 999px; font-size: 20px; font-weight: 800; color: #fff; letter-spacing: 0.06em; }}
  .c-box.good .c-pill {{ background: #36936a; }}
  .c-box.warn .c-pill {{ background: #e05d31; }}
  .c-icon {{ width: 250px; height: 240px; margin: 12px 0 10px; overflow: hidden; border-radius: 16px; }}
  .c-icon img {{ width: 100%; height: 100%; object-fit: contain; transform: scale(1.18); }}
  .c-title {{ font-size: 28px; font-weight: 800; color: #1f2428; margin-bottom: 6px; }}
  .c-methods {{ font-size: 21px; font-weight: 700; margin-bottom: 12px; }}
  .c-box.good .c-methods {{ color: #2b7b57; }}
  .c-box.warn .c-methods {{ color: #c94c23; }}
  .c-desc {{ font-size: 22px; line-height: 1.56; color: #444b52; text-align: left; }}
  .tips-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  .tip-item {{ border-radius: 18px; padding: 20px 22px; display: flex; align-items: flex-start; gap: 16px; }}
  .tip-item.t1 {{ background: #eef8f2; }}
  .tip-item.t2 {{ background: #eef4fc; }}
  .tip-item.t3 {{ background: #fff7e6; }}
  .tip-item.t4 {{ background: #f4f1fb; }}
  .t-num {{
    width: 44px; height: 44px; border-radius: 50%; color: #fff; font-size: 21px; font-weight: 800;
    display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; margin-top: 2px;
  }}
  .t1 .t-num {{ background: #47a379; }}
  .t2 .t-num {{ background: #5079c7; }}
  .t3 .t-num {{ background: #e69d2c; }}
  .t4 .t-num {{ background: #816cc7; }}
  .t-title {{ font-size: 24px; font-weight: 800; color: #1f2428; margin-bottom: 6px; }}
  .t-desc {{ font-size: 21px; line-height: 1.5; color: #4c535b; }}
  .footer {{ margin-top: 16px; text-align: center; position: relative; z-index: 2; }}
  .foot-slogan {{ font-size: 26px; font-weight: 800; color: #d65827; letter-spacing: 0.08em; margin-bottom: 8px; }}
  .foot-cite {{ font-size: 19px; color: #7b8085; letter-spacing: 0.03em; }}
</style>
</head>
<body>
  <div class="corner-top"></div>
  <div class="corner-bottom"></div>
  <div class="top-row">
    <div class="brand"><span class="brand-mark">+</span> {esc(spec.get("brand", "循证健康科普"))}</div>
    <div class="top-tag">{esc(spec.get("top_tag", "科普图鉴"))}</div>
  </div>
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
  <div class="modules">
    <div class="mod-card">
      <div class="mod-head orange">{esc(intro.get("title", ""))}</div>
      <div class="mod-body">
        <div class="m1-text">{intro_body_html}</div>
        <div class="m1-chips">{chips_html}</div>
      </div>
    </div>
    <div class="mod-card">
      <div class="mod-head blue">{esc(compare.get("title", ""))}</div>
      <div class="mod-body">
        <div class="compare-grid">
          <div class="c-box good">
            <span class="c-pill">{esc(left.get("pill", ""))}</span>
            {left_icon}
            <div class="c-title">{esc(left.get("title", ""))}</div>
            <div class="c-methods">{esc(left.get("subtitle", ""))}</div>
            <div class="c-desc">{esc(left.get("desc", ""))}</div>
          </div>
          <div class="c-box warn">
            <span class="c-pill">{esc(right.get("pill", ""))}</span>
            {right_icon}
            <div class="c-title">{esc(right.get("title", ""))}</div>
            <div class="c-methods">{esc(right.get("subtitle", ""))}</div>
            <div class="c-desc">{esc(right.get("desc", ""))}</div>
          </div>
        </div>
      </div>
    </div>
    <div class="mod-card">
      <div class="mod-head green">{esc(tips.get("title", ""))}</div>
      <div class="mod-body"><div class="tips-grid">{tips_html}</div></div>
    </div>
  </div>
  <div class="footer">
    <div class="foot-slogan">{esc(spec.get("footer_slogan", ""))}</div>
    <div class="foot-cite">{esc(spec.get("footer_cite", ""))}</div>
  </div>
</body>
</html>
"""
    return html_doc, width, height


def render_mint_card(
    spec: dict[str, Any], base_dir: Path | None, font_css: str
) -> tuple[str, int, int]:
    width, height = 1080, 1440
    center_uri = resolve_image_uri(spec.get("center_image"), base_dir)
    img_height_pct = int(spec.get("image_height_pct", 186))
    img_offset_pct = int(spec.get("image_offset_pct", -23))
    art_html = (
        f'<div class="art-stage"><img src="{esc(center_uri)}" /></div>'
        if center_uri
        else ""
    )

    left_stat = spec.get("left_stat", {})
    right_stat = spec.get("right_stat", {})
    step_classes = ("s1", "s2", "s3")
    steps_parts: list[str] = []
    for idx, step in enumerate(spec.get("steps", [])[:3]):
        cls = step_classes[idx % 3]
        num = esc(step.get("num", f"{idx + 1:02d}"))
        steps_parts.append(
            f'<div class="step-pill {cls}">'
            f'<div class="step-head"><span class="step-num">{num}</span>'
            f'<span class="step-title">{esc(step.get("title", ""))}</span></div>'
            f'<div class="step-desc">{esc(step.get("desc", ""))}</div>'
            f"</div>"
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
    width: {width}px; height: {height}px; overflow: hidden; position: relative;
    background: linear-gradient(170deg, #dff4f1 0%, #eaf8f5 32%, #d8f0ec 100%);
    font-family: 'PingFangCustom', 'Noto Sans CJK SC', -apple-system, sans-serif;
    color: #1c3532;
    padding: 44px 48px 40px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .bg-orb-1 {{
    position: absolute; top: -120px; right: -80px; width: 420px; height: 420px; border-radius: 50%;
    background: radial-gradient(circle, rgba(255,255,255,0.68) 0%, rgba(255,255,255,0) 70%);
    pointer-events: none;
  }}
  .bg-orb-2 {{
    position: absolute; bottom: -100px; left: -100px; width: 460px; height: 460px; border-radius: 50%;
    background: radial-gradient(circle, rgba(16, 152, 134, 0.14) 0%, rgba(16, 152, 134, 0) 70%);
    pointer-events: none;
  }}
  .top-row {{ display: flex; justify-content: space-between; align-items: center; position: relative; z-index: 2; }}
  .brand-pill {{
    display: inline-flex; align-items: center; gap: 10px;
    font-size: 22px; font-weight: 700; color: #0f766e; letter-spacing: 0.06em;
  }}
  .brand-dot {{
    width: 30px; height: 30px; border-radius: 50%; background: #0d9488; color: #fff;
    display: inline-flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 800;
  }}
  .bubble-tag {{
    background: #ffffff; border: 2.5px solid #eb6b56; color: #d9533f;
    padding: 8px 24px; border-radius: 999px; font-size: 22px; font-weight: 700; letter-spacing: 0.08em;
    box-shadow: 0 4px 12px rgba(235, 107, 86, 0.12);
  }}
  .hero-header {{ text-align: center; margin-top: 16px; position: relative; z-index: 2; }}
  h1 {{
    font-family: 'YuantiCustom', 'LantingCustom', 'PingFangCustom', sans-serif;
    font-size: 74px; line-height: 1.2; font-weight: 900; letter-spacing: 0.03em;
    color: #0e6f68; -webkit-text-stroke: 10px #ffffff; paint-order: stroke fill;
    filter: drop-shadow(0 5px 10px rgba(14, 111, 104, 0.16));
  }}
  .h1-accent {{ color: #e65842; -webkit-text-stroke: 10px #ffffff; paint-order: stroke fill; }}
  .sub-capsule {{
    display: inline-block; margin-top: 16px;
    background: linear-gradient(90deg, #0d9488 0%, #14b8a6 100%);
    color: #ffffff; padding: 10px 34px; border-radius: 999px;
    font-size: 24px; font-weight: 600; letter-spacing: 0.08em;
    box-shadow: 0 6px 16px rgba(13, 148, 136, 0.24);
  }}
  .main-card {{
    margin-top: 22px; background: #ffffff; border-radius: 28px;
    border: 2.5px solid rgba(13, 148, 136, 0.22);
    box-shadow: 0 14px 36px rgba(15, 118, 110, 0.09);
    padding: 28px 32px 30px; position: relative; z-index: 2;
    display: flex; flex-direction: column; gap: 22px;
  }}
  .section-bar {{
    align-self: center; background: linear-gradient(90deg, #0f766e, #14998c);
    color: #ffffff; padding: 9px 32px; border-radius: 999px;
    font-size: 24px; font-weight: 700; letter-spacing: 0.06em;
  }}
  .section-bar.coral {{ background: linear-gradient(90deg, #e05a47, #f07b54); }}
  .art-panel {{
    width: 100%; border-radius: 22px; overflow: hidden;
    background: #f7f3e7; border: 1.5px solid #e7e1d1;
    padding: 18px 20px 14px; display: flex; flex-direction: column; gap: 10px;
  }}
  .vs-head-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  .vs-stat {{
    padding: 12px 16px; border-radius: 16px; gap: 10px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .vs-stat.left {{ background: #e3f5f1; border: 2px solid #0d9488; }}
  .vs-stat.right {{ background: #fff2ec; border: 2px solid #e87a5d; }}
  .vs-left-col {{ display: flex; flex-direction: column; gap: 4px; min-width: 0; }}
  .bf-title {{ font-size: 20px; font-weight: 800; white-space: nowrap; }}
  .vs-stat.left .bf-title {{ color: #0f766e; }}
  .vs-stat.right .bf-title {{ color: #c45338; }}
  .bf-tag {{
    display: inline-block; align-self: flex-start; font-size: 16px; font-weight: 700;
    padding: 2px 10px; border-radius: 999px; color: #fff; white-space: nowrap;
  }}
  .vs-stat.left .bf-tag {{ background: #0d9488; }}
  .vs-stat.right .bf-tag {{ background: #9ca3af; }}
  .bf-num {{ font-size: 36px; font-weight: 900; line-height: 1; white-space: nowrap; flex-shrink: 0; }}
  .vs-stat.left .bf-num {{ color: #0b6e65; }}
  .vs-stat.right .bf-num {{ color: #d95d40; }}
  .bf-unit {{ font-size: 18px; font-weight: 600; margin-left: 3px; }}
  .art-stage {{ width: 100%; height: 390px; overflow: hidden; position: relative; }}
  .art-stage img {{
    width: 100%; height: {img_height_pct}%; object-fit: contain;
    object-position: center 50%; transform: translateY({img_offset_pct}%);
  }}
  .steps-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
  .step-pill {{ border-radius: 18px; padding: 18px 18px 20px; display: flex; flex-direction: column; gap: 8px; }}
  .step-pill.s1 {{ background: #eefaf7; border: 1.5px solid #bfe6dd; }}
  .step-pill.s2 {{ background: #eff6ff; border: 1.5px solid #c4dcfb; }}
  .step-pill.s3 {{ background: #fff6ed; border: 1.5px solid #fbd7b5; }}
  .step-head {{ display: flex; align-items: center; gap: 10px; }}
  .step-num {{
    width: 34px; height: 34px; border-radius: 50%; color: #fff; font-size: 19px; font-weight: 800;
    display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  }}
  .s1 .step-num {{ background: #0d9488; }}
  .s2 .step-num {{ background: #3b82f6; }}
  .s3 .step-num {{ background: #ea580c; }}
  .step-title {{ font-size: 23px; font-weight: 800; color: #1f2937; }}
  .step-desc {{ font-size: 21px; line-height: 1.52; color: #475569; font-weight: 500; }}
  .foot-bar {{
    margin-top: 14px; display: flex; justify-content: space-between; align-items: center;
    font-size: 19px; color: #3c6e68; font-weight: 500; position: relative; z-index: 2;
  }}
</style>
</head>
<body>
  <div class="bg-orb-1"></div>
  <div class="bg-orb-2"></div>
  <div class="top-row">
    <div class="brand-pill"><span class="brand-dot">+</span> {esc(spec.get("brand", "循证健康科普"))}</div>
    <div class="bubble-tag">{esc(spec.get("top_tag", "健康干货"))}</div>
  </div>
  <div class="hero-header">
    <h1><span class="h1-accent">{esc(spec.get("title_accent", ""))}</span>{esc(spec.get("title_line1_rest", ""))}<br/>{esc(spec.get("title_line2", ""))}</h1>
    <div class="sub-capsule">{esc(spec.get("sub_capsule", ""))}</div>
  </div>
  <div class="main-card">
    <div class="section-bar">{esc(spec.get("compare_bar_title", ""))}</div>
    <div class="art-panel">
      <div class="vs-head-row">
        <div class="vs-stat left">
          <div class="vs-left-col">
            <div class="bf-title">{esc(left_stat.get("title", ""))}</div>
            <span class="bf-tag">{esc(left_stat.get("badge", ""))}</span>
          </div>
          <div class="bf-num">{esc(left_stat.get("value", ""))}<span class="bf-unit">{esc(left_stat.get("unit", ""))}</span></div>
        </div>
        <div class="vs-stat right">
          <div class="vs-left-col">
            <div class="bf-title">{esc(right_stat.get("title", ""))}</div>
            <span class="bf-tag">{esc(right_stat.get("badge", ""))}</span>
          </div>
          <div class="bf-num">{esc(right_stat.get("value", ""))}<span class="bf-unit">{esc(right_stat.get("unit", ""))}</span></div>
        </div>
      </div>
      {art_html}
    </div>
    <div class="section-bar coral">{esc(spec.get("steps_bar_title", ""))}</div>
    <div class="steps-grid">{steps_html}</div>
  </div>
  <div class="foot-bar">
    <span>{esc(spec.get("footer_left", ""))}</span>
    <span>{esc(spec.get("footer_right", ""))}</span>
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
    bg_start = esc(spec.get("bg_start", "#f6f1e6"))
    bg_mid = esc(spec.get("bg_mid", "#ede6d6"))
    bg_end = esc(spec.get("bg_end", "#e5ddcb"))
    accent = esc(spec.get("accent_color", "#a64635"))
    art_pos = esc(spec.get("art_position", "56% 50%" if variant == "5x2" else "center 48%"))

    title_html = (
        f'{esc(spec.get("title_line1", ""))}<br/>'
        f'{esc(spec.get("title_line2_prefix", ""))}'
        f'<span class="accent">{esc(spec.get("title_line2_accent", ""))}</span>'
    )

    if variant == "3x4":
        art_block = (
            f'<div class="art-box"><img src="{esc(art_uri)}" /></div>'
            if art_uri
            else ""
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
    background: linear-gradient(180deg, {bg_start} 0%, {bg_mid} 48%, {bg_end} 100%);
    font-family: 'PingFangCustom', 'Noto Sans CJK SC', -apple-system, sans-serif;
  }}
  .art-box {{
    position: absolute; left: 0; right: 0; bottom: 86px; height: 970px; overflow: hidden;
    -webkit-mask-image: linear-gradient(to bottom, transparent 0%, rgba(0,0,0,0.45) 8%, black 18%, black 90%, transparent 100%);
    mask-image: linear-gradient(to bottom, transparent 0%, rgba(0,0,0,0.45) 8%, black 18%, black 90%, transparent 100%);
  }}
  .art-box img {{ width: 100%; height: 112%; object-fit: cover; object-position: {art_pos}; transform: translateY(-4%); }}
  .header {{ position: absolute; top: 62px; left: 68px; right: 68px; text-align: center; z-index: 2; }}
  .kicker {{ display: inline-block; font-size: 22px; font-weight: 600; letter-spacing: 0.22em; color: {accent}; margin-bottom: 16px; }}
  h1 {{
    font-family: 'WeibeiCustom', 'Songti SC', serif;
    font-size: 72px; line-height: 1.24; color: #1f1b18; font-weight: 700; margin-bottom: 18px;
  }}
  .accent {{ color: {accent}; }}
  .sub {{ font-size: 26px; color: #5b5248; letter-spacing: 0.04em; font-weight: 500; }}
  .footer-cap {{
    position: absolute; bottom: 44px; left: 72px; right: 72px; text-align: center; z-index: 2;
    font-size: 23px; font-weight: 600; color: #61574c; letter-spacing: 0.08em;
  }}
</style>
</head>
<body>
  {art_block}
  <div class="header">
    <div class="kicker">{esc(spec.get("kicker", ""))}</div>
    <h1>{title_html}</h1>
    <div class="sub">{esc(spec.get("subtitle", ""))}</div>
  </div>
  <div class="footer-cap">{esc(spec.get("footer_caption", spec.get("meta", "")))}</div>
</body>
</html>
"""
        return html_doc, width, height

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
    font-family: 'PingFangCustom', 'Noto Sans CJK SC', -apple-system, sans-serif;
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
    font-family: 'WeibeiCustom', 'Songti SC', serif;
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
    width, height = 1080, 1440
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
  :root {{
    --paper: #fafaf8; --ink: #0e0e0e; --text-body: #2a2a2a; --text-secondary: #5c5c5c;
    --accent: #FF5A1F; --accent-dark: #c2410c; --accent-tint: #fff3ed;
    --good-tint: #eef5f0; --good: #1f6b47;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: var(--paper); color: var(--ink);
    font-family: 'PingFangCustom', 'Noto Sans CJK SC', -apple-system, sans-serif;
    padding: 58px 64px 56px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .top-grid {{
    display: flex; justify-content: space-between; align-items: center;
    border-top: 5px solid var(--ink); border-bottom: 2px solid var(--ink);
    padding: 16px 0; font-size: 22px; font-weight: 700; letter-spacing: 0.12em;
  }}
  .badge {{ background: var(--ink); color: #ffffff; padding: 6px 16px; font-size: 20px; letter-spacing: 0.1em; }}
  .headline-block {{ margin-top: 38px; }}
  .tag-line {{ font-size: 24px; font-weight: 700; color: var(--accent-dark); letter-spacing: 0.08em; margin-bottom: 18px; }}
  h1 {{
    font-family: 'LantingCustom', 'PingFangCustom', sans-serif;
    font-size: 76px; line-height: 1.18; font-weight: 800; letter-spacing: -0.02em; color: var(--ink);
  }}
  .highlight {{ background: var(--accent); color: #ffffff; padding: 2px 14px 6px; display: inline-block; margin-top: 8px; }}
  .subtitle {{ margin-top: 24px; font-size: 27px; line-height: 1.55; color: var(--text-body); font-weight: 500; }}
  .vs-grid {{ margin-top: 40px; display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }}
  .card {{
    border: 2.5px solid var(--ink); padding: 34px 30px;
    display: flex; flex-direction: column; justify-content: space-between; min-height: 490px;
  }}
  .card.good {{ background: var(--good-tint); }}
  .card.warn {{ background: var(--accent-tint); border-color: var(--accent-dark); }}
  .card-tag {{
    display: inline-block; align-self: flex-start;
    padding: 8px 16px; font-size: 21px; font-weight: 700; letter-spacing: 0.08em; margin-bottom: 22px;
  }}
  .card.good .card-tag {{ background: var(--good); color: #fff; }}
  .card.warn .card-tag {{ background: var(--accent-dark); color: #fff; }}
  .card h2 {{ font-size: 36px; line-height: 1.3; font-weight: 800; margin-bottom: 22px; color: var(--ink); }}
  .card p {{ font-size: 25px; line-height: 1.62; color: var(--text-body); margin-bottom: 18px; }}
  .card .verdict {{ margin-top: auto; padding-top: 18px; border-top: 1.5px solid rgba(0,0,0,0.14); font-size: 23px; font-weight: 700; }}
  .card.good .verdict {{ color: var(--good); }}
  .card.warn .verdict {{ color: var(--accent-dark); }}
  .bottom-rule {{ margin-top: 34px; background: var(--ink); color: #ffffff; padding: 28px 34px; }}
  .bottom-rule .label {{ font-size: 21px; font-weight: 700; color: #ff9c73; letter-spacing: 0.12em; margin-bottom: 10px; }}
  .bottom-rule .text {{ font-size: 26px; line-height: 1.55; font-weight: 500; }}
  .meta-foot {{ margin-top: 24px; display: flex; justify-content: space-between; font-size: 19px; color: var(--text-secondary); font-weight: 500; }}
</style>
</head>
<body>
  <div>
    <div class="top-grid">
      <span>{esc(spec.get("top_left", ""))}</span>
      <span class="badge">{esc(spec.get("top_badge", ""))}</span>
    </div>
    <div class="headline-block">
      <div class="tag-line">{esc(spec.get("kicker", ""))}</div>
      <h1>{esc(spec.get("title_line1", ""))}<br/><span class="highlight">{esc(spec.get("title_highlight", ""))}</span></h1>
      <div class="subtitle">{esc(spec.get("subtitle", ""))}</div>
    </div>
    <div class="vs-grid">
      <div class="card good">
        <div>
          <div class="card-tag">{esc(left.get("tag", ""))}</div>
          <h2>{_card_title(left)}</h2>
          {_card_paragraphs(left)}
        </div>
        <div class="verdict">{esc(left.get("verdict", ""))}</div>
      </div>
      <div class="card warn">
        <div>
          <div class="card-tag">{esc(right.get("tag", ""))}</div>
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
    <span>{esc(spec.get("footer_right", ""))}</span>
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
