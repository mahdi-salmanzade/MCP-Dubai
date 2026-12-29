"""RTA tool functions with credential-missing pattern."""

from __future__ import annotations

from typing import Any, cast

import httpx

from mcp_dubai._shared.auth import DubaiPulseAuthError, get_dubai_pulse_auth
from mcp_dubai._shared.constants import (
    DUBAI_DATA_PORTAL_BASE,
    DUBAI_PULSE_API_BASE,
    RTA_GTFS_DOWNLOAD_URL,
)
from mcp_dubai._shared.errors import now_iso, upstream_error_response
from mcp_dubai._shared.health import mark_failure, mark_success
from mcp_dubai._shared.http_client import HttpClientError
from mcp_dubai._shared.schemas import ToolResponse
from mcp_dubai.data.dubai_pulse.client import (
    DubaiPulseClient,
    DubaiPulseResponseError,
    DubaiPulseValidationError,
)
from mcp_dubai.data.rta import constants

_SOURCE = DUBAI_PULSE_API_BASE
_UPSTREAM = "dubai_pulse"
_VERIFY_AT = DUBAI_DATA_PORTAL_BASE


def _availability_check() -> dict[str, object] | None:
    avail = get_dubai_pulse_auth().availability()
    if avail.get("status") != "ready":
        return ToolResponse[dict[str, object]].fail(error=avail).model_dump()
    return None


