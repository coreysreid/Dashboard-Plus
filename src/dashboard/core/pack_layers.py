"""Layered country packs (decision 0363): state or territory and local council layers on top of the national pack, each its own plain data file, shown only after the household picks."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path

from dashboard.core import country_packs
from dashboard.core.country_packs import Body, Number, Source

FOLDERS = {"state": "states", "council": "councils"}  # a layer file lives in its kind's folder under packs/
LAYER_KEYS = ("schema", "country", "layer", "area", "within", "review_by", "reuse", "status", "number", "body")
# What a layer nobody in the project's household has read through yet says in its own file (decision 0385), shown with it.
DRAFT = "Draft: check before relying on it"
REGION_KEY = "household.region"  # the state or territory, kept in Settings on this computer (also set at setup)
COUNCIL_KEY = "household.council"  # the council, kept in Settings on this computer only


@dataclass
class Layer:
    country: str
    kind: str  # "state" or "council"
    area: str  # the state's or council's name, as the list shows it
    within: str  # a council's state; "" for a state
    review_by: str
    reuse: str
    numbers: list[Number] = field(default_factory=list)
    bodies: list[Body] = field(default_factory=list)
    status: str = ""  # DRAFT until a person has read it through, else ""

    def sources(self) -> list[Source]:
        return [n.source for n in self.numbers] + [b.source for b in self.bodies]

    @property
    def checked(self) -> str:
        """The oldest check date in the layer."""
        return min(s.checked for s in self.sources())

    def due(self, today: date) -> bool:
        return today.isoformat() > self.review_by


def _load_file(path: Path, kind: str, problems: list[str]) -> Layer | None:
    where = f"{FOLDERS[kind]}/{path.name}"
    before = len(problems)
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        problems.append(f"{where} could not be read: {error}")
        return None
    unknown = sorted(set(raw) - set(LAYER_KEYS))
    if unknown:
        problems.append(f"{where}: unknown {', '.join(unknown)}.")
    if raw.get("schema") != country_packs.SCHEMA:
        problems.append(f"{where}: say schema = {country_packs.SCHEMA} at the top.")
        return None
    if raw.get("layer") != kind:
        problems.append(f"{where}: layer must say \"{kind}\" for a file in this folder.")
        return None
    needed = ("country", "area", "reuse") + (("within",) if kind == "council" else ())
    if not country_packs._words(raw, needed) or not country_packs._date(raw.get("review_by")):
        problems.append(f"{where}: give {', '.join(needed)} and review_by (a date).")
        return None
    if kind == "state" and "within" in raw:
        problems.append(f"{where}: a state layer does not say within.")
    if raw.get("status", DRAFT) != DRAFT:
        problems.append(f"{where}: status is \"{DRAFT}\", or left out once a person has read the layer through.")
    layer = Layer(raw["country"].strip(), kind, raw["area"].strip(), raw["within"].strip() if kind == "council" else "",
                  raw["review_by"], raw["reuse"].strip(), status=raw.get("status", ""))
    country_packs.read_items(raw, where, layer.numbers, layer.bodies, problems, country_packs.LAYER_NUMBER)
    if not (layer.numbers or layer.bodies):
        problems.append(f"{where}: a layer needs at least one number or body.")
    return layer if len(problems) == before else None


@lru_cache(maxsize=8)
def load_all(folder: Path = country_packs.FOLDER) -> tuple[tuple[Layer, ...], tuple[str, ...]]:
    """Every layer in the pack folder's states and councils folders, and the problems found. A layer with any
    mistake is left out whole. A missing folder is fine: no layers are shipped until one has an official source."""
    layers: list[Layer] = []
    problems: list[str] = []
    seen: set[tuple] = set()
    for kind, name in FOLDERS.items():
        for path in sorted((Path(folder) / name).glob("*.toml")):
            layer = _load_file(path, kind, problems)
            if layer is None:
                continue
            key = (layer.country, kind, layer.within, layer.area)
            if key in seen:
                problems.append(f"{name}/{path.name}: {layer.area} already has a layer.")
                continue
            seen.add(key)
            layers.append(layer)
    return tuple(layers), tuple(problems)


def states(country: str | None, folder: Path = country_packs.FOLDER) -> list[str]:
    """The states or territories the household can pick from: those with a state layer or a council layer."""
    found = {l.area if l.kind == "state" else l.within for l in load_all(folder)[0] if l.country == country}
    return sorted(found)


def councils(country: str | None, state: str = "", folder: Path = country_packs.FOLDER) -> list[tuple[str, str]]:
    """(state, council) pairs for the country, only one state's when `state` is given, in alphabetical order."""
    return sorted((l.within, l.area) for l in load_all(folder)[0]
                  if l.kind == "council" and l.country == country and (not state or l.within == state))


def chosen(conn, country: str | None, folder: Path = country_packs.FOLDER) -> tuple[str, str]:
    """(state, council) the household picked, as far as each is still on the country's list; "" for none.
    A council counts only inside its state, so changing the state never leaves another state's council showing."""
    from dashboard.core import settings
    state = settings.get(conn, REGION_KEY) or ""
    council = settings.get(conn, COUNCIL_KEY) or ""
    state = state if isinstance(state, str) and state in states(country, folder) else ""
    council = council if isinstance(council, str) and (state, council) in councils(country, state, folder) else ""
    return state, council


def layers_for(country: str | None, state: str, council: str, folder: Path = country_packs.FOLDER) -> list[Layer]:
    """The layers to show, state first then council. With no pick there are none: only the national layer shows."""
    found = []
    for layer in load_all(folder)[0]:
        if layer.country != country:
            continue
        if layer.kind == "state" and state and layer.area == state:
            found.append(layer)
        elif layer.kind == "council" and state and council and layer.within == state and layer.area == council:
            found.append(layer)
    return sorted(found, key=lambda l: l.kind != "state")
