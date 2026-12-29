---
project: DataPulse
prd_version: 1
updated: 2026-10-28
milestone_seq: 1
milestone_status: done
main_goal: speed
north_star: S-01
top_blocker: deploy-pipeline
---

## Milestone

**M-01 — Pierwsze wdrożenie na Render**

Status: done
Źródło: context/foundation/prd.md (v1) + codebase baseline (2026-09-23)

Zakres: aplikacja DataPulse działa na Render z Supabase jako bazą (historycznie — obecnie baza aplikacji to Neon, patrz `context/changes/neon-migration/`). Użytkownik może
dodać regułę, kliknąć „Uruchom sprawdzenie" i zobaczyć OK/FAIL z wartością zmierzoną
— wszystko na produkcyjnym URL.

---

## At a glance — M-01

| ID | Slice | Prereqs | Status |
|---|---|---|---|
| F-01 | Deploy pipeline — gunicorn, requirements.txt, render.yaml | — | done |
| F-02 | Statyczne pliki na Render — whitenoise | F-01 | done |
| F-03 | Supabase jako app DB — DATABASE_URL na Render (obecnie Neon) | F-01 | done |
| F-04 | Pierwsze wdrożenie i smoke test US-01 | F-01, F-02, F-03 | done |
| S-01 | US-01 end-to-end na produkcji: dodaj regułę → uruchom → OK/FAIL | F-04 | done |
| S-02 | Historia wyników per reguła — US-02 drill-down | S-01 | done |
| S-03 | Connection management — użytkownik dodaje własny PostgreSQL przez UI | S-01 | done |
| H-01 | requirements.txt generowany z pyproject.toml — Render build step | — | done |

---

---
milestone_seq: 2
milestone_id: m-02-rule-builder
milestone_status: open
main_goal: usability
north_star: S-06
top_blocker: schema-introspection
---

## Milestone

**M-02 — Rule Builder & Multi-connection UX**

Status: open
Źródło: sesja robocza 2026-10-25 — rozbudowa post-MVP

Zakres: użytkownik może budować reguły bez znajomości schematu bazy — przegląda
tabele i kolumny z listy, wybiera je klikając. Może też pisać własny SQL z warunkiem
true/false. Dashboard ma filtry i widoczność źródła połączenia per reguła.

Scope anchors:
- MS-04: schema introspection — czytanie tabel i kolumn z podłączonego PostgreSQL
- MS-05: rule builder UI — wybór tabeli/kolumny z dropdown zamiast ręcznego wpisywania
- MS-06: custom SQL rule — nowy typ reguły: zapytanie SQL zwracające true/false
- MS-07: dashboard filtry — filtrowanie reguł po statusie, połączeniu, nazwie

---

## At a glance — M-02

| ID | Slice | Prereqs | Status |
|---|---|---|---|
| S-04 | Schema introspection — czytanie tabel i kolumn z połączonego PostgreSQL | S-03 | done |
| S-05 | Rule builder — wybór tabeli/kolumny z listy przy tworzeniu reguły | S-04 | done |
| S-06 | Custom SQL rule — reguła oparta o SQL zwracający true/false ⭐ | S-03 | done |
| S-07 | Dashboard filters — filtrowanie po statusie, połączeniu, nazwie | S-03 | done |
| S-08 | Connection badge na liście reguł — widoczność źródła per reguła | S-03 | done |

---

## Slices — M-02

### S-04 — Schema introspection

**Wynik:** Użytkownik otwiera formularz reguły, wybiera połączenie i widzi listę
dostępnych schematów → tabel → kolumn pobraną live z PostgreSQL przez
`information_schema`.

**Prerequisites:** S-03 (Connection model gotowy)

**Change ID:** DP-004

**Status:** proposed

**Decyzje architektoniczne:**
- Endpoint `/api/schema/<conn_id>/tables/` — zwraca JSON z listą `schema.table`
- Endpoint `/api/schema/<conn_id>/columns/<schema>/<table>/` — zwraca kolumny z typem
- Dane cachowane w sesji (5 min TTY) — nie ma sensu odpytywać przy każdym keystroke
- Połączenie read-only: `SELECT` na `information_schema.tables` i `information_schema.columns`
- Błąd połączenia → graceful fallback do ręcznego wpisywania (pola tekstowe)

