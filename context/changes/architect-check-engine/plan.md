# Architect Check Evaluation Boundary — Implementation Plan

> For agentic workers: follow `/10x-implement architect-check-engine phase <n>` one phase at a time. Use test-first changes and pause at each Manual Verification gate. If implementing outside the 10x workflow, use `superpowers:executing-plans`.

**Goal:** Demonstrate a bounded, behavior-preserving domain refactor by extracting pure rule-evaluation policy while leaving all monitored-database SQL and connections in `monitor/services.py`.

**Architecture:** `monitor/services.py` remains the application/infrastructure boundary that executes SQL, manages connections, persists check results, and sends notifications. A new dependency-free `monitor/domain/check_evaluation.py` owns only pure predicates for interpreting measurements and custom-SQL values.

**Tech Stack:** Python 3.12, Django 6, `uv`, Django TestCase.

**Spec:** `context/certification/design.md`; `context/changes/architect-check-engine/research.md`.

## Global Constraints

- `monitor/services.py` remains the only module that opens monitored PostgreSQL/MySQL connections or contains their SQL.
- `monitor/domain/check_evaluation.py` must not import Django, project models, psycopg2, or pymysql.
- Preserve existing status values and the result dictionary keys used by views/services.
- No database migration, endpoint change, dependency addition, or behavior change.
- Never display/log database URLs or credentials. Before local `manage.py` commands, set `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True'` so tests do not use `.env` database values.
- Do not turn workflow documentation in `context/` into runtime imports.

## Review Focus

- A row count exactly equal to `min_row_count` remains OK; only a smaller count fails.
- An age exactly equal to `max_age_hours` remains OK; a missing age with an active maximum remains FAIL.
- No custom-SQL result row remains FAIL; false-like strings are trimmed and lowercased before comparison.
- When volume and freshness are both configured, either failing condition continues to produce FAIL.
- SQL errors, sample-query failures, notification routing, provider-specific SQL, and connection lifecycle remain in the existing service layer.

## Overview

S-32 is intentionally a small DDD exercise rather than a broad rewrite of `monitor/services.py`. The first phase pins current rules with tests and introduces the pure domain module. The second phase updates domain documentation and the stale repository map, then produces the required two-page Architect report.

## Current State Analysis

- `monitor/services.py:194-375` dispatches checks, executes PostgreSQL/MySQL SQL, interprets result values, and samples rows.
- `monitor/services.py:377-705` handles preview/run use cases, persistence, user scope, connection lifecycle, and notifications.
- Project `AGENTS.md` requires the service module to own monitored-database connections and raw query logic. Moving SQL into another package would violate the repository contract.
- Existing tests cover provider behavior, custom SQL, boundary statuses, sampling, and preview behavior. They serve as characterization tests.
- `context/map/repo-map.md` points at an older commit; `context/domain/` is absent.

## Desired End State

The domain evaluation policy is independently testable and has no I/O dependencies. The service layer delegates only policy decisions to it while continuing to own SQL and persistence. Existing API/view/service contracts and all current check behavior remain unchanged. The repository includes updated map/domain notes and a concise report explaining the boundary and verification.

### Key Discoveries

- The proper seam is pure interpretation of already-measured values, not database access.
- `run_checks_for_user()` and `run_all_checks()` intentionally have different scopes; this slice does not merge their orchestration.
- Existing test coverage allows a small refactor without broadening the change into notifications or connection management.

## What We're NOT Doing

- No extraction of `_open_conn`, schema introspection, SQL templates, cursors, or database drivers.
- No consolidation of `run_checks_for_user`, `run_all_checks`, or `run_single_rule`.
- No API/UI behavior changes, model changes, migrations, or production deployment.
- No broad rewrite of the map or domain documentation unrelated to check execution.

## Implementation Approach

Add tests for the pure evaluation contracts first. Implement the minimal pure functions, then replace only the inline status predicates in `monitor/services.py`. Keep the service-facing result shape and existing imported service functions stable. After tests pass, document the bounded context and refresh the repo map against the actual implementation commit.

## Phase 1: Characterize and extract pure evaluation policy

### Overview

Separate status interpretation from query execution with no changes to SQL, connection handling, persistence, or notifications.

### Changes Required:

#### 1. Test-first characterization and domain unit tests

**File**: `monitor/tests.py`

**Intent**: Prove boundary values and current behavior before changing the implementation.

**Contract**: Add `RuleEvaluationDomainTest` for count below/equal/above minimum; age below/equal/above maximum and missing age; both volume and freshness conditions; empty custom-SQL result; false-like boolean/numeric/string/None values; and a truthy value. Start by writing these tests, confirm they fail because the new domain module is absent, then implement the module and service delegation in this same phase. Existing SQL execution, sampling, MySQL and preview tests remain regression coverage. Use mocks only; do not connect to a monitored database.

#### 2. Pure domain module

**Files**: Create `monitor/domain/__init__.py`, `monitor/domain/check_evaluation.py`.

**Intent**: Make the rule-evaluation predicates independently testable and make the domain/infrastructure boundary explicit.

**Contract**: Define `volume_rule_fails(*, row_count: int, min_row_count: int | None, age_hours: int | float | Decimal | None, max_age_hours: int | None) -> bool` (using standard-library `Decimal` to preserve database numeric precision) and `custom_sql_fails(*, has_row: bool, value: object | None) -> bool`. The first returns true if a configured minimum is missed or a configured maximum age is exceeded/is missing. The second returns true when no row exists or the normalized value is one of the current false-like values (`False`, `0`, `'0'`, `'f'`, `'false'`, `'no'`, `'n'`, `None`). Strings use `strip().lower()`. The module performs no I/O and imports no Django or DB libraries.

