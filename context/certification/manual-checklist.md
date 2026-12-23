# Ręczna checklista właściciela — 10xBuilder / 10xArchitect / 10xChampion

Ten plik zawiera wyłącznie czynności wymagające dostępu właściciela do zewnętrznych usług lub decyzji certyfikacyjnej. Nie wklejaj tu sekretów, tokenów ani connection stringów.

## Przed implementacją

- [ ] Potwierdź w oficjalnym portalu kursu aktualne kryteria i terminy wszystkich trzech odznak.
- [ ] Potwierdź, że formularz pozwala zgłosić 10xBuilder, 10xArchitect i 10xChampion razem, w jednym oknie.
- [ ] Ustal jedno docelowe okno zgłoszenia. Jeśli nie wszystkie trzy odznaki są gotowe, przełóż całość — nie wysyłaj częściowego zgłoszenia.
- [ ] Potwierdź, czy repozytorium przyjmuje PR-y z forków. Nie udostępniaj sekretu workflowom dla niezaufanego kodu; nie używaj `pull_request_target` do uruchamiania agenta.

## Builder — CI i code review (S-31)

- [ ] Utwórz PR po uzgodnieniu commita/brancha i potwierdź, że bazowy workflow CI przechodzi z root repozytorium.
- [ ] Po dodaniu testu izolacji uruchom CI ponownie na PR i zachowaj link do runa.
- [ ] Zapewnij niezależny code review zmian S-31; zapisz link do review lub PR.

## Builder — dependency audit follow-up

- [ ] Przejrzyj 17 wyników `pip-audit` dotyczących `certifi`, `filelock` i `msgpack`, ustal zakres aktualizacji i ponów audyt. Obecny skan zwrócił exit code 1; zależności nie zostały zmienione w S-31.

## Builder — wdrożenie i demonstracja

- [ ] Potwierdź adres działającej aplikacji Render i sprawdź go ręcznie.
- [ ] Wykonaj bezpieczny smoke test: zaloguj się, utwórz przykładową regułę, uruchom ją i pokaż historię wyniku.
- [ ] Zrób zrzuty ekranu bez URL-i baz, sekretów, danych produkcyjnych i danych innych użytkowników.

## Architect — review i revision (S-32)

- [ ] Po uzyskaniu zgody na commit/PR zapewnij niezależny review człowieka. AI review wykrył jedną drobną niespójność okien historycznej mapy i nie zastępuje wymaganej weryfikacji człowieka.
- [ ] Po utworzeniu commita zweryfikuj, że mapa, notatki domenowe i raport są obecne w `HEAD`, i zapisz rzeczywisty SHA; nie używaj SHA bazowego jako SHA implementacji.
- [ ] Uruchom i zachowaj wynik CI na PR; lokalne testy nie zamykają tej bramki.

## Champion — warunki wstępne

