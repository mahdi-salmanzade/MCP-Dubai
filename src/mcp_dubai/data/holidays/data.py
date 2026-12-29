"""
Curated UAE federal public holidays.

Fixed-date holidays follow Cabinet Resolution 27/2024 (in force since
2025-01-01). Lunar holidays are confirmed against MOHRE/FAHR circulars once
published; unconfirmed entries are flagged with `provisional=True`. Entries
may carry an optional `note` with observance details (transferred days,
sector differences, pending circulars).

Commemoration Day (1 December) is deliberately NOT listed as a holiday:
under Cabinet Resolution 27/2024 it is a national observance (a minute of
silence at 11:30) with NO day off, and it does not appear on the official
u.ae public holidays list. Do not re-add it as a holiday entry.

The 2026-12-29 check verified the New Year's Day 2027 announcement. Lunar
dates for 2027 remain provisional.
Sources:
- https://u.ae/en/information-and-services/public-holidays-and-religious-affairs/public-holidays
- https://uaelegislation.gov.ae/en/legislations/2595 (Cabinet Resolution 27/2024)
- https://www.mohre.gov.ae/ and https://www.fahr.gov.ae/ holiday circulars
- https://www.fahr.gov.ae/wp-content/uploads/2026/08/Circular-No.-11-of-2026-Regarding-The-Holiday-of-the-Prophet-Mohammads-Birthday-1448-AH.pdf
"""

from __future__ import annotations

from typing import Final, NotRequired, TypedDict


class Holiday(TypedDict):
    name: str
    name_ar: str
    date: str  # ISO YYYY-MM-DD
    provisional: bool
    category: str  # "fixed" | "lunar"
    note: NotRequired[str]  # observance details, when relevant
    # Present on every lunar record: True after the relevant MOHRE/FAHR
    # observance circulars, False while the Gregorian date remains provisional.
    official_observance_announced: NotRequired[bool]
    source_url: NotRequired[str]


HOLIDAY_DATA_DATE: Final[str] = "2026-12-29"

_FAHR_ADHA = (
    "https://www.fahr.gov.ae/en/news/the-federal-authority-for-human-resources-"
    "announces-the-eid-al-adha-holiday-for-the-federal-government-from-may-25-29-2026/"
)
_FAHR_ETIHAD = (
    "https://www.fahr.gov.ae/en/news/federal-government-holiday-for-the-"
    "uaes-55th-eid-al-etihad-to-run-from-2-to-4-december-2026/"
)

# These additional federal closures are separate from the common holiday list.
FEDERAL_ONLY: Final[dict[str, dict[str, str]]] = {
    "2026-05-25": {
        "name": "Additional federal holiday for Arafat Day and Eid Al Adha",
        "federal_source_url": _FAHR_ADHA,
        "private_source_url": (
            "https://mohre.gov.ae/en/media-center/news/18/5/2026/"
            "mohre-announces-private-sector-holiday-for-eid-al-adha-from-26-to-29-may"
        ),
    },
    "2026-12-04": {
        "name": "Additional federal holiday for Eid Al Etihad",
        "federal_source_url": _FAHR_ETIHAD,
        "private_source_url": (
            "https://www.mohre.gov.ae/en/media-center/news/13/11/2026/"
            "2-and-3-december-2026-declared-as-official-holiday-for-the-private-sector"
        ),
    },
}


# 2026 public holidays common to federal and private employees.
HOLIDAYS_2026: Final[list[Holiday]] = [
    {
        "name": "New Year's Day",
        "name_ar": "رأس السنة الميلادية",
        "date": "2026-01-01",
        "provisional": False,
        "category": "fixed",
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2026-03-19",
        "source_url": "https://www.fahr.gov.ae/en/news/eid-al-fitr-holiday-in-the-federal-government-from-19-to-22-march-2026/",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
        "note": (
            "30 Ramadan 1447. Ramadan lasted 30 days, so this day became a "
            "holiday under Cabinet Resolution 27/2024. Observed 19-22 March "
            "in both the public and private sectors."
        ),
    },
    {
        "name": "Eid Al Fitr",
        "name_ar": "عيد الفطر",
        "date": "2026-03-20",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2026-03-21",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2026-03-22",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
    },
    {
        "name": "Arafat Day",
        "name_ar": "يوم عرفة",
        "date": "2026-05-26",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
        "note": (
            "The federal public sector additionally received Monday "
            "2026-05-25 off (FAHR circular, holiday 25-29 May); the private "
            "sector holiday ran 26-29 May (MOHRE circular)."
        ),
        "source_url": _FAHR_ADHA,
    },
    {
        "name": "Eid Al Adha",
        "name_ar": "عيد الأضحى",
        "date": "2026-05-27",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
    },
    {
        "name": "Eid Al Adha Holiday",
        "name_ar": "عيد الأضحى",
        "date": "2026-05-28",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
    },
    {
        "name": "Eid Al Adha Holiday",
        "name_ar": "عيد الأضحى",
        "date": "2026-05-29",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
    },
    {
        "name": "Hijri New Year",
        "name_ar": "رأس السنة الهجرية",
        "date": "2026-06-15",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
        "note": (
            "Observed Monday 2026-06-15 for both sectors, moved to the start "
            "of the week under the Cabinet Resolution 27/2024 "
            "transferable-holiday rule. The religious date (1 Muharram 1448) "
            "fell Tuesday 2026-06-16, which was a normal working day."
        ),
    },
    {
        "name": "Prophet Muhammad's Birthday",
        "name_ar": "المولد النبوي الشريف",
        "date": "2026-08-28",
        "provisional": False,
        "category": "lunar",
        "official_observance_announced": True,
        "note": (
            "Observed Friday 2026-08-28 under FAHR Circular 11 of 2026, "
            "issued 2026-08-07. The day off was transferred from the "
            "religious date, Tuesday 2026-08-25. Corrected on 2026-09-05."
        ),
        "source_url": (
            "https://www.fahr.gov.ae/wp-content/uploads/2026/08/"
            "Circular-No.-11-of-2026-Regarding-The-Holiday-of-the-"
            "Prophet-Mohammads-Birthday-1448-AH.pdf"
        ),
    },
    {
        "name": "Eid Al Etihad (UAE National Day)",
        "name_ar": "عيد الاتحاد",
        "date": "2026-12-02",
        "provisional": False,
        "category": "fixed",
        "note": (
            "MoHRE confirmed 2 and 3 December for private sector employees. "
            "FAHR confirmed 2 to 4 December for ministries and federal entities, "
            "with work resuming on Monday 7 December."
        ),
        "source_url": _FAHR_ETIHAD,
    },
    {
        "name": "Eid Al Etihad (UAE National Day) Holiday",
        "name_ar": "عيد الاتحاد",
        "date": "2026-12-03",
        "provisional": False,
        "category": "fixed",
    },
]


