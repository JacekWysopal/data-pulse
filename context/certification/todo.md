# Lista zadań domknięcia projektu — DataPulse

> Status na bieżąco. `[x]` = zrobione, `[ ]` = do zrobienia. `[KOD]` = agent, `[TY]` = właściciel (dostęp do GitHuba/Rendera/Neon/konta kursu).

## Etap 0 — Domykanie migracji Neon
- [x] **[TY]** Smoke test live na Renderze: `/login/`, `/signup/`, dodanie reguły, „Run all”, historia — właściciel potwierdził 2026-12-29.
- [x] **[TY]** Sprawdzić logi crona `data-pulse-scheduler` (`run_scheduled`) bez błędów bazy — potwierdzone.
- [x] **[TY]** Zmienić hasło admina (widoczne w logu builda) i usunąć hardcoded tworzenie admina z build commanda Rendera — zrobione; hasło roli Neon także zrotowane (pkt 4).
- [x] **[KOD/TY]** Uzgodnić `render.yaml` z panelem Rendera (build command) — zrobione.
- [x] **[KOD]** Zaktualizować Progress `context/changes/neon-migration/plan.md` po potwierdzeniu smoke/crona i ustawić status `implemented` — zaktualizowane w tym commicie.

## Etap 1 — 10xBuilder (S-31)
- [x] **[KOD]** `pip-audit`: podnieść Django do ≥6.1.4, `sqlparse` do 0.6.1, zaktualizować `uv.lock` i `requirements.txt`; ponowić audyt.
- [x] **[KOD]** Uzupełnić Progress `builder-test-readiness/plan.md` (1.6, 2.4 + nowy wpis o audycie), status `implemented`.
- [x] **[TY]** Niezależny code review zmian Buildera — [MarcinKaka, issue #11](https://github.com/JacekWysopal/data-pulse/issues/11#issuecomment-8253204859): APPROVE WITH MINOR COMMENTS; link w rejestrze; drobne uwagi wdrożone w PR #14.
- [x] **[TY]** Screeny działającej aplikacji i wpis do rejestru dowodów — `builder-01-login.png`, `builder-02-rule-run-all.png`, `builder-03-history.png` w `context/certification/evidence/screenshots/` (PR #14; sprawdzone bez sekretów).
- [x] **[TY]** Screeny do formularza Buildera: formularz reguły (`builder-04-rule-form.png`) i testy w CI (`builder-05-tests-passing.png`) — sprawdzone bez sekretów 2027-01-01 i wysłane w formularzu.

## Etap 2 — 10xArchitect (S-32)
- [x] **[KOD]** Zaktualizować `architect-check-engine/architect-report.md` (faktyczny SHA, bez „uncommitted”, aktualne testy, ≤2 strony).
- [x] **[KOD]** Odhaczyć Progress 2.3 i status `implemented`.
- [x] **[TY]** Niezależny review człowieka S-32 — [SebastianLat999, issue #12](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391): APPROVE WITH MINOR COMMENTS; link w rejestrze; uwagi dokumentacyjne wdrożone w PR #14.

## Etap 3 — 10xChampion (S-33)
- [x] **[KOD]** Naprawić resolver (`associated base is not in the repository`) + test odtwarzający rzeczywisty payload GitHuba.
- [x] **[TY/KOD]** Testowy PR na `master` z wyłączoną bramką — resolve przechodzi: run `52509803856` (`resolve` success, `review`/`publish` skipped, `AI_REVIEW_ENABLED` nieustawione).
- [x] **[TY/KOD]** Potwierdzony dostęp do modeli Alibaba Cloud Model Studio Token Plan: recenzent `qwen3.8-flash`, sędzia `deepseek-v4-pro` (portal kursu pozwala na innego providera).
- [x] **[TY/KOD]** Promptfoo 0.126.0 eval (Alibaba Token Plan, klucz tylko w zmiennej środowiskowej): 2/2 passed, `eval-v8G-2026-12-29T11:55:17`; runtime action end-to-end: safe → pass, SQL injection → fail.
- [x] **[KOD]** Po eval podpięty oceniony prompt `prompts/review.txt` i model `qwen3.8-flash` (OpenAI-compatible Token Plan, wymuszone `submit_review`, `enable_thinking: false`); `node --check`, 8 testów Node, 82 testy workflow OK.
- [x] **[TY]** GitHub Environment `ai-review`: allowlist `master` + sekret `ALIBABA_TOKEN_PLAN_API_KEY` dodany przez właściciela.
- [x] **[KOD]** Ustawiona repo variable `AI_REVIEW_ENABLED=true` po eval i resolverze.
- [x] **[KOD]** Pozytywny PR #6: komentarz, label `ai-cr:passed`, zielony check (`52542195791`).
- [x] **[KOD]** Negatywny PR #7: `fail`, czerwony check, label `ai-cr:failed`, nie mergować (`52542957441`).
- [x] **[KOD]** Fail-closed: testy jednostkowe + live PR #8 (zakazana ścieżka `.env.example`) ⇒ `failure` bez wywołania modelu (`52543640274`).
- [x] **[KOD]** Branch protection na `master`: wymagany check `AI Code Review`.
- [x] **[KOD]** Sprawdzony brak wycieku sekretów w logach/artefaktach/komentarzach (0 dopasowań dla wzorców sekretów).
- [x] **[TY]** Screeny PR #6/#7/#8, Environment i branch protection (bez sekretów) do rejestru dowodów — `champion-01-pr6-pass-comment-label.png` … `champion-05-branch-protection.png` w `context/certification/evidence/screenshots/` (PR #15; sprawdzone wizualnie 2026-12-31).
- [x] **[TY]** Zrzut widoku pipeline'u z co najmniej jednym widocznym jobem (wymagane przez kurs M5L2-L3) — `champion-06-pipeline-jobs.png` (run #22: `resolve`/`review`/`publish`; sprawdzone bez sekretów).
- [x] **[TY]** Zrzut logów joba podczas code review (wymagane przez kurs M5L2-L3) — `champion-07-review-job-logs.png` (job `review`: `Run AI reviewer` + upload wyniku; sprawdzone bez sekretów).

## Etap 4 — Baza testowa Neon (zamknięty ręcznie w UI)
- [x] **[TY]** Utworzyć drugą bazę/projekt Neon (monitored DB) — zrobione.
- [x] **[TY]** Uruchomić `scripts/seed_postgres.sql` (12 tabel demo z danymi) — uruchomione ręcznie.
- [x] **[TY]** Dodać `Connection` do tej bazy w UI — zrobione.
- [x] **[TY/KOD]** Reguły demo podpięte ręcznie w UI do testowego połączenia (zamiast rozszerzania `seed_demo` o `--connection`); zmiana kodu niepotrzebna.
- [x] **[TY]** Uruchomić reguły i potwierdzić OK/FAIL — właściciel potwierdził, że działa.

## Etap 5 — Porządki i zgłoszenie
- [x] **[KOD]** Zaktualizować nieaktualne statusy: `rule-tags`, `trend-sparklines`, roadmapa M-06→done, S-31/S-32→implemented, wzmianki o Supabase w roadmapie (M-01 oznaczone historycznie).
- [x] **[KOD]** Zaktualizować `context/certification/README.md` i `manual-checklist.md` (stan po commitach).
- [x] **[TY]** Potwierdzone z komunikatu kursu: Termin 3 = 2027-01-10 23:59 (ostateczny); 3 odznaki można uzyskać w Terminie 3; formularze są dwa osobne (Builder + Architect/Champion) i oba w tym samym oknie terminowym.
- [x] **[TY]** Uzupełnić rejestr dowodów o 2 wymagane screeny Championa: widok pipeline'u z jobami + logi joba review (`champion-06`, `champion-07`); komplet 10 zrzutów, URL, testy, raport i human review są wpisane.
- [x] **[TY]** Sprawdzić brak sekretów we wszystkich 12 zrzutach (2026-12-31 i 2027-01-01) — brak wartości sekretów/connection stringów; w logach brak `api-key`, w Environment tylko nazwa.
- [x] **[TY]** Wysłać **oba formularze** (10xBuilder i 10xArchitect/10xChampion) do 2027-01-10 23:59, zaznaczając 3 odznaki; oba w jednym oknie terminowym — wysłane 2027-01-01: Builder 22:02 (potwierdzenie 22:02), Architect/Champion 22:13 (potwierdzenie 22:13); oba e-maile potwierdzające od support@brave.courses zapisane przez właściciela.

## Postęp prac agenta
- 2026-12-28: Etap 1 (pip-audit clean, 370 testów OK, plan Builder domknięty) i Etap 2 (raport Architecta z SHA) — `92d9549` na `dev`; PR #3 otwarty.
- 2026-12-28: naprawiony resolver AI review (realny payload `workflow_run.pull_requests` bez `full_name`) + 3 testy regresyjne; commit `0db64f5` na `dev`.
- 2026-12-29: PR #3 CI zielone (`52496192818`); AI Code Review resolve failował na starym skrypcie z `master`. PR #3 zmergowany (`377d5f0`), deploy success (`52498469778`).
- 2026-12-29: Etap 5 — zaktualizowane statusy changes/roadmapy; PR #4 (`fb447d2`) — live resolver verified: run `52509803856` resolve success, review/publish skipped.
- 2026-12-29: wykryty i naprawiony race w `review.yml`: push-triggered workflow_run anulował PR review (concurrency group bez typu eventu).
- 2026-12-29: provider AI review zmieniony na Alibaba Cloud Model Studio Token Plan; Promptfoo 0.126.0 eval 2/2 (`qwen3.8-flash` + `deepseek-v4-pro`, `eval-v8G-2026-12-29T11:55:17`); runtime action używa `prompts/review.txt`, modelu `qwen3.8-flash` i `enable_thinking: false`; testy Node/workflow OK.
- 2026-12-29: Champion domknięty live: Environment `ai-review` + sekret, `AI_REVIEW_ENABLED=true`; PR #6 pozytywny (`52542195791`, pass/`ai-cr:passed`), PR #7 negatywny (`52542957441`, fail/`ai-cr:failed`), PR #8 fail-closed (`52543640274`, failure); branch protection wymaga `AI Code Review`; skan logów 0 sekretów.
- 2026-12-29: PR #9 zmergowany (`ce55ef8`); Etap 0 domknięty przez właściciela (Render smoke/cron OK, admin i build command posprzątane, hasło Neon zrotowane) → `neon-migration` status `implemented`; Etap 4 zamknięty ręcznie w UI (druga baza, seed SQL, Connection, reguły OK/FAIL). Pozostały tylko bramki właściciela: screeny/rejestr dowodów, prawdziwe human review S-31/S-32, portal i wysłanie 3 odznak.
- 2026-12-31: niezależne human review gotowe — MarcinKaka (S-31, issue #11) i SebastianLat999 (S-32, issue #12), oba APPROVE WITH MINOR COMMENTS; linki wpisane do rejestru. Drobne uwagi wdrożone w PR #14 (`masked_url` dla URL-i bez authority → `***` + test regresyjny, `deploy.yml` `permissions: {}`, aktualizacja shape-notes/repo-map/evidence/raportu). Pozostały: screeny, potwierdzenie w portalu i wysłanie formularza.
- 2026-12-31: PR #14 zmergowany (`1dbce85`); dodane i sprawdzone 5 zrzutów Championa (PR #6/#7/#8, Environment, branch protection) oraz zaktualizowany rejestr dowodów (PR #15). Wszystkie 8 zrzutów bez sekretów. Pozostały wyłącznie czynności właściciela w portalu kursu i wysłanie formularza.
- 2026-12-31: audyt względem oficjalnych zasad kursu (Builder/Architect/Champion): potwierdzony Termin 3 = 2027-01-10 23:59 i **dwa osobne formularze** (Builder + Architect/Champion, oba w tym samym oknie); `architect-report.md` rozszerzony do two-pagera z 4 artefaktów (mapa, research, plan refaktoryzacji, notatki domeny — screenshoty Architecta nie są wymagane); wykryte 2 brakujące wymagane zrzuty Championa: widok pipeline'u z jobami (`champion-06`) i logi joba review (`champion-07`).
- 2026-12-31: PR #16 zmergowany (`988645a`); dodane i sprawdzone `champion-06-pipeline-jobs.png` oraz `champion-07-review-job-logs.png`. Rejestr dowodów kompletny (10 zrzutów); **pozostało wyłącznie wysłanie obu formularzy w Terminie 3 do 2027-01-10 23:59**.
- 2026-12-31: PR #17 zmergowany (`8f8281f`); rejestr i checklista zaktualizowane o wymagane screeny Championa. Dodane `builder-04-rule-form.png` i `builder-05-tests-passing.png` (sprawdzone bez sekretów).
- 2027-01-01: **wysłano oba formularze w Terminie 3** — 10xBuilder o 22:02 (potwierdzenie e-mail 22:02) oraz 10xArchitect/10xChampion o 22:13: obie odznaki, `architect-report.md` + 3 wymagane screeny Championa (`champion-06-pipeline-jobs.png`, `champion-07-review-job-logs.png`, `champion-01-pr6-pass-comment-label.png`) i komentarz; potwierdzenie e-mail 22:13. Oba potwierdzenia od support@brave.courses zapisane przez właściciela. Wszystkie etapy 0–5 zamknięte; oczekiwanie na feedback po zamknięciu Terminu 3 (2027-01-10 23:59), trenerzy mają do 14 dni.
