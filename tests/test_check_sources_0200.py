"""Tests for the official source check (decision 0200): every source collected, due ones oldest first, malformed entries fail, --online reported with a fake fetcher, and nothing written."""
import io
import sys
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_all  # noqa: E402
import check_sources  # noqa: E402
from check_sources import FetchResult  # noqa: E402
from support import TempDirTestCase  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2027, 3, 1)

PACK = """schema = 1
country = "Testland"
review_by = "2027-02-16"
local_source = { url = "https://pack.example.org/local", checked = "2026-11-16" }

[[number]]
number = "123"
service = "Emergency"
source = { url = "https://pack.example.org/number", checked = "2026-11-10" }
"""
PROMPTS = """schema = 3

[[prompt]]
id = "two-ways"
review_every = 12
source = { title = "A page", url = "https://prompts.example.org/fire", checked = "2026-01-31" }

[[scenario]]
id = "drill"
sources = [
  { title = "Old page", url = "https://prompts.example.org/old", checked = "2026-06-01" },
  { title = "Newer page", url = "https://prompts.example.org/new", checked = "2026-12-20" },
]
"""
SEASONAL = """schema = 1

[sources.heat]
title = "Heat"
url = "https://season.example.org/heat"
checked = "2026-10-01"

[[checklists]]
key = "before_summer"
items = [ { key = "water", words = "Look over the water.", source = "heat" } ]
"""
CATALOGUE = (
    "key,name,shelf_life_source,notes\n"
    "beans,Beans,https://shop.example.org/cans (checked 2026-09-01),"
    "Pack size observed 2026-12-16: https://shop.example.org/beans. Check the label.\n"
    "rice,Rice,,\n"
)


def no_network(url):
    raise AssertionError(f"tried the network for {url}")


class SourceTree(TempDirTestCase):
    """A small made-up repository with one file of each kind that holds sources."""

    def setUp(self):
        super().setUp()
        self.write("src/dashboard/packs/testland.toml", PACK)
        self.write("modules/readiness/prompts.toml", PROMPTS)
        self.write("modules/routines/seasonal.toml", SEASONAL)
        self.write("modules/stock/catalogue.csv", CATALOGUE)
        self.write("modules/stock/labels.toml", 'title = "No links here"\n')

    def run_main(self, *argv, fetcher=no_network, today=TODAY):
        out, sleeps = io.StringIO(), []
        code = check_sources.main(list(argv), fetcher=fetcher, today=today, out=out, root=self.tmp,
                                  sleep=sleeps.append)
        return code, out.getvalue(), sleeps


