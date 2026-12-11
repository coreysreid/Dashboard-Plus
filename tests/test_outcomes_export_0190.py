"""Tests for Month by month in Export my records (decision 0190): every "every entry is in" statement and its take-back is one plain spreadsheet file, listed in the manifest and README and on the Export page, naming no person."""
import csv
import io
import json
import zipfile

from test_outcomes_month_by_month_0185 import BASE, STOCK, TODAY, OutcomesTestCase
from dashboard import __version__
from dashboard.core import export, outcomes


def unzip(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


class ExportStatementTests(OutcomesTestCase):
    def files(self):
        return unzip(export.build(self.conn, self.registry, __version__))

    def rows(self, files):
        content = files[export.STATEMENTS_FILE]
        self.assertTrue(content.startswith(b"\xef\xbb\xbf"))  # opens as UTF-8 in Excel, like every other file
        found = list(csv.reader(io.StringIO(content.decode("utf-8-sig"), newline="")))
        return found[0], [dict(zip(found[0], r)) for r in found[1:]]

    def test_every_statement_and_take_back_is_a_row(self):
        first = outcomes.say(self.conn, STOCK, "2026-09-01", "2026-09-30", TODAY)
        outcomes.say(self.conn, STOCK, "2026-09-01", "2026-10-31", TODAY)
        outcomes.take_back(self.conn, STOCK, first + 1)
        header, rows = self.rows(self.files())
        self.assertEqual(header, ["ID", "Count", "Count key", "First day", "Last day", "Said on", "Taken back on"])
        self.assertEqual([(r["Count"], r["First day"], r["Last day"]) for r in rows],
                         [("Thrown away or expired", "2026-09-01", "2026-09-30"),
                          ("Thrown away or expired", "2026-09-01", "2026-10-31")])
        self.assertEqual(rows[0]["Taken back on"], "")
        self.assertRegex(rows[1]["Taken back on"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertRegex(rows[0]["Said on"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertEqual(rows[0]["Count key"], STOCK)

    def test_it_names_no_person(self):
        outcomes.say(self.conn, STOCK, "2026-09-01", "2026-09-30", TODAY)
        content = self.files()[export.STATEMENTS_FILE].decode("utf-8-sig").lower()
        self.assertNotIn("said by", content)
        self.assertNotIn("person", content)

    def test_with_nothing_said_the_file_has_only_its_headings(self):
        header, rows = self.rows(self.files())
        self.assertEqual(rows, [])
        self.assertEqual(header[0], "ID")

    def test_the_manifest_and_readme_list_it(self):
        outcomes.say(self.conn, STOCK, "2026-09-01", "2026-09-30", TODAY)
        files = self.files()
        manifest = json.loads(files["manifest.json"])
        entry = next(t for t in manifest["tables"] if t["file"] == export.STATEMENTS_FILE)
        self.assertEqual((entry["title"], entry["rows"], entry["left_out_as_private"]),
                         (export.STATEMENTS_TITLE, 1, []))
        self.assertIn(f"- {export.STATEMENTS_FILE}: {export.STATEMENTS_TITLE} (1 record)",
                      files["README.txt"].decode("utf-8"))

    def test_the_export_page_lists_it(self):
        page = self.client().get("/settings/export", base_url=BASE).get_data(as_text=True)
        self.assertIn(export.STATEMENTS_TITLE, page)
