"""
FCSC Open Data: UAE federal open data portal (CKAN).

The federal catalogue uses CKAN action endpoints. Access checks have
returned HTTP 403 and connection timeouts. Confirm availability before
relying on federal customs statistics.

Tier: 0 (no auth)
Source: https://opendata.fcsc.gov.ae
Brief sections: 4.4, 5.10
"""

from __future__ import annotations

FEATURE_META: dict[str, object] = {
    "name": "fcsc_ckan",
    "description": (
        "UAE federal open data via the FCSC CKAN portal. Anonymous, no auth. "
        "Access has been unreliable. Confirm federal data at the source."
    ),
    "tier": 0,
    "requires_auth": False,
    "source_url": "https://opendata.fcsc.gov.ae",
}
