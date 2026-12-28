# DataPulse

DataPulse to aplikacja webowa Django do monitorowania świeżości danych i liczby wierszy w bazach PostgreSQL oraz MySQL. Zalogowani użytkownicy zarządzają własnymi połączeniami i regułami, uruchamiają sprawdzenia ręcznie lub według harmonogramu oraz przeglądają historię wyników.

## Stack

- Python 3.12, Django 6, `uv`
- SQLite lokalnie i w testach; wdrożona baza aplikacji jest konfigurowana osobno przez `DATABASE_URL`
- Oddzielne, należące do użytkowników połączenia do monitorowanych baz PostgreSQL/MySQL
- Render Web Service i Cron Job zdefiniowane w `render.yaml`
- GitHub Actions uruchamia testy aplikacji z katalogu głównego repozytorium

## Lokalny development

Zainstaluj Python 3.12 i `uv`. W PowerShell ustaw lokalny, nieprodukcyjny klucz Django oraz wymuś lokalną bazę SQLite przed poleceniami `manage.py`:

```powershell
uv sync
$env:SECRET_KEY = 'replace-with-a-local-only-development-key'
$env:DEBUG = 'True'
$env:ALLOWED_HOSTS = 'localhost,127.0.0.1'
$env:DATABASE_URL = ''
$env:MONITORED_DATABASE_URL = ''

uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Aplikacja jest dostępna pod `http://127.0.0.1:8000/`. Rejestracja jest również dostępna pod `/signup/`.

Uruchom kontrolę konfiguracji i testy w tym samym, sanitizowanym środowisku:

```powershell
$env:SECRET_KEY = 'ci-secret-key-not-for-production'
$env:DEBUG = 'True'
$env:DATABASE_URL = ''
$env:MONITORED_DATABASE_URL = ''
uv run python manage.py check
uv run python manage.py test monitor --verbosity=2
uv run pip-audit
```

Standardowy zestaw testów używa SQLite i mockuje połączenia do baz monitorowanych; nie wymaga poświadczeń ani nie łączy się z rzeczywistą bazą monitorowaną.

## Granice baz danych

- **Baza aplikacji (`DATABASE_URL`)** przechowuje użytkowników Django, reguły, połączenia, przebiegi i wyniki. Pusta wartość wybiera SQLite lokalnie/w testach; konfiguracja środowiska wdrożeniowego jest oddzielna.
- **Bazy monitorowane** są konfigurowane w aplikacji jako należące do użytkowników rekordy `Connection`. `monitor/services.py` jest granicą, która otwiera te połączenia i wykonuje sprawdzenia. Nie commituj ani nie publikuj connection stringów, poświadczeń lub danych produkcyjnych.

Ręczne uruchomienia „run all” w UI/API są ograniczone przez `run_checks_for_user(user)`. Render Cron uruchamia `python manage.py run_scheduled`, który wybiera należne reguły wszystkich użytkowników i wywołuje `run_single_rule(rule)`. `run_all_checks()` jest osobną, nieograniczoną usługą, a nie punktem wejścia schedulera.

## Wdrożenie

Konfiguracja Render Web Service i Cron Job znajduje się w `render.yaml`. Zmienne wdrożeniowe i sekrety ustawiaj bezpośrednio w Render — nie zapisuj ich w repozytorium. Baza aplikacji na produkcji to Neon PostgreSQL (bezpośredni endpoint, `sslmode=require`) podpięty przez `DATABASE_URL` w obu serwisach Render (web i cron). Testy automatyczne i CI pozostają na SQLite (`DATABASE_URL=''`); nie utrzymujemy osobnego projektu Neon pod bazę testową. Skrypt `scripts/seed_postgres.sql` wypełnia przykładowymi danymi monitorowaną bazę demo, nie bazę aplikacji. Workflow GitHub Actions dla wdrożenia jest w `.github/workflows/deploy.yml`. Publiczny adres aplikacji nie jest tu podany; przed jego udostępnieniem potwierdź aktualny adres z właścicielem.
