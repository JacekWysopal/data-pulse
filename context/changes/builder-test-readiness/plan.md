# Builder Test Readiness — Implementation Plan

> For agentic workers: follow `/10x-implement builder-test-readiness phase <n>` one phase at a time. Use test-first changes and pause at each Manual Verification gate. If implementing outside the 10x workflow, use `superpowers:executing-plans`.

**Goal:** Make the Builder evidence reliable by fixing the test CI path, pinning its actions, testing user-scoped rule execution, and aligning project documentation with the current application.

**Architecture:** Keep Django behavior unchanged unless a new regression test exposes a real defect. Use the existing `monitor/services.py` boundary for check execution; CI runs from the repository root with the existing Python 3.12 stack.

**Tech Stack:** Python 3.12, Django 6, `uv`, GitHub Actions, SQLite test database.

**Spec:** `context/certification/design.md`; `context/changes/builder-test-readiness/research.md`.

## Global Constraints

- Never display or log `DATABASE_URL` or `MONITORED_DATABASE_URL`; do not read `.env` into chat or evidence.
- Keep raw SQL and monitored-database connections in `monitor/services.py`; do not add query code to views/forms.
- Do not add a database migration or change other product behavior as part of test hardening. The sole approved exception is the narrow `Connection.masked_url` correction in Phase 1.
- Before every local `manage.py` command below, set `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True'`; then run it with `uv`. This mirrors CI and prevents local `.env` database values from being used.
- Pin GitHub third-party actions to full commit SHAs with release tags in comments.
- `context/` is workflow/documentation context, not Django runtime configuration.

## Review Focus

- A manual run initiated by User A must never process User B's rules or connections.
- The scheduled management command `run_scheduled` remains global: it selects enabled rules across users and calls `run_single_rule(rule)` for each due rule. `run_all_checks()` is a separate unscoped service, not the scheduler entrypoint.
- Existing URL-level IDOR protection remains intact for rules, connections, history, schema endpoints, and APIs.
- CI must run from the checked-out repository root; no local SQLite or environment secrets may be required.
- Product documentation must distinguish the application database from the externally monitored database and must not claim that authentication is absent.

## Overview

S-31 is a Builder-focused baseline slice, not a product feature. The sanitized local monitor-test baseline is already red, so Phase 1 first repairs the confirmed stale test setup and expectations; only then does it repair root-level CI. Phase 2 adds the user-scoped regression test, and Phase 3 aligns documentation after behavior is verified. Existing isolation code is retained unless the tests prove it is incorrect.

## Current State Analysis

- The sanitized local baseline reports 353 tests, 15 failures, 1 error, and 1 skipped. Known causes include stale form/signup fixtures, an empty-SQL test that violates a model constraint, obsolete wizard expectations, implicit timestamp ordering, and `Connection.masked_url` failing its existing test/docstring contract; Phase 1 corrects the latter under approved Fix A.
- The repository root contains `manage.py`, `requirements.txt`, and `monitor/`; `.github/workflows/ci.yml` nevertheless sets `working-directory: data-pulse` for install and test steps.
- `monitor/views.py:79` passes `request.user` to `run_checks_for_user()`; `monitor/services.py:507-520` filters rules by that user.
- `monitor/tests.py:934` has `RunChecksViewTest`, but the run-all test only checks that the mock was called, not that the authenticated user was passed. Existing `PerUserIsolationTest` and `UserIsolationTest` cover several IDOR/API paths.
- `context/foundation/prd.md` and `tech-stack.md` describe an earlier MVP and contradict the current Django/auth/multi-tenant code. `README.md` is empty and `context/foundation/test-plan.md` is absent.
- `monitor/management/commands/run_scheduled.py:18-37` selects enabled rules across users and invokes `run_single_rule(rule)` for matching schedules; the `run_checks_for_user()` docstring incorrectly says this command calls `run_all_checks()`.

## Desired End State

