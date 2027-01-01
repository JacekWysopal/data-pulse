# Zrzuty ekranu — rejestr dowodów

Tu zapisuj **zredagowane** zrzuty ekranu (PNG/JPG), albo trzymaj je w zewnętrznym folderze i wklej link w tabeli „Rejestr dowodów” w `context/certification/manual-checklist.md`.

## Zasady bezpieczeństwa (obowiązkowe)

Przed zapisem zrzutu sprawdź, że **nie widać na nim**:

- `DATABASE_URL`, `MONITORED_DATABASE_URL`, żadnego connection stringa ani hasła,
- klucza API / tokenu (Alibaba, GitHub, Render, Neon),
- wartości sekretów w ustawieniach GitHub Environment (samą nazwę sekretu można pokazać, wartość nigdy),
- danych innych użytkowników ani produkcyjnych danych wrażliwych.

Jeśli przypadkiem coś widać — **usuń plik i zrób zrzut ponownie**, nie wklejaj go do repo ani czatu.

## Proponowane nazwy plików

Builder (S-31) — stan 2027-01-01: wszystkie 5 sprawdzone i wysłane w formularzu Buildera:

- `builder-01-login.png` — ekran logowania / zalogowany widok aplikacji Render (opcjonalny)
- `builder-02-rule-run-all.png` — strona główna po zalogowaniu: utworzona reguła + „Run all”
- `builder-03-history.png` — historia wyniku reguły (prezentacja danych)
- `builder-04-rule-form.png` — formularz dodawania reguły (Main Feature #1: data entry)
- `builder-05-tests-passing.png` — zielony job CI `test` z `Run Django tests`, `Ran 371 tests ... OK (skipped=1)` (Passing Test(s))

Champion (S-33) — wymagane przez kurs M5L2-L3 (stan 2026-12-31: wszystkie 3 dodane i sprawdzone):

- `champion-01-pr6-pass-comment-label.png` — PR #6: komentarz code review od agenta i label `ai-cr:passed` (działanie na PR)
- `champion-06-pipeline-jobs.png` — widok pipeline'u z widocznymi jobami (`resolve`, `review`, `publish`) na Actions run #22 dla PR #6
- `champion-07-review-job-logs.png` — logi joba `review` podczas code review (`Run AI reviewer` + `Upload structured AI review result`; bez wartości sekretów)

Champion (S-33) — dodatkowe dowody (nie zaszkodzą, warto dołączyć):

- `champion-02-pr7-fail-comment-label.png` — PR #7: komentarz `fail`, label `ai-cr:failed`
- `champion-03-pr8-fail-closed.png` — PR #8: fail-closed, czerwony check `AI Code Review`
- `champion-04-environment-ai-review.png` — Settings → Environments → `ai-review` (allowlist `master`, bez wartości sekretu)
- `champion-05-branch-protection.png` — Settings → Branches → `master` z wymaganym `AI Code Review`

## Gdzie je podpiąć

W `context/certification/manual-checklist.md`:

- wiersz `Builder — działająca aplikacja` → URL aplikacji Render,
- wiersz `Builder — screeny` / `Champion — screeny (bez sekretów)` → ścieżki plików lub link do folderu,
- po dodaniu ustaw `☑` w kolumnie „Zweryfikowane”.

Możesz trzymać zrzuty poza repo (np. prywatny folder w chmurze dostępny dla recenzenta) — wtedy wpisz link w rejestrze. Jeśli commitujesz je do repo, rób to po zmergowaniu PR z tym README i tylko po sprawdzeniu, że nie zawierają sekretów.
