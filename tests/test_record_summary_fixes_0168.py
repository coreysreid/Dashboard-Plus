"""Tests for record summaries with many linked dates: own date kept, "and 6 more", private markers closed (decision 0168)."""
from datetime import timedelta

from support import EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase, freeze_today
from test_bar_charts import BASE, PORT, SYDNEY_NOON, TODAY, BarsTestCase
from test_record_read_first import plain, section
from dashboard.core import db, records, settings, startup
from dashboard.web import record_page
from dashboard.web.app import create_app
import load_example

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"
MARKER = "ZQX-MARKER-0168"  # invented words that must never reach a closed page


def day(n: int) -> str:
    return (TODAY + timedelta(days=n)).isoformat()


class DenseLinkedDatesTests(BarsTestCase):
    """A pet with its own vaccinations date and many earlier linked treatments (Lane B's nine/ten-link case)."""
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.store.update("pets__pets", self.rex, {"vaccinations_due": day(60)})

    def treatments(self, count: int, first: int = -3):
        for n in range(count):  # all earlier than the pet's own date; the first is overdue
            self.store.create("pets__treatments", {"pet": self.rex, "name": f"Treatment {n + 1:02d}", "kind": "flea",
                                                   "next_due": day(first + n)})

    def parts(self) -> dict:
        return record_page.summary(self.store, self.registry["pets__pets"], self.store.get("pets__pets", self.rex),
                                   TODAY, [])

    def test_the_own_date_stays_watched_with_nine_ten_and_more_linked_dates(self):
        for total in (9, 10, 14):
            with self.subTest(total=total):
                self.conn.execute("DELETE FROM pets__treatments")
                self.treatments(total)
                parts = self.parts()
                self.assertEqual([c["column"] for c in parts["watched"]], ["vaccinations_due"])
                self.assertTrue(parts["watched"][0]["text"].startswith("Due "), parts["watched"][0]["text"])
                self.assertNotIn("vaccinations_due", [c["column"] for c in parts["facts"]])
                self.assertEqual(len(parts["coming"]), record_page.COMING)
                self.assertEqual(parts["more"], total - record_page.COMING)

    def test_the_most_urgent_linked_date_is_always_listed_first(self):
        self.treatments(10, first=2)
        self.store.create("pets__treatments", {"pet": self.rex, "name": "Overdue chew", "kind": "flea",
                                               "next_due": day(-4)})
        coming = self.parts()["coming"]
        self.assertEqual(coming[0]["name"], "Overdue chew")
        self.assertIn("overdue", coming[0]["detail"])

    def test_the_page_keeps_the_order_and_says_how_many_more(self):
        self.treatments(10)
        summary = plain(section(self.page(f"/t/pets__pets/{self.rex}"), "sec-summary"))
        order = [summary.index(words) for words in (
            "Vaccinations due by Due", "Coming up Treatment 01", "Treatment 03", "and 7 more", "About Rex")]
        self.assertEqual(order, sorted(order), summary)
        self.assertNotIn("Treatment 04", summary)

    def test_with_three_or_fewer_linked_dates_there_is_no_more_line(self):
        self.treatments(3)
        self.assertEqual(self.parts()["more"], 0)
        self.assertNotIn("data-coming-more", self.page(f"/t/pets__pets/{self.rex}"))

    def test_the_phone_layout_tightens_the_summary_and_keeps_the_grid(self):
        base = (TEMPLATES / "_style.css").read_text(encoding="utf-8")
        phone = base[base.index("decision 0168"):]
        phone = phone[:phone.index("\n    }\n")]
        self.assertIn("#sec-summary h3 { font-size: 1rem;", phone)
        self.assertIn(".record-tools { margin: .5rem 0; }", phone)
        self.assertIn("@media (max-width: 30rem)", phone)


class PrivateMarkersStayBehindShowTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses", "vehicles")

    def test_markers_in_linked_private_details_never_reach_a_summary_even_when_dates_are_dense(self):
        person = self.store.create("people__people", {"name": "Example Person", "lives_here": 1})
        self.store.update("pets__pets", self.rex, {"owner": person, "vaccinations_due": day(40)})
        for n in range(10):
            self.store.create("pets__treatments", {"pet": self.rex, "name": f"Chew {n}", "kind": "flea",
                                                   "next_due": day(n)})
        info = self.store.create("people__important_info", {"person": person, "kind": "allergy",
                                                             "detail": MARKER + " allergy"})
        car = self.store.create("vehicles__vehicles", {"name": "Example car", "registration": MARKER + "-PLATE",
                                                       "registration_due": day(20)})
        for path in (f"/t/people__people/{person}", f"/t/pets__pets/{self.rex}", f"/t/vehicles__vehicles/{car}",
                     f"/t/people__important_info/{info}"):
            for query in ("", "?show=1"):
                with self.subTest(page=path + query):
                    page = self.page(path + query)
                    self.assertNotIn(MARKER, page)
        vehicle = self.page(f"/t/vehicles__vehicles/{car}")
        self.assertIn(f'formaction="/t/vehicles__vehicles/{car}/reveal" name="column" value="registration"', vehicle)


class ExampleHouseholdsTests(TempDirTestCase):
    """The three example households: every pet, vehicle and person keeps its own date watched, lists at most
    COMING linked dates, soonest first, and reads in the order of decision 0157."""

    def household(self, name: str):
        freeze_today(self, TODAY)
        data = self.tmp / name
        load_example.load(name, data, ROOT / "modules", today=TODAY)
        report = startup.prepare(data, ROOT / "modules")
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        registry = records.build_registry(report.loaded)
        settings.put(conn, "setup.done", True)
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config.update(PORT=PORT, NOW=lambda: SYDNEY_NOON, TODAY=lambda: TODAY)
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return records.Records(conn, registry), registry, client

    def test_each_example_summary_keeps_its_own_date_and_the_soonest_linked_ones(self):
        for name in EXAMPLE_HOUSEHOLDS:
            store, registry, client = self.household(name)
            for table in ("pets__pets", "vehicles__vehicles", "people__people"):
                if table not in registry:
                    continue
                info = registry[table]
                rule = info.table.watch.get("expiring")
                for row in store.conn.execute(f"SELECT id FROM {table} WHERE deleted_at IS NULL"):
                    record = store.get(table, row["id"])
                    with self.subTest(household=name, table=table, record=row["id"]):
                        parts = record_page.summary(store, info, record, TODAY, [])
                        self.assertLessEqual(len(parts["coming"]), record_page.COMING)
                        self.assertGreaterEqual(parts["more"], 0)
                        if rule and record.get(rule["date"]):
                            self.assertIn(rule["date"], [c["column"] for c in parts["watched"]])
                        reply = client.get(f"/t/{table}/{row['id']}", base_url=BASE)
                        self.assertEqual(reply.status_code, 200)
                        summary = plain(section(reply.get_data(as_text=True), "sec-summary"))
                        marks = [summary.find(w) for w in [c["label"] for c in parts["watched"]] + ["Coming up"]
                                 if w in summary]
                        if "About " in summary:
                            marks.append(summary.index("About "))
                        self.assertEqual(marks, sorted(marks), summary)

    def test_the_garcia_treatment_due_today_is_the_first_linked_line(self):
        store, registry, client = self.household("garcia")
        luna = store.conn.execute("SELECT id FROM pets__pets WHERE name = 'Luna'").fetchone()["id"]
        summary = plain(section(client.get(f"/t/pets__pets/{luna}", base_url=BASE).get_data(as_text=True),
                                "sec-summary"))
        self.assertIn("Coming up Kidney support tablets : due today", summary)
        self.assertLess(summary.index("Vaccinations due by Overdue"), summary.index("Coming up"))


if __name__ == "__main__":
    import unittest
    unittest.main()