The GitHub CI job runs from the repository root with immutable action references. A regression test proves `run_checks_for_user(A)` persists results only for A's rules, and the view test verifies it passes A. The README, PRD, tech-stack, and test plan describe the current two-database, authenticated application and its isolation risks without containing secret values.

### Key Discoveries

- Ownership checks already exist in `monitor/views.py` and `monitor/services.py`; this slice strengthens evidence rather than rewriting authorization.
- The `run_scheduled` command globally selects enabled rules and invokes `run_single_rule()` for due rules. `run_all_checks()` is a separate unscoped service, not the scheduled entrypoint.
- The `working-directory: data-pulse` setting is inconsistent with the checked-out repository layout.

## What We're NOT Doing

- No new user-facing feature, model field, migration, or authentication redesign.
- No changes to production connection configuration or deployment settings.
- No attempt to run tests against a real monitored database.
- No broad rewrite of `prd.md`; retain valid product decisions while replacing stale current-state statements.

## Implementation Approach

Work in three independently gated phases: (1) repair the known red test baseline and then fix and prove root-level CI, (2) add and run the focused user-isolation regression tests, and (3) align documentation only after the tests describe verified behavior. Do not begin Phase 2 until the full local suite passes. If an unexplained failure appears, stop and re-triage rather than skipping or weakening tests.

## Phase 1: Repair the known baseline and fix CI from the repository root

### Overview

The sanitized local baseline currently reports 353 tests, 15 failures, 1 error, and 1 skipped. Before CI can provide a meaningful green signal, correct the confirmed stale test setup and expectations, make timestamp-based assertions deterministic, and apply the approved Fix A correction to `Connection.masked_url`. Do not skip tests or weaken assertions.

### Changes Required:

#### 1. Reconcile the known baseline tests and correct URL masking

**Files**: `monitor/tests.py`, `monitor/models.py`

**Intent**: Restore meaningful tests for the current form, signup, model-constraint, rule-creation, and connection-display contracts, with only the approved narrow correction to `Connection.masked_url`.

**Contract**:
- Include required `connection` and `severity` values in valid `RuleForm` cases and form POSTs; include `email` in the valid signup POST. For negative cases, satisfy unrelated required fields so the intended validation is exercised.
- Update `test_empty_sql_error` to test the service's empty-SQL handling without saving a `Rule` that violates `rule_has_at_least_one_condition`.
- Replace obsolete create-page wizard markup expectations with assertions for the current single-page rule form; do not reintroduce the wizard.
- Set explicit, distinct `checked_at` values in the `last_result` ordering test rather than relying on wall-clock timestamp resolution.
- Fix `Connection.masked_url` to replace only the URL password with `***`, preserving username and host as asserted by the existing test; ensure the original password never appears in the rendered value.

#### 2. GitHub Actions test workflow

**File**: `.github/workflows/ci.yml`

**Intent**: Make the existing CI job run from the actual repository root and satisfy the action-pinning rule.

**Contract**: Remove the two `working-directory: data-pulse` settings. Keep Python 3.12, install from root `requirements.txt`, and run `python manage.py test monitor --verbosity=2`. Pin `actions/checkout` and `actions/setup-python` to full SHAs from their official release repositories, retaining release-tag comments. Use read-only repository permissions. Do not change the test command, add product features, or add migrations in this phase; the only approved behavior correction is the `Connection.masked_url` fix above.

### Success Criteria:

#### Automated Verification:

- `uv run python manage.py test monitor.tests.ConnectionModelTest monitor.tests.RuleModelTest monitor.tests.CheckCustomSQLTest monitor.tests.RuleFormTest monitor.tests.RuleFormScheduleTest monitor.tests.RuleFormNotifyOnFailTest monitor.tests.SignupViewTest monitor.tests.RuleWizardUITest` passes after the approved `masked_url` correction.
- `uv run python manage.py test monitor --verbosity=2` passes.
- `! grep -q 'working-directory: data-pulse' .github/workflows/ci.yml` succeeds.
- `git diff --check` passes for the Phase 1 changes.

