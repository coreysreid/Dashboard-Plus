"""Tests for decision 0389: Settings as a tidy overview of tiles. Every address the old long page led to is still reached from it, the tiles sit under plain headings, a light shows only when something needs attention, a plain GET search filters them, and a person's detail level, owner role and the paired-device rule decide which tiles they see."""
from pathlib import Path
import re
from unittest import mock

from test_users_sign_in_0369 import BASE, GOOD, OTHER, SignInTestCase
from dashboard.core import helpers, integrity, settings
from dashboard.web import settings_tiles_page as tiles

OLD_PAGE_ADDRESSES = (
    "/settings/who-uses", "/settings/password", "/settings/sign-in", "/settings/devices", "/settings/sync", "/settings/lists",
    "/settings/shares", "/settings/groups", "/settings/encryption", "/settings/connections", "/settings/sensitive",
    "/settings/export", "/settings/usefulness", "/settings/import", "/settings/sharing", "/settings/backups",
    "/settings/health", "/settings/conversions", "/settings/detail", "/help", "/country-pack")
HEADINGS = ("The household", "Privacy and sharing", "Devices and sync", "Data", "Look and feel", "Modules and lists",
            "Updates and about")


class TileTestCase(SignInTestCase):
    def level(self, name, **switches):
        settings.put(self.conn, "detail.household", {"level": name, "switches": switches})

    def overview(self, query="", client=None):
        answer = (client or self.client).get("/settings" + query, base_url=BASE)
        self.assertEqual(answer.status_code, 200)
        return answer.get_data(as_text=True)

    def titles(self, page):
        return re.findall(r'data-tile="([a-z_]+)"', page)


class OverviewTests(TileTestCase):
    def test_every_address_the_old_page_led_to_is_reached_from_the_overview(self):
        settings.put(self.conn, "household.country", "Australia")
        self.on()  # shows What I share, which needs somebody signed in
        self.enter(self.rosa, GOOD)
        page = self.overview()
        for address in OLD_PAGE_ADDRESSES:
            self.assertIn(f'href="{address}"', page, address)
        self.assertIn('href="/settings/home#week-starts"', page)  # the form that used to be the whole page
        self.assertIn('href="/settings/home#erase-for-good"', page)

    def test_each_tile_address_opens_and_the_old_form_is_still_there(self):
        self.on()
        self.enter(self.rosa, GOOD)
        for address in tiles.TILE_ADDRESSES:
            self.assertEqual(self.client.get(address, base_url=BASE).status_code, 200, address)
        form = self.get("/settings/home")
        self.assertIn('id="week-starts"', form)
        self.assertIn('id="backups"', form)
        self.assertIn('id="modules"', form)
        self.assertIn("Save settings", form)

    def test_saving_the_household_form_still_works_at_both_addresses(self):
        for address in ("/settings", "/settings/home"):
            answer = self.post(address, people="3", week_starts="sunday", modules="people")
            self.assertEqual(answer.status_code, 302, address)
            self.assertTrue(answer.headers["Location"].endswith("/settings/home?saved=1"))
        self.assertIn("Saved.", self.get("/settings/home?saved=1"))
        self.assertEqual(settings.get(self.conn, "household.people"), 3)

    def test_old_anchors_point_at_the_page_that_holds_them(self):
        base = tiles.__file__.replace("settings_tiles_page.py", "")
        for template, anchor in (("templates/checklist.html", "week-starts"), ("templates/home.html", "backup-status")):
            self.assertIn(f"/settings/home#{anchor}", Path(base + template).read_text(encoding="utf-8"))
        script = Path(base + "static/settings-tiles.js").read_text(encoding="utf-8")
        self.assertIn('"/settings/home#"', script)  # an old /settings#anchor opened with scripts is sent on
        self.assertIn("/static/settings-tiles.js", self.overview())


class GroupingTests(TileTestCase):
    def test_tiles_sit_under_plain_headings_in_order(self):
        self.on()
        self.enter(self.rosa, GOOD)
        page = self.overview()
        found = re.findall(r"<h2>([^<]+)</h2>", page.split("<main", 1)[1])
        self.assertEqual([h for h in found if h in HEADINGS], list(HEADINGS))
        spots = [page.index(f"<h2>{h}</h2>") for h in HEADINGS]
        self.assertEqual(spots, sorted(spots))
        for key in ("who", "sync", "backups", "health", "conversions", "modules", "help"):
            self.assertIn(f'data-tile="{key}"', page)

    def test_a_tile_is_a_title_and_one_plain_sentence(self):
        page = self.overview()
        card = page.split('data-tile="export"', 1)[1].split("</div>", 1)[0]
        self.assertIn("Export my records</a>", card)
        self.assertIn("A copy for spreadsheets (not a backup).", card)

    def test_nothing_is_stored_by_looking_and_every_tile_has_words(self):
        for tile in tiles.TILES:
            self.assertTrue(tile.title and tile.words.endswith("."), tile.key)
            self.assertIn(tile.group, tiles.GROUPS, tile.key)
        self.assertEqual(len({t.key for t in tiles.TILES}), len(tiles.TILES))


