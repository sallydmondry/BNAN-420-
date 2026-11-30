"""Money formatting shared by every agent's text (formatting only, no arithmetic)."""

from __future__ import annotations


def usd(x: float) -> str:
    """Whole-dollar string, e.g. ``$1,234`` (negative values keep their sign)."""
    return f"${x:,.0f}" if x >= 0 else f"-${abs(x):,.0f}"


def usd_abs(x: float) -> str:
    """Whole-dollar string of the absolute value, for sentences that already say 'more'/'short'."""
    return f"${abs(x):,.0f}"
