"""Tests for decision 0162: Readiness answers only through their questions, older doses and checked feeding weeks keep their meaning after an edit, and Review asks the odometer's gentle checks."""
import re

from dashboard.core import csv_bring_in, helpers, proposals, questions
from test_compare_food_weight_0151 import CHECKS, FEED, NOW, CompareTestCase, week_of, words
from test_module_medicine_doses import INFO, SECRET, TABLE as DOSES, DoseTestCase
from test_module_readiness import BASE as READY_BASE, ReadinessTestCase
from test_module_vehicle_running import LOWER, MIXED, READINGS, RunningTestCase
from dashboard.core import bars_compare as compare

ANSWERS = "readiness__answers"


class ReadinessAnswersOnlyThroughQuestions(ReadinessTestCase):
    def go(self, response) -> str:
        return response.headers["Location"].replace(READY_BASE, "")

    def test_the_generic_add_leads_to_the_questions_and_saves_nothing(self):
        client = self.client()
        self.assertEqual(self.go(client.get(f"/t/{ANSWERS}/new", base_url=READY_BASE)), "/questions/readiness")
        grid = self.page(f"/t/{ANSWERS}", client)
        self.assertIn("Go to the questions", grid)
        self.assertNotIn(f'href="/t/{ANSWERS}/new"', grid)
        before = self.coverage()["looked_at"]
        for prompt in ("fire-two-ways", "an-invented-question-key"):  # a real question and an unknown key
            sent = self.post(client, f"/t/{ANSWERS}/new", prompt=prompt, answer="yes", answered_on="21/11/26")
            self.assertEqual(sent.status_code, 303)
            self.assertEqual(self.go(sent), "/questions/readiness")
        self.assertEqual(self.answers(), [])
        self.assertEqual(self.coverage()["looked_at"], before)  # never "1 of 49" without the question's rules

    def test_a_duplicate_or_an_edit_on_the_generic_form_changes_nothing(self):
        client = self.client()
        answer = questions.save(self.store, self.prompt_set, "fire-two-ways", "yes", today=self.today)
        saved = dict(self.answers()[0])
        self.assertIsNotNone(saved["review_on"])
        again = self.post(client, f"/t/{ANSWERS}/new", prompt="fire-two-ways", answer="not_yet", answered_on="21/11/26")
        self.assertEqual(again.status_code, 303)
        edit = self.post(client, f"/t/{ANSWERS}/{answer}", prompt="an-invented-question-key", answer="not_yet",
                         answered_on="21/11/26", review_on="")
        self.assertEqual(edit.status_code, 303)
        self.assertEqual(self.go(edit), "/questions/readiness/fire-two-ways")
        self.assertEqual([dict(r) for r in self.answers()], [saved])  # one answer, unchanged, review date kept
        self.assertEqual(self.go(client.get(f"/t/{ANSWERS}/{answer}?mode=edit", base_url=READY_BASE)),
                         "/questions/readiness/fire-two-ways")
        reading = client.get(f"/t/{ANSWERS}/{answer}", base_url=READY_BASE)
        self.assertEqual(reading.status_code, 200)  # the record, its history and Delete stay readable

    def test_an_older_answer_with_an_unknown_key_stays_readable_and_can_be_deleted(self):
        client = self.client()
        old = self.store.create(ANSWERS, {"prompt": "an-invented-old-key", "answer": "yes", "answered_on": "2026-11-01"})
        self.assertEqual(client.get(f"/t/{ANSWERS}/{old}", base_url=READY_BASE).status_code, 200)
        self.assertEqual(self.go(client.get(f"/t/{ANSWERS}/{old}?mode=edit", base_url=READY_BASE)),
                         "/questions/readiness")
        self.post(client, f"/t/{ANSWERS}/{old}/delete")
        self.assertEqual(self.answers(), [])
        self.assertEqual(len(self.store.history(ANSWERS, old)), 2)  # added, then deleted: history kept

    def test_practice_runs_are_made_on_think_it_through(self):
        client = self.client()
        for table in ("readiness__drill_runs", "readiness__drill_steps"):
            self.assertEqual(self.go(client.get(f"/t/{table}/new", base_url=READY_BASE)), "/drills/readiness")
            sent = self.post(client, f"/t/{table}/new", scenario="an-invented-drill", scenario_version="1",
                             started_on="21/11/26", status="in_progress")
            self.assertEqual(sent.status_code, 303)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM readiness__drill_runs").fetchone()[0], 0)


