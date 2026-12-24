"""Compare two measures (decision 0215): two of a household's own day-by-day measures lined up, rank correlation at the same day and up to a week later, at least 20 days, Holm's correction, never a cause; one measure by day of the week (0217) or by month of the year (0282); a note's days left out on the household's ask (0218); when a measure shifted (0219); which way a measure tended to go (0269)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from dashboard.core import bars, chart_notes, daily, db, units_custom
from dashboard.core.schema import target_table

MINIMUM_DAYS = 20  # DESIGN 10.3, guardrail 1: nothing is said about fewer days with both measures
LAGS = range(0, 8)  # the same day, then the second measure 1 to 7 days later
ALPHA = 0.05


@dataclass
class Measure:
    """Something recorded day by day that can be compared: a `bars` rule (how often, or how much in one unit) or a
    dots `chart` (a reading, averaged over the day). `key` names it in a page's address."""
    key: str
    kind: str  # "bars" or "dots"
    info: object
    rule: dict
    title: str

    @property
    def subject_table(self) -> str | None:
        per = self.rule.get("per")
        if not per:
            return None
        return target_table(self.info.module.name, self.info.table.columns[per])


@dataclass
class Series:
    """One measure for one subject: a value for each day that has one, its unit, and what was left out and why."""
    values: dict[date, float] = field(default_factory=dict)
    unit: str = ""
    other_units: int = 0  # entries or readings in another unit: never converted, never added
    no_amount: int = 0  # entries with no amount: counted for "how often", never read as zero for "how much"
    zero_days: int = 0  # empty days counted as 0 because the household said every entry is in for them
    skipped: int = 0  # days with a value, or an empty day that would count as 0, left out on the household's ask (0218)


@dataclass
class Lag:
    """The two measures lined up with the second one `days` later: how many days pair up and how they moved."""
    days: int
    pairs: list[tuple[date, float, date, float]]
    rho: float | None = None  # Spearman's rank correlation
    r: float | None = None  # Pearson's correlation, shown beside it
    p: float | None = None  # two-sided, before correction
    adjusted: float | None = None  # after Holm's correction over every lag tested

    @property
    def tested(self) -> bool:
        return self.rho is not None

    @property
    def clear(self) -> bool:
        return self.adjusted is not None and self.adjusted < ALPHA


def measures(registry: dict) -> list[Measure]:
    """Every measure that may be compared: bars and dots charts on lists that are neither private nor health
    records (decisions 0120 and 0145), never money (Spent per month is shown only after Show, 0128), never a private
    amount, never a calendar of done days read from history, and never a running total such as an odometer or a
    meter (a compare marked `running`, or a chart with `running = true`, decision 0244)."""
    running = set()  # a running total, like an odometer, only climbs: it would line up with anything over time
    for info in registry.values():
        rule = info.table.compare
        if rule and rule.get("running"):
            other, _, name = str(rule["with"]).rpartition(".")
            running.add(f"{other or info.module.name}__{name}")
    found = []
    for info in sorted(registry.values(), key=lambda i: i.name):
        table = info.table
        if table.private or table.health:
            continue
        for rule in table.bars:
            amount = table.columns.get(rule.get("amount") or "")
            if rule.get("money") or rule.get("history") or (amount is not None and amount.sensitive):
                continue
            found.append(Measure(f"bars.{info.name}.{rule['key']}", "bars", info, rule, rule["title"]))
        chart = table.chart
        if chart and chart.get("kind") == "dots" and not table.columns[chart["y"]].sensitive \
                and info.name not in running and not chart.get("running"):
            what = chart["what"][0]
            found.append(Measure(f"dots.{info.name}", "dots", info, chart, what[:1].upper() + what[1:]))
    return found


def find(registry: dict, key: str) -> Measure | None:
    return next((m for m in measures(registry) if m.key == key), None)


def _day_of(value) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def complete_key(measure: Measure, subject_id: int | None) -> str:
    """The name the household's "every entry is in" is kept under for one measure of one record."""
    return f"analysis.{measure.key}.{subject_id if subject_id is not None else 'all'}"


def complete_days(said: dict | None, start: date, end: date) -> tuple[date, date] | None:
    """The days from `start` to `end` the household said every entry is in for, or None."""
    if not said:
        return None
    first, last = max(start, date.fromisoformat(said["since"])), min(end, date.fromisoformat(said["through"]))
    return (first, last) if first <= last else None


