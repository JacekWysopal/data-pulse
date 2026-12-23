# Builder Test Readiness — Plan Brief

> Full plan: `context/changes/builder-test-readiness/plan.md`
> Research: `context/changes/builder-test-readiness/research.md`

## What & Why

This slice prepares Builder evidence without adding product features: make CI actually run, strengthen the user-isolation regression tests, and bring project documentation into line with the implemented application. The key objective is evidence that the existing app is usable, tested, and safe for multiple users.

## Starting Point

Ownership filtering already exists in Django views and `run_checks_for_user()`, with broad IDOR coverage in `monitor/tests.py`. The sanitized local baseline reports 353 tests, 15 failures, 1 error, and 1 skipped; approved Fix A corrects the existing `Connection.masked_url` contract. However, no direct service test proves that a user-scoped run cannot persist results for another user's rules. The CI workflow also points to a nonexistent `data-pulse/` working directory; the README is empty and the PRD/tech-stack still describe an earlier unauthenticated MVP.

## Desired End State

CI runs tests from the repository root using pinned GitHub actions. A focused regression test protects user-scoped check execution. A new test plan, README, PRD, and tech-stack describe the current two-database Django app and its test/safety boundaries.

## Key Decisions Made

| Decision | Choice | Why | Source |
|---|---|---|---|
| Add product behavior | No new features; make the approved narrow `Connection.masked_url` correction | The existing test/docstring contract requires password masking while preserving non-password URL parts | Plan review F2, Fix A |
| User-run invariant | Results created by `run_checks_for_user(A)` belong only to A's rules | Closes the highest-risk untested path without touching scheduled global execution | Research |
| CI working directory | Repository root | `manage.py` and `requirements.txt` are at the checkout root | Research |
| Scheduled execution | `run_scheduled` selects due rules across users and invokes `run_single_rule`; `run_all_checks()` is separate | This is the current management-command call path | Plan review F3 |
| Baseline test readiness | Repair confirmed stale fixtures and expectations before requiring green CI | The existing sanitized suite is already red; tests must not be skipped or weakened | Plan review F1 |
| Documentation scope | Test plan, README, PRD, tech-stack | These are missing or conflict with current code | Research |

## Scope

**In scope:** `.github/workflows/ci.yml`, `monitor/tests.py`, the approved `Connection.masked_url` correction in `monitor/models.py`, the `run_checks_for_user()` docstring correction in `monitor/services.py`, `context/foundation/test-plan.md`, `context/foundation/prd.md`, `context/foundation/tech-stack.md`, `README.md`.

**Out of scope:** New product features, migrations, live DB tests, Render configuration changes, auth redesign.

## Architecture / Approach

First reconcile the known red baseline without skipping or weakening tests, including the approved password-masking correction, then repair root-level CI in `.github/workflows/ci.yml` and verify the local suite. Once the full local baseline is green, add the owner-isolation test; after tests pass, align documentation with verified code. `run_scheduled` globally selects due rules and invokes `run_single_rule(rule)`; `run_all_checks()` is a separate unscoped service. User-triggered execution remains scoped through `run_checks_for_user(user)`.

## Phases at a Glance

| Phase | What it delivers | Key risk |
|---|---|---|
| 1. Baseline repair + CI | Correct known test drift and the approved password-masking defect, then root-level workflow and verified test run | Preserve existing assertions and ensure the original password is never displayed |
| 2. Isolation tests | Regression coverage for the view argument and user-scoped service | Opening B's connection or accidentally changing scheduled scope; all external DB access must be mocked |
| 3. Builder documentation | Accurate test plan, README, PRD, tech-stack | Updating stale docs without preserving valid requirements |

**Prerequisites:** None. S-32 and S-33 depend on this baseline.
**Estimated effort:** ~1–2 focused sessions, excluding the two GitHub CI runs required to verify the baseline and new tests.

## Open Risks & Assumptions

- The exact Builder submission rubric and live deployment URL must be confirmed by the owner in `context/certification/manual-checklist.md`.
- CI action SHAs must be selected from the official release repositories when implementing; no SHA is guessed in this plan.

## Success Criteria (Summary)

- Full Django tests run locally and in GitHub Actions from the repository root.
- Owner-scoped check execution has a regression test and scheduled execution remains unchanged.
- Current documentation contains no stale claims that authentication is absent or the app is Streamlit-based.
