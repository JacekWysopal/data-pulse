---
topic: "Architect slice: separate pure rule evaluation from monitored-database execution"
researcher: pi
git_commit: 819ba27
branch: dev
repository: data-pulse
tags: [research, architect, domain, refactoring, tests]
status: complete
---

# Research: Check-evaluation boundary

## Summary

`monitor/services.py` zawiera dwie odpowiedzialności: wykonywanie zapytań do monitorowanej bazy i orkiestrację przypadków użycia Django (zapis `CheckRun`/`RuleResult`, zakres użytkownika, powiadomienia). Najbezpieczniejszym wycinkiem Architecta jest wydzielenie wyłącznie czystych predykatów wyniku do `monitor/domain/check_evaluation.py`. Zapytania SQL, psycopg2/pymysql oraz otwieranie połączeń pozostają w `monitor/services.py`, zgodnie z twardymi regułami repozytorium.

## Current flow

- `monitor/services.py:194-198` — `_check_rule()` wybiera custom SQL albo volume/freshness.
- `monitor/services.py:243-309` — `_check_custom_sql()` wykonuje SELECT, interpretuje brak wiersza i wartości false-like oraz próbuje pobrać próbkę.
- `monitor/services.py:311-375` — `_check_volume_freshness()` wykonuje COUNT/MAX, klasyfikuje progi i pobiera próbkę tylko przy FAIL.
- `monitor/services.py:377-440` — `preview_rule()` sprawdza właściciela połączenia i wywołuje silnik bez zapisu wyników.
- `monitor/services.py:442-705` — uruchomienia zapisują wyniki i obsługują powiadomienia; `run_checks_for_user()` ma zakres użytkownika. Globalny scheduler `monitor/management/commands/run_scheduled.py` wybiera należne reguły wszystkich użytkowników i wywołuje `run_single_rule(rule)`; `run_all_checks()` jest osobną, nieograniczoną usługą.
- `monitor/tests.py` ma istniejące testy dla progów, custom SQL, błędów DB, próbkowania, preview, PostgreSQL i MySQL.

## Repo constraints

- `AGENTS.md`: `services.py` jest jedynym plikiem otwierającym połączenie do monitorowanej bazy; surowe SQL należy trzymać w warstwie usług.
- Brak migracji i zmian endpointów jest wymagany dla tego slice'a.
- Publiczne entrypointy `preview_rule`, `run_single_rule`, `run_checks_for_user`, `run_all_checks`, `get_schema_tables` i `get_schema_columns` muszą pozostać w `monitor/services.py`.
- Nie zmieniać konwencji wyniku: `status`, `row_count`, `last_record_age_hours`, `error_message`, `sample_rows`.

## Proposed seam

Nowy moduł `monitor/domain/check_evaluation.py` zawiera tylko funkcje bez I/O:

- `volume_rule_fails(*, row_count, min_row_count, age_hours, max_age_hours) -> bool` — FAIL, gdy skonfigurowany próg minimum jest przekroczony w dół albo skonfigurowany maksymalny wiek jest przekroczony (włącznie z brakiem wieku). Brak skonfigurowanego warunku nie powoduje FAIL.
- `custom_sql_fails(*, has_row, value) -> bool` — pusty wynik oznacza FAIL; zachować obecny zestaw false-like wartości i normalizację tekstu (`strip().lower()`).

Moduł domenowy nie importuje Django, modeli ani sterowników DB. `services.py` nadal pobiera pomiary i ustawia `RuleResult.Status`, korzystając z predykatów. Te kontrakty trzeba przypiąć testami przed zmianą.

## Risks and verification

- Równość progu nie może zmienić znaczenia: count równy minimum pozostaje OK; wiek równy maksimum pozostaje OK; `age_hours is None` przy aktywnym progu freshness pozostaje FAIL.
- Brak wiersza z custom SQL pozostaje FAIL i nadal uruchamia dotychczasową ścieżkę próbkowania.
- Kiedy oba warunki volume/freshness są skonfigurowane, FAIL jednego z nich nadal daje końcowy FAIL.
- Testy istniejące w `monitor/tests.py` są charakterystyką przed refaktoryzacją; dodać testy jednostkowe dla czystych granic i uruchomić pełną suite.

## Conclusion

To jest mała refaktoryzacja domenowa o stabilnym kontrakcie i małym promieniu rażenia. Nie wyodrębnia SQL ani integracji DB, nie zmienia zachowania użytkownika i nie wymaga migracji.
