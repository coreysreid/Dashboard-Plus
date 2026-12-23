"""Draw small charts as SVG on the server: labelled bars, dated dots, bars over time, two charts on one shared week axis and pairs of two measures, each with a title and description, no scripts."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date, timedelta

from markupsafe import Markup, escape

# The drawing is sized for a phone: a 340-unit-wide picture stays readable when shrunk to a 320px screen,
# and the page caps how wide it grows (base.html, .chart svg). Nothing is animated.
WIDTH = 340
FONT = 14
SMALL = 12
BAR_ROW = 46  # height of one bar: its name above, the bar and its value below
MAX_LABEL = 38  # characters of a name drawn on a bar; the full name is in the link's title and the table


@dataclass
class Bar:
    """One bar: what it is, its value and the words printed beside it, and the row of the table it matches."""
    label: str
    value: float
    text: str
    href: str


@dataclass
class Dot:
    """One reading: its date, value and words, and the row of the table it matches."""
    day: date
    value: float
    text: str
    href: str


@dataclass
class NoteMark:
    """A household's note on a chart (decision 0214): its number, the first and last day it is about, the words a
    screen reader hears and the row of the notes list it matches. Drawn as a dashed line for one day, a light band
    for several, with its number at the top, so it never depends on colour."""
    number: int
    start: date
    end: date
    text: str
    href: str
    event: bool = False  # an entry such as a vet visit (decision 0288): a dotted line, not the note's dashes


def number_text(value: float) -> str:
    """12.5 not 12.50, 3 not 3.0."""
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def axis_steps(value: float, most: int = 5) -> tuple[float, float]:
    """The end of an axis that starts at zero and a round step between its labels: 21.3 -> (25, 5), 4.1 -> (5, 1)."""
    if value <= 0:
        return 1.0, 1.0
    power = 10 ** math.floor(math.log10(value / most))
    for size in (1, 2, 2.5, 5, 10):
        step = size * power
        if math.ceil(value / step - 1e-9) <= most:
            return math.ceil(value / step - 1e-9) * step, step
    return 10 * power * most, 10 * power


def _short(text: str) -> str:
    return text if len(text) <= MAX_LABEL else text[:MAX_LABEL - 1].rstrip() + "…"


def _svg(chart_id: str, height: float, title: str, description: str, body: list[str]) -> Markup:
    """The picture: a group named by its title and described by its description, for screen readers."""
    return Markup(
        f'<svg class="chart-svg" viewBox="0 0 {WIDTH} {height:.0f}" width="{WIDTH}" height="{height:.0f}" '
        f'role="group" aria-labelledby="{chart_id}-title" aria-describedby="{chart_id}-desc" '
        f'xmlns="http://www.w3.org/2000/svg" font-size="{FONT}">'
        f'<title id="{chart_id}-title">{escape(title)}</title>'
        f'<desc id="{chart_id}-desc">{escape(description)}</desc>' + "".join(body) + "</svg>")


def picture_only(svg: Markup) -> Markup:
    """A chart drawn as a picture with no marks to press, for a small copy away from its table such as a view's card
    on Home (decision 0265): each mark's link points into the table beside the chart, which is not on that page, so
    the marks keep their hover words and lose the link, and Tab passes the picture by."""
    plain = re.sub(r'<a href="[^"]*" class="([^"]*)" aria-label="[^"]*">', r'<g class="\1">', str(svg))
    return Markup(plain.replace("</a>", "</g>"))


def bar_chart(chart_id: str, title: str, description: str, bars: list[Bar], axis_label: str, unit: str) -> Markup:
    """Horizontal bars from zero, each named above and with its value printed beside it; the axis says its unit."""
    top, _ = axis_steps(max((b.value for b in bars), default=0), most=2)
    left, right = 4, 72  # room on the right for the longest value, like "1250 L"
    span = WIDTH - left - right
    body = []
    for i, bar in enumerate(bars):
        y = i * BAR_ROW + 4
        length = max(2.0, span * bar.value / top) if bar.value > 0 else 0
        body.append(
            f'<a href="{escape(bar.href)}" class="chart-mark" aria-label="{escape(bar.label)}: {escape(bar.text)}">'
            f'<title>{escape(bar.label)}: {escape(bar.text)}</title>'
            f'<text x="{left}" y="{y + FONT:.0f}" class="chart-label">{escape(_short(bar.label))}</text>'
            f'<rect class="chart-bar" x="{left}" y="{y + FONT + 6:.0f}" width="{length:.1f}" height="16" rx="2"/>'
            f'<text x="{left + length + 6:.1f}" y="{y + FONT + 19:.0f}" class="chart-value">{escape(bar.text)}</text>'
            f'</a>')
    axis = len(bars) * BAR_ROW + 8
    body.append(f'<line class="chart-axis" x1="{left}" x2="{left + span}" y1="{axis}" y2="{axis}"/>')
    for value, anchor, x in ((0, "start", left), (top / 2, "middle", left + span / 2), (top, "end", left + span)):
        body.append(f'<line class="chart-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{axis}" y2="{axis + 5}"/>'
                    f'<text x="{x:.1f}" y="{axis + 5 + SMALL + 2}" font-size="{SMALL}" text-anchor="{anchor}">'
                    f'{number_text(value)}{escape(" " + unit if unit else "")}</text>')
    body.append(f'<text x="{left + span / 2:.1f}" y="{axis + 2 * SMALL + 14}" font-size="{SMALL}" '
                f'text-anchor="middle" class="chart-axis-title">{escape(axis_label)}</text>')
    return _svg(chart_id, axis + 2 * SMALL + 22, title, description, body)


def meter(chart_id: str, title: str, description: str, value: float, aim: float, unit: str) -> Markup:
    """One bar from zero against an aim (decision 0266): the bar is how much there is, a dashed line with its words
    is the aim, and both numbers are printed, so nothing depends on colour or on reading the scale."""
    top, _ = axis_steps(max(value, aim, 0.0), most=4)
    left, span = 4, WIDTH - 4 - 72  # room on the right for the value, like "12.5 days", as bar_chart leaves
    x_of = lambda v: left + span * max(0.0, min(v, top)) / top  # noqa: E731
    bar_y, aim_x = SMALL + 10, x_of(aim)
    length = x_of(value) - left
    anchor = "end" if aim_x > WIDTH * 0.7 else ("start" if aim_x < WIDTH * 0.3 else "middle")
    body = [
        f'<text x="{aim_x:.1f}" y="{SMALL}" font-size="{SMALL}" text-anchor="{anchor}" class="chart-label">'
        f'Aim {escape(number_text(aim))} {escape(unit)}</text>',
        f'<rect class="chart-bar" x="{left}" y="{bar_y}" width="{length:.1f}" height="18" rx="2"/>',
        f'<text x="{left + length + 6:.1f}" y="{bar_y + 14}" class="chart-value">'
        f'{escape(f"{number_text(value)} {unit}".strip())}</text>',
        f'<line class="chart-aim" x1="{aim_x:.1f}" x2="{aim_x:.1f}" y1="{SMALL + 3}" y2="{bar_y + 24}" '
        f'stroke="currentColor" stroke-width="2" stroke-dasharray="4 3"/>',
        f'<line class="chart-axis" x1="{left}" x2="{left + span}" y1="{bar_y + 26}" y2="{bar_y + 26}"/>',
        f'<text x="{left}" y="{bar_y + 28 + SMALL}" font-size="{SMALL}">0</text>',
        f'<text x="{left + span}" y="{bar_y + 28 + SMALL}" font-size="{SMALL}" text-anchor="end">'
        f'{number_text(top)} {escape(unit)}</text>']
    return _svg(chart_id, bar_y + 32 + SMALL, title, description, body)


def fitted_steps(low: float, high: float, most: int = 5) -> tuple[float, float, float]:
    """A value axis around the readings only, for a chart that asks for it (decision 0119): a round start below the
    lowest reading, a round end above the highest and the step between labels. 4.4 to 4.8 -> (4.3, 4.8, 0.1)."""
    if high <= low:
        low, high = low - max(abs(low) * 0.1, 0.5), high + max(abs(high) * 0.1, 0.5)
    span = high - low
    power = 10 ** math.floor(math.log10(span / most))
    for size in (1, 2, 2.5, 5, 10):
        step = size * power
        bottom = math.floor(low / step + 1e-9) * step
        if bottom >= low - 1e-9:
            bottom -= step  # the lowest dot sits above the axis, never on it
        top = math.ceil(high / step - 1e-9) * step
        if round((top - bottom) / step) <= most + 1:
            return round(max(bottom, 0.0) if low >= 0 else bottom, 9), round(top, 9), step
    return low, high, span


def _note_marks(notes: list[NoteMark], x_of, top: float, base: float, low: float, high: float) -> list[str]:
    """Each note under the readings: a dashed line on its day or a band across its days, kept inside the plot, and
    its number in a small circle along the top, moved down a row when two numbers would touch. All in one group, so
    the readings stay the chart's own marks."""
    body, rows = [], []
    for note in notes:
        x1, x2 = max(low, x_of(note.start)), min(high, x_of(note.end))
        if x2 < x1:
            x1, x2 = x2, x1
        if note.start == note.end or x2 - x1 < 2:
            shape = (f'<line class="chart-note" x1="{x1:.1f}" x2="{x1:.1f}" y1="{top:.1f}" y2="{base:.1f}" '
                     f'stroke-dasharray="{"1 3" if note.event else "4 3"}"/>')
        else:
            shape = (f'<rect class="chart-note-band" x="{x1:.1f}" y="{top:.1f}" width="{x2 - x1:.1f}" '
                     f'height="{base - top:.1f}"/>')
        cx = min(high - 8, max(low + 8, x1))
        row = 0
        while any(r == row and abs(x - cx) < 18 for x, r in rows):
            row += 1
        rows.append((cx, row))
        cy = top + 9 + row * 19
        body.append(f'<a href="{escape(note.href)}" class="chart-mark chart-note-mark" aria-label="{escape(note.text)}">'
                    f'<title>{escape(note.text)}</title>{shape}'
                    f'<circle class="chart-note-number" cx="{cx:.1f}" cy="{cy:.1f}" r="8.5"/>'
                    f'<text x="{cx:.1f}" y="{cy + 4:.1f}" font-size="{SMALL}" text-anchor="middle" '
                    f'class="chart-note-text">{note.number}</text></a>')
    return [f'<g class="chart-notes-layer">{"".join(body)}</g>'] if body else []


