"""Shared helpers for tests: temporary folders and made-up (synthetic) modules."""
import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
# Every made-up household in examples/households, so a test that loops over them covers a new one (decision 0192).
EXAMPLE_HOUSEHOLDS = tuple(sorted(p.stem for p in (ROOT / "examples" / "households").glob("*.toml")))
for extra in (ROOT / "src", ROOT / "tools"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

def main_part(page: str) -> str:
    """A page's own content: what is in <main>, without the shared top line, menu, styles and footer (decision 0374)."""
    return page.split("<main>", 1)[1].split("</main>", 1)[0]


DEMO_MODULE = '''name = "demo"
title = "Demo"
version = "1.0.0"
description = "A made-up module for tests."
core_api = "1"
kind = "declarative"
requires = []
outbound_hosts = []
'''

DEMO_TABLES = '''[tables.owners]
title = "Owners"
columns.name = { type = "text", required = true }

[tables.things]
title = "Things"
columns.name = { type = "text", required = true }
columns.kind = { type = "choice", choices = ["tool", "food", { key = "first_aid", label = "First aid" }] }
columns.owner = { type = "link", to = "owners", on_delete = "restrict" }
columns.quantity = { type = "measure", unit = "kg", min = 0 }
columns.bought = { type = "date" }
columns.helpers = { type = "links", to = "owners" }
'''

DEMO_LABELS = '''[tables.things]
title = "Things we keep"
form = ["name", "kind", "quantity"]
columns.quantity = { label = "How much", help = "In kilograms" }
'''


def before_sync(conn) -> None:
    """Undo what core step 35 made (decision 0381), for tests that turn a data file into an older one."""
    for table in ("peers", "base", "unconfirmed", "choices"):  # core 0035 (decision 0381)
        conn.execute(f"DROP TABLE IF EXISTS core__sync_{table}")
    for table in ("unit_conversions", "list_offers", "shares_put_away"):  # core 0036 (decision 0383), made after 0035
        conn.execute(f"DROP TABLE IF EXISTS core__{table}")
    conn.execute("DROP TABLE IF EXISTS core__sample_sends")  # core 0038 (decision 0411)
    if "filters" in {r[1] for r in conn.execute("PRAGMA table_info(core__list_views)")}:  # core 0037 (decision 0394)
        conn.execute("ALTER TABLE core__list_views DROP COLUMN filters")


def before_connections(conn) -> None:
    """Take a data file back to core step 24, before decisions 0351 to 0353: undoes what core steps 25 and later made.
    For tests that turn a data file into an older one. The steps' own rows are left to the caller."""
    for table in ("core__passwords", "core__password_log",  # core 0030 and 0031 (decisions 0367 and 0368)
                  "core__connection_sensitive", "core__connection_crossings_sensitive"):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    before_sync(conn)
    for table in ("core__list_views", "core__list_shares", "core__list_owners", "core__group_members", "core__groups"):  # core 0032 to 0034 (0375, 0378, 0380)
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute("ALTER TABLE core__connections DROP COLUMN owner_uid")
    conn.execute("DROP TABLE IF EXISTS core__sensitive_marks")  # core 0027 (decision 0351)
    conn.execute("DROP TABLE IF EXISTS core__connection_crossings")  # core 0029 (decision 0353)
    conn.execute("DROP VIEW IF EXISTS core__helpers")  # core 0028 (decision 0352): connections back to helpers
    conn.execute("ALTER TABLE core__connections ADD COLUMN lists TEXT")
    conn.execute("UPDATE core__connections SET lists = (SELECT json_group_array(list_name) FROM core__connection_lists "
                 "WHERE connection_id = core__connections.id) WHERE every_list = 0")
    conn.execute("DROP TABLE core__connection_lists")
    for column in ("kind", "every_list"):
        conn.execute(f"ALTER TABLE core__connections DROP COLUMN {column}")
    conn.execute("ALTER TABLE core__connections RENAME TO core__helpers")
    conn.execute("DELETE FROM core__settings WHERE key = 'connections.earlier_ticks'")  # a start-up step (decision 0372)


def tool_data(result: dict) -> dict:
    """The data in a connector tool's result: the JSON after its plain words, sent once as text (decision 0414)."""
    return json.loads(result["content"][0]["text"].partition("\n\n")[2] or "{}")


def stock_before_food_kinds(folder: Path) -> None:
    """Make a copy of the Stock module as it was before decision 0406: no finer food categories, no migration 0012."""
    (folder / "migrations" / "0012_food_kinds.sql").unlink()
    text = (folder / "tables.toml").read_text(encoding="utf-8")
    text = re.sub(r"(?ms)^columns\.food_(group|type) = .*?\] \}\n", "", text)
    (folder / "tables.toml").write_text(text, encoding="utf-8")
    labels = (folder / "labels.toml").read_text(encoding="utf-8")
    labels = re.sub(r"(?m)^columns\.food_(group|type) = .*\n", "", labels)
    labels = labels.replace('"food_group", "food_type", ', "")
    (folder / "labels.toml").write_text(labels, encoding="utf-8")


def stock_before_on_order(folder: Path) -> None:
    """Make a copy of the Stock module as it was before decision 0324: no On order list and no migration 0011. For
    tests that start a household on an older Stock."""
    stock_before_food_kinds(folder)  # the finer food categories (0406) came after On order
    (folder / "migrations" / "0011_on_order.sql").unlink()
    text = (folder / "tables.toml").read_text(encoding="utf-8")
    text = text[:text.index("[tables.orders]")] + text[text.index("[tables.connections]"):]
    text = text.replace('kept_on = ["lots", "movements", "orders"]', 'kept_on = ["lots", "movements"]')
    (folder / "tables.toml").write_text(text, encoding="utf-8")
    labels = (folder / "labels.toml").read_text(encoding="utf-8")
    labels = labels[:labels.index("# On order (decision 0324)")] + labels[labels.index("[tables.connections]"):]
    (folder / "labels.toml").write_text(labels, encoding="utf-8")


def stock_before_unit_history(folder: Path) -> None:
    """Make a copy of the Stock module as it was before decision 0163: no saved unit on batches or stock in and
    out, no Change unit, and no migration 0010. For tests that start a household on an older Stock."""
    stock_before_on_order(folder)  # On order (0324) came after the saved unit
    (folder / "migrations" / "0010_unit_kept_with_amounts.sql").unlink()
    text = (folder / "tables.toml").read_text(encoding="utf-8")
    start, end = text.index("# Change unit (decision 0163)"), text.index("[tables.items.watch]")
    text = text[:start] + text[end:]
    start, end = text.index("# Used per week or month (decision 0258)"), text.index("# Month by month (decision 0185)")
    text = text[:start] + text[end:]  # Used per week reads the saved unit, so it came after it
    for comment in ("# The item's unit when this batch was saved, filled in by the program (decision 0163).\n",
                    "# The item's unit when this was saved, filled in by the program and never changed "
                    "(decision 0163).\n"):
        text = text.replace(comment + 'columns.unit = { type = "text" }\n', "")
    text = text.replace("[ {unit}]", "[ {item.unit}]")
    (folder / "tables.toml").write_text(text, encoding="utf-8")
    labels = (folder / "labels.toml").read_text(encoding="utf-8")
    labels = labels.replace('"amount", "unit", "lot"', '"amount", "lot"')
    labels = "\n".join(line for line in labels.splitlines()
                       if not line.startswith(('columns.unit = { label = "Unit", help = "The item\'s unit, kept',
                                               'columns.unit = { label = "Unit", help = "The item\'s unit when')))
    (folder / "labels.toml").write_text(labels + "\n", encoding="utf-8")


def pets_before_0385(folder: Path) -> None:
    """Make a copy of the Pets module as it was before decision 0385: no plan start, nothing kept on a dose.
    For tests that start a household on an older Pets."""
    (folder / "migrations" / "0007_plan_apart_from_doses.sql").unlink()
    path = folder / "tables.toml"
    text = path.read_text(encoding="utf-8")
    start, end = text.index("[[tables.treatments.confirm]]"), text.index("# Record it given (decision 0163)")
    text = text[:start] + text[end:]
    text = re.sub(r'(?m)^(columns\.plan_from|columns\.what|keeps) = .*\n', "", text)
    given = text.index("[tables.given]")
    text = text[:given] + text[given:].replace('columns.dose = { type = "text" }\n', "", 1)
    text = text.replace('"given_on", "dose", "notes"', '"given_on", "notes"').replace('words = "{what}"', 'words = "{treatment}"')
    text = re.sub(r' dose = "Leave blank[^"]*",', "", text)
    path.write_text(text, encoding="utf-8")
    labels = folder / "labels.toml"
    text = labels.read_text(encoding="utf-8").replace('"plan_from", ', "").replace('"given_on", "dose", "notes"', '"given_on", "notes"')
    text = text.replace('"given_on", "what", "dose", ', '"given_on", ')
    text = re.sub(r'(?m)^columns\.(plan_from|what|dose) = .*\n', "", text)
    labels.write_text(text, encoding="utf-8")
    sheets = folder / "sheets.toml"
    sheets.write_text(sheets.read_text(encoding="utf-8").replace('"plan_from", ', ""), encoding="utf-8")


def freeze_today(test: unittest.TestCase, day: date | None = None) -> date:
    """Fix "today" for one test, so the app and the test cannot disagree if midnight passes mid-run.

    The day is `day`, else the real date, read once (a test file whose `TODAY` was read when it loaded passes
    that, so the whole file shares one day). Every `date` name in the dashboard modules and in the test file then answers `date.today()`
    with that one day; everything else about `date` is unchanged. Calling it again in the same test fixes another day. Undone when the test ends."""
    module = sys.modules[type(test).__module__]
    if day is None:
        day = date.today()

    class Real(type(date)):  # a plain date still counts as a date in isinstance checks
        def __instancecheck__(cls, obj):
            return isinstance(obj, date)

    class FrozenDate(date, metaclass=Real):
        frozen = True

        @classmethod
        def today(cls):
            return day

    for owner in [module] + [m for name, m in list(sys.modules.items()) if name.startswith("dashboard") or name == "load_example"]:
        now = getattr(owner, "date", None)
        if now is date or getattr(now, "frozen", False):  # a day fixed earlier in setUp is replaced
            patcher = mock.patch.object(owner, "date", FrozenDate)
            patcher.start()
            test.addCleanup(patcher.stop)
    return day


def show_every_part(test: unittest.TestCase) -> None:
    """Start this test's household at Advanced, so nothing is left out unless the test asks (decision 0379).
    tests/test_detail_levels_0379.py puts the real start, Standard, back."""
    patcher = mock.patch("dashboard.core.detail_levels.DEFAULT", "advanced")
    patcher.start()
    test.addCleanup(patcher.stop)


PETS_OFF = frozenset({"pets", "pet_feeding", "pet_treatment_plan"})  # they start off until chosen (decision 0385)


def pets_chosen(test: unittest.TestCase) -> None:
    """Start this test's household with the pet modules chosen, as they were before decision 0385, so tests about pets
    need not switch them on. tests/test_pets_plan_0385.py puts the real start, off, back."""
    from dashboard.core import modules
    load = modules.load_module

    def chosen(*args, **kwargs):
        module = load(*args, **kwargs)
        if module.name in PETS_OFF:
            module.starts_on = True
        return module

    patcher = mock.patch.object(modules, "load_module", chosen)
    patcher.start()
    test.addCleanup(patcher.stop)


class TempDirTestCase(unittest.TestCase):
    """A test with its own temporary folder, removed afterwards, and a fixed "today" (see freeze_today)."""

    def setUp(self):
        freeze_today(self)
        show_every_part(self)
        pets_chosen(self)
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        # Clean-ups run last-registered-first, so anything a test opens later
        # (database connections) is closed before the folder is removed.
        # Windows cannot delete a file that is still open.
        self.addCleanup(self._tmp.cleanup)

    def write(self, relative: str, text: str) -> Path:
        path = self.tmp / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def make_module(self, name="demo", module=DEMO_MODULE, tables=DEMO_TABLES, labels=DEMO_LABELS,
                    root="modules") -> Path:
        folder = self.tmp / root / name
        self.write(f"{root}/{name}/module.toml", module.replace('name = "demo"', f'name = "{name}"'))
        self.write(f"{root}/{name}/tables.toml", tables)
        if labels is not None:
            self.write(f"{root}/{name}/labels.toml", labels)
        return folder


AS_BEFORE_0306 = "2026-12-01T00:00:00+00:00"  # the time on the choices share_as_before_0306 writes
# How many sharing choices a test itself saved, leaving out those share_as_before_0306 wrote.
CHOSEN_0306 = f"SELECT COUNT(*) FROM core__sharing_choices WHERE updated_at != '{AS_BEFORE_0306}'"


def share_as_before_0306(conn, loaded) -> None:
    """Answer Shared, with no history line, every list that started Shared before decision 0306 (each list its
    module lets travel, except health lists, which still ask). For tests about what a shared list writes for another
    computer; a choice already saved is kept."""
    from dashboard.core import records, sync_sharing
    registry = records.build_registry(loaded)
    conn.executemany(f"INSERT OR IGNORE INTO {sync_sharing.TABLE} (table_name, column_name, choice, updated_at) "
                     f"VALUES (?, '', 'shared', '{AS_BEFORE_0306}')",
                     [(name,) for name, info in registry.items()
                      if sync_sharing.list_default(info) == sync_sharing.ASK and not info.table.health])
    conn.commit()
