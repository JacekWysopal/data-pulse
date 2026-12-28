---
project: "DataPulse"
version: 1
status: draft
created: 2026-09-17
context_type: greenfield
product_type: web-app
target_scale:
  users: small
  qps: low
  data_volume: small
timeline_budget:
  mvp_weeks: 3
  hard_deadline: null
  after_hours_only: true
---

## Vision & Problem Statement

Osoby pracujące z danymi — BI developerzy, data engineerzy — nie mają prostego narzędzia do weryfikacji, czy dane w tabelach PostgreSQL lub MySQL są aktualne i kompletne. Odkrycie problemu z jakością danych następuje zbyt późno: po tym jak błędne lub nieświeże dane trafiają do raportów i dashboardów. Dziś sprawdzanie świeżości i wolumenu odbywa się ręcznie — przez `SELECT COUNT(*)`, `MAX(updated_at)` i podobne zapytania uruchamiane ad hoc, per tabela, bez historii wyników.

Brakującym ogniwem jest narzędzie, które zamienia te jednorazowe zapytania w trwałe, nazwane reguły i pozwala uruchamiać je ręcznie lub harmonogramem, zobaczyć wynik per reguła i prześledzić historię w czasie. DataPulse jest aplikacją webową Django z rejestracją i logowaniem; użytkownicy zarządzają własnymi połączeniami oraz regułami. Aplikacja obsługuje też API i opcjonalne powiadomienia e-mail/Slack.

## User & Persona

**Primary persona:** BI developer lub data engineer pracujący w organizacji używającej PostgreSQL lub MySQL jako źródła danych dla raportów i dashboardów. Zna SQL, rozumie strukturę swoich baz danych. Sprawdza jakość danych przed oddaniem pracy, po incydencie z błędnymi danymi lub w ramach rutynowego monitoringu. Nie potrzebuje narzędzia enterprise — potrzebuje czegoś, co działa szybko i nie wymaga konfigurowania infrastruktury.

## Success Criteria

### Primary
Zalogowany użytkownik definiuje własne reguły dla tabel PostgreSQL lub MySQL, uruchamia je ręcznie albo korzysta z harmonogramu i widzi status per reguła (OK / FAIL / ERROR / NEVER RUN) z wartością zmierzoną obok progu. Historia jest zapisywana w bazie aplikacji; użytkownik widzi wyłącznie własne reguły i wyniki.

### Secondary
Możliwość drill-down na historię konkretnej reguły — tabela lub wykres ostatnich N wyników w czasie z możliwością oceny trendu.

### Guardrails
- Connection stringi do monitorowanych baz są danymi wrażliwymi. UI pokazuje zamaskowany URL; wartości nie mogą trafiać do logów, odpowiedzi HTTP, dokumentacji ani repozytorium. Połączenia monitorowane są oddzielone od konfiguracji bazy aplikacji.
- Błąd połączenia z bazą lub błąd pojedynczego zapytania SQL nie crasha aplikacji — użytkownik widzi czytelny komunikat błędu dla danej reguły, pozostałe reguły są sprawdzane dalej.

## User Stories

### US-01: Pierwsze sprawdzenie

- **Given** zalogowany użytkownik ma własne połączenie PostgreSQL lub MySQL oraz co najmniej jedną przypisaną do niego regułę
- **When** klika przycisk „Uruchom sprawdzenie"
- **Then** aplikacja wykonuje zapytania do monitorowanej bazy dla reguł tego użytkownika i wyświetla status (OK / FAIL / ERROR) z wartością zmierzoną obok progu

#### Acceptance Criteria
- Każda reguła wyświetla status (OK / FAIL / ERROR) i zmierzoną wartość (np. „12 340 wierszy, próg: 10 000" lub „3h temu, próg: 1h")
- Błąd połączenia z bazą wyświetla komunikat zamiast krachu aplikacji
- Błąd dla jednej reguły nie zatrzymuje sprawdzania pozostałych

### US-02: Diagnoza problemu przez historię reguły

