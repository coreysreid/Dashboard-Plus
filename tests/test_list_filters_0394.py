"""Tests for decision 0394: a plain-language filter bar on every list (up to three conditions joined by and), working with a plain GET form, combined with sorting and saved views, counting 'Showing 12 of 40', never using a private column or a list a person may not see, safe from injection, and said plainly in print and export."""
import html
import json
import re
from types import SimpleNamespace

from test_list_views_0380 import SortCase, listed
from test_owners_groups_0375 import PAPERS, SECRET, OwnersTestCase
from test_sharing_0378 import NOTE, SharingTestCase
from dashboard.core import users_owners as owning
from test_stock_on_order_0324 import ITEMS, ORDERS, words
from dashboard.core import list_filters, list_views
from dashboard.core.list_filters import Condition

C = list_filters


def col(kind, **extra):
    return SimpleNamespace(type=kind, choices=extra.pop("choices", []), **extra)


class MatchTests(SortCase):
    """The rules for one value, without a page."""

    def test_words_ignore_capitals_and_accents_and_a_blank_is_only_not_equal(self):
        text = col("text")
        for op, value, shown, want in (("contains", "CAF", "Café au lait", True), ("is", "cafe au lait", "Café au lait", True),
                                       ("is", "cafe", "Café au lait", False), ("not", "tea", "Café au lait", True),
                                       ("not", "tea", "", True), ("is", "tea", "", False), ("contains", "", "x", True)):
            with self.subTest(op=op, value=value):
                self.assertEqual(C.matches(text, Condition("n", op, value), shown or None, shown), want)

    def test_numbers_dates_and_yes_no_compare_as_what_they_are(self):
        self.assertTrue(C.matches(col("integer"), Condition("q", "after", "9"), 10, "10"))  # 10 is more than 9, not "less" as words
        self.assertFalse(C.matches(col("decimal"), Condition("q", "before", "2.5"), 2.5, "2.5"))
        self.assertTrue(C.matches(col("money"), Condition("p", "is", "12.50"), 1250, ""))  # money is kept in cents
        self.assertTrue(C.matches(col("date"), Condition("d", "before", "2027-01-02"), "2026-12-31", ""))
        self.assertTrue(C.matches(col("datetime"), Condition("d", "is", "2027-01-02"), "2027-01-02T09:30:00", ""))
        self.assertFalse(C.matches(col("date"), Condition("d", "after", "2027-01-02"), None, ""))  # a blank is neither
        self.assertTrue(C.matches(col("boolean"), Condition("b", "is", "yes"), 1, "Yes"))
        self.assertTrue(C.matches(col("boolean"), Condition("b", "not", "yes"), 0, "No"))

    def test_empty_and_not_empty(self):
        for raw, empty in ((None, True), ("", True), ([], True), ("x", False), (0, False)):
            self.assertEqual(C.matches(col("text"), Condition("n", "empty"), raw, ""), empty)
            self.assertEqual(C.matches(col("text"), Condition("n", "filled"), raw, ""), not empty)

    def test_what_is_typed_is_checked_and_a_private_number_is_refused(self):
        columns = {"n": col("integer"), "d": col("date"), "t": col("text")}
        found, problems = C.parse({"fc1": "n", "fo1": "is", "fv1": "abc", "fc2": "d", "fo2": "is", "fv2": "31/02/27",
                                   "fc3": "t", "fo3": "is", "fv3": "4111 1111 1111 1111"}, columns)
        self.assertEqual(found, [])
        self.assertEqual(len(problems), 3)
        self.assertTrue(all(p.startswith("Condition") for p in problems))
        found, problems = C.parse({"fc1": "n", "fo1": "contains", "fv1": "1"}, columns)  # a way that does not suit the column
        self.assertEqual((found, len(problems)), ([], 1))
        self.assertEqual(C.parse({"fc1": "nope", "fo1": "is", "fv1": "1", "fc2": "", "fo2": "x"}, columns), ([], []))

    def test_up_to_three_and_a_saved_form_drops_a_column_that_is_gone(self):
        values = {f"fc{n}": "t" for n in (1, 2, 3)} | {f"fo{n}": "is" for n in (1, 2, 3)} | {f"fv{n}": "a" for n in (1, 2, 3)}
        self.assertEqual(len(C.parse(values | {"fc4": "t", "fo4": "is", "fv4": "z"}, {"t": col("text")})[0]), 3)
        saved = C.encode([Condition("t", "is", "a"), Condition("gone", "is", "b")])
        self.assertEqual(C.decode(saved, {"t": col("text")}), [Condition("t", "is", "a")])
        self.assertEqual(C.decode("not json", {}), [])


