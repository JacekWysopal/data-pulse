# Check-evaluation domain

## Purpose

The check-evaluation domain contains the pure policy that interprets measurements already obtained by the application service. It does not connect to a monitored database, build SQL, persist results, or send notifications.

Implementation: [`monitor/domain/check_evaluation.py`](../../monitor/domain/check_evaluation.py). The module uses only the Python standard library (`decimal.Decimal`) and does not import Django, models, or database drivers.

## Concepts and invariants

| Policy | Meaning | Boundary |
|---|---|---|
| Volume | A configured minimum row count is missed only when `row_count < min_row_count`. | Equality is OK. An unset minimum does not fail. |
| Freshness | A configured maximum age fails when the measured age is missing or greater than `max_age_hours`. | Equality is OK. `int`, `float`, and `Decimal` measurements are compared before conversion for display, preserving DBAPI numeric precision. |
| Combined volume/freshness | Either configured condition may fail the rule. | If both pass, the policy passes. |
| Custom SQL | No result row fails; false-like values fail. | Values include `False`, `0`, `'0'`, `'f'`, `'false'`, `'no'`, `'n'`, and `None`. Strings are normalized with `strip().lower()`. |

The two public predicates are `volume_rule_fails(...)` and `custom_sql_fails(...)`. They return a boolean only; they do not assign `RuleResult.Status` or construct result dictionaries.

## Boundary with application services

[`monitor/services.py`](../../monitor/services.py) remains responsible for provider-specific SQL, cursors, connection lifecycle, DB exceptions, sample-row queries, mapping a predicate result to `OK`/`FAIL`/`ERROR`, persistence, user scope, and notifications. `_check_custom_sql()` and `_check_volume_freshness()` call the pure predicates after their existing queries. The service result dictionary and public service entrypoints are unchanged.

The raw freshness measurement is passed to the predicate; the existing `last_record_age_hours` result field remains a float for display/storage compatibility. This avoids changing a just-over-threshold `Decimal` into an equal float before classification.

## Verification

- [`RuleEvaluationDomainTest`](../../monitor/tests.py) directly covers count/age boundaries, missing age, both conditions, unconfigured thresholds, missing SQL rows, false-like values, and truthy values.
- `CheckVolumeFreshnessTest.test_freshness_decimal_precision_is_preserved` verifies DBAPI numeric precision through the service boundary.
- `CheckVolumeFreshnessTest`, `CheckCustomSQLTest`, and the full `monitor` suite preserve provider, SQL, sampling, and error behavior using SQLite and test doubles rather than a real monitored database.
