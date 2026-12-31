# Pakiet 10x — DataPulse

To indeks przygotowania jednego zgłoszenia obejmującego **10xBuilder, 10xArchitect i 10xChampion**. Artefakty S-31, S-32 i S-33 są zacommitowane i zmergowane na `master`; Champion ma działającą bramkę AI review z wymaganym checkiem `AI Code Review`, migracja Neon jest zamknięta, a demo baza testowa działa ręcznie w UI. Niezależne human review S-31/S-32 są zakończone (oba APPROVE WITH MINOR COMMENTS); drobne uwagi wdrożone w PR #14. Rejestr dowodów jest kompletny (URL aplikacji, 8 zrzutów, testy, mapa/raport Architecta, oba human review). Pozostały ręczne bramki właściciela: potwierdzenie kryteriów w portalu i jedno zgłoszenie trzech odznak.

## Kolejność wdrażania

| Kolejność | Slice | Change | Co dostarcza |
|---|---|---|---|
| 1 | S-31 Builder test readiness | [`builder-test-readiness`](../changes/builder-test-readiness/plan-brief.md) | Naprawione CI, testy izolacji oraz aktualna dokumentacja projektu i planu testów. |
| 2 | S-32 Architect check engine | [`architect-check-engine`](../changes/architect-check-engine/plan-brief.md) | Zachowująca zachowanie granica domenowa dla ewaluacji reguł, testy i artefakty Architecta. |
| 3 | S-33 Champion review gate | [`champion-review-gate`](../changes/champion-review-gate/plan-brief.md) | Ewaluacja promptu i działająca recenzja AI na PR z bramką merge. |

## Stan lokalny i otwarte bramki (2026-12-31)

- **S-31 / Builder:** CI naprawione i zielone na PR #1/#2/#3/#5; testy `monitor`: 371, `OK (skipped=1)` po teście regresyjnym PR #14 (pierwotnie 370); dokumentacja i test plan gotowe. `pip-audit` po podniesieniu Django ≥6.1.4 i `sqlparse` 0.6.1 jest czysty (`No known vulnerabilities found`). Smoke test live Rendera i cron potwierdzone przez właściciela (2026-12-29), admin zabezpieczony, build command zgodny z `render.yaml`. Niezależny human review: [MarcinKaka, issue #11](https://github.com/JacekWysopal/data-pulse/issues/11#issuecomment-8253204859) — APPROVE WITH MINOR COMMENTS (2026-12-31); uwagi nieblokujące wdrożone w PR #14. Screeny Buildera (`builder-01-login.png`, `builder-02-rule-run-all.png`, `builder-03-history.png`) są w `context/certification/evidence/screenshots/` (sprawdzone bez sekretów). Otwarte: potwierdzenie w portalu i końcowe zgłoszenie.
- **S-32 / Architect:** domena `monitor/domain/check_evaluation.py`, testy i artefakty zmergowane w `eb06b7b` (PR #1); raport zaktualizowany o faktyczny SHA i bieżące testy (`92d9549`). Mapa i notatki domenowe zweryfikowane w `HEAD`. Niezależny human review: [SebastianLat999, issue #12](https://github.com/JacekWysopal/data-pulse/issues/12#issuecomment-8253037391) — APPROVE WITH MINOR COMMENTS (2026-12-31); uwagi dokumentacyjne wdrożone w PR #14. Otwarte: potwierdzenie w portalu i końcowe zgłoszenie.
- **S-33 / Champion:** plan, Promptfoo config, trusted workflow i testy kontraktowe są na `master` (PR #4 `39e86bb`, PR #5 `db5037b`). Provider: Alibaba Cloud Model Studio Token Plan; stała ewaluacja Promptfoo 0.126.0 przeszła 2/2 (`qwen3.8-flash` recenzent + `deepseek-v4-pro` sędzia, `eval-v8G-2026-12-29T11:55:17`). Runtime ładuje `prompts/review.txt`, używa ocenionego modelu/endpointu, wymuszonego `submit_review` i `enable_thinking: false`. GitHub Environment `ai-review` ma allowlist `master` i sekret `ALIBABA_TOKEN_PLAN_API_KEY`; `AI_REVIEW_ENABLED=true`. Live: PR #6 pozytywny — zielony check `AI Code Review`, label `ai-cr:passed`, komentarz (run `52542195791`); PR #7 negatywny SQL injection — czerwony check, label `ai-cr:failed` (run `52542957441`); PR #8 fail-closed (zakazana ścieżka `.env.example`) — review failed, publish ustawił failure bez wywołania modelu (run `52543640274`). Skan logów nie wykazał sekretów (0 dopasowań). Branch protection na `master` wymaga statusu `AI Code Review`; PR #9 zmergowany (`ce55ef8`) przeszedł przez wymagany check. Screeny Championa (`champion-01-pr6-pass-comment-label.png` … `champion-05-branch-protection.png`) są w repo i sprawdzone bez sekretów. Otwarte: potwierdzenie w portalu i końcowe zgłoszenie.
- **Neon / Etap 0 i 4:** `neon-migration` domknięte (`implemented`): hasło roli Neon zrotowane, `.env` i Render zaktualizowane, deploy/logi i cron OK, admin oraz build command posprzątane. Druga baza Neon (monitored demo) + `scripts/seed_postgres.sql` + `Connection` i reguły demo działają ręcznie w UI; zmiana `seed_demo --connection` niepotrzebna.
- Oficjalne kryteria i terminy odznak trzeba potwierdzić w portalu kursu. Nie wysyłaj zgłoszenia częściowego — wszystkie trzy odznaki zgłaszamy razem dopiero po zebraniu wymaganych dowodów.

## Dokumenty projektu

- [Design pakietu](design.md)
- [Ręczna checklista właściciela](manual-checklist.md)
- [Roadmapa M-08](../foundation/roadmap.md)

## Zasada zgłoszenia

Wybierz jeden aktualny termin i wyślij wszystkie trzy odznaki razem. Jeśli którykolwiek dowód nie jest gotowy, przesuń całe zgłoszenie; nie wysyłaj Buildera jako osobnego, wcześniejszego zgłoszenia.