def asked(**pairs):
    """A filter address from `{"1": ("category", "is", "Pantry")}`-style pairs."""
    return "&".join(f"fc{n}={c}&fo{n}={o}&fv{n}={v}" for n, (c, o, v) in pairs.items())


class FilterCase(SortCase):
    def names(self, query=""):
        return [html.unescape(n) for n in listed(self.page(self.client_, f"/t/{ITEMS}{('?' + query) if query else ''}"))]

    def one(self, column, op, value, extra=""):
        return self.names(asked(**{"1": (column, op, value)}) + extra)


class FilterTests(FilterCase):
    def test_words_a_choice_and_a_number_filter_a_list(self):
        self.assertEqual(sorted(self.one("name", "contains", "AP")), ["Apple sauce", "apricot jam"])
        self.assertEqual(self.one("name", "is", "candles"), ["Candles"])
        self.assertEqual(len(self.one("name", "not", "candles")), 4)
        self.assertEqual(sorted(self.one("category", "is", "Pantry")), ["Apple sauce", "apricot jam", "banana flakes"])
        self.assertEqual(sorted(self.one("category", "is", "pantry")), sorted(self.one("category", "is", "Pantry")))
        self.assertEqual(len(self.one("category", "not", "Pantry")), 2)
        self.assertEqual(sorted(self.one("quantity", "after", "3")), ["Apple sauce", "apricot jam"])
        self.assertEqual(sorted(self.one("quantity", "before", "3")), ["Candles", "Dog biscuits"])
        self.assertEqual(self.one("quantity", "is", "9"), ["Apple sauce"])

    def test_empty_and_not_empty(self):
        self.store.create(ITEMS, {"name": "Zinc cream", "category": "other", "unit": "each"})
        self.assertEqual(self.one("quantity", "empty", ""), ["Zinc cream"])
        self.assertEqual(len(self.one("quantity", "filled", "")), 5)

    def test_up_to_three_conditions_all_have_to_pass_and_a_fourth_is_ignored(self):
        query = asked(**{"1": ("category", "is", "Pantry"), "2": ("quantity", "after", "3"), "3": ("name", "contains", "jam")})
        self.assertEqual(self.names(query), ["apricot jam"])
        self.assertEqual(self.names(query + "&fc4=name&fo4=is&fv4=zzz"), ["apricot jam"])

    def test_a_filter_keeps_the_sort_and_says_how_many_are_shown(self):
        query = asked(**{"1": ("category", "is", "Pantry")})
        self.assertEqual(self.names(query + "&sort=name:desc"), ["banana flakes", "apricot jam", "Apple sauce"])
        self.assertEqual(self.names(query + "&sort=quantity"), ["banana flakes", "apricot jam", "Apple sauce"])
        page = self.page(self.client_, f"/t/{ITEMS}?{query}&sort=name")
        self.assertIn("Showing 3 of 5", words(page))
        self.assertIn("Category is Pantry", words(page))
        self.assertNotIn("data-showing", self.page(self.client_, f"/t/{ITEMS}"))
        self.assertIn("No rows match", words(self.page(self.client_, f"/t/{ITEMS}?{asked(**{'1': ('name', 'is', 'zzz')})}")))

    def test_the_links_keep_what_was_asked_and_clear_filters_keeps_the_sort(self):
        query = asked(**{"1": ("category", "is", "Pantry")})
        page = self.page(self.client_, f"/t/{ITEMS}?{query}&sort=name")
        self.assertIn(f'<a href="/t/{ITEMS}?sort=name" data-clear-filters>Clear filters</a>', page)
        self.assertIn("fc1=category", re.search(r'data-sort-by="quantity"', page) and re.search(r'href="([^"]+)" data-sort-by="quantity"', page).group(1))
        self.assertIn(f'<a href="/t/{ITEMS}?fc1=category&amp;fo1=is&amp;fv1=pantry">Back to the original order</a>', page)
        self.assertIn('<input type="hidden" name="fc1" value="category">', page)  # the Sort by form carries it
        self.assertIn('<input type="hidden" name="sort" value="name">', page)  # and the Filter form carries the sort
        self.assertEqual(listed(self.page(self.client_, f"/t/{ITEMS}?by1=name&dir1=desc&{query}")),
                         ["banana flakes", "apricot jam", "Apple sauce"])

    def test_the_next_rows_keep_the_filter(self):
        for n in range(60):
            self.store.create(ITEMS, {"name": f"Tin {n:02d}", "category": "pantry", "unit": "tins", "quantity": 1})
        query = asked(**{"1": ("name", "contains", "Tin")}) + "&sort=name"
        first = self.page(self.client_, f"/t/{ITEMS}?{query}")
        self.assertIn("Showing 60 of 65", words(first))
        self.assertEqual(len(listed(first)), 50)
        more = self.page(self.client_, f"/t/{ITEMS}/rows?{query}&offset=50")
        self.assertEqual(listed(more), [f"Tin {n}" for n in range(50, 60)])
        self.assertNotIn("data-next", more)

    def test_a_value_that_cannot_be_used_is_said_and_nothing_is_hidden_by_it(self):
        page = self.page(self.client_, f"/t/{ITEMS}?{asked(**{'1': ('quantity', 'is', 'lots')})}")
        self.assertIn("Condition 1 was left out: the value needs a number.", words(page))
        self.assertEqual(len(listed(page)), 5)
        page = self.page(self.client_, f"/t/{ITEMS}?{asked(**{'1': ('name', 'contains', '')})}")
        self.assertIn("needs something to compare with", words(page))

    def test_the_bar_is_a_plain_get_form_with_a_way_to_explain_it(self):
        page = self.page(self.client_, f"/t/{ITEMS}")
        form = re.search(r'<details class="filter-box".*?</details>', page, re.S).group(0)
        self.assertIn('<form method="get" action="/t/' + ITEMS + '">', form)
        for said in ("Show only rows where", "is not empty", "is before", "contains", 'href="/help/filtering-a-list"'):
            self.assertIn(said, form)
        self.assertNotIn("<script", form)
        self.assertEqual(form.count("<select"), 6)


