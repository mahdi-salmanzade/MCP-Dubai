"""Read-only Dubai company setup research using MCP-Dubai's Python tools."""

from __future__ import annotations

import unicodedata
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from mcp_dubai.agents.arabic_writer.tools import business_letter_template
from mcp_dubai.biz.free_zones.tools import compare_free_zones, free_zone_details
from mcp_dubai.biz.setup_advisor.tools import VALID_INDUSTRIES, setup_advisor


class Brief(BaseModel):
    """Inputs a person has confirmed for one comparison."""

    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)

    activity: str = Field(min_length=1, max_length=140)
    industry: str = Field(json_schema_extra={"enum": [*sorted(VALID_INDUSTRIES)]})
    budget_aed: int = Field(ge=1, le=1_000_000_000)
    budget_scope: Literal["licence", "first_year"]
    visa_count: int = Field(ge=0, le=100)
    needs_local_trade: bool
    needs_physical_office: bool

    @field_validator("industry")
    @classmethod
    def _known_industry(cls, value: str) -> str:
        if value not in VALID_INDUSTRIES:
            raise ValueError("Choose an industry supported by MCP-Dubai.")
        return value

    @field_validator("activity")
    @classmethod
    def _plain_text(cls, value: str) -> str:
        if not any(char.isalnum() for char in value) or any(
            unicodedata.category(char) in {"Cc", "Zl", "Zp", "Cf", "Cs"} for char in value
        ):
            raise ValueError("Describe the business activity on a single line.")
        return value


Record = dict[str, Any]
Trace = list[dict[str, str]]
_ROUTES = {
    "free_zone": "Free zone",
    "mainland_or_eligible_free_zone": "Mainland or eligible free zone",
    "offshore": "Offshore review",
}
# The MCP tools use different vocabularies for the setup and comparison steps.
_SECTORS = {"saas": "tech", "import_export": "trading", "fb": "food"}
_REGULATED = {"fintech", "crypto", "blockchain", "healthcare", "education", "real_estate", "fb"}


def _data(result: Record) -> Record:
    """A tool error must never be mistaken for a successful search with no matches."""
    data = result.get("data")
    if result.get("success") is not True or not isinstance(data, dict):
        raise RuntimeError("MCP-Dubai could not complete the setup check.")
    return data


def _visas(count: int) -> str:
    return f"{count} visa" if count == 1 else f"{count} visas"


async def _compare(
    brief: Brief, trace: Trace, *, budget: int | None, visas: int, office: bool
) -> list[Record]:
    sector = _SECTORS.get(brief.industry, brief.industry)
    response = await compare_free_zones(
        activity=brief.activity,
        sector=sector,
        visa_count=visas,
        needs_physical_office=office,
        budget_aed=budget,
        limit=50,
    )
    rows: list[Record] = _data(response)["free_zones"]
    cap = f"AED {budget:,} package screen" if budget is not None else "no price filter"
    filters = f"{sector}, {_visas(visas)}, {cap}"
    if office:
        filters += ", workspace required"
    trace.append({"tool": "compare_free_zones", "detail": f"{len(rows)} records for {filters}."})
    return rows


def _known_quota(row: Record) -> bool:
    # Older editions used 999. Current records use null for an unconfirmed quota.
    return type(row["visa_quota_max"]) is int and 0 <= row["visa_quota_max"] < 999


def _subtotal(row: Record) -> int | None:
    # An older licence snapshot cannot stand in for a current package price.
    amount = row.get("known_first_year_subtotal_aed")
    if row.get("price_requires_quote") or type(amount) is not int or amount <= 0:
        return None
    return amount


async def _diagnose(brief: Brief, trace: Trace) -> tuple[str, list[Record]]:
    """Relax one constraint at a time for diagnosis only. Never change the shortlist."""
    rows = await _compare(
        brief, trace, budget=None, visas=brief.visa_count, office=brief.needs_physical_office
    )
    if rows:
        known = [price for r in rows if _known_quota(r) and (price := _subtotal(r)) is not None]
        reason = []
        if known and min(known) > brief.budget_aed:
            reason.append(
                f"The lowest published subtotal with capacity for {_visas(brief.visa_count)} "
                f"is AED {min(known):,}, above your budget."
            )
            if brief.budget_scope == "licence":
                reason.append("Packages can include costs beyond the licence. Ask for a breakdown.")
        if brief.visa_count and not any(_known_quota(r) for r in rows):
            reason.append(
                f"Even without the budget limit, these records cannot confirm capacity for "
                f"{_visas(brief.visa_count)}."
            )
        if any(_subtotal(r) is None for r in rows):
            reason.append("Records without a published package subtotal require a quote.")
        if any(not _known_quota(r) for r in rows):
            reason.append(
                "Some visa limits depend on the package or office. The shortlist excludes "
                "unconfirmed limits. Request written confirmation."
            )
        return " ".join(reason), rows
    if brief.visa_count:
        rows = await _compare(
            brief, trace, budget=None, visas=0, office=brief.needs_physical_office
        )
        if rows:
            return (
                f"Even without the budget limit, no record confirms {_visas(brief.visa_count)}. "
                "Ask about a larger workspace or a custom allocation.",
                rows,
            )
    if brief.needs_physical_office:
        rows = await _compare(brief, trace, budget=None, visas=0, office=False)
        if rows:
            return (
                "These sector records lack a physical workspace option. Ask about premises.",
                rows,
            )
    return (
        "The dataset has no free zone tagged for this sector. Ask the licensing authority "
        "to confirm the activity code and available routes.",
        [],
    )


