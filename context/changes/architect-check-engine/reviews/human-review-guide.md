# Niezależny review człowieka — S-32 Architect (`architect-check-engine`)

Dziękuję, że pomagasz! To krótki, **niezależny** przegląd zmian w publicznym repozytorium DataPulse. Nie musisz znać całego projektu ani umieć programować w Django — wystarczy przeczytać wskazane pliki i odpowiedzieć na pytania z checklisty. **Nie jesteś autorem tych zmian**, więc Twoja ocena jest niezależna.

- **Czas:** ok. 15–20 minut.
- **Gdzie oddać review:** skomentuj issue **#12**: https://github.com/JacekWysopal/data-pulse/issues/12
- **Konto GitHub:** potrzebne jest zwykłe, darmowe konto GitHub (możesz je założyć w 2 minuty). Repozytorium jest publiczne, więc **nie potrzebujesz uprawnień do zapisu, forka ani instalowania czegokolwiek** — wystarczy komentarz pod issue. Jeśli nie chcesz zakładać konta, napisz do właściciela — ustalimy alternatywę, ale komentarz z konta GitHub jest najlepszym, publicznym dowodem.
- **Czego nie robisz:** nie musisz uruchamiać aplikacji, testów ani niczego instalować. Nie modyfikuj kodu. Nie wklejaj żadnych sekretów, haseł ani connection stringów.

## Co przeczytać

Repozytorium: https://github.com/JacekWysopal/data-pulse

1. **Czyste funkcje oceny reguł:** https://github.com/JacekWysopal/data-pulse/blob/master/monitor/domain/check_evaluation.py
2. **Delegacja w serwisie (SQL i połączenia zostają tutaj):** fragmenty `volume_rule_fails` / `custom_sql_fails` w https://github.com/JacekWysopal/data-pulse/blob/master/monitor/services.py
3. **Testy granic:** `RuleEvaluationDomainTest` w https://github.com/JacekWysopal/data-pulse/blob/master/monitor/tests.py
4. **Artefakty Architecta:**
   - raport: https://github.com/JacekWysopal/data-pulse/blob/master/context/changes/architect-check-engine/architect-report.md
   - notatki domenowe: https://github.com/JacekWysopal/data-pulse/blob/master/context/domain/check-evaluation.md i https://github.com/JacekWysopal/data-pulse/blob/master/context/domain/monitoring-bounded-context.md
   - mapa repo: https://github.com/JacekWysopal/data-pulse/blob/master/context/map/repo-map.md
5. **Commit implementacji:** https://github.com/JacekWysopal/data-pulse/commit/eb06b7b

## Checklista do sprawdzenia

- [ ] **`volume_rule_fails`**: gdy `min_row_count` jest ustawione, `row_count < min_row_count` daje `True` (fail), a równość `row_count == min_row_count` daje `False` (pass); gdy `max_age_hours` jest ustawione, wiek większy niż limit lub brak wieku (`None`) daje `True`, a równość limitu daje `False`; `None` w progach wyłącza dany warunek.
- [ ] **`custom_sql_fails`**: brak wiersza (`has_row=False`) daje `True`; wartości false-like (`False`, `0`, `'0'`, `'f'`, `'false'`, `'no'`, `'n'`, `None`, również z białymi znakami i wielkimi literami) dają `True`; wartości prawdziwe/nieznane dają `False`.
- [ ] **Granica domenowa**: `monitor/domain/check_evaluation.py` nie importuje Django, psycopg2, modeli ani nie otwiera połączeń; SQL i połączenia z bazą pozostają w `monitor/services.py`; publiczne funkcje serwisu i kształt wyników się nie zmieniły.
- [ ] **Testy**: testy granic istnieją i nie łączą się z zewnętrzną bazą; CI było zielone (testy `monitor`: ok. 370, 1 istniejący skip).
- [ ] **Raport i dokumentacja**: raport ma ≤ 2 strony, wskazuje faktyczny SHA implementacji `eb06b7b` (i aktualizację raportu `92d9549`), a mapa/notatki domenowe opisują aktualne granice kodu.

## Pytania do odpowiedzi w review

1. Czy widzisz **błąd w logice progów** lub zmianę zachowania względem opisanych zasad?
2. Czy wydzielenie narusza zasadę „SQL i połączenia tylko w `monitor/services.py`”?
3. Czy raport i notatki domenowe zgadzają się z kodem i mieszczą w limicie 2 stron?
4. Twój werdykt: **APPROVE** / **APPROVE WITH MINOR COMMENTS** / **REQUEST CHANGES**.

## Szablon komentarza (wklej pod issue #12 i uzupełnij)

```markdown
Reviewed S-32 (architect-check-engine) on 2026-12-29.

Sprawdziłem:
- monitor/domain/check_evaluation.py (volume_rule_fails, custom_sql_fails)
- delegację w monitor/services.py i brak SQL/połączeń w domenie
- testy granic RuleEvaluationDomainTest w monitor/tests.py
- architect-report.md, context/domain/ i context/map/repo-map.md (commit eb06b7b)

Wynik: APPROVE / APPROVE WITH MINOR COMMENTS / REQUEST CHANGES

Uwagi (opcjonalnie): ...

Nie jestem autorem tych zmian. — <imię/nazwisko lub nick>, <link do profilu GitHub/LinkedIn>
```

Wersja krótka, jeśli wszystko jest OK:

```markdown
Reviewed S-32 on 2026-12-29. Sprawdziłem funkcje oceny, delegację w services.py, testy granic i raport. Granica domenowa jest zachowana, nie widzę blokerów. APPROVE. Nie jestem autorem zmian. — <podpis/link>
```

## Po review

Właściciel wklei link do Twojego komentarza w tabeli „Rejestr dowodów” w `context/certification/manual-checklist.md` (wiersz `Architect — niezależny human review`).
