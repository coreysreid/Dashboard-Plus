"""Tests for first aid kits checked by the date chosen (decision 0241): Record a check keeps the date the kit had, each month's checks are set against it, checks with no date never counted, and no judgement words."""
import re
import shutil

import test_outcome_done_by_date_0238 as done_by  # first: it sets up the path
from support import ROOT
from dashboard.core import dates

BASE, KITS, CHECKS = done_by.BASE, "medical__kits", "medical__kit_checks"


class KitChecksByDateTests(done_by.DoneByDateTests):
    def medical(self):
        shutil.copytree(ROOT / "modules" / "medical", self.tmp / "modules" / "medical", dirs_exist_ok=True)
        self.start(())
        return self.store.create(KITS, {"name": "Hall kit", "kept": "home", "next_check": "2026-11-15"})

    def test_record_a_check_keeps_the_date_the_kit_had(self):
        kit = self.medical()
        page = self.client.get(f"/t/{KITS}/{kit}/do/check", base_url=BASE).get_data(as_text=True)
        form = {name: re.search(rf'name="{name}" value="([^"]+)"', page).group(1) for name in ("operation", "revision")}
        style = dates.household_style(self.conn)
        response = self.client.post(f"/t/{KITS}/{kit}/do/check", base_url=BASE, data=dict(
            form, _csrf=self.app.config["CSRF_TOKEN"], checked_on=dates.show("2026-12-02", style), checked_by="",
            notes="", next_choice="date", next_date=dates.show("2027-06-01", style)))
        self.assertIn(response.status_code, (200, 302, 303))
        saved = [dict(r) for r in self.conn.execute(f"SELECT checked_on, due_by, next_check FROM {CHECKS}")]
        self.assertEqual(saved, [{"checked_on": "2026-12-02", "due_by": "2026-11-15", "next_check": "2027-06-01"}])

    def test_each_check_is_set_against_the_date_the_kit_had(self):
        kit = self.medical()
        for day, due in (("2026-11-04", "2026-11-15"), ("2026-11-20", "2026-11-15"), ("2026-11-25", None)):
            self.store.create(CHECKS, {"kit": kit, "checked_on": day, "due_by": due})
        text = self.section("First aid kits checked by the date you chose",
                            self.text("/outcomes/month?month=2026-11") + " Worked out only")
        self.assertIn("1 of 2 kit checks on or before the Check again by date the kit had; 1 kit check after it.",
                      text)
        self.assertIn("1 kit check had no Check again by date, so it is not counted either way.", text)
        self.assertIn("(20 November 2026, due by 15 November 2026: after it)", text)
        for word in done_by.JUDGEMENT:
            self.assertNotIn(word, text.lower())
