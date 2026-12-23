"""Pure policy predicates for evaluating already-measured rule values.

This module deliberately has no Django, database-driver, or I/O dependencies.
"""

from decimal import Decimal


def volume_rule_fails(
    *,
    row_count: int,
    min_row_count: int | None,
    age_hours: int | float | Decimal | None,
    max_age_hours: int | None,
) -> bool:
    """Return whether a configured volume or freshness threshold is missed."""
    if min_row_count is not None and row_count < min_row_count:
        return True
    if max_age_hours is not None and (
        age_hours is None or age_hours > max_age_hours
    ):
        return True
    return False


def custom_sql_fails(*, has_row: bool, value: object | None) -> bool:
    """Return whether a custom-SQL result is absent or false-like."""
    if not has_row:
        return True

    normalized_value = value.strip().lower() if isinstance(value, str) else value
    return normalized_value in {False, 0, '0', 'f', 'false', 'no', 'n', None}
