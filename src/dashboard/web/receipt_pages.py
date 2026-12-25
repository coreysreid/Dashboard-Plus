"""Bring in a receipt (decision 0170): type or paste one receipt, check how each line was read and matched, then send it to Review as one receipt.

Only the household's own pages reach these addresses (the session cookie and page token, as every page); the helper
API has no way in. The box's text is never saved: between the two steps it travels inside the page, already
without its payment lines and with long numbers cut to their last 4 digits, and every step reads it again. Nothing
is added to Stock here; Review does that when the person accepts. Pages are never cached.
"""
from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for

from dashboard.core import daily, dates, fraud_guard, proposals, receipt_intake as intake, records
from dashboard.errors import PlainError
from dashboard.web import display
from dashboard.web.review import visible

receipt_pages = Blueprint("receipt", __name__)
PREFIX = "/receipt"


@receipt_pages.after_request
def never_kept(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _tables(store):
    info, owner = intake.tables(store.registry)
    if info is None:
        abort(404)  # Stock is switched off: there is nowhere for a receipt to go
    return info, owner


def offered(registry: dict, info) -> bool:
    """Whether a list's page links to Bring in a receipt: Stock items and Stock in and out."""
    movements, owner = intake.tables(registry)
    return movements is not None and info.name in (movements.name, owner.name)


def _typed() -> tuple[str, str, str]:
    """(the box's text, the shop, the date as typed), from the person's own form."""
    shop = " ".join(proposals.HIDDEN_CHARACTERS.sub(" ", request.form.get("shop", "")).split())
    return request.form.get("lines", "")[:intake.MAX_TEXT], shop, request.form.get("purchase_date", "").strip()


def _checked(store, shop: str, typed_date: str) -> tuple[str | None, str | None]:
    """(the stored purchase date, a problem) for the shop and date the person typed."""
    if len(shop) > intake.MAX_SHOP:
        return None, f"Shorten the shop's name to {intake.MAX_SHOP} characters or fewer."
    if shop and fraud_guard.in_any_text(shop):
        return None, "The shop's name looks like it holds a card, account or ID number. Write only the shop's name."
    style = dates.household_style(store.conn)
    if not typed_date:
        return None, "Type the date on the receipt, so Review can tell this receipt from another."
    try:
        day = dates.parse(typed_date, style)
    except ValueError as error:
        return None, str(error)
    if day > daily.today(store.conn).isoformat():
        return None, "The date on the receipt can't be after today. Check it: a use-by date is not the day you shopped."
    return day, None


def _start(store, text="", shop="", typed_date=None, error=None, status=200):
    _info, owner = _tables(store)
    style = dates.household_style(store.conn)
    return render_template(
        "receipt_intake.html", step="start", text=text, shop=shop, error=error, max_lines=intake.MAX_LINES,
        typed_date=typed_date if typed_date is not None else dates.show(daily.today(store.conn), style),
        hint=dates.HINTS[style], owner=display.table_title(owner), owner_name=owner.name), status


def _read_words(line: intake.Line) -> str:
    """"Kidney beans · 3 · size 400g · price 2.40": what was read, in the order a person reads a line."""
    parts = [line.name]
    if line.count:
        parts.append(line.count)
    elif line.measure:
        parts.append(f"{line.measure[0]} {line.measure[1]}")
    if line.size and not (line.measure and not line.count and line.size.replace(" ", "").lower()
                          == f"{line.measure[0]}{line.measure[1]}"):
        parts.append(f"size {line.size}")
    if line.price:
        parts.append(f"price {line.price}")
    return " · ".join(parts)


def _options(line: intake.Line) -> list[tuple[str, str]]:
    found = []
    for item_id, name, unit in line.own:
        label = f"{name} ({unit})" if unit else name
        found.append((f"item:{item_id}", label + (" · same name" if item_id == line.matched else "")))
    for n, entry in enumerate(line.catalogue):
        unit = entry.get("fills", {}).get("unit")
        found.append((f"new:{n}", f"New Stock item: {entry['name']}" + (f" ({unit})" if unit else "")))
    found.append(("review", "Decide on Review (Choose item there)"))
    found.append(("skip", "Leave this line out"))
    return found


def _unit_of(line: intake.Line, choice: str) -> str | None:
    kind, _, rest = choice.partition(":")
    if kind == "item":
        return next((unit for item_id, _n, unit in line.own if str(item_id) == rest), None)
    if kind == "new" and rest.isdigit() and int(rest) < len(line.catalogue):
        return line.catalogue[int(rest)].get("fills", {}).get("unit")
    return None


def _check_page(store, reading: intake.Reading, shop: str, typed_date: str, day: str, left_out: int, masked: int,
                choices: dict | None = None, amounts: dict | None = None, problems: dict | None = None,
                status: int = 200):
    choices, amounts, problems = choices or {}, amounts or {}, problems or {}
    shown = []
    for line in reading.lines:
        choice = choices.get(line.number) or intake.default_choice(line)
        amount, note = intake.amount_for(line, _unit_of(line, choice)) if line.readable else ("", None)
        if not choice.startswith(("item:", "new:")):
            note = None
        shown.append({"number": line.number, "text": visible(line.text), "readable": line.readable,
                      "words": visible(_read_words(line)) if line.readable else "", "choice": choice,
                      "options": [(v, visible(label)) for v, label in _options(line)] if line.readable else
                      [("skip", "Leave this line out"), ("review", "Send it to Review as it is")],
                      "amount": amounts.get(line.number, amount), "note": note,
                      "problem": problems.get(line.number), "matched": line.matched is not None})
    entries, _problems = intake.build(store, reading, choices, amounts or {
        s["number"]: s["amount"] for s in shown}, day) if not problems else ([], {})
    earlier = intake.lookalike(store, entries, day) if entries else None
    style = dates.household_style(store.conn)
    counts = {"lines": len(shown), "matched": sum(1 for s in shown if s["matched"]),
              "unread": sum(1 for s in shown if not s["readable"])}
    return render_template(
        "receipt_intake.html", step="check", lines=shown, text=reading.text, shop=shop, typed_date=typed_date,
        day=dates.show(day, style), left_out=left_out, masked=masked, too_many=reading.too_many, counts=counts,
        problems=problems, general=problems.get(0), max_lines=intake.MAX_LINES, hint=dates.HINTS[style],
        earlier=dates.show(dates.saved_day(earlier["batch"]["created_at"]), style) if earlier else None,
        owner=display.table_title(_tables(store)[1]), owner_name=_tables(store)[1].name), status


@receipt_pages.get(PREFIX)
def start():
    return _start(_store())


@receipt_pages.post(PREFIX + "/check")
def check():
    store = _store()
    _tables(store)
    text, shop, typed_date = _typed()
    day, error = _checked(store, shop, typed_date)
    reading = intake.read(text)
    if error:
        return _start(store, reading.text, shop if not fraud_guard.in_any_text(shop) else "", typed_date, error, 400)
    if not reading.lines:
        words = "Type or paste at least one line from the receipt, such as “Kidney beans 400g x3 2.40”."
        if reading.left_out:
            words = ("Every line looked like a payment, card or total line, so none were kept. Type the goods you "
                     "bought, one on each line.")
        return _start(store, "", shop, typed_date, words, 400)
    intake.match(store, reading)
    return _check_page(store, reading, shop, typed_date, day, reading.left_out, reading.masked)


def _number(name: str) -> int:
    value = request.form.get(name, "0")
    return max(0, min(int(value), 10000)) if value.isdigit() else 0


@receipt_pages.post(PREFIX + "/send")
def send():
    store = _store()
    _tables(store)
    text, shop, typed_date = _typed()
    day, error = _checked(store, shop, typed_date)
    reading = intake.read(text)
    if error or not reading.lines:
        return _start(store, reading.text, "" if error and fraud_guard.in_any_text(shop) else shop, typed_date,
                      error or "That page had expired. Type or paste the receipt again.", 400)
    intake.match(store, reading)
    choices = {n: request.form.get(f"choice_{n}", "") for n in range(1, len(reading.lines) + 1)}
    choices = {n: c for n, c in choices.items() if c}
    amounts = {n: request.form.get(f"amount_{n}", "") for n in range(1, len(reading.lines) + 1)}
    left_out, masked = _number("left_out"), _number("masked")
    entries, problems = intake.build(store, reading, choices, amounts, day)
    if not problems and not entries:
        problems = {0: "Every line is set to Leave this line out, so there is nothing to send."}
    if problems:
        return _check_page(store, reading, shop, typed_date, day, left_out, masked, choices, amounts, problems, 400)
    receipt = {"purchase_date": day, **({"shop_label": shop} if shop else {})}
    try:
        batch = proposals.stage_receipt(store.conn, entries, receipt)
    except PlainError as refusal:
        return _check_page(store, reading, shop, typed_date, day, left_out, masked, choices, amounts,
                           {0: str(refusal)}, 400)
    rows = sum(1 for e in entries if e["kind"] == "record")
    lines = sum(1 for e in entries if e["kind"] == "line")
    return redirect(url_for("review.review", done="receipt_sent", count=rows, lines=lines, _anchor=f"batch-{batch}"))
