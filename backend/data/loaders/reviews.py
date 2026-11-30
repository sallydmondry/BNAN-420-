"""Market Agent's loader: SIMULATED employee reviews for fictional companies."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from backend.core.config import SIMULATED_DIR


@lru_cache(maxsize=1)
def simulated_reviews() -> dict[str, Any]:
    """``{"companies": [{"name", "reviews": [...]}, ...]}`` — all fictional, clearly labeled SIMULATED."""
    p = SIMULATED_DIR / "reviews.json"
    return json.loads(p.read_text()) if p.exists() else {"companies": []}
