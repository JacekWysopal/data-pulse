# Monitoring bounded context

## Responsibility

DataPulse defines and runs user-owned monitoring rules against separately managed PostgreSQL or MySQL connections. It stores rule definitions and run history in the application database; the monitored database is an external data source, not the DataPulse persistence store.

This context reports whether configured volume, freshness, or custom-query checks pass. It does not own the monitored database schema, business meaning of arbitrary query results, or database provisioning.

## Core concepts

| Concept | Responsibility | Code boundary |
|---|---|---|
| `Connection` | A user's saved connection configuration for a monitored database. | `monitor/models.py`; connection opening and provider handling in `monitor/services.py`. |
| `Rule` | A user-owned check configuration, associated with a connection and thresholds or custom SQL. | `monitor/models.py`; form validation in `monitor/forms.py`. |
| Measurement | Row count, record age, or a custom SQL result obtained during a check. | Queries and cursor handling in `monitor/services.py`. |
| Evaluation policy | A pure decision over measurements and configured thresholds. | `monitor/domain/check_evaluation.py`; documented in [check-evaluation.md](check-evaluation.md). |
| `CheckRun` / `RuleResult` | Persisted run and per-rule outcome/history in the application database. | `monitor/models.py` and persistence orchestration in `monitor/services.py`. |

## Execution paths and ownership

- **User-triggered dashboard/API run:** `run_checks_for_user(user)` scopes the selected rules to that authenticated user. Views do not open database connections; they delegate to `monitor/services.py`.
- **Single rule:** `run_single_rule(rule)` executes the supplied rule and is used by the per-rule view and scheduler.
- **Scheduled run:** `run_scheduled` selects all due rules across users and calls `run_single_rule(rule)`. This is intentionally global scheduler behavior, not a user-facing unscoped endpoint.
- **`run_all_checks()`:** a separate service entrypoint; it is not the scheduler and must not be treated as the implementation of the user-scoped view.

The separation matters: UI/API authorization is based on the rule owner, while the scheduled worker has a system-level responsibility to process due rules. The domain predicates do not make ownership or scheduling decisions.

## Dependency boundary

`monitor/services.py` is the application/infrastructure boundary for the check engine. It owns provider-specific SQL, database drivers and connections, measurement acquisition, result/error mapping, persistence, notification orchestration, and invocation of the domain policies. `monitor/domain/check_evaluation.py` is deliberately smaller: it accepts values and returns pass/fail decisions, with no Django dependency or I/O.

The current dependency direction is:

```text
views / scheduled command
          ↓
monitor/services.py ─────→ application models and monitored-DB I/O
          ↓
monitor/domain/check_evaluation.py (pure policy)
```

## Quality and scope constraints

- Evaluation uses raw numeric measurements so a `Decimal` just over a threshold cannot be rounded to equality before the decision.
- Service output contracts remain unchanged; status assignment and `ERROR` handling remain in the service layer.
- The domain extraction adds no model, migration, dependency, credential, or connection behavior.
- Domain tests exercise policy without contacting a monitored database. Service tests mock monitored-DB I/O; no production connection is required for local verification.

Evidence and tests: [`monitor/services.py`](../../monitor/services.py), [`run_scheduled.py`](../../monitor/management/commands/run_scheduled.py), [`monitor/tests.py`](../../monitor/tests.py), and [the repository map](../map/repo-map.md).
