"""
Tests for the al_adhan feature.

Real Al-Adhan response shapes captured from
https://api.aladhan.com/v1/timingsByCity/12-04-2026?city=Dubai&country=United+Arab+Emirates&method=8
"""

from __future__ import annotations

from datetime import date

import pytest
import respx
from httpx import Response

from mcp_dubai.data.al_adhan import client, constants, tools

# ----------------------------------------------------------------------------
# Fixture builders
# ----------------------------------------------------------------------------


def _timings_payload() -> dict[str, object]:
    """A representative /timingsByCity payload (UAE, method 8)."""
    return {
        "code": 200,
        "status": "OK",
        "data": {
            "timings": {
                "Fajr": "05:12",
                "Sunrise": "06:34",
                "Dhuhr": "12:23",
                "Asr": "15:44",
                "Sunset": "18:12",
                "Maghrib": "18:12",
                "Isha": "19:32",
                "Imsak": "05:02",
                "Midnight": "00:23",
                "Firstthird": "21:30",
                "Lastthird": "03:00",
            },
            "date": {
                "readable": "12 Apr 2026",
                "timestamp": "1776146400",
                "hijri": {
                    "date": "23-10-1447",
                    "day": "23",
                    "month": {"number": 10, "en": "Shawwāl", "ar": "شَوَّال"},
                    "year": "1447",
                    "designation": {"abbreviated": "AH", "expanded": "Anno Hegirae"},
                    "weekday": {"en": "Al Ahad", "ar": "الأحد"},
                    "holidays": [],
                },
                "gregorian": {
                    "date": "12-04-2026",
                    "day": "12",
                    "month": {"number": 4, "en": "April"},
                    "year": "2026",
                    "designation": {"abbreviated": "AD", "expanded": "Anno Domini"},
                    "weekday": {"en": "Sunday"},
                },
            },
            "meta": {
                "latitude": 25.2048,
                "longitude": 55.2708,
                "timezone": "Asia/Dubai",
                "method": {"id": 8, "name": "Gulf Region"},
                "school": "STANDARD",
            },
        },
    }


def _qibla_payload(lat: float, lon: float, direction: float) -> dict[str, object]:
    return {
        "code": 200,
        "status": "OK",
        "data": {"latitude": lat, "longitude": lon, "direction": direction},
    }


def _date_conversion_payload() -> dict[str, object]:
    return {
        "code": 200,
        "status": "OK",
        "data": {
            "hijri": {
                "date": "23-10-1447",
                "day": "23",
                "month": {"number": 10, "en": "Shawwāl", "ar": "شَوَّال"},
                "year": "1447",
                "designation": {"abbreviated": "AH", "expanded": "Anno Hegirae"},
            },
            "gregorian": {
                "date": "11-04-2026",
                "day": "11",
                "month": {"number": 4, "en": "April"},
                "year": "2026",
                "designation": {"abbreviated": "AD", "expanded": "Anno Domini"},
            },
        },
    }


# ----------------------------------------------------------------------------
# prayer_times_for
# ----------------------------------------------------------------------------


