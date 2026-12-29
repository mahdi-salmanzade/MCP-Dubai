"""Check the fees and documents exposed to applicants."""

from mcp_dubai.biz.halal.tools import halal_certification, moiat_requirements
from mcp_dubai.biz.ip_trademark.tools import ip_protection, trademark_registration


async def test_expedited_sme_estimate_uses_selected_fees_and_timeline() -> None:
    data = (await trademark_registration(is_sme=True, expedited=True))["data"]
    assert data["examination_service_target_working_days"] == 1
    assert data["opposition_period_days"] == 30
    assert data["expedited_examination_surcharge_aed"] == 750
    assert data["selected_fees_aed"] == {
        "examination": 1125,
        "publication": 375,
        "final_registration": 2500,
    }
    assert sum(data["selected_fees_aed"].values()) == data["estimated_total_aed"]["min"]
    assert "20 working days" not in str(data["process_steps"])
    assert data["search"]["free_basic_search"] is None


async def test_uae_patent_national_phase_and_gcc_cutoff() -> None:
    response = (await ip_protection("patent"))["data"]
    assert response["api_status"]["patent_search_api"] is None
    wipo = response["api_status"]["wipo_global_brand_database"]
    assert wipo["automated_queries_permitted"] is False
    details = response["details"]
    assert details["uae_patent"]["pct_national_phase_months_from_priority"] == 30
    bands = details["uae_patent"]["national_fees_aed"]["first_search_and_examination"]
    assert [b["claims_max"] for b in bands] == [10, 30, 50]
    assert [b["standard"] for b in bands] == [7000, 8000, 9000]
    assert details["gcc_patent"]["unitary_filing_stopped_on"] == "2021-01-06"
    assert not details["gcc_patent"]["new_unitary_gcc_applications_accepted"]


async def test_halal_guidance_distinguishes_mark_and_certification() -> None:
    data = (await halal_certification())["data"]
    assert data["halal_mark"]["optional"] is True
    assert "raw materials" in data["halal_mark"]["notes"]
    assert {s["code"] for s in data["additional_standards"]} == {
        "UAE.S GSO 713",
        "UAE.S GSO 21",
        "UAE.S GSO 9",
    }
    hcb = (await moiat_requirements())["data"]["hcb_registration"]
    assert hcb["total_aed"] == hcb["fee_per_domain_aed"] + hcb["certificate_fee_aed"]
    assert hcb["timeline_working_days"] == 10
    assert any("accreditation" in d for d in hcb["documents"])