def dot_chart(chart_id: str, title: str, description: str, dots: list[Dot], axis_label: str, unit: str,
              show_date, line: bool = False, gap_days: int | None = None, fitted: bool = False,
              notes: list[NoteMark] | None = None, reference: tuple[float, str] | None = None,
              average: tuple[list[tuple[date, float]], str, int] | None = None) -> Markup:
    """Dots by date from the first reading to the last; the value axis starts at zero.
    Readings on the same day sit side by side so each one can be seen and chosen. Only when the declaration allows
    (decision 0119): a thin line between readings next to each other in time, broken where they are more than
    `gap_days` apart, and a fitted scale whose start is written on the chart. A `reference` (value, words) is drawn
    as a dashed level line with its words above it, such as Keep at least (decision 0320); the scale includes it.
    An `average` (points, its name, the most days a gap may span) is a thick line over the readings with its name
    written at its end, so it never depends on colour (decision 0355)."""
    left, right, top_pad, bottom = 46, 18, 26, 52
    height = 240
    plot_w, plot_h = WIDTH - left - right, height - top_pad - bottom
    values = [d.value for d in dots] + ([reference[0]] if reference else [])
    top, step = axis_steps(max(values, default=0))
    floor = 0.0
    if fitted and dots:
        floor, top, step = fitted_steps(min(values), max(values))
    notes = notes or []
    first = min([d.day for d in dots] + [n.start for n in notes], default=date.today())
    last = max([d.day for d in dots] + [n.end for n in notes], default=first)
    days = max(1, (last - first).days)

    def x_of(day: date) -> float:
        inset = 10  # keep the first and last dots clear of the value labels and the edge
        return left + plot_w / 2 if last == first else left + inset + (plot_w - 2 * inset) * (day - first).days / days

    def y_of(value: float) -> float:
        return top_pad + plot_h * (1 - (value - floor) / (top - floor))

    body = []
    for i in range(round((top - floor) / step) + 1):  # value axis: a labelled line at each round step to the top
        value = floor + step * i
        y = y_of(value)
        body.append(f'<line class="chart-grid" x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" y2="{y:.1f}"/>'
                    f'<text x="{left - 6}" y="{y + 4:.1f}" font-size="{SMALL}" text-anchor="end">'
                    f'{number_text(value)}</text>')
    body.append(f'<text x="{left - 6}" y="{SMALL + 2}" font-size="{SMALL}" text-anchor="end" '
                f'class="chart-axis-title">{escape(unit)}</text>')
    if floor:  # a fitted scale says plainly that it does not start at zero
        body.append(f'<text x="{left + plot_w}" y="{SMALL + 2}" font-size="{SMALL}" text-anchor="end" '
                    f'class="chart-axis-title chart-fitted">Scale starts at {number_text(floor)}'
                    f'{escape(" " + unit if unit else "")}, not 0</text>')
    base = top_pad + plot_h
    body.append(f'<line class="chart-axis" x1="{left}" x2="{left + plot_w}" y1="{base}" y2="{base}"/>')
    ticks = [first] if last == first else [first, last]
    for day in ticks:
        anchor = "middle" if last == first else ("start" if day == first else "end")
        x = x_of(day)
        body.append(f'<line class="chart-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{base}" y2="{base + 5}"/>'
                    f'<text x="{x:.1f}" y="{base + 5 + SMALL + 2}" font-size="{SMALL}" text-anchor="{anchor}">'
                    f'{escape(show_date(day))}</text>')
    body.append(f'<text x="{left + plot_w / 2:.1f}" y="{base + 2 * SMALL + 16}" font-size="{SMALL}" '
                f'text-anchor="middle" class="chart-axis-title">{escape(axis_label)}</text>')
    body += _note_marks(notes, x_of, top_pad, base, left, left + plot_w)  # under the readings (decision 0214)
    if reference:  # a level to compare with, in words as well as a dashed line, never colour alone (decision 0320)
        y = y_of(reference[0])
        above = y - 5 if y - 5 - SMALL >= SMALL + 4 else y + SMALL + 3  # clear of the scale words at the top
        body.append(f'<line class="chart-aim chart-reference" x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" '
                    f'y2="{y:.1f}" stroke="currentColor" stroke-width="2" stroke-dasharray="6 4"/>'
                    f'<text x="{left + plot_w}" y="{above:.1f}" font-size="{SMALL}" text-anchor="end" '
                    f'class="chart-label">{escape(reference[1])}</text>')
    same_day: dict[date, int] = {}
    for dot in dots:
        same_day[dot.day] = same_day.get(dot.day, 0) + 1
    placed: dict[date, int] = {}
    spots = []
    for dot in dots:
        k, n = placed.get(dot.day, 0), same_day[dot.day]
        placed[dot.day] = k + 1
        centre, spread = x_of(dot.day), (n - 1) / 2 * 11
        centre = min(left + plot_w - spread, max(left + spread, centre))  # the whole day's group stays inside
        x = centre + (k - (n - 1) / 2) * 11
        spots.append((dot.day, x, y_of(dot.value)))
        body.append(f'<a href="{escape(dot.href)}" class="chart-mark" aria-label="{escape(dot.text)}">'
                    f'<title>{escape(dot.text)}</title>'
                    f'<circle class="chart-dot" cx="{x:.1f}" cy="{y_of(dot.value):.1f}" r="5.5"/></a>')
    if line and len(spots) > 1:  # drawn under the dots; a long gap between readings breaks it
        ordered = sorted(spots, key=lambda spot: (spot[0], spot[1]))
        runs, run = [], [ordered[0]]
        for before, after in zip(ordered, ordered[1:]):
            if gap_days is not None and (after[0] - before[0]).days > gap_days:
                runs.append(run)
                run = []
            run.append(after)
        runs.append(run)
        lines = ['<polyline class="chart-line" aria-hidden="true" fill="none" points="'
                 + " ".join(f"{x:.1f},{y:.1f}" for _, x, y in r) + '"/>' for r in runs if len(r) > 1]
        first_mark = next(i for i, part in enumerate(body) if part.startswith("<a "))
        body[first_mark:first_mark] = lines
    if average and average[0]:  # the smoothed line, over the dots, broken where days are missing (decision 0355)
        ordered = sorted(average[0])
        runs, run = [], [ordered[0]]
        for before, after in zip(ordered, ordered[1:]):
            if (after[0] - before[0]).days > average[2]:
                runs.append(run)
                run = []
            run.append(after)
        runs.append(run)
        body += [f'<polyline class="chart-smoothed" aria-hidden="true" fill="none" stroke-width="3" points="'
                 + " ".join(f"{x_of(d):.1f},{y_of(v):.1f}" for d, v in r) + '"/>' for r in runs if len(r) > 1]
        end_day, end_value = ordered[-1]
        ey = y_of(end_value)
        label_y = ey - 9 if ey - 9 > top_pad + 2 else ey + SMALL + 6
        body.append(f'<text x="{left + plot_w}" y="{label_y:.1f}" font-size="{SMALL}" text-anchor="end" '
                    f'class="chart-label chart-smoothed-label">{escape(average[1])}</text>')
    return _svg(chart_id, height, title, description, body)