**Implikacje dla kodu:**
- `monitor/views.py` — 2 nowe endpointy AJAX (login_required)
- `monitor/urls.py` — 2 nowe ścieżki `/api/schema/...`
- `templates/monitor/rule_form.html` — JS fetching schematów po wyborze Connection

**Success criteria:**
- Po wybraniu połączenia dropdown tabel ładuje się w < 2s
- Błąd połączenia nie crashuje formularza — widoczny komunikat, pola tekstowe aktywne
- Kolumny filtrowane do timestampowych przy polu `timestamp_column`

---

### S-05 — Rule builder UI

**Wynik:** Formularz tworzenia reguły ma dynamiczne dropdowny: po wyborze Connection
ładuje się lista schematów/tabel, po wyborze tabeli — lista kolumn timestampowych
do wyboru.

**Prerequisites:** S-04

**Change ID:** DP-005

**Status:** proposed

**Decyzje architektoniczne:**
- Pola `schema_name` i `table_name` zamieniają się na `<select>` po wyborze Connection
- Fallback: jeśli Connection = default (env) lub błąd → zwykłe `<input type="text">`
- `timestamp_column` filtruje kolumny po typach: `timestamp`, `timestamptz`, `date`
- UX: loading spinner w dropdown podczas fetcha

---

### S-06 — Custom SQL rule ⭐ (gwiazda przewodnia M-02)

**Wynik:** Użytkownik może zdefiniować regułę jako własne zapytanie SQL, które musi
zwrócić dokładnie jeden wiersz z jedną kolumną o wartości `true` (OK) lub `false`/`0` (FAIL).

**Prerequisites:** S-03

**Change ID:** DP-006

**Status:** proposed

**Decyzje architektoniczne:**
- Nowe pole `Rule.rule_type` — choices: `volume_freshness` (dotychczasowy), `custom_sql`
- Nowe pole `Rule.custom_sql` — TextField, nullable
- `services.py` — nowa gałąź `_check_rule`: jeśli `rule_type == custom_sql`, wykonaj SQL
  i sprawdź czy wynik to truthy value
- Walidacja SQL: musi być `SELECT` (nie `INSERT/UPDATE/DELETE/DROP`) — regex w `clean()`
- Formularz: radio "Rule type" przełącza między sekcją volume/freshness a polem SQL
- Wynik FAIL gdy zapytanie zwróci `false`, `0`, `f`, `no`, pusty zbiór lub NULL

**Implikacje dla kodu:**
- `monitor/models.py` — `rule_type`, `custom_sql`
- `monitor/migrations/` — 0004
- `monitor/services.py` — `_check_custom_sql(conn, rule)`
- `monitor/forms.py` — walidacja SQL + warunkowe wymaganie pól
- `templates/monitor/rule_form.html` — toggle sekcji

---

### S-07 — Dashboard filters

**Wynik:** Użytkownik może filtrować listę reguł na dashboardzie po: statusie
(OK/FAIL/ERROR/No data), połączeniu (dropdown), nazwie (szukajka tekstowa).
Filtry nie wymagają przeładowania strony — działają po stronie klienta (JS).

**Prerequisites:** S-03, S-08

**Change ID:** DP-007

**Status:** proposed

**Decyzje architektoniczne:**
- Filtrowanie client-side (nie server-side) — mała liczba reguł (< 200), brak sensu na osobne zapytania
- Stan filtrów w URL params — `?status=FAIL&conn=1` — shareable link
- Komponent: pasek filtrów nad tabelą, 3 kontrolki: status multi-select, connection select, text search
- Licznik aktywnych filtrów widoczny na pasku

---

### S-08 — Connection badge na liście reguł

**Wynik:** W tabeli reguł na dashboardzie widoczna jest nazwa połączenia (lub "default")
jako badge przy każdej regule. Jeden rzut oka pokazuje z której bazy pochodzi reguła.

**Prerequisites:** S-03

**Change ID:** DP-008

**Status:** proposed

