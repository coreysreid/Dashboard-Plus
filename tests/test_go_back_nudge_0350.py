"""Tests for decision 0350: an optional Go back by nudge on Needs attention, a count only, off until chosen, with Dismiss and Undo, remembered per visit until its date is edited."""
import re
from datetime import date, timedelta

from test_module_person_visits import BASE, PEOPLE, REASON, TABLE, VisitsCase
from dashboard.core import helpers, settings, watch


class NudgeCase(VisitsCase):
    def when(self, days):
        return (date.today() + timedelta(days=days)).isoformat()

    def choose(self, value="3"):
        settings.put(self.conn, "household.go_back_days", value)

    def line(self, client=None):
        text = self.page("/attention", client)
        found = re.search(r'<div class="notice" role="status" data-go-back>.*?</div>\s*</div>', text, re.S)
        return found.group(0) if found else ""

    def dismiss_each(self, client, *visits):
        """One press for each visit: a Dismiss puts away that visit only (decision 0385)."""
        for visit in visits:
            reply = self.press(client, "/attention/go-back/dismiss", visit=str(visit))
        return reply

    def press(self, client, path, **form):
        return client.post(path, base_url=BASE, data={"_csrf": client.csrf, **form}, follow_redirects=True)


class CountTests(NudgeCase):
    def test_it_is_off_until_chosen_and_nothing_is_worked_out(self):
        self.visit(follow_up=self.when(1))
        self.assertEqual(settings.household_choice(self.conn, "go_back_days"), "off")
        self.assertNotIn("data-go-back", self.page("/attention"))

    def test_the_count_covers_soon_and_passed_and_leaves_out_far_and_blank(self):
        for gap in (0, 2, 3, 9, -4):
            self.visit(follow_up=self.when(gap))
        self.visit(follow_up=None)
        self.visit(follow_up=self.when(1), day="2026-11-01")
        self.store.delete(TABLE, self.visit(follow_up=self.when(1)))
        self.choose("3")
        counts = watch.go_back_soon(self.conn, self.registry, date.today(), 3)
        self.assertEqual((counts.soon, counts.passed), (4, 1))
        self.assertIn("4 visits to go back to soon, and 1 visit&#39;s Go back by day has passed", self.line())
        self.choose("2")
        self.assertIn("3 visits to go back to soon", self.line())

    def test_one_visit_says_visit_and_zero_shows_nothing(self):
        self.choose()
        self.assertEqual(self.line(), "")
        first = self.visit(follow_up=self.when(2))
        self.assertIn("1 visit to go back to soon", self.line())
        self.store.update(TABLE, first, {"follow_up": self.when(30)})
        self.assertEqual(self.line(), "")

    def test_the_line_names_no_one_and_links_to_the_closed_visits_list(self):
        self.choose()
        self.visit(follow_up=self.when(2), seen_by=self.clinic)
        text = self.line()
        self.assertIn(f'href="/t/{TABLE}"', text)
        for words in (REASON, "Rosa", "Garcia", "Example clinician", self.when(2), "Counsellor"):
            self.assertNotIn(words, text)
        self.assertNotIn(REASON, self.page(f"/t/{TABLE}"))  # the list is still closed until Show


