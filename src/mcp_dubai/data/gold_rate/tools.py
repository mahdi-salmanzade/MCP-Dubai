"""Gold rate tool functions (DJG retail gold rates from Dubai City of Gold)."""

from __future__ import annotations

import math
import re

import httpx
from lxml import etree, html

from mcp_dubai._shared.errors import now_iso, upstream_error_response
from mcp_dubai._shared.health import mark_failure as mark_upstream_failure
from mcp_dubai._shared.health import mark_success as mark_upstream_success
from mcp_dubai._shared.http_client import HttpClientError
from mcp_dubai._shared.schemas import ToolResponse
from mcp_dubai.data.gold_rate import constants
from mcp_dubai.data.gold_rate.client import GoldRateClient

_SOURCE = "dubaicityofgold.com"
_UPSTREAM = "gold_rate"
_VERIFY_AT = constants.PAGE_URL
_ATTRIBUTION = (
    "Dubai Jewellery Group suggested retail rates via Dubai City of Gold (dubaicityofgold.com)"
)
_DISCLAIMER = (
    "These are Dubai Jewellery Group suggested jewellery retail reference "
    "rates in AED per gram, not spot bullion prices. Shops typically add a "
    "making charge on top."
)
_UPDATE_SCHEDULE = "published around 09:00, 13:30 and 18:00 UAE time"


def _fail(error: str | dict[str, object]) -> dict[str, object]:
    return (
        ToolResponse[dict[str, object]]
        .fail(error=error, source=_SOURCE, retrieved_at=now_iso())
        .model_dump()
    )


def _ok(data: dict[str, object]) -> dict[str, object]:
    return (
        ToolResponse[dict[str, object]]
        .ok(data, source=_SOURCE, retrieved_at=now_iso())
        .model_dump()
    )


def _parse_price(value: str) -> float | None:
    """Reject malformed thousands separators and non-positive or non-finite prices."""
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", value.strip()):
        return None
    price = float(value.replace(",", ""))
    return price if math.isfinite(price) and price > 0 else None


def _parse_page(page: str) -> tuple[dict[str, float], str | None, str | None]:
    """Read the DJG rate card or the earlier list, keeping each layout's own timestamp."""
    rates: dict[str, float] = {}
    if "djg-ratecard" in page:
        try:
            cards = html.fromstring(page).find_class("djg-ratecard")
        except (etree.ParserError, ValueError):
            return {}, None, None
        for card in cards:
            if not any(
                re.search(r"\bAED\s*/\s*Gram\b", meta.text_content(), re.I)
                for meta in card.find_class("djg-ratecard__meta")
            ):
                continue
            # A change amount can precede the actual price. Only read data-rate
            # from the same row as the karat and ignore other numbers on the page.
            for row in card.iter("li"):
                labels = row.find_class("djg-ratecard__karat")
                value = row.find("strong[@data-rate]")
                if not labels or value is None:
                    continue
                karat = labels[0].text_content().strip().lower()
                if karat not in {"24k", "22k", "21k", "18k", "14k"}:
                    continue
                price = _parse_price(value.get("data-rate"))
                if price is not None:
                    rates[karat] = price
            hints = card.find_class("djg-ratecard__updated")
            hint = " ".join(hints[0].text_content().split()) if hints else None
            return rates, None, hint

    # Older pages include an explicit date in the dropdown.
    for karat, value in constants.KARAT_RATE_RE.findall(page):
        price = _parse_price(value)
        if price is not None:
            rates[f"{int(karat)}k"] = price
    date_match = constants.RATE_DATE_RE.search(page)
    hint_match = constants.UPDATED_HINT_RE.search(page)
    rate_date = date_match.group(1) if date_match else None
    hint = " ".join(hint_match.group(1).split()) if hint_match else None
    return rates, rate_date, hint


async def dubai_gold_rate() -> dict[str, object]:
    """
    Get today's Dubai retail gold rates in AED per gram by karat.

    Parses the Dubai Jewellery Group suggested retail rates (24K, 22K,
    21K, 18K, 14K) from the server-rendered Dubai City of Gold homepage.

    Returns:
        Dict with `rates_aed_per_gram` keyed by karat ("24k" ... "14k"),
        `rate_date` (YYYY-MM-DD when published), `updated_hint`, `update_schedule`,
        `attribution`, and `disclaimer`.
    """
    client = GoldRateClient()
    try:
        page = await client.fetch_page()
    except (HttpClientError, httpx.HTTPError) as exc:
        mark_upstream_failure(_UPSTREAM, str(exc))
        return upstream_error_response(exc, verify_at=_VERIFY_AT, source=_SOURCE)

    rates, rate_date, updated_hint = _parse_page(page)
    if len(rates) < constants.MIN_KARAT_RATES:
        mark_upstream_failure(_UPSTREAM, f"parse_error: only {len(rates)} karat rates found")
        return _fail(
            {
                "status": "parse_error",
                "reason": (
                    f"Only {len(rates)} karat rates found in the page HTML "
                    f"(expected at least {constants.MIN_KARAT_RATES}). The "
                    "dubaicityofgold.com markup may have changed."
                ),
                "verify_at": _VERIFY_AT,
            }
        )

    mark_upstream_success(_UPSTREAM)
    return _ok(
        {
            "rates_aed_per_gram": rates,
            "rate_date": rate_date,
            "updated_hint": updated_hint,
            "update_schedule": _UPDATE_SCHEDULE,
            "attribution": _ATTRIBUTION,
            "disclaimer": _DISCLAIMER,
        }
    )