@dataclass
class PeriodBar:
    """One period's bar (decision 0124): its short and full names, its value (None when there is nothing to draw),
    the words printed beside it, the row of the table it matches, and whether the period is still going on."""
    label: str
    full: str
    value: float | None
    text: str
    href: str
    so_far: bool = False


PERIOD_ROW = 26  # one period: its name on the left, the bar and its value on the right
PERIOD_LEFT = 96  # room for "From 16 Nov" or "Tue 17 Nov"


def period_chart(chart_id: str, title: str, description: str, bars: list[PeriodBar], axis_label: str,
                 unit: str, whole: bool = False) -> Markup:
    """Bars over time, oldest first from the top, from zero, each period named on the left and its value printed
    beside its bar. A period with nothing to draw has no bar, a dashed empty box and its words ("nothing
    recorded"); a period still going on is striped and its words say "so far", so neither depends on colour."""
    top, _ = axis_steps(max((b.value or 0 for b in bars), default=0), most=2)
    if whole:  # counts: a scale of whole entries, never "0.5 doses"
        top = max(2, math.ceil(top))
        top += top % 2
    left, right = PERIOD_LEFT + 4, 64  # room on the right for the longest value, like "1,250 g"
    span = WIDTH - left - right
    pattern = f"{chart_id}-so-far"
    body = [f'<defs><pattern id="{pattern}" width="6" height="6" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)"><rect width="6" height="6" class="chart-bar-so-far-bg"/>'
            f'<line x1="0" y1="0" x2="0" y2="6" class="chart-bar-so-far-line" stroke-width="3"/></pattern></defs>']
    for i, bar in enumerate(bars):
        y = i * PERIOD_ROW + 4
        said = f"{bar.full}: {bar.text}" + (" so far" if bar.so_far and bar.value else "")
        body.append(f'<a href="{escape(bar.href)}" class="chart-mark" aria-label="{escape(said)}">'
                    f'<title>{escape(said)}</title>'
                    f'<text x="{PERIOD_LEFT}" y="{y + 15}" font-size="{SMALL}" text-anchor="end" '
                    f'class="chart-label">{escape(bar.label)}</text>')
        if bar.value:
            length = max(2.0, span * bar.value / top)
            fill = f' style="fill: url(#{pattern})"' if bar.so_far else ""  # stripes beat the plain fill
            body.append(f'<rect class="chart-bar{" chart-bar-so-far" if bar.so_far else ""}"{fill} x="{left}" '
                        f'y="{y + 3}" width="{length:.1f}" height="16" rx="2"/>'
                        f'<text x="{left + length + 5:.1f}" y="{y + 15}" font-size="{SMALL}" class="chart-value">'
                        f'{escape(bar.text)}</text>')
        else:  # no bar: an empty dashed box and the words, never a zero that looks like a measurement
            body.append(f'<rect class="chart-none" x="{left}" y="{y + 5}" width="10" height="12" fill="none"/>'
                        f'<text x="{left + 15}" y="{y + 15}" font-size="{SMALL}" class="chart-none-text">'
                        f'{escape(bar.text)}</text>')
        body.append("</a>")
    axis = len(bars) * PERIOD_ROW + 8
    body.append(f'<line class="chart-axis" x1="{left}" x2="{left + span}" y1="{axis}" y2="{axis}"/>')
    for value, anchor, x in ((0, "start", left), (top / 2, "middle", left + span / 2), (top, "end", left + span)):
        body.append(f'<line class="chart-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{axis}" y2="{axis + 5}"/>'
                    f'<text x="{x:.1f}" y="{axis + 5 + SMALL + 2}" font-size="{SMALL}" text-anchor="{anchor}">'
                    f'{number_text(value)}{escape(" " + unit if unit else "")}</text>')
    body.append(f'<text x="{left + span / 2:.1f}" y="{axis + 2 * SMALL + 14}" font-size="{SMALL}" '
                f'text-anchor="middle" class="chart-axis-title">{escape(axis_label)}</text>')
    return _svg(chart_id, axis + 2 * SMALL + 22, title, description, body)