class DismissTests(NudgeCase):
    def test_dismiss_is_remembered_undo_brings_it_back_and_an_edited_date_returns_it(self):
        self.choose()
        client = self.client()
        keep, other = self.visit(follow_up=self.when(1)), self.visit(follow_up=self.when(-2))
        self.assertIn("data-go-back-dismiss", self.line(client))
        done = self.dismiss_each(client, keep, other).get_data(as_text=True)
        self.assertIn("Dismissed", done)
        self.assertEqual(self.line(client).count("to go back to soon"), 0)
        self.press(client, "/attention/go-back/undo", ids=f"{keep},{other}")
        self.assertIn("1 visit to go back to soon, and 1 visit&#39;s Go back by day has passed", self.line(client))
        self.dismiss_each(client, keep, other)
        self.store.update(TABLE, keep, {"follow_up": self.when(2)})
        self.assertIn("1 visit to go back to soon", self.line(client))
        self.assertNotIn("has passed", self.line(client))

    def test_dismissing_a_deleted_visit_is_harmless(self):
        self.choose()
        client = self.client()
        gone = self.visit(follow_up=self.when(1))
        self.dismiss_each(client, gone)
        self.store.delete(TABLE, gone)
        self.press(client, "/attention/go-back/undo", ids=f"{gone},999")
        self.assertEqual(self.page("/attention", client).count("data-go-back-dismiss"), 0)
        self.assertEqual(self.press(client, "/attention/go-back/dismiss").status_code, 200)


    def test_dismissing_one_visit_leaves_the_others_on_the_page(self):
        """Decision 0385: one visit at a time, each with its own Dismiss and Undo."""
        self.choose()
        client = self.client()
        later, first = self.visit(follow_up=self.when(2)), self.visit(follow_up=self.when(-1))
        page = self.page("/attention", client)
        self.assertEqual(page.count("data-go-back-dismiss"), 2)
        self.assertLess(page.index(f'name="visit" value="{first}"'), page.index(f'name="visit" value="{later}"'))
        done = self.dismiss_each(client, first).get_data(as_text=True)
        self.assertIn("Dismissed for this visit only", done)
        self.assertNotIn("has passed", self.line(client))
        self.assertIn("1 visit to go back to soon", self.line(client))
        self.press(client, "/attention/go-back/undo", ids=str(first))
        self.assertIn("has passed", self.line(client))
        self.press(client, "/attention/go-back/dismiss")  # a page left open from before: no visit named, nothing changes
        self.assertEqual(self.page("/attention", client).count("data-go-back-dismiss"), 2)
        self.assertNotIn(REASON, self.page(f"/t/{TABLE}/{first}", client))  # its own page is closed until Show


class SafetyTests(NudgeCase):
    def test_nothing_else_changes(self):
        self.choose()
        self.visit(follow_up=self.when(1))
        for path in ("/", f"/t/{TABLE}"):
            self.assertNotIn("to go back to soon", self.page(path))
        with self.app.test_request_context("/", base_url=BASE):
            self.assertNotIn("to go back to soon", str(self.app.config["HOME_CONTEXT"]()["cards"]))
        for text in (self.export_text(), self.page("/help/records")):
            self.assertNotIn(self.when(1), text)
            self.assertNotIn("to go back to soon", text)

    def test_a_connection_reading_needs_attention_is_told_nothing_about_it(self):
        self.choose()
        self.visit(follow_up=self.when(1))
        _, key = helpers.issue(self.conn, self.data, "Care helper", "read", ["people", "person_visits"])
        reply = self.client().get("/api/v1/attention", base_url=BASE, headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(reply.status_code, 200)
        self.assertNotRegex(reply.get_data(as_text=True), r"(?i)go back|visit")

    def test_settings_offers_it_only_with_visits_on_and_saves_only_known_choices(self):
        client = self.client()
        self.assertIn("Remind me before Go back by", self.page("/settings/home", client))
        post = lambda value: client.post("/settings", base_url=BASE, data={  # noqa: E731
            "_csrf": client.csrf, "modules": ["people", "person_visits"], "week_starts": "monday", "go_back_days": value})
        post("7")
        self.assertEqual(settings.household_choice(self.conn, "go_back_days"), "7")
        self.assertIn("Choose off, or 2, 3 or 7 days.", post("5").get_data(as_text=True))
        self.assertEqual(settings.household_choice(self.conn, "go_back_days"), "7")
        settings.set_module_enabled(self.conn, "person_visits", False)
        self.assertNotIn("Remind me before Go back by", self.page("/settings/home", self.client()))
        self.assertNotIn("data-go-back", self.page("/attention", self.client()))

    def test_help_and_the_list_say_a_count_can_show_if_you_choose(self):
        self.assertIn("can show a count on Needs attention if you choose", self.page("/help/records"))
