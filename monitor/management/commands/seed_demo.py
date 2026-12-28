"""
Seed command — wypełnia bazę przykładowymi regułami i historią wyników.
Uruchomienie: python manage.py seed_demo [--user <username>]
Domyślnie reguły należą do pierwszego superusera; jeśli żaden nie istnieje,
komenda kończy się bez tworzenia danych.
Idempotentny — nie tworzy duplikatów jeśli reguły już istnieją.
"""
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from monitor.models import CheckRun, Rule, RuleResult


RULES = [
    # (name, schema, table, timestamp_col, max_age_h, min_rows)
    ('orders_freshness',      'public', 'orders',           'created_at',   1,   100),
    ('users_volume',          'public', 'users',            None,           None, 500),
    ('events_log',            'public', 'events',           'logged_at',    2,   None),
    ('products_sync',         'public', 'products',         'synced_at',    24,  50),
    ('payments_freshness',    'public', 'payments',         'paid_at',      6,   10),
    ('sessions_volume',       'public', 'sessions',         None,           None, 1000),
    ('alerts_log',            'public', 'alerts',           'triggered_at', 1,   None),
    ('inventory_snapshot',    'public', 'inventory',        'snapshot_at',  48,  200),
    ('dim_customers',         'public', 'dim_customers',    None,           None, 5000),
    ('fact_sales_daily',      'public', 'fact_sales',       'sale_date',    25,  None),
    ('api_logs',              'public', 'api_requests',     'ts',           1,   None),
    ('reports_cache',         'public', 'report_snapshots', 'generated_at', 12,  None),
]


def _make_result(run, rule, status, row_count=None, age_hours=None, error=''):
    RuleResult.objects.create(
        run=run,
        rule=rule,
        checked_at=run.started_at + timedelta(seconds=random.randint(0, 30)),
        status=status,
        row_count=row_count,
        last_record_age_hours=age_hours,
        error_message=error,
    )


class Command(BaseCommand):
    help = 'Seed demo rules and check history'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            dest='user',
            default=None,
            help='Username that will own the seeded rules. Defaults to the first superuser.',
        )

    def handle(self, *args, **options):
        created = 0
        User = get_user_model()
        username = options.get('user')

        if username:
            try:
                owner = User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f'User "{username}" does not exist.')
        else:
            owner = User.objects.filter(is_superuser=True).order_by('pk').first()
            if owner is None:
                self.stdout.write('  Brak superusera — pomijam seed demo (utwórz konto i uruchom ponownie).')
                return

        # 1. Utwórz / zaktualizuj reguły
        rule_objs = []
        for name, schema, table, ts_col, max_age, min_rows in RULES:
            rule, new = Rule.objects.get_or_create(
                user=owner,
                name=name,
                defaults=dict(
                    schema_name=schema,
                    table_name=table,
                    timestamp_column=ts_col or '',
                    max_age_hours=max_age,
                    min_row_count=min_rows,
                )
            )
            # Update schema/table in case old rule had wrong values
            if not new and (rule.schema_name != schema or rule.table_name != table):
                rule.schema_name = schema
                rule.table_name = table
                rule.timestamp_column = ts_col or ''
                rule.max_age_hours = max_age
                rule.min_row_count = min_rows
                rule.save()
            if new:
                created += 1
            rule_objs.append(rule)

        self.stdout.write(f'  Reguły: {created} nowych / {len(rule_objs)} łącznie')

        # 2. Czy mamy już historię?
        if CheckRun.objects.count() >= 5:
            self.stdout.write('  Historia już istnieje — pomijam.')
            return

        # 3. Generuj 8 przebiegów historycznych
        now = timezone.now()
        for i in range(8, 0, -1):
            started = now - timedelta(hours=i * 3 + random.randint(0, 30))
            run = CheckRun.objects.create(
                started_at=started,
                finished_at=started + timedelta(seconds=random.randint(4, 25)),
            )

            for rule in rule_objs:
                # Symuluj realistyczne dane
                rng = random.random()

                if rule.name == 'users_volume':
                    # Czasem FAIL (za mało)
                    count = random.randint(420, 600)
                    status = 'OK' if count >= (rule.min_row_count or 0) else 'FAIL'
                    _make_result(run, rule, status, row_count=count)

                elif rule.name == 'events_log':
                    # Czasem ERROR (brak połączenia)
                    if rng < 0.15:
                        _make_result(run, rule, 'ERROR', error='connection refused: analytics host unreachable')
                    else:
                        age = round(random.uniform(0.1, 4.0), 2)
                        status = 'OK' if age <= (rule.max_age_hours or 999) else 'FAIL'
                        _make_result(run, rule, status, age_hours=age)

                elif rule.name in ('api_logs', 'alerts_log'):
                    # Szybkie tabele — prawie zawsze świeże
                    age = round(random.uniform(0.0, 1.5), 2)
                    status = 'OK' if age <= (rule.max_age_hours or 999) else 'FAIL'
                    _make_result(run, rule, status, age_hours=age)

                elif rule.name == 'dim_customers':
                    count = random.randint(4800, 6500)
                    status = 'OK' if count >= (rule.min_row_count or 0) else 'FAIL'
                    _make_result(run, rule, status, row_count=count)

                elif rule.timestamp_column and rule.min_row_count:
                    # Obie reguły
                    count = random.randint(
                        int((rule.min_row_count or 10) * 0.8),
                        int((rule.min_row_count or 10) * 2.5),
                    )
                    age = round(random.uniform(0.1, (rule.max_age_hours or 24) * 1.3), 2)
                    vol_ok = count >= (rule.min_row_count or 0)
                    age_ok = age <= (rule.max_age_hours or 999)
                    status = 'OK' if (vol_ok and age_ok) else 'FAIL'
                    _make_result(run, rule, status, row_count=count, age_hours=age)

                elif rule.timestamp_column:
                    age = round(random.uniform(0.1, (rule.max_age_hours or 24) * 1.3), 2)
                    status = 'OK' if age <= (rule.max_age_hours or 999) else 'FAIL'
                    _make_result(run, rule, status, age_hours=age)

                else:
                    count = random.randint(
                        int((rule.min_row_count or 100) * 0.7),
                        int((rule.min_row_count or 100) * 3),
                    )
                    status = 'OK' if count >= (rule.min_row_count or 0) else 'FAIL'
                    _make_result(run, rule, status, row_count=count)

        self.stdout.write(self.style.SUCCESS(f'  Seed gotowy — {CheckRun.objects.count()} przebiegów w bazie.'))
