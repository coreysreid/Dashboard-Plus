"""Scatter plot (decision 0339, 0356): choose any two day-by-day measures Analysis offers, see one dot for each day that has both and the same days in a table, with the number of days, how closely they move together in words and what a scatter plot cannot say."""
from __future__ import annotations

from datetime import date
from urllib.parse import urlencode

from flask import current_app, render_template, request

from dashboard.core import analysis, dates, outcomes
from dashboard.web import charts
from dashboard.web.chart_analysis import (RANGES, _choices, _note_words, _with_unit, analysis_pages, period)

from dashboard.web.settings_detail_page import shows

LINE_LABEL = "Straight line through the dots"
SCATTER_CAVEAT = "A scatter plot shows two measures that moved together. It does not show that one caused the other."


def days_words(count: int) -> str:
    """How many days have both, in the words the page always uses."""
    if count == 0:
        return "No days have both."
    return f"Only {count} day has both." if count == 1 else f"Only {count} days have both."


def closeness(xs: list[float], ys: list[float]) -> tuple[str, float | None]:
    """The plain sentence about how closely two lists of days move together, and r (None when no number is given)."""
    count = len(xs)
    if count < analysis.CLOSE_MINIMUM_DAYS:
        return "Not enough days with both to say.", None
    r = analysis.pearson(xs, ys)
    if r is None:
        return f"Across {count} days: one of them stayed the same every day, so there is no number to give.", None
    return (f"Across {count} days they move {analysis.closeness_words(r)} "
            f"(correlation {analysis.number_words(r)})."), r


def scatter_view(conn, registry: dict, x_value: str, y_value: str, range_key: str, today: date,
                 numbers=lambda: True) -> dict:
    """Everything the page shows for two measures and a date range: the choices, the days with both as dots and as
    table rows, the count, and what was left out. How closely they move together (decision 0356) is one plain sentence, and a straight line is drawn only with
    enough days; nothing is explained. `numbers` says whether this person's detail level shows that line (decision 0379),
    and is asked only when there is one; the number shows at every level (decision 0385)."""
    choices = _choices(conn, registry)
    by_value = {c["value"]: c for c in choices}
    result = {"choices": choices, "first": x_value, "second": y_value, "ranges": RANGES,
              "range": range_key if range_key in RANGES else "1y", "error": None, "chosen": False}
    if not x_value and not y_value:
        return result
    if (x_value in by_value and not y_value) or (y_value in by_value and not x_value):
        return result
    across, up = by_value.get(x_value), by_value.get(y_value)
    if across is None or up is None:
        result["error"] = "Choose a measure for across and a measure for up from the lists."
        return result
    if x_value == y_value:
        result["error"] = "Choose two different measures: one against itself is only a straight line."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [across, up], range_key, today)
    said = [outcomes.current(conn, analysis.complete_key(c["measure"], c["subject"])) for c in (across, up)]
    skips = [analysis.skipped_notes(conn, registry, c["measure"], c["subject"], start, today) for c in (across, up)]
    one = analysis.series(conn, across["measure"], across["subject"], start, today, said[0], skips[0][1])
    two = analysis.series(conn, up["measure"], up["subject"], start, today, said[1], skips[1][1])
    style = dates.household_style(conn)
    both = sorted(day for day in one.values if day in two.values)
    across_name, up_name = _with_unit(across["name"], one.unit), _with_unit(up["name"], two.unit)
    left_out, done = [], set()
    for choice, (notes, _) in ((across, skips[0]), (up, skips[1])):
        for note in notes:
            if (note.table, note.id) not in done:
                done.add((note.table, note.id))
                left_out.append(_note_words(choice["name"].split(": ")[0], note, style))
    for name, part in ((across["name"], one), (up["name"], two)):
        if part.other_units:
            left_out.append(f"{name}: {part.other_units} in another unit, not {part.unit}, and their days "
                            f"(never converted)")
        if part.no_amount:
            left_out.append(f"{name}: {part.no_amount} with no amount, and their days")
    chart_id = "scatter"
    rows, points = [], []
    for n, day in enumerate(both, start=1):
        when = dates.show(day.isoformat(), style)
        x, y = one.values[day], two.values[day]
        rows.append({"id": f"{chart_id}-row-{n}", "day": when, "x": charts.number_text(x), "y": charts.number_text(y)})
        text = f"{when}: {charts.number_text(x)} {one.unit}, {charts.number_text(y)} {two.unit}".replace(" ,", ",").strip()
        points.append(charts.Point(x, y, text, f"#{chart_id}-row-{n}"))
    count = len(points)
    close_words, r = closeness([one.values[day] for day in both], [two.values[day] for day in both])
    # The number always stands beside its words (decision 0385); the straight line keeps its detail level (0379).
    fit = (analysis.straight_line([one.values[day] for day in both], [two.values[day] for day in both])
           if r is not None and numbers() else None)
    result.update({"close": close_words, "line": bool(fit)})
    result.update({"chosen": True, "across": across_name, "up": up_name, "count": count, "rows": rows,
                   "days": days_words(count), "caveat": SCATTER_CAVEAT, "left_out": left_out, "period": period_words,
                   "x_unit": one.unit, "y_unit": two.unit, "chart_id": chart_id,
                   "description": (f"A scatter plot with {count} dot{'' if count == 1 else 's'}, one for each day "
                                   f"that has both: {across_name} across and {up_name} up. The same days are in the "
                                   f"table below."),
                   "compare": "/analysis?" + urlencode({"first": x_value, "second": y_value})})
    if points:
        result["chart"] = charts.scatter_chart(chart_id, f"{across_name} and {up_name}", result["description"],
                                               points, across_name, up_name,
                                               (fit[0], fit[1], LINE_LABEL) if fit else None)
    return result


@analysis_pages.get("/analysis/scatter-plot")
def scatter_page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = scatter_view(conn, registry, request.args.get("first", ""), request.args.get("second", ""),
                         request.args.get("range", "1y"), current_app.config["TODAY"](),
                         numbers=lambda: shows("correlation"))
    return render_template("analysis_scatter.html", page=shown), 400 if shown["error"] else 200