def _match(row: Record, zone: Record, visas: int) -> Record:
    licence = zone["license"]
    office = zone["office"]
    notes = []
    if row.get("package"):
        notes.append(f"Selected package — {row['package']}.")
    if zone["id"] == "difc_innovation":
        fees = licence["first_year_usd"]
        notes.append(
            f"Includes USD {fees['licence']:,} for the licence, USD {fees['registration']:,} "
            f"registration and 12 months at USD {fees['flexi_desk_monthly_before_vat']:,} "
            "per month for one desk, before VAT. Confirm subsidy and renewal terms."
        )
    elif zone["id"] == "meydan":
        notes.append(f"The AED {licence['initial_aed']:,} base licence includes a flexi desk.")
        if visas:
            fee = zone["visas"]["allocation_fee_aed"]
            notes.append(
                f"The subtotal includes AED {visas * fee:,} for visa allocations at AED {fee:,} each."
            )
        notes.append("Visa issuance is extra.")
    elif zone["id"] == "dmcc" and row["package"] == "Basic Biz":
        notes.append(licence["notes"])
    if zone["id"] != "meydan" and row.get("visa_quota_note"):
        notes.append(row["visa_quota_note"])
    notes.extend(term.rstrip(".") + "." for term in zone["restrictions"])
    if office.get("physical_required"):
        notes.append("The record specifies a physical presence requirement.")
    workspace = {"flexi": "flexi desk", "private": "private office", "virtual": "virtual office"}
    options = [workspace.get(option, option) for option in office["options"]]
    notes.append("Recorded workspace options include " + ", ".join(options) + ".")
    return {
        "id": row["id"],
        "name": row["name"],
        "price": row["known_first_year_subtotal_aed"],
        "price_date": row["license_price_as_of"],
        "visas": row["visa_quota_max"],
        "why": "Often considered for " + " and ".join(row["best_for"][:2]) + ".",
        "url": zone["source_urls"][0],
        "location": zone["location"],
        "notes": " ".join(notes),
    }


async def _letters(brief: Brief, trace: Trace) -> tuple[str, str]:
    template = _data(
        await business_letter_template(
            addressee_name="Licensing team",
            subject="Dubai company setup quotation",
            subject_ar="طلب عرض سعر لتأسيس شركة في دبي",
        )
    )
    trace.append(
        {
            "tool": "business_letter_template",
            "detail": "Prepared English and Arabic drafts for review.",
        }
    )
    licence_only = brief.budget_scope == "licence"
    scope_en = "initial licence only" if licence_only else "entire first year"
    scope_ar = "للرخصة الأولية فقط" if licence_only else "لكامل تكاليف السنة الأولى"
    first_en = (
        "Please confirm the licence category and approvals for this activity in Dubai — "
        f"{brief.activity}. My budget for the {scope_en} is AED {brief.budget_aed:,}. "
        f"Please quote for {_visas(brief.visa_count)}."
    )
    first_ar = (
        f"يرجى تأكيد فئة الرخصة والموافقات المطلوبة لمزاولة النشاط التالي في دبي «{brief.activity}». "
        f"الميزانية المخصصة {scope_ar} هي {brief.budget_aed:,} درهم إماراتي. "
        f"عدد التأشيرات المطلوبة هو {brief.visa_count}."
    )
    if brief.needs_physical_office:
        first_en += " Please include a physical office and its visa allocation."
        first_ar += " يرجى إدراج مكتب فعلي وتحديد عدد التأشيرات المسموح بها للمكتب."
    if brief.needs_local_trade:
        first_en += " Please confirm the permits and fees for operating on the Dubai mainland."
        first_ar += " يرجى تأكيد التصاريح والرسوم اللازمة لمزاولة النشاط في البر الرئيسي لدبي."
    second_en = (
        "Please itemise licence, registration, workspace, visa and other mandatory charges. "
        "Include first-year and renewal totals, the expected timeline and the quote expiry date."
    )
    second_ar = (
        "يرجى تفصيل رسوم الترخيص والتسجيل ومقر العمل والتأشيرات وأي رسوم إلزامية أخرى، "
        "مع بيان إجمالي تكاليف السنة الأولى والتجديد والمدة المتوقعة وتاريخ انتهاء صلاحية العرض."
    )

    # Keep the template's subject and salutations. Replace personal addressing
    # and signature fields with a neutral team greeting and a single sign-off.
    def fill(language: str, greeting: str, first: str, second: str, sender: str) -> str:
        _, subject, _, _, _, closing, _ = template[language].split("\n\n")
        return "\n\n".join([subject, greeting, first, second, closing, sender])

    return (
        fill("english", "Dear licensing team,", first_en, second_en, "[Your name]"),
        fill("arabic", "السادة فريق التراخيص المحترمون،", first_ar, second_ar, "[الاسم]"),
    )