def _fill(result: Series, covered: tuple[date, date] | None, unknown: set[date]) -> None:
    """Count an empty day as 0 only inside the dates the household said are complete, and never a day that has
    entries this measure can't add up (another unit, no amount)."""
    if covered is None:
        return
    day = covered[0]
    while day <= covered[1]:
        if day not in result.values and day not in unknown:
            result.values[day] = 0.0
            result.zero_days += 1
        day += timedelta(days=1)


def series(conn, measure: Measure, subject_id: int | None, start: date, end: date, said: dict | None = None,
           skip: set[date] | None = None) -> Series:
    """The measure's days, less any day in `skip`: the days of notes the household asked to leave out (0218)."""
    result = _series(conn, measure, subject_id, start, end, said, skip or set())
    for day in skip or ():
        if day in result.values:
            del result.values[day]
            result.skipped += 1
    return result


def skipped_notes(conn, registry: dict, measure: Measure, subject_id: int | None, start: date,
                  end: date) -> tuple[list, set[date]]:
    """The household's notes about this measure's record that ask for their days to be left out (decision 0218),
    and every one of those days from `start` to `end`."""
    subject_table = measure.subject_table
    if subject_table is None or subject_id is None:
        return [], set()
    found = [n for n in chart_notes.notes(conn, registry, subject_table, subject_id, start.isoformat(),
                                          end.isoformat()) if n.leave_out]
    days: set[date] = set()
    for note in found:
        day = max(note.start, start)
        while day <= min(note.end, end):
            days.add(day)
            day += timedelta(days=1)
    return found, days


def _series(conn, measure: Measure, subject_id: int | None, start: date, end: date, said: dict | None,
            skip: set[date]) -> Series:
    """One subject's value for each day from `start` to `end` that has one. A day with nothing recorded has no
    value: it is left out, never counted as zero, unless it is inside dates `said` holds (the household's word that
    every entry is in, decision 0185's statement kept for this measure). "How much" adds amounts in one unit only,
    the latest entry's; a reading averages that day's readings in the latest reading's unit and is never filled."""
    result = Series()
    covered = complete_days(said, start, end) if measure.kind == "bars" else None
    if measure.kind == "bars":
        rule = measure.rule
        rows = bars.entries(conn, measure.info, rule, subject_id, start, end, daily.household_zone(conn))
        if rule["measure"] == "count":
            for entry in rows:
                result.values[entry["_day"]] = result.values.get(entry["_day"], 0) + 1
            result.unit = rule["entry"][1]
            _fill(result, covered, skip)  # a day left out is never filled with 0
            return result
        found = [bars.Period(start, end, entries=rows)]
        result.unit = next(iter(bars.units(rule, found)), "")
        turner = units_custom.turner(conn, measure.info) if not rule.get("money") else None  # decision 0383
        totals: dict[date, Decimal] = {}
        unknown: set[date] = set()
        for entry in rows:
            value, unit = bars.value_of(rule, entry), bars.unit_of(rule, entry)
            if value is None or not unit:
                result.no_amount += 1
                unknown.add(entry["_day"])
            elif unit != result.unit and (turner is None or (times := turner.factor(entry, unit, result.unit)) is None):
                result.other_units += 1
                unknown.add(entry["_day"])
            else:
                value = value if unit == result.unit else units_custom.turned(value, times)
                totals[entry["_day"]] = totals.get(entry["_day"], Decimal(0)) + value
        result.values = {day: float(total) for day, total in totals.items() if day not in unknown}
        _fill(result, covered, unknown | skip)
        return result
    rule, columns = measure.rule, measure.info.table.columns
    x, y = columns[rule["x"]], columns[rule["y"]]
    unit_column = columns.get(rule.get("unit") or "")
    unit_sql = f", {unit_column.name} AS unit" if unit_column is not None else ""
    select = (f"SELECT substr({x.name}, 1, 10) AS day, {y.name} AS value{unit_sql}, {rule['per']} AS _per "
              f"FROM {measure.info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' ")
    within = (f"AND substr({x.name}, 1, 10) >= ? AND substr({x.name}, 1, 10) <= ? AND {y.name} IS NOT NULL "
              f"ORDER BY {x.name}, id")
    if db.keeps_reads(conn):  # every record's readings in one question, this record's kept (decision 0225)
        rows = [dict(r) for r in db.kept_rows(conn, select + within, (start.isoformat(), end.isoformat()))
                if r["_per"] is not None and str(r["_per"]) == str(subject_id)]
    else:
        rows = [dict(r) for r in conn.execute(select + f"AND {rule['per']} = ? " + within,
                                              (subject_id, start.isoformat(), end.isoformat()))]
    latest = rows[-1].get("unit") if rows and unit_column is not None else None
    if unit_column is not None:
        result.unit = str(latest or "")
    else:
        result.unit = y.unit or ""
    days: dict[date, list[float]] = {}
    for row in rows:
        day = _day_of(row["day"])
        if day is None:
            continue
        if unit_column is not None and row.get("unit") != latest:
            result.other_units += 1
            continue
        days.setdefault(day, []).append(float(row["value"]))
    result.values = {day: sum(v) / len(v) for day, v in days.items()}
    return result