class SafetyTests(FilterCase):
    def test_a_column_that_is_not_in_the_list_is_never_used(self):
        for column in ("id", "deleted_at", "name; DROP TABLE stock__items", "name' OR '1'='1", "created_at"):
            with self.subTest(column=column):
                self.assertEqual(self.one(column, "is", "x"), self.names())
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {ITEMS}").fetchone()[0], 6)

    def test_values_are_matched_as_plain_letters(self):
        self.store.create(ITEMS, {"name": "100% juice", "category": "other", "unit": "each"})
        self.store.create(ITEMS, {"name": "It's a_b", "category": "other", "unit": "each"})
        self.assertEqual(self.one("name", "contains", "%"), ["100% juice"])
        self.assertEqual(self.one("name", "contains", "_"), ["It's a_b"])
        self.assertEqual(self.one("name", "contains", "'"), ["It's a_b"])
        self.assertEqual(self.one("name", "is", "x' OR 1=1 --"), [])
        self.assertEqual(self.one("name", "is", "<script>alert(1)</script>"), [])
        self.assertNotIn("<script>alert(1)</script>", self.page(self.client_, f"/t/{ITEMS}?fc1=name&fo1=is&fv1=%3Cscript%3Ealert(1)%3C/script%3E"))

    def test_a_way_that_does_not_exist_is_ignored(self):
        self.assertEqual(self.names("fc1=name&fo1=LIKE&fv1=a"), self.names())


