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

Champion (S-33):

- `champion-01-pr6-pass-comment-label.png` — PR #6: komentarz, label `ai-cr:passed`, zielony check `AI Code Review`
- `champion-02-pr7-fail-comment-label.png` — PR #7: komentarz `fail`, label `ai-cr:failed`, czerwony check
- `champion-03-pr8-fail-closed.png` — opcjonalnie PR #8: fail-closed czerwony check
- `champion-04-environment-ai-review.png` — Settings → Environments → `ai-review` (allowlist `master`, bez wartości sekretu)
- `champion-05-branch-protection.png` — Settings → Branches → `master` z wymaganym `AI Code Review`

## Gdzie je podpiąć

W `context/certification/manual-checklist.md`:

- wiersz `Builder — działająca aplikacja` → URL aplikacji Render,
- wiersz `Builder — screeny` / `Champion — screeny (bez sekretów)` → ścieżki plików lub link do folderu,
- po dodaniu ustaw `☑` w kolumnie „Zweryfikowane”.

Możesz trzymać zrzuty poza repo (np. prywatny folder w chmurze dostępny dla recenzenta) — wtedy wpisz link w rejestrze. Jeśli commitujesz je do repo, rób to po zmergowaniu PR z tym README i tylko po sprawdzeniu, że nie zawierają sekretów.
