"""Tests for decisions 0336 and 0337: the page the program opens on, chosen in Settings, and the All modules page behind the header's grid button."""
import re

from support import ROOT, TempDirTestCase, main_part
from test_review_speedups import BASE, SpeedTestCase
from dashboard.core import settings
from dashboard.web import landing

TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"


class LandingTests(SpeedTestCase):
    def open_app(self, path="/", **headers):
        return self.client.get(path, base_url=BASE, headers=headers)

    def choose(self, key):
        settings.put(self.conn, "household.landing_page", key)

    def test_home_is_the_default_and_a_bad_choice_falls_back_to_it(self):
        self.assertEqual(settings.landing_choice(self.conn), "home")
        self.assertEqual(self.open_app().status_code, 200)
        self.choose("a-page-that-was-removed")
        self.assertEqual(settings.landing_choice(self.conn), "home")
        self.assertEqual(self.open_app().status_code, 200)
        self.choose(["not", "text"])
        self.assertEqual(settings.landing_choice(self.conn), "home")

    def test_every_choice_opens_a_real_page(self):
        for key, label in settings.LANDING_PAGES.items():
            self.choose(key)
            reply = self.open_app()
            if key == "home":
                self.assertEqual(reply.status_code, 200, key)
                continue
            self.assertEqual(reply.status_code, 302, key)
            self.assertEqual(self.open_app(reply.headers["Location"]).status_code, 200, f"{key}: {label}")

    def test_only_the_root_address_uses_it(self):
        self.choose("attention")
        self.assertEqual(self.open_app("/to-do").status_code, 200)
        self.assertEqual(self.open_app("/views").status_code, 200)
        self.assertEqual(self.open_app("/attention").status_code, 200)

    def test_a_link_inside_the_program_still_goes_home(self):
        self.choose("attention")
        self.assertEqual(self.open_app().headers["Location"], "/attention")
        again = self.open_app(Referer=f"{BASE}/to-do")
        self.assertEqual(again.status_code, 200)
        self.assertEqual(self.open_app("/?mode=arrange").status_code, 200)

    def test_a_page_from_another_site_does_not_count_as_inside(self):
        self.choose("views")
        self.assertEqual(self.open_app(Referer="http://example.org/x").headers["Location"], "/views")

    def test_stock_falls_back_to_home_when_stock_is_not_there(self):
        self.assertIsNone(landing.address("stock", {}))
        self.assertEqual(landing.address("stock", {"stock__items": object()}), "/stock")  # its Needs action view (0412)
        self.assertIsNone(landing.address("home", {"stock__items": object()}))

    def test_settings_saves_the_choice_and_refuses_a_bad_one(self):
        page = self.client.get("/settings/home", base_url=BASE).get_data(as_text=True)
        self.assertIn("The page Dashboard Plus opens on", page)
        for label in settings.LANDING_PAGES.values():
            self.assertIn(f">{label}</option>", page)
        form = {"modules": ["stock"], "week_starts": "monday", "_csrf": self.csrf}
        reply = self.client.post("/settings", data={**form, "landing_page": "to_do"}, base_url=BASE)
        self.assertEqual(reply.status_code, 302)
        self.assertEqual(settings.landing_choice(self.conn), "to_do")
        self.assertEqual(self.open_app().headers["Location"], "/to-do")
        bad = self.client.post("/settings", data={**form, "landing_page": "nowhere"}, base_url=BASE)
        self.assertEqual(bad.status_code, 422)
        self.assertIn("Choose one of the listed pages.", bad.get_data(as_text=True))
        self.assertEqual(settings.landing_choice(self.conn), "to_do")


class AllModulesTests(SpeedTestCase):
    def test_every_page_has_all_modules_in_the_menu_with_its_name_and_no_script(self):
        for path in ("/", "/to-do", "/settings", "/all-modules"):
            page = self.client.get(path, base_url=BASE, headers={"Referer": f"{BASE}/to-do"}).get_data(as_text=True)
            side = page.split('<nav class="side"', 1)[1].split("</nav>", 1)[0]
            links = re.findall(r'<a href="/all-modules".*?</a>', side, re.S)
            self.assertEqual(len(links), 1, path)
            self.assertIn("<span>All modules</span>", links[0])
        link = links[0]
        self.assertNotIn("onclick", link)
        self.assertIn('aria-hidden="true"', link)

    def test_it_lists_what_is_switched_on_with_connections_high_up(self):
        page = self.client.get("/all-modules", base_url=BASE).get_data(as_text=True)
        self.assertEqual(self.client.get("/all-modules", base_url=BASE).status_code, 200)
        self.assertIn('<a href="/stock">Household stock</a>', page)
        links = re.findall(r'<li><a href="([^"]+)">', main_part(page))
        self.assertEqual(links[:4], ["/", "/to-do", "/settings/connections", "/attention"])
        self.assertLess(links.index("/settings/connections"), links.index("/stock"))
        self.assertIn(">Connections</a>", page)
        self.assertIn('href="/settings"', page)

    def test_a_module_that_is_switched_off_is_not_listed(self):
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'stock'")
        self.conn.commit()
        page = self.client.get("/all-modules", base_url=BASE).get_data(as_text=True)
        self.assertNotIn("/t/stock__items", page)
        self.assertNotIn('"/stock"', page)
        self.assertNotIn('href="/shopping"', page)
        self.assertIn("Nothing is switched on yet.", page)

    def test_the_page_and_the_button_use_no_inline_script_or_handler(self):
        for name in ("all_modules.html", "base.html"):
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"\son\w+\s*=")
            self.assertNotIn("<script>", text)