class CollectTests(SourceTree):
    def test_collects_every_kind_of_file(self):
        sources, problems = check_sources.collect(self.tmp)
        self.assertEqual(problems, [])
        where = {s.url: s.where for s in sources}
        self.assertEqual(where["https://pack.example.org/local"], "src/dashboard/packs/testland.toml: local_source")
        self.assertEqual(where["https://pack.example.org/number"],
                         'src/dashboard/packs/testland.toml: number "123" source')
        self.assertEqual(where["https://prompts.example.org/fire"],
                         'modules/readiness/prompts.toml: prompt "two-ways" source')
        self.assertEqual(where["https://prompts.example.org/new"],
                         'modules/readiness/prompts.toml: scenario "drill" sources[2]')
        self.assertEqual(where["https://season.example.org/heat"], "modules/routines/seasonal.toml: sources.heat")
        self.assertEqual(where["https://shop.example.org/cans"],
                         "modules/stock/catalogue.csv: beans shelf_life_source")
        self.assertEqual(where["https://shop.example.org/beans"], "modules/stock/catalogue.csv: beans notes")
        self.assertEqual(len(sources), 8)

    def test_review_dates_come_from_the_file(self):
        sources = {s.url: s for s in check_sources.collect(self.tmp)[0]}
        self.assertEqual(sources["https://pack.example.org/number"].review_by, date(2027, 2, 16))
        # review_every = 12 months after 31 January 2026; a short month keeps the day inside it.
        self.assertEqual(sources["https://prompts.example.org/fire"].review_by, date(2027, 1, 31))
        self.assertEqual(check_sources.add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertIsNone(sources["https://season.example.org/heat"].review_by)
        self.assertEqual(check_sources.due_date(sources["https://season.example.org/heat"]), date(2026, 12, 30))

    def test_the_real_repository_has_sources_from_every_place_and_none_malformed(self):
        sources, problems = check_sources.collect(ROOT)
        self.assertEqual(problems, [])
        files = {s.where.split(":")[0] for s in sources}
        for expected in ("src/dashboard/packs/australia.toml", "src/dashboard/packs/united_states.toml",
                         "modules/readiness/prompts.toml", "modules/routines/seasonal.toml",
                         "modules/stock/catalogue.csv"):
            self.assertIn(expected, files)
        self.assertTrue(all(s.url.startswith("https://") for s in sources))
        self.assertEqual(check_sources.main([], fetcher=no_network, today=date(2026, 12, 12), out=io.StringIO()), 0)


class DueTests(SourceTree):
    def test_due_links_are_listed_oldest_check_first(self):
        rows = check_sources.due(check_sources.collect(self.tmp)[0], TODAY)
        self.assertEqual([row[0] for row in rows], [
            "https://prompts.example.org/fire",   # checked 2026-01-31, review 2027-01-31
            "https://prompts.example.org/old",    # checked 2026-06-01, 90 days
            "https://shop.example.org/cans",      # checked 2026-09-01, 90 days
            "https://season.example.org/heat",    # checked 2026-10-01, 90 days
            "https://pack.example.org/number",    # checked 2026-11-10, review 2027-02-16
            "https://pack.example.org/local",     # checked 2026-11-16, review 2027-02-16
        ])
        # Checked 20 and 16 December 2026 with no review date: not due until March.
        self.assertNotIn("https://prompts.example.org/new", [row[0] for row in rows])
        self.assertNotIn("https://shop.example.org/beans", [row[0] for row in rows])

    def test_a_longer_max_age_and_an_earlier_day_list_fewer(self):
        sources = check_sources.collect(self.tmp)[0]
        self.assertEqual([r[0] for r in check_sources.due(sources, date(2026, 12, 1))],
                         ["https://prompts.example.org/old", "https://shop.example.org/cans"])
        self.assertEqual([r[0] for r in check_sources.due(sources, TODAY, max_age=365)],
                         ["https://prompts.example.org/fire", "https://pack.example.org/number",
                          "https://pack.example.org/local"])

    def test_due_dates_never_fail_the_check(self):
        code, text, _ = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("Due for a re-check: 6", text)
        self.assertIn("Malformed entries: 0", text)


class MalformedTests(SourceTree):
    def assert_fails_with(self, relative, text, wording):
        self.write(relative, text)
        _, problems = check_sources.collect(self.tmp)
        self.assertTrue(any(wording in p for p in problems), problems)
        code, report, _ = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("malformed source entr", report)

    def test_missing_link(self):
        self.assert_fails_with("modules/demo/prompts.toml", '[[prompt]]\nid = "a"\nsource = { checked = "2026-11-16" }\n'
                               '# https://example.org mentioned in a comment only\n', "no link (url)")

    def test_missing_check_date(self):
        self.assert_fails_with("modules/demo/prompts.toml",
                               '[[prompt]]\nid = "a"\nsource = { url = "https://example.org/a" }\n',
                               'prompt "a" source: no check date')

    def test_a_check_date_that_is_not_a_date(self):
        self.assert_fails_with("modules/demo/prompts.toml",
                               '[[prompt]]\nid = "a"\nsource = { url = "https://example.org/a", checked = "soon" }\n',
                               "check date is not a date")

    def test_a_link_that_is_not_https(self):
        self.assert_fails_with("src/dashboard/packs/other.toml",
                               'review_by = "2027-01-01"\n[[body]]\nname = "B"\n'
                               'source = { url = "http://example.org/b", checked = "2026-11-16" }\n',
                               "link is not https: http://example.org/b")

    def test_a_bare_link_with_no_date(self):
        self.assert_fails_with("modules/demo/module.toml", 'help = "See https://example.org/help"\n',
                               "a link with no check date")

    def test_a_catalogue_link_with_no_date(self):
        self.assert_fails_with("modules/stock/catalogue.csv",
                               CATALOGUE + "oats,Oats,,See https://shop.example.org/oats for sizes.\n",
                               "oats notes: a link with no check date (https://shop.example.org/oats")

    def test_a_bad_review_date(self):
        self.assert_fails_with("src/dashboard/packs/testland.toml", PACK.replace("2027-02-16", "February"),
                               "review_by is not a date")


class OnlineTests(SourceTree):
    def test_without_online_nothing_is_fetched(self):
        code, text, sleeps = self.run_main()
        self.assertEqual((code, sleeps), (0, []))
        self.assertNotIn("Online check", text)

    def test_online_results_are_formatted(self):
        answers = {
            "https://pack.example.org/local": FetchResult(200, "https://pack.example.org/local", None, "HEAD"),
            "https://pack.example.org/number": FetchResult(200, "https://pack.example.org/new-number", None, "GET"),
            "https://prompts.example.org/fire": FetchResult(404, "https://prompts.example.org/fire", "HTTP 404", "GET"),
            "https://prompts.example.org/old": FetchResult(None, None, "timed out", "GET"),
        }
        asked = []

        def fake(url):
            asked.append(url)
            if url == "https://season.example.org/heat":
                raise ConnectionError("refused")
            return answers.get(url, FetchResult(200, url + "/", None, "HEAD"))

        code, text, sleeps = self.run_main("--online", fetcher=fake)
        self.assertEqual(code, 0)  # failed links never fail the check
        self.assertEqual(sorted(asked), sorted(set(asked)))  # each link once
        self.assertEqual(len(asked), 8)
        self.assertEqual(sleeps, [check_sources.DELAY] * 7)  # a pause between links, none before the first
        self.assertIn("  OK     200  https://pack.example.org/local  (HEAD)", text)
        self.assertIn("  MOVED  200  https://pack.example.org/number  (GET)  -> https://pack.example.org/new-number",
                      text)
        self.assertIn("  FAILED 404  https://prompts.example.org/fire  (GET)  HTTP 404", text)
        self.assertIn("  FAILED no answer  https://prompts.example.org/old  (GET)  timed out", text)
        self.assertIn("  FAILED no answer  https://season.example.org/heat  (HEAD)  ConnectionError: refused", text)
        self.assertIn("4 opened, 1 moved, 3 failed.", text)

    def test_online_with_a_malformed_entry_still_fails_only_for_the_entry(self):
        self.write("modules/demo/prompts.toml", '[[prompt]]\nid = "a"\nsource = { url = "https://example.org/a" }\n')
        code, text, _ = self.run_main("--online", fetcher=lambda url: FetchResult(200, url))
        self.assertEqual(code, 1)
        self.assertNotIn("example.org/a  (", text)  # a malformed entry is not fetched

    def test_nothing_is_written(self):
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.tmp.rglob("*") if p.is_file()}
        self.run_main("--online", fetcher=lambda url: FetchResult(200, url))
        self.run_main()
        after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.tmp.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_default_fetcher_tries_head_then_get_with_a_plain_user_agent(self):
        calls = []

        class Response:
            status = 200

            def geturl(self):
                return "https://example.org/moved"

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def fake_urlopen(request, timeout):
            calls.append((request.get_method(), request.get_header("User-agent"), timeout))
            if request.get_method() == "HEAD":
                raise urllib.error.HTTPError(request.full_url, 405, "Not allowed", {}, None)
            return Response()

        with mock.patch.object(check_sources.urllib.request, "urlopen", fake_urlopen):
            result = check_sources.fetch("https://example.org/page")
        self.assertEqual(result, FetchResult(200, "https://example.org/moved", None, "GET"))
        self.assertEqual([c[0] for c in calls], ["HEAD", "GET"])
        self.assertEqual({c[1] for c in calls}, {check_sources.USER_AGENT})
        self.assertNotIn("@", check_sources.USER_AGENT)
        self.assertLessEqual(calls[0][2], 15)


class CheckAllTests(unittest.TestCase):
    def test_check_all_runs_the_offline_check_only(self):
        commands = {name: command for name, command in check_all.CHECKS}
        command = commands["Official sources are well formed"]
        self.assertEqual(command[1:], ["tools/check_sources.py"])
        self.assertNotIn("--online", command)


if __name__ == "__main__":
    unittest.main()