async def run(brief: Brief) -> Record:
    """Execute one confirmed brief locally. Never contact providers or file applications."""
    advice = await setup_advisor(
        activity=brief.activity,
        industry=brief.industry,
        budget_aed=brief.budget_aed,
        visa_count=brief.visa_count,
        needs_visa=brief.visa_count > 0,
        needs_local_trade=brief.needs_local_trade,
    )
    result = _data(advice)
    route = result["jurisdiction"]
    trace = [{"tool": "setup_advisor", "detail": f"Initial route to check — {_ROUTES[route]}."}]
    knowledge = advice["knowledge"]
    if not isinstance(knowledge, dict):
        raise RuntimeError("The setup reference is missing its source.")
    sources = [
        {
            "label": "Invest in Dubai",
            "url": knowledge["verify_at"],
            "date": knowledge["knowledge_date"],
        }
    ]
    rows = await _compare(
        brief,
        trace,
        budget=brief.budget_aed,
        visas=brief.visa_count,
        office=brief.needs_physical_office,
    )
    shortlist = [
        row
        for row in rows
        if _known_quota(row) and (price := _subtotal(row)) is not None and price <= brief.budget_aed
    ]
    diagnosis = None
    leads = rows
    if not shortlist:
        diagnosis, leads = await _diagnose(brief, trace)

    matches = []
    for row in leads:
        zone = _data(await free_zone_details(row["id"]))
        trace.append(
            {
                "tool": "free_zone_details",
                "detail": f"Checked {row['name']} package terms and source.",
            }
        )
        licence = zone["license"]
        sources.append(
            {
                "label": row["name"],
                "url": zone["source_urls"][0],
                "date": licence.get("verified_as_of") or licence["as_of"],
            }
        )
        if row in shortlist:
            matches.append(_match(row, zone, brief.visa_count))

    first_year = brief.budget_scope == "first_year"
    amount = f"AED {brief.budget_aed:,}"
    scope = "first-year budget" if first_year else "licence budget"
    count = len(matches)
    subject = (
        "1 free-zone record passes" if count == 1 else f"{count or 'No'} free-zone records pass"
    )
    summary = (
        f"{subject} the initial screen for {_visas(brief.visa_count)} and a {scope} of {amount}."
    )
    if first_year:
        summary += " The full first-year cost still needs a quote."
    else:
        summary += (
            " The screen compares package subtotals, which can include more than the licence."
        )
    checklist = [
        "Confirm the exact activity code and any approvals with the licensing authority.",
        "Review the draft and verify the recipient before sharing it.",
        f"Request an itemised quote for {_visas(brief.visa_count)}, workspace, registration and renewal.",
        f"Compare the quoted {'first-year total' if first_year else 'initial licence fee'} with {amount}.",
    ]
    cautions = [
        "Published subtotals cover known package charges. Visa issuance, premises, VAT and other fees may be extra.",
        "A sector tag and recorded quota cannot establish approval for the exact activity or visa count.",
    ]
    if brief.industry in _REGULATED:
        checklist.insert(
            0, "Check with the sector regulator before choosing a package or paying fees."
        )
        cautions.append("A commercial licence alone may be insufficient for a regulated activity.")
    if brief.needs_local_trade:
        checklist.insert(
            0,
            "Check a mainland licence with Dubai DET and ask if a free-zone permit covers the activity.",
        )
        cautions.append(
            "Free-zone records alone do not confirm permission to operate on the mainland."
        )
        sources.append(
            {
                "label": "Dubai legislation · mainland activity",
                "url": result["local_trade_route"]["source_urls"][0],
                "date": knowledge["knowledge_date"],
            }
        )
    if brief.needs_physical_office:
        cautions.append(
            "Workspace options can include shared desks. Confirm the lease type and visa quota together."
        )
    if any(not _known_quota(row) for row in rows):
        cautions.append("The shortlist excludes packages without a recorded visa ceiling.")
    timeline = f"{result['estimated_timeline_weeks']} weeks"
    if route == "offshore":
        if brief.needs_physical_office or brief.industry in _REGULATED:
            # The setup tool does not account for physical offices in its low-budget branch.
            route = "free_zone"
            timeline = "Confirm estimated weeks with the authority"
            cautions.append(
                "The initial offshore suggestion needs separate checks for this workspace or activity."
            )
        else:
            cautions.append(
                "Check offshore eligibility only for international activities without UAE operations. The comparison covers free zones."
            )
    quote_en, quote_ar = await _letters(brief, trace)
    return {
        "brief": brief.model_dump(),
        "route": route,
        "route_label": _ROUTES[route],
        "summary": summary,
        "diagnosis": diagnosis,
        "timeline": timeline,
        "matches": matches,
        "checklist": checklist,
        "cautions": cautions,
        "sources": sources,
        "trace": trace,
        "quote_en": quote_en,
        "quote_ar": quote_ar,
    }