# ---- the arithmetic, standard library only (decision 0005) -----------------------------------------------------

def ranks(values: list[float]) -> list[float]:
    """Rank from 1, ties sharing the average of their ranks."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            result[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return result


def pearson(xs: list[float], ys: list[float]) -> float | None:
    """Pearson's r, or None when either side never changes (nothing can be said)."""
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return None
    return max(-1.0, min(1.0, sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sxx * syy)))


CLOSE_MINIMUM_DAYS = 10  # How closely they move together (decision 0356): fewer days with both give no number


def straight_line(xs: list[float], ys: list[float]) -> tuple[float, float] | None:
    """The plain least-squares line as (slope, where it crosses x = 0), or None when across never changes."""
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return slope, my - slope * mx


def closeness_words(r: float) -> str:
    """Pearson's r in a household's words: closely, somewhat or hardly at all, and opposite directions when negative."""
    size = abs(r)
    if size < 0.3:
        return "hardly at all"
    how = "closely" if size >= 0.7 else "somewhat"
    return f"in opposite directions, {how}" if r < 0 else how


def number_words(r: float) -> str:
    """The number itself beside its words, to two places: "0.62", "-0.45", never "-0.00" (decision 0385)."""
    return f"{round(r, 2):.2f}".replace("-0.00", "0.00")


def spearman(xs: list[float], ys: list[float]) -> float | None:
    return pearson(ranks(xs), ranks(ys))


def _beta_fraction(a: float, b: float, x: float) -> float:
    """The continued fraction for the incomplete beta function (modified Lentz's method)."""
    tiny, qab, qap, qam = 1e-300, a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1 + aa * d
            d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1) < 1e-14:
            break
    return h


def incomplete_beta(a: float, b: float, x: float) -> float:
    """The regularised incomplete beta function I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _beta_fraction(a, b, x) / a
    return 1 - front * _beta_fraction(b, a, 1 - x) / b


def p_value(r: float, n: int) -> float:
    """Two-sided p for a correlation of `r` over `n` pairs, from Student's t with n - 2 degrees of freedom."""
    if abs(r) >= 1:
        return 0.0
    df = n - 2
    t2 = r * r * df / (1 - r * r)
    return incomplete_beta(df / 2, 0.5, df / (df + t2))


def holm(ps: list[float]) -> list[float]:
    """Holm's step-down correction: each p multiplied by how many are still untested, kept in order, at most 1."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adjusted, running = [0.0] * len(ps), 0.0
    for step, i in enumerate(order):
        running = max(running, min(1.0, ps[i] * (len(ps) - step)))
        adjusted[i] = running
    return adjusted


# ---- lining the two measures up --------------------------------------------------------------------------------

def lags(first: Series, second: Series) -> list[Lag]:
    """The pairs at each lag: a day of the first measure with the day `days` later of the second. A lag with at least
    MINIMUM_DAYS pairs and some change on both sides is tested; Holm's correction is over the lags tested."""
    found = []
    for days in LAGS:
        pairs = [(day, value, day + timedelta(days=days), second.values[day + timedelta(days=days)])
                 for day, value in sorted(first.values.items()) if day + timedelta(days=days) in second.values]
        lag = Lag(days, pairs)
        if len(pairs) >= MINIMUM_DAYS:
            xs, ys = [p[1] for p in pairs], [p[3] for p in pairs]
            lag.rho, lag.r = spearman(xs, ys), pearson(xs, ys)
            if lag.rho is not None:
                lag.p = p_value(lag.rho, len(pairs))
            else:
                lag.r = None
        found.append(lag)
    tested = [lag for lag in found if lag.p is not None]
    for lag, adjusted in zip(tested, holm([lag.p for lag in tested])):
        lag.adjusted = adjusted
    return found


