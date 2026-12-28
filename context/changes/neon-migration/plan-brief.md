# Podmiana bazy aplikacji na Neon PostgreSQL — Plan Brief

> Full plan: `context/changes/neon-migration/plan.md`

## What & Why

Stara baza Render Postgres została usunięta przez Rendera (brak danych i dumpa), a Supabase nie jest już używane. Podmieniamy bazę aplikacji DataPulse na Neon PostgreSQL i porządkujemy konfigurację oraz dokumentację repo, żeby wskazywały Neona.

## Starting Point

Django czyta bazę aplikacji wyłącznie z `DATABASE_URL` (`dj_database_url`, `conn_max_age=600`, health checks), więc podmiana providera nie wymaga zmian w kodzie. Baza Neon jest już utworzona i połączona lokalnie; schemat zaaplikowany (40 migracji, 20 pustych tabel). `render.yaml` ma `DATABASE_URL` (`sync: false`) w web service i cronie, ale tylko cron ma `FIELD_ENCRYPTION_KEY`. Testy i CI działają na SQLite przy `DATABASE_URL=''`.

## Desired End State

Repo nie zawiera odniesień do Supabase; `.env.example` opisuje wymagane zmienne; `render.yaml` ma `FIELD_ENCRYPTION_KEY` w obu serwisach; testy i `manage.py check` przechodzą. Aplikacja i cron na Renderze działają na bazie Neon (operacyjny cutover w panelu Rendera).

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Provider bazy aplikacji | Neon PostgreSQL | Stara baza Render usunięta; brak dumpa, więc schemat odtwarzamy migracjami. |
| Liczba baz Neon | Jedna baza aplikacyjna | Użytkownik nie chce osobnego projektu Neon pod bazę testową. |
| Baza testowa | Testy na SQLite (`DATABASE_URL=''`) | Istniejący CI i testy nie wymagają hostowanej bazy testowej. |
| Endpoint Neona | Bezpośredni (bez `-pooler`), `sslmode=require` | Django trzyma połączenia (`conn_max_age=600`), cron chodzi co minutę. |
| Migracja danych | Brak | Brak dumpa oryginalnej bazy. |
| `FIELD_ENCRYPTION_KEY` | Dodać do web service w `render.yaml` (`sync: false`) | Zaszyfrowane `Connection._database_url` musi być odczytywalne w web i cronie. |
| `seed_demo` w buildCommand | Zostaje (istniejące zachowanie) | Na świeżej bazie utworzy dane demo przy pierwszym deployu. |

## Scope

**In scope:** `.env.example`, komentarz `settings.py`, `AGENTS.md`, `README.md`, rename `scripts/seed_supabase.sql` → `seed_postgres.sql`, `FIELD_ENCRYPTION_KEY` w `render.yaml`, operacyjny cutover na Renderze (runbook w planie).

**Out of scope:** migracja danych, osobny projekt Neon pod testy, zmiana logiki połączeń do baz monitorowanych, zmiana hostingu, testy na Postgresie w CI.

## Architecture / Approach

Zmiana jest konfiguracyjno-dokumentacyjna. Django pozostaje provider-neutralny i czyta `DATABASE_URL` z env; Render web i cron dostają ten sam bezpośredni URL Neona. Testy i CI pozostają na SQLite.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Konfiguracja i dokumentacja w repo | Zaktualizowane env/docs/render.yaml, brak odniesień do Supabase | Przypadkowe pominięcie starego odniesienia lub placeholdera |
| 2. Cutover na Renderze (operacyjny) | Web i cron działają na Neonie, hasło zrotowane | Rozjazd `FIELD_ENCRYPTION_KEY` lub stary URL po rotacji hasła |

**Prerequisites:** istniejący projekt Neon z bazą `neondb` i zmigrowanym schematem; dostęp do paneli Neona i Rendera.
**Estimated effort:** ~1 sesja (faza 1) + ręczne kroki w panelach (faza 2).

## Open Risks & Assumptions

- Cron co minutę utrzymuje komputer Neona aktywny — trzeba pilnować limitu godzin.
- Rotacja hasła Neona wymaga równoczesnej aktualizacji lokalnego `.env` i obu serwisów Render.

## Success Criteria (Summary)

- `manage.py check`, testy `monitor` i grep na Supabase przechodzą.
- Web service i cron na Renderze łączą się z Neonem bez błędów, a application smoke test działa.
- W repo i logach nie pojawia się `DATABASE_URL`.
