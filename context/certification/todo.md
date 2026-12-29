# Lista zadań domknięcia projektu — DataPulse

> Status na bieżąco. `[x]` = zrobione, `[ ]` = do zrobienia. `[KOD]` = agent, `[TY]` = właściciel (dostęp do GitHuba/Rendera/Neon/konta kursu).

## Etap 0 — Domykanie migracji Neon
- [ ] **[TY]** Smoke test live na Renderze: `/login/`, `/signup/`, dodanie reguły, „Run all”, historia.
- [ ] **[TY]** Sprawdzić logi crona `data-pulse-scheduler` (`run_scheduled`) bez błędów bazy.
- [ ] **[TY]** Zmienić hasło admina (widoczne w logu builda) i usunąć hardcoded tworzenie admina z build commanda Rendera.
- [ ] **[KOD/TY]** Uzgodnić `render.yaml` z panelem Rendera (build command).
- [ ] **[KOD]** Zaktualizować Progress `context/changes/neon-migration/plan.md` po potwierdzeniu smoke/crona i ustawić status `implemented`.

## Etap 1 — 10xBuilder (S-31)
- [x] **[KOD]** `pip-audit`: podnieść Django do ≥6.1.4, `sqlparse` do 0.6.1, zaktualizować `uv.lock` i `requirements.txt`; ponowić audyt.
- [x] **[KOD]** Uzupełnić Progress `builder-test-readiness/plan.md` (1.6, 2.4 + nowy wpis o audycie), status `implemented`.
- [ ] **[TY]** Niezależny code review zmian Buildera — zapisać link.
- [ ] **[TY]** Screeny działającej aplikacji i wpis do rejestru dowodów.

## Etap 2 — 10xArchitect (S-32)
- [x] **[KOD]** Zaktualizować `architect-check-engine/architect-report.md` (faktyczny SHA, bez „uncommitted”, aktualne testy, ≤2 strony).
- [x] **[KOD]** Odhaczyć Progress 2.3 i status `implemented`.
- [ ] **[TY]** Niezależny review człowieka S-32 + link.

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
- [ ] **[TY]** Screeny PR #6/#7, Environment i branch protection (bez sekretów) do rejestru dowodów.

## Etap 4 — Baza testowa Neon (później)
- [ ] **[TY/KOD]** Utworzyć drugą bazę/projekt Neon (monitored DB).
- [ ] **[TY]** Uruchomić `scripts/seed_postgres.sql` (12 tabel demo z danymi).
- [ ] **[TY]** Dodać `Connection` do tej bazy w UI.
- [ ] **[KOD]** Rozszerzyć `seed_demo` o `--connection` i przypisać reguły do testowego połączenia.
- [ ] **[TY]** Uruchomić reguły i potwierdzić OK/FAIL.

## Etap 5 — Porządki i zgłoszenie
- [x] **[KOD]** Zaktualizować nieaktualne statusy: `rule-tags`, `trend-sparklines`, roadmapa M-06→done, S-31/S-32→implemented, wzmianki o Supabase w roadmapie (M-01 oznaczone historycznie).
- [x] **[KOD]** Zaktualizować `context/certification/README.md` i `manual-checklist.md` (stan po commitach).
- [ ] **[TY]** Potwierdzić kryteria i termin w portalu kursu; możliwość zgłoszenia 3 odznak razem.
- [ ] **[TY]** Uzupełnić rejestr dowodów (SHA, testy/CI, README, link do appki, repo map, notatki domenowe, raport, screeny AI review, check).
- [ ] **[TY]** Sprawdzić brak sekretów w dowodach.
- [ ] **[TY]** Wysłać formularz: wszystkie 3 odznaki w jednym oknie.

## Postęp prac agenta
- 2026-12-28: Etap 1 (pip-audit clean, 370 testów OK, plan Builder domknięty) i Etap 2 (raport Architecta z SHA) — `92d9549` na `dev`; PR #3 otwarty.
- 2026-12-28: naprawiony resolver AI review (realny payload `workflow_run.pull_requests` bez `full_name`) + 3 testy regresyjne; commit `0db64f5` na `dev`.
- 2026-12-29: PR #3 CI zielone (`52496192818`); AI Code Review resolve failował na starym skrypcie z `master`. PR #3 zmergowany (`377d5f0`), deploy success (`52498469778`).
- 2026-12-29: Etap 5 — zaktualizowane statusy changes/roadmapy; PR #4 (`fb447d2`) — live resolver verified: run `52509803856` resolve success, review/publish skipped.
- 2026-12-29: wykryty i naprawiony race w `review.yml`: push-triggered workflow_run anulował PR review (concurrency group bez typu eventu).
- 2026-12-29: provider AI review zmieniony na Alibaba Cloud Model Studio Token Plan; Promptfoo 0.126.0 eval 2/2 (`qwen3.8-flash` + `deepseek-v4-pro`, `eval-v8G-2026-12-29T11:55:17`); runtime action używa `prompts/review.txt`, modelu `qwen3.8-flash` i `enable_thinking: false`; testy Node/workflow OK.
- 2026-12-29: Champion domknięty live: Environment `ai-review` + sekret, `AI_REVIEW_ENABLED=true`; PR #6 pozytywny (`52542195791`, pass/`ai-cr:passed`), PR #7 negatywny (`52542957441`, fail/`ai-cr:failed`), PR #8 fail-closed (`52543640274`, failure); branch protection wymaga `AI Code Review`; skan logów 0 sekretów.
