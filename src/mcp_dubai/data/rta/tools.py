"""RTA tool functions with credential-missing pattern."""

from __future__ import annotations

from typing import Any, cast

import httpx

from mcp_dubai._shared.auth import DubaiPulseAuthError, get_dubai_pulse_auth
from mcp_dubai._shared.constants import (
    DUBAI_DATA_PORTAL_BASE,
    DUBAI_PULSE_API_BASE,
    RTA_GTFS_CHECKED,
    RTA_GTFS_DATASET_PAGE,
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
    """Return the public dataset page and details from the last archive check."""
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "dataset_page": RTA_GTFS_DATASET_PAGE,
                "download_url": None,
                "catalogue_url": "https://data.dubai/o/c/datasets/464468",
                "timetable_url": "https://www.rta.ae/wps/portal/rta/ae/public-transport/timetable",
                "download_auth_required": False,
                "availability_note": (
                    f"Verified anonymous access on {RTA_GTFS_CHECKED}. "
                    "Data Dubai issued a link valid for 10 minutes. "
                    "This offline helper leaves download_url null."
                ),
                "archive_format": "7z",
                "archive_size_mb_approx": 12.2,
                "extraction_hint": (
                    "Open the 7z archive with 7-Zip or py7zr, then open the ZIP inside "
                    "to read the GTFS text files. If your client saved the raw gzip "
                    "response, decompress it once before opening the 7z archive."
                ),
                "feed_version_note": (
                    "The checked archive contained Full_GTFS_20-Nov-2026.zip. "
                    "Its feed_info.txt omitted feed_version."
                ),
                "calendar_start_date": "2026-11-20",
                "calendar_end_date": "2027-12-31",
                "staleness_note": (
                    "The dates cover the full range in calendar.txt. "
                    "Check each service's dates and exceptions in the latest download."
                ),
                "dubai_pulse_dataset": constants.DATASETS["gtfs_static"],
                "query_api_auth_required": None,
                "query_api_note": (
                    f"No GTFS query endpoint listed on Data Dubai on {RTA_GTFS_CHECKED}."
                ),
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
                        "url": constants.GTFS_DUBAI_PULSE_DEAD,
                        "status": (
                            "The legacy Dubai Pulse archive redirected to www and "
                            "returned HTTP 500 on 2027-01-02."
                        ),
                    },
                    {
                        "url": constants.GTFS_TRANSITLAND_MIRROR_DEAD,
                        "status": (
                            "Transitland requires an API token (HTTP 401). "
                            "The archived data dates from 2021."
                        ),
                    },
                ],
                "tip": (
                    "Open dataset_page and select Download. "
                    "If the link expires, select Download again."
                ),
            },
            source=RTA_GTFS_DATASET_PAGE,
            retrieved_at=RTA_GTFS_CHECKED,
        )
        .model_dump()
    )
