---
change_id: neon-migration
title: Podmiana bazy aplikacji na Neon PostgreSQL
status: implementing
created: 2026-12-28
updated: 2026-12-28
archived_at: null
---

## Notes

Stara baza Render Postgres została usunięta przez Rendera (brak dumpa i danych). Podmieniamy ją na jedną bazę Neon PostgreSQL dla aplikacji; bez osobnego projektu Neon pod bazę testową (testy automatyczne zostają na SQLite). Praca na branchu `dev`, docelowo PR na `master`.
