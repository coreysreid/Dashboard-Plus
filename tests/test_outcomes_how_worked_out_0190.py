"""Tests for How worked out (decision 0190): a counted month lists exactly the entries in its count, each with its date and a link, by the same rule; a month not counted yet lists nothing."""
from test_outcomes_month_by_month_0185 import BASE, MOVES, NOT_COUNTED, STOCK, TODAY, WORK, OutcomesTestCase
from dashboard.core import outcomes

OLD, SAID = "2025-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"


def said_earlier(test, since, through, key=STOCK):
    """Say every entry is in, as if it were said before anything that follows, with what is there now older still."""
    for info in test.registry.values():
        test.conn.execute(f"UPDATE {info.name} SET updated_at = ?", (OLD,))
    test.conn.execute("UPDATE core__audit SET at = ?", (OLD,))
    row = outcomes.say(test.conn, key, since, through, TODAY)
    test.conn.execute("UPDATE core__complete_through SET said_at = ? WHERE id = ?", (SAID, row))
    test.conn.commit()
    return row


class HowWorkedOutTests(OutcomesTestCase):
    def how(self, month="2026-10", key=STOCK, client=None):
        return self.text(client, f"/outcomes/{key}/{month}")

    def test_the_list_holds_exactly_the_entries_counted(self):
        first = self.move("2026-10-03", amount=2)
        second = self.move("2026-10-20", reason="expired")
        self.move("2026-10-21", reason="used")  # not this count's kind
        self.move("2026-11-02")  # another month
        gone = self.move("2026-10-25")
        self.store.delete(MOVES, gone)
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        rows = outcomes.entries(self.conn, self.measure, outcomes.month_start(TODAY.replace(month=10)),
                                outcomes.month_end(TODAY.replace(month=10, day=1)))
        self.assertEqual([r["id"] for r in rows], [first, second])
        self.assertEqual(len(rows), self.month(2026, 10).count)
        text = self.how()
        self.assertIn("Thrown away or expired: October 2026", text)
        self.assertIn("2 entries.", text)
        # Stock in and out is named with its amount since decision 0213.
        self.assertIn("Tinned tomatoes: Thrown away, 2 tins · 3 October 2026", text)
        self.assertIn("Tinned tomatoes: Expired, 1 tin · 20 October 2026", text)
        self.assertNotIn("Used", text)
        self.assertNotIn("21 October 2026", text)

    def test_each_entry_links_to_its_record(self):
        entry = self.move("2026-10-03")
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        page = self.client().get(f"/outcomes/{STOCK}/2026-10", base_url=BASE).get_data(as_text=True)
        self.assertIn(f'href="/t/{MOVES}/{entry}"', page)

    def test_the_month_page_links_to_how_worked_out_only_for_a_counted_month(self):
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        page = self.client().get("/outcomes", base_url=BASE).get_data(as_text=True)
        self.assertIn(f'href="/outcomes/{STOCK}/2026-10"', page)
        self.assertNotIn(f'href="/outcomes/{STOCK}/2026-09"', page)

    def test_a_month_not_counted_yet_lists_nothing(self):
        self.move("2026-09-03")
        text = self.how("2026-09")
        self.assertIn(NOT_COUNTED, text)
        self.assertNotIn("Tinned tomatoes", text)
        self.assertNotIn("1 entry", text)

    def test_an_empty_counted_month_says_why_it_is_zero(self):
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        self.assertIn("0 entries.", self.how())

    def test_home_care_entries_use_their_own_names(self):
        job = self.store.create("home_care__jobs", {"name": "Clear gutters", "kind": "gutters"})
        self.store.create(WORK, {"job": job, "done_on": "2026-10-09"})
        outcomes.say(self.conn, f"{WORK}.done", "2026-10-01", "2026-10-31", TODAY)
        self.assertIn("Clear gutters", self.how(key=f"{WORK}.done"))

    def test_a_late_change_and_a_deletion_are_named(self):
        late = self.move("2026-10-03")
        gone = self.move("2026-10-04")
        said_earlier(self, "2026-10-01", "2026-10-31")
        self.store.update(MOVES, late, {"amount": 3})
        self.store.delete(MOVES, gone)
        text = self.how()
        self.assertIn("3 October 2026 · Added or changed after you said this", text)
        self.assertIn("Not counted in this month", text)
        self.assertIn("4 October 2026 · deleted after you said this", text)

    def test_an_unknown_count_or_month_is_not_found(self):
        client = self.client()
        self.assertEqual(client.get("/outcomes/nothing.here/2026-10", base_url=BASE).status_code, 404)
        self.assertEqual(client.get(f"/outcomes/{STOCK}/october", base_url=BASE).status_code, 404)
        self.assertEqual(client.get(f"/outcomes/{STOCK}/2026-13", base_url=BASE).status_code, 404)
