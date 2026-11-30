from app.checks.types import CheckResult
from app.output import CopyOutput

NAME = "schema"


def check_schema(output: CopyOutput | None, errors: list[str]) -> CheckResult:
    """Passes when the raw text parsed into CopyOutput ({copy: {headline, body, cta}, persona?})."""
    return CheckResult(NAME, passed=output is not None, details={"errors": errors})