class SavedViewTests(FilterCase):
    def save(self, name, query, sort=""):
        return self.post(self.client_, f"/t/{ITEMS}/views", name=name, sort=sort, **dict(p.split("=") for p in query.split("&") if p))

    def test_a_saved_view_keeps_its_filters_and_its_sort(self):
        query = asked(**{"1": ("category", "is", "pantry"), "2": ("quantity", "after", "3")})
        self.assertEqual(self.save("Pantry stock", query, "name:desc").status_code, 302)
        saved = list_views.listing(self.conn, ITEMS, None)[0]
        self.assertEqual(saved["sort"], "name:desc")
        self.assertEqual(json.loads(saved["filters"]), [["category", "is", "pantry"], ["quantity", "after", "3"]])
        page = self.page(self.client_, f"/t/{ITEMS}")
        chip = re.search(r'class="chip" href="([^"]+)">Pantry stock', page).group(1).replace("&amp;", "&")
        self.assertEqual(self.names(chip.split("?")[1]), ["apricot jam", "Apple sauce"])
        self.assertIn('aria-current="true">Pantry stock', self.page(self.client_, chip))
        self.assertNotIn('aria-current="true">Pantry stock', page)

    def test_a_view_may_only_filter_and_keeps_the_lists_own_order(self):
        self.assertEqual(self.save("Low", asked(**{"1": ("quantity", "before", "4")})).status_code, 302)
        saved = list_views.listing(self.conn, ITEMS, None)[0]
        self.assertEqual(saved["sort"], "")
        chip = re.search(r'class="chip" href="([^"]+)">Low', self.page(self.client_, f"/t/{ITEMS}")).group(1).replace("&amp;", "&")
        self.assertEqual(sorted(self.names(chip.split("?")[1])), ["Candles", "Dog biscuits", "banana flakes"])

    def test_nothing_is_saved_for_a_view_with_no_sort_and_no_filter_or_a_bad_value(self):
        self.assertEqual(self.save("Plain", "").status_code, 422)
        refused = self.save("Odd", asked(**{"1": ("quantity", "is", "lots")}))
        self.assertEqual(refused.status_code, 422)
        self.assertIn("Nothing was saved", words(refused.get_data(as_text=True)))
        self.assertEqual(self.save("Card", asked(**{"1": ("name", "is", "4111 1111 1111 1111")})).status_code, 422)
        self.assertEqual(list_views.listing(self.conn, ITEMS, None), [])

    def test_a_view_saved_before_filters_still_works_and_renaming_keeps_the_filters(self):
        list_views.save(self.conn, ITEMS, None, "Old", [("name", False)])
        self.assertEqual(list_views.listing(self.conn, ITEMS, None)[0]["filters"], "")
        self.assertIn(">Old</a>", self.page(self.client_, f"/t/{ITEMS}"))
        self.save("Pantry", asked(**{"1": ("category", "is", "pantry")}))
        view = [v for v in list_views.listing(self.conn, ITEMS, None) if v["name"] == "Pantry"][0]
        answer = self.post(self.client_, f"/t/{ITEMS}/views/{view['id']}/rename", name="Shelf", **{"fc1": "category", "fo1": "is", "fv1": "pantry"})
        self.assertEqual(answer.status_code, 302)
        self.assertIn("fc1=category", answer.headers["Location"])
        self.assertEqual(json.loads([v for v in list_views.listing(self.conn, ITEMS, None) if v["name"] == "Shelf"][0]["filters"])[0][2], "pantry")

    def test_a_saved_filter_for_a_column_that_is_gone_is_left_out(self):
        list_views.save(self.conn, ITEMS, None, "Stale", [("name", False)], [Condition("vanished", "is", "x"), Condition("category", "is", "pantry")])
        chip = re.search(r'class="chip" href="([^"]+)">Stale', self.page(self.client_, f"/t/{ITEMS}")).group(1)
        self.assertNotIn("vanished", chip)


