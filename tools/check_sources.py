"""List every official page the app links to, which are due for a re-check, and (with --online) whether each still opens."""
from __future__ import annotations

import argparse
import calendar
import csv
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Iterable, TextIO

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAX_AGE = 90  # days, for a source whose file gives no review date (decision 0200)
TIMEOUT = 10  # seconds per request
DELAY = 1.0  # seconds between requests, to be polite to the sites
USER_AGENT = "DashboardPlus-source-check/1 (checks that public pages still open)"
LINK = re.compile(r"\w+://\S+")
# The two ways the stock catalogue writes a dated link inside a cell (decision 0200).
CSV_SOURCE = re.compile(r"^(?P<url>\S+) \(checked (?P<checked>\d{4}-\d{2}-\d{2})\)$")
CSV_NOTE = re.compile(r"(?:observed|checked) (?P<checked>\d{4}-\d{2}-\d{2}): (?P<url>\S+?)\.?(?=\s|$)")
NAME_KEYS = ("id", "key", "name", "number", "country", "title")


@dataclass(frozen=True)
class Source:
    """One link to an official page, with the day it was checked and where it is written."""
    url: str
    checked: date
    review_by: date | None
    where: str


@dataclass(frozen=True)
class FetchResult:
    """What happened when one link was opened: the status, where it ended up, or why it failed."""
    status: int | None
    final_url: str | None = None
    error: str | None = None
    method: str = "HEAD"


def parse_day(value) -> date | None:
    """A check or review date written as 2026-11-16 (quoted or not); None if it is not one."""
    if isinstance(value, date):
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def add_months(day: date, months: int) -> date:
    """The same day `months` later, kept inside a shorter month (31 January + 1 month is 28 or 29 February)."""
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def source_files(root: Path) -> list[Path]:
    """Every module and country pack file that holds a link, in a fixed order."""
    found = []
    for pattern in ("modules/*/*.toml", "modules/*/*.csv", "src/dashboard/packs/*.toml", "src/dashboard/packs/*/*.toml"):
        found += [p for p in sorted(root.glob(pattern)) if "://" in p.read_text(encoding="utf-8")]
    return found


def _label(item: dict, fallback: str) -> str:
    """A short name for a table in a list: its id, key or name, else its position."""
    for key in NAME_KEYS:
        if isinstance(item.get(key), (str, int)):
            return f'{fallback.split("[")[0]} "{item[key]}"'
    return fallback


def _entry(value: dict, where: str, review_by: date | None, review_every, problems: list[str]) -> Source | None:
    """Check one {url, checked} table and turn it into a Source, or add what is wrong to `problems`."""
    url, checked = value.get("url"), value.get("checked")
    bad = []
    if not isinstance(url, str) or not url.strip():
        bad.append("no link (url)")
    elif not url.startswith("https://"):
        bad.append(f"link is not https: {url}")
    day = parse_day(checked)
    if checked is None:
        bad.append("no check date (checked)")
    elif day is None:
        bad.append(f"check date is not a date like 2026-11-16: {checked!r}")
    if review_every is not None and (not isinstance(review_every, int) or isinstance(review_every, bool)
                                     or review_every < 1):
        bad.append(f"review_every is not a whole number of months: {review_every!r}")
    if bad:
        problems += [f"{where}: {b}" for b in bad]
        return None
    review = review_by
    if review_every is not None:
        months_later = add_months(day, review_every)
        review = months_later if review is None else min(review, months_later)
    return Source(url, day, review, where)