#### Manual Verification:

- Review confirms both third-party actions use full SHAs with release comments and CI has read-only repository permissions.
- A PR run checks out the repository root, installs dependencies, and completes the monitor test suite. If unexplained failures remain, stop and re-triage before Phase 2.

**Implementation Note**: First reconcile the known baseline, then repair CI. Do not add the new user-isolation tests from Phase 2 here. Do not proceed to Phase 2 until the full suite passes locally. The GitHub PR run remains a manual gate and cannot be replaced by local verification.

---

## Phase 2: Protect user-scoped check execution

### Overview

After the repaired CI has a known baseline, strengthen the existing per-user run contract without changing production behavior.

### Changes Required:

#### 1. User-scoped run regression tests

**File**: `monitor/tests.py`

**Intent**: Lock the existing ownership contract so future refactors cannot broaden a user-triggered run.

**Contract**: Strengthen `RunChecksViewTest` to assert `run_checks_for_user` was called with `self.user`. Add `RunChecksForUserIsolationTest` with users A and B and rules for both; invoke the service for A and assert only A's rule receives a `RuleResult`. Use two distinct synthetic connection markers; patch `_open_conn` and `_check_rule`; assert only A's connection/rule reaches those mocks and B's reaches neither. Do not use real URLs or databases. Preserve the all-user scheduled command: `run_scheduled` selects due rules across users and invokes `run_single_rule()` for each; do not scope it to the triggering user.

### Success Criteria:

#### Automated Verification:

- `uv run python manage.py check` passes.
- `uv run python manage.py test monitor.tests.RunChecksViewTest monitor.tests.RunChecksForUserIsolationTest` passes.
- `uv run python manage.py test monitor --verbosity=2` passes.

#### Manual Verification:

- The GitHub Actions test workflow passes on a PR with the new isolation tests included.

**Implementation Note**: Do not proceed to documentation until the full test suite passes locally and in CI.

## Phase 3: Builder documentation alignment

### Overview

Write the test plan and update the project-facing documentation based on behavior verified in Phases 1 and 2.

### Changes Required:

#### 1. Test plan

**File**: `context/foundation/test-plan.md`

**Intent**: Record the most important quality risk, test coverage, and manual verification for the current application.

**Contract**: Include user-isolation scenarios for rules, connections, history/results, schema endpoints, and user-triggered check runs. Mark existing tests versus tests added in Phase 2. Document the scheduled path accurately: `run_scheduled` selects due rules across users and invokes `run_single_rule()`; describe `run_all_checks()` separately as an unscoped service, not the scheduler entrypoint. Include commands and state that the monitored DB is mocked/not contacted by the standard test suite.

#### 2. Current product and stack description

**Files**: `context/foundation/prd.md`, `context/foundation/tech-stack.md`

**Intent**: Remove contradictions with the implemented Django application while preserving still-valid product requirements and decisions.

**Contract**: Update current-state, access-control, scope, and architecture statements to reflect Django, registration/login, per-user Rules/Connections, app DB versus external monitored DB, PostgreSQL/MySQL monitoring, and scheduled execution. Set stack metadata to reflect authentication and scheduled jobs. Do not label the in-app product as AI-powered solely because repository CI uses AI review.

#### 3. Project README

**File**: `README.md`

**Intent**: Give a reviewer a usable project entry point.

**Contract**: Add a concise product overview, stack, local setup/test commands, two-database architecture explanation, and deployment section. Add a public URL only after the owner confirms it is current. No real secrets or connection strings.

#### 4. Correct the check-execution service docstring

**File**: `monitor/services.py`

**Intent**: Remove the stale scheduler claim from the `run_checks_for_user()` docstring.

**Contract**: State that UI/API-triggered runs use `run_checks_for_user(user)`, while `run_scheduled` selects due rules across users and invokes `run_single_rule(rule)`; describe `run_all_checks()` as a separate unscoped service. Do not change runtime behavior.

