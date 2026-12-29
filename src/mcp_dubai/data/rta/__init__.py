"""
RTA: Roads and Transport Authority data via Dubai Pulse.

Tier: 1 (Dubai Pulse OAuth required)
Source: https://apis.data.dubai
Brief section: 5.2 (transport)

Note: the GTFS helper returns the recorded anonymous 7z URL from the
legacy Dubai Pulse host and its availability history. The query APIs
for RTA datasets require OAuth credentials. The Dubai Pulse portal
itself was decommissioned and now redirects to https://data.dubai.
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