- **Given** sprawdzenie zakończyło się i co najmniej jedna reguła ma status FAIL
- **When** użytkownik klika w tę regułę
- **Then** widzi historię jej wyników z ostatnich przebiegów — timestamp, status, wartość zmierzona

#### Acceptance Criteria
- Historia jest posortowana od najnowszego do najstarszego
- Każdy wpis zawiera: timestamp przebiegu, status (OK / FAIL / ERROR), zmierzoną wartość
- Brak historii (reguła NEVER RUN) wyświetla odpowiedni komunikat

## Functional Requirements

### Konfiguracja połączenia
- FR-001: Zalogowany użytkownik może tworzyć i zarządzać własnymi połączeniami do PostgreSQL/MySQL przez UI. Konfiguracja bazy aplikacji pozostaje oddzielna i używa `DATABASE_URL`. Priority: must-have.
  > Aktualna implementacja przechowuje połączenia monitorowane jako rekordy `Connection` należące do użytkownika. URL jest maskowany w UI; poświadczeń nie należy umieszczać w repozytorium, logach ani dokumentacji.

### Zarządzanie regułami
- FR-002: Użytkownik może dodać regułę monitoringu dla tabeli (schemat.tabela + opcjonalna kolumna timestampowa + opcjonalna minimalna liczba wierszy; co najmniej jeden z dwóch warunków wymagany). Priority: must-have.
  > Socratic: Counter-argument: "Co jeśli użytkownik nie zna nazwy kolumny timestampowej?" Resolution: pole opcjonalne — reguła tylko wolumenu jest w pełni poprawna.

- FR-003: Użytkownik może edytować istniejącą regułę. Priority: must-have.
  > Socratic: Counter-argument: "Edycja powinna tworzyć nową wersję reguły." Resolution: edycja in-place wystarczy w MVP — wersjonowanie reguł to post-MVP.

- FR-004: Użytkownik może usunąć regułę. Priority: must-have.
  > Aktualna implementacja: `RuleResult.rule` używa `CASCADE`, więc usunięcie reguły usuwa również jej historię wyników.

### Uruchamianie sprawdzeń
- FR-005: Zalogowany użytkownik może uruchomić jednym kliknięciem wszystkie własne reguły. Priority: must-have.
  > Uruchomienie ręczne/UI/API przechodzi przez `run_checks_for_user(user)`. Scheduler jest osobną, globalną ścieżką; `run_scheduled` wybiera należne reguły i wywołuje `run_single_rule(rule)`. `run_all_checks()` pozostaje osobną usługą.

### Widok statusu
- FR-006: Użytkownik widzi listę reguł ze statusem per reguła (OK / FAIL / NEVER RUN / ERROR) po ostatnim przebiegu. Priority: must-have.
  > Socratic: Counter-argument: "NEVER RUN to zbędny status — wystarczy brak daty." Resolution: explicit status jest czytelniejszy niż pusta data.

- FR-007: Użytkownik widzi dla każdej reguły zmierzoną wartość (liczba wierszy lub wiek ostatniego rekordu) obok zdefiniowanego progu. Priority: must-have.
  > Socratic: Counter-argument: "Samo OK/FAIL wystarczy." Resolution: odrzucone — wartość zmierzona jest krytyczna do diagnozy problemu.

### Historia wyników
- FR-008: Użytkownik widzi podsumowanie każdego przebiegu (timestamp + liczba OK / liczba FAIL / liczba ERROR). Priority: must-have.
  > Socratic: Counter-argument: "Historia jest zbędna przy ręcznym uruchamianiu." Resolution: historia pozwala wykryć wzorce i udokumentować jakość danych.

- FR-009: Użytkownik może kliknąć w regułę i zobaczyć historię jej wyników w czasie (tabela lub wykres ostatnich N przebiegów). Priority: must-have.
  > Socratic: Counter-argument: "Drill-down to nice-to-have." Resolution: uznane za must-have — bez drill-down historia przebiegów jest mało użyteczna diagnostycznie.

## Non-Functional Requirements

