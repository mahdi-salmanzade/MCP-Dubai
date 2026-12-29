"""Checks against Parkin's first-hour tariff tables and the RTA transfer rules."""

from datetime import datetime
from unittest.mock import patch

import pytest

from mcp_dubai.biz.parkin import tools


@pytest.mark.asyncio
async def test_rates_cover_each_confirmed_code_once_and_distinguish_special_sites() -> None:
    data = (await tools.parking_zones())["data"]
    assert isinstance(data, dict)
    zones = data["zones"]
    groups = zones["first_hour_aed_incl_vat"]
    rates = {code: (row["off_peak"], row["peak"]) for row in groups for code in row["codes"]}
    assert sorted(rates) == sorted(zones["confirmed"])
    assert len(rates) == sum(len(row["codes"]) for row in groups)
    assert rates["B"] == (3.15, 4.2)
    assert rates["CP"] == (2.1, 6.3)
    assert rates["I"] == (10.5, 10.5)
    assert "every day" in zones["special_schedules"]["GP"]
    assert "26.25" in zones["special_schedules"]["X"]
    assert "123A 2" in data["mparking"]["example"]


@pytest.mark.asyncio
async def test_nol_transfer_limits() -> None:
    data = (await tools.nol_card_guide("Silver"))["data"]
    assert isinstance(data, dict)
    fares = data["rta_fares"]
    assert fares["max_journey_minutes"] == 180
    assert fares["max_transfers"] == 3
    assert fares["transfer_window_minutes"] == 30


@pytest.mark.asyncio
async def test_holiday_notice_expires_at_end_of_service() -> None:
    with patch.object(tools, "datetime", wraps=datetime) as clock:
        clock.now.return_value = datetime.fromisoformat("2027-01-02T00:59:00+04:00")
        before = (await tools.nol_card_guide())["data"]
        assert isinstance(before, dict)
        assert before["service_notices"][0]["event"] == "New Year 2027"
        clock.now.return_value = datetime.fromisoformat("2027-01-02T01:00:00+04:00")
        after = (await tools.nol_card_guide())["data"]
        assert isinstance(after, dict)
        assert after["service_notices"] == []
