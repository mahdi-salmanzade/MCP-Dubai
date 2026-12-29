"""
cost_of_living: ballpark Dubai living costs plus the deterministic rules.

Tier: 2 (curated business knowledge)

Rental medians describe registered leases. Use the DLD Rental Index for a
specific renewal. Grocery prices, school tuition and insurer rates are samples.
"""

from __future__ import annotations

FEATURE_META: dict[str, object] = {
    "name": "cost_of_living",
    "description": (
        "Dubai cost of living: rent medians by area and bedroom, DEWA bills "
        "and housing fee, grocery baskets, Nol and Salik transport costs, and "
        "British-curriculum school fees with the KHDA fee-cap rule."
    ),
    "tier": 2,
    "requires_auth": False,
    "source_url": "https://dubailand.gov.ae",
}
