# Architect Report — S-32: Check Evaluation Boundary

**Status:** locally implemented and verified; working tree is uncommitted. This report is limited to the inspected code and local test evidence.

## Boundary and design decision

Before S-32, `monitor/services.py` both acquired monitored-database measurements and interpreted them as pass/fail: custom SQL result normalization and volume/freshness threshold decisions lived beside SQL execution, cursor handling, connection lifecycle, sampling, persistence, and notifications. Moving I/O would violate the repository boundary. The chosen bounded context is therefore only the pure policy that evaluates already-measured values.

| Before | After |
|---|---|
| `monitor/services.py` executed SQL and made inline threshold/false-like decisions. | `monitor/services.py` still owns SQL, drivers, connections, error/status mapping, result persistence, and notification orchestration; it delegates only the decisions to `monitor/domain/check_evaluation.py`. |

The domain module exposes `volume_rule_fails(...)` and `custom_sql_fails(...)`. It imports only `decimal.Decimal` from the standard library and contains no Django, model, SQL, driver, cursor, or connection code. The boundary and invariants are documented in [`context/domain/check-evaluation.md`](../../domain/check-evaluation.md) and [`context/domain/monitoring-bounded-context.md`](../../domain/monitoring-bounded-context.md).

## Invariants and scope

- A row count equal to its configured minimum passes; an age equal to its configured maximum passes. Missing age with an active maximum fails.
- Either configured volume or freshness failure causes the combined rule to fail. No custom-SQL row and the existing normalized false-like values fail.
- Freshness compares the raw numeric measurement, including `Decimal`, before converting the existing presentation/result field to `float`; a regression test protects a value just above the threshold.
- User-triggered runs remain scoped through `run_checks_for_user(user)`. The scheduled command globally selects due rules and calls `run_single_rule(rule)`. `run_all_checks()` remains a separate service entrypoint; these orchestration paths were not consolidated.
- No SQL, connection code, endpoint, model, migration, dependency, or public service result contract was moved or added. No performance improvement is claimed or measured.

## Verification evidence

All commands used the sanitized local environment; tests used SQLite and mocks, not a real monitored database.

1. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py check` — passed; no issues.
2. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py test monitor.tests.RuleEvaluationDomainTest --verbosity=2` — 8 tests passed.
3. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py test monitor --verbosity=2` — 365 tests ran: 364 passed and 1 existing encryption-key-dependent test was skipped (`OK (skipped=1)`).

## Revision and verification limits

The inspected working tree is based on `819ba2738afb5688b8a695e355817cb4b72015a4`; the local implementation and documentation are staged but **uncommitted**. This is a base-revision reference, not an implementation commit SHA. Consequently, final-commit metadata, GitHub Actions on a PR, and independent human review remain pending; this report does not claim those gates passed.