class TestPrayerTimesFor:
    @pytest.fixture(autouse=True)
    def freeze_dubai_date(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(client, "uae_today", lambda: date(2026, 4, 12))

    @pytest.mark.asyncio
    @respx.mock
    async def test_by_city_returns_timings(self) -> None:
        route = respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(200, json=_timings_payload())
        )

        result = await tools.prayer_times_for(city="Dubai", country="United Arab Emirates")

        assert route.called
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["timings"]["fajr"] == "05:12"
        assert data["timings"]["maghrib"] == "18:12"
        assert data["timings"]["isha"] == "19:32"
        assert data["date"]["hijri"]["year"] == "1447"
        assert data["date"]["gregorian"]["year"] == "2026"
        assert data["meta"]["timezone"] == "Asia/Dubai"
        assert data["meta"]["latitude"] == 25.2048
        assert result["source"] == "api.aladhan.com"

    @pytest.mark.asyncio
    @respx.mock
    async def test_omits_placeholder_city_coordinates(self) -> None:
        payload = _timings_payload()
        payload["data"]["meta"].update(latitude=8.8888888, longitude=7.7777777)
        respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(200, json=payload)
        )

        result = await tools.prayer_times_for(city="Dubai")

        meta = result["data"]["meta"]
        assert meta["timezone"] == "Asia/Dubai"
        assert "latitude" not in meta
        assert "longitude" not in meta

    @pytest.mark.asyncio
    @respx.mock
    async def test_by_city_sends_method_and_school_params(self) -> None:
        route = respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(200, json=_timings_payload())
        )

        await tools.prayer_times_for(
            city="Dubai", country="United Arab Emirates", method=16, school=1
        )

        params = route.calls.last.request.url.params
        assert params["city"] == "Dubai"
        assert params["country"] == "United Arab Emirates"
        assert params["method"] == "16"
        assert params["school"] == "1"

    @pytest.mark.asyncio
    @respx.mock
    async def test_by_coords_calls_timings_endpoint(self) -> None:
        route = respx.get(f"{constants.TIMINGS}/12-04-2026").mock(
            return_value=Response(200, json=_timings_payload())
        )

        result = await tools.prayer_times_for(latitude=25.2048, longitude=55.2708)

        assert route.called
        params = route.calls.last.request.url.params
        assert params["latitude"] == "25.2048"
        assert params["longitude"] == "55.2708"
        data = result["data"]
        assert isinstance(data, dict)
        assert data["timings"]["fajr"] == "05:12"

    @pytest.mark.asyncio
    @respx.mock
    @pytest.mark.parametrize("use_coords", [True, False])
    async def test_explicit_date_goes_in_path(
        self, use_coords: bool, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # A date query parameter is ignored by Al-Adhan and returns today's times.
        monkeypatch.setattr(client, "uae_today", lambda: date(2026, 12, 12))
        endpoint = constants.TIMINGS if use_coords else constants.TIMINGS_BY_CITY
        route = respx.get(f"{endpoint}/12-04-2026").mock(
            return_value=Response(200, json=_timings_payload())
        )

        if use_coords:
            result = await tools.prayer_times_for(
                latitude=25.2048, longitude=55.2708, date_str="2026-04-12"
            )
        else:
            result = await tools.prayer_times_for(city="Dubai", date_str="2026-04-12")

        assert result["success"] is True
        assert "date" not in route.calls.last.request.url.params

    @pytest.mark.asyncio
    @respx.mock
    async def test_rejects_response_for_another_date(self) -> None:
        respx.get(f"{constants.TIMINGS_BY_CITY}/13-04-2026").mock(
            return_value=Response(200, json=_timings_payload())
        )

        result = await tools.prayer_times_for(city="Dubai", date_str="2026-04-13")

        assert result["success"] is False
        assert "date" in str(result["error"])

    @pytest.mark.asyncio
    async def test_no_city_no_coords_returns_fail(self) -> None:
        result = await tools.prayer_times_for()
        assert result["success"] is False
        assert "city" in str(result["error"])

    @pytest.mark.asyncio
    async def test_partial_coords_returns_fail(self) -> None:
        result = await tools.prayer_times_for(latitude=25.2048)
        assert result["success"] is False
        assert "together" in str(result["error"])

    @pytest.mark.asyncio
    @respx.mock
    async def test_rate_limit_returns_structured_error(self) -> None:
        respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(429, text="Too Many Requests")
        )

        result = await tools.prayer_times_for(city="Dubai")

        assert result["success"] is False
        error = result["error"]
        assert isinstance(error, dict)
        assert error["status"] == "rate_limited"

    @pytest.mark.asyncio
    @respx.mock
    async def test_malformed_success_payload_returns_structured_error(self) -> None:
        respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(200, text="not json")
        )

        result = await tools.prayer_times_for(city="Dubai")

        assert result["success"] is False
        error = result["error"]
        assert isinstance(error, dict)
        assert error["status"] == "upstream_error"

    @pytest.mark.asyncio
    @respx.mock
    async def test_empty_success_payload_returns_structured_error(self) -> None:
        respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(return_value=Response(204))

        result = await tools.prayer_times_for(city="Dubai")

        assert result["success"] is False
        assert "Empty response" in str(result["error"])

    @pytest.mark.asyncio
    @respx.mock
    @pytest.mark.parametrize("payload", [{"code": 200}, ["unexpected"]])
    async def test_missing_data_envelope_returns_structured_error(self, payload: object) -> None:
        respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(200, json=payload)
        )

        result = await tools.prayer_times_for(city="Dubai")

        assert result["success"] is False
        assert "missing data" in str(result["error"])

    @pytest.mark.asyncio
    @respx.mock
    async def test_schema_invalid_data_returns_structured_error(self) -> None:
        respx.get(f"{constants.TIMINGS_BY_CITY}/12-04-2026").mock(
            return_value=Response(200, json={"code": 200, "data": {}})
        )

        result = await tools.prayer_times_for(city="Dubai")

        assert result["success"] is False
        assert "Invalid JSON shape" in str(result["error"])


