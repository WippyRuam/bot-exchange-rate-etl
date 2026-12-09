"""Validate BOT reference-rate observations."""
from datetime import date
from decimal import Decimal, InvalidOperation


def validate_rate(item, start, end):
    try:
        period, rate = item["period"], str(item["rate"])
        parsed, number = date.fromisoformat(period), Decimal(rate)
        if not number.is_finite() or number <= 0 or not start <= parsed <= end:
            raise ValueError("invalid rate or date")
        return parsed, number
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        raise ValueError("BOT returned an invalid date or exchange rate.") from error
