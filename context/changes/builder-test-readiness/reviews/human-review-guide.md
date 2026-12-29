# Niezależny review człowieka — S-31 Builder (`builder-test-readiness`)

Dziękuję, że pomagasz! To krótki, **niezależny** przegląd zmian w publicznym repozytorium DataPulse. Nie musisz znać całego projektu ani umieć programować w Django — wystarczy przeczytać wskazane pliki i odpowiedzieć na pytania z checklisty. **Nie jesteś autorem tych zmian**, więc Twoja ocena jest niezależna.

- **Czas:** ok. 15–20 minut.
- **Gdzie oddać review:** skomentuj issue **#11**: https://github.com/JacekWysopal/data-pulse/issues/11
- **Konto GitHub:** potrzebne jest zwykłe, darmowe konto GitHub (możesz je założyć w 2 minuty). Repozytorium jest publiczne, więc **nie potrzebujesz uprawnień do zapisu, forka ani instalowania czegokolwiek** — wystarczy komentarz pod issue. Jeśli nie chcesz zakładać konta, napisz do właściciela — ustalimy alternatywę, ale komentarz z konta GitHub jest najlepszym, publicznym dowodem.
- **Czego nie robisz:** nie musisz uruchamiać aplikacji, testów ani niczego instalować. Nie modyfikuj kodu. Nie wklejaj żadnych sekretów, haseł ani connection stringów.

## Co przeczytać

Repozytorium: https://github.com/JacekWysopal/data-pulse

1. **CI:** https://github.com/JacekWysopal/data-pulse/blob/master/.github/workflows/ci.yml
2. **Maskowanie hasła w URL połączenia:** `Connection.masked_url` w https://github.com/JacekWysopal/data-pulse/blob/master/monitor/models.py
3. **Testy izolacji użytkowników:** fragmenty `RunChecksForUserIsolationTest` / testy widoków w https://github.com/JacekWysopal/data-pulse/blob/master/monitor/tests.py
4. **Dokumentacja:** https://github.com/JacekWysopal/data-pulse/blob/master/README.md i https://github.com/JacekWysopal/data-pulse/blob/master/context/foundation/test-plan.md
5. **Kontekst zmian S-31:** https://github.com/JacekWysopal/data-pulse/blob/master/context/changes/builder-test-readiness/plan.md i commit https://github.com/JacekWysopal/data-pulse/commit/eb06b7b

## Checklista do sprawdzenia

Zaznacz w myślach / w komentarzu, co sprawdziłeś:

- [ ] **CI (`.github/workflows/ci.yml`)**: workflow uruchamia się z katalogu głównego repo (nie z nieistniejącego `data-pulse/`), ma tylko `permissions: contents: read`, akcje są przypięte do pełnych SHA z komentarzem wersji, testy używają `DATABASE_URL=''` (SQLite/offline), a sekrety nie są potrzebne.
- [ ] **`Connection.masked_url`**: maskuje hasło w `user:password@host` do `user:***@host`, maskuje też parametry zapytania zakończone na `password`, zwraca `***` dla nietypowych DSN-ów bez schematu i pusty string dla pustego URL-a; nie ujawnia oryginalnego hasła.
- [ ] **Testy izolacji**: jest test, który dowodzi, że uruchomienie `run_checks_for_user(A)` tworzy wyniki tylko dla reguł użytkownika A i nie dotyka reguł/połączeń użytkownika B; testy nie łączą się z prawdziwą zewnętrzną bazą.
- [ ] **Dokumentacja**: README i test plan opisują aktualną aplikację Django z dwiema bazami (app DB + monitored DB), nie ma nieaktualnych twierdzeń o braku logowania/Streamlit ani sekretów.
- [ ] **Wynik testów**: w PR/CI widać zielone testy `monitor` (ok. 370 testów, 1 istniejący skip).

## Pytania do odpowiedzi w review

1. Czy widzisz **blokujący błąd, lukę bezpieczeństwa lub wyciek sekretu** w tych zmianach?
2. Czy brakuje jakiegoś istotnego testu dla ścieżki izolacji użytkowników lub maskowania hasła?
3. Czy dokumentacja zgadza się z tym, co faktycznie robi kod?
4. Twój werdykt: **APPROVE** / **APPROVE WITH MINOR COMMENTS** / **REQUEST CHANGES**.

## Szablon komentarza (wklej pod issue #11 i uzupełnij)

```markdown
Reviewed S-31 (builder-test-readiness) on 2026-12-29.

Sprawdziłem:
- .github/workflows/ci.yml (root repo, permissions: contents: read, pinned action SHAs, test env)
- Connection.masked_url w monitor/models.py (maskowanie hasła i parametrów password)
- testy izolacji użytkowników w monitor/tests.py
- README.md i context/foundation/test-plan.md

Wynik: APPROVE / APPROVE WITH MINOR COMMENTS / REQUEST CHANGES

Uwagi (opcjonalnie): ...

Nie jestem autorem tych zmian. — <imię/nazwisko lub nick>, <link do profilu GitHub/LinkedIn>
```

Wersja krótka, jeśli wszystko jest OK:

```markdown
Reviewed S-31 on 2026-12-29. Sprawdziłem CI, masked_url, testy izolacji i dokumentację. Nie widzę blokerów ani problemów bezpieczeństwa. APPROVE. Nie jestem autorem zmian. — <podpis/link>
```

## Po review

Właściciel wklei link do Twojego komentarza w tabeli „Rejestr dowodów” w `context/certification/manual-checklist.md` (wiersz `Builder — niezależny human review`).