def _walk(value, where: str, review_by: date | None, out: list[Source], problems: list[str]) -> None:
    """Find every source table inside one TOML value, however deep."""
    if isinstance(value, list):
        for i, item in enumerate(value, 1):
            label = _label(item, f"{where}[{i}]") if isinstance(item, dict) else f"{where}[{i}]"
            _walk(item, label, review_by, out, problems)
        return
    if not isinstance(value, dict):
        if isinstance(value, str) and LINK.search(value):
            problems.append(f"{where}: a link with no check date (write it as {{ url = ..., checked = ... }})")
        return
    if "review_by" in value:
        own = parse_day(value["review_by"])
        if own is None:
            problems.append(f"{where or 'top'}: review_by is not a date like 2027-02-16: {value['review_by']!r}")
        else:
            review_by = own
    review_every = value.get("review_every")
    for key, child in value.items():
        place = f"{where} {key}".strip()
        is_source = key == "source" or key.endswith("_source")
        if is_source and isinstance(child, dict):
            found = _entry(child, place, review_by, review_every, problems)
            out += [found] if found else []
        elif key == "sources" and isinstance(child, list):
            for i, item in enumerate(child, 1):
                if isinstance(item, dict):
                    found = _entry(item, f"{place}[{i}]", review_by, review_every, problems)
                    out += [found] if found else []
                else:
                    problems.append(f"{place}[{i}]: a source must be {{ url = ..., checked = ... }}")
        elif key == "sources" and isinstance(child, dict) and all(isinstance(v, dict) for v in child.values()):
            for name, item in child.items():
                found = _entry(item, f"{place}.{name}", review_by, review_every, problems)
                out += [found] if found else []
        elif isinstance(child, dict) and "url" in child:
            found = _entry(child, place, review_by, review_every, problems)
            out += [found] if found else []
        elif key == "url":
            problems.append(f"{place}: a link with no check date beside it")
        else:
            _walk(child, place, review_by, out, problems)


def collect_toml(path: Path, name: str) -> tuple[list[Source], list[str]]:
    """Every source in one TOML file, and anything malformed in it."""
    out: list[Source] = []
    problems: list[str] = []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        return [], [f"cannot be read ({error})"]
    _walk(data, "", None, out, problems)
    return out, sorted(set(problems))


def collect_csv(path: Path, name: str) -> tuple[list[Source], list[str]]:
    """Every dated link in a CSV file's cells, and any link written without a check date."""
    out: list[Source] = []
    problems: list[str] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for line, row in enumerate(csv.DictReader(handle), 2):
            label = row.get("key") or f"line {line}"
            for column, cell in row.items():
                if not cell or not LINK.search(cell):
                    continue
                where = f"{label} {column}"
                whole = CSV_SOURCE.match(cell.strip())
                pairs = [whole.groupdict()] if whole else [m.groupdict() for m in CSV_NOTE.finditer(cell)]
                dated = {p["url"] for p in pairs}
                for link in LINK.findall(cell):
                    if link.rstrip(".") not in dated and link not in dated:
                        problems.append(f"{where}: a link with no check date ({link})")
                for pair in pairs:
                    found = _entry(pair, where, None, None, problems)
                    out += [found] if found else []
    return out, problems


def collect(root: Path = ROOT) -> tuple[list[Source], list[str]]:
    """Every sourced item in the repository, and every malformed one."""
    sources: list[Source] = []
    problems: list[str] = []
    for path in source_files(root):
        name = path.relative_to(root).as_posix()
        reader = collect_csv if path.suffix == ".csv" else collect_toml
        found, wrong = reader(path, name)
        sources += [Source(s.url, s.checked, s.review_by, f"{name}: {s.where}") for s in found]
        problems += [f"{name}: {p}" for p in wrong]
    return sources, problems


def due_date(source: Source, max_age: int = DEFAULT_MAX_AGE) -> date:
    """When a source is next due for a re-check: its review date, else its check date plus `max_age` days."""
    return source.review_by or source.checked + timedelta(days=max_age)


def by_link(sources: Iterable[Source]) -> dict[str, list[Source]]:
    """The sources grouped by link, links in alphabetical order."""
    groups: dict[str, list[Source]] = {}
    for source in sources:
        groups.setdefault(source.url, []).append(source)
    return dict(sorted(groups.items()))


def due(sources: Iterable[Source], today: date, max_age: int = DEFAULT_MAX_AGE) -> list[tuple[str, date, date, list[Source]]]:
    """Links due for a re-check on `today`: (link, oldest check, due date, places), oldest check first."""
    rows = []
    for url, group in by_link(sources).items():
        when = min(due_date(s, max_age) for s in group)
        if when <= today:
            rows.append((url, min(s.checked for s in group), when, [s for s in group if due_date(s, max_age) <= today]))
    return sorted(rows, key=lambda row: (row[1], row[2], row[0]))


