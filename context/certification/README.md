# Pakiet 10x — DataPulse

To indeks przygotowania jednego zgłoszenia obejmującego **10xBuilder, 10xArchitect i 10xChampion**. W lokalnym working tree są artefakty S-31, S-32 i S-33; wymagane pliki są staged, ale nie zostały zacommitowane ani zweryfikowane na PR-ze. Staging nie zastępuje PR/CI ani ręcznych bramek. Żadna odznaka nie jest jeszcze gotowa do zgłoszenia jako komplet.

## Kolejność wdrażania

| Kolejność | Slice | Change | Co dostarcza |
|---|---|---|---|
| 1 | S-31 Builder test readiness | [`builder-test-readiness`](../changes/builder-test-readiness/plan-brief.md) | Naprawione CI, testy izolacji oraz aktualna dokumentacja projektu i planu testów. |
| 2 | S-32 Architect check engine | [`architect-check-engine`](../changes/architect-check-engine/plan-brief.md) | Zachowująca zachowanie granica domenowa dla ewaluacji reguł, testy i artefakty Architecta. |
| 3 | S-33 Champion review gate | [`champion-review-gate`](../changes/champion-review-gate/plan-brief.md) | Ewaluacja promptu i działająca recenzja AI na PR z bramką merge. |

## Stan lokalny i otwarte bramki (2026-12-29)

- **S-31 / Builder:** CI naprawione i zielone na PR #1/#2/#3; testy `monitor`: 370, `OK (skipped=1)`; dokumentacja i test plan gotowe. `pip-audit` po podniesieniu Django ≥6.1.4 i `sqlparse` 0.6.1 jest czysty (`No known vulnerabilities found`). Otwarte: niezależny review człowieka, smoke/screeny live oraz rejestr dowodów.
- **S-32 / Architect:** domena `monitor/domain/check_evaluation.py`, testy i artefakty zmergowane w `eb06b7b` (PR #1); raport zaktualizowany o faktyczny SHA i bieżące testy. Otwarte: niezależny review człowieka i wpis do rejestru dowodów.
- **S-33 / Champion:** plan, Promptfoo config, trusted workflow i testy kontraktowe są na `master` (PR #4 zmergowany `39e86bb`, w tym fix concurrency). Resolver działa na realnym PR (run `52509803856` — `resolve` success, `review`/`publish` skipped przy wyłączonej bramce). Provider zmieniony na Alibaba Cloud Model Studio Token Plan (portał kursu pozwala na innego providera): stała ewaluacja Promptfoo 0.126.0 przeszła 2/2 dla recenzenta `qwen3.8-flash` i sędziego `deepseek-v4-pro` (`eval-v8G-2026-12-29T11:55:17`); runtime action ładuje `prompts/review.txt` i używa ocenionego modelu/endpointu z wymuszonym `submit_review` i `enable_thinking: false`. Otwarte: GitHub Environment `ai-review` z sekretem `ALIBABA_TOKEN_PLAN_API_KEY`, `AI_REVIEW_ENABLED=true`, testy PR pozytywny/negatywny/fail-closed, branch protection na `master`, rejestr dowodów.
- Oficjalne kryteria i terminy odznak trzeba potwierdzić w portalu kursu. Nie wysyłaj zgłoszenia częściowego — wszystkie trzy odznaki zgłaszamy razem dopiero po zebraniu wymaganych dowodów.

## Dokumenty projektu

- [Design pakietu](design.md)
- [Ręczna checklista właściciela](manual-checklist.md)
- [Roadmapa M-08](../foundation/roadmap.md)

## Zasada zgłoszenia

Wybierz jeden aktualny termin i wyślij wszystkie trzy odznaki razem. Jeśli którykolwiek dowód nie jest gotowy, przesuń całe zgłoszenie; nie wysyłaj Buildera jako osobnego, wcześniejszego zgłoszenia.
