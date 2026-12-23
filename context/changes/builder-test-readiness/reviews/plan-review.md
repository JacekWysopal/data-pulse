<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Builder Test Readiness

- **Plan**: `context/changes/builder-test-readiness/plan.md`
- **Mode**: Deep
- **Date**: 2026-11-24
- **Verdict**: SOUND after triage
- **Findings**: 1 critical, 3 warnings; all fixed in the plan

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | PASS |
| Plan Completeness | PASS |

## Grounding

Grounding: 6/6 planned paths accounted for (5 present, 1 intentionally new) ✓, 4/4 key symbols/call paths ✓, brief↔plan ✓; the scheduled call path is now correctly described.

## Findings

### F1 — Known-red baseline blocks green CI

- **Severity**: ❌ CRITICAL
- **Impact**: 🔬 HIGH — architectural stakes; resolve before relying on CI as a quality gate.
- **Dimension**: End-State Alignment
- **Location**: Phase 1 and Phase 2 success criteria
- **Detail**: The sanitized baseline ran 353 tests and ended with 15 failures, 1 error, and 1 skipped. The original Phase 1 was configuration-only, while later criteria required the full suite to pass. The known causes include stale required form/signup inputs, a test persisting an invalid empty-SQL Rule, outdated wizard expectations, and implicit timestamp ordering.
- **Fix**: Add bounded baseline-test repairs before CI verification; require the focused and full suite to pass without skipping or weakening assertions, and stop for re-triage on unexplained failures.
- **Decision**: FIXED — Phase 1 and the brief now include the known baseline repair before root-level CI.

### F2 — `Connection.masked_url` contract conflicts with the red baseline

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — a real tradeoff between connection-display utility and exposing non-password URL metadata.
- **Dimension**: Blind Spots
- **Location**: Phase 1; `monitor/models.py:70-80`
- **Detail**: `SplitResult._replace()` does not accept `password` as a field, so the exception path returns `***`. The existing test and docstring expect the password to be replaced while the username and host remain visible.
- **Fix A**: Rebuild the URL with only its password replaced; keep the existing assertion and ensure the original password never appears in the rendered value.
- **Decision**: FIXED via Fix A — the user approved the narrow correction, `monitor/models.py` is now in scope, and the plan records it as the sole behavior-change exception.

### F3 — Scheduled entrypoint was mislabeled

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — the correction is narrow and straightforward.
- **Dimension**: Architectural Fitness
- **Location**: Review Focus, Current State Analysis, Phase 2, Phase 3, and plan brief
- **Detail**: `monitor/management/commands/run_scheduled.py` selects enabled rules across users and calls `run_single_rule()` for each due rule. It does not call `run_all_checks()`; that is a separate unscoped service. The `run_checks_for_user()` docstring repeats the incorrect scheduler claim.
- **Fix**: Describe the real `run_scheduled` → `run_single_rule` path, keep it global, describe `run_all_checks()` separately, and correct the stale service docstring in Phase 3 without changing runtime behavior.
- **Decision**: FIXED — the plan and brief now specify the correct path and include the docstring correction in scope.

### F4 — Result ownership alone does not prove connection isolation

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — a small test-contract clarification.
- **Dimension**: Blind Spots
- **Location**: Phase 2 `RunChecksForUserIsolationTest`
- **Detail**: Asserting that only A receives a `RuleResult` would not prove that B's connection was never opened or B's rule never evaluated.
- **Fix**: Use distinct synthetic connection markers, mock `_open_conn` and `_check_rule`, and assert that only A's connection and rule reach those calls.
- **Decision**: FIXED — the Phase 2 contract now includes those mock-call assertions and continues to prohibit real URLs or database access.
