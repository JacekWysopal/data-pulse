# DataPulse — projekt przygotowania do odznak 10x

## Intencja

Przygotować DataPulse do jednego kompletnego zgłoszenia obejmującego 10xBuilder, 10xArchitect i 10xChampion. Pakiet rozdziela zmiany w aplikacji, automatyzację repozytorium i czynności wymagające dostępu właściciela do GitHuba, Rendera lub formularza kursu. Lokalne prace S-31 i S-32 są opisane w osobnych change'ach; ich niezacommitowany stan nie jest dowodem PR/CI. S-33 pozostaje osobnym planem i przed zewnętrzną aktywacją wymaga bramek właściciela.

## Cele

- Wyznaczyć trzy niezależnie weryfikowalne slice'y z osobnymi `change.md`, `research.md`, `plan.md` i `plan-brief.md`.
- Ustawić kolejność prac: w S-31 najpierw config-only naprawa CI, potem test izolacji i dokumentacja; po stabilnym baseline S-31 wykonać refaktoryzację S-32, a następnie ewaluację i bramkę AI review w S-33.
- Zapisać działania ręczne w `context/certification/manual-checklist.md`.
- Zachować dowód, że wszystkie trzy odznaki zostaną zgłoszone razem, bez wcześniejszego częściowego zgłoszenia.

## Poza zakresem tej fazy

- Nie wykonywać w ramach lokalnej pracy właścicielskich zmian w Renderze, GitHub Secrets/Environments ani branch protection; te czynności pozostają w checkliście ręcznej.
- Nie traktować lokalnych zmian kodu ani testów jako dowodu wdrożenia, PR CI lub niezależnego review.
- Nie ujawniać ani nie kopiować wartości `DATABASE_URL`, `MONITORED_DATABASE_URL` ani kluczy API.
- Nie dodawać nowych funkcji produktowych tylko po to, by zwiększyć liczbę commitów.

## Rozważone podejścia

1. **Jeden szeroki change dla wszystkich odznak** — odrzucony, bo miesza testy aplikacji, refaktoryzację domenową i GitHub Actions w jednym review.
2. **Tylko dokumentacja i ręczna checklista** — odrzucone, bo nie naprawiłoby błędnego katalogu roboczego CI ani nie dostarczyło ograniczonej zmiany kodu dla Architecta.
3. **Trzy sekwencyjne slice'y oraz wspólna bramka zgłoszeniowa** — wybrane. Każdy slice ma własny zakres i kryteria akceptacji, a wspólny indeks i checklista pilnują jednego kompletnego zgłoszenia.

## Uzgodnione granice techniczne

- Zmiany będą zachowywać istniejące zachowanie aplikacji; przed refaktoryzacją powstaną testy charakterystyki.
- SQL oraz otwieranie połączeń do monitorowanych baz pozostają w `monitor/services.py`, zgodnie z `AGENTS.md`. Nowa domenowa funkcja ma być czysta i bez zależności od Django/driverów.
- Nie planuje się migracji schematu ani nowych zależności runtime.
- Niezaufany PR może uruchamiać wyłącznie read-only CI przez `pull_request`; uprzywilejowany recenzent działa w zaufanym `workflow_run`, nie w `pull_request_target`. Żaden job z kluczem API ani uprawnieniami zapisu nie może checkoutować ani wykonywać kodu PR-a.
- Termin zgłoszenia potwierdzony z komunikatu kursu (2026-12-31): **Termin 3 — 10 stycznia 2027, 23:59** (ostateczny). Formularz 10xBuilder i formularz 10xArchitect/10xChampion są osobne; oba trzeba złożyć w tym samym oknie terminowym (mogą być wysłane w różnym dniu tego okna, byle przed 2027-01-10 23:59).
