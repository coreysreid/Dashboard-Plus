"""Country packs (decision 0193): national emergency numbers, bodies and a drinking water amount, each with its source and check date, chosen by the household's country."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

FOLDER = Path(__file__).resolve().parents[1] / "packs"
SCHEMA = 1
# Litres in one of each unit a pack may give its water amount in, so a household can compare with its own figure.
LITRES = {"litres": 1.0, "US gallon": 3.785411784}
PACK_KEYS = ("schema", "country", "review_by", "local_question", "local_source", "reuse", "number", "body", "water")


@dataclass(frozen=True)
class Source:
    url: str
    checked: str  # the day the page was last checked, 2026-11-16

    @property
    def host(self) -> str:
        """The page's site in plain words, such as "911.gov", used as the link's text."""
        host = urlparse(self.url).netloc
        return host[4:] if host.startswith("www.") else host


@dataclass(frozen=True)
class Number:
    number: str
    service: str
    source: Source


@dataclass(frozen=True)
class Body:
    name: str
    about: str
    source: Source


@dataclass(frozen=True)
class Water:
    amount: float
    unit: str
    about: str
    source: Source

    @property
    def litres(self) -> float:
        return self.amount * LITRES[self.unit]


@dataclass
class Pack:
    country: str
    review_by: str
    local_question: str
    local_source: Source
    reuse: str
    numbers: list[Number] = field(default_factory=list)
    bodies: list[Body] = field(default_factory=list)
    water: Water | None = None

    def sources(self) -> list[Source]:
        """Every source in the pack, the local-authority question's included."""
        found = [n.source for n in self.numbers] + [b.source for b in self.bodies] + [self.local_source]
        return found + ([self.water.source] if self.water else [])

    @property
    def checked(self) -> str:
        """The oldest check date in the pack: everything in it was checked on or after this day."""
        return min(s.checked for s in self.sources())

    def due(self, today: date) -> bool:
        """Whether the pack has passed its review date and is due for a re-check. Nothing else changes."""
        return today.isoformat() > self.review_by


def source_due(checked, today: date) -> bool:
    """Whether a source last checked on `checked` (2026-11-16) is more than a year old on `today` (decision 0331)."""
    try:
        day = date.fromisoformat(checked)
    except (TypeError, ValueError):
        return False
    try:
        year_later = day.replace(year=day.year + 1)
    except ValueError:  # 29 February: the year ends on 1 March
        year_later = date(day.year + 1, 3, 1)
    return today > year_later


def _date(value) -> bool:
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError):
        return False
    return isinstance(value, str) and len(value) == 10


def _source(where: str, raw, problems: list[str]) -> Source | None:
    if not (isinstance(raw, dict) and set(raw) == {"url", "checked"} and isinstance(raw["url"], str)
            and urlparse(raw["url"]).scheme == "https" and urlparse(raw["url"]).netloc and _date(raw["checked"])):
        problems.append(f"{where}: give source = {{ url = \"https://...\", checked = \"2026-11-16\" }}.")
        return None
    return Source(raw["url"], raw["checked"])


def _words(raw: dict, keys: tuple[str, ...]) -> bool:
    return all(isinstance(raw.get(k), str) and raw[k].strip() for k in keys)


NATIONAL_NUMBER = r"\d{2,4}"
# A state or council gives an ordinary phone number too, written as its own page writes it: "555 0100" (decision 0385).
LAYER_NUMBER = r"\+?\d(?:[ ]?\d){1,14}"


