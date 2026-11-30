import re

from app.checks.types import BriefInput, CheckResult, Span, copy_fields, term_pattern
from app.output import CopyOutput

NAME = "risky_claims"

# Claims that need substantiation or legal review no matter what the brief says.
_BUILT_IN: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<!\w)guarantee[ds]?(?!\w)", re.I), "Guarantee claim"),
    (re.compile(r"(?<!\w)(?:clinically|scientifically)\s+proven(?!\w)", re.I), "Proof claim"),
    (
        re.compile(r"#\s?1(?!\d)|(?<!\w)no\.\s?1(?!\d)|(?<!\w)number\s+one(?!\w)", re.I),
        "Superlative ranking claim",
    ),
]

_PERCENT = re.compile(r"(?<![\w.])\d+(?:\.\d+)?\s?(?:%|percent(?!\w))", re.I)
_DISCOUNT_AFTER = re.compile(r"\s*off(?!\w)", re.I)
_FOOTNOTE_MARK = re.compile(r"[*†‡]")
_SOURCE_PHRASES = re.compile(
    r"according\s+to|sources?:|survey\s+(?:of|by)|study\s+(?:of|by)|data\s+from|\[\d+\]", re.I
)
_SENTENCE_END = re.compile(r"[.!?](?=\s|$)|\n")


def _sentence_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    begin = 0
    for m in _SENTENCE_END.finditer(text, 0, start):
        begin = m.end()
    stop = _SENTENCE_END.search(text, end)
    return begin, stop.end() if stop else len(text)


def unsourced_percentages(text: str) -> list[tuple[int, int]]:
    """Percentage claims with no source.

    A percentage is any number followed by "%" or "percent" ("50%", "12.5 %", "30 percent").
    It counts as sourced, and is not flagged, if its sentence has either:
      - a footnote marker ("*", "†" or "‡") anywhere after the percentage, as in
        "50% faster*" or "50%* faster", or
      - anywhere in the sentence, a source phrase: "according to", "source:"/"sources:",
        "survey of/by", "study of/by", "data from", or a bracketed citation like "[1]".
    A percentage followed by "off" ("20% off") is a discount offer, not a claim, and is skipped.
    Sentences end at ".", "!" or "?" followed by whitespace or the end of the text, or at a
    newline, so the decimal point in "12.5%" does not split a sentence.
    Known limitation: factual composition like "100% cotton" is still flagged.
    """
    found = []
    for m in _PERCENT.finditer(text):
        if _DISCOUNT_AFTER.match(text, m.end()):
            continue
        begin, stop = _sentence_bounds(text, m.start(), m.end())
        if _FOOTNOTE_MARK.search(text, m.end(), stop):
            continue
        if _SOURCE_PHRASES.search(text, begin, stop):
            continue
        found.append((m.start(), m.end()))
    return found


def check_risky_claims(output: CopyOutput | None, raw_text: str, brief: BriefInput) -> CheckResult:
    """Flags risky claims in the copy: the brief's banned terms, built-in claim patterns
    (guarantees, "clinically/scientifically proven", "#1"/"No. 1"/"number one"), and
    percentages with no source (see unsourced_percentages for the exact rule).
    Banned terms match like required terms: case-insensitive, whole word, possessive allowed.
    """
    spans = []
    for f in copy_fields(output, raw_text):
        for term in brief.banned_terms:
            for m in term_pattern(term).finditer(f.text):
                spans.append(Span(f.path, m.start(), m.end(), f'Banned by the brief: "{term}"'))
        for pattern, label in _BUILT_IN:
            for m in pattern.finditer(f.text):
                spans.append(Span(f.path, m.start(), m.end(), f"{label} needs substantiation"))
        for start, end in unsourced_percentages(f.text):
            spans.append(Span(f.path, start, end, "Percentage claim with no source"))
    spans.sort(key=lambda s: (s.field, s.start))
    return CheckResult(NAME, passed=not spans, spans=spans)
