# -*- coding: utf-8 -*-
"""Cross-platform design-token parity checks (Python <-> canonical JSON <-> Web)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANONICAL = ROOT / "design-tokens" / "tokens.json"
PY_BUNDLE = ROOT / "zgy_ui" / "resources" / "design_tokens.json"
SYNC_SCRIPT = ROOT / "design-tokens" / "sync_tokens.py"
WEB_CSS = ROOT / "web" / "packages" / "tokens" / "styles" / "tokens.css"


class DesignTokenParityTests(unittest.TestCase):
    def test_sync_tokens_check_passes(self):
        if not SYNC_SCRIPT.exists():
            self.skipTest("design-tokens/sync_tokens.py not present in standalone package")
        proc = subprocess.run(
            [sys.executable, str(SYNC_SCRIPT), "--check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_python_bundle_matches_canonical_source(self):
        if not CANONICAL.exists():
            self.skipTest("design-tokens/tokens.json not present in standalone package")
        canonical = json.loads(CANONICAL.read_text(encoding="utf-8"))
        bundle = json.loads(PY_BUNDLE.read_text(encoding="utf-8"))
        self.assertEqual(bundle["schema"], canonical["schema"])
        self.assertEqual(bundle["version"], canonical["version"])
        self.assertEqual(bundle["theme_ids"], canonical["theme_ids"])
        self.assertEqual(bundle["font_families"], canonical["font_families"])
        self.assertEqual(bundle["spacing"], canonical["spacing"])
        self.assertEqual(bundle["radius"], canonical["radius"])
        self.assertEqual(bundle["control"], canonical["control"])
        self.assertEqual(bundle["states"], canonical["states"])
        self.assertEqual(bundle["motion"]["durations"], canonical["motion"]["durations"])
        self.assertEqual(bundle["motion"]["budget"], canonical["motion"]["budget"])

        # All themes expose identical semantic color keys.
        key_sets = [set(bundle["themes"][tid].keys()) for tid in bundle["theme_ids"]]
        self.assertEqual(len({frozenset(s) for s in key_sets}), 1)

    def test_python_theme_exports_exact_alpha_channels(self):
        import zgy_ui
        from zgy_ui.theme import THEMES

        liquid = THEMES["liquid-dark"]
        self.assertEqual(liquid["soft_border"], "rgba(255,255,255,26)")
        self.assertEqual(liquid["hairline"], "rgba(255,255,255,14)")
        self.assertEqual(liquid["field_bg"], "rgba(10,11,13,122)")
        self.assertEqual(liquid["scroll_handle"], "rgba(255,255,255,44)")
        self.assertEqual(liquid["scroll_hover"], "rgba(255,255,255,82)")
        self.assertEqual(liquid["scroll_pressed"], "rgba(255,255,255,120)")
        self.assertEqual(zgy_ui.normalize_theme("frosted-dark"), "liquid-dark")

    def test_web_css_is_scoped_not_global_root(self):
        if not WEB_CSS.exists():
            self.skipTest("web/packages/tokens/styles/tokens.css not present")
        css = WEB_CSS.read_text(encoding="utf-8")
        for line in css.splitlines():
            stripped = line.strip()
            self.assertFalse(stripped.startswith(":root"), "Must not pollute global :root")
            self.assertFalse(stripped.startswith("body "), "Must not pollute global body")
        for tid in ("daiqing-dark", "heritage", "liquid-dark", "frosted-dark"):
            self.assertIn(f'[data-zgy-theme="{tid}"]', css)

    def test_import_zgy_ui_loads_no_qt(self):
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, zgy_ui; "
                "bad = [m for m in sys.modules if m.startswith(('PySide2','PySide6','PyQt5','PyQt6'))]; "
                "assert not bad, bad",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
