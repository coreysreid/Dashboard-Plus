"""Tests for the four sharing leaks closed together: readiness references, Home layout access hints, startup cleaning and health lists shared again (decision 0300)."""
import json

import test_health_lists_ask_first_0145 as base
from support import ROOT
from dashboard.core import sync_sharing as sharing
from dashboard.web.sharing_page import PREFIX

ANSWERS, EXITS = "readiness__answers", "home_layout__exits"
HINT = "Ask Alex next door"


class LeakTestCase(base.HealthTestCase):
    MODULES = base.HealthTestCase.MODULES + ("home_layout", "readiness")


class ReadinessReferenceTests(LeakTestCase):
    def test_a_confirming_record_reference_never_goes_into_the_change_log(self):
        self.store.create(ANSWERS, {"prompt": "medical-prescriptions", "answer": "yes",
                                    "record": "people__important_info:0b6f0000-0000-4000-8000-000000000001",
                                    "record_check": "2:abc"})
        lines = self.lines(ANSWERS)
        self.assertEqual(len(lines), 1)
        self.assertNotIn("record", lines[0]["patch"])
        self.assertNotIn("record_check", lines[0]["patch"])
        self.assertIn("record", lines[0]["withheld"])
        self.assertEqual(lines[0]["patch"]["answer"], "yes")  # the answer itself still travels
        text = json.dumps(lines)
        self.assertNotIn("people__important_info", text)
        self.assertNotIn("0b6f0000", text)

    def test_the_reference_is_left_out_of_the_first_copy_and_can_never_be_chosen(self):
        self.store.create(ANSWERS, {"prompt": "medical-prescriptions", "answer": "yes",
                                    "record": "people__important_info:0b6f0000-0000-4000-8000-000000000001"})
        copied = self.copied(ANSWERS)
        self.assertEqual(len(copied), 1)
        self.assertNotIn("people__important_info", json.dumps(copied))
        for column in ("record", "record_check"):
            self.assertEqual(sharing.options_of(self.registry, f"{ANSWERS}.{column}"), [])
            with self.assertRaises(sharing.SharingError):
                sharing.apply(self.conn, self.registry, {f"{ANSWERS}.{column}": "shared"})


class AccessHintTests(LeakTestCase):
    def test_who_to_ask_or_where_a_code_is_kept_stays_on_this_computer(self):
        for table in ("exits", "shutoffs", "equipment", "meters"):
            column = self.registry[f"home_layout__{table}"].table.columns["access_hint"]
            self.assertEqual(column.travels, "never", table)
            self.assertTrue(column.travels_fixed, table)
            self.assertFalse(column.sensitive, table)  # still on screen and in the household's own export
        self.store.create(EXITS, {"name": "Front door", "access_hint": HINT})
        self.assertNotIn(HINT, json.dumps(self.lines(EXITS)))
        self.assertNotIn(HINT, json.dumps(self.copied(EXITS)))
        self.assertIn("access_hint", self.lines(EXITS)[0]["withheld"])
        with self.assertRaises(sharing.SharingError):
            sharing.apply(self.conn, self.registry, {f"{EXITS}.access_hint": "shared"})

    def test_the_hint_is_still_shown_on_its_record_page(self):
        record = self.store.create(EXITS, {"name": "Front door", "access_hint": HINT})
        page = self.page(self.client(), f"/t/{EXITS}/{record}")
        self.assertIn(HINT, page)