async def _query(
    client: DubaiPulseClient,
    *,
    limit: int,
    filters: dict[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Query data.dubai and require the list-shaped payload RTA tools expose."""
    try:
        result = await client.query(limit=limit, filters=filters)
        records = result.get("data")
        if not isinstance(records, list):
            raise DubaiPulseResponseError("data.dubai response field 'data' must be a list")
        if not all(isinstance(record, dict) for record in records):
            raise DubaiPulseResponseError("data.dubai response records must be objects")
        if len(records) > limit:
            raise DubaiPulseResponseError(
                f"data.dubai returned {len(records)} records for requested limit {limit}"
            )
    except DubaiPulseValidationError as exc:
        return (
            None,
            ToolResponse[dict[str, Any]]
            .fail(error=str(exc), source=_SOURCE, retrieved_at=now_iso())
            .model_dump(),
        )
    except (
        DubaiPulseAuthError,
        DubaiPulseResponseError,
        HttpClientError,
        httpx.HTTPError,
        RuntimeError,
        ValueError,
    ) as exc:
        mark_failure(_UPSTREAM, str(exc))
        status = "parse_error" if isinstance(exc, (DubaiPulseResponseError, ValueError)) else None
        return None, upstream_error_response(
            exc,
            status=status,
            verify_at=_VERIFY_AT,
            source=_SOURCE,
        )
    mark_success(_UPSTREAM)
    return result, None


async def rta_search_metro_stations(
    line: str | None = None,
    limit: int = 100,
) -> dict[str, object]:
    """
    Search Dubai Metro stations.

    Covers operating lines (Red, Green, Route 2020). The Blue Line (under
    construction, opening 2029-09-09) and the Gold Line (approved 2026,
    opening 2032-09-09) are not in the dataset; the response carries
    context notes for them.

    Args:
        line: Optional line filter (e.g., "Red", "Green", "Route 2020").
        limit: Max records.
    """
    if limit < 1 or limit > 500:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"limit must be 1 to 500, got {limit}")
            .model_dump()
        )

    fail = _availability_check()
    if fail is not None:
        return fail

    filters: dict[str, Any] = {}
    if line:
        filters["line"] = line

    client = DubaiPulseClient(
        org=constants.RTA_ORG,
        dataset=constants.DATASETS["metro_stations"],
    )
    result, upstream_error = await _query(client, limit=limit, filters=filters or None)
    if upstream_error is not None:
        return upstream_error
    result = cast(dict[str, Any], result)
    records = cast(list[dict[str, Any]], result["data"])
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(records),
                "stations": records,
                "upcoming_line_notes": constants.METRO_LINE_NOTES,
                "upcoming_line_sources": constants.METRO_LINE_SOURCES,
            },
            source=_SOURCE,
            retrieved_at=now_iso(),
        )
        .model_dump()
    )


async def rta_search_bus_routes(
    route_number: str | None = None,
    origin: str | None = None,
    limit: int = 100,
) -> dict[str, object]:
    """
    Search Dubai bus routes.

    Args:
        route_number: Optional bus route number (e.g., "27").
        origin: Optional origin substring filter.
        limit: Max records.
    """
    if limit < 1 or limit > 500:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"limit must be 1 to 500, got {limit}")
            .model_dump()
        )

    fail = _availability_check()
    if fail is not None:
        return fail

    filters: dict[str, Any] = {}
    if route_number:
        filters["route_number"] = route_number
    if origin:
        filters["origin"] = origin

    client = DubaiPulseClient(
        org=constants.RTA_ORG,
        dataset=constants.DATASETS["bus_routes"],
    )
    result, upstream_error = await _query(client, limit=limit, filters=filters or None)
    if upstream_error is not None:
        return upstream_error
    result = cast(dict[str, Any], result)
    records = cast(list[dict[str, Any]], result["data"])
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(records),
                "routes": records,
            },
            source=_SOURCE,
            retrieved_at=now_iso(),
        )
        .model_dump()
    )


async def rta_salik_tariff() -> dict[str, object]:
    """
    Return Salik toll tariff reference data.

    From 2026-06-01 a 5% VAT applies to Salik tolls and tag activation
    fees (standard AED 4 crossing becomes AED 4.20, peak AED 6 becomes
    AED 6.30); the response carries a `vat` block with the VAT-inclusive
    amounts because dataset rows may still show pre-VAT base amounts.

    The dataset contains month-by-month tariffs. This tool does not
    look up individual accounts.
    """
    fail = _availability_check()
    if fail is not None:
        return fail

    client = DubaiPulseClient(
        org=constants.RTA_ORG,
        dataset=constants.DATASETS["salik_tariff"],
    )
    result, upstream_error = await _query(client, limit=100)
    if upstream_error is not None:
        return upstream_error
    result = cast(dict[str, Any], result)
    records = cast(list[dict[str, Any]], result["data"])
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(records),
                "tariff": records,
                "vat": constants.SALIK_VAT_NOTE,
                "warning": (
                    "Check the reporting year and month before using a tariff. "
                    "For personal balances, trips and violations use Smart Salik."
                ),
            },
            source=_SOURCE,
            retrieved_at=now_iso(),
        )
        .model_dump()
    )


async def rta_gtfs_static_url() -> dict[str, object]:
    """
    Return download details for the RTA GTFS static feed.

    The anonymous Dubai Pulse archive failed the latest download check.
    This tool returns the recorded URL and its last verified build details.
    The catalogue did not list a query endpoint for GTFS.

    RTA uses GTFS-RT for Google Maps. An anonymous feed URL is unverified.
    """
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "download_url": RTA_GTFS_DOWNLOAD_URL,
                "catalogue_url": "https://data.dubai/o/c/datasets/464468",
                "timetable_url": "https://www.rta.ae/wps/portal/rta/ae/public-transport/timetable",
                "download_auth_required": False,
                "availability_note": (
                    "The anonymous download redirected to the www host and returned "
                    "HTTP 500 on 2026-12-12, 2026-12-21 and 2026-12-29. It worked on 2026-11-26. "
                    "This helper returns the recorded URL without probing availability."
                ),
                "archive_format": "7z",
                "archive_size_mb_approx": 10.4,
                "extraction_hint": (
                    "Check for a successful HTTP response and a valid 7z archive "
                    "before extracting with py7zr (Python) or bsdtar. The server "
                    "has labelled valid archives as text/html."
                ),
                "feed_version_note": (
                    f"Archive contains {constants.GTFS_FEED_VERSION} (feed "
                    f"built 2025-08-23) as of "
                    f"{constants.GTFS_FEED_VERSION_CHECKED}."
                ),
                "staleness_note": (
                    "The feed build predates 2026 bus network changes. "
                    "Re-download and check feed_info.txt for a fresher build "
                    "before relying on schedule data."
                ),
                "dubai_pulse_dataset": constants.DATASETS["gtfs_static"],
                "query_api_auth_required": None,
                "query_api_note": "No GTFS query endpoint listed in data.dubai on 2026-12-29.",
                "gtfs_realtime_available": None,
                "gtfs_realtime_note": (
                    "RTA supplies real-time bus updates to Google Maps using GTFS-RT. "
                    "No public feed URL was verified for direct use on 2026-12-29."
                ),
                "gtfs_realtime_source_url": (
                    "https://www.rta.ae/wps/portal/rta/ae/home/news-and-media/all-news/"
                    "NewsDetails/running-real-time-updates-of-bus-timetables-on-google-maps"
                ),
                "dead_sources": [
                    {
                        "url": constants.GTFS_TRANSITLAND_MIRROR_DEAD,
                        "status": (
                            "dead: returns HTTP 401 (Transitland requires an "
                            "API token) and its archived data is from 2021"
                        ),
                    }
                ],
                "tip": (
                    "If the download fails, use data_dubai_search(query='gtfs') "
                    "to check the current RTA catalogue entry. That tool returns "
                    "metadata only."
                ),
            },
            source="curated (www.dubaipulse.gov.ae file store)",
            retrieved_at=constants.GTFS_FEED_VERSION_CHECKED,
        )
        .model_dump()
    )
