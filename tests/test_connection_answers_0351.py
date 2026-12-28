"""Tests that the consent rebuild (decisions 0351 to 0353) changes no answer: what every kind of key, the export and each printed sheet gave each example household before it, recorded in connection_answers.json, is what they give now."""
import csv
import io
import json
import re
import sys
import zipfile
from datetime import date

from support import EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, export, helpers, records, settings, startup
from dashboard.web.app import create_app
import load_example

PORT = 5351
BASE = f"http://127.0.0.1:{PORT}"
DAY = date(2026, 11, 20)
# Recorded on main just before decision 0351, never from the new code. Names of lists and details only. A list or
# detail added to the program later is not in it and is not checked. Only a decision that means to change what a key
# is given may record it again: python tests/test_connection_answers_0351.py --record
RECORDED = ROOT / "tests" / "connection_answers.json"

# The differences meant since that recording: prices and costs are private by default (User 1, decision 0351), and so
# is a microchip number (User 1, decision 0409).
# {list: (detail, its heading in the export)}. The recording itself is left as it was before.
PRIVATE_SINCE = {"wine__bottles": ("price", "Price paid"), "pets__vet_visits": ("cost", "Cost"),
                 "pets__pets": ("microchip", "Microchip number")}

# Since decision 0360 a sheet with private details opens redacted: the private details the recording shows on it
# are left out until the detailed button is pressed (tests/test_export_sheet_choice_0360.py). Nothing else changes.
SHEET_REDACTED_SINCE = {"people/emergency_medical": {"people__important_info.detail"},
                        "pets/pets": {"pets__pets.microchip"}}  # private since decision 0409


def since(listed: str) -> set:
    return {PRIVATE_SINCE[listed][0]} if listed in PRIVATE_SINCE else set()


def keys_for(registry: dict) -> dict:
    """The kinds of key tried: (access, parts, lists, yeses)."""
    parts = sorted({i.module.name for i in registry.values()})
    # Which half is chosen by position, so a module added after the recording is left out of the halving, or every
    # module after it in the alphabet would swap halves (0403).
    recorded = {n.partition("__")[0] for n in json.loads(RECORDED.read_text(encoding="utf-8"))["details"]} \
        if RECORDED.exists() else set(parts)
    half = [p for p in parts if p in recorded][::2]
    return {"every part": ("suggest", parts, None, ()),
            "every part, both yeses": ("suggest", parts, None, ("health", "access_hints")),
            "look only, health": ("read", parts, None, ("health",)),
            "half the parts, every other list": ("suggest", half, [n for n in sorted(registry) if n.partition("__")[0]
                                                                   in half][::2], ("access_hints",))}


class Household:
    """One example household, open in the app, with every kind of key made for it."""

    def __init__(self, test: TempDirTestCase, name: str):
        self.data = test.tmp / name
        load_example.load(name, self.data, today=DAY)
        report = startup.prepare(self.data, ROOT / "modules")
        self.app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        self.app.config.update(PORT=PORT, HELPER_REQUESTS_PER_MINUTE=10 ** 6)
        self.conn = db.connect(self.data / "dashboard.db")
        test.addCleanup(self.conn.close)
        on = settings.enabled_modules(self.conn)
        self.registry = records.build_registry([m for m in report.loaded if m.name in on])
        self.loaded = report.loaded
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.keys = {}
        for kind, (access, parts, lists, yeses) in keys_for(self.registry).items():
            helper, key = helpers.issue(self.conn, self.data, kind, access, parts, lists)
            for yes in yeses:
                helpers.set_yes(self.conn, helper.id, yes, True)
            self.keys[kind] = (helper.id, key)

    def api(self, kind: str, path: str) -> dict:
        return self.client.get("/api/v1/" + path, base_url=BASE,
                               headers={"Authorization": "Bearer " + self.keys[kind][1]}).get_json()

    def key_answers(self, test: TempDirTestCase, kind: str) -> dict:
        """{list this key is given: the details held back from it}, read from the API; every record it is sent must
        hold exactly the details the list's own description names."""
        found = {}
        for spec in self.api(kind, "tables")["tables"]:
            name, given = spec["table"], {c["name"] for c in spec["columns"]}
            for record in self.api(kind, f"tables/{name}/records?limit=20")["records"]:
                test.assertEqual(set(record["values"]), given, f"{kind}: {name}")
            found[name] = " ".join(sorted(set(self.registry[name].table.columns) - given))
        for name in set(self.registry) - set(found):
            test.assertEqual(self.api(kind, f"tables/{name}/records").get("error"), "not_found", name)
        return found

    def export_answers(self, include_health: bool) -> dict:
        """{file: its headings} for the spreadsheet export."""
        data = export.build(self.conn, self.registry, "0", include_health=include_health)
        found = {}
        with zipfile.ZipFile(io.BytesIO(data)) as files:
            for name in files.namelist():
                if name.endswith(".csv"):
                    found[name] = next(csv.reader(io.StringIO(files.read(name).decode("utf-8-sig"))), [])
        return found

    def sheet_answers(self) -> dict:
        """{sheet: the private details whose own words are printed on it}. A payee who is also in People counts too."""
        words = {}
        for name, info in self.registry.items():
            for column in info.table.columns.values():
                if column.sensitive and column.type in ("text", "longtext"):
                    words[f"{name}.{column.name}"] = [r[0] for r in self.conn.execute(
                        f"SELECT {column.name} FROM {name} WHERE deleted_at IS NULL AND length({column.name}) > 8")]
        found = {}
        for module in self.loaded:
            for sheet in module.sheets:
                path = f"/sheet/{module.name}/{sheet['name']}"
                page = self.client.get(path, base_url=BASE).get_data(as_text=True)
                token = re.search(r'method="post" action="/sheet/[^>]*>\s*<input type="hidden" name="_csrf" value="([^"]+)"', page)
                if token:  # a sheet with private details opens only by its button
                    # decision 0360: the sheet opens redacted unless the detailed button is pressed and confirmed
                    page = self.client.post(path, base_url=BASE, headers={"Origin": BASE},
                                            data={"_csrf": token.group(1)}).get_data(as_text=True)
                text = re.sub(r"\s+", " ", page)
                found[f"{module.name}/{sheet['name']}"] = sorted(
                    detail for detail, values in words.items() if any(re.sub(r"\s+", " ", v) in text for v in values))
        return found

    def answers(self, test: TempDirTestCase) -> dict:
        return {"keys": {kind: self.key_answers(test, kind) for kind in self.keys},
                "export": {"without health lists": self.export_answers(False), "with health lists": self.export_answers(True)},
                "sheets": self.sheet_answers()}


class SameAnswersTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, DAY)

    def test_the_only_answers_meant_to_change_are_the_named_prices_and_costs(self):
        """What was recorded gave each of these to some key and in some export, so none is named here for nothing."""
        recorded = json.loads(RECORDED.read_text(encoding="utf-8"))
        for listed, (detail, heading) in PRIVATE_SINCE.items():
            self.assertIn(heading, recorded["headings"][f"{listed}.csv"])
            self.assertTrue(any(listed in lists and detail not in lists[listed].split() for h in recorded["households"].values()
                                for lists in h["keys"].values()), listed)

    def test_every_key_export_and_sheet_gives_each_example_household_what_it_gave_before(self):
        recorded = json.loads(RECORDED.read_text(encoding="utf-8"))
        known = {name: set(details.split()) for name, details in recorded["details"].items()}
        for name in EXAMPLE_HOUSEHOLDS:
            if name not in recorded["households"]:
                continue  # an example made after the recording
            with self.subTest(name):
                was, now = recorded["households"][name], Household(self, name).answers(self)
                for kind, lists in was["keys"].items():
                    self.assertEqual({n for n in now["keys"][kind] if n in known}, set(lists), kind)
                    for listed, held in lists.items():
                        self.assertEqual(set(now["keys"][kind][listed].split()) & known[listed], set(held.split()) | since(listed),
                                         f"{kind}: {listed}")
                for which, files in was["export"].items():
                    for file in files:
                        self.assertIn(file, now["export"][which], which)
                        private_now = {PRIVATE_SINCE[n][1] for n in PRIVATE_SINCE if file == f"{n}.csv"}
                        self.assertLessEqual(set(recorded["headings"][file]) - private_now, set(now["export"][which][file]), file)
                        self.assertFalse(private_now & set(now["export"][which][file]), file)
                    private = {f"{n}.csv" for n in known} - set(files)
                    self.assertFalse(private & set(now["export"][which]), which)
                for sheet, details in was["sheets"].items():
                    self.assertEqual({d for d in now["sheets"][sheet]
                                      if d.partition(".")[2] in known.get(d.partition(".")[0], ())}, set(details) - SHEET_REDACTED_SINCE.get(sheet, set()), sheet)


class Recorder(TempDirTestCase):
    """Not a test: writes connection_answers.json."""

    def record(self):
        self.setUp()
        try:
            freeze_today(self, DAY)
            households, details, headings = {}, {}, {}
            for name in EXAMPLE_HOUSEHOLDS:
                household = Household(self, name)
                found = households[name] = household.answers(self)
                for which, files in found["export"].items():
                    for file, row in files.items():
                        self.assertEqual(headings.setdefault(file, row), row, f"{name}: {file}")
                    found["export"][which] = sorted(files)
                for listed, info in records.build_registry(household.loaded).items():
                    details[listed] = " ".join(sorted(info.table.columns))
            RECORDED.write_text(json.dumps({"details": details, "headings": headings, "households": households},
                                           indent=0, sort_keys=True) + "\n", encoding="utf-8")
        finally:
            self.tearDown()
            self.doCleanups()


if __name__ == "__main__" and "--record" in sys.argv:
    Recorder("record").record()