- [ ] Ważne przed wdrożeniem: dopóki lokalna zmiana nie trafi na domyślną gałąź, aktywna wersja `.github/workflows/review.yml` w GitHubie pozostaje legacy z `workflow_dispatch`, mimo komentarza `DISABLED`; checkoutuje wybrany ref, ustawia `GH_TOKEN` z uprawnieniami zapisu i odwołuje się do klucza Anthropic. Nie dispatchuj jej z niezaufanego refu; wyłącz ten workflow w GitHub do czasu wdrożenia bezpiecznej wersji. Lokalna gałąź zawiera już zastępstwo `workflow_run`, ale nie zmienia to konfiguracji GitHuba. `AI_REVIEW_ENABLED` nie zabezpiecza legacy workflow.
- [ ] Potwierdź, że polityka organizacji dopuszcza przekazywanie diffów oraz tytułów/opisów PR-ów tego repozytorium do skonfigurowanej usługi Anthropic. Nie aktywuj automatycznej recenzji dla repozytorium ani zmian zawierających sekrety, connection stringi lub dane produkcyjne; walidator powinien blokować znane pliki i wzorce sekretów bez wypisywania dopasowanych wartości.
- [ ] Po wdrożeniu bezpiecznej wersji sprawdź granicę zaufania: obecny CI na `pull_request` ma tylko `contents: read`, bez sekretu i uprawnień zapisu; nowa wersja `.github/workflows/review.yml` reaguje wyłącznie na `workflow_run` z dokładnego CI workflow. Zaufany workflow-run używa kodu z domyślnej gałęzi repozytorium (`github.sha`), której nazwy nie wolno zakładać na podstawie gałęzi docelowej PR. Read-only resolver pyta Actions REST API o źródłowy run i jego `pull_requests`, wymaga dokładnego workflow ID i dokładnie jednego powiązanego PR, a następnie porównuje aktualny PR (to samo repozytorium, otwarty, baza `master`) z head/base skojarzonego PR; nie porównuje `run.head_sha`, który może być synthetic merge commit. Resolver działa bez sekretu, nawet gdy `AI_REVIEW_ENABLED` jest nieustawione. Job recenzji używa wyłącznie zaufanego workflow-run ref, ma read permissions i klucz; job publikacji ma wymagane write permissions, ale nie klucz. Żaden uprzywilejowany job nie checkoutuje ani nie uruchamia kodu PR, nie używamy `pull_request_target`, a jedynym artefaktem przekazywanym między jobami jest zweryfikowany wynik recenzji.
- [ ] Potwierdź na swoim koncie Anthropic dostęp do kandydatów w konfiguracji: recenzent `claude-haiku-5-5`, sędzia `llm-rubric` `claude-sonnet-5-5`. Anthropic oznacza oba jako aktywne w [tabeli cyklu życia modeli](https://platform.claude.com/docs/en/about-claude/model-deprecations) (sprawdzone 2026-11-24). Jeśli któryś jest niedostępny, wybierz dostępny model i zaktualizuj konfigurację ewaluacji. Obecny model runtime `claude-3-5-haiku-20241022` jest wycofany od 2026-02-19; nie zmieniaj runtime action, dopóki kandydat nie przejdzie ewaluacji.
- [ ] Użyj wyłącznie Promptfoo `0.126.0` dla tej ewaluacji. Opublikowana paczka tej wersji serializuje wymuszone `tool_use` jako JSON z polami recenzji pod `.input`; konfiguracja sprawdza `.input.verdict`. Jeśli zmienisz wersję Promptfoo, ponownie zweryfikuj format wyjścia.

## Champion — GitHub

- [ ] Po potwierdzeniu dostępu do kandydatów uruchom ewaluację zastępczego modelu (nie baseline wycofanego modelu) z własnego środowiska: `npx --yes promptfoo@0.126.0 eval -c .github/actions/ai-reviewer/promptfooconfig.yaml`. Przekaż klucz do procesu wyłącznie przez zabezpieczony mechanizm właściciela — nie wpisuj go w poleceniu, pliku ani logu; potwierdź asercje dla obu syntetycznych diffów.
- [ ] Po wdrożeniu workflow na domyślną gałąź, ale przed dodaniem sekretu, pozostaw `AI_REVIEW_ENABLED` nieustawione i uruchom bezsekretowy test resolvera na PR z tego repozytorium do `master`. Potwierdź rzeczywisty `GITHUB_REF`/domyślną gałąź, CI workflow ID, dokładnie jeden element w `pull_requests`, zgodność head/base repozytoriów oraz `associated.head.sha == current_pr.head.sha`. Zapisz link do runa; nie uruchamiaj recenzji AI na tym etapie.
- [ ] Dopiero po zaliczeniu ewaluacji i potwierdzeniu rzeczywistego `workflow_run` utwórz GitHub Environment `ai-review`, ogranicz dozwolone deployments do zaobserwowanego zaufanego workflow-run ref (zwykle domyślnej gałęzi, nie automatycznie `master`) i dodaj tam sekret `ANTHROPIC_API_KEY`. Wartość wpisz bezpośrednio w GitHub; nie wysyłaj jej agentowi ani nie zapisuj w repozytorium.
- [ ] Po konfiguracji Environment ustaw repository variable `AI_REVIEW_ENABLED=true`; otwórz lub odśwież testowy PR w tym repozytorium, aby uruchomić nowy CI/workflow-run, i sprawdź, że `AI Code Review` uruchamia się automatycznie.
- [ ] Zachowaj link do PR-a, komentarz agenta i status checka; zrzuty/logi muszą być zredagowane z sekretów.
- [ ] Wykonaj negatywny test na syntetycznym diffie z celowo niebezpieczną zmianą; potwierdź `fail` i czerwony check. Nie scalaj tego PR-a.
- [ ] Sprawdź fail-closed paths: błąd joba recenzji, brak/błędny artefakt i niepoprawny diff muszą dawać `failure` na zweryfikowanym aktualnym SHA; po zmianie head nie wolno publikować statusu na starym SHA.
- [ ] Ustaw w branch protection/ruleset wymagany commit-status context `AI Code Review` dla właściwej gałęzi `master`.
- [ ] Nie zmieniaj modelu ani promptu runtime action, dopóki wybrany model zastępczy nie przejdzie stałego zestawu Promptfoo; zapisz identyfikatory recenzenta i sędziego, przypiętą wersję Promptfoo oraz wynik bez ujawniania sekretu.

## Pakiet dowodów i zgłoszenie

> S-32 ma już lokalne notatki domenowe, ukierunkowaną aktualizację mapy i raport, ale zmiany pozostają niezacommitowane. Pozostaw rejestr dowodów niezaznaczony do czasu weryfikacji commitów i wymaganych bramek; lokalny artefakt nie jest dowodem PR/CI.

- [ ] Zbierz SHA commitów trzech slice'ów, wynik testów, README i link do aplikacji.
- [ ] Dołącz mapę repozytorium, domenowe notatki Architecta oraz raport ograniczony do dwóch stron.
- [ ] Dołącz link/screeny z PR-a AI review: komentarz, werdykt, etykietę i wymagany check.
- [ ] Sprawdź, że żaden dowód nie zawiera sekretów ani produkcyjnych connection stringów.
- [ ] W formularzu wybierz wszystkie trzy odznaki i wyślij komplet w jednym wybranym oknie.

## Rejestr dowodów (uzupełnić przed wysłaniem)

| Obszar | Link / ścieżka dowodu | Zweryfikowane |
|---|---|---|
| Builder — działająca aplikacja |  | ☐ |
| Builder — testy i test plan |  | ☐ |
| Architect — mapa i notatki domenowe |  | ☐ |
| Architect — raport ≤ 2 strony |  | ☐ |
| Champion — testowy PR i werdykt |  | ☐ |
| Champion — wymagany check w branch protection |  | ☐ |
| Formularz — wszystkie 3 odznaki w jednym zgłoszeniu |  | ☐ |
