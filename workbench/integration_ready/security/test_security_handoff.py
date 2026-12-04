"""Synthetic, expected-failure probes for the two live Money import gaps."""

import unittest

from dashboard.core import fraud_guard, records_ledger_import as bank


class MoneyImportPrivacyHandoff(unittest.TestCase):
    @unittest.expectedFailure
    def test_account_labelled_short_run_is_not_carried(self):
        synthetic_run = "731" + "4567"
        safe, _changed = fraud_guard.mask_for_import("Account number " + synthetic_run)
        self.assertNotIn(synthetic_run, safe)

    @unittest.expectedFailure
    def test_forbidden_heading_is_neutral_on_first_and_carried_screen(self):
        heading = "Account No " + "731" + "4567"
        first = bank.screen(["Date", heading], [(2, ["20/05/27", "Example"])])
        self.assertNotIn(heading, first.carried())
        posted = bank.Sheet.from_carried(first.carried())
        self.assertNotIn(heading, posted.carried())

    @unittest.expectedFailure
    def test_posted_left_out_heading_cannot_restore_private_text(self):
        import json

        safe = bank.screen(["Date", "Description"], [(2, ["20/05/27", "Example shop"])])
        carried = json.loads(safe.carried())
        synthetic_run = "731" + "4567"
        carried["l"] = ["Account No " + synthetic_run]
        posted = bank.Sheet.from_carried(json.dumps(carried))
        self.assertNotIn(synthetic_run, posted.carried())


if __name__ == "__main__":
    unittest.main()
