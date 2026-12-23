---
topic: "Builder readiness: test coverage, CI correctness and project documentation"
researcher: pi
git_commit: 819ba27
branch: dev
repository: data-pulse
tags: [research, builder, tests, ci, documentation]
status: complete
---

# Research: Builder test readiness

## Summary

Nie ma wskazanego braku funkcji produktowej, który wymagałby rozbudowy aplikacji dla Buildera. Własność danych jest już egzekwowana w widokach i usługach, a repo ma szerokie testy izolacji. Najbardziej konkretny brak kodowy to brak testu integracyjnego potwierdzającego, że ręczne uruchomienie reguł dla użytkownika A nie przetwarza reguł B. Dodatkowo CI wskazuje nieistniejący podkatalog `data-pulse/` jako `working-directory`, mimo że `manage.py` jest w root.

## Evidence

- `monitor/views.py:42-43` — dashboard filtruje reguły po `request.user`; `:79` przekazuje zalogowanego użytkownika do `run_checks_for_user()`.
- `monitor/views.py:86-160`, `:224-241`, `:299-352` — uruchamianie, edycja, historia, schematy i połączenia są ograniczane do właściciela.
- `monitor/services.py:507-520` — `run_checks_for_user()` wybiera `Rule.objects.filter(user=user)`.
- `monitor/tests.py` — istnieją `RunChecksViewTest`, `PerUserIsolationTest`, `UserIsolationTest`, testy API oraz test `preview_rule` dla połączenia innego użytkownika. Nie znaleziono osobnego testu usługi sprawdzającego, że `run_checks_for_user(A)` zapisuje wyniki wyłącznie dla reguł A.
- `.github/workflows/ci.yml` — kroki testów i instalacji używają `working-directory: data-pulse`; w root repo istnieje `manage.py` i nie ma katalogu potomnego `data-pulse/`. Workflow może więc kończyć się przed uruchomieniem testów.
- `.github/workflows/ci.yml` używa tagów `actions/checkout@v4` i `actions/setup-python@v5`, a repozytoryjne wymagania kursu nakazują przypinać akcje do pełnych SHA.
- `context/foundation/tech-stack.md` deklaruje `has_auth: false` i brak auth w MVP; `context/foundation/prd.md` opisuje brak uwierzytelniania oraz Streamlit. Aplikacja jest Django i ma rejestrację, logowanie oraz dane per użytkownik.
- `README.md` jest pusty; nie ma `context/foundation/test-plan.md`.

## Conclusion and boundaries

1. W S-31 naprawiamy uruchamialność testów CI i dokładamy test regresyjny, nie nową funkcję aplikacji.
2. Dokumentujemy realne ryzyko izolacji i aktualizujemy README, PRD oraz tech stack na podstawie bieżącego kodu.
3. Nie dodajemy migracji. Nie dotykamy `DATABASE_URL` ani `MONITORED_DATABASE_URL`; testy pozostają lokalne/CI z pustą konfiguracją monitored DB.
4. Działanie na Render i komplet wymagań certyfikacyjnych wymagają ręcznej weryfikacji właściciela.
