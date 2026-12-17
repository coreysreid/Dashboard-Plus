"""Tests for questions looked at, kept each day (decision 0237): opening Home or the questions list keeps the day's last count, one row a module a day; the list draws the last 90 days kept with a table, newest first; What your records did gives the month's first and last count, or says none were kept; nothing without questions; and no verdict words."""
from datetime import date, timedelta

import test_outcome_cover_0230 as cover  # first: it sets up the path; imported whole so its tests run once
from dashboard.core import outcomes, questions

BASE, TODAY = cover.BASE, cover.TODAY


class LookedAtKeptTests(cover.CoverTests):
    def open_on(self, day: date, path="/"):
        self.client.application.config["TODAY"] = lambda: day
        self.assertEqual(self.client.get(path, base_url=BASE).status_code, 200)

    def answer(self, prompt_id, day):
        prompt_set = questions.prompt_sets(self.store.registry)["readiness"]
        questions.save(self.store, prompt_set, prompt_id, "not_relevant", today=day)

    def kept(self):
        return outcomes.looked_at_kept(self.conn, "readiness", date(2026, 1, 1), date(2026, 12, 31))

    def test_home_and_the_list_keep_the_days_last_count(self):
        self.start(("people", "readiness"))
        self.open_on(TODAY)
        [first] = self.kept()
        self.assertEqual((first.day, first.looked_at), (TODAY, 0))
        self.assertGreater(first.fit, 0)
        self.answer("fire-two-ways", TODAY)
        self.open_on(TODAY, "/questions/readiness")  # the list keeps the count too, replacing today's
        self.assertEqual([(k.day, k.looked_at, k.fit) for k in self.kept()], [(TODAY, 1, first.fit)])
        self.open_on(TODAY + timedelta(days=1))
        self.assertEqual(len(self.kept()), 2)

    def test_the_list_draws_the_kept_days_newest_first(self):
        self.start(("people", "readiness"))
        _, text = self.text("/questions/readiness")  # opening it keeps today's count
        self.assertIn("Questions looked at, kept each day The last 90 days: 1 day kept", text)
        self.answer("fire-two-ways", date(2026, 12, 12))
        self.open_on(date(2026, 12, 12))
        self.client.application.config["TODAY"] = lambda: date(2026, 12, 12)
        page, text = self.text("/questions/readiness")
        fit = self.kept()[-1].fit
        self.assertIn(f"2 days kept, from 0 of {fit} on 11/12/26 to 1 of {fit} on 12/12/26.", text)
        self.assertLess(page.index('id="looked-readiness-2026-12-12"'), page.index('id="looked-readiness-2026-12-11"'))
        self.assertIn('href="#looked-readiness-2026-12-11"', page)
        self.assertIn("not how ready your household is", text)

    def test_a_month_gives_its_first_and_last_count(self):
        self.start(("people", "readiness"))
        self.open_on(date(2026, 12, 2))
        self.answer("fire-two-ways", date(2026, 12, 5))
        self.answer("fire-upper-floor", date(2026, 12, 5))
        self.open_on(TODAY)
        fit = self.kept()[-1].fit
        _, text = self.text("/outcomes/month?month=2026-12")
        self.assertIn(f"Questions looked at on the days kept Readiness: 2 of the {fit} questions that fit were looked at "
                      f"on 11/12/26, the last day kept in December 2026, and 0 of {fit} on 02/12/26, the first.", text)
        part = text.lower()[text.index("Questions looked at on the days kept"):text.index("Entries this month")]
        for word in ("safe", "prepared", "good", "bad", "should", "better", "worse"):
            self.assertNotIn(f" {word} ", part)
        _, text = self.text("/outcomes/month?month=2026-11")
        self.assertIn("Readiness: no counts were kept in November 2026.", text)

    def test_without_questions_nothing_is_kept_or_shown(self):
        self.start(("people",))
        self.open_on(TODAY)
        self.assertEqual(self.kept(), [])
        _, text = self.text("/outcomes/month?month=2026-12")
        self.assertNotIn("Questions looked at", text)
