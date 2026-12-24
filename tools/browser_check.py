"""Click through the real dashboard in Chromium (setup, Set up my home, dates, stock in, stocktake, Mark returned, Mark done, a sold item put back to Owned at 320px, Things to do with This week at a glance on Home, spreadsheet import with its unused column named at 320px, Review keys and buttons, bringing in a typed receipt at 320px, the Shopping list filled, ticked and brought in at 320px, readiness questions, Think it through drills, charts, the way-out sketch, pet feeding at 320px, calendars, weight trends, arranging a pet page, building, opening at 320px and deleting one of My views with running costs month by month shown at 320px, arranging Home, bars over time and the timeline at 320px, food and weight at 320px with "Do you know why?" answered and undone, a pet weight line on Needs attention stopped and undone at 320px, Month by month at 320px with a month said complete, taken back and undone, its How worked out list and its printable view on one A4 and one Letter page, a 320px width sweep of the main pages and the seasonal checklists, Change unit, the backup list and a backup's preview in all three households, medicine doses at 320px, a medicine plan beside them on the Dose calendar at 320px, adding a visit from a person's page at 320px, bringing in earlier doses with Undo, bringing in a bank file into Money with Undo, the Money plan at 320px and printed on one A4 and one Letter page, undoing and linking money back to a purchase at 320px, a year in Money and its tax time list at 320px, a helper's suggested change on Review at 320px with Undo, food put out taken from Stock when pressed at 320px with Undo, Site plans' short first form at 320px, the Home inventory sheet at 320px, the Grab list sheet at 320px, the emergency sheet with its country pack number on one printed page in all three households, how much each detail level shows at 320px, vehicle running log, fuel and distance at 320px with a month taken back and checked again, Bills and a moved car insurance reminder, Utilities with Our home off, private details, closing), read every page it opened for accessibility in the light and dark colours (names, pictures, links, headings, contrast, target size and focus, decision 0201), Tab through the key journeys, read a page of each kind with forced colours and at 200% and 400% zoom with wider text spacing, and check the message after every form sent (decision 0204), and fail loudly."""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

import a11y  # noqa: E402
import load_example  # noqa: E402
from make_screenshots import wizard_steps  # noqa: E402
from dashboard.core import db, detail_levels, helpers, modules, proposals, proposals_change, records  # noqa: E402
from dashboard.web import help_page  # noqa: E402

DRIVER = ROOT / "tools" / "browser_check.js"
TIME_LIMIT = 120  # seconds for one browser run; the whole check normally takes about 20