class LinkAndDateTests(FilterCase):
    def setUp(self):
        super().setUp()
        beans = self.store.create(ITEMS, {"name": "Kidney beans", "category": "pantry", "unit": "tins", "quantity": 4})
        self.order(beans, "2027-03-12", 6)
        self.order(beans, "2027-04-02", 2)
        other = self.store.create(ITEMS, {"name": "Rice", "category": "pantry", "unit": "kg", "quantity": 2})
        self.order(other, "2027-03-30", 3)

    def order(self, item, expected, amount):
        return self.store.create(ORDERS, {"item": item, "amount": amount, "expected_on": expected})

    def got(self, **pairs):
        return len(listed_rows(self.page(self.client_, f"/t/{ORDERS}?{asked(**pairs)}")))

    def test_a_date_is_typed_the_way_the_household_types_it_and_compared_as_a_date(self):
        self.assertEqual(self.got(**{"1": ("expected_on", "before", "20/03/27")}), 1)
        self.assertEqual(self.got(**{"1": ("expected_on", "after", "2027-03-20")}), 2)
        self.assertEqual(self.got(**{"1": ("expected_on", "is", "30/03/2027")}), 1)
        page = self.page(self.client_, f"/t/{ORDERS}?{asked(**{'1': ('expected_on', 'before', 'not a date')})}")
        self.assertIn("needs a date", words(page))

    def test_a_link_is_filtered_by_the_name_it_shows(self):
        self.assertEqual(self.got(**{"1": ("item", "is", "Rice")}), 1)
        self.assertEqual(self.got(**{"1": ("item", "contains", "bean")}), 2)
        self.assertEqual(self.got(**{"1": ("item", "not", "kidney beans")}), 1)


def listed_rows(page: str) -> list[str]:
    return re.findall(r'aria-label="Open ([^"]+)"', page)


class PrivateAndPrintTests(FilterCase):
    def test_print_and_export_follow_what_is_shown_and_the_page_says_so(self):
        page = self.page(self.client_, f"/t/{ITEMS}?{asked(**{'1': ('category', 'is', 'pantry')})}")
        self.assertIn("Printing prints the rows shown here.", words(page))
        self.assertIn("Export my records in Settings always has every record.", words(page))
        self.assertIn("@media print { .filter-box, .filter-help { display: none; } }", page)
        self.assertNotIn("filter-help", re.sub(r"<style.*?</style>", "", self.page(self.client_, f"/t/{ITEMS}"), flags=re.S))

    def test_a_private_list_has_no_filter_bar_and_ignores_filters(self):
        private = "medicine_doses__doses"
        page = self.page(self.client_, f"/t/{private}?fc1=person&fo1=empty")
        self.assertNotIn("data-list-filter", page)
        self.assertEqual(self.post(self.client_, f"/t/{private}/views", name="x", sort="", fc1="a", fo1="empty").status_code, 404)

    def test_help_is_linked_and_is_plain(self):
        sorting = self.page(self.client_, "/help/sorting-and-saved-views")
        self.assertIn('href="/help/filtering-a-list"', sorting)
        self.assertIn('href="/help/filtering-a-list"', self.page(self.client_, "/help"))
        text = words(self.page(self.client_, "/help/filtering-a-list"))
        for said in ("Show only rows where", "Clear filters", "Showing 12 of 40", "Private details", "Printing"):
            self.assertIn(said, text)