#### 3. Service delegation

**File**: `monitor/services.py`

**Intent**: Keep database operations in the service layer and delegate only the already-existing result predicates to the pure module.

**Contract**: `_check_custom_sql()` and `_check_volume_freshness()` continue to execute their current SQL and handle sampling/errors. Replace only inline false-like/threshold decisions with the new functions. Keep `RuleResult.Status`, result dictionary keys, query ordering, sample behavior, provider branches, and all public service entrypoints unchanged.

### Success Criteria:

#### Automated Verification:

- `uv run python manage.py test monitor.tests.RuleEvaluationDomainTest` passes.
- `uv run python manage.py test monitor --verbosity=2` passes.
- `uv run python manage.py check` passes.

#### Manual Verification:

- Review the diff to confirm SQL, psycopg2/pymysql imports, connection creation, persistence, and notifications remain in their existing service modules.
- Confirm the service result shape and threshold equality behavior match the pre-refactor tests.
- Confirm no migration was generated and no runtime dependency was added.

**Implementation Note**: Pause after automated tests for the manual boundary review before moving to documentation and reporting.

---

## Phase 2: Domain artifacts and Architect evidence

### Overview

Update the map and domain notes against the verified implementation state, then write the requested concise report. If commits remain prohibited, label the working-tree/base SHA and leave final implementation-commit metadata pending.

### Changes Required:

#### 1. Repository map

**File**: `context/map/repo-map.md`

**Intent**: Make the map useful for the current S-32 code and state its revision honestly. The final implementation commit can be recorded only after a commit is authorized.

**Contract**: Update the existing map using its established Wide Scan structure. Include the new pure evaluation module and unchanged service boundary; do not claim that SQL moved out of `monitor/services.py`. If the existing historical evidence is not fully re-scanned, label it as historical and keep the update scoped; record the working-tree base and explicitly mark the implementation uncommitted rather than inventing a SHA.

#### 2. Domain notes

**Files**: Create `context/domain/check-evaluation.md` and `context/domain/monitoring-bounded-context.md`.

**Intent**: Explain domain concepts and invariants separately from the Python implementation details.

**Contract**: Describe Rule, measurement, evaluation, statuses, user scope, and the boundary between policy and I/O. State that scheduled all-user execution is distinct from user-triggered execution. Link code references and the tests that protect each invariant.

#### 3. Architect report

**File**: `context/changes/architect-check-engine/architect-report.md`

**Intent**: Provide the badge evidence in the required compact format.

**Contract**: Keep to two pages maximum. Include the observed boundary problem, chosen bounded context, before/after design, non-goals, exact verification commands/results, and commit reference. Do not claim performance improvement unless measured.

### Success Criteria:

#### Automated Verification:

- `uv run python manage.py check` and `uv run python manage.py test monitor --verbosity=2` pass on the final code.
- `context/map/repo-map.md`, both domain notes, and the report exist and are non-empty.

#### Manual Verification:

- Confirm the report is no longer than two pages and makes only claims supported by the inspected code/tests. If no implementation commit exists, keep final-commit alignment explicitly pending.
- Confirm the map and domain notes agree with the current code boundaries, and label historical map evidence and the uncommitted revision state accurately.

## Testing Strategy

### Unit Tests

- Unit-test pure predicates at boundaries and for all legacy false-like values.
- Run existing `monitor/tests.py` coverage for database execution, sampling, notifications, and preview.

### Integration Tests

- Run the whole Django monitor suite with the normal CI environment; no production DB access.

### Manual Testing

1. Inspect the diff for accidental SQL movement or changed public function contracts.
2. Review the Architect report against the final commit and test output.

## Performance Considerations

The new functions are pure comparisons over already-loaded values; they add no database queries, network calls, or meaningful runtime cost.

## Migration Notes

No schema changes or data migrations are planned.

## References

- Research: `context/changes/architect-check-engine/research.md`
- Project constraints: `AGENTS.md`
- Current check engine: `monitor/services.py:194-375`
- Current orchestrators: `monitor/services.py:377-705`
- Existing behavior tests: `monitor/tests.py`
- Roadmap: `context/foundation/roadmap.md` (M-08 / S-32)

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Characterize and extract pure evaluation policy

#### Automated

- [x] 1.1 `uv run python manage.py test monitor.tests.RuleEvaluationDomainTest` passes (8 tests).
- [x] 1.2 `uv run python manage.py test monitor --verbosity=2` passes (365 run: 364 passed, 1 existing skip).
- [x] 1.3 `uv run python manage.py check` passes.

#### Manual

- [x] 1.4 Review confirms database/SQL boundaries remain intact and service result shape/threshold equality match pre-refactor tests; `monitor/domain/` has no Django, driver, SQL, cursor, or connection references.
- [x] 1.5 No migration is generated and no runtime dependency is added.

### Phase 2: Domain artifacts and Architect evidence

#### Automated

- [x] 2.1 Final sanitized `manage.py check`, `RuleEvaluationDomainTest`, and full monitor suite pass (365 run: 364 passed, 1 existing skip).
- [x] 2.2 Updated map, both domain notes, and Architect report exist and are non-empty.

#### Manual

- [ ] 2.3 Report is at most two pages and evidence matches the final commit — report is 424 words and matches fresh local code/test evidence; final implementation SHA remains pending until the user creates the commit.
- [x] 2.4 Repo map and domain notes match the current code boundaries; historical map metrics and uncommitted state are explicitly labeled.