class OlderDosesKeepTheirMedicine(DoseTestCase):
    def edit_detail(self, client, text, **extra):
        return self.post(client, f"/t/{INFO}/{self.med}", person=str(self.rosa), kind="medication", detail=text,
                         **extra)

    def test_a_correction_asks_first_and_then_shows_beside_every_dose(self):
        dose = self.dose()
        self.conn.execute(f"UPDATE {DOSES} SET created_at = '2026-11-20T00:00:00+00:00' WHERE id = ?", (dose,))
        self.conn.commit()
        client = self.client()
        held = self.edit_detail(client, "Invented corrected spelling")
        text = held.get_data(as_text=True)
        self.assertEqual(held.status_code, 200)
        self.assertIn("Doses already recorded show these words.", text)
        self.assertIn("This corrects the same medicine", text)
        self.assertEqual(self.records.get(INFO, self.med)["detail"], SECRET)  # nothing saved yet
        token = re.search(r'name="_confirm" value="(reworded-[^"]+)"', text).group(1)
        self.assertEqual(self.edit_detail(client, "Invented corrected spelling", _confirm=token).status_code, 302)
        self.assertEqual(self.records.get(INFO, self.med)["detail"], "Invented corrected spelling")
        self.assertEqual(self.records.get(DOSES, dose)["medication"], self.med)  # the dose shows the correction
        shown = self.post(client, f"/t/{DOSES}/{dose}/show").get_data(as_text=True)
        self.assertIn("Medicine was corrected on", shown)
        self.assertIn("The earlier words are kept in its own history.", shown)

    def test_a_switch_to_another_medicine_is_a_new_detail_and_older_doses_keep_theirs(self):
        dose = self.dose()
        client = self.client()
        held = self.edit_detail(client, "Invented different tablets")
        self.assertIn("add it as a new medication detail", held.get_data(as_text=True))
        self.assertEqual(self.records.get(INFO, self.med)["detail"], SECRET)  # Go back: nothing changed
        new = self.records.create(INFO, {"person": self.rosa, "kind": "medication", "detail": "Invented different tablets"})
        later = self.dose(med=new, at="2026-11-21T08:00:00")
        self.assertEqual(self.records.get(DOSES, dose)["medication"], self.med)
        self.assertEqual(self.records.get(INFO, self.med)["detail"], SECRET)  # the older dose keeps its medicine
        self.assertEqual(self.records.get(DOSES, later)["medication"], new)

    def test_a_detail_no_dose_points_at_changes_without_asking(self):
        client = self.client()
        self.assertEqual(self.edit_detail(client, "Invented new wording").status_code, 302)
        self.assertEqual(self.records.get(INFO, self.med)["detail"], "Invented new wording")


class CheckedWeeksNeedCheckingAgain(CompareTestCase):
    def test_an_edit_or_delete_inside_a_checked_week_puts_it_back_to_needs_checking(self):
        self.feed_week(2)
        self.feed_week(3)
        self.check(2)
        self.check(3)
        self.assertEqual((self.week(2).status, self.week(3).status), (compare.COMPLETE, compare.COMPLETE))
        entry = self.week(2).entries[0]["id"]
        self.records.update(FEED, entry, {"amount": 90})
        self.assertEqual(self.week(2).status, compare.CHANGED)
        self.assertEqual(self.week(3).status, compare.COMPLETE)  # another week is untouched
        self.records.delete(FEED, self.week(3).entries[0]["id"])
        self.assertEqual(self.week(3).status, compare.CHANGED)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {CHECKS} WHERE deleted_at IS NULL").fetchone()[0], 2)
        client = self.client(NOW)
        page = words(self.page(f"/compare/{FEED}/weight?subject={self.rex}", client))
        self.assertIn("Needs checking again: an entry was added, changed or deleted after it was checked on", page)
        self.assertIn("No: changed since it was checked", page)
        self.assertIn("Check again", page)
        client.post(f"/compare/{FEED}/weight/check", base_url="http://127.0.0.1:5141",
                    data={"_csrf": client.csrf, "subject": self.rex, "week": week_of(2).isoformat()})
        self.assertEqual(self.week(2).status, compare.COMPLETE)  # one press checks it again

    def test_an_entry_moved_out_of_a_checked_week_changes_it(self):
        self.feed_week(2)
        self.check(2)
        entry = self.week(2).entries[0]["id"]
        self.records.update(FEED, entry, {"given_at": f"{week_of(4).isoformat()}T07:30:00"})
        self.assertEqual(self.week(2).status, compare.CHANGED)

    def test_a_backdated_import_into_a_checked_week_needs_checking_again(self):
        self.feed_week(2)
        self.check(2)
        row = csv_bring_in.Row(1, {"pet": self.rex, "given_at": f"{week_of(2).isoformat()}T18:00:00", "kind": "treat",
                                   "food": "Invented biscuit", "amount": 2, "unit": "piece"})
        csv_bring_in.add(self.records, self.info, [row], "invented_old_log.csv", "op-0162")
        self.assertEqual(self.week(2).status, compare.CHANGED)

    def test_an_accepted_suggestion_dated_in_a_checked_week_needs_checking_again(self):
        self.feed_week(2)
        self.check(2)
        helper, _ = self.helper()
        self.suggest(helper, {"given_at": f"{week_of(2).isoformat()}T20:00:00"})
        pending = self.conn.execute("SELECT id FROM core__proposals WHERE status = 'pending'").fetchone()[0]
        proposals.accept(self.conn, self.registry, pending)
        self.assertEqual(self.week(2).status, compare.CHANGED)