def read_items(raw: dict, where: str, numbers: list, bodies: list, problems: list[str],
               written: str = NATIONAL_NUMBER) -> None:
    """Read and check the [[number]] and [[body]] entries of a pack or a layer file (decision 0363), adding the
    good ones to `numbers` and `bodies` and every mistake to `problems` in plain words."""
    for at, entry in enumerate(raw.get("number") or [], 1):
        if not (isinstance(entry, dict) and set(entry) == {"number", "service", "source"} and _words(entry, ("service",))
                and isinstance(entry.get("number"), str) and re.fullmatch(written, entry["number"])):
            problems.append(f"{where}, number {at}: give number (digits in quotes), service and source.")
            continue
        source = _source(f"{where}, number {at}", entry["source"], problems)
        if source:
            numbers.append(Number(entry["number"], entry["service"].strip(), source))
    for at, entry in enumerate(raw.get("body") or [], 1):
        if not (isinstance(entry, dict) and set(entry) == {"name", "about", "source"} and _words(entry, ("name", "about"))):
            problems.append(f"{where}, body {at}: give name, about and source.")
            continue
        source = _source(f"{where}, body {at}", entry["source"], problems)
        if source:
            bodies.append(Body(entry["name"].strip(), entry["about"].strip(), source))


def load_file(path: Path, problems: list[str]) -> Pack | None:
    """Read and check one pack file. Every mistake is added to `problems` in plain words; a pack with any
    mistake is left out whole, so nothing half-checked is ever shown."""
    where = path.name
    before = len(problems)
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        problems.append(f"{where} could not be read: {error}")
        return None
    unknown = sorted(set(raw) - set(PACK_KEYS))
    if unknown:
        problems.append(f"{where}: unknown {', '.join(unknown)}.")
    if raw.get("schema") != SCHEMA:
        problems.append(f"{where}: say schema = {SCHEMA} at the top.")
        return None
    if not _words(raw, ("country", "local_question", "reuse")) or not _date(raw.get("review_by")):
        problems.append(f"{where}: give country, review_by (a date), local_question and reuse.")
        return None
    if not raw["local_question"].strip().endswith("?"):
        problems.append(f"{where}: local_question must be a question.")
    local = _source(f"{where}, local_question", raw.get("local_source"), problems)
    pack = Pack(raw["country"], raw["review_by"], raw["local_question"].strip(), local, raw["reuse"].strip())
    read_items(raw, where, pack.numbers, pack.bodies, problems)
    water = raw.get("water")
    if water is not None:
        amount = water.get("amount") if isinstance(water, dict) else None
        if not (isinstance(water, dict) and set(water) == {"amount", "unit", "about", "source"}
                and isinstance(amount, (int, float)) and not isinstance(amount, bool) and amount > 0
                and water.get("unit") in LITRES and _words(water, ("about",))):
            problems.append(f"{where}, water: give amount (a number above 0), unit ({' or '.join(LITRES)}), "
                            f"about and source.")
        else:
            source = _source(f"{where}, water", water["source"], problems)
            if source:
                pack.water = Water(float(amount), water["unit"], water["about"].strip(), source)
    if not (pack.numbers or pack.bodies or pack.water):
        problems.append(f"{where}: a pack needs at least one number, body or water amount.")
    return pack if len(problems) == before else None


@lru_cache(maxsize=4)
def load_all(folder: Path = FOLDER) -> tuple[dict[str, Pack], tuple[str, ...]]:
    """Every pack in the folder, by country, and the problems found. Read once: packs ship with the program."""
    packs, problems = {}, []
    for path in sorted(Path(folder).glob("*.toml")):
        pack = load_file(path, problems)
        if pack is None:
            continue
        if pack.country in packs:
            problems.append(f"{path.name}: {pack.country} already has a pack.")
            continue
        packs[pack.country] = pack
    return packs, tuple(problems)


def for_country(country: str | None, folder: Path = FOLDER) -> Pack | None:
    """The pack for the household's country, or None: a country without one gets nothing invented."""
    return load_all(folder)[0].get(country) if country else None


def countries(folder: Path = FOLDER) -> list[str]:
    """The countries that have a pack, in alphabetical order."""
    return sorted(load_all(folder)[0])


def litres_words(litres: float) -> str:
    """"about 3.8 litres"."""
    return f"about {round(litres, 1):g} litres"
