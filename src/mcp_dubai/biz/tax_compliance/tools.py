"""tax_compliance tool functions."""

from __future__ import annotations

import math
from calendar import monthrange
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("tax_compliance.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("tax_compliance", KNOWLEDGE)

# Average calendar month (365.25 / 12), used to convert a days_late input into
# the number of whole-or-part months the statutory penalty charges for.
_DAYS_PER_MONTH: Final[float] = 30.4375


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


VALID_INDUSTRIES = {
    "saas",
    "tech",
    "ecommerce",
    "consulting",
    "fintech",
    "trading",
    "manufacturing",
    "logistics",
    "media",
    "healthcare",
    "real_estate",
    "general",
}


async def corporate_tax_estimate(
    annual_taxable_income_aed: int,
    is_free_zone: bool = False,
    qfzp_qualifying_pct: int = 0,
    industry: str = "general",
    is_qfzp: bool | None = None,
) -> dict[str, object]:
    """
    Estimate UAE corporate tax liability.

    Args:
        annual_taxable_income_aed: Annual taxable income in AED.
        is_free_zone: True if the entity is in a free zone.
        qfzp_qualifying_pct: Qualifying Income as a percentage of total
            taxable income (0 to 100). Only used if is_free_zone is True.
        industry: Industry category. SaaS triggers an income-classification
            warning because qualification depends on the specific transaction.
        is_qfzp: Explicit QFZP status. If omitted, positive qualifying
            income in a free zone retains the legacy QFZP assumption.

    Returns:
        Tax breakdown with thresholds, qualifying split, and effective rate.
    """
    if annual_taxable_income_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"annual_taxable_income_aed must be >= 0, got {annual_taxable_income_aed}")
            .model_dump()
        )
    if not 0 <= qfzp_qualifying_pct <= 100:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"qfzp_qualifying_pct must be 0 to 100, got {qfzp_qualifying_pct}")
            .model_dump()
        )
    if industry not in VALID_INDUSTRIES:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"industry must be one of {sorted(VALID_INDUSTRIES)}, got {industry!r}")
            .model_dump()
        )
    if (not is_free_zone and (is_qfzp or qfzp_qualifying_pct)) or (
        is_qfzp is False and qfzp_qualifying_pct > 0
    ):
        return (
            ToolResponse[dict[str, object]]
            .fail(error="QFZP status must match free-zone status and qualifying income.")
            .model_dump()
        )

    ct = _block("corporate_tax")
    thresholds = ct.get("thresholds", {})
    free_band = int(thresholds.get("tax_free_band_aed", 375000))
    standard_rate = Decimal(str(thresholds["standard_rate_pct"])) / 100

    warnings: list[str] = []

    qfzp_rules_applied = is_free_zone and (
        is_qfzp if is_qfzp is not None else qfzp_qualifying_pct > 0
    )
    if is_free_zone and is_qfzp is None and qfzp_qualifying_pct == 0:
        warnings.append(
            "Ordinary tax treatment is assumed. Set is_qfzp=True if QFZP status "
            "applies even with zero Qualifying Income; its ordinary tax-free band is zero."
        )

    # SaaS warning per MD 229/2025
    if qfzp_rules_applied and industry == "saas":
        warnings.append(
            str(ct.get("qfzp", {}).get("saas_note", "Verify SaaS income classification."))
        )

    # A QFZP does not receive the ordinary AED 375,000 0% band. Its full
    # taxable income is split between Qualifying Income at 0% and other
    # taxable income at 9%. The ordinary band still applies to a non-QFZP.
    if qfzp_rules_applied:
        tax_free_band_applied = 0
        taxable_at_rate_split = annual_taxable_income_aed
        qualifying_share = Decimal(taxable_at_rate_split) * qfzp_qualifying_pct / 100
        non_qualifying_share = taxable_at_rate_split - qualifying_share
        warnings.append(
            "QFZP treatment applied: the ordinary AED 375,000 0% band does not "
            "apply, and a QFZP cannot elect Small Business Relief. Confirm all "
            "QFZP conditions, including the de minimis test, with the FTA."
        )
    else:
        tax_free_band_applied = min(annual_taxable_income_aed, free_band)
        taxable_at_rate_split = max(0, annual_taxable_income_aed - free_band)
        qualifying_share = Decimal(0)
        non_qualifying_share = Decimal(taxable_at_rate_split)

    total_tax = float(
        (non_qualifying_share * standard_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    )
    effective_rate = (
        (total_tax / annual_taxable_income_aed * 100) if annual_taxable_income_aed > 0 else 0.0
    )

    # Small business relief check
    sbr = ct.get("small_business_relief", {})
    sbr_threshold = int(sbr.get("revenue_threshold_aed", 3000000))
    sbr_period_end = str(sbr.get("available_through_periods_ending", "2029-12-31"))
    if not qfzp_rules_applied:
        warnings.append(
            "Small Business Relief (Ministerial Decisions 73/2023 and 131/2026) "
            f"requires revenue at or below AED {sbr_threshold:,} in the current "
            "and all previous tax periods. Taxable income alone cannot establish "
            f"eligibility. The estimate excludes relief. Check periods ending by {sbr_period_end}."
        )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "inputs": {
                    "annual_taxable_income_aed": annual_taxable_income_aed,
                    "is_free_zone": is_free_zone,
                    "qfzp_qualifying_pct": qfzp_qualifying_pct,
                    "industry": industry,
                    "is_qfzp": is_qfzp,
                },
                "tax_free_band_aed": free_band,
                "tax_free_band_applied_aed": tax_free_band_applied,
                "qfzp_rules_applied": qfzp_rules_applied,
                # Retained for backwards compatibility. Under QFZP rules no
                # ordinary threshold applies, so this is the full taxable
                # income passed to the qualifying/non-qualifying rate split.
                "taxable_above_threshold_aed": taxable_at_rate_split,
                "qualifying_income_aed": float(qualifying_share),
                "non_qualifying_income_aed": float(non_qualifying_share),
                "tax_on_qualifying_aed": 0,
                "tax_on_non_qualifying_aed": total_tax,
                "total_corporate_tax_aed": total_tax,
                "effective_rate_pct": round(effective_rate, 2),
                "warnings": warnings,
                "law": ct.get("law", "Federal Decree-Law 47 of 2022"),
                "source_urls": ct["source_urls"],
                "estimate_scope": (
                    "Assumes a taxable person. Excludes tax credits, exemptions, "
                    "Small Business Relief and any separate top-up tax."
                ),
                "registration": ct["registration"],
                "filing": ct["filing"],
                "exemption_applications": ct["exemption_applications"],
                "rd_tax_credit": ct["rd_tax_credit"],
                "pillar_two_dmtt": ct.get("pillar_two_dmtt", {}),
                "small_business_relief": sbr,
                "related_party_revenue": ct["related_party_revenue"],
                "transfer_pricing": ct["transfer_pricing"],
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def vat_filing_calendar(
    annual_revenue_aed: int,
) -> dict[str, object]:
    """
    Determine the VAT registration requirement and filing frequency
    for a UAE business.
    """
    if annual_revenue_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"annual_revenue_aed must be >= 0, got {annual_revenue_aed}")
            .model_dump()
        )

    vat = _block("vat")
    amendments = vat.get("amendments_2026", {})
    mandatory = int(vat.get("mandatory_registration_threshold_aed", 375000))
    voluntary = int(vat.get("voluntary_registration_threshold_aed", 187500))
    monthly_threshold = int(
        vat.get("filing_frequency", {}).get("monthly_at_or_above_aed_revenue", 150000000)
    )
    deadline_day = int(vat.get("filing_deadline_day_of_month", 28))

    if annual_revenue_aed > mandatory:
        registration = "mandatory"
        registration_reason = (
            f"Taxable supplies and imports above AED {mandatory:,} in the past "
            "12 months trigger mandatory VAT registration under the resident-business test."
        )
    elif annual_revenue_aed > voluntary:
        registration = "voluntary_eligible"
        registration_reason = (
            f"Taxable supplies and imports above AED {voluntary:,} and no more than "
            f"AED {mandatory:,} meet the retrospective voluntary registration threshold."
        )
    else:
        registration = "not_required"
        registration_reason = (
            f"The supplied amount does not exceed AED {voluntary:,}. It does not "
            "meet the retrospective turnover threshold; other registration tests may apply."
        )

    frequency = "monthly" if annual_revenue_aed >= monthly_threshold else "quarterly"
    today = uae_today().isoformat()
    cash_limits = vat["cash_input_tax_limits"]
    procedures = _block("tax_procedures")
    refunds = procedures["refunds_and_credit_balances"]

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "annual_revenue_aed": annual_revenue_aed,
                "registration": registration,
                "registration_reason": registration_reason,
                "assessment_scope": (
                    "For this screening, annual_revenue_aed must represent taxable supplies "
                    "and imports over the preceding 12 months. The next-30-days test, "
                    "voluntary taxable-expense route and non-resident rules require separate "
                    "assessment. Filing frequency is indicative; use the FTA-assigned period."
                ),
                "source_urls": vat["source_urls"],
                "filing_frequency": frequency,
                "filing_deadline_day_of_month": deadline_day,
                "filing_deadline_days_after_period_end": vat[
                    "filing_deadline_days_after_period_end"
                ],
                "filing_deadline_note": (
                    "Generally file and pay within 28 days after the assigned tax period. "
                    "Check the exact deadline in EmaraTax."
                ),
                "rate_pct": vat.get("rate_pct", 5),
                "thresholds": {
                    "mandatory_aed": mandatory,
                    "voluntary_aed": voluntary,
                    "monthly_filing_at_aed_revenue": monthly_threshold,
                },
                "amendments_2026": amendments,
                "directives_2026": vat.get("directives_2026", {}),
                "supply_verification_2026": vat.get("supply_verification_2026", {}),
                "executive_regulation_amendments_2026": vat["executive_regulation_amendments_2026"],
                "employee_expenses_input_tax_2026": vat["employee_expenses_input_tax_2026"],
                "cash_input_tax_limits": {
                    **cash_limits,
                    "applies_to_supplies_dated_today": today
                    >= cash_limits["applies_to_supplies_from"],
                },
                "medical_products_zero_rate": vat["medical_products_zero_rate"],
                "refunds_and_credit_balances": {
                    **refunds,
                    "transitional_deadline_passed": today > refunds["transitional_claim_deadline"],
                    "source_urls": procedures["source_urls"],
                },
                "portal": "EmaraTax (https://eservices.tax.gov.ae)",
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def qfzp_check(
    industry: str = "general",
    is_free_zone: bool = True,
) -> dict[str, object]:
    """
    Check whether a business is likely to qualify for QFZP 0% on
    qualifying income.
    """
    if industry not in VALID_INDUSTRIES:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"industry must be one of {sorted(VALID_INDUSTRIES)}, got {industry!r}")
            .model_dump()
        )

    ct = _block("corporate_tax")
    qfzp = ct.get("qfzp", {}) if isinstance(ct.get("qfzp"), dict) else {}

    if not is_free_zone:
        verdict = "not_eligible"
        reason = "QFZP is only available to free zone entities."
    elif industry == "saas":
        verdict = "verify"
        reason = str(qfzp.get("saas_note", "Verify SaaS income classification."))
    elif industry in {"trading", "logistics", "manufacturing"}:
        verdict = "potentially_qualifying"
        reason = (
            "Some trading, logistics, and manufacturing activities are "
            "Qualifying Activities under MD 229/2025. Verify your specific "
            "activity against the official list."
        )
    else:
        verdict = "verify"
        reason = (
            "Verify your specific activity against the Qualifying Activities "
            "list in Ministerial Decision 229 of 2025. Income classification "
            "also depends on the counterparty and excluded activities."
        )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "verdict": verdict,
                "reason": reason,
                "industry": industry,
                "is_free_zone": is_free_zone,
                "current_rules_source": qfzp.get("current_rules_source"),
                "de_minimis": qfzp.get("de_minimis"),
                "eligibility": qfzp["eligibility"],
                "compliance_procedures_2026": qfzp["compliance_procedures_2026"],
                "law": ct.get("law"),
                "source_urls": qfzp.get("source_urls", []),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def esr_status() -> dict[str, object]:
    """Return the current status of UAE Economic Substance Regulations."""
    esr = _block("esr")
    return ToolResponse[dict[str, object]].ok(esr, knowledge=KNOWLEDGE).model_dump()


