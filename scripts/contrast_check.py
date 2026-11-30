"""WCAG AA contrast check for every text/background token pair the UI uses (from frontend/src/lib/tokens.ts).

.venv/bin/python -m scripts.contrast_check      # exit 1 if any pair is below 4.5:1 (normal text)
"""

from __future__ import annotations

import re
import sys

from backend.core.config import ROOT

W, B = "neutral.0", "brand."
PAIRS = [  # (text token, background token, where it's used)
    (B + "arizonaBlue", W, "headings, primary text"),
    (W, B + "arizonaBlue", "primary button, hero"),
    (B + "rain", B + "arizonaBlue", "hero eyebrow + icons (Rain on dark only)"),
    (W, B + "tinta", "tooltips, button hover"),
    (B + "arizonaRed", W, "warnings, Offer B"),
    (B + "arizonaRed", "tint.red", "error banner on red tint"),
    (W, B + "arizonaRed", "Offer B tag"),
    (B + "arroyo", W, "links, agent labels"),
    (W, B + "arroyo", "Offer C tag"),
    (B + "azurite", "tint.arroyo", "derived chip"),
    (B + "arizonaBlue", "tint.blue", "stated chip, verdict tile"),
    ("neutral.600", W, "secondary text"),
    ("neutral.700", W, "body text"),
    ("neutral.600", "neutral.50", "text on gray-50"),
    ("neutral.700", "neutral.100", "neutral chip"),
    ("neutral.500", W, "placeholder text"),
    (B + "azurite", W, "summaries"),
    ("neutral.600", "neutral.100", "segmented control (unselected)"),
]


def _tokens() -> dict[str, str]:
    """``{"brand.arroyo": "#106AB1", "tint.red": "#FBECEE", "neutral.600": ...}`` parsed from tokens.ts."""
    src = (ROOT / "frontend" / "src" / "lib" / "tokens.ts").read_text()
    out: dict[str, str] = {}
    for block, body in re.findall(r"export const (\w+) = \{(.*?)\}", src, re.S):
        for k, v in re.findall(r"(\w+): \"(#[0-9A-Fa-f]{6})\"", body):
            out[f"{block}.{k}"] = v
    return out


def _lum(hex_: str) -> float:
    c = [int(hex_[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a: str, b: str) -> float:
    """WCAG contrast ratio between two hex colors."""
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main() -> None:
    """Print every pair and fail below AA."""
    t = _tokens()
    bad = 0
    for fg, bg, where in PAIRS:
        r = ratio(t[fg], t[bg])
        ok = r >= 4.5
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'} {r:5.2f}:1  {fg:>17} on {bg:<17} {where}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