- Connection stringi do monitorowanych baz są danymi wrażliwymi: nie wolno wyświetlać ich w postaci jawnej ani zapisywać w logach, odpowiedziach HTTP, dokumentacji lub repozytorium. Baza aplikacji i monitorowane połączenia są odrębnymi zasobami.
- Błąd dla pojedynczej reguły (timeout zapytania, nieistniejąca tabela, brak uprawnień) nie przerywa przebiegu dla pozostałych reguł — każdy błąd jest rejestrowany osobno ze statusem ERROR.
- Aplikacja pozostaje użyteczna przy ~50 regułach bez zauważalnego spowolnienia UX (sekwencyjne zapytania, akceptowalny czas oczekiwania).
- Użytkownicy korzystają z aplikacji Django po zalogowaniu. Widoki i API muszą ograniczać reguły, połączenia, schematy oraz wyniki do właściciela; klucz API reprezentuje konkretnego użytkownika.

## Business Logic

**Reguła domeny:** Aplikacja ocenia tabele w monitorowanych bazach PostgreSQL/MySQL względem progów zdefiniowanych przez użytkownika i zapisuje wyniki OK, FAIL lub ERROR. Reguły obejmują kontrolę wolumenu/świeżości oraz własne zapytania `SELECT`.

Dla reguły wolumenu: aplikacja mierzy liczbę wierszy w tabeli i porównuje z progiem minimalnym — FAIL jeśli liczba wierszy jest niższa od progu. Dla reguły freshness: aplikacja mierzy wiek ostatniego rekordu w kolumnie timestampowej wskazanej przez użytkownika i porównuje z progiem maksymalnego wieku — FAIL jeśli ostatni rekord jest starszy niż próg. Gdy reguła definiuje oba warunki jednocześnie, wynik jest FAIL jeśli którykolwiek z warunków nie jest spełniony.

Wynik każdego przebiegu jest utrwalany w bazie aplikacji — SQLite lokalnie/testowo albo bazie skonfigurowanej przez `DATABASE_URL` w środowisku wdrożeniowym — wraz z timestampem, statusem i zmierzonymi wartościami. Baza aplikacji przechowuje m.in. użytkowników, reguły, połączenia oraz historię; nie jest bazą monitorowaną.

## Access Control

Aplikacja używa uwierzytelniania Django: rejestracji/logowania dla UI oraz kluczy API dla endpointów REST. Reguły, połączenia i integracje są przypisane do użytkownika; widoki i API weryfikują własność przed odczytem lub modyfikacją. Klucze API są przechowywane jako hashe. Nie ma modelu organizacji, współdzielonych przestrzeni roboczych ani hierarchii ról dla zwykłych kont; dostęp administracyjny Django jest odrębny.

## Non-Goals (aktualny zakres)

- **Organizacje, współdzielone przestrzenie robocze i role zespołowe** — własność jest przypisana do pojedynczego konta użytkownika.
- **SSO/MFA i zaawansowane zarządzanie tożsamością** — w aplikacji używane jest uwierzytelnianie Django.
- **Wersjonowanie reguł** — edycja zmienia bieżącą konfigurację; historia zmian definicji nie jest przechowywana.
- **Status `WARNING` jako wynik sprawdzenia** — wyniki mają status `OK`, `FAIL` lub `ERROR`; `WARNING` jest poziomem ważności reguły, nie statusem przebiegu.
- **Równoległe wykonywanie reguł** — reguły są wykonywane sekwencyjnie.
- **Silniki monitorowane inne niż PostgreSQL i MySQL** — nie są obecnie obsługiwane.
- **Funkcje AI w aplikacji produktowej** — ewentualne narzędzia przeglądu kodu w CI są elementem procesu repozytorium, a nie funkcją DataPulse.

## Current Implementation Notes

1. Usunięcie reguły usuwa jej wyniki przez relację `RuleResult.rule` z `on_delete=CASCADE`.
2. Widok historii i endpoint wyników API udostępniają maksymalnie 20 ostatnich wyników.
