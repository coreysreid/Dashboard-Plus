"""Each area's small two-colour picture beside its name on Home and in the menu (decisions 0169 and 0374): one trusted SVG per module, shown inline and hidden from screen readers."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from markupsafe import Markup

ICONS_DIR = Path(__file__).with_name("icons")

# Modules that deliberately show no outline: their name alone is the cue. A private plan is listed here; a module added here
# (or one with no `<module>.svg` in icons/) simply shows its words, and the test lists every shipped module.
WITHOUT_ICON: frozenset[str] = frozenset({"medicine_plan", "pet_treatment_plan"})  # private lists, never on Home (decisions 0184, 0347)

# What a shipped picture may contain: plain shapes coloured only by the shared stylesheet's classes (blue, red, yellow,
# green and white), nothing that loads, runs or speaks.
# Only these elements (so no code, words, titles or embedded pages), and no links, styles, handlers or entities.
_ALLOWED_TAGS = {"svg", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse"}
_CLASSES = {f"ic-{c}" for c in ("b", "r", "y", "g", "w", "bl", "rl", "yl", "gl", "wl", "cut")}  # l: a line, not a fill
_FORBIDDEN = re.compile(r"href|url\(|style|\son\w+\s*=|<!|<\?|&", re.IGNORECASE)


def _checked(name: str, text: str) -> str:
    """The SVG as it will be inlined, after refusing anything that is not a plain decorative outline."""
    text = re.sub(r">\s+<", "><", text.strip())  # no stray spaces in the heading's words
    tags = set(re.findall(r"<\s*([A-Za-z][\w-]*)", text))
    if not text.startswith("<svg ") or not text.endswith("</svg>") or tags - _ALLOWED_TAGS or _FORBIDDEN.search(text):
        raise ValueError(f"The outline for {name} is not a plain decorative SVG.")
    if 'aria-hidden="true"' not in text or 'focusable="false"' not in text:
        raise ValueError(f"The outline for {name} must be hidden from screen readers.")
    classes = [set(c.split()) for c in re.findall(r'class="([^"]*)"', text)]
    if any(c - _CLASSES for c in classes) or text.count("class=") != len(re.findall(r"<(?!svg|/)", text)) \
            or re.search(r'(?:fill|stroke)="(?!none")', text):
        raise ValueError(f"The outline for {name} must take its colours from the shared stylesheet's classes.")
    # Drawn at 24px beside the area's name; the class lets the page size it, colour it for print and space it.
    return text.replace("<svg ", '<svg class="area-icon" width="24" height="24" ', 1)


@lru_cache(maxsize=None)
def _icons() -> dict[str, str]:
    return {path.stem: _checked(path.stem, path.read_text(encoding="utf-8"))
            for path in sorted(ICONS_DIR.glob("*.svg"))}


def icon_names() -> set[str]:
    """The module IDs that have an outline."""
    return set(_icons())


def module_icon(module: str) -> Markup:
    """The inline outline for a module ID, or nothing when it has none (its name then stands alone)."""
    if module in WITHOUT_ICON:
        return Markup("")
    return Markup(_icons().get(module, ""))
