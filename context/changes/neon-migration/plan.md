# Podmiana bazy aplikacji na Neon PostgreSQL — plan implementacji

## Overview

Podmieniamy bazę aplikacji DataPulse z usuniętej bazy Render Postgres na Neon PostgreSQL oraz porządkujemy konfigurację i dokumentację repo, żeby nie odwoływały się już do Supabase/Render Postgres. Aplikacja zostaje na Renderze (web service + cron); zmienia się tylko provider bazy aplikacji.

## Current State Analysis

- `data_pulse/settings.py:58` czyta `DATABASE_URL` przez `dj_database_url.parse(..., conn_max_age=600, conn_health_checks=True)`; pusty URL wybiera SQLite. Kod nie zależy od providera.
- `render.yaml` przekazuje `DATABASE_URL` (`sync: false`) do web service `data-pulse` i cron joba `data-pulse-scheduler`; `FIELD_ENCRYPTION_KEY` ma dziś tylko cron.
- Baza Neon jest już utworzona i połączona lokalnie (`.env`, poza repo): schemat zaaplikowany (40 migracji, 20 pustych tabel), `migrate --check` i `manage.py check` przechodzą.
- Testy Django i CI działają na SQLite przy `DATABASE_URL=''` (`.github/workflows/ci.yml:40`).
- Nieaktualne odniesienia: `AGENTS.md` (Supabase), komentarz w `data_pulse/settings.py:57`, nagłówek `scripts/seed_supabase.sql`.
- `render.yaml` `buildCommand` uruchamia `seed_demo` — na świeżej bazie utworzy 12 reguł demo i 8 przebiegów (istniejące zachowanie).

## Desired End State

Repo nie zawiera odniesień do Supabase ani nieaktualnych komentarzy; `.env.example` opisuje wymagane zmienne; `render.yaml` ma `FIELD_ENCRYPTION_KEY` w obu serwisach; testy i `manage.py check` przechodzą. Aplikacja i cron na Renderze działają na bazie Neon (etap operacyjny w panelu Rendera).

## What We're NOT Doing

- Migracja danych z Render Postgres/Supabase (baza usunięta, brak dumpa).
- Osobny projekt Neon pod bazę testową — nie tworzymy; testy automatyczne zostają na SQLite.
- Zmiana kodu logiki połączeń do baz monitorowanych (`Connection`, `monitor/services.py`).
- Zmiana hostingu aplikacji (zostaje Render).
- Automatyczne testy na Postgresie/Neonie w CI.

## Implementation Approach

Zmiana jest konfiguracyjno-dokumentacyjna: aktualizujemy szablony env, komentarze, dokumentację, nazwę skryptu seed i `render.yaml`. Cutover na Renderze to kroki operacyjne w panelu (bez zmian w repo) — ustawienie `DATABASE_URL` Neona w web service i cronie, rotacja hasła, weryfikacja logów i smoke test.

## Phase 1: Konfiguracja i dokumentacja w repo

### Overview

Porządkujemy repo pod Neona: `.env.example`, komentarz `settings.py`, `AGENTS.md`, `README.md`, rename skryptu seed i `render.yaml`.

### Changes Required:

#### 1. Szablon środowiska i komentarz ustawień

**File**: `.env.example`, `data_pulse/settings.py`

**Intent**: `.env.example` ma wymieniać wszystkie klucze aplikacji z placeholderami (bez sekretów), a komentarz w `settings.py` ma wskazywać Neon zamiast Supabase.

**Contract**: Na początku `.env.example` sekcja z `SECRET_KEY`, `DEBUG=True`, `ALLOWED_HOSTS=localhost,127.0.0.1,.onrender.com`, `DATABASE_URL=` (puste = SQLite) i komentarzem o bezpośrednim endpointcie Neona z `sslmode=require`. W `settings.py` linia komentarza nad `_db_url`: `# Baza aplikacji (reguły + historia wyników) — Neon na produkcji, SQLite lokalnie`.

