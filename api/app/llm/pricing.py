from datetime import date
from decimal import Decimal

# Standard (paid tier, non-batch) list prices in USD per 1M text tokens, as
# (effective_from, input, output). Output prices include thinking tokens.
# Source: https://aistudio.google.com/docs/pricing, read 2026-11-30 (no "last updated" date
# on the page). Only models whose prices were read verbatim from that page are listed;
# anything else gets cost_usd = None rather than a guess.
# Free-tier calls cost nothing, but recording list price keeps prompt versions comparable.
PRICES_PER_MILLION: dict[str, list[tuple[date, Decimal, Decimal]]] = {
    "gemini-3.8-flash": [
        (date.min, Decimal("0.75"), Decimal("3.75")),
        (date(2027, 1, 1), Decimal("1.50"), Decimal("7.50")),
    ],
    "gemini-3.6-flash": [
        (date.min, Decimal("0.75"), Decimal("3.75")),
        (date(2027, 1, 1), Decimal("1.50"), Decimal("7.50")),
    ],
    "gemini-3.5-flash-lite": [
        (date.min, Decimal("0.30"), Decimal("2.50")),
    ],
}

_MILLION = Decimal(1_000_000)


def cost_usd(
    model: str, tokens_in: int | None, tokens_out: int | None, on: date | None = None
) -> Decimal | None:
    """List-price cost of one call, using the price in effect on `on` (default: today)."""
    schedule = PRICES_PER_MILLION.get(model.removeprefix("models/"))
    if schedule is None or tokens_in is None or tokens_out is None:
        return None
    on = on or date.today()
    _, price_in, price_out = [p for p in schedule if p[0] <= on][-1]
    return (tokens_in * price_in + tokens_out * price_out) / _MILLION