**Decyzje architektoniczne:**
- Nowa kolumna "Source" w tabeli reguł
- Badge: ikona + nazwa Connection albo "env" jeśli default
- Kliknięcie w badge filtruje dashboard do tego połączenia (łączy z S-07)

---

## Blocking unknowns — M-02

- **BU-03:** Czy `information_schema` jest dostępne dla użytkownika Supabase pooler?
  Supabase ogranicza niektóre widoki systemowe dla połączeń przez pooler (port 6543).
  Może wymagać direct connection (port 5432) tylko do introspection.
- **BU-04:** Limit długości custom SQL — czy potrzeba walidacji długości i timeout zapytania?
  Zabezpieczenie przed bardzo wolnymi zapytaniami wymaga `statement_timeout` w psycopg2.

---

## Done — M-01

- F-01, F-02, F-03, F-04 — deploy pipeline, whitenoise, Supabase (baza aplikacji później zmigrowana na Neon)
- H-01 — requirements.txt
- S-01 — US-01 end-to-end na produkcji
- S-02 — historia wyników per reguła
- S-03 — connection management przez UI

---
---
milestone_seq: 3
milestone_id: m-03-large-scale
milestone_status: open
main_goal: quality
north_star: S-11
top_blocker: repo-map
---

## Milestone

**M-03 — Large Scale & Legacy + AI-Native Teamwork**

Status: open
Źródło: kurs 10xDevs M4 + M5 — nowe rozdziały

Zakres: zastosowanie wzorca Wide Scan → Deep Focus, mapa projektu,
agent code review w CI/CD, Shared AI Registry dla zespółu BIT.

---

## At a glance — M-03

| ID | Slice | Prereqs | Status |
|---|---|---|—|
| S-09 | Repo map — Wide Scan, context/map/repo-map.md (M4L2) | — | done |
| S-10 | Agent code review w CI — GitHub Actions Composite Action (M5L2) | S-09 | done |
| S-11 | Shared AI Registry — skille DataPulse jako paczka npm (M5L4) ⭐ | S-10 | proposed |

---

## Slices — M-03

### S-09 — Repo map (Wide Scan)

**Wynik:** Dokument `context/map/repo-map.md` z mapą projektu DataPulse:
aktywne obszary, punkty wejścia, zależności, ryzyka, niezwiadome.
Gotowy do użycia przez agenta w kolejnych sesjach.

**Change ID:** repo-map

**Metoda:** Wide Scan z M4L2 — 3 artefakty robocze → synteza.

**Status:** in-progress

---

### S-10 — Agent code review w CI

**Wynik:** GitHub Actions workflow uruchamia agenta na każdy PR.
Agent ocenia diff według kryteriów z M5L2 i zostawia komentarz.

**Change ID:** ci-code-review

**Prereqs:** S-09 (mapa projektu jako kontekst dla agenta)

**Status:** done

---

### S-11

**Wynik:** Skille i reguły DataPulse spakowane jako paczka npm
w GitHub Packages. Zespół BIT instaluje przez `npm install`.

**Change ID:** shared-ai-registry

**Prereqs:** S-10

**Status:** proposed

---

## Milestone History

- **M-01** zamknięty 2026-10-25. Wszystkie slices done. Aplikacja live na Render.
  Post-MVP delivery: login/auth, side navbar, per-rule run, schedule, seed demo, dark UI.
- **M-02** zamknięty 2026-10-27. S-04 schema introspection, S-05 rule builder, S-06 custom SQL, S-07 filters, S-08 connection badge.
- **M-03** zamknięty 2026-10-28. S-09 repo-map (10x-repo-map skill), S-10 agent CI review. S-11 skipped (solo project).
- **M-04** zamknięty 2026-10-29. S-12 multi-tenancy, S-13 email notifications, S-14 MySQL, S-15 advanced scheduler, S-16 Slack Soon badge.
- **M-05** zamknięty 2026-10-28. S-18 Slack webhooks, S-19 check templates, S-20 REST API, S-21 alert digest, S-22 sparklines, S-23 row sampling, S-24 dbt integration. 70 plików, 11k+ linii kodu, pełny 10xWorkflow.