#### 2. Dokumentacja i skrypt seed

**File**: `AGENTS.md`, `README.md`, `scripts/seed_supabase.sql` → `scripts/seed_postgres.sql`

**Intent**: Usunąć nieaktualne odniesienia do Supabase i opisać bazę Neonową oraz fakt, że skrypt seed dotyczy monitorowanej bazy demo.

**Contract**: W `AGENTS.md` podmienić wzmianki o Supabase na Neon (opis bazy aplikacji, ostrzeżenie o `DATABASE_URL`, diagram, akapit o fallbacku SQLite). W `README.md` w sekcji „Wdrożenie” dopisać akapit o Neon (bezpośredni endpoint, `sslmode=require`, `DATABASE_URL` w web + cron) i o tym, że testy zostają na SQLite. `git mv scripts/seed_supabase.sql scripts/seed_postgres.sql` i neutralny nagłówek SQL („Demo seed dla monitorowanej bazy PostgreSQL”).

#### 3. `render.yaml` — klucz szyfrowania dla web service

**File**: `render.yaml`

**Intent**: Web service potrzebuje `FIELD_ENCRYPTION_KEY`, żeby odczytywać zaszyfrowane `Connection._database_url` (cron już go ma).

**Contract**: W bloku env `data-pulse` (web), po `DEFAULT_FROM_EMAIL`, dodać `- key: FIELD_ENCRYPTION_KEY` z `sync: false`.

### Success Criteria:

#### Automated Verification:

- `manage.py check` z pustym `DATABASE_URL` przechodzi: `SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' DATABASE_URL='' MONITORED_DATABASE_URL='' uv run python manage.py check`
- Testy Django przechodzą: `SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' DATABASE_URL='' MONITORED_DATABASE_URL='' uv run python manage.py test monitor --verbosity=1`
- Brak odniesień do Supabase w repo poza `context/`: `grep -rniE "supabase|seed_supabase" --exclude-dir=context --exclude-dir=.git --exclude-dir=.venv .` zwraca 0 wyników
- `FIELD_ENCRYPTION_KEY` występuje 2 razy w `render.yaml`: `grep -c "FIELD_ENCRYPTION_KEY" render.yaml`

#### Manual Verification:

- Diff nie zawiera żadnych sekretów ani connection stringów — tylko placeholdery i `sync: false`.

---

## Phase 2: Cutover bazy aplikacji na Renderze (operacyjny)

### Overview

Ręczne kroki w panelu Neona i Rendera (poza repo): rotacja hasła, ustawienie env, deploy i smoke test. Wymaga dostępu do konsoli Neona i Rendera.

### Changes Required:

#### 1. Rotacja hasła i konfiguracja Render

**File**: brak zmian w repo (panel Neona / Rendera)

**Intent**: Hasło roli `neondb_owner` pojawiło się w czacie, więc przed cutoverem jest rotowane; nowy bezpośredni URL Neona trafia do lokalnego `.env`, web service i cron joba.

**Contract**: Nowe hasło roli `neondb_owner` w Neonie; `DATABASE_URL` = bezpośredni endpoint Neona (`sslmode=require`, bez `-pooler`) w `data-pulse` (web) i `data-pulse-scheduler` (cron); ten sam `FIELD_ENCRYPTION_KEY` w obu serwisach; lokalnie `uv run python manage.py migrate --check` zwraca 0.

#### 2. Weryfikacja po deployu

**File**: brak zmian w repo (logi Rendera / UI aplikacji)

**Intent**: Potwierdzić, że aplikacja i cron faktycznie działają na Neonie i że `DATABASE_URL` nie wycieka.

**Contract**: Log deployu web bez błędów połączenia (migracje `No migrations to apply`, `collectstatic` OK); cron `run_scheduled` bez błędów bazy; konto admina utworzone (`uv run python manage.py createsuperuser`); `/login/`, `/signup/` i „run all” działają; `DATABASE_URL` nie pojawia się w logach ani odpowiedziach.

