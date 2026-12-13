"""Judge the accessibility facts browser_check.js reads from each page: contrast, headings, target sizes, names and focus (decision 0201); Tab order, zoom, text spacing, forced colours and messages after a form is sent (decision 0204)."""
from __future__ import annotations

import math
import re

LARGE_PX = 24.0  # 18 point; bold text counts as large from 14 point (about 18.66px)
LARGE_BOLD_PX = 18.66
TARGET_PX = 24.0  # WCAG 2.2, 2.5.8 Target Size (Minimum)

Colour = tuple[float, float, float, float]  # red, green, blue 0-255 and alpha 0-1

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?"


def parse_colour(text: str) -> Colour | None:
    """A CSS colour as Chromium's computed style writes it (rgb, rgba, color(srgb ...), transparent), or None."""
    text = text.strip().lower()
    if text == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    match = re.fullmatch(rf"rgba?\(\s*({_NUMBER})[\s,]+({_NUMBER})[\s,]+({_NUMBER})(?:\s*[,/]\s*({_NUMBER}))?\s*\)", text)
    if match:
        r, g, b = (float(match.group(i)) for i in (1, 2, 3))
        return (r, g, b, float(match.group(4)) if match.group(4) else 1.0)
    match = re.fullmatch(rf"color\(srgb\s+({_NUMBER})\s+({_NUMBER})\s+({_NUMBER})(?:\s*/\s*({_NUMBER}))?\)", text)
    if match:
        r, g, b = (float(match.group(i)) * 255 for i in (1, 2, 3))
        return (r, g, b, float(match.group(4)) if match.group(4) else 1.0)
    return None


def blend(top: Colour, under: Colour) -> Colour:
    """Paint `top` over an opaque `under` (simple alpha compositing); the result is opaque."""
    a = top[3]
    return (top[0] * a + under[0] * (1 - a), top[1] * a + under[1] * (1 - a), top[2] * a + under[2] * (1 - a), 1.0)


def luminance(colour: Colour) -> float:
    """Relative luminance of an opaque colour (WCAG 2 definition)."""
    def channel(value: float) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel(colour[0]) + 0.7152 * channel(colour[1]) + 0.0722 * channel(colour[2])


def contrast(first: Colour, second: Colour) -> float:
    """The WCAG contrast ratio of two opaque colours, from 1 to 21."""
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def background(layers: list[str], canvas: Colour = (255.0, 255.0, 255.0, 1.0)) -> Colour | None:
    """The opaque colour behind some words: `layers` run from the element outwards and stop at the first opaque
    one; any see-through ones are painted over it in turn. Without an opaque layer the canvas (white) is under all."""
    parsed = [parse_colour(layer) for layer in layers]
    if any(p is None for p in parsed):
        return None
    result = canvas
    for layer in reversed(parsed):
        result = blend(layer, result) if layer[3] < 1 else layer
    return result


def required_ratio(size_px: float, weight: int) -> float:
    """4.5:1 for ordinary text, 3:1 for large text (24px, or 18.66px when bold)."""
    large = size_px >= LARGE_PX or (size_px >= LARGE_BOLD_PX and weight >= 700)
    return 3.0 if large else 4.5


def text_problems(rows: list, scheme: str) -> list[str]:
    """Each piece of text whose contrast is below what its size needs, in plain words. A row is
    [element, colour, background layers, gradient colours or None, font size px, font weight]."""
    problems = []
    for element, colour_text, layers, gradient, size, weight in rows:
        colour = parse_colour(colour_text)
        if colour is None:
            continue  # a colour form we cannot read is left out, never guessed
        behind = background(layers)
        if behind is None:
            continue
        options = [behind]
        if gradient is not None:  # words over a gradient must be readable on every colour in it
            stops = [parse_colour(stop) for stop in gradient]
            options = [blend(stop, behind) if stop[3] < 1 else stop for stop in stops if stop is not None] or [behind]
        need = required_ratio(size, weight)
        worst = min(contrast(blend(colour, under), under) for under in options)
        if worst + 1e-9 < need:
            problems.append(f"{element}: text contrast {worst:.2f}:1 in the {scheme} colours, needs {need:g}:1")
    return problems


def heading_problems(headings: list) -> list[str]:
    """Exactly one h1, and no heading more than one level below the one before it."""
    problems = []
    ones = sum(1 for level, _ in headings if level == 1)
    if ones != 1:
        problems.append(f"the page has {ones} h1 headings; it needs exactly one")
    previous = 0
    for level, words in headings:
        if level > previous + 1:
            problems.append(f'heading h{level} "{words}" skips from h{previous}' if previous else
                            f'heading h{level} "{words}" comes before any h1')
        previous = level
    return problems


