from decimal import Decimal

# Standard (paid tier) list price in USD per 1M tokens: (input, output).
# Free-tier calls cost nothing, but recording list price keeps prompt versions comparable.
# Unlisted models get cost_usd = None rather than a guess.
# TODO: confirm against https://ai.google.dev/gemini-api/docs/pricing once the key works.
PRICES_PER_MILLION: dict[str, tuple[Decimal, Decimal]] = {
    "gemini-3.8-flash": (Decimal("0.75"), Decimal("3.75")),
    "gemini-3.5-flash-lite": (Decimal("0.30"), Decimal("2.50")),
    "gemini-2.5-flash": (Decimal("0.30"), Decimal("2.50")),
    "gemini-2.5-flash-lite": (Decimal("0.10"), Decimal("0.40")),
}

_MILLION = Decimal(1_000_000)


def cost_usd(model: str, tokens_in: int | None, tokens_out: int | None) -> Decimal | None:
    price = PRICES_PER_MILLION.get(model.removeprefix("models/"))
    if price is None or tokens_in is None or tokens_out is None:
        return None
    return (tokens_in * price[0] + tokens_out * price[1]) / _MILLION