async def einvoicing_timeline() -> dict[str, object]:
    """
    Return the UAE e-invoicing regime: legislation, the PINT AE / DCTCE
    model, the phased rollout dates, the ASP appointment deadlines, the
    current ASP accreditation register, published technical documents, and a short
    list of what to do now.

    The pilot phase went live on 1 July 2026 with voluntary adoption open
    from the same date. Verify dates against the FTA and the Ministry of
    Finance before relying on them.
    """
    einv = _block("e_invoicing")
    today = uae_today().isoformat()
    what_to_do_now = []
    for key, label in (
        ("revenue_at_or_above_aed_50m", "Businesses at or above AED 50M"),
        ("revenue_below_aed_50m", "Businesses below AED 50M"),
        ("government_entities", "Government entities"),
    ):
        dates = einv["asp_appointment_deadlines"][key]
        deadline, go_live = dates["appoint_asp_by"], dates["go_live"]
        appointment = (
            f"The ASP appointment deadline has passed ({deadline}). "
            "Contact the FTA if you missed it."
            if deadline < today
            else f"Appoint an ASP by {deadline}."
        )
        implementation = (
            f"Mandatory implementation began on {go_live}."
            if go_live <= today
            else f"Test with your ASP before mandatory implementation on {go_live}."
        )
        what_to_do_now.append(f"{label}\n{appointment} {implementation}")
    what_to_do_now.append(einv["new_business_note"])
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "name": einv.get("name"),
                "legislation": einv.get("legislation", []),
                "model": einv.get("model"),
                "penalties_law": einv.get("penalties_law"),
                "penalties_law_note": einv.get("penalties_law_note"),
                "penalties": einv.get("penalties", {}),
                "status": einv.get("status"),
                "amendments_2026": einv.get("amendments_2026", {}),
                "amendments_december_2026": einv.get("amendments_december_2026", {}),
                "rollout": einv.get("rollout", {}),
                "asp_appointment_deadlines": einv.get("asp_appointment_deadlines", {}),
                "asp_register": einv.get("asp_register", {}),
                "technical_docs": einv.get("technical_docs", {}),
                "scope_note": einv.get("scope_note"),
                "operational_deadlines": einv["operational_deadlines"],
                "what_to_do_now": what_to_do_now,
                "source_urls": einv.get("source_urls", []),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


