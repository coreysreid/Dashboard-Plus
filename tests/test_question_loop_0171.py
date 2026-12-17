"""Tests for Do you know why? (decision 0171): Food and weight notices a change only in complete weeks above the minimum, asks once, remembers each answer with Undo, shows it on the timeline, keeps helpers out and works in the three example households."""
import re
from datetime import date, timedelta
from pathlib import Path

from support import EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase
from dashboard.core import bars_question as question, helpers, modules, proposals, sync_sharing
from dashboard.core.checklist import week_start
from test_compare_food_weight_0151 import BASE, FEED, NOW, CompareTestCase, week_of, words
import test_compare_food_weight_0151 as base
import browser_check
import load_example

NOTES = "pet_feeding__compare_notes"
ANSWER = f"/compare/{FEED}/weight/answer"


class QuestionTestCase(CompareTestCase):
    def changed(self, weeks=14, readings=7, before=300, after=250, first=21.0, step=-0.2, checked=True):
        """Weeks 1..weeks fed (`before` grams a day in the older half, `after` in the newer) and checked, and weigh-ins
        spread over them from `first` kg, `step` kg apart."""
        for n in range(1, weeks + 1):
            self.feed_week(n, before if n > weeks // 2 else after)
            if checked:
                self.check(n)
        start, last = week_of(weeks), week_of(1) + timedelta(days=6)
        gap = (last - start).days / (readings - 1)
        for i in range(readings):
            self.weigh(start + timedelta(days=round(gap * i)), round(first + i * step, 2))

    def notice(self):
        return question.notice(self.conn, self.registry, self.info, self.rex, week_start(self.conn), self.today)

    def card(self, client=None) -> str:
        page = self.page(f"/t/pets__pets/{self.rex}", client or self.client(NOW))
        return self.section(page)

    def answer(self, client, answer, note="", found=None, back=None, **more):
        found = found or self.notice()
        return client.post(ANSWER, base_url=BASE, data={
            "_csrf": client.csrf, "subject": self.rex, "from": found.start.isoformat(), "to": found.end.isoformat(),
            "answer": answer, "note": note, "back": back or f"/t/pets__pets/{self.rex}", **more})

    def notes(self, deleted=False):
        return self.conn.execute(f"SELECT * FROM {NOTES} WHERE deleted_at IS {'NOT ' if deleted else ''}NULL "
                                 f"ORDER BY id").fetchall()


# ----- 1. Notice: nothing is said without enough complete records ---------------------------------------------
class NoticeTests(QuestionTestCase):
    def test_insufficient_data_says_nothing(self):
        self.assertIsNone(self.notice())  # no records at all
        self.changed(weeks=10)  # below the 12 complete weeks of decision 0151
        self.assertIsNone(self.notice())
        card = words(self.card())
        self.assertIn("Not enough complete weeks", card)
        self.assertNotIn("Do you know why", card)
        self.assertNotIn("Noticed in the records", card)

    def test_nothing_is_asked_when_nothing_changed_clearly(self):
        self.changed(before=300, after=290, step=0.05)  # food 3% lower, weight 1.4% higher: small wobbles
        self.assertTrue(self.build().gate.met)
        self.assertIsNone(self.notice())
        self.assertNotIn("Do you know why", words(self.card()))

    def test_a_change_is_noticed_with_its_records_and_limits(self):
        self.changed(before=250, after=300)  # food up a fifth while weight goes down 1.2 kg
        found = self.notice()
        self.assertEqual((found.food_way, found.weight_way, found.weeks, found.half), ("up", "down", 14, 7))
        self.assertEqual((found.food_before, found.food_after), (1750, 2100))
        card = words(self.card())
        self.assertIn("Noticed in the records for Rex: in 14 complete weeks from 10/08/26 to 15/11/26, food put out "
                      "went up, from an average of 1,750 g a week in the first 7 complete weeks to 2,100 g a week "
                      "in the last 7. Rex's recorded weight went down, from 21 kg on 10/08/26 to 19.8 kg on "
                      "15/11/26.", card)
        self.assertIn("Based on 14 complete weeks and 7 weigh-ins; weeks not checked as complete are left out. This "
                      "does not say why: food put out is not food eaten", card)
        self.assertIn("Do you know why the records changed?", card)
        self.assertNotRegex(card, r"(?i)because|caused|correlat")

    def test_only_complete_weeks_count(self):
        self.changed(checked=False)  # every week written down, nobody checked them
        self.assertIsNone(self.notice())
        for n in range(1, 15):
            self.check(n)
        self.assertIsNotNone(self.notice())
        self.feed(at=f"{(week_of(3) + timedelta(days=2)).isoformat()}T19:00:00", amount=20)  # changed since checked
        found = self.notice()
        self.assertEqual(found.weeks, 13, "a week changed after its check is left out until checked again")

    def test_mixed_weight_units_do_not_count(self):
        self.changed()
        self.assertIsNotNone(self.notice())
        self.weigh(week_of(1) + timedelta(days=6), 43.0, unit="lb")  # the latest is now in lb: only it counts
        self.assertIsNone(self.notice(), "one weigh-in in lb is not enough, and kg is never converted")
        self.assertIn("Only weigh-ins in lb", words(self.card()))

    def test_food_in_another_unit_is_never_added(self):
        for n in range(1, 15):  # a pouch a day in the newer weeks; grams only in the older ones
            self.feed_week(n, 300 if n > 7 else 1, unit="g" if n > 7 else "pouch")
            self.check(n)
        for i in range(7):
            self.weigh(week_of(14) + timedelta(days=15 * i), 21.0)
        self.assertIsNone(self.notice(), "seven weeks of pouches are not compared with grams")


# ----- 2 and 3. Ask and remember ------------------------------------------------------------------------------
class AnswerTests(QuestionTestCase):
    def setUp(self):
        super().setUp()
        self.changed(before=250, after=300)

    def test_yes_needs_a_short_note_and_is_remembered(self):
        client = self.client(NOW)
        reply = self.answer(client, "yes")
        self.assertIn("asked=need_note", reply.headers["Location"])
        self.assertEqual(self.notes(), [])
        self.assertIn("For Yes, write a few words", words(self.page(reply.headers["Location"], client)))
        self.assertIn("asked=too_long", self.answer(client, "yes", "x" * 201).headers["Location"])
        reply = self.answer(client, "yes", "  Started a  new   food in August ")
        self.assertEqual(reply.status_code, 303)
        [row] = self.notes()
        self.assertEqual((row["answer"], row["note"], row["from_week"], row["to_week"], row["answered_on"]),
                         ("yes", "Started a new food in August", "2026-08-10", "2026-11-15", "2026-11-20"))
        self.assertTrue(row["noticed"].startswith("Noticed in the records for Rex"))
        self.assertIsNone(self.notice(), "the same weeks are not asked about again")
        card = words(self.page(reply.headers["Location"], client))
        self.assertIn("Saved your answer: Yes.", card)
        self.assertIn("Yes: Started a new food in August · answered 20/11/26 about the weeks from 10/08/26 to "
                      "15/11/26", card)
        self.assertNotIn("Do you know why the records changed?", card)
        self.assertIn(f"/compare/{FEED}/weight", self.page(f"/compare/{FEED}/weight?subject={self.rex}", client))
        self.assertIn("Started a new food in August", words(self.page(f"/compare/{FEED}/weight?subject={self.rex}",
                                                                      client)))

    def test_no_and_not_sure_are_remembered_and_undo_brings_the_question_back(self):
        client = self.client(NOW)
        for answer, said in (("no", "No"), ("not_sure", "Not sure")):
            reply = self.answer(client, answer)
            [row] = self.notes()
            self.assertEqual((row["answer"], row["note"]), (answer, None))
            page = self.page(reply.headers["Location"], client)
            self.assertIn(f"Saved your answer: {said}.", words(page))
            self.assertIsNone(self.notice())
            undo = client.post(f"/compare/{FEED}/weight/undo", base_url=BASE, data={
                "_csrf": client.csrf, "subject": self.rex, "note": row["id"], "what": "delete",
                "back": f"/t/pets__pets/{self.rex}"})
            self.assertEqual(self.notes(), [])
            self.assertIn("Undone.", words(self.page(undo.headers["Location"], client)))
            self.assertIsNotNone(self.notice(), "after Undo the question is asked again")

    def test_that_does_not_look_right_goes_to_the_weeks(self):
        client = self.client(NOW)
        found = self.notice()
        reply = self.answer(client, "looks_wrong")
        location = reply.headers["Location"]
        self.assertTrue(location.startswith(f"/compare/{FEED}/weight?subject={self.rex}"))
        self.assertTrue(location.endswith(f"#compare-{FEED}-weight-{self.rex}-weeks"))
        page = self.page(location, client)
        self.assertIn(f'id="compare-{FEED}-weight-{self.rex}-weeks"', page)
        self.assertIn("Check the weeks below: take back a week that was not complete", words(page))
        self.assertIsNone(self.notice(), "the same weeks are not asked about again")
        # An earlier week found and checked, with its weigh-in: the run is new, so it may be asked about.
        self.feed_week(15, 250)
        self.check(15)
        self.weigh(week_of(15) + timedelta(days=1), 21.1)
        again = self.notice()
        self.assertIsNotNone(again)
        self.assertNotEqual((again.start, again.end), (found.start, found.end))

    def test_an_answered_run_is_not_asked_again_as_weeks_are_added(self):
        client = self.client(NOW)
        self.answer(client, "not_sure")
        self.today = date(2026, 12, 4)
        later = NOW + timedelta(days=14)
        for n in (-1, 0):
            self.feed_week(n, 300)
        self.check(-1)  # the week just after the answered run
        self.weigh(week_of(-1) + timedelta(days=2), 19.5)
        self.assertIsNone(self.notice(), "one more week is not a new run to ask about")
        self.assertNotIn("Do you know why the records changed?", words(self.card(self.client(later))))

    def test_delete_with_undo_and_change(self):
        client = self.client(NOW)
        self.answer(client, "yes", "Moved house")
        [row] = self.notes()
        card = self.card(client)
        self.assertIn(f"/t/{NOTES}/{row['id']}?mode=edit", card)  # Change opens the note's own form
        reply = client.post(f"/compare/{FEED}/weight/forget", base_url=BASE, data={
            "_csrf": client.csrf, "subject": self.rex, "note": row["id"], "back": f"/t/pets__pets/{self.rex}"})
        self.assertEqual(self.notes(), [])
        self.assertEqual(len(self.notes(deleted=True)), 1)
        page = words(self.page(reply.headers["Location"], client))
        self.assertIn("Deleted your answer.", page)
        self.assertIn("Do you know why the records changed?", page, "with no answer, the question is back")
        client.post(f"/compare/{FEED}/weight/undo", base_url=BASE, data={
            "_csrf": client.csrf, "subject": self.rex, "note": row["id"], "what": "restore",
            "back": f"/t/pets__pets/{self.rex}"})
        self.assertEqual(len(self.notes()), 1)
        self.assertIsNone(self.notice())
        # Change: the note's own form saves a new answer, kept in history.
        edited = client.post(f"/t/{NOTES}/{row['id']}", base_url=BASE, data={
            "_csrf": client.csrf, "pet": self.rex, "answered_on": "20/11/26", "answer": "not_sure", "note": "",
            "from_week": "10/08/26", "to_week": "15/11/26", "noticed": row["noticed"]})
        self.assertEqual(edited.status_code, 302, edited.get_data(as_text=True)[:400])
        self.assertEqual(self.notes()[0]["answer"], "not_sure")

    def test_a_stale_question_or_a_bad_press_saves_nothing(self):
        client = self.client(NOW)
        found = self.notice()
        stale = self.answer(client, "no", found=question.Notice(**{**found.__dict__, "start": week_of(20)}))
        self.assertIn("asked=stale", stale.headers["Location"])
        self.assertEqual(client.post(ANSWER, base_url=BASE, data={"subject": self.rex, "answer": "no"}).status_code,
                         400)  # no session token
        self.assertEqual(self.answer(client, "maybe").status_code, 400)
        self.assertEqual(self.answer(client, "no", back="https://example.com/").status_code, 400)
        self.assertEqual(self.notes(), [])

    def test_the_note_box_has_the_calm_line_and_helpers_never_answer(self):
        card = self.card()
        box = card[card.index('data-question-form'):card.index("</form>", card.index('data-question-form'))]
        self.assertIn("Do not keep passwords, ID numbers or copies of ID", box)
        self.assertIn("-nosecrets", box[box.index('name="note"') - 300:box.index('name="note"') + 200])
        helper, _ = self.helper()
        with self.assertRaises(proposals.ProposalError) as refused:
            proposals.submit(self.conn, self.registry, helper, {"request_key": "q1", "why": "I think so", "entries": [
                {"table": NOTES, "values": {"pet": self.rex, "answered_on": "2026-11-20", "answer": "yes",
                                            "note": "A helper's guess", "from_week": "2026-08-10",
                                            "to_week": "2026-11-15"}}]})
        # a health list is never a helper's at all (decision 0301): refused like a list that does not exist
        self.assertEqual(refused.exception.code, "not_found")
        self.assertNotIn(NOTES, helpers.allowed_registry(self.registry, helper))
        self.assertEqual(self.notes(), [])
        self.assertIsNotNone(self.notice())

    def test_answers_stay_on_this_computer_until_the_household_chooses(self):
        self.assertTrue(self.registry[NOTES].table.health)
        self.assertEqual(sync_sharing.list_default(self.registry[NOTES]), "ask")
        self.assertIn(NOTES, sync_sharing.unanswered(self.conn, self.registry))


# ----- Timeline -----------------------------------------------------------------------------------------------
class TimelineTests(QuestionTestCase):
    def test_an_answer_is_on_the_pets_timeline(self):
        self.changed(before=250, after=300)
        client = self.client(NOW)
        self.answer(client, "yes", "Started a new food in August")
        page = self.page(f"/t/pets__pets/{self.rex}", client)
        timeline = words(page[page.index('data-card="timeline"'):])
        self.assertIn("Food and weight note", timeline)
        self.assertIn("Do you know why? Yes · Started a new food in August", timeline)


# ----- The checker ------------------------------------------------------------------------------------------
class AskCheckTests(TempDirTestCase):
    TABLES, GOOD = base.PrivacyTests.TABLES, base.PrivacyTests.GOOD
    NOTES_TABLE = '''
[tables.answers]
title = "Answers"
suggestions = false
columns.pet = { type = "link", to = "pets", required = true, on_delete = "cascade" }
columns.on = { type = "date", required = true }
columns.answer = { type = "choice", required = true, choices = ["yes", "no", "not_sure", "looks_wrong"] }
columns.note = { type = "text" }
columns.from = { type = "date", required = true }
columns.to = { type = "date", required = true }
columns.noticed = { type = "text" }
'''
    ASK = ('ask = { table = "answers", per = "pet", from = "from", to = "to", answer = "answer", note = "note", '
           'noticed = "noticed", on = "on" }\n')

    def load(self, tables: str):
        return modules.load_module(self.make_module(tables=tables, labels=None))

    def problems(self, tables: str) -> str:
        with self.assertRaises(modules.ModuleError) as caught:
            self.load(tables)
        return str(caught.exception)

    def good(self, tables=None, ask=None):
        return (tables or self.TABLES) + (self.NOTES_TABLE if tables is None else "") + self.GOOD.replace(
            'confirm = {', (ask or self.ASK) + 'confirm = {')

    def test_the_ask_declaration_is_checked(self):
        self.assertEqual(self.load(self.good()).tables["log"].compare["ask"]["table"], "answers")
        helped = self.TABLES + self.NOTES_TABLE.replace('title = "Answers"\nsuggestions = false', 'title = "Answers"')
        self.assertIn("only a person answers", self.problems(self.good(tables=helped)))
        fewer = self.TABLES + self.NOTES_TABLE.replace(', "looks_wrong"]', "]")
        self.assertIn("with exactly the choices yes, no, not_sure, looks_wrong", self.problems(self.good(tables=fewer)))
        self.assertIn("'ask' must name this module's list of answers",
                      self.problems(self.good(ask='ask = { table = "answers" }\n')))


# ----- The three example households ------------------------------------------------------------------------------
class ExampleTests(QuestionTestCase):
    def household(self, name: str):
        from dashboard.core import db, records, startup
        data = self.tmp / name
        load_example.load(name, data, ROOT / "modules", today=date(2026, 11, 20))
        report = startup.prepare(data, ROOT / "modules")
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        return conn, records.build_registry(report.loaded)

    def test_the_smiths_are_asked_about_whiskers_and_the_others_are_not(self):
        conn, registry = self.household("smith")
        found = {}
        for pet_id, name in conn.execute("SELECT id, name FROM pets__pets WHERE deleted_at IS NULL"):
            found[name] = question.notice(conn, registry, registry[FEED], pet_id, week_start(conn), date(2026, 11, 20))
        self.assertIsNone(found["Rex"], "Rex has too few records")
        whiskers = found["Whiskers"]
        self.assertEqual((whiskers.food_way, whiskers.weight_way, whiskers.unit), ("down", "down", "g"))
        self.assertEqual(question.answers(conn, registry, registry[FEED], 1), [])
        for name in (h for h in EXAMPLE_HOUSEHOLDS if h != "smith"):  # no checked weeks: never asked
            conn, registry = self.household(name)
            for (pet_id,) in conn.execute("SELECT id FROM pets__pets WHERE deleted_at IS NULL"):
                self.assertIsNone(question.notice(conn, registry, registry[FEED], pet_id, week_start(conn),
                                                  date(2026, 11, 20)), name)


# ----- The browser check at 320px --------------------------------------------------------------------------
class BrowserCheckTests(QuestionTestCase):
    def test_the_browser_check_answers_the_question_at_320px(self):
        source = Path(browser_check.__file__).read_text(encoding="utf-8")
        self.assertIn('compare=AU["compare"]', source)
        driver = (ROOT / "tools" / "browser_check.js").read_text(encoding="utf-8")
        part = driver[driver.index("async function checkCompare"):driver.index("async function checkDoses")]
        for needed in ("data-question-save", "data-question-undo", "Do you know why", "width: 320"):
            self.assertIn(needed, part)
        self.assertTrue(re.search(r"looks_wrong", part))