def _circle_meets_box(cx: float, cy: float, radius: float, box: tuple[float, float, float, float]) -> bool:
    """Whether a circle overlaps a box (x, y, width, height); touching edges do not count."""
    x, y, w, h = box
    dx = max(x - cx, 0.0, cx - (x + w))
    dy = max(y - cy, 0.0, cy - (y + h))
    return math.hypot(dx, dy) < radius - 1e-6


def target_problems(targets: list) -> list[str]:
    """Targets smaller than 24 by 24 CSS pixels that no exception in WCAG 2.2 2.5.8 allows. A target is
    [element, x, y, width, height, allowed], where allowed names an exception the browser saw ("inline" in a sentence,
    a "browser" checkbox left as drawn, a "drawing" link inside a chart) or is empty. A small target still passes
    when a 24px circle on its centre touches no other target and no other small target's circle (the spacing rule)."""
    boxes = [(t[1], t[2], t[3], t[4]) for t in targets]
    small = [i for i, t in enumerate(targets) if (t[3] < TARGET_PX - 0.01 or t[4] < TARGET_PX - 0.01) and not t[5]]
    centres = {i: (boxes[i][0] + boxes[i][2] / 2, boxes[i][1] + boxes[i][3] / 2) for i in range(len(targets))}
    undersized = {i for i, t in enumerate(targets) if t[3] < TARGET_PX - 0.01 or t[4] < TARGET_PX - 0.01}
    problems = []
    for i in small:
        cx, cy = centres[i]
        crowded = False
        for j, box in enumerate(boxes):
            if j == i or _contains(box, boxes[i]) or _contains(boxes[i], box):
                continue  # a target inside another (a button in a link) is one place to press
            if _circle_meets_box(cx, cy, TARGET_PX / 2, box) or (
                    j in undersized and math.dist((cx, cy), centres[j]) < TARGET_PX - 1e-6):
                crowded = True
                break
        if crowded:
            w, h = boxes[i][2], boxes[i][3]
            problems.append(f"{targets[i][0]}: target {w:.0f}x{h:.0f}px, under 24x24 and too close to another")
    return problems


def _contains(outer: tuple, inner: tuple) -> bool:
    """Whether box `outer` holds all of box `inner`."""
    return (outer[0] <= inner[0] + 0.5 and outer[1] <= inner[1] + 0.5 and outer[0] + outer[2] >= inner[0] + inner[2] - 0.5
            and outer[1] + outer[3] >= inner[1] + inner[3] - 0.5)


def _overlap(start_a: float, size_a: float, start_b: float, size_b: float) -> float:
    """How far two stretches of one axis overlap, 0 when they do not."""
    return max(0.0, min(start_a + size_a, start_b + size_b) - max(start_a, start_b))


def _out_of_order(before: list, after: list) -> str:
    """Why moving focus from box `before` to box `after` ([words, x, y, width, height, ...]) goes against the reading
    order a sighted person follows, or "" when it does not: left along the same line, or back up the same column."""
    _, ax, ay, aw, ah = before[:5]
    _, bx, by, bw, bh = after[:5]
    if min(aw, ah, bw, bh) <= 0:
        return ""
    if _overlap(ay, ah, by, bh) > 0.5 * min(ah, bh) and bx + bw <= ax + 1:
        return "goes left along the same line"
    if by + bh <= ay + 1 and _overlap(ax, aw, bx, bw) > 0:
        return "goes back up the page"
    return ""


def tab_problems(expected: list, stops: list) -> list[str]:
    """What is wrong with the Tab key on a page. `expected` lists the controls Tab should reach in page order, each
    [words, x, y, width, height, group] (a radio group is one stop); `stops` is where focus was after each press,
    {"at": index into expected, or words for something else, or None for nowhere, "shown": on screen}, starting on
    the first control. Tab must reach every control, in page order, as a sighted person reads it, and never get stuck
    or land on something that cannot be seen."""
    problems: list[str] = []
    reached: list[int] = []
    for stop in stops:
        at = stop.get("at")
        if at is None:
            continue
        if isinstance(at, str):
            if not stop.get("shown"):
                problems.append(f"Tab lands on {at}, which cannot be seen")
            continue
        if at == 0 and reached:
            break  # round to the first control again: the walk is complete
        words = expected[at][0]
        if at in reached:
            problems.append(f"the keyboard is stuck: Tab comes back to {words} before reaching every control")
            break
        if not stop.get("shown"):
            problems.append(f"Tab lands on {words}, which cannot be seen")
        if reached:
            last = expected[reached[-1]]
            if at < reached[-1]:
                problems.append(f"Tab jumps back from {last[0]} to {words}, against the page order")
            else:
                why = _out_of_order(last, expected[at])
                if why:
                    problems.append(f"Tab {why}, from {last[0]} to {words}")
        reached.append(at)
    groups = {expected[i][5] for i in reached if expected[i][5]}
    for i, row in enumerate(expected):
        if i not in reached and not (row[5] and row[5] in groups):
            problems.append(f"Tab never reaches {row[0]}")
    return problems