@dataclass
class WeekMark:
    """One week's column on a shared week axis (decision 0151): its first day, its value (None when there is
    nothing to draw), whether it is a complete week (a plain column) or partial (striped), its words and its row."""
    start: date
    value: float | None
    complete: bool
    text: str
    href: str
    end: date | None = None  # a longer period's last day, such as a month's (decision 0197); a week otherwise


@dataclass
class WeekAxis:
    """The one week axis two charts share (decision 0151): from the first week's first day to the last week's last
    day, with the same margins, so a week sits at the same place in both."""
    first: date
    last: date
    left: int = 46
    right: int = 18

    @property
    def width(self) -> float:
        return WIDTH - self.left - self.right

    def x_of(self, day: date, part: float = 0.5) -> float:
        """Where a day sits: its middle by default, its start with part = 0."""
        days = (self.last - self.first).days + 1
        return self.left + self.width * ((day - self.first).days + part) / days


def _value_axis(body: list[str], axis: WeekAxis, top_pad: float, plot_h: float, top: float, step: float,
                unit: str) -> None:
    """A value axis from zero with a labelled line at each round step, and its unit above it, as the dots chart."""
    for i in range(round(top / step) + 1):
        value = step * i
        y = top_pad + plot_h * (1 - value / top)
        body.append(f'<line class="chart-grid" x1="{axis.left}" x2="{axis.left + axis.width:.1f}" y1="{y:.1f}" '
                    f'y2="{y:.1f}"/><text x="{axis.left - 6}" y="{y + 4:.1f}" font-size="{SMALL}" '
                    f'text-anchor="end">{number_text(value)}</text>')
    body.append(f'<text x="{axis.left - 6}" y="{SMALL + 2}" font-size="{SMALL}" text-anchor="end" '
                f'class="chart-axis-title">{escape(unit)}</text>')


