"""Examples of supported, partially specified, and ambiguous inputs."""

import pytest
from setup_agent.intent import _TRAINING, interpret

from mcp_dubai.biz.setup_advisor.tools import VALID_INDUSTRIES


def test_initial_request() -> None:
    assert interpret(
        "I want to launch a SaaS company in Dubai with AED 25,000 and two employee visas."
    ) == {
        "industry": "saas",
        "activity": "Software as a service",
        "budget_aed": 25000,
        "visa_count": 2,
    }


def test_follow_up_does_not_replace_initial_fields() -> None:
    assert interpret("What if we need seven visas instead?") == {"visa_count": 7}
    assert interpret("Increase to 7 visas") == {"visa_count": 7}
    assert interpret("AED 50,000 and 2 to 4 visas") == {"budget_aed": 50000}
    assert interpret("AED 50,000 or 60,000 and 3 visas") == {"visa_count": 3}


def test_explicit_licence_budget() -> None:
    assert interpret(
        "I\u2019m starting a software company with a licence budget of AED 25,000 and need 2 visas."
    ) == {
        "industry": "tech",
        "activity": "Technology and software",
        "budget_aed": 25000,
        "budget_scope": "licence",
        "visa_count": 2,
    }


def test_total_budget() -> None:
    assert interpret("I have 40k AED total for an e-commerce shop and 3 visas") == {
        "industry": "ecommerce",
        "activity": "E-commerce",
        "budget_aed": 40000,
        "budget_scope": "first_year",
        "visa_count": 3,
    }


@pytest.mark.parametrize(
    ("message", "sector"),
    [
        ("I want to build websites and mobile apps", "tech"),
        ("help us teach language classes", "education"),
        ("we sell clothing online", "ecommerce"),
        ("We want to provide dental care", "healthcare"),
        ("Our core work is to advise firms on strategy", "consulting"),
        ("I'm opening a coffee shop", "fb"),
        ("I run an AI technology startup", "ai"),
        ("I sell software subscriptions", "saas"),
        ("It's not a restaurant, it's a school.", "education"),
        ("I operate a bitcoin business.", "crypto"),
    ],
)
def test_industry(message: str, sector: str) -> None:
    assert interpret(message)["industry"] == sector


def test_activity_labels() -> None:
    assert _TRAINING.keys() <= VALID_INDUSTRIES
    assert all(0 < len(label) <= 140 for label, _, _ in _TRAINING.values())
    assert interpret("I'm Mike (mike@tech.com) and my website is https://example.com/saas") == {}


@pytest.mark.parametrize(
    "message",
    [
        "My name is Lee.",
        "I want to start a company in Dubai.",
        "This is not a software company.",
        "Should I start a restaurant or a school?",
        "Tell me about setting up a business",
        "",
    ],
)
def test_abstains(message: str) -> None:
    assert interpret(message) == {}


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("25,000 dirhams", 25000),
        ("AED25K", 25000),
        ("budget 25k", 25000),
        ("budget = 30000", 30000),
        ("AED 25 k", 25000),
        ("a 35k license budget", 35000),
        ("20k for the licence", 20000),
        ("budget 12.5k", 12500),
        ("AED 25 000", 25000),
        ("Dhs 45,000", 45000),
        ("budget of twenty-five thousand dirhams", 25000),
        ("I have 30k", 30000),
        ("one hundred and fifty thousand AED", 150000),
        ("AED 2 million", 2000000),
    ],
)
def test_budget(message: str, expected: int) -> None:
    assert interpret(message)["budget_aed"] == expected


@pytest.mark.parametrize(
    "message",
    [
        "I have two work visas",
        "We have three employees",
        "Budget of USD 5,000",
        "We have 25k USD",
        "AED 25k to 30k",
        "AED 20,000 or AED 30,000",
        "AED -2",
        "AED 3.57",
        "Budget of 40000 dollars",
        "we have a budget of 20,00",
        "AED 0",
        "AED 2000000000",
        "AED " + "9" * 200,
        "We have 4 locations",
    ],
)
def test_missing_or_ambiguous_budget(message: str) -> None:
    assert "budget_aed" not in interpret(message)


@pytest.mark.parametrize(
    ("message", "scope"),
    [
        ("It covers the first year.", "first_year"),
        ("all-in", "first_year"),
        ("The licence only!", "licence"),
        ("AED 25,000 for the license", "licence"),
        ("Total budget of 25000", "first_year"),
        ("AED 25,000 and 3 visas", None),
        ("licence budget AED 20k, total cost 35k", None),
    ],
)
def test_scope(message: str, scope: str | None) -> None:
    assert interpret(message).get("budget_scope") == scope


@pytest.mark.parametrize(
    ("message", "count"),
    [
        ("one work visa", 1),
        ("No visas", 0),
        ("visa count: 7", 7),
        ("visas for 4", 4),
        ("we don't need any visas", 0),
        ("we do not require any visas", 0),
        ("twenty-three residence visas", 23),
        ("need a visa", 1),
        ("two or three visas", None),
        ("2-4 visas", None),
        ("visas for 2 years", None),
        ("-3 visas", None),
        ("1.5 visas", None),
        ("101 visas", None),
        ("20 employees", None),
        ("2 visas and 3 visas", None),
    ],
)
def test_visa_count(message: str, count: int | None) -> None:
    assert interpret(message).get("visa_count") == count


@pytest.mark.parametrize(
    ("text", "trade", "office"),
    [
        ("Operate on the mainland without a private office", True, False),
        ("No local trade, but a physical office", False, True),
        ("I invoice mainland customers", None, None),
        ("I only need a virtual office", None, False),
        ("Office is not required", None, False),
        ("I don't need an office or mainland operations", False, False),
        ("No visas and a private office", None, True),
        ("Office supplies", None, None),
    ],
)
def test_business_requirements(text: str, trade: bool | None, office: bool | None) -> None:
    fields = interpret(text)
    assert fields.get("needs_local_trade") is trade
    assert fields.get("needs_physical_office") is office