# ----------------------------------------------------------------------------
# prayer_times_calendar
# ----------------------------------------------------------------------------


class TestPrayerTimesCalendar:
    @pytest.mark.asyncio
    @respx.mock
    async def test_returns_list_of_days(self) -> None:
        days = []
        for day in range(1, 31):
            entry = _timings_payload()["data"]
            entry["date"]["gregorian"]["date"] = f"{day:02d}-04-2026"
            days.append(entry)
        calendar_payload = {
            "code": 200,
            "status": "OK",
            "data": days,
        }
        route = respx.get(constants.CALENDAR_BY_CITY).mock(
            return_value=Response(200, json=calendar_payload)
        )

        result = await tools.prayer_times_calendar(city="Dubai", month=4, year=2026)

        assert route.called
        params = route.calls.last.request.url.params
        assert params["month"] == "4"
        assert params["year"] == "2026"
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] == 30
        assert data["days"][0]["timings"]["fajr"] == "05:12"

    @pytest.mark.asyncio
    @respx.mock
    async def test_truncated_month_fails(self) -> None:
        respx.get(constants.CALENDAR_BY_CITY).mock(
            return_value=Response(200, json={"data": [_timings_payload()["data"]]})
        )
        result = await tools.prayer_times_calendar(city="Dubai", month=4, year=2026)
        assert result["success"] is False
        assert "mismatched" in str(result["error"])

    @pytest.mark.asyncio
    async def test_invalid_month_returns_fail(self) -> None:
        result = await tools.prayer_times_calendar(city="Dubai", month=13, year=2026)
        assert result["success"] is False
        assert "month must be 1 to 12" in str(result["error"])

    @pytest.mark.asyncio
    async def test_invalid_year_returns_fail(self) -> None:
        result = await tools.prayer_times_calendar(city="Dubai", month=4, year=10000)
        assert result["success"] is False
        assert "year must" in str(result["error"])

    @pytest.mark.asyncio
    @respx.mock
    async def test_non_list_calendar_data_returns_structured_error(self) -> None:
        respx.get(constants.CALENDAR_BY_CITY).mock(
            return_value=Response(200, json={"code": 200, "data": {"day": "unexpected"}})
        )

        result = await tools.prayer_times_calendar(city="Dubai", month=4, year=2026)

        assert result["success"] is False
        assert "data is not a list" in str(result["error"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("method", -1),
        ("method", 6),
        ("method", 99),
        ("method", 500),
        ("school", -1),
        ("school", 2),
    ],
)
@pytest.mark.asyncio
@respx.mock
async def test_unsupported_method_or_school_is_rejected(field: str, value: int) -> None:
    route = respx.get(url__startswith=constants.ALADHAN_BASE)
    options = {field: value}

    results = [
        await tools.prayer_times_for(city="Dubai", **options),
        await tools.prayer_times_calendar(city="Dubai", month=1, year=2027, **options),
    ]

    for result in results:
        assert result["success"] is False
        assert f"{field} must be one of" in str(result["error"])
    assert not route.called


# ----------------------------------------------------------------------------
# qibla_direction
# ----------------------------------------------------------------------------


class TestQiblaDirection:
    @pytest.mark.asyncio
    @respx.mock
    async def test_returns_direction_for_dubai(self) -> None:
        # Mecca is roughly west-southwest from Dubai, around 258 degrees.
        route = respx.get(f"{constants.QIBLA}/25.2048/55.2708").mock(
            return_value=Response(200, json=_qibla_payload(25.2048, 55.2708, 258.42))
        )

        result = await tools.qibla_direction(latitude=25.2048, longitude=55.2708)

        assert route.called
        data = result["data"]
        assert isinstance(data, dict)
        assert data["direction"] == pytest.approx(258.42)
        assert data["latitude"] == pytest.approx(25.2048)
        assert 250 < data["direction"] < 270

    @pytest.mark.asyncio
    async def test_invalid_latitude_returns_fail(self) -> None:
        result = await tools.qibla_direction(latitude=91.0, longitude=55.0)
        assert result["success"] is False
        assert "latitude must" in str(result["error"])

    @pytest.mark.asyncio
    async def test_invalid_longitude_returns_fail(self) -> None:
        result = await tools.qibla_direction(latitude=25.0, longitude=181.0)
        assert result["success"] is False
        assert "longitude must" in str(result["error"])