def best(found: list[Lag]) -> Lag | None:
    """The lag to tell first: the clearest one that holds after correction (the smallest corrected p, then the
    shortest lag), else the same day when it was tested, else the tested lag with the most pairs."""
    clear = [lag for lag in found if lag.clear]
    if clear:
        return min(clear, key=lambda lag: (lag.adjusted, lag.days))
    tested = [lag for lag in found if lag.tested]
    if not tested:
        return None
    same_day = next((lag for lag in tested if lag.days == 0), None)
    return same_day or max(tested, key=lambda lag: (len(lag.pairs), -lag.days))


def strength(rho: float) -> str:
    """A correlation's size in words: no clear, weak, moderate or strong."""
    size = abs(rho)
    if size < 0.1:
        return "almost no"
    if size < 0.3:
        return "weak"
    if size < 0.5:
        return "moderate"
    return "strong"


# ---- one measure by day of the week (decision 0217) ------------------------------------------------------------

WEEKDAY_MINIMUM = 3  # each day of the week needs this many days with a value; 7 x 3 = 21, above MINIMUM_DAYS
WEEKDAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


@dataclass
class Weekday:
    """One day of the week: its number (Monday 0), its name and the values of the days that fell on it."""
    number: int
    values: list[float]

    @property
    def name(self) -> str:
        return WEEKDAY_NAMES[self.number]

    @property
    def mean(self) -> float | None:
        return sum(self.values) / len(self.values) if self.values else None

    @property
    def median(self) -> float | None:
        if not self.values:
            return None
        ordered, half = sorted(self.values), len(self.values) // 2
        return ordered[half] if len(ordered) % 2 else (ordered[half - 1] + ordered[half]) / 2


@dataclass
class ByWeekday:
    """A measure's days grouped by day of the week, in the household's week order, and the one test over them."""
    weekdays: list[Weekday]
    h: float | None = None  # Kruskal–Wallis H, with the correction for ties
    p: float | None = None

    @property
    def days(self) -> int:
        return sum(len(w.values) for w in self.weekdays)

    @property
    def short(self) -> list[Weekday]:
        return [w for w in self.weekdays if len(w.values) < WEEKDAY_MINIMUM]

    @property
    def tested(self) -> bool:
        return self.p is not None

    @property
    def clear(self) -> bool:
        return self.p is not None and self.p < ALPHA


def gamma_q(a: float, x: float) -> float:
    """The regularised upper incomplete gamma function Q(a, x): a series below a + 1, a continued fraction above."""
    if x <= 0:
        return 1.0
    front = math.exp(-x + a * math.log(x) - math.lgamma(a))
    if x < a + 1:
        term = total = 1 / a
        n = a
        for _ in range(500):
            n += 1
            term *= x / n
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return max(0.0, 1 - front * total)
    tiny = 1e-300
    b, c, d = x + 1 - a, 1 / tiny, 1 / (x + 1 - a)
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1 / (d if abs(d) > tiny else tiny)
        c = b + an / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return front * h


def kruskal_wallis(groups: list[list[float]]) -> tuple[float, float] | None:
    """Kruskal–Wallis H over the groups, corrected for ties, and its p from chi-squared with k - 1 degrees of
    freedom; None when every value is the same (nothing differs)."""
    values = [v for g in groups for v in g]
    n = len(values)
    every = ranks(values)
    ties = {}
    for v in values:
        ties[v] = ties.get(v, 0) + 1
    correction = 1 - sum(t ** 3 - t for t in ties.values()) / (n ** 3 - n)
    if correction <= 0:
        return None
    h, at = 0.0, 0
    for g in groups:
        total = sum(every[at:at + len(g)])
        h += total * total / len(g)
        at += len(g)
    h = (12 / (n * (n + 1)) * h - 3 * (n + 1)) / correction
    h = max(0.0, h)
    return h, gamma_q((len(groups) - 1) / 2, h / 2)


