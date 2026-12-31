# Architect Report — S-32: Check Evaluation Boundary

**Status:** implemented and merged. Implementation commit `eb06b7b`, merged to `master` in `c2d87a8` (repo `JacekWysopal/data-pulse`). This report covers the implemented boundary and verified test evidence.  
**Forma:** zwięzły two-pager złożony z czterech artefaktów modułu 4 (mapa L2, research L3, plan refaktoryzacji L4, notatki domenowe L5); autor potrafi obronić decyzje i ograniczenia poniżej.

## 1. Mapa repozytorium (L2)

[`context/map/repo-map.md`](../../map/repo-map.md) pokazuje główne możliwości produktu i granice modułów. Historyczny Wide Scan wskazywał C2 (`monitor/services.py`, uruchamianie sprawdzeń) oraz P2 (modele/migracje) jako strefy ryzyka; metryki są oznaczone jako historyczne i nie zostały przeliczone.

Ukierunkowana aktualizacja S-32 dodała krawędź zależności C2 → D1: `monitor/services.py` importuje i wywołuje czyste predykaty z `monitor/domain/check_evaluation.py`. `monitor/views.py` pozostaje wspólnym wejściem HTTP; mapowanie na kod i ograniczenia opisuje [`evidence/3-structure.md`](../../map/evidence/3-structure.md). Mapa odnotowuje implementację `eb06b7b` (merged `c2d87a8`), obecną w `HEAD`.

## 2. Research wybranego ficzera (L3)

[`research.md`](research.md) analizuje przepływ oceny reguł przed zmianą: `_check_rule()` wybiera custom SQL albo volume/freshness, `_check_custom_sql()` i `_check_volume_freshness()` wykonują zapytania i interpretują wyniki, a `preview_rule()` oraz ścieżki uruchomień (`run_single_rule`, `run_checks_for_user`, `run_all_checks`, scheduler) korzystają z tych samych predykatów.

Research identyfikuje ograniczenia z `AGENTS.md` (SQL i połączenia do monitorowanej bazy pozostają w `monitor/services.py`), istniejące testy charakterystyki oraz ryzyka: równość progów, brak wieku przy aktywnym limicie, brak wiersza custom SQL i wartości false-like, `Decimal` przed konwersją na `float`. Wniosek: najmniejszy bezpieczny seam to wydzielenie wyłącznie czystych decyzji o wyniku, bez przenoszenia I/O.

## 3. Plan refaktoryzacji (L4)

[`plan.md`](plan.md) (skrót: [`plan-brief.md`](plan-brief.md)) dzieli zmianę na dwie fazy:

1. **Charakteryzacja i ekstrakcja** — najpierw testy granic `RuleEvaluationDomainTest`, potem `monitor/domain/check_evaluation.py` z `volume_rule_fails(...)` i `custom_sql_fails(...)`; `monitor/services.py` deleguje wyłącznie decyzje i zachowuje SQL, kursory, połączenia, błędy, próbkowanie, persystencję oraz powiadomienia.
2. **Artefakty domenowe** — aktualizacja mapy, notatki `context/domain/` i ten raport; bez migracji, nowych zależności, zmian endpointów/UI ani zmian kontraktu wyników.

Zakres wyklucza przenoszenie SQL/połączeń, konsolidację orkiestratorów i przepisywanie `services.py`. Kryteria weryfikacji obejmują testy jednostkowe domeny, pełny zestaw `monitor` i ręczne potwierdzenie granicy domenowej.

## 4. Notatki o domenie (L5)

[`monitoring-bounded-context.md`](../../domain/monitoring-bounded-context.md) opisuje odpowiedzialność kontekstu: użytkownik definiuje własne reguły i połączenia, aplikacja przechowuje historię, a monitorowana baza jest zewnętrznym źródłem danych. Rozróżnia uruchomienia użytkownika (`run_checks_for_user`, zakres właściciela), pojedynczej reguły, globalny scheduler (`run_scheduled`) oraz osobną, nieograniczoną usługę `run_all_checks()`.

[`check-evaluation.md`](../../domain/check-evaluation.md) definiuje pojęcia i niezmienniki czystej polityki: minimalny count jest spełniony przy równości, wiek równy maksimum przechodzi, brak wieku przy ustawionym limicie oznacza FAIL, brak wiersza custom SQL i wartości false-like oznaczają FAIL, a `Decimal` jest porównywany przed konwersją do `float`. Domena nie importuje Django, modeli ani sterowników DB; mapowanie statusów `OK`/`FAIL`/`ERROR`, persystencja i powiadomienia pozostają w `monitor/services.py`.

## Boundary and scope summary

| Before | After |
|---|---|
| `monitor/services.py` executed SQL and made inline threshold/false-like decisions. | `monitor/services.py` still owns SQL, drivers, connections, error/status mapping, result persistence, and notification orchestration; it delegates only the decisions to `monitor/domain/check_evaluation.py`. |

The domain module imports only `decimal.Decimal`; it contains no Django, model, SQL, driver, cursor, or connection code. No endpoint, model, migration, dependency, or public service result contract was moved or added. No performance improvement is claimed or measured.

## Verification evidence

All commands used the sanitized local environment; tests used SQLite and mocks, not a real monitored database.

1. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py check` — passed; no issues.
2. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py test monitor.tests.RuleEvaluationDomainTest --verbosity=2` — 8 tests passed.
3. `DATABASE_URL='' MONITORED_DATABASE_URL='' SECRET_KEY='ci-secret-key-not-for-production' DEBUG='True' uv run python manage.py test monitor --parallel 4 --verbosity=1` — 370 tests ran, `OK (skipped=1)`.
4. GitHub Actions CI on PR #1 (`52390562037`) — success; implementation commit `eb06b7b` included in merged `master` via `c2d87a8`.

## Revision and verification limits

The implementation commit is `eb06b7b` (merged into `master` via `c2d87a8`, PR #1); this report was updated in `92d9549` to record the actual implementation SHA and current test evidence. Local checks and GitHub Actions CI are verified; CI PR #1 (`52390562037`) ran on PR head `11a12b6`, which contains `eb06b7b`. Independent human code review was completed on 2026-12-31 ([issue #12 comment](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391); verdict APPROVE WITH MINOR COMMENTS — documentation-only findings addressed in a follow-up commit).