class ReviewAsksTheOdometerChecks(RunningTestCase):
    def suggest(self, distance, unit="km", key="r1"):
        helper, _ = helpers.issue(self.conn, self.data, "Car helper", "suggest", ["vehicles", "vehicle_running"])
        proposals.submit(self.conn, self.registry, helper, {"request_key": key, "why": "Read from the logbook",
                         "entries": [{"table": READINGS, "values": {"vehicle": self.car, "read_at": "2026-11-21T09:00",
                                                                    "distance": distance, "unit": unit}}]})
        return self.conn.execute("SELECT id FROM core__proposals WHERE status = 'pending' ORDER BY id DESC").fetchone()[0]

    def test_a_lower_suggested_reading_waits_until_save_as_entered(self):
        self.reading(48500)
        pending = self.suggest(4850)
        client = self.client()
        page = self.page("/review", client)
        self.assertIn(LOWER, page)
        self.assertIn("Save as entered", page)
        refused = self.post(client, f"/review/{pending}/accept")
        self.assertIn("done=check", refused.headers["Location"])
        self.assertIn("Read the check on the suggestion below", self.page("/review?done=check", client))
        self.assertEqual(self.count(READINGS), 1)
        batch = self.conn.execute("SELECT batch_id FROM core__proposals WHERE id = ?", (pending,)).fetchone()[0]
        self.post(client, f"/review/batch/{batch}/accept-all")
        self.post(client, "/review/ticked/accept", ids=str(pending))
        self.assertEqual(self.count(READINGS), 1)  # accepting together never skips the check
        self.assertIn("accept it on its own with Save as entered",
                      self.conn.execute("SELECT reason FROM core__proposals WHERE id = ?", (pending,)).fetchone()[0])
        token = re.search(r'name="_confirm" value="([^"]+)"', self.page("/review", client)).group(1)
        self.assertEqual(self.post(client, f"/review/{pending}/accept", _confirm=token).status_code, 302)
        self.assertEqual(self.count(READINGS), 2)  # a rollover or correction: both readings kept

    def test_a_mixed_unit_suggestion_is_asked_and_an_ordinary_one_is_not(self):
        self.reading(48500)
        mixed = self.suggest(30100, unit="mi")
        page = self.page("/review")
        self.assertIn(MIXED, page)
        self.assertNotIn(LOWER, page)
        self.assertIn("done=check", self.post(self.client(), f"/review/{mixed}/accept").headers["Location"])
        self.post(self.client(), f"/review/{mixed}/reject")
        fine = self.suggest(48600, key="r2")
        self.assertNotIn("Save as entered", self.page("/review"))
        self.assertIn("done=added", self.post(self.client(), f"/review/{fine}/accept").headers["Location"])
        self.assertEqual(self.count(READINGS), 2)

    def test_the_persons_own_form_still_asks_the_same_check(self):
        self.reading(48500)
        client = self.client()
        held = self.post(client, f"/t/{READINGS}/new", vehicle=self.car, read_at="2026-11-21T08:00", distance="4850",
                         unit="km")
        self.assertIn(LOWER, held.get_data(as_text=True))
        self.assertEqual(self.count(READINGS), 1)

    def test_a_choice_made_before_the_earlier_reading_changed_is_asked_again(self):
        first = self.reading(48500)
        pending = self.suggest(4850)
        client = self.client()
        token = re.search(r'name="_confirm" value="([^"]+)"', self.page("/review", client)).group(1)
        self.records.update(READINGS, first, {"distance": 48600})  # changed after Review was opened
        self.assertIn("done=check", self.post(client, f"/review/{pending}/accept", _confirm=token).headers["Location"])
        self.assertEqual(self.count(READINGS), 1)
        fresh = re.search(r'name="_confirm" value="([^"]+)"', self.page("/review", client)).group(1)
        self.assertNotEqual(token, fresh)
        self.post(client, f"/review/{pending}/accept", _confirm=fresh)
        self.assertEqual(self.count(READINGS), 2)
        accepted = self.conn.execute(f"SELECT id FROM {READINGS} WHERE distance = 4850").fetchone()[0]
        self.post(client, f"/t/{READINGS}/{accepted}/delete")  # taking it out leaves the earlier reading as it was
        self.assertEqual(self.conn.execute(f"SELECT distance FROM {READINGS} WHERE deleted_at IS NULL").fetchone()[0],
                         48600)

    def test_a_same_minute_suggestion_is_compared_as_the_form_would(self):
        self.reading(48500, at="2026-11-21T09:00:00")
        pending = self.suggest(4850)  # sent as 2026-11-21T09:00, without seconds
        self.assertIn(LOWER, self.page("/review"))
        self.post(self.client(), f"/review/{pending}/accept")
        self.assertEqual(self.count(READINGS), 1)
