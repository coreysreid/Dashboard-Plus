"""Smoothed over N days (decision 0355): one day-by-day measure as dots with its moving average drawn over them as a named line, and the same days in a table; days with no value are skipped, never counted as 0."""
from __future__ import annotations

from datetime import date

from flask import current_app, render_template, request

from dashboard.core import analysis, dates, outcomes
from dashboard.web import charts
from dashboard.web.chart_analysis import RANGES, _choices, _note_words, _with_unit, analysis_pages, period

DEFAULT_DAYS = 7


def smooth_days(raw: str) -> int:
    """The chosen number of days, always one from the fixed list."""
    return int(raw) if raw.isdigit() and int(raw) in analysis.SMOOTH_CHOICES else DEFAULT_DAYS


def smooth_view(conn, registry: dict, value: str, range_key: str, days: int, today: date) -> dict:
    """Everything Smoothed shows for one measure, a date range and a window: the sentence, the chart and its table."""
    choices = _choices(conn, registry)
    result = {"choices": choices, "first": value, "ranges": RANGES, "range": range_key if range_key in RANGES else "1y",
              "error": None, "chosen": False, "days": days, "windows": analysis.SMOOTH_CHOICES}
    if not value:
        return result
    choice = next((c for c in choices if c["value"] == value), None)
    if choice is None:
        result["error"] = "Choose something to look at from the list."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [choice], range_key, today)
    said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
    skipped, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
    part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
    style = dates.household_style(conn)
    smooth = analysis.moving_average(part.values, days)
    name, unit = _with_unit(choice["name"], part.unit), part.unit
    left_out = [_note_words(choice["name"].split(": ")[0], note, style) for note in skipped]
    if part.other_units:
        left_out.append(f"{part.other_units} in another unit, not {part.unit}, and their days (never converted)")
    if part.no_amount:
        left_out.append(f"{part.no_amount} with no amount, and their days")
    label = f"Smoothed over {days} days"
    result.update({"chosen": True, "name": name, "unit": unit, "period": period_words, "label": label,
                   "count": len(part.values), "points": len(smooth), "left_out": left_out, "rows": [], "chart": None,
                   "words": (f"{label}: each point on the line is the average of that day and the {days - 1} days "
                             f"before it, using only the days with a value."),
                   "rule": (f"A day with nothing recorded is skipped, never counted as 0. A point is drawn only when at "
                            f"least {(days + 1) // 2} of its {days} days have a value.")})
    if len(smooth) < 2:
        result["headline"] = (f"Not enough days to draw a line smoothed over {days} days yet: "
                              f"{len(part.values)} day{'' if len(part.values) == 1 else 's'} with a value in these dates.")
        return result
    result["headline"] = f"{label}: {len(smooth)} points drawn from {len(part.values)} days with a value."
    rows, dots = [], []
    for n, day in enumerate(sorted(part.values), start=1):
        when = dates.show(day.isoformat(), style)
        shown = part.values[day]
        average = smooth.get(day)
        rows.append({"id": f"analysis-smooth-row-{n}", "day": when, "value": charts.number_text(shown),
                     "average": None if average is None else charts.number_text(round(average, 2))})
        text = (f"{when}: {charts.number_text(shown)} {unit}".strip()
                + ("" if average is None else f"; {label.lower()}: {charts.number_text(round(average, 2))} {unit}".rstrip()))
        dots.append(charts.Dot(day, shown, text, f"#analysis-smooth-row-{n}"))
    description = (f"{len(dots)} days, each a dot, with a thick line named “{label}” over them, {len(smooth)} points. "
                   f"The same days are in the table below.")
    result["rows"] = rows
    result["chart"] = charts.dot_chart("analysis-smooth", f"{name}, {label.lower()}", description, dots, "Day", unit,
                                       lambda d: dates.show(d.isoformat(), style),
                                       average=(sorted(smooth.items()), label, days))
    return result


@analysis_pages.get("/analysis/smoothed")
def smooth_page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = smooth_view(conn, registry, request.args.get("first", ""), request.args.get("range", "1y"),
                        smooth_days(request.args.get("days", "")), current_app.config["TODAY"]())
    return render_template("analysis_smooth.html", page=shown), 400 if shown["error"] else 200