def _week_ticks(body: list[str], axis: WeekAxis, base: float, axis_label: str, show_date) -> None:
    """The shared date axis: its first and last day, the same in both charts."""
    body.append(f'<line class="chart-axis" x1="{axis.left}" x2="{axis.left + axis.width:.1f}" y1="{base}" '
                f'y2="{base}"/>')
    for day, x, anchor in ((axis.first, axis.left, "start"), (axis.last, axis.left + axis.width, "end")):
        body.append(f'<line class="chart-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{base}" y2="{base + 5}"/>'
                    f'<text x="{x:.1f}" y="{base + 5 + SMALL + 2}" font-size="{SMALL}" text-anchor="{anchor}">'
                    f'{escape(show_date(day))}</text>')
    body.append(f'<text x="{axis.left + axis.width / 2:.1f}" y="{base + 2 * SMALL + 16}" font-size="{SMALL}" '
                f'text-anchor="middle" class="chart-axis-title">{escape(axis_label)}</text>')


def week_columns_chart(chart_id: str, title: str, description: str, marks: list[WeekMark], axis: WeekAxis,
                       axis_label: str, unit: str, show_date) -> Markup:
    """One amount per week as columns from zero on the shared week axis (decision 0151). A complete week is a plain
    column; a partial one is striped, so it is never read as a whole week; a week with no entries has no column,
    only a dashed box at the base, so it never looks like a zero that was measured."""
    top_pad, height, bottom = 26, 190, 52
    plot_h = height - top_pad - bottom
    top, step = axis_steps(max((m.value or 0 for m in marks), default=0), most=4)
    pattern = f"{chart_id}-partial"
    body = [f'<defs><pattern id="{pattern}" width="6" height="6" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)"><rect width="6" height="6" class="chart-bar-so-far-bg"/>'
            f'<line x1="0" y1="0" x2="0" y2="6" class="chart-bar-so-far-line" stroke-width="3"/></pattern></defs>']
    _value_axis(body, axis, top_pad, plot_h, top, step, unit)
    base = top_pad + plot_h
    for mark in marks:
        last = mark.end or mark.start + timedelta(days=6)
        x0, x1 = axis.x_of(mark.start, 0), axis.x_of(last + timedelta(days=1), 0)
        width = max(2.0, (x1 - x0) * 0.72)
        x = x0 + ((x1 - x0) - width) / 2
        body.append(f'<a href="{escape(mark.href)}" class="chart-mark" aria-label="{escape(mark.text)}">'
                    f'<title>{escape(mark.text)}</title>')
        if mark.value:
            h = max(2.0, plot_h * mark.value / top)
            striped = "" if mark.complete else f' style="fill: url(#{pattern})"'  # stripes beat the plain fill
            body.append(f'<rect class="chart-bar{"" if mark.complete else " chart-bar-so-far"}"{striped} '
                        f'x="{x:.1f}" y="{base - h:.1f}" width="{width:.1f}" height="{h:.1f}" rx="1"/>')
        else:
            body.append(f'<rect class="chart-none" x="{x:.1f}" y="{base - 6:.1f}" width="{width:.1f}" height="6" '
                        f'fill="none"/>')
        body.append("</a>")
    _week_ticks(body, axis, base, axis_label, show_date)
    return _svg(chart_id, height, title, description, body)


