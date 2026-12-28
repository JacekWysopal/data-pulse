# Architect Check Evaluation Boundary — Plan Brief

> Full plan: `context/changes/architect-check-engine/plan.md`
> Research: `context/changes/architect-check-engine/research.md`

## What & Why

This Architect slice takes one bounded behavior-preserving refactor in the rule-checking flow. It separates pure evaluation decisions from Django/database orchestration so the domain policy can be tested directly, while respecting the repository rule that SQL and monitored-DB connections stay in `monitor/services.py`.

## Starting Point

`monitor/services.py` performs provider-specific queries, interprets their results, persists check runs, handles user scope, and sends notifications. Existing tests already cover much of the behavior, but the pure threshold/false-like decisions are not an independent domain boundary. The current repository map also references an older commit, and there is no `context/domain/` documentation.

## Desired End State

`monitor/domain/check_evaluation.py` contains only pure predicates for volume/freshness thresholds and custom-SQL values. The service keeps all SQL, connections, persistence and notifications, with the existing result contracts. Tests pin equality boundaries and false-like values; a targeted, dated map update (historical metrics labeled stale), domain notes, and a concise report explain the change. The implementation is staged locally but remains uncommitted; the base revision is recorded and final-commit metadata is pending until the user creates the commit.

## Key Decisions Made

| Decision | Choice | Why | Source |
|---|---|---|---|
| Refactor target | Pure evaluation predicates only | Avoids moving SQL/DB access out of the required service boundary | Research / `AGENTS.md` |
| New module | `monitor/domain/check_evaluation.py` | Provides an isolated, dependency-free policy seam | Plan |
| Public contracts | Preserve service entrypoints and result dictionaries | Avoids changing views, API, cron, or callers | Research |
| Schema changes | None | The work is an in-memory policy extraction | Plan |

## Scope

**In scope:** `monitor/domain/`, focused changes to `monitor/services.py` and `monitor/tests.py`, `context/map/repo-map.md`, `context/domain/`, a two-page Architect report.

**Out of scope:** Moving SQL or connection code, merging check orchestrators, migrations, endpoints/UI, new dependencies, broad service rewrite.

## Architecture / Approach

The service continues to fetch measurements and translate database errors. It delegates only pure policy decisions to a module without Django or DB-driver imports. Domain documentation records the boundary and keeps user-triggered and scheduled execution as distinct flows.

## Phases at a Glance

| Phase | What it delivers | Key risk |
|---|---|---|
| 1. Characterize and extract | Pure policy functions plus tests and service delegation | Threshold boundary or false-like semantics drift |
| 2. Domain evidence | Targeted map delta, domain notes, two-page report | Documentation claims diverge from verified working-tree code; final SHA is unavailable until commit |

**Prerequisites:** S-31 local baseline tests are green. GitHub Actions on a PR, independent review, and final commit remain pending; S-32 local work proceeds under explicit user direction and is not represented as CI-verified.
**Estimated effort:** ~2–3 focused sessions including the documentation/report.

## Open Risks & Assumptions

- The external certification rubric should be checked for any required report format beyond the two-page limit.
- Test execution uses mocks/SQLite and must not connect to user-provided monitored databases.

## Success Criteria (Summary)

- Pure functions pass direct boundary tests and the full monitor suite remains green.
- SQL, drivers, connection lifecycle, and public service contracts remain in `monitor/services.py`.
- The map, domain notes, and concise report describe the verified working-tree code and mark historical map evidence/uncommitted state accurately. Final-commit alignment remains pending until a commit is permitted.
