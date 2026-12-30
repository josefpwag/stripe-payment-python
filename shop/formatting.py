from decimal import Decimal

from .catalog import CURRENCY


def format_amount(amount: int, currency: str) -> str:
    if currency.lower() != CURRENCY:
        raise ValueError(f"Unsupported currency: {currency}")

    return f"S${Decimal(amount) / 100:,.2f}"