def week_dots_chart(chart_id: str, title: str, description: str, dots: list[Dot], axis: WeekAxis, axis_label: str,
                    unit: str, show_date, gap_days: int) -> Markup:
    """Readings as dots on their actual dates on the shared week axis (decision 0151), the scale from zero. A thin
    line joins readings next to each other in time and breaks where they are more than `gap_days` apart: nothing
    is guessed for the dates between."""
    top_pad, height, bottom = 26, 190, 52
    plot_h = height - top_pad - bottom
    top, step = axis_steps(max((d.value for d in dots), default=0), most=4)
    body: list[str] = []
    _value_axis(body, axis, top_pad, plot_h, top, step, unit)
    base = top_pad + plot_h
    _week_ticks(body, axis, base, axis_label, show_date)
    spots = [(d, axis.x_of(d.day), top_pad + plot_h * (1 - d.value / top)) for d in sorted(dots, key=lambda d: d.day)]
    runs, run = [], spots[:1]
    for before, after in zip(spots, spots[1:]):
        if (after[0].day - before[0].day).days > gap_days:
            runs.append(run)
            run = []
        run.append(after)
    runs.append(run)
    body += ['<polyline class="chart-line" aria-hidden="true" fill="none" points="'
             + " ".join(f"{x:.1f},{y:.1f}" for _, x, y in r) + '"/>' for r in runs if len(r) > 1]
    for dot, x, y in spots:
        body.append(f'<a href="{escape(dot.href)}" class="chart-mark" aria-label="{escape(dot.text)}">'
                    f'<title>{escape(dot.text)}</title><circle class="chart-dot" cx="{x:.1f}" cy="{y:.1f}" '
                    f'r="4.5"/></a>')
    return _svg(chart_id, height, title, description, body)