def zoom_problems(zoom: dict) -> list[str]:
    """Reflow (WCAG 1.4.10) and text spacing (1.4.12) at one zoom: {"zoom": "200%", "width", "page": the page's
    width, "scrollers": boxes that scroll sideways holding no table, chart or code, "spacing": {"cut": words cut off
    or spilling only once the spacing is added, "width", "page"}}."""
    label = zoom["zoom"]
    problems = []
    if zoom["page"] > zoom["width"]:
        problems.append(f"at {label} zoom the page is {zoom['page']}px wide on a {zoom['width']}px screen, so it scrolls sideways")
    problems += [f"{box}: scrolls sideways at {label} zoom but holds no table, chart or code" for box in zoom["scrollers"]]
    spacing = zoom["spacing"]
    problems += [f"{cut} at {label} zoom with wider text spacing" for cut in spacing["cut"]]
    if spacing["page"] > spacing["width"] and zoom["page"] <= zoom["width"]:
        problems.append(f"with wider text spacing at {label} zoom the page is {spacing['page']}px wide on a "
                        f"{spacing['width']}px screen, so it scrolls sideways")
    return problems


def forced_problems(forced: dict) -> list[str]:
    """Forced colours (Windows High Contrast), as read by browser_a11y.js with them on."""
    problems = [f"{e}: with forced colours this control has no edge, so it looks like plain words" for e in forced.get("controls", [])]
    problems += [f"{e}: with forced colours no outline shows when the keyboard is on it" for e in forced.get("focus", [])]
    problems += [f"{e}: with forced colours this chart mark is drawn in the background colour and disappears" for e in forced.get("marks", [])]
    problems += [f"{e}: with forced colours this calendar or timeline mark has no edge" for e in forced.get("chips", [])]
    problems += [f"{e}: with forced colours a pressed button looks the same as one not pressed" for e in forced.get("pressed", [])]
    return problems


def sent_problems(sent: dict) -> list[str]:
    """A page shown after a form is sent (WCAG 4.1.3): every message on it is in a role=status or role=alert region,
    and the keyboard is on the message (or on the field the page asks for next), not left at the top of the page."""
    problems = [f"{m}: a message shown after a form is sent, not in a role=status or role=alert region, so a screen "
                "reader may not say it" for m in sent.get("unannounced", [])]
    if not sent.get("focusOk", True):
        problems.append(f"after a form is sent the keyboard is on {sent['focus']}, not on the message {sent['messages'][0]}")
    return problems


def page_problems(facts: dict) -> list[str]:
    """Every accessibility failure on one page, as read by browser_a11y.js: in the light and dark colour schemes,
    and for round 2 (decision 0204) with the Tab key, at a zoom, with forced colours or after a form was sent."""
    problems: list[str] = []
    if "keyboard" in facts:
        problems += tab_problems(facts["keyboard"]["expected"], facts["keyboard"]["stops"])
    for zoom in facts.get("zoom", []):
        problems += zoom_problems(zoom)
    if "forced" in facts:
        problems += forced_problems(facts["forced"])
    if "sent" in facts:
        problems += sent_problems(facts["sent"])
    if "light" not in facts:
        return problems
    light = facts["light"]
    if light.get("skip"):
        problems.append(f"the first place Tab reaches is {light['skip']}, not a link that skips to the page's content")
    problems += [f"{e}: a form control or button with no name" for e in light.get("unnamed", [])]
    problems += [f"{e}: a picture with no text and not hidden from screen readers" for e in light.get("pictures", [])]
    problems += [f"{e}: a link with no words a screen reader can say" for e in light.get("links", [])]
    problems += heading_problems(light.get("headings", []))
    problems += target_problems(light.get("targets", []))
    problems += [f"{e}: no visible change when the keyboard is on it (outline or shadow)" for e in light.get("focus", [])]
    problems += text_problems(light.get("text", []), "light")
    problems += text_problems(facts.get("dark", []), "dark")
    return problems


def report(pages: list[dict], limit: int = 60) -> list[str]:
    """One line per failure kind and element, naming the pages it was found on (the same footer on 80 pages
    is one line); at most `limit` lines and a count of the rest."""
    found: dict[str, list[str]] = {}
    for facts in pages:
        for problem in page_problems(facts):
            found.setdefault(problem, []).append(facts["path"])
    lines = []
    for problem, paths in found.items():
        unique = list(dict.fromkeys(paths))
        where = unique[0] if len(unique) == 1 else f"{unique[0]} and {len(unique) - 1} more pages"
        lines.append(f"{where}: {problem}")
    if len(lines) > limit:
        lines = lines[:limit] + [f"... and {len(lines) - limit} more"]
    return lines