def by_weekday(part: Series, first_day: str = "monday") -> ByWeekday:
    """The days of one measure by day of the week, starting on the household's first day. The test is made only when
    every day of the week has at least WEEKDAY_MINIMUM days and the values are not all the same."""
    start = 6 if first_day == "sunday" else 0
    found = ByWeekday([Weekday((start + i) % 7, []) for i in range(7)])
    place = {w.number: w for w in found.weekdays}
    for day, value in sorted(part.values.items()):
        place[day.weekday()].values.append(value)
    if not found.short and found.days >= MINIMUM_DAYS:
        tested = kruskal_wallis([w.values for w in found.weekdays])
        if tested is not None:
            found.h, found.p = tested
    return found


# ---- one measure by month of the year (decision 0282) ----------------------------------------------------------

MONTH_MINIMUM = 3  # each month of the year needs this many days with a value
MONTH_YEARS = 2  # from at least this many different years, so one unusual year is never taken for a season
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")


@dataclass
class MonthOfYear:
    """One month of the year: its number (January 1), the values of the days that fell in it in any year, and the
    years those days came from."""
    number: int
    values: list[float]
    years: set[int]

    @property
    def name(self) -> str:
        return MONTH_NAMES[self.number - 1]

    @property
    def mean(self) -> float | None:
        return Weekday(0, self.values).mean

    @property
    def median(self) -> float | None:
        return Weekday(0, self.values).median


@dataclass
class ByMonthOfYear:
    """A measure's days grouped by month of the year, January first, and the one test over them."""
    months: list[MonthOfYear]
    h: float | None = None  # Kruskal–Wallis H, with the correction for ties
    p: float | None = None

    @property
    def days(self) -> int:
        return sum(len(m.values) for m in self.months)

    @property
    def short(self) -> list[MonthOfYear]:
        return [m for m in self.months if len(m.values) < MONTH_MINIMUM or len(m.years) < MONTH_YEARS]

    @property
    def tested(self) -> bool:
        return self.p is not None

    @property
    def clear(self) -> bool:
        return self.p is not None and self.p < ALPHA


def by_month_of_year(part: Series) -> ByMonthOfYear:
    """The days of one measure by month of the year. The test is made only when every month has at least
    MONTH_MINIMUM days from at least MONTH_YEARS different years and the values are not all the same."""
    found = ByMonthOfYear([MonthOfYear(n, [], set()) for n in range(1, 13)])
    for day, value in sorted(part.values.items()):
        month = found.months[day.month - 1]
        month.values.append(value)
        month.years.add(day.year)
    if not found.short and found.days >= MINIMUM_DAYS:
        tested = kruskal_wallis([m.values for m in found.months])
        if tested is not None:
            found.h, found.p = tested
    return found


# ---- when a measure changed (decision 0219) --------------------------------------------------------------------

CHANGE_SIDE_MINIMUM = 7  # a shift is named only with at least a week of days on each side of it


@dataclass
class Change:
    """The one place a measure's level shifted most (Pettitt's test): the first day after the shift, the values on
    each side, and the p value of the test over every place it could have been."""
    day: date
    before: list[float]
    after: list[float]
    p: float

    @property
    def clear(self) -> bool:
        return self.p < ALPHA and min(len(self.before), len(self.after)) >= CHANGE_SIDE_MINIMUM

    @property
    def up(self) -> bool:
        return Weekday(0, self.after).median > Weekday(0, self.before).median or (
            Weekday(0, self.after).median == Weekday(0, self.before).median
            and sum(self.after) / len(self.after) > sum(self.before) / len(self.before))


def pettitt(values: list[float]) -> tuple[int, float] | None:
    """Pettitt's test for one shift in level, from ranks (ties share a rank): the number of values before the most
    likely shift and the approximate two-sided p value, 2 exp(-6K^2 / (n^3 + n^2)), at most 1. None when every value
    is the same."""
    n = len(values)
    if n < 2 or len(set(values)) == 1:
        return None
    every = ranks(values)
    best_k, best, running = 0, -1.0, 0.0
    for k in range(1, n):
        running += every[k - 1]
        u = abs(2 * running - k * (n + 1))
        if u > best:
            best_k, best = k, u
    return best_k, min(1.0, 2 * math.exp(-6 * best * best / (n ** 3 + n ** 2)))


