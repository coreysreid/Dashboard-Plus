"""Tests for Help with this page (decision 0203): every full page shows one quiet link to its help topic and section, each link leads to a topic and heading that exist, and a page with no topic falls back to the Help index."""
import re
from datetime import date
from pathlib import Path

import load_example
from flask import render_template, request
from support import TempDirTestCase
from dashboard.core import backups, db, helpers, records, settings, startup, stock_split
from dashboard.web.app import create_app
from dashboard.web.help_page import BY_SLUG, LIST_HELP, PAGE_HELP, SHEET_DEFAULT, SHEET_HELP, help_href, help_target

ROOT = Path(__file__).resolve().parents[1]
PORT = 5203
BASE = f"http://127.0.0.1:{PORT}"
LINK = re.compile(r'<p class="page-help"><a href="([^"]+)">Help with this page</a></p>')

# GET routes that are not a full page of their own, each with the reason. Every other GET route must have a sample
# address below, so a new page cannot be added without either showing the link or being named here.
NOT_A_PAGE = {
    "static": "the program's own scripts, not a page",
    "ping": "a reply for the launcher, not a page",
    "help_pages.help_index": "already help: the header's Help link is the way here",
    "help_pages.help_topic": "already help: each topic lists the other topics",
    "pages.more_rows": "a few more table rows added into the list page, not a page of its own",
    "sign_in_pages.leave": "signs out and forwards to Sign in, not a page",  # decision 0369
    "pages.suggest_names": "names suggested while typing, not a page",
    "tls_pages.how": "for a device that is not paired yet: it stands alone, with no way into Help",  # decision 0377
    "tls_pages.check": "for a device that is not paired yet, as above",
    "tls_pages.certificate": "a file, not a page",
    "encryption_pages.already_open": "only sends on to Home: the page there while records are locked stands alone",  # 0376
}
NOT_A_PAGE_PREFIXES = {"helper_api.": "the helper API answers programs, not people"}
# Full pages reached only straight after a pressed button (a bring-in, a bank file, a restore, a receipt line, an
# earlier receipt). Their link comes from the same PAGE_HELP table, checked for every route by
# test_every_route_has_a_topic_that_exists; rendering them needs that earlier action, so they are not opened here.
AFTER_AN_ACTION = {
    "erase.confirm": "opened from a deleted record once the household allows Erase for good (0335)",
    "bring_in.done": "shown after Bring in earlier entries adds its rows",
    "ledger_import.done": "shown after a bank file's rows are brought in",
    "restore.restored": "shown after Restore this backup",
    "receipt_line.choose": "opened from Review for a receipt line a helper sent",
    "review.earlier": "opened from Review for a receipt a helper sent earlier",
    "review.change_form": "opened from Review's Change the amount on one waiting suggestion (decisions 0333 and 0405)",
}


def skipped(endpoint: str) -> bool:
    return endpoint in NOT_A_PAGE or endpoint.startswith(tuple(NOT_A_PAGE_PREFIXES))


