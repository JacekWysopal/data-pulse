from django.test import SimpleTestCase

from monitor.domain.title_formatting import normalize_title


class NormalizeTitleTests(SimpleTestCase):
    def test_collapses_internal_and_edge_whitespace(self):
        self.assertEqual(normalize_title("  DataPulse\t\n  rule  "), "DataPulse rule")

    def test_empty_title_stays_empty(self):
        self.assertEqual(normalize_title("   "), "")
