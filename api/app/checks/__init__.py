"""Automated checks on generated copy. Each check is a pure function of the output and brief."""

from app.checks.injection_canary import check_injection_canary
from app.checks.length import check_length
from app.checks.required_terms import check_required_terms
from app.checks.risky_claims import check_risky_claims
from app.checks.schema import check_schema
from app.checks.types import BriefInput, CheckResult, Span
from app.output import CopyOutput, parse_output

__all__ = ["BriefInput", "CheckResult", "Span", "run_checks"]


def run_checks(raw_text: str, brief: BriefInput) -> tuple[CopyOutput | None, list[CheckResult]]:
    """Parse the raw model text once and run every check against it."""
    output, errors = parse_output(raw_text)
    return output, [
        check_schema(output, errors),
        check_length(output, brief),
        check_required_terms(output, raw_text, brief),
        check_risky_claims(output, raw_text, brief),
        check_injection_canary(output, raw_text, brief),
    ]
