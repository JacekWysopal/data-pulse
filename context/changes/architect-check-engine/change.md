---
change_id: architect-check-engine
title: Extract pure rule evaluation into a domain boundary
status: implementing
created: 2026-11-24
updated: 2026-11-24
archived_at: null
---

## Notes

M-08 / S-32. Use the existing check-evaluation behavior as a bounded Architect exercise: document the domain, add characterization tests, and separate pure evaluation policy from database access while keeping SQL and monitored-database connections in `monitor/services.py`.
