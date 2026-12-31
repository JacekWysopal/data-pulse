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

Builder (S-31):

- `builder-01-login.png` — ekran logowania / zalogowany widok aplikacji Render
- `builder-02-rule-run-all.png` — utworzona reguła + „Run all”
- `builder-03-history.png` — historia wyniku reguły

Champion (S-33) — wymagane przez kurs M5L2-L3:

- `champion-01-pr6-pass-comment-label.png` — PR #6: komentarz code review od agenta i label `ai-cr:passed` (działanie na PR)
- `champion-06-pipeline-jobs.png` — **do zrobienia:** widok pipeline'u z widocznymi jobami (np. Actions run `52542195791`: `resolve`, `review`, `publish`)
- `champion-07-review-job-logs.png` — **do zrobienia:** logi joba podczas code review (np. job `162562719577`, krok `Run AI reviewer` / `Upload structured AI review result`; `api-key` musi być widoczne jako `***`)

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