# Umm al-Qura projections cross-checked against AlAdhan. Cabinet Resolution
# 27/2024 Article 2 precludes postponing a holiday that falls on a weekend.
_LUNAR_PROJECTIONS = "https://www.khaleejtimes.com/uae/uae-holidays-2027-possible-6-day-break-multiple-long-weekends-expected"

# The 2027 lunar entries are possible days off, subject to confirmation.
HOLIDAYS_2027: Final[list[Holiday]] = [
    {
        "name": "New Year's Day",
        "name_ar": "رأس السنة الميلادية",
        "date": "2027-01-01",
        "provisional": False,
        "category": "fixed",
        "note": (
            "Announced on 13 December 2026 for federal government and private "
            "sector employees. Federal entities resume work on Monday 4 January."
        ),
        "source_url": (
            "https://www.wam.ae/en/article/c3qc3zq-friday-january-2027-announced-public-holiday-for"
        ),
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2027-03-09",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
        "note": "Could be 30 Ramadan or 1 Shawwal, depending on moon sighting.",
        "source_url": "https://www.thenationalnews.com/news/uae/2026/09/09/ramadan-2027-dates-eid-al-fitr-holiday/",
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2027-03-10",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2027-03-11",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Eid Al Fitr Holiday",
        "name_ar": "عيد الفطر",
        "date": "2027-03-12",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
        "note": "Only a candidate if 1 Shawwal falls on 10 March.",
        "source_url": "https://www.thenationalnews.com/news/uae/2026/09/09/ramadan-2027-dates-eid-al-fitr-holiday/",
    },
    {
        "name": "Arafat Day",
        "name_ar": "يوم عرفة",
        "date": "2027-05-15",
        "source_url": _LUNAR_PROJECTIONS,
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Eid Al Adha",
        "name_ar": "عيد الأضحى",
        "date": "2027-05-16",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Eid Al Adha Holiday",
        "name_ar": "عيد الأضحى",
        "date": "2027-05-17",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Eid Al Adha Holiday",
        "name_ar": "عيد الأضحى",
        "date": "2027-05-18",
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Hijri New Year",
        "name_ar": "رأس السنة الهجرية",
        "date": "2027-06-06",
        "note": "Projected 1 Muharram. No substitute Monday should be assumed.",
        "source_url": _LUNAR_PROJECTIONS,
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Prophet Muhammad's Birthday",
        "name_ar": "المولد النبوي الشريف",
        "date": "2027-08-14",
        "note": "Projected 12 Rabi Al Awwal. No substitute Monday should be assumed.",
        "source_url": _LUNAR_PROJECTIONS,
        "provisional": True,
        "category": "lunar",
        "official_observance_announced": False,
    },
    {
        "name": "Eid Al Etihad (UAE National Day)",
        "name_ar": "عيد الاتحاد",
        "date": "2027-12-02",
        "provisional": False,
        "category": "fixed",
    },
    {
        "name": "Eid Al Etihad (UAE National Day) Holiday",
        "name_ar": "عيد الاتحاد",
        "date": "2027-12-03",
        "provisional": False,
        "category": "fixed",
    },
]


# Year-level caveats surfaced alongside the holiday list by the tools layer.
DATASET_NOTES: Final[dict[int, str]] = {
    2027: (
        f"As of {HOLIDAY_DATA_DATE}, 2027 lunar observances await moon sighting "
        "and official confirmation. The projected Eid Al Fitr break runs from "
        "9 to 11 March if Ramadan lasts 29 days, or 9 to 12 March if it lasts 30 days."
    ),
}


HOLIDAYS_BY_YEAR: Final[dict[int, list[Holiday]]] = {
    2026: HOLIDAYS_2026,
    2027: HOLIDAYS_2027,
}