def change_point(part: Series) -> Change | None:
    """Where one measure's days shifted most, once it has MINIMUM_DAYS days; None below that or when nothing
    changes. Days are taken in date order; a day left out is simply not there."""
    days = sorted(part.values)
    if len(days) < MINIMUM_DAYS:
        return None
    values = [part.values[d] for d in days]
    found = pettitt(values)
    if found is None:
        return None
    k, p = found
    return Change(days[k], values[:k], values[k:], p)


# ---- which way one measure tended to go (decision 0269) ---------------------------------------------------------

TREND_SPAN_MINIMUM = 28  # a direction is named only when the days with a value cover at least four weeks


@dataclass
class Trend:
    """Which way one measure tended to go over its days: the Mann-Kendall test's two-sided p value for a steady
    rise or fall, the Theil-Sen slope (the middle of every pair of days' change a day), and the trend line's value
    on the first and last day. `span` counts the days from the first value to the last."""
    days: int
    span: int
    per_day: float
    p: float
    start: float
    end: float

    @property
    def clear(self) -> bool:
        return self.p < ALPHA and self.span >= TREND_SPAN_MINIMUM and self.per_day != 0

    @property
    def up(self) -> bool:
        return self.per_day > 0


def normal_p(z: float) -> float:
    """The two-sided p value of a standard normal score."""
    return math.erfc(abs(z) / math.sqrt(2))


def mann_kendall(values: list[float]) -> tuple[int, float] | None:
    """The Mann-Kendall test for a steady rise or fall, in time order: S (later minus earlier, counted by sign over
    every pair) and its two-sided p value from the normal approximation with ties allowed for and a continuity
    correction. None when every value is the same."""
    n = len(values)
    if n < 3 or len(set(values)) == 1:
        return None
    s = 0
    for i in range(n - 1):
        first = values[i]
        for later in values[i + 1:]:
            s += (later > first) - (later < first)
    counts: dict[float, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    variance = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in counts.values())) / 18
    if variance <= 0:
        return None
    z = 0.0 if s == 0 else (s - (1 if s > 0 else -1)) / math.sqrt(variance)
    return s, normal_p(z)


def theil_sen(points: list[tuple[int, float]]) -> tuple[float, float]:
    """The Theil-Sen line through (day number, value) points: the middle of every pair's change a day, and the
    middle of each value less that slope times its day, so a few odd days barely move it."""
    slopes = []
    for i, (x1, y1) in enumerate(points):
        for x2, y2 in points[i + 1:]:
            if x2 != x1:
                slopes.append((y2 - y1) / (x2 - x1))
    slope = Weekday(0, slopes).median if slopes else 0.0
    return slope, Weekday(0, [y - slope * x for x, y in points]).median


def trend(part: Series) -> Trend | None:
    """Which way one measure tended to go over its days, once it has MINIMUM_DAYS days; None below that or when
    nothing changes. A day left out is simply not there, and the line uses each value's real date."""
    days = sorted(part.values)
    if len(days) < MINIMUM_DAYS:
        return None
    values = [part.values[d] for d in days]
    found = mann_kendall(values)
    if found is None:
        return None
    span = (days[-1] - days[0]).days
    slope, intercept = theil_sen([((d - days[0]).days, part.values[d]) for d in days])
    return Trend(len(days), span + 1, slope, found[1], intercept, intercept + slope * span)


SMOOTH_CHOICES = (7, 14, 30)  # "Smooth over N days" (decision 0355): a short fixed list


def moving_average(values: dict[date, float], days: int) -> dict[date, float]:
    """The average over each day with a value and the days before it, `days` days in all (decision 0355). A day with
    no value is skipped, never counted as 0; a window with fewer than half its days present gives no point."""
    found = {}
    for day in sorted(values):
        window = [values[d] for d in (day - timedelta(days=i) for i in range(days)) if d in values]
        if len(window) * 2 >= days:
            found[day] = sum(window) / len(window)
    return found