# The made-up records each run relies on (examples/households). Change these if the examples change.
AU = {"household": "smith", "locale": "en-AU", "timezone": "Australia/Sydney",
      "dates": {"item": "Browser check tins", "typed": "20/05/27", "words": "20 May 2027",
                "wrongOrder": "05/20/27", "hint": "Use DD/MM/YY"},
      "stock": {"item": "Kidney beans", "batches": 2, "blankAdds": "Start a new batch",
                "blankTakes": "Use the batch with the earliest use-by date"},
      "private": {"person": "Emily Smith", "secret": "Peanut allergy"},
      "loan": {"name": "Cordless drill, lent to Dave Wilson"},
      # Home inventory (decision 0175): the Smiths' three belongings, grouped by full place path, no serial or price.
      "inventory": {"count": "3 belongings", "path": "Kitchen › Pantry › Shelf 3", "item": "Stand mixer",
                    "private": ["DEMO-SMITH-LAPTOP-01", "Household paperwork folder"]},
      # Grab list (decision 0178): what the Smiths wrote, a private note and a private place never printed.
      "grab": {"count": "2 things", "heading": "Take first", "item": "First aid kit and medicines",
               "private": ["Invented private note: check the bag"]},
      "job": {"name": "Clean the gutters", "next": "20/05/27"},
      "collections": {"item": "Harbour crane set", "private": "19.00"},  # sold; its price is private (decision 0174)
      "routine": {"name": "Put the bins out"},  # late by three days: shown once as "Due since" (decision 0107)
      # A made-up spreadsheet: a byte order mark, CRLF, a quoted note with a comma and a line break, a bad date.
      "csv": {"file": "browser-check.csv", "ready": 2, "fixing": 1, "item": "Browser import rice",
              "note": "Top shelf, left\nbehind the flour",
              "text": "\ufeffName,Keep at least,Use by,Notes,Colour\r\nBrowser import rice,2,20/05/27,\"Top shelf, left\r\n"
                      "behind the flour\",white\r\nBrowser import oats,1,,,tan\r\nBrowser import salt,1,31/02/27,,\r\n"},
      "questions": {"id": "medical-kit-location", "table": "medical__kits"},
      "charts": {"pet": "Rex", "dots": 3},  # the first charts (decision 0109): Rex has three weigh-ins
      # My views (decision 0155): a view of Rex's weigh-ins and a table of the pets' treatments, then deleted.
      "myViews": {"name": "Browser check view", "pet": "Rex", "chart": "pets__weigh_ins", "table": "pets__treatments",
                  "columns": ["name", "next_due"],
                  # Decision 0187: the Family car's running costs month by month, 12 rows after Show at 320px.
                  "costs": {"source": "costs:money__transactions:vehicle", "subject": "Family car", "months": 12}},
      # Money plans (decision 0154): the Smiths plan 600.00 a month for Groceries, hidden until Show at 320px.
      "moneyPlan": {"name": "Groceries", "planned": "600.00 AUD"},
      # The way-out sketch (decision 0118): the Smiths' upstairs bedroom, with the warnings every version carries.
      "exit": {"room": "Main bedroom", "words": ["Practice aid only.", "call 000", "Only one way out recorded"]},
      # Pet feeding log (decision 0110): Rex's last bowl was 120 g yesterday, so Add food shows 120 g to check.
      "feeding": {"pet": "Rex", "amount": "120", "unit": "g", "after": "Recorded today: 120 g put out"},
      # Calendars and trends (decision 0119): after Add food, today's cell says it in words, at 320px.
      "calendar": {"pet": "Rex", "today": "today: 1 feeding recorded"},
      # Food and weight (decision 0151): Whiskers has months of feedings, checked weeks and weigh-ins; the change
      # in them is asked about with "Do you know why?" (decision 0171).
      "compare": {"pet": "Whiskers"},
      # Tell me if the weight goes below (decision 0183): Whiskers' latest weigh-in is under the 5 kg her household chose.
      "weightWatch": {"pet": "Whiskers", "below": "5"},
      # Vehicle running log (decision 0111): the Family car's two readings in km, a lower one asks first.
      # Fuel and distance (decision 0197): the Family car's fills and readings, three months checked complete.
      "fuelDistance": {"vehicle": "Family car"},
      "running": {"vehicle": "Family car", "service": "Family car: Routine service", "last": "48,500 km",
                  "lower": "48000", "amount": "410.00", "readings": 15},  # 14 in the example (0197), and one added
      # Think it through (decision 0108): the pipe drill offers the Smiths' water main at step 2.
      "drills": {"scenario": "pipe-in-wall", "number": "000", "record": "Water main", "steps": 4,
                 "words": "Browser check: made-up words about the spare key"},
      # A made-up helper's receipt on Review: a new item with its Stock in (one group), a Stock in on its own,
      # and a line the helper could not match, which the person turns into a Stock in (decision 0105).
      "review": {"helper": "Browser check helper", "item": "Browser check lentils", "existing": "Kidney beans",
                 "rows": 3, "line": "BRWSR TOM 400G 1 @ 1.50", "hint": "1"},
      # Bring in a receipt (decision 0170): an invented receipt typed at 320px, with a test card number and an
      # approval line that must never reach the page, one line matched by name and one left for Review.
      "receiptIntake": {"shop": "Browser check shop", "existing": "Kidney beans", "amount": "2", "leftOut": 3,
                        "card": "4111 1111 1111 1111", "approval": "APPROVED 246810",
                        "text": "Kidney beans 400g x2 2.40\nBrowser check crackers 1.99\nVISA 4111 1111 1111 1111\n"
                                "APPROVED 246810\nTOTAL 4.39\n"},
      # The Shopping list (decision 0177): an item the Smiths keep below its minimum, in its own unit.
      "shopping": {"low": "Baked beans", "unit": "tins"}}