### Success Criteria:

#### Manual Verification:

- Hasło Neona zrotowane, lokalny `.env` i Render zaktualizowane, `migrate --check` zwraca 0
- `DATABASE_URL` Neona ustawiony w web service i cronie na Renderze, `FIELD_ENCRYPTION_KEY` identyczny w obu
- Deploy web service na Renderze kończy się sukcesem, logi bez błędów bazy
- Cron `run_scheduled` działa bez błędów połączenia
- Smoke test UI (`/login/`, `/signup/`, „run all”) działa; konto admina utworzone
- Po kilku dniach stabilnego działania stare bazy (Supabase / pozostałości Render Postgres) wyłączone

---

## Testing Strategy

### Unit Tests:

- Brak nowych testów — zmiana nie dotyka logiki aplikacji; istniejący zestaw `monitor` musi przechodzić.

### Integration Tests:

- CI na GitHub Actions: `manage.py test monitor` na SQLite z `DATABASE_URL=''` (istniejący workflow).

### Manual Testing Steps:

1. Ustawić `DATABASE_URL` Neona w Render web + cron i zredeployować web service.
2. Sprawdzić logi deployu i logi cron joba.
3. Zalogować się do aplikacji i uruchomić sprawdzenie reguły.
4. Potwierdzić, że w logach/odpowiedziach nie ma connection stringa.

## Performance Considerations

Cron co minutę nie pozwala Neonowi usypiać komputera — zużycie godzin w planie Neona trzeba monitorować. `conn_max_age=600` i health checks już są włączone w `settings.py`.

## Migration Notes

Brak migracji danych (dump niedostępny); schemat Neon powstał z `migrate` i jest pusty. `seed_demo` w `buildCommand` Rendera utworzy na pierwszym deployu 12 reguł demo i 8 przebiegów (istniejące zachowanie). Lokalny `.env` już wskazuje Neona i jest poza repo.

## References

- `data_pulse/settings.py:57-72` — konfiguracja `DATABASE_URL` / SQLite fallback
- `render.yaml` — web service + cron env vars
- `.github/workflows/ci.yml:37-43` — testy na SQLite z pustym `DATABASE_URL`
- `context/changes/neon-migration/plan-brief.md` — brief planu

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Konfiguracja i dokumentacja w repo

#### Automated

- [x] 1.1 `manage.py check` przechodzi z pustym `DATABASE_URL` — aacfceb
- [x] 1.2 Testy Django `monitor` przechodzą — aacfceb
- [x] 1.3 Brak odniesień do Supabase poza `context/` — aacfceb
- [x] 1.4 `FIELD_ENCRYPTION_KEY` występuje 2 razy w `render.yaml` — aacfceb

#### Manual

- [x] 1.5 Diff bez sekretów — tylko placeholdery i `sync: false` — aacfceb

### Phase 2: Cutover bazy aplikacji na Renderze (operacyjny)

#### Manual

- [x] 2.1 Hasło Neona zrotowane, `.env` i Render zaktualizowane, `migrate --check` zwraca 0 — owner confirmed 2026-12-29 (deploy/migracje bez błędów bazy).
- [x] 2.2 `DATABASE_URL` Neona w web i cronie, `FIELD_ENCRYPTION_KEY` identyczny w obu — owner confirmed 2026-12-29 (web i cron działają).
- [x] 2.3 Deploy web service kończy się sukcesem, logi bez błędów bazy — owner confirmed 2026-12-29.
- [x] 2.4 Cron `run_scheduled` działa bez błędów połączenia — owner confirmed 2026-12-29.
- [x] 2.5 Smoke test UI i konto admina utworzone — owner confirmed 2026-12-29 (login/signup/rule/run all/history OK; admin password changed; hardcoded admin removed; build command aligned with render.yaml).
- [x] 2.6 Po kilku dniach stare bazy wyłączone — Render Postgres usunięty przez Rendera, Supabase wycofane; app uses Neon only.