---
---
milestone_seq: 4
milestone_id: m-04-growth
milestone_status: done
main_goal: growth
north_star: S-12
top_blocker: multi-tenancy
---

## Milestone

**M-04 — Growth: Multi-tenancy, Notifications, MySQL, Advanced Scheduler**

Status: done
źródło: sesja robocza 2026-10-28

Zakres: pełna wielodzieżność (konta, rejestracja, reguły per użytkownik),
powiadomienia email, MySQL jako provider, zaawansowany scheduler,
Slack jako „Soon” w UI.

---

## At a glance — M-04

| ID | Slice | Prereqs | Status |
|---|---|---|---|
| S-12 | Multi-tenancy — konta użytkowników, reguły per osoba ⭐ | — | implemented |
| S-13 | Email notifications — alert na FAIL | S-12 | implemented |
| S-14 | MySQL support — MySQL jako monitored DB provider | — | implemented |
| S-15 | Advanced scheduler — 3x dziennie, cron-style opcje | — | implemented |
| S-16 | Slack notifications — Soon badge w UI + model stub | — | implemented |

---

## Slices — M-04

### S-12 — Multi-tenancy ⭐ (gwiazda M-04)

**Wynik:** Użytkownik może założyć konto przez formularz rejestracji.
Każdy user widzi wyłącznie swoje Rules i Connections.
Logowanie jest bezpieczne (HTTPS, CSRF, hasło hashowane).

**Change ID:** multi-tenancy

**Prereqs:** —

**Decyzje architektoniczne (do ustalenia w /10x-research):**
- Rule.user FK (nullable → required po migracji danych)
- Connection.user FK
- Rejestracja: prosty signup bez email verification (MVP) vs. z weryfikacją
- Migracja istniejących reguł/połączeń — przypisanie do pierwszego superusera

**Status:** implemented

**Wynik:** Po uruchomieniu sprawdzenia, jeśli reguła zwraca FAIL lub ERROR,
właściciel reguły dostaje email z nazwą reguły, statusem i zmierzoną wartością.

**Change ID:** email-notifications

**Prereqs:** S-12 (potrzebny email użytkownika)

**Decyzje architektoniczne (do ustalenia w /10x-research):**
- Backend email: Django SMTP (Render env vars) vs. SendGrid/Mailgun
- Per-rule toggle: Rule.notify_on_fail (bool, default False)
- Cooldown: nie wysyłać jeśli poprzedni email < 1h temu
- Szablon email: HTML vs. plain text

**Status:** implemented

---

### S-14 — MySQL support

**Wynik:** Użytkownik może dodać połączenie MySQL w UI (provider = mysql).
Reguły volume i freshness działają na MySQL tak samo jak na PostgreSQL.

**Change ID:** mysql-support

**Prereqs:** — (niezależny od multi-tenancy)

**Status:** implemented

---

### S-15 — Advanced scheduler

**Wynik:** Użytkownik wybiera harmonogram reguły spośród opcji:
1x/dzień, 2x/dzień, 3x/dzień, 6x/dzień, co godzinę, niestandardowy cron.
Każda opcja ma czytelny opis w UI.

**Change ID:** advanced-scheduler

**Prereqs:** — (niezależny)

**Decyzje architektoniczne (do ustalenia w /10x-research):**
- Model: rozszerzyć Rule o schedule_type + schedule_cron vs. osobny model Schedule
- Render Cron Job: jeden job co minutę (run_scheduled) vs. kilka jobów
- Walidacja cron expression w formularzu

**Status:** implemented

---

### S-16 — Slack notifications (Soon)

**Wynik:** W ustawieniach powiadomień widoczna jest opcja Slack z badge „Soon”.
Model SlackNotification istnieje w bazie (gotowy do aktywacji).

**Change ID:** slack-notifications

**Prereqs:** — (UI only + model stub)

**Status:** implemented

---
---
milestone_seq: 5
milestone_id: m-05-power-features
milestone_status: done
main_goal: value
north_star: S-18
top_blocker: slack-webhook
---

## Milestone

**M-05 — Power Features: Notifications, Templates, API, Observability**

Status: done
Źródło: research session 2026-10-28 — deep competitive analysis

