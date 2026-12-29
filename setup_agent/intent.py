"""Extract suggested fields from a short English founder brief.

Industry suggestions use a local TF-IDF nearest-neighbour model trained on the
examples below, with exact cues for short requests. This is a small vocabulary
model, not a licence-activity lookup. Other slots are deterministic. Return only
recognised fields for the user to review; never pass through arbitrary text.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable
from typing import TypeVar

# Each line has an activity label, high-precision cues, and example utterances.
# Examples are written for this app. There is no training on client input.
_TRAINING = {
    "saas": (
        "Software as a service",
        "saas|software as a service|subscription software|software subscriptions?",
        "sell subscription software to businesses|monthly cloud subscriptions|hosted software platform for subscribers",
    ),
    "tech": (
        "Technology and software",
        "tech|technology|software|it services|app development|web app",
        "develop mobile apps for clients|build websites and apps|provide network and computer support",
    ),
    "ai": (
        "Artificial intelligence",
        "ai|artificial intelligence|machine learning",
        "train language models|develop intelligent automation tools|build predictive models",
    ),
    "ecommerce": (
        "E-commerce",
        "e ?commerce|online (?:shop|store|marketplace)|webshop",
        "sell clothing online|sell products through a website|ship online orders",
    ),
    "consulting": (
        "Consulting",
        "consulting|consultancy|consultants?",
        "advise companies on business strategy|offer management advice|provide advisory services",
    ),
    "fintech": (
        "Financial technology",
        "fintech|financial technology|payment processing",
        "process digital payments|operate a payment gateway|launch a mobile wallet",
    ),
    "blockchain": (
        "Blockchain technology",
        "blockchain|distributed ledger",
        "develop smart contracts|build decentralised applications|create ledger infrastructure",
    ),
    "crypto": (
        "Virtual assets",
        "crypto(?:currency)?|bitcoin|virtual assets?",
        "trade digital assets|operate a token exchange|custody digital currencies",
    ),
    "import_export": (
        "Import and export",
        "imports?|exports?|importing|exporting",
        "bring goods from overseas|send goods abroad|distribute imported goods",
    ),
    "trading": (
        "Commercial trading",
        "general trading|trading (?:firm|company|business)|wholesale",
        "buy and resell merchandise|distribute wholesale supplies|trade consumer goods",
    ),
    "manufacturing": (
        "Manufacturing",
        "manufacturing|factory|manufacture",
        "assemble electronic parts|produce industrial equipment|make furniture in a workshop",
    ),
    "logistics": (
        "Logistics",
        "logistics|freight|warehousing|courier",
        "deliver parcels|store and transport cargo|ship goods for clients",
    ),
    "healthcare": (
        "Healthcare",
        "health ?care|clinic|hospital|medical|dentist|pharmacy",
        "provide dental care|treat patients|offer nursing services",
    ),
    "media": (
        "Media and marketing",
        "media|marketing|advertising|publishing|photography",
        "produce video content|create brand campaigns|film production studio",
    ),
    "education": (
        "Education and training",
        "education|school|tutoring|training (?:academy|centre|center)",
        "teach students|offer online courses|run language classes",
    ),
    "real_estate": (
        "Real estate",
        "real estate|property (?:management|brokerage)|realtor",
        "manage rental properties|broker property sales|sell apartments",
    ),
    "fb": (
        "Food and beverage",
        "restaurants?|cafe|coffee shop|bakery|catering|food and beverage|f&b",
        "serve food and drinks|run a cloud kitchen|sell takeaway meals",
    ),
    "retail": (
        "Retail",
        "retail|boutique|physical (?:shop|store)",
        "open a clothing shop|sell products in a mall|run a grocery store",
    ),
}

_STOP = {
    "a",
    "an",
    "the",
    "to",
    "for",
    "on",
    "in",
    "at",
    "of",
    "and",
    "or",
    "from",
    "with",
    "i",
    "we",
    "our",
    "my",
    "is",
    "it",
    "are",
    "business",
    "company",
    "dubai",
}


def _terms(text: str) -> set[str]:
    return set(re.findall("[a-z]+", text)) - _STOP


_EXAMPLES = [
    (sector, _terms(example))
    for sector, (_, _, examples) in _TRAINING.items()
    for example in examples.split("|")
]
_FREQ = Counter(word for _, words in _EXAMPLES for word in words)
# Squared IDF is used both in the dot product and the two vector norms.
_WEIGHTS = {w: math.log((len(_EXAMPLES) + 1) / n) ** 2 for w, n in _FREQ.items()}


def _weight(words: set[str]) -> float:
    return sum(_WEIGHTS[word] for word in words)


def _industry(text: str) -> str | None:
    # Remove explicitly disclaimed activities before checking for cues.
    text = re.sub(
        r"\b(?:not|non|no longer|instead of)\s+[^,.;!?]{1,60}?(?=\bbut\b|[,.;!?]|$)", "", text
    )
    hits = {key for key, (_, cue, _) in _TRAINING.items() if re.search(rf"\b(?:{cue})\b", text)}
    # Broader labels often occur inside their more specific counterpart.
    if hits & {"saas", "ai", "fintech", "blockchain"}:
        hits.discard("tech")
    if "ecommerce" in hits:
        hits.discard("retail")
    if hits:
        return next(iter(hits)) if len(hits) == 1 else None

    query = _terms(text) & _WEIGHTS.keys()
    scores: dict[str, float] = {}
    for sector, example in _EXAMPLES:
        overlap = query & example
        if len(overlap) < 2:
            continue
        score = _weight(overlap) / math.sqrt(_weight(query) * _weight(example))
        scores[sector] = max(scores.get(sector, 0), score)
    ranked = sorted(scores, key=lambda k: scores[k], reverse=True)
    if not ranked or scores[ranked[0]] < 0.55:
        return None
    if len(ranked) > 1 and scores[ranked[0]] - scores[ranked[1]] < 0.1:
        return None
    return ranked[0]


_SMALL = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_VALUES = {
    **dict(zip(_SMALL, range(20), strict=True)),
    **dict(zip(_TENS, range(20, 100, 10), strict=True)),
}
_PAIR = rf"(?:(?:{'|'.join(_TENS)})(?: (?:{'|'.join(_SMALL[1:10])}))?|{'|'.join(_SMALL)})"
_WORDS = (
    rf"(?:(?:one|two|three|four|five|six|seven|eight|nine) hundred(?: (?:and )?{_PAIR})?|{_PAIR})"
)
_NUMBER = rf"(?:(?:[0-9]{{1,3}}(?:[, ][0-9]{{3}})+|[0-9]+)(?:\.[0-9]+)?|{_WORDS})(?: *(?:k|m|thousand|million))?"
_AED = r"(?:aed|dhs?|dirhams?)"
_OTHER_CURRENCY = r"(?:usd|gbp|eur|inr|dollars?|euros?|pounds?|rupees?)"
_SCOPE = r"(?:licen[cs]e|first year|all in|total|overall)"
_MONEY = re.compile(
    rf"(?:\b{_AED} *|\b(?:budget|spend|cap) *(?:(?:of|is|at|up to|around|about|=|:) *)?)"
    rf"(?P<after>{_NUMBER})(?![\w.,-]*\d|[a-z]| *(?:{_OTHER_CURRENCY}|visas?|employees?)\b)"
    rf"|(?<![\w.,-])(?P<before>{_NUMBER}) *(?:{_AED}|budget|(?:for (?:the )?)?{_SCOPE})\b"
)
_HAVE = re.compile(rf"\b(?:i|we) have (?P<amount>{_NUMBER})\b(?! {_OTHER_CURRENCY}\b)")
_VISA = r"(?:(?:employee|employment|residence|residency|work|staff|manager|investor|partner|dependent|family) )?visas?"
_NONE = r"no|without|no need for|(?:don'?t|do not) (?:need|require)(?: any)?"
_COUNT = re.compile(
    rf"(?<![\w.,-])(?P<before>{_NUMBER}|a|an|{_NONE}) {_VISA}\b"
    rf"|\b{_VISA} *(?:for|count|needed|required|[:=]) *[:=]? *(?P<after>{_NUMBER})\b(?! (?:years?|months?))"
)
_RANGE = re.compile(rf"\b{_NUMBER} *(?:to|or|[-\u2013]) *{_NUMBER}\b")


def _number(value: str) -> int | None:
    if re.fullmatch(_NONE, value):
        return 0
    if value in {"a", "an"}:
        return 1
    scale = 1
    suffix = re.search(r"[km]$|thousand$|million$", value)
    if suffix:
        scale = 1000 if suffix[0] in {"k", "thousand"} else 1_000_000
        value = value[: suffix.start()].strip()
    if value[0].isdigit():
        digits = value.replace(",", "").replace(" ", "")
        if len(digits) > 14:
            return None
        amount = float(digits) * scale
        return int(amount) if amount.is_integer() else None
    total = 0
    for word in value.split():
        if word == "hundred":
            total *= 100
        elif word != "and":
            total += _VALUES[word]
    return total * scale


_T = TypeVar("_T")


def _only(values: Iterable[_T]) -> _T | None:
    distinct = set(values)
    return next(iter(distinct)) if len(distinct) == 1 else None


def _flag(text: str, phrase: str) -> bool | None:
    negative = r"\b(?:no|without|not|don'?t|do not|won't|never)(?: (?!and |but )[a-z]+){0,6} $"
    return _only(
        not re.search(negative, text[max(0, match.start() - 45) : match.start()])
        and not re.match(r" (?:is )?not (?:required|needed)", text[match.end() :])
        for match in re.finditer(rf"\b(?:{phrase})\b", text)
    )


def interpret(text: str) -> dict[str, str | int | bool]:
    """Suggest slots from one message. Omitted slots must remain open for review."""
    text = text.lower().replace("\u2019", "'").replace("é", "e")
    text = re.sub(r"\S+@\S+|https?://\S+", " ", text)
    text = re.sub(r"(?<=[a-z])[-\u2010\u2011](?=[a-z])", " ", text)
    text = " ".join(text.split())
    result: dict[str, str | int | bool] = {}
    sector = _industry(text)
    if sector:
        result.update(industry=sector, activity=_TRAINING[sector][0])

    amounts = [_number(m["after"] or m["before"]) for m in _MONEY.finditer(text)]
    amount = _only(amounts)
    if not amounts:
        # "I have 30k" can indicate a budget. A small count usually refers to people.
        amount = _only(_number(m["amount"]) for m in _HAVE.finditer(text))
        if amount is not None and amount < 1000:
            amount = None
    visa_range = False
    for match in _RANGE.finditer(text):
        if re.match(rf" {_VISA}\b", text[match.end() :]):
            visa_range = True
        else:
            amount = None
    if amount is not None and 0 < amount <= 1_000_000_000:
        result["budget_aed"] = amount
    count = _only(_number(m["after"] or m["before"]) for m in _COUNT.finditer(text))
    if count is not None and 0 <= count <= 100 and not visa_range:
        result["visa_count"] = count

    licence = bool(
        re.search(
            r"\b(?:licen[cs]e(?: fees?)? (?:only|budget)|(?:only|just) (?:for )?(?:the )?licen[cs]e|budget for (?:the )?licen[cs]e)\b",
            text,
        )
    )
    first_year = re.search(
        r"\b(?:first year|year one|all in|all inclusive|total budget|total cost|overall budget|including (?:the )?visas?)\b|(?:\d|aed|dirhams?|\dk) total\b",
        text,
    )
    if amount is not None and re.search(r"\bfor (?:the )?licen[cs]e\b", text):
        licence = True
    if licence != bool(first_year):
        result["budget_scope"] = "licence" if licence else "first_year"

    local = _flag(
        text,
        r"(?:mainland|onshore|local) (?:trade|trading|sales|operations?|presence|activities|shop|office)|(?:operate|sell|trade|work) (?:on |in )?(?:the )?(?:dubai )?(?:mainland|onshore)|sell locally",
    )
    office = _flag(
        text,
        r"(?:(?:physical|private|dedicated|real|virtual) )?office(?: space)?(?! (?:supplies|equipment|furniture))",
    )
    if local is not None:
        result["needs_local_trade"] = local
    if office is not None:
        result["needs_physical_office"] = office and "virtual office" not in text
    return result