### Success Criteria:

#### Automated Verification:

- `test -s context/foundation/test-plan.md && test -s README.md` succeeds.
- `uv run python manage.py check` and `uv run python manage.py test monitor --verbosity=2` pass after documentation changes.
- `uv run pip-audit` completes; any findings are reported rather than silently waived.

#### Manual Verification:

- Review `README.md`, PRD, tech-stack, test plan, and the check-execution docstring against current code; document `run_scheduled` → `run_single_rule` accurately and do not claim auth is absent or confuse the two database URLs.

## Testing Strategy

### Phase 1 — baseline repair and CI

- Run the focused test classes for the known baseline failures with the sanitized environment; do not skip or weaken assertions.
- Run the full monitor suite locally and require it to pass before Phase 2.
- Check that the obsolete working directory is absent and the workflow diff is clean.
- Verify the repaired workflow on a PR; local verification does not substitute for this manual gate.

### Phase 2 — user isolation

- Run the targeted `RunChecksViewTest` and `RunChecksForUserIsolationTest` labels first.
- Run the complete Django monitor test suite after the targeted tests.
- Verify the same tests pass in GitHub Actions.

### Phase 3 — documentation

- Confirm test-plan, README, PRD, tech-stack, and check-execution docstring statements against the tested code, including the scheduled call path.
- Run `uv run pip-audit` and report findings without silently waiving them.

## Performance Considerations

No query or check-execution behavior changes are planned. The approved `masked_url` correction is limited to the existing connection-display contract; the new service test uses mocks and does not open external connections.

## Migration Notes

No model or schema change is planned; no migration should be generated.

## References

- Research: `context/changes/builder-test-readiness/research.md`
- Design: `context/certification/design.md`
- Current isolation: `monitor/views.py:42-160`, `monitor/services.py:507-520`
- Scheduled command: `monitor/management/commands/run_scheduled.py:18-37`; it calls `run_single_rule()` for due rules.
- Existing tests: `monitor/tests.py:934`, `monitor/tests.py:1484`, `monitor/tests.py:1536`
- Roadmap: `context/foundation/roadmap.md` (M-08 / S-31)

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Repair the known baseline and fix CI from the repository root

#### Automated

- [x] 1.1 Focused tests for the known baseline failures pass, including the approved `masked_url` contract.
- [x] 1.2 `uv run python manage.py test monitor --verbosity=2` passes.
- [x] 1.3 `! grep -q 'working-directory: data-pulse' .github/workflows/ci.yml` succeeds.
- [x] 1.4 `git diff --check` passes for the Phase 1 changes.

#### Manual

- [x] 1.5 Both action references are full SHAs with release comments and CI permissions are read-only.
- [x] 1.6 GitHub Actions runs the monitor test suite from the repository root.

### Phase 2: Protect user-scoped check execution

#### Automated

- [x] 2.1 `uv run python manage.py check` passes.
- [x] 2.2 Targeted `RunChecksViewTest` and `RunChecksForUserIsolationTest` pass.
- [x] 2.3 `uv run python manage.py test monitor --verbosity=2` passes.

#### Manual

- [x] 2.4 GitHub Actions passes with the new isolation tests included.

### Phase 3: Builder documentation alignment

#### Automated

- [x] 3.1 Test plan and README exist and are non-empty.
- [x] 3.2 Django checks and full monitor test suite pass (354 tests, 1 existing skip).
- [x] 3.3 `uv run pip-audit` completes and findings are reported — exit 1: 17 findings across certifi, filelock, and msgpack; remediation remains pending triage.
- [x] 3.5 Dependency vulnerabilities remediated: Django >=6.1.4, sqlparse 0.6.1, dev deps updated; `uv run pip-audit` reports no known vulnerabilities.

#### Manual

- [x] 3.4 README, PRD, tech-stack, test plan, and check-execution docstring accurately describe the current application and scheduled call path without secrets.
