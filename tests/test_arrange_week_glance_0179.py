"""Tests for This week at a glance (decision 0179): days grouped by the household's week start, dates in its own order, private lists left out, a link to each record, quiet empty days, a text version, and Arrange Home."""
import re
from datetime import date

from support import ROOT
from test_arrange_home_0153 import keys
from test_bar_charts import BASE, BarsTestCase, TODAY
from test_module_medicine_doses import SECRET
from dashboard.core import checklist, settings
from dashboard.web import home_week as week_glance

ROUTINES, TREATMENTS = "routines__routines", "pets__treatments"


class WeekGlanceCase(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.bins = self.store.create(ROUTINES, {"name": "Put the bins out", "next_due": "2026-11-22"})
        self.late = self.store.create(ROUTINES, {"name": "Wash the sheets", "next_due": "2026-11-17"})
        self.flea = self.store.create(TREATMENTS, {"pet": self.rex, "name": "Flea drops", "kind": "flea",
                                                   "next_due": "2026-11-24"})
        self.later = self.store.create(ROUTINES, {"name": "Beyond the week", "next_due": "2026-11-27"})
        self.web = self.client()

    def card(self, page=None) -> str:
        page = page or self.page("/", self.web)
        start = page.index('id="week-glance"')
        return page[start:page.index("</section>", start)]

    def days(self, html: str) -> list[str]:
        return re.findall(r'<strong class="week-day">(.*?)</strong>', html)


class GroupingTests(WeekGlanceCase):
    def test_seven_days_from_today_with_each_date_on_its_own_day(self):
        html = self.card()
        self.assertEqual(self.days(html), ["Today · Fri 20 Nov", "Sat 21 Nov", "Sun 22 Nov", "Mon 23 Nov", "Tue 24 Nov",
                                           "Wed 25 Nov", "Thu 26 Nov"])
        self.assertLess(html.index("Wash the sheets"), html.index("Put the bins out"))
        self.assertLess(html.index("Put the bins out"), html.index("Flea drops"))
        self.assertNotIn("Beyond the week", html)  # the 27th is the eighth day
        self.assertIn("3 things in the next 7 days", html)

    def test_a_late_date_is_shown_once_on_today_as_due_since(self):
        words = self.card()
        self.assertEqual(words.count("Wash the sheets"), 2)  # once on the day, once in the words
        today = words[words.index("Today · Fri 20 Nov"):words.index("Sat 21 Nov")]
        self.assertIn("Wash the sheets", today)
        self.assertIn("Due since 17/11/26", today)

    def test_the_household_week_start_decides_where_next_week_begins(self):
        monday = self.card()
        self.assertEqual(re.findall(r'<h3 class="week-group">(.*?)</h3>', monday), ["This week", "Next week"])
        self.assertLess(monday.index("Sun 22 Nov"), monday.index("Next week"))
        self.assertLess(monday.index("Next week"), monday.index("Mon 23 Nov"))
        settings.put(self.conn, checklist.WEEK_START_KEY, "sunday")
        sunday = self.card()
        self.assertLess(sunday.index("Sat 21 Nov"), sunday.index("Next week"))
        self.assertLess(sunday.index("Next week"), sunday.index("Sun 22 Nov"))
        settings.put(self.conn, checklist.WEEK_START_KEY, "saturday")
        saturday = self.card()  # today is a Friday: the week ends tonight
        self.assertLess(saturday.index("Today · Fri 20 Nov"), saturday.index("Next week"))
        self.assertLess(saturday.index("Next week"), saturday.index("Sat 21 Nov"))

    def test_a_week_that_starts_today_is_one_group_with_no_group_heading(self):
        settings.put(self.conn, checklist.WEEK_START_KEY, "saturday")
        saturday = date(2026, 11, 21)
        found = week_glance.week_glance(self.conn, self.registry, saturday)
        self.assertEqual([g["title"] for g in found["groups"]], ["This week"])
        self.assertEqual(len(found["days"]), 7)
        self.assertEqual(found["total"], 4)  # the late one on that Saturday, the 22nd, the 24th and the 27th

    def test_empty_days_are_one_quiet_line_and_never_say_missed(self):
        html = self.card()
        self.assertEqual(html.count("Nothing due"), 4)  # Fri has the late one; Sun, Tue have one each
        for word in ("missed", "overdue", "behind", "failed"):
            self.assertNotIn(word, html.lower())
        self.assertIn('<span class="muted week-none">Nothing due</span>', html)

    def test_a_week_with_nothing_leaves_the_card_out(self):
        for record, table in ((self.bins, ROUTINES), (self.late, ROUTINES), (self.later, ROUTINES)):
            self.store.delete(table, record)
        self.store.delete(TREATMENTS, self.flea)
        page = self.page("/", self.web)
        self.assertNotIn('data-card="week-glance"', page)


class NeedsAttentionDatesTests(WeekGlanceCase):
    def test_a_use_by_date_Needs_attention_already_shows_is_on_its_day_once(self):
        item = self.store.create("stock__items", {"name": "Example tinned beans", "quantity": 3, "minimum": 1})
        lot = self.store.create("stock__lots", {"item": item, "quantity": 3, "expires": "2026-11-25"})
        html = self.card()
        wed = html[html.index("Wed 25 Nov"):html.index("Thu 26 Nov")]
        self.assertRegex(wed, rf'<a href="/t/stock__lots/{lot}">Household stock · [^<]*tinned beans[^<]*</a> '
                              r'<span class="muted">· [^<]*expires 25/11/26</span>')
        self.assertNotIn("(in 5 days)", html)
        self.assertEqual(html.count("tinned beans"), 2)  # its day, and the words

    def test_a_use_by_date_beyond_the_week_is_left_to_needs_attention(self):
        item = self.store.create("stock__items", {"name": "Example tinned beans", "quantity": 3, "minimum": 1})
        self.store.create("stock__lots", {"item": item, "quantity": 3, "expires": "2026-12-05"})
        self.assertNotIn("tinned beans", self.card())


class DatesAndLinksTests(WeekGlanceCase):
    def test_dates_follow_the_household_country(self):
        settings.put(self.conn, "household.country", "United States")
        html = self.card()
        self.assertIn("Sun Nov 22", html)  # month first, as Things to do writes it
        self.assertIn("Due since 11/17/26", html)
        self.assertIn("Sunday November 22, 2026", html)
        self.assertNotIn("22 Nov", html)

    def test_dates_in_words_use_the_day_first_order_by_default(self):
        self.assertIn("Sunday 22 November 2026", self.card())

    def test_each_line_links_to_its_own_record(self):
        html = self.card()
        for table, record, name in ((ROUTINES, self.bins, "Put the bins out"), (ROUTINES, self.late, "Wash the sheets"),
                                    (TREATMENTS, self.flea, "Flea drops")):
            self.assertRegex(html, rf'<a href="/t/{table}/{record}">[^<]*{name}[^<]*</a>')
        self.assertIn('href="/to-do/week"', html)  # the whole week stays one link away
        for href in re.findall(r'<a href="(/t/[^"]+)"', html):
            self.assertEqual(self.web.get(href, base_url=BASE).status_code, 200, href)

    def test_more_than_three_on_a_day_says_how_many_more_and_the_words_list_all(self):
        for n in range(4):
            self.store.create(ROUTINES, {"name": f"Extra job {n}", "next_due": "2026-11-23"})
        html = self.card()
        self.assertIn('<a class="week-more" href="/to-do/week">and 1 more</a>', html)
        self.assertEqual(html.count("Extra job"), 3 + 4)


class PrivateTests(WeekGlanceCase):
    def test_a_private_list_is_never_in_the_card_and_the_card_says_so(self):
        person = self.store.create("people__people", {"name": "Rosa Garcia", "lives_here": True})
        med = self.store.create("people__important_info", {"person": person, "kind": "medication", "detail": SECRET})
        self.store.create("medicine_doses__doses", {"recipient": person, "medication": med,
                                                    "given_at": "2026-11-20T08:00:00", "given_by": person})
        html = self.card()
        for secret in (SECRET, "Rosa", "Zebra", "Maria", "8:00", "08:00"):
            self.assertNotIn(secret, html)
        self.assertIn(week_glance.PRIVATE_NOTE, html)

    def test_a_private_list_or_private_date_is_not_usable(self):
        class Table:
            def __init__(self, private, sensitive):
                self.private = private
                self.columns = {"day": type("C", (), {"sensitive": sensitive})()}
        usable = lambda private, sensitive: week_glance._usable(type("I", (), {"table": Table(private, sensitive)})(),
                                                                "day")
        self.assertTrue(usable(False, False))
        self.assertFalse(usable(True, False))
        self.assertFalse(usable(False, True))


class PlaceAndTextTests(WeekGlanceCase):
    def test_the_card_sits_after_needs_attention_so_a_phone_meets_that_first(self):
        self.store.create("stock__items", {"name": "Example rice", "quantity": 0, "minimum": 2})
        order = keys(self.page("/", self.web))
        self.assertIn("needs-attention", order)
        self.assertEqual(order.index("week-glance"), order.index("needs-attention") + 1)
        self.assertLess(order.index("week-glance"), order.index("area:people"))

    def test_there_is_a_text_version_that_prints_open(self):
        html = self.card()
        self.assertIn('<details class="week-words" data-print-open><summary>This week in words</summary>', html)
        words = html[html.index("This week in words"):]
        self.assertIn("Sunday 22 November 2026:</strong>\n      Routines · Put the bins out: due.", words)
        self.assertIn("Friday 20 November 2026 (today):", words)
        self.assertIn("Saturday 21 November 2026:</strong>\n      nothing due.", words)

    def test_the_card_has_a_name_and_wraps_at_phone_width(self):
        page = self.page("/", self.web)
        self.assertIn('aria-labelledby="week-glance-name"', page)
        self.assertIn('id="week-glance-name"', page)
        template = (ROOT / "src" / "dashboard" / "web" / "templates" / "home.html").read_text(encoding="utf-8")
        self.assertIn(".week-days > li { margin: .25rem 0; overflow-wrap: anywhere; }", template)


class ArrangeTests(WeekGlanceCase):
    def press(self, card, **form):
        reply = self.web.post("/arrange-home", base_url=BASE, data={"_csrf": self.web.csrf, "card": card, **form})
        self.assertEqual(reply.status_code, 302)

    def test_it_can_be_moved_widened_hidden_and_shown_like_any_card(self):
        before = keys(self.page("/", self.web))
        self.press("week-glance", do="earlier")
        after = keys(self.page("/", self.web))
        self.assertEqual(after.index("week-glance"), before.index("week-glance") - 1)
        self.press("week-glance", width="2")
        self.assertIn('class="card span-2" id="week-glance"', self.page("/", self.web))
        self.assertIn('aria-label="Move This week at a glance later"', self.page("/?mode=arrange", self.web))
        self.press("week-glance", do="hide")
        page = self.page("/", self.web)
        self.assertNotIn('data-card="week-glance"', page)
        self.assertIn("This week at a glance", self.page("/?mode=arrange", self.web))  # listed under Hidden
        self.press("week-glance", do="show")
        self.assertIn('data-card="week-glance"', self.page("/", self.web))

    def test_hiding_it_leaves_needs_attention_alone(self):
        self.store.create("stock__items", {"name": "Example rice", "quantity": 0, "minimum": 2})
        self.press("week-glance", do="hide")
        self.assertIn('data-card="needs-attention"', self.page("/", self.web))