class HomeInventoryCase(FilterCase):
    MODULES = ("people", "stock", "medicine_doses", "home_inventory")

    def test_a_private_column_is_never_offered_filtered_on_or_counted(self):
        table = "home_inventory__belongings"
        info = self.registry[table]
        self.assertTrue(info.table.columns["serial"].sensitive)
        self.store.create(table, {"name": "Kettle", "room": None, "serial": "AB12"})
        self.store.create(table, {"name": "Toaster", "room": None})
        base = self.page(self.client_, f"/t/{table}")
        self.assertNotIn('<option value="serial"', base)
        self.assertNotIn('<option value="paid"', base)
        for column, op in (("serial", "empty"), ("serial", "filled"), ("serial", "is"), ("paid", "empty"), ("notes", "contains")):
            page = self.page(self.client_, f"/t/{table}?fc1={column}&fo1={op}&fv1=AB12")
            self.assertEqual(listed_rows(page), listed_rows(base), column)
            self.assertNotIn("data-showing", page)
        self.assertNotIn("AB12", base)


class SignedInTests(OwnersTestCase):
    def test_a_list_a_person_may_not_see_cannot_be_filtered_or_counted_and_views_belong_to_one_person(self):
        self.only_rosa()
        query = f"?fc1=name&fo1=contains&fv1={SECRET[:4]}"
        self.assertIn(SECRET, self.see(self.rosa, f"/t/{PAPERS}{query}"))
        self.assertIn("Showing 1 of 1", words(self.see(self.rosa, f"/t/{PAPERS}{query}")))
        self.see(self.leo, f"/t/{PAPERS}{query}", 404)
        self.press(self.rosa, f"/t/{PAPERS}/views", name="Rosa filter", sort="", fc1="name", fo1="contains", fv1="Quo")
        self.assertIn("Rosa filter", self.see(self.rosa, f"/t/{PAPERS}"))
        self.press(self.leo, f"/t/{PAPERS}/views", name="Leo filter", sort="", fc1="name", fo1="contains", fv1="Quo")
        self.assertEqual(list_views.listing(self.conn, PAPERS, self.leo), [])
        self.assertNotIn("Rosa filter", self.see(self.rosa, "/shared-with-me"))


class SharedWithMeTests(SharingTestCase):
    """The details somebody shares are filtered on the Shared with me screen, and only by what is shown as it is."""

    def setUp(self):
        super().setUp()
        for name in ("Birth papers", "Car papers", "Boat papers"):
            self.store.create(PAPERS, {"name": name, "kind": "other", "renew_by": "2026-09-01"})
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "name", "renew_by")

    def rows(self, query=""):
        page = self.see(self.leo, "/shared-with-me" + query)
        return page, re.findall(r'<tr data-whose="[^"]+"><td><strong>[^<]+</strong></td>\s*<td>([^<]*)</td>', page)

    def key(self):
        return f"list={PAPERS}~{self.ines}"

    def test_a_shared_list_can_be_filtered_and_says_how_many_are_shown(self):
        page, every = self.rows()
        self.assertEqual(len(every), 4)
        self.assertIn(f'<input type="hidden" name="list" value="{PAPERS}~{self.ines}">', page)
        page, found = self.rows(f"?{self.key()}&fc1=name&fo1=contains&fv1=PAPERS")
        self.assertEqual(sorted(found), ["Birth papers", "Boat papers", "Car papers"])
        self.assertIn("Showing 3 of 4", words(page))
        page, found = self.rows(f"?{self.key()}&fc1=name&fo1=is&fv1=zzz")
        self.assertEqual(found, [])
        self.assertIn("No rows match", words(page))
        self.assertIn("4 records in 1 list.", page)

    def test_a_detail_that_is_not_shared_cannot_be_filtered_on_or_counted(self):
        page, every = self.rows(f"?{self.key()}&fc1=notes&fo1=filled")
        self.assertEqual(len(every), 4)
        self.assertNotIn('<option value="notes"', page)
        self.assertNotIn('<option value="kind"', page)
        self.assertNotIn("data-showing", page)
        self.assertNotIn(NOTE, page)
