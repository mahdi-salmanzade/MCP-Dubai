"""Tests for the KHDA school search feature (no network)."""

from __future__ import annotations

import pytest

from mcp_dubai.data.khda import tools
from mcp_dubai.data.khda.snapshot import SCHOOLS, SNAPSHOT_DATE, TARGETED_CORRECTION_DATE


def _data(result: dict[str, object]) -> dict[str, object]:
    data = result["data"]
    assert isinstance(data, dict)
    return data


class TestKhdaSearchSchool:
    @pytest.mark.asyncio
    async def test_no_filters_returns_all_within_limit(self) -> None:
        result = await tools.khda_search_school()
        assert result["success"] is True
        data = _data(result)
        assert data["count"] == len(SCHOOLS)
        schools = data["schools"]
        assert isinstance(schools, list)
        assert len(schools) == len(SCHOOLS)
        assert result["source"] == "KHDA curated snapshot"
        assert result["retrieved_at"] == SNAPSHOT_DATE
        assert data["full_snapshot_date"] == SNAPSHOT_DATE
        assert data["targeted_correction_date"] == TARGETED_CORRECTION_DATE

    @pytest.mark.asyncio
    async def test_filter_by_name(self) -> None:
        result = await tools.khda_search_school(name="Wellington")
        schools = _data(result)["schools"]
        assert isinstance(schools, list)
        assert any("Wellington" in s["name"] for s in schools)

    @pytest.mark.asyncio
    async def test_filter_by_area(self) -> None:
        result = await tools.khda_search_school(area="Al Safa")
        schools = _data(result)["schools"]
        assert isinstance(schools, list)
        for school in schools:
            assert "al safa" in school["area"].lower()

    @pytest.mark.asyncio
    async def test_filter_by_curriculum(self) -> None:
        result = await tools.khda_search_school(curriculum="British")
        schools = _data(result)["schools"]
        assert isinstance(schools, list)
        assert len(schools) > 0
        for school in schools:
            assert "british" in school["curriculum"].lower()

    @pytest.mark.asyncio
    async def test_filter_by_rating_outstanding(self) -> None:
        result = await tools.khda_search_school(rating="Outstanding")
        schools = _data(result)["schools"]
        assert isinstance(schools, list)
        for school in schools:
            assert school["rating"] == "Outstanding"

    @pytest.mark.asyncio
    async def test_invalid_rating_returns_fail(self) -> None:
        result = await tools.khda_search_school(rating="Excellent")
        assert result["success"] is False
        assert "rating" in str(result["error"])

    @pytest.mark.asyncio
    async def test_filter_by_max_fee(self) -> None:
        result = await tools.khda_search_school(max_fee_aed=15000)
        schools = _data(result)["schools"]
        assert isinstance(schools, list)
        for school in schools:
            assert school["fees_min_aed"] <= 15000

    @pytest.mark.asyncio
    async def test_combined_filters(self) -> None:
        result = await tools.khda_search_school(curriculum="Indian", rating="Outstanding")
        schools = _data(result)["schools"]
        assert isinstance(schools, list)
        assert len(schools) > 0
        for school in schools:
            assert "indian" in school["curriculum"].lower()
            assert school["rating"] == "Outstanding"

    @pytest.mark.asyncio
    async def test_invalid_limit_returns_fail(self) -> None:
        result = await tools.khda_search_school(limit=500)
        assert result["success"] is False
        assert "limit" in str(result["error"])

    @pytest.mark.asyncio
    async def test_no_match_returns_empty(self) -> None:
        result = await tools.khda_search_school(name="ZZZ_NoSuchSchool")
        data = _data(result)
        assert data["count"] == 0
        assert data["schools"] == []

    @pytest.mark.asyncio
    async def test_grade_fees_and_inspection_years(self) -> None:
        for school in SCHOOLS:
            assert "School-Details?CenterID=" in school["source_url"]
            assert school["verified_as_of"] == SNAPSHOT_DATE
            assert school["rating_year"] == "2023-2024"
            assert 0 < school["fees_min_aed"] <= school["fees_max_aed"]
        # KHDA's summary card has a lower figure than the cheapest listed grade.
        low = await tools.khda_search_school(name="Jumeirah College", max_fee_aed=78945)
        assert _data(low)["count"] == 0
        match = await tools.khda_search_school(name="Jumeirah College", max_fee_aed=78946)
        assert _data(match)["count"] == 1

    def test_snapshot_contains_only_dubai_schools(self) -> None:
        names = {school["name"] for school in SCHOOLS}
        assert "Sharjah English School" not in names
        assert all(school["area"] != "Sharjah" for school in SCHOOLS)

    def test_delhi_private_school_uses_current_khda_area(self) -> None:
        school = next(
            school for school in SCHOOLS if school["name"] == "Delhi Private School Dubai"
        )
        assert school["area"] == "Jabal Ali First"

    @pytest.mark.parametrize("query", ["Jebel Ali", "Al Sufouh", "Nad Al Sheba"])
    async def test_alternate_area_spellings(self, query: str) -> None:
        assert _data(await tools.khda_search_school(area=query))["schools"]

    def test_living_cost_sample_matches_the_same_school_records(self) -> None:
        from mcp_dubai.biz._data.loader import load_data_file

        guide = load_data_file("cost_of_living.json")["schooling"]
        sample = [school for school in SCHOOLS if "British" in school["curriculum"]]
        sources = {url.lower() for url in guide["source_urls"] if "CenterID=" in url}
        assert {school["source_url"].lower() for school in sample} == sources
        assert guide["british_curriculum_annual_aed"]["overall_range"] == [
            min(s["fees_min_aed"] for s in sample),
            max(s["fees_max_aed"] for s in sample),
        ]


class TestKhdaListCurricula:
    @pytest.mark.asyncio
    async def test_returns_unique_curricula(self) -> None:
        result = await tools.khda_list_curricula()
        data = _data(result)
        curricula = data["curricula"]
        assert isinstance(curricula, list)
        assert curricula == sorted(set(curricula))
        assert data["full_snapshot_date"] == SNAPSHOT_DATE
        assert data["targeted_correction_date"] == TARGETED_CORRECTION_DATE


class TestKhdaListAreas:
    @pytest.mark.asyncio
    async def test_returns_unique_areas(self) -> None:
        result = await tools.khda_list_areas()
        areas = _data(result)["areas"]
        assert isinstance(areas, list)
        assert areas == sorted(set(areas))
        data = _data(result)
        assert data["full_snapshot_date"] == SNAPSHOT_DATE
        assert data["targeted_correction_date"] == TARGETED_CORRECTION_DATE
        assert SNAPSHOT_DATE in str(data["note"])


class TestDiscovery:
    def test_tools_registered(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.data.khda import server as khda_server

        importlib.reload(khda_server)
        names = {t.name for t in get_tool_discovery().get_by_feature("khda")}
        assert names == {"khda_search_school", "khda_list_curricula", "khda_list_areas"}

    def test_recommend_for_school_query(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.data.khda import server as khda_server

        importlib.reload(khda_server)
        results = get_tool_discovery().recommend(
            "find outstanding rated british school in dubai for my child", top_k=3
        )
        assert results
        assert results[0].name == "khda_search_school"