class StartupCleansTests(LeakTestCase):
    def test_a_value_written_under_an_older_rule_is_cleaned_at_the_next_start(self):
        record = self.store.create(EXITS, {"name": "Front door"})
        self.conn.commit()
        # A line an earlier version wrote, when the access hint still travelled
        line = self.lines(EXITS)[0]
        patch = dict(line["patch"], access_hint=HINT)
        self.conn.execute("UPDATE core__sync_changes SET patch = ? WHERE seq = ?",
                          (json.dumps(patch, sort_keys=True), line["seq"]))
        self.conn.commit()
        self.conn.close()
        self.start()
        line = self.lines(EXITS)[0]
        self.assertNotIn(HINT, json.dumps(line))
        self.assertIn("access_hint", line["withheld"])
        self.assertEqual(line["patch"]["name"], "Front door")
        self.assertTrue(record)

    def test_a_start_with_nothing_to_clean_changes_nothing(self):
        self.fill()
        self.store.create(EXITS, {"name": "Front door", "access_hint": HINT})
        self.conn.commit()
        before = self.lines()
        self.assertEqual(sharing.clean_waiting(self.conn, self.registry), 0)
        self.assertEqual(self.lines(), before)

    def test_a_list_kept_here_by_an_older_rule_loses_its_waiting_lines(self):
        self.store.create(EXITS, {"name": "Front door"})
        self.conn.execute("INSERT OR REPLACE INTO core__sharing_choices (table_name, column_name, choice, updated_at) VALUES (?, '', ?, '2026-12-17T00:00:00')",
                          (EXITS, "local"))
        self.conn.commit()
        self.assertTrue(self.lines(EXITS))  # written while it was shared; the choice above skipped apply's cleaning
        self.assertGreater(sharing.clean_waiting(self.conn, self.registry), 0)
        self.assertEqual(self.lines(EXITS), [])


class PricesNowPrivateTests(LeakTestCase):
    MODULES = LeakTestCase.MODULES + ("wine",)

    def test_a_price_or_cost_waiting_from_before_it_was_private_is_gone_at_the_next_start(self):
        """Decision 0351: wine prices and vet visit costs travelled with their lists until they became private."""
        sharing.apply(self.conn, self.registry, {base.VISITS: "shared"})
        wine = self.store.create("wine__wines", {"name": "Evening Red"})
        pet = self.store.create(base.PETS, {"name": "Biscuit", "species": "dog"})
        self.store.create("wine__bottles", {"wine": wine, "quantity": 2, "price": "43.21"})
        self.store.create(base.VISITS, {"pet": pet, "day": "2026-11-20", "reason": "Invented sore paw",
                                        "cost": "98.76"})
        amounts = {"wine__bottles": ("price", 4321), base.VISITS: ("cost", 9876)}
        for table, (detail, amount) in amounts.items():
            line = self.lines(table)[0]
            self.assertNotIn(detail, line["patch"])  # never written now
            self.conn.execute("UPDATE core__sync_changes SET patch = ?, withheld = '[]' WHERE seq = ?",
                              (json.dumps(dict(line["patch"], **{detail: amount}), sort_keys=True), line["seq"]))
        self.conn.commit()
        self.start()
        for table, (detail, amount) in amounts.items():
            line = self.lines(table)[0]  # the line itself still goes, without the amount
            self.assertNotIn(str(amount), json.dumps(line["patch"]))
            self.assertIn(detail, line["withheld"])
            self.assertNotIn(detail, json.dumps(self.copied(table)[0].get("values", {})))


class HealthSharedAgainTests(LeakTestCase):
    def test_a_health_list_kept_here_asks_first_before_it_is_shared(self):
        sharing.apply(self.conn, self.registry, {base.VISITS: "local"})
        found = sharing.starts(self.conn, self.registry, {base.VISITS: "shared"})
        self.assertTrue(sharing.needs_confirmation(found))

    def test_answering_share_them_still_asks_only_as_before(self):
        found = sharing.starts(self.conn, self.registry, {base.GIVEN: "shared"})
        self.assertFalse(sharing.needs_confirmation(found))
        # vet visits hold a private cost since decision 0351, so sharing them now asks first like any such list
        self.assertTrue(sharing.needs_confirmation(sharing.starts(self.conn, self.registry, {base.VISITS: "shared"})))

    def test_the_page_shows_the_confirmation(self):
        client = self.client()
        sharing.apply(self.conn, self.registry, {base.VISITS: "local"})
        self.conn.commit()
        reply = self.post(client, "/settings/sharing", **{f"{PREFIX}{base.VISITS}": "shared"})
        self.assertIn("Start sharing these private things?", reply.get_data(as_text=True))


class RecordTests(LeakTestCase):
    def test_the_decision_is_recorded_and_indexed(self):
        record = ROOT / "docs" / "decisions" / "0300-four-sharing-leaks-closed.md"
        self.assertTrue(record.exists())
        self.assertIn("0300-four-sharing-leaks-closed.md",
                      (ROOT / "docs" / "decisions" / "INDEX.md").read_text(encoding="utf-8"))
