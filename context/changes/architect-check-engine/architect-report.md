# Architect Report — S-32: Check Evaluation Boundary

**Status:** implemented and merged. Implementation commit `eb06b7b`, merged to `master` in `c2d87a8` (repo `JacekWysopal/data-pulse`). This report covers the implemented boundary and verified test evidence.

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
3. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py test monitor --parallel 4 --verbosity=1` — 370 tests ran, `OK (skipped=1)`.
4. GitHub Actions CI on PR #1 (`52390562037`) — success; implementation commit `eb06b7b` included in merged `master` via `c2d87a8`.

## Revision and verification limits

The implementation commit is `eb06b7b` (merged into `master` via `c2d87a8`, PR #1); this report was updated in `92d9549` to record the actual implementation SHA and current test evidence. Local checks and GitHub Actions CI are verified; CI PR #1 (`52390562037`) ran on PR head `11a12b6`, which contains `eb06b7b`. Independent human code review was completed on 2026-12-31 ([issue #12 comment](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391); verdict APPROVE WITH MINOR COMMENTS — documentation-only findings addressed in a follow-up commit).
