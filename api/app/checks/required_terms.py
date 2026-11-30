from app.checks.types import BriefInput, CheckResult, copy_fields, term_pattern
from app.output import CopyOutput

NAME = "required_terms"


def check_required_terms(
    output: CopyOutput | None, raw_text: str, brief: BriefInput
) -> CheckResult:
    """Every required term must appear somewhere in the copy (headline, body or CTA).

    Matching is case-insensitive and whole-word, with a possessive allowed: for "Nike",
    "Nike's" passes but "Nikes" does not. The persona doesn't count, since customers never
    see it. A missing term has nothing to mark, so it is reported in details, not as a span.
    """
    fields = copy_fields(output, raw_text)
    missing = [
        term
        for term in brief.required_terms
        if not any(term_pattern(term).search(f.text) for f in fields)
    ]
    return CheckResult(NAME, passed=not missing, details={"missing": missing})
