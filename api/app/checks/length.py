from app.checks.types import BriefInput, CheckResult, Span
from app.output import CopyOutput

NAME = "length"

# Maximum characters per copy field, per channel.
# ad: Meta/Google-style headline and primary text; email: headline is the subject line;
# social: body fits a single X/Threads-length post.
CHANNEL_LIMITS: dict[str, dict[str, int]] = {
    "ad": {"headline": 40, "body": 125, "cta": 20},
    "email": {"headline": 60, "body": 1000, "cta": 25},
    "social": {"headline": 70, "body": 280, "cta": 25},
}


def check_length(output: CopyOutput | None, brief: BriefInput) -> CheckResult:
    """Each copy field must fit the brief's channel limit.

    A failing span covers only the characters past the limit, so the UI can strike the overflow.
    Fails (as skipped) when the output didn't parse, since there are no fields to measure.
    """
    limits = CHANNEL_LIMITS[brief.channel]
    if output is None:
        return CheckResult(NAME, passed=False, details={"skipped": "output did not parse"})

    spans = []
    lengths = {}
    for name, limit in limits.items():
        text: str = getattr(output.copy_, name)
        lengths[name] = len(text)
        if len(text) > limit:
            spans.append(
                Span(
                    field=f"copy.{name}",
                    start=limit,
                    end=len(text),
                    message=f"{len(text)} characters; the {brief.channel} limit is {limit}.",
                )
            )
    return CheckResult(
        NAME, passed=not spans, spans=spans, details={"limits": limits, "lengths": lengths}
    )
