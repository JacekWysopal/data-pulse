# Ręczna checklista właściciela — 10xBuilder / 10xArchitect / 10xChampion

Ten plik zawiera wyłącznie czynności wymagające dostępu właściciela do zewnętrznych usług lub decyzji certyfikacyjnej. Nie wklejaj tu sekretów, tokenów ani connection stringów.

## Przed zgłoszeniem (potwierdzone 2026-12-31 z komunikatu kursu)

- [x] Kryteria i terminy: 10xBuilder (blok obowiązkowy) + 10xArchitect/10xChampion; **Termin 3 = 10 stycznia 2027, 23:59** (termin ostateczny). Wyróżnienie tylko w Terminie 1 (4.11.2026 — minął); wszystkie 3 odznaki można uzyskać w Terminie 3 (certyfikat PRO bez wyróżnienia).
- [x] Formularze są **dwa osobne**: 10xBuilder oraz 10xArchitect/10xChampion (`https://baserow.io/form/Nht4zggvrLgHUE1__yPugj6gLbob449ETNTe9kehLA8`). Oba trzeba złożyć w tym samym oknie terminowym; wg wyjaśnienia kursu można wysłać jeden wcześniej, drugi później w tym samym terminie.
- [x] Ustalone jedno okno: Termin 3 do 2027-01-10 23:59. Wszystkie 3 odznaki zgłaszane w tym terminie; bez dorzucania w kolejnych turach. Nie wysyłaj samego Buildera w jednym terminie, a dodatkowych odznak w kolejnym.
- [x] Polityka PR-ów z forków bezpieczna: repo publiczne, CI na `pull_request` ma read-only i nie dostaje sekretów, brak `pull_request_target` (zweryfikowane w repo).

## Zgodność z wymaganiami 10xBuilder (audyt kursu)

- [x] Kontrola dostępu: logowanie/rejestracja Django; użytkownik widzi tylko swoje reguły, połączenia i wyniki; testy izolacji i human review S-31; screeny `builder-01-login.png`, `builder-02-rule-run-all.png`.
- [x] CRUD: reguły i połączenia mają tworzenie, odczyt, edycję i usuwanie (`monitor/urls.py`, `monitor/views.py`, `monitor/forms.py`).
- [x] Logika biznesowa: ocena volume/freshness/custom SQL (`monitor/domain/check_evaluation.py`, `monitor/services.py`) oraz harmonogram `run_scheduled`.
- [x] Dokumenty kontekstowe: `context/foundation/prd.md`, `infrastructure.md`, `roadmap.md`, `tech-stack.md`, `test-plan.md`.
- [x] Testy: `test-plan.md` definiuje ryzyko izolacji użytkowników; `RunChecksViewTest`, `RunChecksForUserIsolationTest` i 371 testów `monitor` weryfikują działanie z perspektywy użytkownika.
- [x] Publiczny URL (mile widziany): https://data-pulse-cwij.onrender.com + screeny Buildera.

## Builder — CI i code review (S-31)

