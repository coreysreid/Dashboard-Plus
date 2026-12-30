"""Read and write household settings kept in the database (core__settings)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal

from dashboard.core import db


def get(conn: sqlite3.Connection, key: str, default=None):
    """Return a setting's value, or `default` if it has never been set."""
    text = db.kept_read(conn, ("setting", key), lambda: _read(conn, key))
    return json.loads(text) if text is not None else default


def _read(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM core__settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def now() -> str:
    """The time as settings and history keep it: UTC, to the second."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def put(conn: sqlite3.Connection, key: str, value) -> None:
    """Save a setting (any value that can be written as JSON)."""
    with db.transaction(conn):
        write(conn, key, value)


def write(conn: sqlite3.Connection, key: str, value) -> None:
    """Save a setting inside the caller's own transaction, together with whatever else it changes."""
    conn.execute("INSERT INTO core__settings (key, value, updated_at) VALUES (?, ?, ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
                 (key, json.dumps(value), now()))


def enabled_modules(conn: sqlite3.Connection) -> set[str]:
    """Names of the modules switched on (all modules start switched on)."""
    return {r["name"] for r in conn.execute("SELECT name FROM core__modules WHERE enabled = 1")}


def enabled_and_food_sorting(conn: sqlite3.Connection) -> tuple[set[str], str]:
    """The modules switched on and how the household sorts its food (decision 0406), in one question, as every page asks."""
    rows = conn.execute("SELECT 1 AS module, name AS found FROM core__modules WHERE enabled = 1 UNION ALL "
                        "SELECT 0, value FROM core__settings WHERE key = 'household.food_sorting'").fetchall()
    way = next((json.loads(r["found"]) for r in rows if not r["module"]), None)
    return {r["found"] for r in rows if r["module"]}, way if way in HOUSEHOLD_CHOICES["food_sorting"] else "one"


# A household's usual choice that a module's choice column may take as its default (decision 0111): the unit an
# odometer shows. Until Settings says, it follows the country: miles in the United States and the United Kingdom.
# The household's currency (decision 0128) is the one a typed purchase price is saved in when none is typed. Until
# Settings says, it follows the country; for a country the program does not know there is none, so none is guessed.
# The unit a pet's scale shows (decision 0165): pounds in the United States, kilograms elsewhere, until Settings says.
# The unit fuel is put in (decision 0197): US gallons in the United States, litres elsewhere, until Settings says.
# Review's one-letter keys (decision 0325): on until Settings says off; the buttons always work.
# How fuel economy is said (decision 0322): miles per US gallon in the United States, L per 100 km elsewhere.
# How food is sorted in Household stock (decision 0406): one Food category until the household chooses a finer way.
# Whether a deleted record may be erased for good (decision 0335): off until someone in the household switches it on.
HOUSEHOLD_CHOICES = {"distance_unit": {"km": "Kilometres (km)", "mi": "Miles (mi)"},
                     "weight_unit": {"kg": "Kilograms (kg)", "lb": "Pounds (lb)"},
                     "fuel_unit": {"litres": "Litres (L)", "us_gallons": "US gallons", "uk_gallons": "UK gallons"},
                     "plan_count": {"off": "Off: Home says nothing about planned doses",
                                    "on": "On: one line on Home counts today's planned doses, with no names"},
                     "go_back_days": {"off": "Off: Needs attention says nothing about Go back by dates",
                                      "2": "2 days before", "3": "3 days before (suggested)", "7": "7 days before"},
                     "review_keys": {"on": "On: one-letter keys work on Review", "off": "Off: use the buttons only"},
                     "fuel_economy": {"l_per_100km": "Litres per 100 km (L/100 km)",
                                      "km_per_l": "Kilometres per litre (km/L)",
                                      "mpg_us": "Miles per US gallon", "mpg_uk": "Miles per UK gallon"},
                     "food_sorting": {"one": "One Food category", "group": "Fresh, Frozen and Dry food",
                                      "type": "Types of food, such as meat, vegetables, grains and tins"},
                     "erase_for_good": {"off": "Off: keep every deleted record", "on": "On: offer Erase for good"},
                     "currency": {"AUD": "Australian dollars (AUD)", "CAD": "Canadian dollars (CAD)",
                                  "EUR": "Euros (EUR)", "GBP": "Pounds sterling (GBP)",
                                  "NZD": "New Zealand dollars (NZD)", "USD": "US dollars (USD)",
                                  "ZAR": "South African rand (ZAR)"}}
# Exact sizes (decision 0197), by definition: an international mile is 1.609344 km, a US gallon 3.785411784 litres
# and a UK (imperial) gallon 4.54609 litres. Fuel and distance converts with these only, never with a rounded factor.
EXACT_SIZES = {"distance": {"km": Decimal(1), "mi": Decimal("1.609344")},
               "volume": {"litres": Decimal(1), "us_gallons": Decimal("3.785411784"), "uk_gallons": Decimal("4.54609")}}
MILES_COUNTRIES = {"United States", "United Kingdom"}
POUNDS_COUNTRIES = {"United States"}
COUNTRY_CURRENCY = {"Australia": "AUD", "Canada": "CAD", "Ireland": "EUR", "New Zealand": "NZD",
                    "South Africa": "ZAR", "United Kingdom": "GBP", "United States": "USD"}


# The page the program opens on at its root address (decision 0336): each choice is a real page that is always there
# except Stock, which needs the Stock module switched on. Home until Settings says; per person comes with accounts.
LANDING_PAGES = {"home": "Home", "to_do": "Things to do", "attention": "Needs attention", "stock": "Stock",
                 "views": "My views", "month": "What your records did"}


def landing_choice(conn: sqlite3.Connection) -> str:
    """The key of the page the household chose to open on, or "home" when none, or one no longer offered, is saved."""
    chosen = get(conn, "household.landing_page")
    return chosen if isinstance(chosen, str) and chosen in LANDING_PAGES else "home"


def household_choice(conn: sqlite3.Connection, name: str) -> str:
    """The household's chosen value for one of HOUSEHOLD_CHOICES, or the country's usual one ("" for the currency
    of a country the program does not know)."""
    chosen = get(conn, f"household.{name}")
    if chosen in HOUSEHOLD_CHOICES[name]:
        return chosen
    if name == "currency":
        return COUNTRY_CURRENCY.get(get(conn, "household.country"), "")
    if name == "erase_for_good":
        return "off"
    if name == "food_sorting":
        return "one"  # what every household had before it could choose (decision 0406)
    if name == "weight_unit":
        return "lb" if get(conn, "household.country") in POUNDS_COUNTRIES else "kg"
    if name == "review_keys":
        return "on"
    if name == "plan_count":
        return "off"  # optional, off until chosen (decision 0348)
    if name == "go_back_days":
        return "off"  # optional, off until chosen (decision 0350)
    if name == "fuel_economy":
        return "mpg_us" if get(conn, "household.country") in POUNDS_COUNTRIES else "l_per_100km"
    if name == "fuel_unit":
        return "us_gallons" if get(conn, "household.country") in POUNDS_COUNTRIES else "litres"
    return "mi" if get(conn, "household.country") in MILES_COUNTRIES else "km"


def set_module_enabled(conn: sqlite3.Connection, name: str, enabled: bool) -> None:
    """Switch a module on or off. Switching off hides it; its records are kept."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db.transaction(conn):
        conn.execute("UPDATE core__modules SET enabled = ?, updated_at = ? WHERE name = ?",
                     (1 if enabled else 0, now, name))
