# Pakiet 10x — DataPulse

To indeks przygotowania jednego zgłoszenia obejmującego **10xBuilder, 10xArchitect i 10xChampion**. W lokalnym working tree są artefakty S-31, S-32 i S-33; wymagane pliki są staged, ale nie zostały zacommitowane ani zweryfikowane na PR-ze. Staging nie zastępuje PR/CI ani ręcznych bramek. Żadna odznaka nie jest jeszcze gotowa do zgłoszenia jako komplet.

## Kolejność wdrażania

| Kolejność | Slice | Change | Co dostarcza |
|---|---|---|---|
| 1 | S-31 Builder test readiness | [`builder-test-readiness`](../changes/builder-test-readiness/plan-brief.md) | Naprawione CI, testy izolacji oraz aktualna dokumentacja projektu i planu testów. |
| 2 | S-32 Architect check engine | [`architect-check-engine`](../changes/architect-check-engine/plan-brief.md) | Zachowująca zachowanie granica domenowa dla ewaluacji reguł, testy i artefakty Architecta. |
| 3 | S-33 Champion review gate | [`champion-review-gate`](../changes/champion-review-gate/plan-brief.md) | Ewaluacja promptu i działająca recenzja AI na PR z bramką merge. |

## Stan lokalny i otwarte bramki (2026-12-23)

- **S-31 / Builder:** lokalne testy, izolacja i dokumentacja są przygotowane; świeży pełny zestaw lokalny: 365 testów, 364 zaliczone i 1 istniejący skip. CI na rzeczywistym PR, niezależny review i ręczny smoke test Rendera nadal wymagają właściciela. `pip-audit` zgłosił 17 ustaleń w `certifi`, `filelock` i `msgpack`; triage jest otwarty.
- **S-32 / Architect:** ekstrakcja predykatów, testy i dokumentacja/mapa/raport są staged lokalnie. Świeży pełny zestaw: 365 testów, 364 zaliczone i 1 istniejący skip. Pierwszy review całego working tree wskazał problemy z uruchamianiem helperów, zapisem outputów i maskowaniem haseł; zostały poprawione. Końcowy read-only review nie znalazł Critical/Important; drobna niespójność dokumentowania stagingu została usunięta przez staging kompletu. Niezależny review człowieka, finalny commit SHA i PR CI nadal są pending.
- **S-33 / Champion:** plan/research, stały zestaw Promptfoo, trusted workflow, walidatory i offline contract tests są staged lokalnie. Ewaluacja kandydata Promptfoo, hosted workflow/ref, testowy PR i wymagany branch protection nie zostały zweryfikowane. Ewaluacja kandydata `claude-haiku-5-5` z sędzią `claude-sonnet-5-5` jest wymagana przed zmianą modelu runtime; obecny model runtime pozostaje wycofany. Workflow review pozostaje wyłączony do czasu spełnienia bramek właściciela.
- Oficjalne kryteria i terminy odznak trzeba potwierdzić w portalu kursu. Nie wysyłaj zgłoszenia częściowego — wszystkie trzy odznaki zgłaszamy razem dopiero po zebraniu wymaganych dowodów.

S-32 i S-33 pozostają osobnymi change'ami, aby dało się je niezależnie reviewować. Lokalny postęp S-32 nie oznacza zaliczenia bramki S-31 ani CI.

## Dokumenty projektu

- [Design pakietu](design.md)
- [Ręczna checklista właściciela](manual-checklist.md)
- [Roadmapa M-08](../foundation/roadmap.md)

## Zasada zgłoszenia

Wybierz jeden aktualny termin i wyślij wszystkie trzy odznaki razem. Jeśli którykolwiek dowód nie jest gotowy, przesuń całe zgłoszenie; nie wysyłaj Buildera jako osobnego, wcześniejszego zgłoszenia.
