"""
RTA: Roads and Transport Authority data via Dubai Pulse.

Tier: 1 (Dubai Pulse OAuth required)
Source: https://apis.data.dubai
Brief section: 5.2 (transport)

The GTFS helper returns the public Data Dubai dataset page and the last
verified service dates. Only the three RTA query tools require OAuth.
"""

from __future__ import annotations

FEATURE_META: dict[str, object] = {
    "name": "rta",
    "description": (
        "Dubai Roads and Transport Authority data via Dubai Pulse: metro "
        "stations, bus routes and Salik tariff history. Static GTFS download guidance."
    ),
    "tier": 1,
    "requires_auth": True,
    "source_url": "https://apis.data.dubai",
}
