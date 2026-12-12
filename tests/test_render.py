"""Unit tests for xhs-visual-cards renderer."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"
EXAMPLES_DIR = SKILL_ROOT / "examples"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import render  # noqa: E402


class TestXhsVisualCardsRender(unittest.TestCase):
    def test_gallery_food_example(self) -> None:
        spec = json.loads(
            (EXAMPLES_DIR / "gallery_food_anti_inflammatory.json").read_text(encoding="utf-8")
        )
        html_out, w, h = render.build_html(spec, base_dir=EXAMPLES_DIR)
        self.assertEqual((w, h), (1080, 1440))
        self.assertIn("黄金食材搭档", html_out)
        self.assertIn("番茄 + 橄榄油", html_out)
        self.assertIn("#fcfcfc", html_out)
        self.assertIn("HannotateSC-W7", html_out)
        self.assertIn('<span class="mh-topic">天然食材搭配</span>', html_out)

    def test_medical_poster_example(self) -> None:
        spec = json.loads((EXAMPLES_DIR / "medical_poster_coffee.json").read_text(encoding="utf-8"))
        html_out, w, h = render.build_html(spec, base_dir=EXAMPLES_DIR)
        self.assertEqual((w, h), (1080, 2000))
        self.assertIn("差张滤纸血脂差一截", html_out)
        self.assertIn("<strong>抑制肝脏低密度脂蛋白受体活性</strong>", html_out)
        self.assertIn("换上纸质滤网", html_out)

    def test_mint_card_example(self) -> None:
        spec = json.loads((EXAMPLES_DIR / "mint_card_wallsit.json").read_text(encoding="utf-8"))
        html_out, w, h = render.build_html(spec, base_dir=EXAMPLES_DIR)
        self.assertEqual((w, h), (1080, 1440))
        self.assertIn("-8.24", html_out)
        self.assertIn("-4.49", html_out)
        self.assertIn("黄金频次", html_out)

    def test_editorial_cover_all_variants(self) -> None:
        spec = json.loads((EXAMPLES_DIR / "editorial_cover_food.json").read_text(encoding="utf-8"))
        expected = {
            "5x2": (1500, 600),
            "16x9": (1600, 900),
            "3x4": (1080, 1440),
        }
        for variant, dims in expected.items():
            html_out, w, h = render.build_html(spec, base_dir=EXAMPLES_DIR, variant_override=variant)
            self.assertEqual((w, h), dims)
            self.assertIn("削平血糖峰", html_out)

    def test_swiss_compare_example(self) -> None:
        spec = json.loads((EXAMPLES_DIR / "swiss_compare_coffee.json").read_text(encoding="utf-8"))
        html_out, w, h = render.build_html(spec, base_dir=EXAMPLES_DIR)
        self.assertEqual((w, h), (1080, 1440))
        self.assertIn("低密度胆固醇差一截", html_out)
        self.assertIn("带滤纸冲泡<br/>手冲 / 挂耳 / 滴滤", html_out)

    def test_html_escaping_prevents_injection(self) -> None:
        spec = {
            "theme": "swiss-compare",
            "title_line1": "<script>alert(1)</script>",
            "title_highlight": "A & B",
            "left_card": {"title": "L", "paragraphs": ["<b>safe</b>"]},
            "right_card": {"title": "R", "paragraphs": []},
        }
        html_out, _, _ = render.build_html(spec)
        self.assertNotIn("<script>alert(1)</script>", html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        self.assertIn("A &amp; B", html_out)

    def test_invalid_theme_and_variant_raise(self) -> None:
        with self.assertRaises(ValueError):
            render.build_html({"theme": "unknown-theme"})
        with self.assertRaises(ValueError):
            render.build_html({"theme": "editorial-cover", "variant": "99x1"})

    def test_cli_dry_run_writes_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_html = Path(tmpdir) / "card.html"
            rc = render.main(
                [
                    "--spec",
                    str(EXAMPLES_DIR / "swiss_compare_coffee.json"),
                    "--dry-run",
                    "--html-out",
                    str(out_html),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(out_html.exists())
            self.assertIn("<!DOCTYPE html>", out_html.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