def report(sources: list[Source], problems: list[str], today: date, max_age: int = DEFAULT_MAX_AGE) -> str:
    """The plain-text report: every link with its dates and places, those due, then anything malformed."""
    groups = by_link(sources)
    lines = [f"Official sources: {len(groups)} links in {len(sources)} places (today {today.isoformat()}; "
             f"a source with no review date is due {max_age} days after its check).", ""]
    for url, group in groups.items():
        lines.append(url)
        lines.append(f"  checked {min(s.checked for s in group).isoformat()}, "
                     f"due {min(due_date(s, max_age) for s in group).isoformat()}, in {len(group)} place(s):")
        lines += [f"    {s.where}" for s in group]
    rows = due(sources, today, max_age)
    lines += ["", f"Due for a re-check: {len(rows)}"]
    for url, checked, when, places in rows:
        lines.append(f"  {url}  (checked {checked.isoformat()}, due {when.isoformat()}, {len(places)} place(s))")
    lines += ["", f"Malformed entries: {len(problems)}"]
    lines += [f"  {p}" for p in problems]
    return "\n".join(lines) + "\n"


def fetch(url: str, timeout: float = TIMEOUT) -> FetchResult:
    """Open one link: HEAD first, then GET if HEAD fails. Redirects are followed and the final address kept."""
    last = FetchResult(None, error="not tried")
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 (https only, checked above)
                return FetchResult(response.status, response.geturl(), None, method)
        except urllib.error.HTTPError as error:
            last = FetchResult(error.code, error.geturl(), f"HTTP {error.code}", method)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            reason = getattr(error, "reason", error)
            last = FetchResult(None, None, str(reason) or type(error).__name__, method)
    return last


def check_online(sources: list[Source], fetcher: Callable[[str], FetchResult] = fetch, delay: float = DELAY,
                 sleep: Callable[[float], None] = time.sleep) -> list[tuple[str, FetchResult]]:
    """Open each link once, waiting `delay` seconds between them. Nothing is written anywhere."""
    results = []
    for n, url in enumerate(by_link(sources)):
        if n:
            sleep(delay)
        try:
            results.append((url, fetcher(url)))
        except Exception as error:  # a fetcher that fails is a failed link, never a crash
            results.append((url, FetchResult(None, None, f"{type(error).__name__}: {error}")))
    return results


def online_report(results: list[tuple[str, FetchResult]]) -> str:
    """One line per link: OK, MOVED (with where to), or FAILED (with why), then a count of each."""
    lines = ["", "Online check (nothing was changed; update the files by hand after looking at each page):"]
    counts = {"OK": 0, "MOVED": 0, "FAILED": 0}
    for url, result in results:
        ok = result.status is not None and 200 <= result.status < 400 and not result.error
        moved = ok and result.final_url and result.final_url.rstrip("/") != url.rstrip("/")
        verdict = "MOVED" if moved else "OK" if ok else "FAILED"
        counts[verdict] += 1
        status = result.status if result.status is not None else "no answer"
        line = f"  {verdict:<6} {status}  {url}  ({result.method})"
        if moved:
            line += f"  -> {result.final_url}"
        if verdict == "FAILED":
            line += f"  {result.error or 'unexpected answer'}"
        lines.append(line)
    lines.append(f"  {counts['OK']} opened, {counts['MOVED']} moved, {counts['FAILED']} failed.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, fetcher: Callable[[str], FetchResult] | None = None,
         today: date | None = None, out: TextIO | None = None, root: Path | None = None,
         sleep: Callable[[float], None] = time.sleep) -> int:
    """Print the report; return 1 only when an entry is malformed (never for a due date or a failed link)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="also open every link (needs internet; slow)")
    parser.add_argument("--max-age", type=int, default=DEFAULT_MAX_AGE,
                        help="days before a source with no review date is due (default 90)")
    parser.add_argument("--root", type=Path, default=None, help="repository folder (default: this one)")
    args = parser.parse_args(argv)
    out = out or sys.stdout
    today = today or date.today()
    sources, problems = collect(root or args.root or ROOT)
    out.write(report(sources, problems, today, args.max_age))
    if args.online:
        out.write(online_report(check_online(sources, fetcher or fetch, sleep=sleep)))
    if problems:
        out.write(f"\n{len(problems)} malformed source entr{'y' if len(problems) == 1 else 'ies'}: "
                  "each needs an https link and a check date.\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