US = {"household": "garcia", "locale": "en-US", "timezone": "America/Los_Angeles",
      "dates": {"item": "Browser check tins", "typed": "05/20/27", "words": "May 20, 2027",
                "wrongOrder": "20/05/27", "hint": "Use MM/DD/YY"},
      # Bills and insurance (decision 0117): the Garcias' Auto insurance stays in Vehicles until they choose.
      "bills": {"title": "Vehicle insurance already in Vehicles", "earlier": "Household car: Auto insurance",
                "name": "Auto insurance",
                "done": "Moved Auto insurance to Bills and insurance. One reminder is active there"},
      # Optional links (decision 0115): switch Our home off in Settings, the Garcias' meter link is kept unseen.
      "optional": {"service": "Apartment electricity", "meter": "Apartment electricity meter",
                   "kept": "Meter link saved; switch on Our home to see it.",
                   "keptHelp": "A meter link is saved. Switch on Our home to see or change it.",
                   "offHelp": "Meter places are available if you switch on Our home. You can save this service without one."},
      # Medicine doses (decision 0120): Rosa's one medication detail, hidden until Show; a second dose asks first.
      "doses": {"person": "Rosa Garcia", "secret": "Metformin",
                "repeat": "A dose of this medicine is already recorded for this person near this time.",
                "keep": "Keep this as another dose"},
      # Bring in earlier entries (decision 0137): an old tracker says only "Metformin", so Rosa's medicine is chosen.
      # Doctor and other visits (decision 0181): Add a visit from Rosa's page, Rosa already chosen, the reason hidden.
      "visits": {"person": "Rosa Garcia", "button": "Add a visit", "reason": "Browser check sore knee"},
      "bringIn": {"person": "Rosa Garcia", "secret": "Metformin 500 mg", "typed": "Metformin",
                  "text": "Date,Time,Given to,Medicine,Amount,Unit\n02/13/26,8:00 am,Rosa Garcia,Metformin,1,tablet\n,8:00 pm,Rosa Garcia,Metformin,1,tablet\n"},
      # Record pages read first on a wide grid (decision 0148): Luna's latest weight and its change in the summary.
      # Decision 0168: Luna's treatment due today is fully on the first 320x640 screen.
      "grid": {"pet": "Luna", "weight": "3.8 kg on", "change": "(down 0.3 kg)", "breed": "Siamese mix (checked)",
               "dueToday": "Kidney support tablets: due today"},
      # Arrange Home (decision 0153): Needs attention moved earlier and widened, the first card hidden, put back.
      "arrangeHome": True,
      # A helper's suggested change (decision 0173): keep at least 10 cans of Black beans instead of 6.
      "change": {"helper": "Browser check helper", "item": "Black beans", "table": "Stock items",
                 "field": "Keep at least", "was": "6", "suggested": "10"},
      # Taken from Stock (decision 0182): the Garcias chose that Example cat food comes from a Stock item counted
      # in pouches, so 1 pouch put out for Luna asks first, is taken when pressed and goes back with Undo.
      "foodFromStock": {"item": "Example cat food pouches", "food": "Example cat food", "amount": "1",
                        "unit": "pouch", "question": "Take 1 pouch off Example cat food pouches in Stock?",
                        "taken": "1 pouch taken off Example cat food pouches (11 pouches left).",
                        "undone": "You put 1 pouch back in Example cat food pouches in Stock (Undo)."}}
UK = {"household": "taylor", "locale": "en-GB", "timezone": "Europe/London",
      "dates": {"item": "Browser check tins", "typed": "20/05/27", "words": "20 May 2027",
                "wrongOrder": "05/20/27", "hint": "Use DD/MM/YY"}}
AU_YEARS = {"household": "nguyen", "locale": "en-AU", "timezone": "Australia/Sydney",
            "dates": {"item": "Browser check tins", "typed": "20/05/27", "words": "20 May 2027",
                      "wrongOrder": "05/20/27", "hint": "Use DD/MM/YY"}}


class CheckFailed(Exception):
    """A step in the browser did not work; the message says which, in plain words."""