class HelpLinksTest(TempDirTestCase):
    """The made-up Smith household with every module switched on, set up, with a signed-in browser."""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "smith"
        load_example.load("smith", self.data, today=date(2026, 6, 1))
        report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(report.loaded)
        settings.put(self.conn, "setup.done", True)
        self.conn.execute("UPDATE core__modules SET enabled = 1")
        self.conn.commit()
        backups.daily(self.data, today=date(2026, 6, 1))
        self.app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def get(self, path: str):
        return self.client.get(path, base_url=BASE)

    def first(self, sql: str) -> int:
        row = self.conn.execute(sql).fetchone()
        self.assertIsNotNone(row, sql)
        return row[0]

    def found(self, path: str, pattern: str) -> str:
        match = re.search(pattern, self.get(path).get_data(as_text=True))
        self.assertIsNotNone(match, f"{pattern} on {path}")
        return match.group(1)

    def view(self) -> int:
        self.client.post("/views/new", data={"name": "Help check", "_csrf": self.app.config["CSRF_TOKEN"]},
                         base_url=BASE)
        return self.first("SELECT id FROM core__views ORDER BY id DESC")

    def split_op(self) -> str:
        """A use across batches already saved (decision 0370): two batches of a new item, 3 used from 2 and 2."""
        store = records.Records(self.conn, self.registry)
        item = store.create("stock__items", {"name": "Help check beans", "unit": "tins"})
        for use_by in ("2027-05-01", "2027-11-01"):
            store.create("stock__movements", {"item": item, "reason": "bought", "amount": 2, "expires": use_by,
                                              "happened_on": "2026-05-01"})
        values = {"item": item, "reason": "used", "amount": "3", "happened_on": "2026-05-20"}
        try:
            store.create("stock__movements", values)
        except records.NeedsSplit as split:
            return stock_split.save(store, "stock__movements", store.clean(store.info("stock__movements"), values,
                                    True), stock_split.fingerprint(split.parts), "helpcheck-0370-aaaa-bbbb")["operation"]
        raise AssertionError("a use of 3 from two batches of 2 should ask for a split")

    def samples(self) -> dict[str, tuple[str, int]]:
        """One real address for every full page, and the status it answers with."""
        pet = self.first("SELECT id FROM pets__pets ORDER BY id")
        car = self.first("SELECT id FROM vehicles__vehicles ORDER BY id")
        item = self.first("SELECT id FROM stock__items ORDER BY id")
        detail = self.first("SELECT id FROM people__important_info ORDER BY id")
        place = self.first("SELECT id FROM stock__places ORDER BY id")
        lot = self.first("SELECT id FROM stock__lots ORDER BY id")
        clinic = self.conn.execute(  # a clinic's own page needs a professional (decision 0330)
            "INSERT INTO people__people (created_at, updated_at, name, relationship) "
            "VALUES ('2026-06-01', '2026-06-01', 'Sample Clinic', 'professional')").lastrowid
        med = self.conn.execute(  # one medication detail and a plan for it, for the change page (decision 0349)
            "INSERT INTO people__important_info (created_at, updated_at, person, kind, detail) "
            "SELECT '2026-06-01', '2026-06-01', MIN(id), 'medication', 'Sample medicine' FROM people__people").lastrowid
        plan_row = self.conn.execute(
            "INSERT INTO medicine_plan__plans (created_at, updated_at, person, medication, times, starts) "
            "SELECT '2026-06-01', '2026-06-01', person, id, '8:00 am', '2026-06-01' FROM people__important_info "
            "WHERE id = ?", (med,)).lastrowid
        order = self.conn.execute(  # one order still on order, for Received's form (decision 0324)
            "INSERT INTO stock__orders (created_at, updated_at, item, amount, status) "
            "VALUES ('2026-06-01', '2026-06-01', ?, 2, 'ordered')", (item,)).lastrowid
        self.conn.commit()
        helper = helpers.issue(self.conn, self.app.config["DATA_DIR"], "Help check", "read", ["pets"])[0].id
        job = self.first("SELECT id FROM home_care__jobs ORDER BY id")
        account = self.first("SELECT id FROM money__accounts ORDER BY id")
        money_in = self.first("SELECT id FROM money__transactions WHERE direction = 'in' ORDER BY id")
        plan = self.first("SELECT id FROM money__budgets ORDER BY id")
        drill = self.first("SELECT scenario FROM readiness__drill_runs ORDER BY id")
        step = self.client.post(f"/drills/readiness/{drill}/start", data={"_csrf": self.app.config["CSRF_TOKEN"]},
                                base_url=BASE).headers["Location"]
        run = self.first("SELECT id FROM readiness__drill_runs ORDER BY id DESC")
        view = self.view()
        backup = self.found("/settings/backups", r'href="(/settings/backups/[^/"]+/[^/"]+)"')
        category = self.found("/ledger/money/categories", r'href="(/ledger/money/categories/[^"/]+)"')
        question = self.found("/questions/readiness", r'href="(/questions/readiness/[^"/?#]+)"')
        ok = 200
        return {
            "home": ("/", ok), "start": ("/start", 403), "attention_page": ("/attention", ok),
            "all_modules.page": ("/all-modules", ok),  # decision 0337
            "open_launch_page": ("/open", 302),  # forwards to the launch page (decision 0374)
            "close_page": ("/close", ok), "setup.setup_page": ("/setup", ok), "setup.settings_page": ("/settings/home", ok), "tile_pages.overview": ("/settings", ok),
            "analysis_pages.page": ("/analysis", ok),
            "analysis_pages.week_page": ("/analysis/days-of-the-week", ok),
            "analysis_pages.month_page": ("/analysis/months-of-the-year", ok),
            "analysis_pages.change_page": ("/analysis/when-it-changed", ok),
            "analysis_pages.trend_page": ("/analysis/up-or-down", ok),
            "analysis_pages.scatter_page": ("/analysis/scatter-plot", ok),
            "analysis_pages.smooth_page": ("/analysis/smoothed", ok),
            "noticed_pages.page": ("/analysis/noticed", ok),
            "outcome_month.page": ("/outcomes/month", ok),
            "recent_pages.recent_page": ("/recent", ok),  # decision 0338
            "bar_pages.bars_page": ("/bars/garden__jobs/done", ok),
            "bring_in.start": ("/bring-in/pet_feeding__servings", ok),
            "calendar_pages.calendar_page": (f"/calendar/pet_feeding__servings?subject={pet}", ok),
            "calendar_pages.todo_calendar": ("/to-do/calendar", ok),
            "chart_pages.dots_page": (f"/charts/pets__weigh_ins?subject={pet}", ok),
            "chart_pages.supply_page": ("/supplies/stock__items", ok),
            "chart_pages.running_low_by_day": ("/attention/running-low-by-day", ok),
            "compare_month_pages.compare_page": (f"/compare-months/vehicle_running__fuel/distance?subject={car}", ok),
            "compare_pages.compare_page": (f"/compare/pet_feeding__servings/weight?subject={pet}", ok),
            "country_pack_pages.country_pack": ("/country-pack", ok),
            "daily_pages.day_page": ("/daily/pet_feeding__servings", ok),
            "daily_pages.sheet_page": ("/daily/pet_feeding__servings/sheet", ok),
            "drills.all_drills": ("/drills", 302), "drills.drill_list": ("/drills/readiness", ok),
            "drills.drill_page": (f"/drills/readiness/{drill}", ok),
            "drills.run_page": (f"/drills/readiness/{drill}/runs/{run}", ok),
            "drills.step_page": (step, ok),
            "exit_sketch.page": ("/exit-sketch", ok), "exit_sketch.sheet": ("/exit-sketch/print", ok),
            "exit_sketch.text": ("/exit-sketch/text", ok),
            "ledger_pages.accounts_page": ("/ledger/money", ok),
            "ledger_pages.account_page": (f"/ledger/money/account/{account}", ok),
            "ledger_import.start": (f"/ledger/money/account/{account}/bring-in", ok),
            "ledger_pages.categories_page": ("/ledger/money/categories", ok),
            "ledger_pages.category_page": (category, ok),
            "ledger_money_back.status_page": (f"/ledger/money/money-back/{money_in}", ok),
            "ledger_pages.month_page": ("/ledger/money/month", ok),
            "ledger_plans.plan_page": ("/ledger/money/plan", ok),
            "ledger_plans.change_page": (f"/ledger/money/plan/{plan}/change", ok),
            "ledger_plans.irregular_page": ("/ledger/money/plan/irregular", ok),
            "ledger_year.year_page": ("/ledger/money/year", ok),
            "moves.review": ("/moves/bills_insurance__commitments", ok),
            "outcome_pages.page": ("/outcomes", ok),
            "outcome_pages.how_worked_out": ("/outcomes/stock__movements.thrown_away/2026-05", ok),
            "outcome_pages.print_view": ("/outcomes/print", ok),
            "questions.all_questions": ("/questions", 302), "questions.question_list": ("/questions/readiness", ok),
            "questions.question_page": (question, ok),
            "receipt.start": ("/receipt", ok), "review.review": ("/review", ok),
            "home_setup.page": ("/set-up-home", ok), "home_setup.place_page": (f"/set-up-home/places/{place}", ok),
            "restore.backup_list": ("/settings/backups", ok), "restore.preview": (backup, ok),
            "export_pages.export_page": ("/settings/export", ok),
            "usefulness_pages.usefulness_page": ("/settings/usefulness", ok),
            "detail_pages.page": ("/settings/detail", ok),  # decision 0379
            "text_size_pages.page": ("/settings/text-size", ok),  # decision 0391
            "integrity_pages.page": ("/settings/health", ok),  # decision 0382
            "whats_new_pages.page": ("/whats-new", ok),  # decision 0388
            "integrity_pages.preview": ("/settings/health/fix/indexes", ok),
            "who_uses_pages.who_uses": ("/settings/who-uses", ok),  # decision 0309
            "approval_pages.page": ("/settings/connections/approve/none", 409),  # decision 0368
            "sign_in_pages.page": ("/sign-in", ok), "sign_in_pages.forgotten": ("/sign-in/forgotten", ok),  # 0369
            "sign_in_pages.settings_page": ("/settings/sign-in", ok),
            "stock_pages.page": ("/stock", ok), "stock_pages.food_setting": ("/settings/food", ok),  # decisions 0412 and 0406
            "stock_pages.sort_food": ("/stock/sort-food", 302),  # one Food category here, so there is nothing to sort
            "samples.page": ("/settings/samples", ok), "samples.confirm": ("/settings/samples/remove", 302),  # none yet (0411)
            "tls_pages.page": ("/settings/devices", ok),  # decision 0377
            "sync_pages.page": ("/settings/sync", ok),  # decision 0381
            "owner_pages.lists_page": ("/settings/lists", ok), "owner_pages.groups_page": ("/settings/groups", ok),  # 0375
            "owner_pages.list_page": ("/settings/lists/stock__items", ok),
            "share_pages.shared_with_me": ("/shared-with-me", ok), "share_pages.shares_page": ("/settings/shares", ok),  # 0378
            "conversion_pages.page": ("/settings/conversions", ok),  # decision 0383
            "share_pages.share_page": ("/settings/shares/stock__items/group/household", 404),  # needs sign-in and a list of one's own
            "encryption_pages.page": ("/settings/encryption", ok),  # decision 0376
            "password_pages.page": ("/settings/password", ok),  # decision 0367
            "helper_settings.crossed": (f"/settings/connections/{helper}/crossed", ok),  # decision 0353
            "sensitive_pages.page": ("/settings/sensitive", ok),  # decision 0351
            "helper_settings.helpers_page": ("/settings/connections", ok),
            "helper_settings.old_address": ("/settings/helpers", 302),  # forwards (decision 0354)
            "imports.choose": ("/settings/import", ok), "sharing_pages.sharing_page": ("/settings/sharing", ok),
            "sheets.show_sheet": ("/sheet/people/emergency", ok),
            "shopping.shopping_list": ("/shopping", ok), "shopping.home": ("/shopping/home", ok),
            "shopping.print_list": ("/shopping/print", ok),
            "pages.grid": ("/t/stock__items", ok), "pages.estimate_total": ("/t/collections__items/total", ok),
            "pages.edit_record": (f"/t/pets__pets/{pet}", ok),
            "pages.count_batch": (f"/t/stock__lots/{lot}/count", ok),
            "pages.split_done": (f"/t/stock__movements/split/{self.split_op()}", ok),  # decision 0370
            "pages.open_action_form": (f"/t/home_care__jobs/{job}/do/done", ok),
            "pages.unit_change_form": (f"/t/stock__items/{item}/unit", ok),
            "pages.received_form": (f"/t/stock__orders/{order}/received", ok),
            "pages.replace_detail_form": (f"/t/people__important_info/{detail}/replace/detail", ok),
            "pages.new_record": ("/t/stock__movements/new", ok),
            "plan_change.change_page": (f"/plan/medicine_plan__plans/{plan_row}/change", ok),  # decision 0349
            "tidy.page": ("/tidy", ok), "clinic_pages.clinic_page": (f"/clinic/{clinic}", ok),
            "timeline_pages.timeline_page": (f"/timeline/pets__pets/{pet}", ok),
            "checklist.today_page": ("/to-do", ok), "checklist.week_page": ("/to-do/week", ok),
            "checklist.month_page": ("/to-do/month", ok), "checklist.undated_page": ("/to-do/no-date", ok),
            "checklist.year_page": ("/to-do/year", ok), "seasonal_pages.page": ("/to-do/seasonal", ok),
            "my_views_pages.views_page": ("/views", ok), "my_views_pages.view_page": (f"/views/{view}", ok),
            "my_views_pages.add_page": (f"/views/{view}/add", ok),
            "my_views_pages.edit_page": (f"/views/{view}/edit", ok),
            "my_views_pages.pin_page": ("/pin?tile=card:things-to-do", ok),
        }

    def get_routes(self) -> set[str]:
        return {rule.endpoint for rule in self.app.url_map.iter_rules() if "GET" in rule.methods}

    def anchors(self, slug: str) -> set[str]:
        return set(re.findall(r'<h2 id="([^"]+)"', self.get(f"/help/{slug}").get_data(as_text=True)))

    def assert_leads_somewhere(self, href: str, where: str):
        """A link is the index, or a topic that exists, and its section is a heading on that topic's page."""
        if href == "/help":
            return
        match = re.fullmatch(r"/help/([a-z-]+)(?:#([a-z0-9-]+))?", href)
        self.assertIsNotNone(match, f"{where}: {href}")
        slug, anchor = match.groups()
        self.assertIn(slug, BY_SLUG, where)
        if anchor:
            self.assertIn(anchor, self.anchors(slug), f"{where}: {href}")

    def test_every_full_page_shows_its_help_link(self):
        samples = self.samples()
        expected = {e for e in self.get_routes() if not skipped(e) and e not in AFTER_AN_ACTION}
        self.assertEqual(set(samples), expected, "Each new page needs a sample address here, or a reason in "
                                                 "NOT_A_PAGE or AFTER_AN_ACTION.")
        for endpoint, (path, status) in sorted(samples.items()):
            response = self.get(path)
            self.assertEqual(response.status_code, status, f"{endpoint}: {path}")
            if status == 302:  # with one module's questions or drills, the page for all goes straight to that module's; an old address forwards
                continue
            links = LINK.findall(response.get_data(as_text=True))
            self.assertEqual(len(links), 1, f"{endpoint}: {path}")
            with self.app.test_request_context(path, base_url=BASE):
                self.assertEqual(request.endpoint, endpoint, path)
                self.assertEqual(links[0], help_href(request.endpoint, request.view_args), path)
            self.assert_leads_somewhere(links[0], endpoint)

    def test_every_route_has_a_topic_that_exists(self):
        """Every page is named in PAGE_HELP or follows its list; every target named anywhere exists."""
        for endpoint in self.get_routes():
            if skipped(endpoint) or endpoint == "sheets.show_sheet":
                continue
            self.assertTrue(endpoint in PAGE_HELP or endpoint.startswith(("pages.", "daily_pages.")), endpoint)
        unused = set(PAGE_HELP) - self.get_routes()
        self.assertEqual(unused, set(), "PAGE_HELP names a page that no longer exists.")
        targets = [t for t in PAGE_HELP.values() if t] + list(LIST_HELP.values()) + list(SHEET_HELP.values())
        for target in set(targets + [SHEET_DEFAULT]):
            self.assert_leads_somewhere(f"/help/{target}", target)

    def test_every_list_and_sheet_points_to_a_topic(self):
        """Each shipped module's lists and sheets have their own topic, so none falls back to the index by
        accident; the table and module keys in LIST_HELP are real."""
        names = set()
        for folder in sorted((ROOT / "modules").iterdir()):
            if not (folder / "tables.toml").is_file():
                continue
            tables = re.findall(r"^\[tables\.([a-z_]+)\]", (folder / "tables.toml").read_text(encoding="utf-8"), re.M)
            names.add(folder.name)
            for table in tables:
                names.add(f"{folder.name}__{table}")
                self.assertIsNotNone(help_target("pages.grid", {"table": f"{folder.name}__{table}"}), table)
        self.assertEqual(set(LIST_HELP) - names, set(), "LIST_HELP names a list that does not exist.")
        self.assertEqual(help_target("sheets.show_sheet", {"module": "people", "name": "emergency"}),
                         "emergencies#the-emergency-sheet")
        self.assertEqual(help_target("sheets.show_sheet", {"module": "wine", "name": "cellar"}), SHEET_DEFAULT)

    def test_a_page_without_a_topic_falls_back_to_the_index(self):
        self.assertEqual(help_href("a_new_page"), "/help")
        self.assertEqual(help_href(None), "/help")
        self.assertEqual(help_href("pages.grid", {"table": "new_module__things"}), "/help")
        self.assertEqual(help_href("setup.settings_page"), "/help"); self.assertEqual(help_href("tile_pages.overview"), "/help")  # on purpose: Settings reaches everything
        # A real new route, added after the app is built and named nowhere, still renders with the index link.
        self.app.url_map.add(self.app.url_rule_class("/brand-new", endpoint="brand_new_page", methods=["GET"]))
        self.app.view_functions["brand_new_page"] = lambda: render_template("error.html", message="A new page.")
        response = self.get("/brand-new")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(LINK.findall(response.get_data(as_text=True)), ["/help"])

    def test_no_link_on_help_pages_and_none_on_paper(self):
        self.assertNotIn('class="page-help"', self.get("/help").get_data(as_text=True))
        self.assertNotIn('class="page-help"', self.get("/help/records").get_data(as_text=True))
        home = self.get("/").get_data(as_text=True)
        self.assertIn("@media print { .page-help { display: none; } }", home)
        self.assertIn(".page-help { position: absolute;", home)  # sits in the top padding, taking no space

    def test_a_missing_page_still_offers_the_index(self):
        response = self.get("/no-such-page")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(LINK.findall(response.get_data(as_text=True)), ["/help"])

