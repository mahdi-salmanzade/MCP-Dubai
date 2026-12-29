"""
Al-Adhan API client.

Thin wrapper over the shared HttpClient that knows the Al-Adhan endpoint
shapes and parses responses into Pydantic models. No business logic,
no MCP concerns. Easy to unit test against respx mocks.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.http_client import HttpClient, HttpClientError
from mcp_dubai.data.al_adhan import constants
from mcp_dubai.data.al_adhan.schemas import (
    CalendarDay,
    DateConversion,
    QiblaResponse,
    TimingsResponse,
)

_ModelT = TypeVar("_ModelT", bound=BaseModel)


def _response_data(response: httpx.Response, endpoint: str) -> Any:
    """Decode the required Al-Adhan response envelope."""
    if response.status_code == 204 or not response.content:
        raise HttpClientError(f"Empty response from {endpoint}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise HttpClientError(f"Non-JSON body from {endpoint}") from exc
    if not isinstance(payload, dict) or "data" not in payload:
        raise HttpClientError(f"Invalid JSON shape from {endpoint}: missing data")
    return payload["data"]


def _validate(model: type[_ModelT], data: Any, endpoint: str) -> _ModelT:
    """Convert Pydantic validation failures into the shared upstream error type."""
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise HttpClientError(f"Invalid JSON shape from {endpoint}") from exc


class AlAdhanClient:
    """
    Async client for the Al-Adhan API.

    Args:
        method: Calculation method ID. Defaults to 8 (Gulf Region). 16 is
            "Dubai (experimental)". Local announcements may differ.
        school: Asr school. 0 = Shafi (default for UAE), 1 = Hanafi.
    """

    def __init__(
        self,
        method: int = constants.DEFAULT_METHOD,
        school: int = constants.DEFAULT_SCHOOL,
    ) -> None:
        self.method = method
        self.school = school

    async def _get_timings(
        self,
        endpoint: str,
        location: dict[str, str | float],
        on_date: date | None,
    ) -> TimingsResponse:
        # Al-Adhan ignores a date in the query string and returns today's times.
        day = (on_date or uae_today()).strftime("%d-%m-%Y")
        url = f"{endpoint}/{day}"
        params = {**location, "method": self.method, "school": self.school}
        async with HttpClient() as client:
            response = await client.get(url, params=params)
        result = _validate(TimingsResponse, _response_data(response, url), url)
        if result.date.gregorian.date != day:
            raise HttpClientError(f"Al-Adhan returned prayer times for a different date than {day}")
        return result

    async def get_timings_by_city(
        self,
        city: str,
        country: str,
        on_date: date | None = None,
    ) -> TimingsResponse:
        """Prayer times for a city on a specific date."""
        result = await self._get_timings(
            constants.TIMINGS_BY_CITY, {"city": city, "country": country}, on_date
        )
        # The city endpoint supplied this same placeholder for Dubai, Abu Dhabi
        # and Sharjah on 2026-12-12. Do not present it as the city's location.
        if (result.meta.get("latitude"), result.meta.get("longitude")) == (8.8888888, 7.7777777):
            del result.meta["latitude"], result.meta["longitude"]
        return result

    async def get_timings_by_coords(
        self,
        latitude: float,
        longitude: float,
        on_date: date | None = None,
    ) -> TimingsResponse:
        """Prayer times for a lat/lon on a specific date."""
        return await self._get_timings(
            constants.TIMINGS, {"latitude": latitude, "longitude": longitude}, on_date
        )

    async def get_calendar_by_city(
        self,
        city: str,
        country: str,
        month: int,
        year: int,
    ) -> list[CalendarDay]:
        """Prayer times calendar for a full month in a given city."""
        params: dict[str, str | int] = {
            "city": city,
            "country": country,
            "method": self.method,
            "school": self.school,
            "month": month,
            "year": year,
        }
        async with HttpClient() as client:
            response = await client.get(constants.CALENDAR_BY_CITY, params=params)
        data = _response_data(response, constants.CALENDAR_BY_CITY)
        if not isinstance(data, list):
            raise HttpClientError(
                f"Invalid JSON shape from {constants.CALENDAR_BY_CITY}: data is not a list"
            )
        days = [_validate(CalendarDay, day, constants.CALENDAR_BY_CITY) for day in data]
        expected = [
            f"{day:02d}-{month:02d}-{year:04d}" for day in range(1, monthrange(year, month)[1] + 1)
        ]
        if [d.date.gregorian.date for d in days] != expected:
            raise HttpClientError(
                f"Incomplete or mismatched Al-Adhan calendar for {year}-{month:02d}"
            )
        return days

    async def get_qibla(self, latitude: float, longitude: float) -> QiblaResponse:
        """Compass bearing from a lat/lon to Mecca."""
        url = f"{constants.QIBLA}/{latitude}/{longitude}"
        async with HttpClient() as client:
            response = await client.get(url)
        return _validate(QiblaResponse, _response_data(response, url), url)

    async def _convert(self, endpoint: str, requested: str, *, from_hijri: bool) -> DateConversion:
        url = f"{endpoint}/{requested}"
        async with HttpClient() as client:
            response = await client.get(url, params={"calendarMethod": "UAQ"})
        result = _validate(DateConversion, _response_data(response, url), url)
        source = result.hijri if from_hijri else result.gregorian
        if source.date != requested:
            raise HttpClientError(f"Al-Adhan returned a different source date than {requested}")
        return result

    async def hijri_to_gregorian(self, hijri_ddmmyyyy: str) -> DateConversion:
        """Convert a Hijri date using the Umm al-Qura calendar."""
        return await self._convert(constants.HIJRI_TO_GREGORIAN, hijri_ddmmyyyy, from_hijri=True)

    async def gregorian_to_hijri(self, gregorian_ddmmyyyy: str) -> DateConversion:
        """Convert a Gregorian date using the Umm al-Qura calendar."""
        return await self._convert(
            constants.GREGORIAN_TO_HIJRI, gregorian_ddmmyyyy, from_hijri=False
        )