def unavailable() -> str | None:
    """Why the check cannot run on this computer (no Node, Playwright or Chromium), or None if it can."""
    if not shutil.which("node"):
        return "Node.js is not installed."
    probe = ("const fs=require('fs');let p;try{p=require('playwright')}catch(e){console.log('no-playwright');"
             "process.exit(0)}console.log(fs.existsSync(p.chromium.executablePath())?'ready':'no-chromium')")
    try:
        found = subprocess.run(["node", "-e", probe], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return "Node.js did not answer."
    if found == "no-playwright":
        return "The Playwright package for Node.js is not installed."
    if found != "ready":
        return "Playwright's Chromium is not installed (npx playwright install chromium)."
    return None


def server_env(work: Path) -> dict:
    """The server's settings: our code, and a throwaway home so no backup lands in the real one."""
    home = work / "home"
    home.mkdir(exist_ok=True)
    return dict(os.environ, PYTHONPATH=str(ROOT / "src"), HOME=str(home), USERPROFILE=str(home),
                LOCALAPPDATA=str(home / "AppData" / "Local"))


def start_server(data_dir: Path, env: dict) -> tuple[subprocess.Popen, str, str]:
    """Start the real program on a data folder; return it, its address and the launch link's path."""
    log = data_dir.parent / "server.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "wb") as out:  # a file, not a pipe, so a chatty server can never fill it and stall
        process = subprocess.Popen([sys.executable, "-m", "dashboard", "--data", str(data_dir), "--no-browser"],
                                   cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
    state = data_dir / "run" / "dashboard.json"
    for _ in range(300):
        if state.exists():
            try:
                run = json.loads(state.read_text(encoding="utf-8"))
            except ValueError:  # still being written
                time.sleep(0.05)
                continue
            return process, f"http://127.0.0.1:{run['port']}", f"/?key={run['session']}"
        if process.poll() is not None:
            break
        time.sleep(0.1)
    process.kill()
    raise CheckFailed("The dashboard did not start:\n" + log.read_text(errors="replace")[-1500:])


def stop_server(process: subprocess.Popen, closed: bool) -> None:
    """After "Save and exit" the program must stop by itself; otherwise it is stopped here."""
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        if closed:
            raise CheckFailed("The program was still running 20 seconds after Save and exit.") from None


def drive(plan: dict, work: Path, phase: str) -> list[str]:
    """Run one browser phase; return its "ok ..." lines, or raise CheckFailed with the browser's words."""
    path = work / f"{plan['locale']}-{phase}.json"
    path.write_text(json.dumps(dict(plan, phase=phase)), encoding="utf-8")
    try:
        result = subprocess.run(["node", str(DRIVER), str(path)], cwd=ROOT, capture_output=True, text=True,
                                timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        raise CheckFailed(f"The browser ({plan['locale']}, {phase}) took more than {TIME_LIMIT} seconds.") from None
    lines = result.stdout.splitlines()
    if result.returncode != 0:
        said = "\n".join(line for line in lines if not line.startswith(("ok ", "a11y "))) or result.stderr.strip()[-1500:]
        raise CheckFailed(f"In the browser ({plan['locale']}): " + said.removeprefix("FAILED: "))
    pages = [json.loads(line.removeprefix("a11y ")) for line in lines if line.startswith("a11y ")]
    failures = a11y.report(pages)
    if failures:
        raise CheckFailed(f"Accessibility problems ({plan['locale']}, {phase}; decision 0201):\n  " + "\n  ".join(failures))
    done = [line for line in lines if line.startswith("ok ")]
    if pages:
        count = lambda key: sum(1 for p in pages if key in p)  # noqa: E731
        done.append(f"ok {plan['locale']} {phase}: {count('light')} pages read for accessibility in the light and dark colours, "
                    f"{count('keyboard')} with the Tab key, {count('forced')} with forced colours, {count('zoom')} zoomed with "
                    f"wider text spacing and {count('sent')} after a form was sent, no problems")
    return done


def suggest_receipt(conn, registry: dict, data_dir: Path) -> None:
    """Put a made-up helper's receipt on Review, as a helper would send it, for the Review keys check."""
    r = AU["review"]
    existing = conn.execute("SELECT id FROM stock__items WHERE name = ?", (r["existing"],)).fetchone()[0]
    helper, _key = helpers.issue(conn, data_dir, r["helper"], "suggest", ["stock"])
    bought = {"reason": "bought", "amount": 2, "happened_on": "2026-11-20"}
    proposals.submit(conn, registry, helper, {"request_key": "browser-check", "why": "A made-up receipt", "entries": [
        {"table": "stock__items", "values": {"name": r["item"], "category": "pantry", "unit": "bags"}},
        {"table": "stock__movements", "values": dict(bought, item={"ref": 0})},
        {"table": "stock__movements", "values": dict(bought, item=existing)},
        {"kind": "unmatched_product_line", "source": {"line": r["line"], "price": "1.50"},
         "receipt_date": "2026-11-20", "quantity_hint": r["hint"], "unit_hint": "tin"}]})


def suggest_change(data_dir: Path) -> None:
    """Put a made-up helper's change to the Garcias' Black beans on Review, as a helper would send it (0173)."""
    c = US["change"]
    conn = db.connect(data_dir / "dashboard.db")
    try:
        found, _ = modules.discover(ROOT / "modules")
        registry = records.build_registry(found)
        item = conn.execute("SELECT id FROM stock__items WHERE name = ?", (c["item"],)).fetchone()[0]
        helper, _key = helpers.issue(conn, data_dir, c["helper"], "suggest", ["stock"])
        change = {"kind": "change", "table": "stock__items", "id": item,
                  "revision": proposals_change.revision(conn, "stock__items", item),
                  "set": {"minimum": int(c["suggested"])}}
        proposals.submit(conn, registry, helper, {"request_key": "browser-check-change", "why": "A made-up change",
                                                  "entries": [change]})
    finally:
        conn.close()


def food_from_stock(data_dir: Path) -> dict:
    """Give the Garcias a made-up Stock item counted in pouches, with 12 in, and choose it for Example cat food
    (decision 0182), as the household would on the item's page. Returns the browser step's plan."""
    s = US["foodFromStock"]
    conn = db.connect(data_dir / "dashboard.db")
    try:
        found, _ = modules.discover(ROOT / "modules")
        store = records.Records(conn, records.build_registry(found))
        item = store.create("stock__items", {"name": s["item"], "category": "pet", "unit": "pouches"})
        store.create("stock__movements", {"item": item, "reason": "bought", "amount": 12,
                                           "happened_on": (date.today() - timedelta(days=7)).isoformat()})
        store.create("pet_feeding__stock_foods", {"food": s["food"], "item": item})
        pet = conn.execute("SELECT id FROM pets__pets WHERE name = 'Luna'").fetchone()[0]
    finally:
        conn.close()
    return dict(s, pet=pet)


def outcomes_plan(today: date) -> dict:
    """Month by month (decision 0185): last month, typed day first as the Smiths do, said complete for Stock."""
    last = today.replace(day=1) - timedelta(days=1)
    return {"section": "m-stock--movements-thrown-away", "month": f"{last:%Y-%m}",
            "since": last.replace(day=1).strftime("%d/%m/%y"), "through": last.strftime("%d/%m/%y"),
            "notCounted": "Not counted yet: you haven't said every entry is in"}


def bank_file_plan(today: date) -> dict:
    """A made-up bank CSV for the Smiths' Everyday account (decision 0150): two rows dated this week, a test card
    number in one description and a BSB column, which must never reach the page."""
    day = lambda n: (today - timedelta(days=n)).strftime("%d/%m/%Y")  # noqa: E731
    card, bsb = "4111 1111 1111 1111", "062-000"
    return {"account": 1, "rows": 2, "card": card, "bsb": bsb, "payee": "BROWSER CHECK BAKERY",
            "text": f"Date,Description,Amount,BSB\n{day(3)},BROWSER CHECK BAKERY,-13.37,{bsb}\n"
                    f"{day(2)},BROWSER CHECK SHOP CARD {card},-7.31,{bsb}\n"}


def phone_pages(data_dir: Path) -> list[str]:
    """Pages the 320px sweep opens by address, besides those it finds from Home (decision 0165): Stock's Change unit
    page (decision 0163) for the first item that holds some, which no ordinary link reaches without a click, and the
    backup list with the preview of today's daily copy, which the program makes as it starts (decision 0186), and the
    seasonal checklists for the household's country (decision 0188), and the Help index with every Help page
    (decision 0189), and that item's page with one late order on it and the order's Received form (decision 0324),
    and Who sees each list and Groups (decision 0375), and What I share and Shared with me (decision 0378),
    and My own conversions and the sharing page with everything open (decision 0383)."""
    conn = db.connect(data_dir / "dashboard.db")
    try:
        row = conn.execute("SELECT item FROM stock__lots WHERE deleted_at IS NULL AND quantity > 0 "
                           "ORDER BY id LIMIT 1").fetchone()
        pet = conn.execute("SELECT pet FROM pets__weigh_ins WHERE deleted_at IS NULL GROUP BY pet "
                           "ORDER BY count(*) DESC, pet LIMIT 1").fetchone()
        order = None
        if row is not None:
            late = (date.today() - timedelta(days=3)).isoformat()
            order = conn.execute(
                "INSERT INTO stock__orders (created_at, updated_at, item, amount, unit, expected_on, supplier, notes, "
                "status) SELECT ?, ?, id, 6, unit, ?, 'Example wholesaler', 'Paid, not received', 'ordered' "
                "FROM stock__items WHERE id = ?", (late, late, late, row["item"])).lastrowid
            conn.commit()
    finally:
        conn.close()
    if row is None:
        raise CheckFailed("The example household has no Stock batch holding some, so Change unit can't be checked "
                          "at 320px. Add one to the example.")
    return [f"/t/stock__items/{row['item']}/unit", "/receipt",  # and Bring in a receipt (decision 0170)
            "/settings/backups", f"/settings/backups/data/daily-{date.today().isoformat()}.db", "/to-do/seasonal",
            "/settings/lists", "/settings/lists/stock__items", "/settings/groups",  # who sees each list (decision 0375)
            "/settings/shares", "/shared-with-me",  # limited sharing (decision 0378)
            "/settings/conversions", "/settings/sharing?all=1",  # My own conversions, and Show all (decision 0383)
            "/settings", "/settings/home", "/settings?q=backup",  # the tiles, the household form and a search (decision 0389)
            "/help", *(f"/help/{topic.slug}" for topic in help_page.TOPICS),
            "/analysis/scatter-plot",  # Scatter plot (decision 0339), and with a pet's weight against its food put out
            *([f"/analysis/scatter-plot?first=dots.pets__weigh_ins:{pet['pet']}&second=bars.pet_feeding__servings.food:{pet['pet']}&range=all"] if pet else []),
            f"/t/stock__items/{row['item']}", f"/t/stock__orders/{order}/received"]  # On order (decision 0324)


def money_back_plan(conn) -> dict:
    """The Smiths' one invented linked refund (decision 0161): its Money in and the Money out it is linked to."""
    row = conn.execute("SELECT money_in, money_out FROM money__money_back WHERE deleted_at IS NULL").fetchone()
    return {"moneyIn": row["money_in"], "moneyOut": row["money_out"], "amount": "6.80"}


def show_everything(conn) -> None:
    """Set the household to Advanced, for the runs that check parts Standard leaves out (decision 0379). The United
    Kingdom run stays at the real start, and checks the levels themselves."""
    detail_levels.choose_level(conn, None, "advanced")


def run_au(work: Path, executable: str | None) -> list[str]:
    """Australia: answer the setup wizard in the browser, add the Smiths' records, then check everything."""
    example = load_example.read(AU["household"])
    data_dir = work / "au" / "data"
    process, base, launch = start_server(data_dir, server_env(work))
    plan = {"base": base, "launch": launch, "locale": AU["locale"], "timezone": AU["timezone"],
            "executablePath": executable}
    closed = False
    try:
        done = drive(dict(plan, wizard=wizard_steps(example["setup"])), work, "setup")
        conn = db.connect(data_dir / "dashboard.db")
        try:
            found, _ = modules.discover(ROOT / "modules")
            registry = records.build_registry(found)
            load_example.load_records(conn, registry, example)
            show_everything(conn)
            whiskers = conn.execute("SELECT id FROM pets__pets WHERE name = ?", (AU["weightWatch"]["pet"],)).fetchone()
            records.Records(conn, registry).update("pets__pets", whiskers["id"], {
                "weight_below": AU["weightWatch"]["below"], "weight_watch_unit": "kg"})
            money_back = money_back_plan(conn)
            suggest_receipt(conn, registry, data_dir)
        finally:
            conn.close()
        done += drive(dict(plan, dates=AU["dates"], stock=AU["stock"], private=AU["private"], loan=AU["loan"], inventory=AU["inventory"], grab=AU["grab"],
                           job=AU["job"], collections=AU["collections"], routine=AU["routine"], csv=AU["csv"], review=AU["review"], questions=AU["questions"],
                           receiptIntake=AU["receiptIntake"], shopping=AU["shopping"],
                           emergencySheet={"number": "000", "formats": ["A4"]},
                           charts=AU["charts"], exit=AU["exit"], feeding=AU["feeding"], calendar=AU["calendar"],
                           compare=AU["compare"], weightWatch=AU["weightWatch"], outcomes=outcomes_plan(date.today()), drills=AU["drills"], myViews=AU["myViews"], widths=93,
                           widthPages=phone_pages(data_dir), bankFile=bank_file_plan(date.today()),
                           moneyPlan=AU["moneyPlan"], moneyBack=money_back,
                           moneyYear={"first": (date.today() - timedelta(days=400)).isoformat(),
                                      "last": date.today().isoformat()},
                           running=dict(AU["running"], at=date.today().isoformat() + "T10:00"),
                           fuelDistance=AU["fuelDistance"]), work,
                           "main")
        closed = True
    finally:
        stop_server(process, closed)
    return done


def run_us(work: Path, executable: str | None) -> list[str]:
    """United States: the Garcias, loaded directly, type and read dates month first."""
    data_dir = work / "us" / "data"
    load_example.load(US["household"], data_dir)
    with contextlib.closing(db.connect(data_dir / "dashboard.db")) as conn:
        show_everything(conn)
    suggest_change(data_dir)
    from_stock = food_from_stock(data_dir)
    pages = phone_pages(data_dir)
    process, base, launch = start_server(data_dir, server_env(work))
    closed = False
    try:
        done = drive({"base": base, "launch": launch, "locale": US["locale"], "timezone": US["timezone"],
                      "executablePath": executable, "dates": US["dates"], "optional": US["optional"],
                      "bills": US["bills"], "doses": US["doses"], "visits": US["visits"], "bringIn": US["bringIn"], "grid": US["grid"],
                      "arrangeHome": US["arrangeHome"], "sitePlans": True, "change": US["change"],
                      "foodFromStock": from_stock, "widths": 93, "widthPages": pages,
                      "emergencySheet": {"number": "911", "formats": ["Letter"]}}, work, "main")
        closed = True
    finally:
        stop_server(process, closed)
    return done


def run_uk(work: Path, executable: str | None) -> list[str]:
    """United Kingdom: the Taylors, loaded directly; only the 320px width sweep (decision 0127)."""
    data_dir = work / "uk" / "data"
    load_example.load(UK["household"], data_dir)
    pages = phone_pages(data_dir)
    process, base, launch = start_server(data_dir, server_env(work))
    closed = False
    try:
        done = drive({"base": base, "launch": launch, "locale": UK["locale"], "timezone": UK["timezone"],
                      "executablePath": executable, "dates": UK["dates"], "detailLevels": True, "widths": 93, "widthPages": pages,
                      "emergencySheet": {"number": "999", "formats": ["A4"]}}, work, "main")
        closed = True
    finally:
        stop_server(process, closed)
    return done


def run_years(work: Path, executable: str | None) -> list[str]:
    """Australia, the Nguyens with four years of records, loaded directly; only the 320px width sweep (decision 0332)."""
    data_dir = work / "years" / "data"
    load_example.load(AU_YEARS["household"], data_dir)
    with contextlib.closing(db.connect(data_dir / "dashboard.db")) as conn:
        show_everything(conn)
    pages = phone_pages(data_dir)
    process, base, launch = start_server(data_dir, server_env(work))
    closed = False
    try:
        done = drive({"base": base, "launch": launch, "locale": AU_YEARS["locale"],
                      "timezone": AU_YEARS["timezone"], "executablePath": executable, "dates": AU_YEARS["dates"],
                      "widths": 91, "widthPages": pages, "noGarden": True, "noMoney": True}, work, "main")
        closed = True
    finally:
        stop_server(process, closed)
    return done


def check(executable: str | None = None, us: bool = True) -> list[str]:
    """Run every browser check; return what passed, or raise CheckFailed at the first failure."""
    with tempfile.TemporaryDirectory(prefix="dashboard-browser-check-") as tmp:
        done = run_au(Path(tmp), executable)
        if us:
            done += run_us(Path(tmp), executable)
            done += run_uk(Path(tmp), executable)
            done += run_years(Path(tmp), executable)
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="a Chromium executable, if Playwright cannot find its own")
    parser.add_argument("--au-only", action="store_true", help="skip the United States (month first) run")
    args = parser.parse_args(argv)
    reason = unavailable() if not args.browser else None
    if reason:
        print(f"Cannot run the browser check: {reason}")
        return 2
    started = time.monotonic()
    try:
        done = check(args.browser, us=not args.au_only)
    except CheckFailed as failure:
        print(f"FAIL  {failure}")
        return 1
    for line in done:
        print("PASS  " + line.removeprefix("ok "))
    print(f"\nThe browser check passed ({len(done)} checks, {time.monotonic() - started:.0f} seconds).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
