"""Tests for generate_stats.py. Run: python -B .github/scripts/test_generate_stats.py"""
import io
import unittest
import urllib.error
from unittest import mock

import generate_stats as g


def http_error(code):
    return urllib.error.HTTPError("https://example.invalid", code, "x", None, None)


class StatsTests(unittest.TestCase):
    def test_language_count_is_not_capped_at_six(self):
        repos = [{"language": f"L{i}"} for i in range(9)]
        data = g.summarise(repos)
        self.assertEqual(data["language_count"], 9)
        self.assertEqual(len(data["languages"]), 6)

    def test_card_has_no_star_figure(self):
        self.assertNotIn("Stars", g.card("light", g.summarise([]), "1 Jan 2027"))

    def test_retries_a_server_error_then_succeeds(self):
        answers = [http_error(502), io.BytesIO(b"[]")]
        with mock.patch("urllib.request.urlopen", side_effect=answers), mock.patch("time.sleep"):
            self.assertEqual(g.get_json("req"), [])

    def test_does_not_retry_a_client_error(self):
        with mock.patch("urllib.request.urlopen", side_effect=http_error(404)) as opened:
            with self.assertRaises(urllib.error.HTTPError):
                g.get_json("req")
        self.assertEqual(opened.call_count, 1)

    def test_failure_leaves_cards_unchanged(self):
        with mock.patch.object(g, "fetch_repos", side_effect=ConnectionResetError), \
                mock.patch("builtins.open") as opened, mock.patch("sys.argv", ["x"]):
            self.assertEqual(g.main(), 0)
        opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
