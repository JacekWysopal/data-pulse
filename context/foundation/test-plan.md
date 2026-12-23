# DataPulse — Test Plan

## Primary quality risk

Najważniejsze ryzyko to naruszenie izolacji między użytkownikami: uruchomienie przez użytkownika A reguły, połączenia albo odczytu wyników należących do użytkownika B. Testy mają chronić granice własności w widokach, API i usłudze uruchamiania sprawdzeń.

## Środowisko i bezpieczeństwo testów

- Django tworzy osobną testową bazę SQLite dla standardowego zestawu.
- Testy usługowe podstawiają mocki/test doubles dla otwierania połączenia i ewaluacji reguły; test regresyjny izolacji mockuje bezpośrednio `monitor.services._open_conn` oraz `_check_rule`. Standardowy zestaw nie kontaktuje się z rzeczywistą bazą monitorowaną.
- Test regresyjny izolacji używa wyłącznie syntetycznych znaczników połączeń i mocków. Nie wpisuj rzeczywistych connection stringów do testów, logów ani dokumentacji.
- Przed lokalnymi poleceniami `manage.py` ustaw poniższe bezpieczne wartości w PowerShell; uruchamiaj polecenia przez `uv`:

```powershell
$env:DATABASE_URL = ''
$env:MONITORED_DATABASE_URL = ''
$env:SECRET_KEY = 'ci-secret-key-not-for-production'
$env:DEBUG = 'True'

uv run python manage.py check
uv run python manage.py test monitor.tests.RunChecksViewTest monitor.tests.RunChecksForUserIsolationTest
uv run python manage.py test monitor --verbosity=2
```

`uv run pip-audit` sprawdza zależności. Wyniki audytu należy odnotować; nie pomijaj ani nie osłabiaj testów w celu uzyskania zielonego wyniku.

## Pokrycie izolacji

### Testy istniejące przed S-31, faza 2

| Obszar | Testy | Chroniona własność |
|---|---|---|
| Reguły | `PerUserIsolationTest.test_rule_edit_other_user_404`, `test_rule_delete_other_user_404`; `UserIsolationTest.test_api_rules_filtered` | Użytkownik nie edytuje ani nie usuwa cudzej reguły; lista API zwraca wyłącznie własne reguły. |
| Pojedyncze uruchomienie | `UserIsolationTest.test_run_single_requires_ownership`, `ApiEndpointsTest.test_run_rule_other_user_returns_404` | Użytkownik nie może uruchomić cudzej reguły przez UI/API. |
| Połączenia | `PerUserIsolationTest.test_connection_list_hides_other_user`, `test_connection_edit_other_user_404`, `test_connection_delete_other_user_404` | Lista, edycja i usuwanie połączeń są ograniczone do właściciela. |
| Historia i wyniki | `PerUserIsolationTest.test_rule_history_other_user_404`, `ApiEndpointsTest.test_get_results_other_user_rule_returns_404` | Historia oraz wyniki cudzej reguły nie są dostępne. |
| Schemat | `PerUserIsolationTest.test_api_schema_tables_other_user_404` | Introspekcja schematu nie przyjmuje połączenia innego użytkownika. |
| Harmonogram | `RunScheduledCommandTest` | Komenda wybiera reguły, których harmonogram pasuje do bieżącej minuty, i wywołuje `run_single_rule()` dla pasujących reguł. |

### Testy dodane w S-31, faza 2

- `RunChecksViewTest.test_run_all_redirects_to_dashboard` sprawdza, że widok przekazuje zalogowanego `self.user` do `run_checks_for_user()`.
- `RunChecksForUserIsolationTest.test_run_checks_for_user_processes_only_requested_users_rules` tworzy użytkowników A i B, ich osobne reguły i syntetyczne połączenia, mockuje `_open_conn` oraz `_check_rule` i potwierdza, że usługa otwiera/ocenia wyłącznie połączenie/regułę A oraz zapisuje tylko wynik A.

## Ścieżki uruchamiania

- Ręczne uruchomienie „Run Checks” w UI oraz endpoint API „run-all” wywołują `run_checks_for_user(user)` i są ograniczone do reguł danego użytkownika.
- Uruchomienie pojedynczej reguły przez UI/API sprawdza własność i wywołuje `run_single_rule(rule)`.
- `run_scheduled` jest ścieżką globalną: wybiera włączone reguły wszystkich użytkowników, sprawdza harmonogram i wywołuje `run_single_rule(rule)` dla każdej należnej reguły. Nie należy zmieniać go w ścieżkę ograniczoną do użytkownika.
- `run_all_checks()` jest osobną, nieograniczoną usługą; nie jest punktem wejścia komendy `run_scheduled`.

## Ręczna weryfikacja na stagingu

Używaj wyłącznie kont testowych i nietprodukcyjnych połączeń. Potwierdź, że A widzi i uruchamia tylko własne reguły, a próby odczytu/edycji historii, reguł, połączeń i schematu B są odrzucane. Zweryfikuj również API key użytkownika A oraz globalny wybór należnych reguł przez scheduler. Nie oznaczaj tych czynności jako wykonanych bez rzeczywistej weryfikacji właściciela.
