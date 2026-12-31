# Human review — S-31 Builder (`builder-test-readiness`)

- **Reviewer:** MarcinKaka (GitHub)
- **Date:** 2026-12-31
- **Review link:** https://github.com/JacekWysopal/data-pulse/issues/11#issuecomment-8253204859
- **Scope reviewed:** `.github/workflows/ci.yml`, `Connection.masked_url` in `monitor/models.py`, user-isolation tests in `monitor/tests.py`, `README.md`, `context/foundation/test-plan.md`, commit `eb06b7b`.
- **Verdict:** **APPROVE WITH MINOR COMMENTS** (non-blocking)
- **Reviewer verification:** checked pinned action SHAs against upstream tags; ran local `manage.py test monitor` at review time: 370 tests, 1 skip, OK; confirmed `masked_url` masking and `RunChecksForUserIsolationTest` behavior; confirmed docs match the current dual-database architecture.

## Findings and resolution

1. **`masked_url` gap for URLs without an authority component** (e.g. `user:pass@host/db`, `postgres:password=secret`, `postgresql:///db password=secret`) — confirmed. Fixed in PR #14: `masked_url` now returns `***` when `urlparse` sees no scheme or no netloc; regression test `test_masked_url_redacts_urls_without_authority` added.
2. **`.github/workflows/deploy.yml` had no `permissions:` block** — confirmed. Fixed in PR #14 with `permissions: {}` at workflow level.
3. **`context/foundation/shape-notes.md` still described Streamlit / no auth** — confirmed. Added a dated historical-document banner pointing to current README/PRD/tech-stack/test-plan; original notes remain as history.

The reviewer's local test count of 370 matches the test suite at review time; after adding the regression test the suite has 371 tests (`OK (skipped=1)`).