class LightTests(TileTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch("dashboard.web.setup._sharing_questions", return_value=[])  # the example lists are all unanswered
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_fine_household_shows_no_light_at_all(self):
        page = self.overview()
        self.assertNotIn("status-warning", page.split("<main", 1)[1])
        self.assertNotIn("status-issue", page.split("<main", 1)[1])

    def test_a_failed_second_backup_lights_only_the_backup_tile(self):
        bad = {"main": "today", "second_state": "failed", "second_at": "today", "second_last_ok": None, "second_reason": "full"}
        with mock.patch("dashboard.web.setup.backup_report", return_value=bad):
            page = self.overview()
        card = page.split('data-tile="backups"', 1)[1].split("</div>", 1)[0]
        self.assertIn("status-warning", card)
        self.assertIn("Second copy failed", card)
        self.assertNotIn("status-", page.split('data-tile="export"', 1)[1].split("</div>", 1)[0])  # a fine tile stays bare

    def test_a_data_problem_is_a_red_light_on_is_my_data_healthy(self):
        settings.put(self.conn, integrity.LAST, {"day": "2026-06-01", "at": "9:00", "state": integrity.PROBLEM, "found": []})
        card = self.overview().split('data-tile="health"', 1)[1].split("</div>", 1)[0]
        self.assertIn("status-issue", card)
        self.assertIn("Problem", card)

    def test_lists_still_to_decide_light_the_sharing_tile(self):
        with mock.patch("dashboard.web.setup._sharing_questions", return_value=["Pantry", "Pets"]):
            card = self.overview().split('data-tile="sharing"', 1)[1].split("</div>", 1)[0]
        self.assertIn("2 to decide", card)


class SearchTests(TileTestCase):
    def test_a_plain_get_filters_the_tiles_by_words(self):
        self.on()
        self.enter(self.rosa, GOOD)
        found = self.titles(self.overview("?q=backup"))
        self.assertIn("backups", found)
        self.assertIn("backup_copy", found)
        self.assertNotIn("sync", found)
        self.assertEqual(self.titles(self.overview("?q=RECOVERY")), ["password"])
        self.assertEqual(self.titles(self.overview("?q=  kilometres   week ")), ["dates"])  # every word, any case, hidden words too

    def test_nothing_found_says_so_and_offers_everything(self):
        page = self.overview("?q=zzzz")
        self.assertEqual(self.titles(page), [])
        self.assertIn('Nothing matches "zzzz"', page)
        self.assertIn('href="/settings"', page)
        self.assertNotIn("<h2>The household</h2>", page)

    def test_the_search_box_is_a_get_form_that_works_without_scripts(self):
        page = self.overview("?q=sync")
        self.assertIn('<form method="get" action="/settings" role="search"', page)
        self.assertIn('name="q" value="sync"', page)
        self.assertEqual(self.overview("?q=%3Cscript%3E").count("<script>"), 0)


class LevelAndPermissionTests(TileTestCase):
    def test_connections_and_usefulness_follow_the_detail_level_but_safety_pages_never_go(self):
        for level in ("simple", "standard", "advanced"):
            self.level(level)
            found = self.titles(self.overview())
            self.assertEqual("connections" in found, level != "simple", level)
            self.assertEqual("usefulness" in found, level == "advanced", level)
            for safety in ("backups", "export", "sharing", "sensitive", "import", "health", "encryption", "sync", "password"):
                self.assertIn(safety, found, f"{safety} at {level}")
        self.level("simple", usefulness=True)
        self.assertIn("usefulness", self.titles(self.overview()))

    def test_a_connection_in_use_brings_its_tile_back_at_simple(self):
        self.level("simple")
        self.assertNotIn("connections", self.titles(self.overview()))
        helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])
        self.assertIn("connections", self.titles(self.overview()))

    def test_a_member_does_not_see_tiles_for_pages_only_an_owner_changes(self):
        self.on()
        owner, member = self.browser(), self.browser()
        self.enter(self.rosa, GOOD, owner)
        self.enter(self.leo, OTHER, member)
        seen, mine = self.titles(self.overview(client=owner)), self.titles(self.overview(client=member))
        for key in ("sign_in", "encryption", "devices", "sync", "backups", "erase"):
            self.assertIn(key, seen)
            self.assertNotIn(key, mine)
        for key in ("who", "password", "shares", "health", "export", "detail", "modules", "owners", "help"):
            self.assertIn(key, mine)

    def test_what_i_share_needs_somebody_signed_in(self):
        self.assertNotIn("shares", self.titles(self.overview()))
        self.on()
        self.enter(self.rosa, GOOD)
        self.assertIn("shares", self.titles(self.overview()))

    def test_the_tile_for_a_module_that_is_off_is_left_out(self):
        with mock.patch("dashboard.web.setup._home_setup_on", return_value=False):
            self.assertNotIn("set_up_home", self.titles(self.overview()))
        with mock.patch("dashboard.web.setup._home_setup_on", return_value=True):
            self.assertIn("set_up_home", self.titles(self.overview()))

    def test_reading_only_says_so_and_the_read_edit_tile_is_there(self):
        page = self.overview()
        self.assertIn('data-tile="read_edit"', page)
        self.post("/settings/read-edit", mode="read")
        page = self.overview()
        self.assertIn("You are reading only", page)
        self.assertIn('href="/settings/backups"', page)  # looking is always allowed

    def test_a_paired_device_still_has_no_settings(self):
        from dashboard.web import tls_pages
        self.assertIn("settings", tls_pages.MAIN_ONLY)


class NarrowScreenTests(TileTestCase):
    def test_the_tiles_sit_on_the_shared_card_grid_that_stacks_on_a_phone(self):
        page = self.overview()
        self.assertIn('<div class="cards">', page)
        style = Path(tiles.__file__.replace("settings_tiles_page.py", "templates/_style.css")).read_text(encoding="utf-8")
        self.assertIn("grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr))", style)
        self.assertIn('<meta name="viewport"', page)