- [x] PR-y S-31/S-32 zmergowane; CI przechodzi z root repozytorium (PR #1, #2, #3, #5; m.in. run `52515947965`).
- [x] Po dodaniu testu izolacji uruchomiono CI na PR; wyniki zielone (PR #1/#2/#3/#5).
- [x] Zapewnij niezależny code review zmian S-31: [komentarz MarcinKaka w issue #11](https://github.com/JacekWysopal/data-pulse/issues/11#issuecomment-8253204859) — **APPROVE WITH MINOR COMMENTS** (2026-12-31); drobne uwagi nieblokujące wdrożone w PR #14.

## Builder — dependency audit follow-up

- [x] Remediacja `pip-audit` wykonana w S-31: Django ≥6.1.4, `sqlparse` 0.6.1, odświeżony `uv.lock`/`requirements.txt`; skan zwraca `No known vulnerabilities found`.

## Builder — wdrożenie i demonstracja

- [x] Właściciel potwierdził działającą aplikację Render i wykonał ręczny smoke test (2026-12-29).
- [x] Smoke test wykonany: logowanie, `/signup/`, utworzenie reguły, „Run all”, historia wyniku — działa (właściciel, 2026-12-29).
- [x] Zrzuty Buildera bez URL-i baz, sekretów, danych produkcyjnych i innych użytkowników: `context/certification/evidence/screenshots/builder-01-login.png`, `builder-02-rule-run-all.png`, `builder-03-history.png` (sprawdzone 2026-12-31; dodane w PR #14) oraz `builder-04-rule-form.png`, `builder-05-tests-passing.png` (sprawdzone 2027-01-01; dodane w formularzu Builder).

## Architect — review i revision (S-32)

- [x] Raport two-pager złożony z 4 artefaktów modułu 4: mapa repo (`context/map/repo-map.md`), research (`context/changes/architect-check-engine/research.md`), plan refaktoryzacji (`plan.md`/`plan-brief.md`), notatki domenowe (`context/domain/`) — `architect-report.md` zaktualizowany 2026-12-31. **Screenshoty dla Architecta nie są wymagane** — dowodem jest raport i artefakty.
- [x] Po uzyskaniu zgody na commit/PR zapewnij niezależny review człowieka: [komentarz SebastianLat999 w issue #12](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391) — **APPROVE WITH MINOR COMMENTS** (2026-12-31); uwagi dokumentacyjne wdrożone w PR #14. AI review nie zastępuje tej weryfikacji.
- [x] Zweryfikowano obecność mapy, notatek domenowych i raportu w `HEAD`: implementacja `eb06b7b`, raport zaktualizowany w `92d9549`; mapa `context/map/repo-map.md`, notatki `context/domain/`, raport `context/changes/architect-check-engine/architect-report.md`.
- [x] CI na PR dla S-32 zielone (PR #1/#3; testy `monitor`: 370, `OK (skipped=1)`).

## Champion — warunki wstępne

- [x] Bezpieczna wersja `review.yml` (`workflow_run`, bez `workflow_dispatch`/`pull_request_target`) jest na `master` od PR #3/#4; w repozytorium nie ma już ścieżki legacy z `workflow_dispatch`.
- [x] Właściciel potwierdził dopuszczenie providera Alibaba Cloud Model Studio Token Plan (portal kursu pozwala na providera innego niż Anthropic) i dodał klucz do Environment; walidator blokuje znane pliki i wzorce sekretów bez wypisywania dopasowanych wartości (test fail-closed PR #8).
- [x] Granica zaufania zweryfikowana na live PR-ach (PR #6/#7/#8): resolve ma tylko read permissions, review ma read + klucz w Environment, publish ma write bez klucza; żaden uprzywilejowany job nie checkoutuje PR; szczegóły: obecny CI na `pull_request` ma tylko `contents: read`, bez sekretu i uprawnień zapisu; nowa wersja `.github/workflows/review.yml` reaguje wyłącznie na `workflow_run` z dokładnego CI workflow. Zaufany workflow-run używa kodu z domyślnej gałęzi repozytorium (`github.sha`), której nazwy nie wolno zakładać na podstawie gałęzi docelowej PR. Read-only resolver pyta Actions REST API o źródłowy run i jego `pull_requests`, wymaga dokładnego workflow ID i dokładnie jednego powiązanego PR, a następnie porównuje aktualny PR (to samo repozytorium, otwarty, baza `master`) z head/base skojarzonego PR; nie porównuje `run.head_sha`, który może być synthetic merge commit. Resolver działa bez sekretu, nawet gdy `AI_REVIEW_ENABLED` jest nieustawione. Job recenzji używa wyłącznie zaufanego workflow-run ref, ma read permissions i klucz; job publikacji ma wymagane write permissions, ale nie klucz. Żaden uprzywilejowany job nie checkoutuje ani nie uruchamia kodu PR, nie używamy `pull_request_target`, a jedynym artefaktem przekazywanym między jobami jest zweryfikowany wynik recenzji.
- [x] Potwierdzono dostęp do modeli Alibaba Cloud Model Studio Token Plan: recenzent `qwen3.8-flash`, sędzia `llm-rubric` `deepseek-v4-pro` (endpoint OpenAI-compatible `https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1`). Model runtime `claude-3-5-haiku-20241022` był wycofany; runtime action przeszedł na oceniony model dopiero po zaliczeniu ewaluacji. Aktywny klucz Token Plan jest w sekrecie GitHuba.
- [x] Użyj wyłącznie Promptfoo `0.126.0` dla tej ewaluacji. Provider `openai:chat` w tej wersji serializuje wymuszone wywołanie funkcji jako tablicę z JSON-em recenzji w `[0].function.arguments`; asercje JavaScript parsują ten kształt. Jeśli zmienisz wersję Promptfoo lub providera, ponownie zweryfikuj format wyjścia.

## Champion — GitHub

- [x] Ewaluacja zastępczego modelu z własnego środowiska (klucz tylko przez zmienną środowiskową, nigdy w poleceniu/pliku/logu) przeszła 2/2: `eval-v8G-2026-12-29T11:55:17`, reviewer `qwen3.8-flash` + grader `deepseek-v4-pro`. Polecenie do ewentualnego powtórzenia: ustaw `ALIBABA_TOKEN_PLAN_API_KEY` w terminalu i uruchom `npx --yes promptfoo@0.126.0 eval -c .github/actions/ai-reviewer/promptfooconfig.yaml`. Asercje dla obu syntetycznych diffów (safe → pass, SQL injection → fail) przechodzą.
- [x] Bezsekretowy test resolvera na PR przy wyłączonej bramce: run `52516327922` na PR #5 — `resolve` success, `review`/`publish` skipped; zaufany ref to domyślna gałąź `master`, workflow ID i powiązanie PR zweryfikowane.
- [x] Utworzono GitHub Environment `ai-review` z allowlistą `master` (custom branch policy) i sekretem `ALIBABA_TOKEN_PLAN_API_KEY` dodanym bezpośrednio w GitHub przez właściciela (bez wartości w repo/Chatcie).
- [x] Po konfiguracji Environment ustawiono repository variable `AI_REVIEW_ENABLED=true`; testowe PR-y #6/#7/#8 automatycznie uruchomiły `AI Code Review` przez `workflow_run`.
- [x] Zachowano linki do PR-a, komentarza agenta i status checka: PR #6 (pass, `ai-cr:passed`, run `52542195791`), PR #7 (fail, `ai-cr:failed`, run `52542957441`); zrzuty/logi do rejestru dowodów mają być zredagowane z sekretów.
- [x] Zrzuty ekranu z PR #6/#7/#8 i ustawień Environment/branch protection bez sekretów dołączone do rejestru dowodów: `champion-01-pr6-pass-comment-label.png`, `champion-02-pr7-fail-comment-label.png`, `champion-03-pr8-fail-closed.png`, `champion-04-environment-ai-review.png`, `champion-05-branch-protection.png` (sprawdzone 2026-12-31; sekret tylko jako nazwa, bez wartości).
- [x] Zrzut: **widok pipeline'u z co najmniej jednym widocznym jobem** (wymagane przez kurs M5L2-L3) — `champion-06-pipeline-jobs.png` (Actions run #22: `resolve`, `review`, `publish` zielone; sprawdzone, brak sekretów).
- [x] Zrzut: **logi z pipeline'u/joba podczas code review** (wymagane przez kurs M5L2-L3) — `champion-07-review-job-logs.png` (job `review`: `Run AI reviewer` + `Upload structured AI review result`; sprawdzone, brak wartości sekretów).
- [x] Negatywny test PR #7 (celowo niebezpieczne SQL injection): `fail`, czerwony check `AI Code Review`, label `ai-cr:failed`; PR pozostaje niezmergowany.
- [x] Fail-closed: testy jednostkowe pokrywają błąd joba recenzji, brak/błędny artefakt i zmianę head (brak statusu na starym SHA); live PR #8 (zakazana ścieżka `.env.example`) — review failed, publish ustawił `failure` na bieżącym head (run `52543640274`).
- [x] Branch protection na `master` wymaga commit-status context `AI Code Review` (zweryfikowane przez API GitHuba).
- [x] Runtime action zmieniony dopiero po zaliczeniu stałego zestawu Promptfoo: prompt ładowany z `prompts/review.txt`, recenzent `qwen3.8-flash`, endpoint Alibaba Token Plan, wymuszone `submit_review` i `enable_thinking: false`; sędzia eval `deepseek-v4-pro`; Promptfoo `0.126.0`; wynik `eval-v8G-2026-12-29T11:55:17` (2/2) bez ujawniania sekretu.

## Pakiet dowodów i zgłoszenie

> S-32 jest zmergowany w `eb06b7b` (PR #1) z zaktualizowanym raportem i mapą; S-33 działa live na `master` (`5218be2`, PR #9 `ce55ef8`). Rejestr dowodów jest **kompletny** (12 zrzutów, URL, testy, raport/artefakty, human review). **Oba formularze wysłane 2027-01-01** w Terminie 3: 10xBuilder o 22:02 (wybrane 3 odznaki w portalu) oraz 10xArchitect/10xChampion o 22:13 (obie odznaki, raport + 3 wymagane screeny Championa). Oba potwierdzenia e-mail od support@brave.courses otrzymane 2027-01-01 (22:02 i 22:13) i zapisane przez właściciela. Termin 3 zamyka się 2027-01-10 23:59; po jego zamknięciu trenerzy mają do 14 dni na feedback.

- [x] SHA commitów, wyniki testów i README zebrane: S-32 `eb06b7b` (raport `92d9549`), Champion `5218be2`/`ce55ef8`; testy `monitor` 371 `OK (skipped=1)` po teście regresyjnym PR #14 (pierwotnie 370); README i test plan w repo.
- [x] Link do działającej aplikacji Render — wpisany do rejestru dowodów poniżej.
- [x] Mapa repozytorium, notatki domenowe Architecta i raport ≤ 2 strony dołączone: `context/map/repo-map.md`, `context/domain/`, `context/changes/architect-check-engine/architect-report.md`.
- [x] Screeny PR #6/#7/#8 (komentarz, werdykt, etykieta, checki) oraz Environment/branch protection dołączone: `champion-01`…`champion-05`.
- [x] Dołącz wymagane przez kurs screeny Championa: **widok pipeline'u z jobami** (`champion-06-pipeline-jobs.png`) i **logi joba review** (`champion-07-review-job-logs.png`).
- [x] Sprawdź, że żaden dowód nie zawiera sekretów ani produkcyjnych connection stringów — wszystkie 12 zrzutów sprawdzone wizualnie (2026-12-31 oraz 2027-01-01); w logach brak wartości `api-key`, w Environment tylko nazwa sekretu.
- [x] Wyślij **oba formularze** (10xBuilder oraz 10xArchitect/10xChampion) w Terminie 3 do **2027-01-10 23:59**; w formularzu dodatkowym wybierz Architect i/lub Champion — **wysłane 2027-01-01**: Builder 22:02 (potwierdzenie 22:02), Architect/Champion 22:13 (potwierdzenie 22:13), oba e-maile od support@brave.courses zapisane przez właściciela.

## Rejestr dowodów (komplet — zgłoszone 2027-01-01)

| Obszar | Link / ścieżka dowodu | Zweryfikowane |
|---|---|---|
| Builder — działająca aplikacja | https://data-pulse-cwij.onrender.com | ☑ |
| Builder — screeny (bez sekretów) | `context/certification/evidence/screenshots/builder-01-login.png`, `builder-02-rule-run-all.png`, `builder-03-history.png`, `builder-04-rule-form.png`, `builder-05-tests-passing.png` (sprawdzone: brak sekretów/connection stringów) | ☑ |
| Builder — testy i test plan | `context/foundation/test-plan.md`, `README.md`; 371 testów `OK (skipped=1)` po PR #14 (pierwotnie 370); CI zielone na PR #1/#2/#3/#5 i PR #14 | ☑ |
| Builder — niezależny human review | [MarcinKaka — issue #11](https://github.com/JacekWysopal/data-pulse/issues/11#issuecomment-8253204859) — APPROVE WITH MINOR COMMENTS (uwagi nieblokujące; poprawki w PR #14); zapis: `context/changes/builder-test-readiness/reviews/human-review.md` | ☑ |
| Architect — mapa i notatki domenowe | `context/map/repo-map.md`, `context/domain/monitoring-bounded-context.md`, `context/domain/check-evaluation.md` | ☑ |
| Architect — raport two-pager (4 artefakty) | `context/changes/architect-check-engine/architect-report.md` (mapa + `research.md` + `plan.md` + `context/domain/`); impl. `eb06b7b` | ☑ |
| Architect — niezależny human review | [SebastianLat999 — issue #12](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391) — APPROVE WITH MINOR COMMENTS (uwagi dokumentacyjne; poprawki w PR #14); zapis: `context/changes/architect-check-engine/reviews/human-review.md` | ☑ |
| Champion — testowy PR i werdykt | PR #6 pass (`52542195791`, `ai-cr:passed`), PR #7 fail (`52542957441`, `ai-cr:failed`), PR #8 fail-closed (`52543640274`) | ☑ |
| Champion — wymagany check w branch protection | `master` → required status check `AI Code Review` | ☑ |
| Champion — screeny PR (komentarz/label/check) | `champion-01-pr6-pass-comment-label.png`, `champion-02-pr7-fail-comment-label.png`, `champion-03-pr8-fail-closed.png` (sprawdzone bez sekretów) | ☑ |
| Champion — widok pipeline'u z jobami (wymagany) | `context/certification/evidence/screenshots/champion-06-pipeline-jobs.png` (run #22, joby `resolve`/`review`/`publish`; sprawdzone bez sekretów) | ☑ |
| Champion — logi joba review (wymagany) | `context/certification/evidence/screenshots/champion-07-review-job-logs.png` (job `review`: `Run AI reviewer` + upload wyniku; sprawdzone bez sekretów) | ☑ |
| Champion — Environment i branch protection (dodatkowe) | `champion-04-environment-ai-review.png`, `champion-05-branch-protection.png` (sprawdzone bez sekretów) | ☑ |
| Formularze — Builder + Architect/Champion w Terminie 3 | Builder: wysłany 2027-01-01 22:02, potwierdzenie e-mail 22:02; Architect/Champion: wysłany 2027-01-01 22:13 (raport `architect-report.md` + screeny `champion-06`, `champion-07`, `champion-01`), potwierdzenie e-mail 22:13; oba w Terminie 3, potwierdzenia zapisane przez właściciela | ☑ |
