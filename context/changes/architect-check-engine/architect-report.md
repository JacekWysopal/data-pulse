# Architect Report — S-32: Check Evaluation Boundary

**Status:** implemented and merged. Implementation commit `eb06b7b`, merged to `master` in `c2d87a8` (repo `JacekWysopal/data-pulse`).  
**Forma:** zwięzły two-pager złożony z czterech artefaktów modułu 4; autor potrafi obronić każdą decyzję i ograniczenie poniżej.

## 1. Mapa repozytorium (L2)

[`context/map/repo-map.md`](../../map/repo-map.md) pokazuje główne możliwości produktu i granice modułów. Historyczny Wide Scan wskazywał C2 (`monitor/services.py`, uruchamianie sprawdzeń) oraz P2 (modele/migracje) jako strefy ryzyka; te metryki są oznaczone jako historyczne i nie zostały przeliczone.

Ukierunkowana aktualizacja S-32 dodała krawędź zależności C2 → D1: `monitor/services.py` importuje i wywołuje czyste predykaty z nowego `monitor/domain/check_evaluation.py`. `monitor/views.py` pozostaje wspólnym wejściem HTTP, a mapowanie na kod i ograniczenia są opisane w [`evidence/3-structure.md`](../../map/evidence/3-structure.md). Mapa odnotowuje faktyczny stan: implementacja `eb06b7b` (merged `c2d87a8`), obecna w `HEAD`.

## 2. Research wybranego ficzera (L3)

[`research.md`](research.md) analizuje przepływ oceny reguł przed zmianą: `_check_rule()` wybiera custom SQL albo volume/freshness, `_check_custom_sql()` i `_check_volume_freshness()` wykonują zapytania i jednocześnie interpretują wyniki, a `preview_rule()` oraz ścieżki uruchomień (`run_single_rule`, `run_checks_for_user`, `run_all_checks`, scheduler) korzystają z tych samych predykatów.

Research identyfikuje ograniczenia z `AGENTS.md` (SQL i połączenia do monitorowanej bazy pozostają w `monitor/services.py`), istniejące testy charakterystyki oraz ryzyka: równość progów, brak wieku przy aktywnym limicie, brak wiersza custom SQL i wartości false-like, `Decimal` przed konwersją na `float`. Wniosek: najmniejszy bezpieczny seam to wydzielenie wyłącznie czystych decyzji o wyniku, bez przenoszenia I/O.

## 3. Plan refaktoryzacji (L4)

[`plan.md`](plan.md) (skrót: [`plan-brief.md`](plan-brief.md)) dzieli zmianę na dwie fazy:

1. **Charakteryzacja i ekstrakcja** — najpierw testy granic `RuleEvaluationDomainTest`, potem `monitor/domain/check_evaluation.py` z `volume_rule_fails(...)` i `custom_sql_fails(...)`; `monitor/services.py` deleguje wyłącznie decyzje i zachowuje SQL, kursory, połączenia, błędy, próbkowanie, persystencję oraz powiadomienia.
2. **Artefakty domenowe** — aktualizacja mapy, notatki `context/domain/` i ten raport; bez migracji, nowych zależności, zmian endpointów/UI ani zmian kontraktu wyników.

Zakres świadomie wyklucza przenoszenie SQL/połączeń, konsolidację orkiestratorów i przepisywanie `services.py`. Kryteria weryfikacji obejmują testy jednostkowe domeny, pełny zestaw `monitor` i ręczne potwierdzenie granicy domenowej.

## 4. Notatki o domenie (L5)

[`monitoring-bounded-context.md`](../../domain/monitoring-bounded-context.md) opisuje odpowiedzialność kontekstu: użytkownik definiuje własne reguły i połączenia, aplikacja przechowuje historię, a monitorowana baza jest zewnętrznym źródłem danych. Rozróżnia uruchomienia użytkownika (`run_checks_for_user`, zakres właściciela), pojedynczej reguły, globalny scheduler (`run_scheduled`) oraz osobną, nieograniczoną usługę `run_all_checks()`.

[`check-evaluation.md`](../../domain/check-evaluation.md) definiuje pojęcia i niezmienniki czystej polityki: minimalny count jest spełniony przy równości, wiek równy maksimum przechodzi, brak wieku przy ustawionym limicie oznacza FAIL, brak wiersza custom SQL i wartości false-like oznaczają FAIL, a `Decimal` jest porównywany przed konwersją do `float`. Domena nie importuje Django, modeli ani sterowników DB; mapowanie statusów `OK`/`FAIL`/`ERROR`, persystencja i powiadomienia pozostają w `monitor/services.py`.

## Weryfikacja i ograniczenia

- `RuleEvaluationDomainTest`: 8 testów granic bez bazy; pełny zestaw `monitor`: **370 testów** w momencie implementacji (`OK (skipped=1)`; obecnie **371** po teście regresyjnym z PR #14); `manage.py check` bez zastrzeżeń. Testy używają SQLite i mocków, nie łączą się z monitorowaną bazą.
- GitHub Actions CI na PR #1 (`52390562037`): sukces na head `11a12b6`, który zawiera implementację `eb06b7b`; merge do `master` w `c2d87a8`. Raport zaktualizowany w `92d9549`.
- Niezależny human review zakończony 2026-12-31: [komentarz w issue #12](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391), werdykt **APPROVE WITH MINOR COMMENTS**; uwagi dokumentacyjne wdrożone w PR #14.
- Brak deklaracji poprawy wydajności; historyczne metryki mapy nie są przeliczane; żadne SQL, połączenie, endpoint, model, migracja ani zależność nie zostały przeniesione lub dodane.