def _penalty_months(due: date, days_late: int, *, corporate: bool) -> int:
    """Count charges from day one, preserving the original anniversary day."""
    if not days_late:
        return 0
    first = due + timedelta(days=1)
    paid = due + timedelta(days=days_late)
    months = (paid.year - first.year) * 12 + paid.month - first.month
    # When the day is missing, VAT/excise charge on the following month's first
    # day (already counted in months). Corporate tax charges at month end.
    day = min(first.day, monthrange(paid.year, paid.month)[1]) if corporate else first.day
    return months + int(paid.day >= day)


async def late_payment_penalty_estimate(
    tax_due_aed: float,
    days_late: int,
    tax_type: str = "vat",
    due_date: str | None = None,
) -> dict[str, object]:
    """
    Estimate UAE late payment charges assuming an unchanged unpaid balance.

    Args:
        tax_due_aed: The unpaid tax amount in AED (must be > 0).
        days_late: Number of days the payment is late (must be >= 0).
        tax_type: vat, excise or corporate.
        due_date: Actual payment deadline (YYYY-MM-DD). Without it, month
            counts use an average month length and can differ from the assessment.
    """
    if not math.isfinite(tax_due_aed) or tax_due_aed <= 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"tax_due_aed must be > 0, got {tax_due_aed}")
            .model_dump()
        )
    if days_late < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"days_late must be >= 0, got {days_late}")
            .model_dump()
        )

    if tax_type not in {"vat", "excise", "corporate"}:
        return (
            ToolResponse[dict[str, object]]
            .fail(error="tax_type must be vat, excise or corporate")
            .model_dump()
        )

    lpp = _block("late_payment_penalty")
    corporate = tax_type == "corporate"
    effective = lpp["corporate_tax_effective_from" if corporate else "effective_from"]
    if due_date is None:
        months_charged = math.ceil(days_late / _DAYS_PER_MONTH)
        method = "Approximate month count. Provide due_date for calendar calculations."
    else:
        try:
            due = date.fromisoformat(due_date)
            if due.isoformat() != due_date:
                raise ValueError
            months_charged = _penalty_months(due, days_late, corporate=corporate)
        except (ValueError, OverflowError):
            return (
                ToolResponse[dict[str, object]]
                .fail(error="Use a valid YYYY-MM-DD due_date and a payment date within range.")
                .model_dump()
            )
        if due_date < effective:
            return (
                ToolResponse[dict[str, object]]
                .fail(error=f"This estimate covers {tax_type} deadlines from {effective}.")
                .model_dump()
            )
        method = "Calendar month count from the day after the due date."

    annual_rate_pct = lpp["annual_rate_pct"]
    monthly_rate_pct = annual_rate_pct / 12
    # Apply the general Tax Procedures Law ceiling to the assumed assessment.
    percent_months = min(annual_rate_pct * months_charged, lpp["cap_pct"] * 12)
    estimated_penalty_aed = float(
        (Decimal(str(tax_due_aed)) * percent_months / 1200).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "rule": {
                    "name": lpp.get("name"),
                    "annual_rate_pct": annual_rate_pct,
                    "monthly_rate_pct": round(monthly_rate_pct, 4),
                    "accrual": "monthly, for each month or part thereof",
                    "cap": lpp["cap_basis"],
                    "cap_pct": lpp["cap_pct"],
                    "law": lpp["corporate_tax_law" if corporate else "law"],
                    "effective_from": effective,
                },
                "inputs": {
                    "tax_due_aed": tax_due_aed,
                    "days_late": days_late,
                    "tax_type": tax_type,
                    "due_date": due_date,
                },
                "months_charged": months_charged,
                "estimated_penalty_aed": estimated_penalty_aed,
                "note": (
                    f"{method} {lpp['note']} Assumes the assessed tax equals the unchanged "
                    "unpaid balance. Confirm with the FTA before paying."
                ),
                "source_urls": lpp.get("source_urls", []),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
