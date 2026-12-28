---
starter_id: django
package_manager: uv
project_name: data-pulse
hints:
  language_family: python
  team_size: solo
  deployment_target: render
  ci_provider: github-actions
  ci_default_flow: auto-deploy-on-merge
  bootstrapper_confidence: verified
  path_taken: standard
  quality_override: false
  self_check_answers: null
  has_auth: true
  has_payments: false
  has_realtime: false
  has_ai: false
  has_background_jobs: true
---

## Why this stack

DataPulse to aplikacja webowa Django (Python 3.12) do monitorowania reguł użytkowników w bazach PostgreSQL i MySQL. Django zapewnia używane obecnie ORM, formularze, uwierzytelnianie sesyjne, panel administracyjny i routing; `uv` zarządza zależnościami. Baza aplikacji przechowuje użytkowników, reguły, połączenia, przebiegi i wyniki: lokalnie/testowo używany jest SQLite, a wdrożenie konfiguruje bazę przez `DATABASE_URL`. Monitorowane bazy są oddzielnymi rekordami `Connection` należącymi do użytkowników i są obsługiwane w `monitor/services.py` przez sterowniki PostgreSQL/MySQL. Ręczne uruchomienia „run all” w UI/API są ograniczone przez `run_checks_for_user(user)`. Render Cron uruchamia co minutę `run_scheduled`; komenda wybiera należne reguły wszystkich użytkowników i wywołuje `run_single_rule(rule)`. `run_all_checks()` jest osobną usługą, a nie wejściem schedulera. Render hostuje Web Service i Cron Job zdefiniowane w `render.yaml`; aplikację Django obsługują Gunicorn i WhiteNoise. GitHub Actions uruchamia CI z katalogu głównego repozytorium. Uwierzytelnianie i zadania harmonogramowane są częścią aplikacji; płatności, funkcje czasu rzeczywistego i AI w produkcie nie są.
