"""Tests for the figures kept each day in Export my records (decision 0239): days of cover, Running low and questions looked at as three plain spreadsheet files, oldest day first, listed in the manifest, README and on the Export page, with names by today's records and nothing from a private list."""
import csv
import io
import json
import zipfile
from datetime import date

import test_outcome_cover_0230 as cover
from dashboard import __version__
from dashboard.core import export, outcomes


def unzip(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def rows(content: bytes) -> tuple[list, list[dict]]:
    found = list(csv.reader(io.StringIO(content.decode("utf-8-sig"), newline="")))
    return found[0], [dict(zip(found[0], r)) for r in found[1:]]


class KeptExportTests(cover.CoverTests):
    def begin(self):
        self.start(("people", "stock"))
        self.registry = self.store.registry
        cover.settings.put(self.conn, "household.people", 2)

    def files(self):
        return unzip(export.build(self.conn, self.registry, __version__))

    def test_kept_days_of_cover_are_rows_oldest_first(self):
        self.begin()
        self.water(40)
        self.text("/")  # opening Home keeps today's figure
        self.conn.execute("INSERT INTO core__cover_kept (day, supply, days, target_days, people, pets, kept_at) "
                          "VALUES ('2026-12-01', 'stock__items', 3.25, 7, 2, NULL, '2026-12-01T09:00:00Z')")
        header, found = rows(self.files()["core__cover_kept.csv"])
        self.assertEqual(header, ["ID", "Day", "Supply", "Supply key", "Days of cover", "Aim in days", "People", "Pets",
                                  "Kept at"])
        self.assertEqual([r["Day"] for r in found], ["2026-12-01", "2026-12-11"])
        self.assertEqual((found[0]["Days of cover"], found[0]["Aim in days"], found[0]["Pets"]), ("3.2", "7", ""))
        self.assertEqual(found[0]["Supply"], "Stock items")

    def test_running_low_names_today_and_keeps_ids(self):
        self.begin()
        beans = self.store.create("stock__items", {"name": "Kidney beans", "category": "pantry", "unit": "tins",
                                                   "minimum": 4})
        gone = self.store.create("stock__items", {"name": "Rice", "category": "pantry", "unit": "kg", "minimum": 2})
        self.text("/")
        self.store.delete("stock__items", gone)
        header, found = rows(self.files()["core__low_kept.csv"])
        self.assertEqual(header, ["ID", "Day", "Below minimum", "None left", "Things listed", "Things listed (id)",
                                  "Kept at"])
        self.assertEqual(len(found), 1)
        self.assertIn("Kidney beans", found[0]["Things listed"])
        self.assertIn(f"no longer there (id {gone})", found[0]["Things listed"])
        self.assertIn(f"stock__items {beans}", found[0]["Things listed (id)"])

    def test_questions_looked_at_and_the_listing(self):
        self.begin()
        outcomes.keep_looked_at(self.conn, {"readiness": {"looked_at": 2, "fit": 18}}, date(2026, 12, 3))
        files = self.files()
        header, found = rows(files["core__looked_at_kept.csv"])
        self.assertEqual(header, ["ID", "Day", "Questions", "Module key", "Looked at", "That fit", "Kept at"])
        self.assertEqual((found[0]["Day"], found[0]["Looked at"], found[0]["That fit"]), ("2026-12-03", "2", "18"))
        manifest = json.loads(files["manifest.json"])
        listed = {t["file"]: t["title"] for t in manifest["tables"]}
        for name, title in export.KEPT_FILES.items():
            self.assertEqual(listed[name], title)
            self.assertIn(name, files["README.txt"].decode("utf-8"))
        page, _ = self.text("/settings/export")  # the Export page lists them too
        for title in export.KEPT_FILES.values():
            self.assertIn(title, page)
