"""
KHDA: Dubai private schools, ratings, and curricula.

The sample uses KHDA's school directory entries and annual tuition by grade.
Each record links to its source and states the year of its inspection rating.

Tier: 0 (no auth)
Source: https://web.khda.gov.ae/en/Education-Directory/Schools
Brief section: 5.4

"""

from __future__ import annotations

FEATURE_META: dict[str, object] = {
    "name": "khda",
    "description": (
        "Dubai private schools directory: curriculum, area, KHDA inspection "
        "rating, tuition ranges and contact links for a curated sample."
    ),
    "tier": 0,
    "requires_auth": False,
    "source_url": "https://web.khda.gov.ae/en/Education-Directory/Schools",
}
