"""Tests for Set aside (decision 0326): what to put aside each week, fortnight or month for a cost that comes once a year, on its own page and the Money plan page after Show only, and "under budget" with its one line about what is entered."""
import io
import re
import shutil
import zipfile
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard import __version__
from dashboard.core import (db, export, helpers, modules, records, records_ledger_plans as plans, set_aside, settings,
                            startup)
from dashboard.web.app import create_app

PORT = 5326
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 11, 28)
BILLS, ACCOUNTS, MONEY, PLANS = ("bills_insurance__commitments", "money__accounts", "money__transactions",
                                 "money__budgets")
ACCURATE = "A live budget is only as accurate as what is entered."
SHAMING = ("overspen", "over budget", "blown", "failed", "you should", "behind")


def eaches(found: dict) -> dict:
    return {row["period"]: (row["left"], row["each"]) for row in found["rows"]}


class ArithmeticTests(TempDirTestCase):
    def test_a_year_ahead_in_each_period_rounded_up(self):
        found = set_aside.work_out(120000, date(2027, 11, 28), TODAY)
        self.assertEqual(eaches(found), {"week": (52, 2308), "fortnight": (26, 4616), "month": (12, 10000)})
        for row in found["rows"]:
            self.assertGreaterEqual(row["each"] * row["left"], 120000)
            self.assertIsNone(row["by_now"])

    def test_it_counts_down_to_the_date(self):
        due = date(2027, 2, 28)
        self.assertEqual(eaches(set_aside.work_out(30000, due, TODAY))["month"], (3, 10000))
        self.assertEqual(eaches(set_aside.work_out(30000, due, date(2027, 1, 5)))["month"], (1, 30000))
        soon = set_aside.work_out(30000, date(2026, 12, 8), TODAY)  # ten days
        self.assertEqual(eaches(soon), {"week": (1, 30000), "fortnight": (0, 30000), "month": (0, 30000)})

    def test_due_today_or_past_has_no_figures(self):
        self.assertEqual(set_aside.work_out(100, TODAY, TODAY)["state"], "today")
        past = set_aside.work_out(100, date(2026, 11, 27), TODAY)
        self.assertEqual((past["state"], past["rows"]), ("past", []))

    def test_never_negative_on_any_day(self):
        due = date(2027, 3, 1)
        for ordinal in range(date(2025, 12, 1).toordinal(), date(2027, 3, 5).toordinal()):
            for start in (None, date(2026, 6, 30), date(2027, 6, 1)):
                for row in set_aside.work_out(9999, due, date.fromordinal(ordinal), start)["rows"]:
                    self.assertGreater(row["each"], 0)
                    self.assertGreaterEqual(row["left"], 0)
                    self.assertTrue(row["by_now"] is None or 0 <= row["by_now"] <= 9999)

    def test_a_chosen_start_keeps_the_amount_steady_and_adds_up(self):
        due, start = date(2027, 5, 28), date(2026, 5, 28)
        may = set_aside.work_out(120000, due, start, start)
        now = set_aside.work_out(120000, due, TODAY, start)
        self.assertEqual(eaches(may), eaches(now))
        self.assertEqual([r["by_now"] for r in now["rows"] if r["period"] == "month"], [70000])  # May to November
        early = set_aside.work_out(120000, due, date(2026, 5, 1), start)
        self.assertEqual({r["by_now"] for r in early["rows"]}, {0})

    def test_an_old_start_moves_on_with_the_next_year(self):
        found = set_aside.work_out(120000, date(2027, 5, 28), TODAY, date(2024, 1, 1))
        self.assertEqual(found["begin"], date(2026, 5, 28))
        late = set_aside.work_out(120000, date(2027, 5, 28), TODAY, date(2027, 6, 1))
        self.assertEqual((late["begin"], late["chosen"]), (TODAY, False))

    def test_month_ends(self):
        self.assertEqual(eaches(set_aside.work_out(200, date(2027, 2, 28), date(2027, 1, 31)))["month"], (1, 200))


class SetAsideCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in ("people", "bills_insurance", "money"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        for name in ("people", "bills_insurance", "money"):
            settings.set_module_enabled(self.conn, name, True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.csrf = self.app.config["CSRF_TOKEN"]

    def bill(self, **more):
        return self.store.create(BILLS, dict({"name": "Home insurance", "kind": "policy", "category": "home",
                                              "amount": "1200.00", "frequency": "yearly",
                                              "next_due": "2027-11-28"}, **more))

    def get(self, path):
        reply = self.client.get(path, base_url=BASE)
        self.assertEqual(reply.status_code, 200, path)
        return reply.get_data(as_text=True)

    def post(self, path, **data):
        reply = self.client.post(path, base_url=BASE, data={"_csrf": self.csrf, **data})
        self.assertEqual(reply.status_code, 200, path)
        self.assertEqual(reply.headers["Cache-Control"], "no-store")
        return reply.get_data(as_text=True)

    def card(self, page):
        return page.split("<div data-set-aside>", 1)[1].split("</section>", 1)[0]


class CostPageTests(SetAsideCase):
    def test_amounts_only_after_a_pressed_show(self):
        bill = self.bill()
        page = self.get(f"/t/{BILLS}/{bill}")
        self.assertIn("Show set aside", self.card(page))
        for secret in ("1,200.00", "1200.00", "100.00", "23.08", "46.16"):
            self.assertNotIn(secret, page)
        self.assertEqual(self.client.get(f"/t/{BILLS}/{bill}/set-aside", base_url=BASE).status_code, 405)
        self.assertEqual(self.client.post(f"/t/{BILLS}/{bill}/set-aside", base_url=BASE).status_code, 400)
        shown = self.card(self.post(f"/t/{BILLS}/{bill}/set-aside"))
        for words in ("To have 1,200.00 AUD by 28/11/27", "23.08 AUD", "46.16 AUD", "100.00 AUD", "52 weeks",
                      "26 fortnights", "12 months", "Hide amounts", "It does not move money"):
            self.assertIn(words, shown)
        self.assertNotIn("Adds up by now", shown)

    def test_a_start_day_says_what_it_adds_up_to_by_now(self):
        bill = self.bill(next_due="2027-05-28", set_aside_from="2026-05-28")
        shown = self.card(self.post(f"/t/{BILLS}/{bill}/set-aside"))
        self.assertIn('<td data-label="Adds up by now to">700.00 AUD</td>', shown)
        self.assertIn("Counted from 28/05/26.", shown)

    def test_due_today_past_or_not_filled_in_is_said_plainly(self):
        for values, words in (({"next_due": "2026-11-28"}, "It is due today, so there is no time left to spread it."),
                              ({"next_due": "2026-11-01"}, "Its date, 01/11/26, has passed. Type the next date"),
                              ({"next_due": None}, "Fill in Check or pay by to see how much"),
                              ({"amount": None}, "Fill in Amount last quoted or billed to see how much")):
            card = self.card(self.get(f"/t/{BILLS}/{self.bill(**values)}"))
            self.assertIn(words, card)
            self.assertNotIn("Show set aside", card)
        bill = self.bill(next_due="2026-12-02")
        self.assertIn("1,200.00 AUD, all at once", self.card(self.post(f"/t/{BILLS}/{bill}/set-aside")))

    def test_only_a_cost_that_comes_once_a_year(self):
        for often in ("monthly", None):
            bill = self.bill(frequency=often)
            self.assertNotIn("data-set-aside", self.get(f"/t/{BILLS}/{bill}"))
        account = self.store.create(ACCOUNTS, {"name": "Everyday", "kind": "everyday", "starting_on": "2026-01-01"})
        self.assertEqual(self.client.post(f"/t/{ACCOUNTS}/{account}/set-aside", base_url=BASE,
                                          data={"_csrf": self.csrf}).status_code, 404)

    def test_a_blank_start_is_never_nagged_about(self):
        page = self.get(f"/t/{BILLS}/{self.bill()}")
        self.assertNotIn("Putting money aside from (optional),", page)
        self.assertNotIn("Putting money aside from (optional)</", page)

    def test_figures_never_reach_a_helper_the_export_or_home(self):
        self.bill()
        self.post(f"/t/{BILLS}/1/set-aside")
        _, key = helpers.issue(self.conn, self.data, "Test helper", "read", ["bills_insurance", "money"])
        reply = self.client.get(f"/api/v1/tables/{BILLS}/records", base_url=BASE, headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(reply.status_code, 200)
        saved = reply.get_data(as_text=True)
        self.assertIn("Home insurance", saved)
        raw = export.build(self.conn, self.registry, __version__, "2026-11-28T09:00:00+00:00")
        with zipfile.ZipFile(io.BytesIO(raw)) as found:
            exported = "\n".join(found.read(n).decode("utf-8-sig") for n in found.namelist() if "commitments" in n
                                 or "bills" in n.lower())
        self.assertIn("Home insurance", exported)
        for text in (saved, exported, self.get("/"), self.get(f"/t/{BILLS}")):
            for secret in ("1200", "1,200.00", "100.00", "23.08"):
                self.assertNotIn(secret, text)
        columns = [r[1] for r in self.conn.execute(f"PRAGMA table_info({BILLS})")]
        self.assertEqual([c for c in columns if "aside" in c], ["set_aside_from"])  # a day, never an amount


class PlanPageTests(SetAsideCase):
    def setUp(self):
        super().setUp()
        self.account = self.store.create(ACCOUNTS, {"name": "Everyday", "kind": "everyday", "starting_balance": "10",
                                                    "starting_on": "2026-01-01"})

    def plan(self, scope="group:groceries", amount="400.00", starts="2026-11-01", ends=None, carry="no"):
        return self.store.create(PLANS, {"scope": scope, "amount": amount, "starts_on": starts, "ends_on": ends,
                                         "carry": carry})

    def spend(self, amount, category="groceries_produce"):
        self.store.create(MONEY, {"account": self.account, "happened_on": "2026-11-05", "direction": "out",
                                  "amount": amount, "category": category})

    def main(self, page):
        return re.sub(r"\s+", " ", page.split("<main", 1)[1].split("</main>", 1)[0])

    def test_yearly_costs_beside_the_plans_after_show_only(self):
        self.bill()
        self.bill(name="Old policy", next_due="2026-11-01")
        self.bill(name="Power", frequency="quarterly")
        self.plan()
        page = self.main(self.get("/ledger/money/plan"))
        self.assertIn("Set aside for once-a-year costs", page)
        self.assertIn("Its date, 01/11/26, has passed.", page)
        self.assertNotIn("Power", page)
        for secret in ("23.08", "46.16", "100.00", "1,200.00"):
            self.assertNotIn(secret, page)
        shown = self.main(self.post("/ledger/money/plan", month="2026-11"))
        self.assertIn('<td data-label="Each month">100.00 AUD</td>', shown)
        self.assertIn('<td data-label="Each week">23.08 AUD</td>', shown)
        self.assertEqual(shown.count("data-show-amounts"), 0)

    def test_costs_show_without_any_plan_and_only_this_month_in_the_usual_currency(self):
        self.bill()
        page = self.main(self.get("/ledger/money/plan"))
        self.assertEqual(page.count("data-show-amounts"), 1)
        self.assertNotIn(ACCURATE, page)  # nothing is compared yet
        self.assertIn("100.00 AUD", self.main(self.post("/ledger/money/plan", month="2026-11")))
        self.assertNotIn("data-yearly-costs", self.get("/ledger/money/plan?month=2026-10"))
        self.store.create(ACCOUNTS, {"name": "Pounds", "kind": "everyday", "currency": "GBP",
                                     "starting_on": "2026-01-01"})
        self.assertNotIn("data-yearly-costs", self.get("/ledger/money/plan?currency=GBP"))

    def test_bills_off_leaves_no_trace(self):
        self.bill()
        settings.set_module_enabled(self.conn, "bills_insurance", False)
        self.assertNotIn("once-a-year costs", self.get("/ledger/money/plan"))

    def test_under_budget_with_its_one_line_and_no_shaming(self):
        self.plan()
        self.plan("group:dining", "50.00")
        self.plan("pets_food", "30.00")
        self.spend("210.00")
        self.spend("80.00", "dining_cafe")
        hidden = self.main(self.get("/ledger/money/plan"))
        self.assertNotIn("under budget", hidden.lower())
        self.assertEqual(hidden.count(ACCURATE), 1)
        shown = self.main(self.post("/ledger/money/plan", month="2026-11", over="group:groceries"))
        self.assertIn("Under budget: 190.00 AUD left in this plan", shown)
        self.assertIn("30.00 AUD more recorded than planned", shown)
        self.assertIn("<strong>30.00 AUD left in this plan</strong>", shown)  # nothing recorded: no verdict yet
        self.assertEqual(shown.count(ACCURATE), 1)
        for words in SHAMING:
            self.assertNotIn(words, shown.lower())

    def test_exactly_on_the_plan_is_not_called_under(self):
        self.assertEqual(plans.left_words({"available": 100, "out": 100, "left": 0}, "AUD"),
                         "0.00 AUD left in this plan")

    def test_a_plan_gathering_for_a_month_says_how_much_so_far_and_carry_is_unchanged(self):
        self.plan("insurance_finance_home_insurance", "100.00", "2026-06-01", "2027-05-01", "yes")
        self.plan(carry="yes")  # no last month: carrying, not gathering for a cost
        self.assertNotIn("Set aside so far", self.get("/ledger/money/plan"))
        shown = self.main(self.post("/ledger/money/plan", month="2026-11"))
        self.assertEqual(shown.count("Set aside so far in this plan: 600.00 AUD."), 1)
        self.assertEqual(shown.count("Set aside so far"), 1)
        self.assertIn("Planned 100.00 AUD + 500.00 AUD unused from October = 600.00 AUD available", shown)

    def test_the_yearly_helper_says_what_starting_today_takes(self):
        form = {"scope": "insurance_finance_home_insurance", "amount": "600.00", "months": "12"}
        text = self.post("/ledger/money/plan/irregular", due="2027-05", **form)
        self.assertIn("to have it all by the first of May 2027: 27.28 AUD a week, 54.55 AUD a fortnight or "
                      "120.00 AUD a month.", text)
        self.assertIn("that is 50.00 AUD a month.", text)  # the share over 12 months stays as it was
        self.assertIn("November 2026 has already started", self.post("/ledger/money/plan/irregular", due="2026-11", **form))
        self.assertIn("Less than a week is left before December 2026 starts",
                      self.post("/ledger/money/plan/irregular", due="2026-12", **form))


class LoadingTests(TempDirTestCase):
    def problems(self, before, after):
        folder = self.tmp / "broken" / "bills_insurance"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(ROOT / "modules" / "bills_insurance", folder)
        text = (folder / "tables.toml").read_text(encoding="utf-8")
        self.assertIn(before, text)
        (folder / "tables.toml").write_text(text.replace(before, after), encoding="utf-8")
        with self.assertRaises(modules.ModuleError) as caught:
            modules.load_module(folder)
        return " ".join(caught.exception.problems)

    def test_a_declaration_that_could_leak_or_misread_does_not_load(self):
        for before, after, words in (
                ('\namount = "amount"\n', '\namount = "name"\n', "'amount' must name a money column"),
                ('\ndue = "next_due"\n', '\ndue = "kind"\n', "'due' must name a date column"),
                ('\nyearly = "yearly"\n', '\nyearly = "annual"\n', "'how_often' must name a choice column"),
                ('\nfrom = "set_aside_from"\n', '\n', "name every part")):
            self.assertIn(words, self.problems(before, after))