# ----------------------------------------------------------------------------
# hijri_to_gregorian / gregorian_to_hijri
# ----------------------------------------------------------------------------


class TestDateConversion:
    @pytest.mark.asyncio
    @respx.mock
    async def test_wrong_calendar_date_rejected_in_both_directions(self) -> None:
        for path, func, args in [
            ("hToG/20-07-1448", tools.hijri_to_gregorian, (20, 7, 1448)),
            ("gToH/29-12-2026", tools.gregorian_to_hijri, (29, 12, 2026)),
        ]:
            route = respx.get(
                f"{constants.ALADHAN_BASE}/{path}", params={"calendarMethod": "UAQ"}
            ).mock(return_value=Response(200, json=_date_conversion_payload()))
            result = await func(*args)
            assert route.called and not result["success"]
            assert "source date" in str(result["error"])

    @pytest.mark.asyncio
    async def test_invalid_calendar_date_rejected(self) -> None:
        assert not (await tools.gregorian_to_hijri(29, 2, 2027))["success"]
        assert not (await tools.hijri_to_gregorian(1, 1, 0))["success"]

    @pytest.mark.asyncio
    @respx.mock
    async def test_hijri_to_gregorian(self) -> None:
        route = respx.get(f"{constants.ALADHAN_BASE}/hToG/23-10-1447").mock(
            return_value=Response(200, json=_date_conversion_payload())
        )

        result = await tools.hijri_to_gregorian(day=23, month=10, year=1447)

        assert route.called
        data = result["data"]
        assert isinstance(data, dict)
        assert data["gregorian"]["year"] == "2026"
        assert data["gregorian"]["date"] == "11-04-2026"
        assert data["hijri"]["year"] == "1447"

    @pytest.mark.asyncio
    @respx.mock
    async def test_gregorian_to_hijri(self) -> None:
        route = respx.get(f"{constants.ALADHAN_BASE}/gToH/11-04-2026").mock(
            return_value=Response(200, json=_date_conversion_payload())
        )

        result = await tools.gregorian_to_hijri(day=11, month=4, year=2026)

        assert route.called
        data = result["data"]
        assert isinstance(data, dict)
        assert data["hijri"]["year"] == "1447"
        assert data["hijri"]["date"] == "23-10-1447"

    @pytest.mark.asyncio
    async def test_hijri_invalid_day(self) -> None:
        result = await tools.hijri_to_gregorian(day=31, month=10, year=1447)
        assert result["success"] is False
        assert "day must be 1 to 30" in str(result["error"])

    @pytest.mark.asyncio
    async def test_gregorian_invalid_month(self) -> None:
        result = await tools.gregorian_to_hijri(day=12, month=13, year=2026)
        assert result["success"] is False
        assert "month must be 1 to 12" in str(result["error"])


# ----------------------------------------------------------------------------
# Discovery integration
# ----------------------------------------------------------------------------


class TestDiscoveryRegistration:
    """al_adhan should register all 5 tools with ToolDiscovery on import."""

    def test_all_tools_registered(self) -> None:
        # Re-import the server module to trigger registration. The
        # autouse `reset_singletons` fixture clears state between tests, so
        # we have to import here.
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.data.al_adhan import server as al_adhan_server

        importlib.reload(al_adhan_server)

        discovery = get_tool_discovery()
        names = {t.name for t in discovery.get_by_feature("al_adhan")}
        assert names == {
            "prayer_times_for",
            "prayer_times_calendar",
            "qibla_direction",
            "hijri_to_gregorian",
            "gregorian_to_hijri",
        }

    def test_recommend_surfaces_prayer_times(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.data.al_adhan import server as al_adhan_server

        importlib.reload(al_adhan_server)

        discovery = get_tool_discovery()
        results = discovery.recommend("when is fajr prayer in dubai marina", top_k=3)
        assert results, "expected at least one recommendation"
        assert results[0].name == "prayer_times_for"

    def test_recommend_surfaces_qibla(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.data.al_adhan import server as al_adhan_server

        importlib.reload(al_adhan_server)

        discovery = get_tool_discovery()
        results = discovery.recommend("compass direction to mecca", top_k=3)
        assert results
        assert results[0].name == "qibla_direction"