Zakres: 7 funkcji które wyróżniają DataPulse na rynku:
Slack webhooks, check templates, REST API, alert digest, sparklines, row sampling, dbt integration.

---

## At a glance — M-05

| ID | Slice | Prereqs | Status |
|---|---|---|---|
| S-18 | Slack/Teams webhook notifications ⭐ | — | implemented |
| S-19 | Check templates — null, uniqueness, referential integrity | — | implemented |
| S-20 | REST API + API keys | — | implemented |
| S-21 | Alert digest — group notifications per run | S-18 | implemented |
| S-22 | Trend sparklines — history charts in rule list | — | implemented |
| S-23 | Row sampling on failure — show example failing rows | — | implemented |
| S-24 | dbt webhook integration | S-20 | implemented |

---

## Deferred (future milestones)

- Schema drift detection (M-06)
- Team/workspace model (M-06)
- ML anomaly detection (M-07)
- Data contracts (M-07)
- Cross-table consistency (M-06)

---
---
milestone_seq: 6
milestone_id: m-06-rule-builder-ux
milestone_status: done
main_goal: ux
north_star: S-30
top_blocker: rule-wizard
---

## Milestone

**M-06 — Rule Builder UX: Wizard, Preview, Tags, Severity, Clone**

Status: done
Źródło: sesja robocza 2026-10-28

| ID | Slice | Prereqs | Status |
|---|---|---|---|
| S-25 | Live preview — test rule before saving | — | implemented |
| S-26 | Rule description field | — | implemented |
| S-27 | Rule severity — critical/warning/info | — | implemented |
| S-28 | Rule tags — filter and group | — | implemented |
| S-29 | Clone rule — duplicate with one click | — | implemented |
| S-30 | Rule wizard — 3-step form ⭐ | S-25,S-26,S-27,S-28 | implemented |

---
---
milestone_seq: 8
milestone_id: m-08-certification-readiness
milestone_status: open
main_goal: quality
north_star: S-31
top_blocker: github-pr-verification
updated: 2026-12-29
---

## Milestone

**M-08 — Certification readiness: 10xBuilder, 10xArchitect, 10xChampion**

Status: in-progress
Źródło: pakiet planowania przygotowany na potrzeby jednego kompletnego zgłoszenia certyfikacyjnego.

Zakres: domknąć testy i dokumentację Buildera, wykonać małą zachowującą zachowanie zmianę granicy domenowej dla Architecta, oraz włączyć i ocenić AI code review dla Champion. Ustawienia GitHuba, sprawdzenie Rendera i samo wysłanie formularza pozostają ręcznymi bramkami.

### At a glance — M-08

| ID | Slice | Prereqs | Status |
|---|---|---|---|
| S-31 | Builder — test readiness, CI baseline i dokumentacja | — | implemented |
| S-32 | Architect — czysta granica ewaluacji reguł | S-31 | implemented |
| S-33 | Champion — AI review, evals i bramka PR | S-31 | in-progress |

### S-31 — Builder test readiness

**Wynik:** CI działa z katalogu głównego repozytorium; testy izolacji użytkowników pokrywają uruchomienie reguł; README, PRD, tech stack i plan testów opisują aktualną aplikację.

**Change ID:** builder-test-readiness

**Prerequisites:** —

**Status:** implemented

### S-32 — Architect check-evaluation boundary

**Wynik:** Czyste reguły ewaluacji wydzielone z warstwy zapytań w `monitor/services.py`, bez przenoszenia SQL ani otwierania połączeń poza ten plik; zachowanie zabezpieczone testami i opisane artefaktami domenowymi.

**Change ID:** architect-check-engine

**Prerequisites:** S-31

**Status:** implemented

### S-33 — Champion AI review gate

**Wynik:** Stałe przypadki Promptfoo oceniają recenzenta, workflow uruchamia się na PR, a strukturalny werdykt `fail` powoduje niezaliczenie wymaganego checka.

**Change ID:** champion-review-gate

**Prerequisites:** S-31

**Status:** in-progress

**Manual gate:** GitHub secret, branch protection, rzeczywisty PR i końcowe zgłoszenie opisano w `context/certification/manual-checklist.md`.