@dataclass
class Point:
    """One day's pair in Compare two measures (decision 0215): the first measure across, the second up, the words a
    screen reader hears and the row of the table it matches."""
    x: float
    y: float
    text: str
    href: str


def scatter_chart(chart_id: str, title: str, description: str, points: list[Point], x_label: str,
                  y_label: str, line: tuple[float, float, str] | None = None) -> Markup:
    """Each pair as a dot: the first measure across, the second up, each axis fitted around its values and labelled
    with round numbers, so the axes say where they start. Dots that land on the same spot are drawn once over the
    other and every one is in the table; nothing is drawn between them unless a plain straight line is given as
    (slope, intercept, label) (decision 0356), which is drawn across the dots and named on the picture."""
    left, right, top_pad, bottom = 46, 18, 26, 52
    height = 280
    plot_w, plot_h = WIDTH - left - right, height - top_pad - bottom
    first_x, last_x = min((p.x for p in points), default=0), max((p.x for p in points), default=1)
    ys = [p.y for p in points]
    if line and points:
        ys += [line[0] * first_x + line[1], line[0] * last_x + line[1]]
    x_low, x_high, x_step = fitted_steps(first_x, last_x)
    y_low, y_high, y_step = fitted_steps(min(ys, default=0), max(ys, default=1))

    def x_of(value: float) -> float:
        return left + plot_w * (value - x_low) / (x_high - x_low)

    def y_of(value: float) -> float:
        return top_pad + plot_h * (1 - (value - y_low) / (y_high - y_low))

    body = []
    for i in range(round((y_high - y_low) / y_step) + 1):
        value = y_low + y_step * i
        y = y_of(value)
        body.append(f'<line class="chart-grid" x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" y2="{y:.1f}"/>'
                    f'<text x="{left - 6}" y="{y + 4:.1f}" font-size="{SMALL}" text-anchor="end">'
                    f'{number_text(value)}</text>')
    body.append(f'<text x="{left - 6}" y="{SMALL + 2}" font-size="{SMALL}" text-anchor="start" '
                f'class="chart-axis-title">{escape(y_label)}</text>')
    base = top_pad + plot_h
    body.append(f'<line class="chart-axis" x1="{left}" x2="{left + plot_w}" y1="{base}" y2="{base}"/>')
    count = round((x_high - x_low) / x_step)
    every = max(1, math.ceil((count + 1) / 5))  # at most about five labels across a phone-sized picture
    for i in range(0, count + 1, every):
        value = x_low + x_step * i
        x = x_of(value)
        body.append(f'<line class="chart-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{base}" y2="{base + 5}"/>'
                    f'<text x="{x:.1f}" y="{base + 5 + SMALL + 2}" font-size="{SMALL}" text-anchor="middle">'
                    f'{number_text(value)}</text>')
    body.append(f'<text x="{left + plot_w / 2:.1f}" y="{base + 2 * SMALL + 16}" font-size="{SMALL}" '
                f'text-anchor="middle" class="chart-axis-title">{escape(x_label)}</text>')
    if line and points:
        body.append(f'<line class="chart-smoothed chart-fit" aria-hidden="true" stroke-width="3" '
                    f'x1="{x_of(first_x):.1f}" y1="{y_of(line[0] * first_x + line[1]):.1f}" '
                    f'x2="{x_of(last_x):.1f}" y2="{y_of(line[0] * last_x + line[1]):.1f}"/>')
        body.append(f'<text x="{left + plot_w}" y="{top_pad - 8}" font-size="{SMALL}" text-anchor="end" '
                    f'class="chart-label chart-smoothed-label">{escape(line[2])}</text>')
    for point in points:
        body.append(f'<a href="{escape(point.href)}" class="chart-mark" aria-label="{escape(point.text)}">'
                    f'<title>{escape(point.text)}</title>'
                    f'<circle class="chart-dot chart-pair" cx="{x_of(point.x):.1f}" cy="{y_of(point.y):.1f}" r="4"/></a>')
    return _svg(chart_id, height, title, description, body)
