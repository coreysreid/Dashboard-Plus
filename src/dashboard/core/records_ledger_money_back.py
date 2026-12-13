"""Linked money back (decision 0161): a person links one Money in to the earlier Money out it came back for, and optionally to one matching Stock money back record; nothing is added, moved or taken off Money out."""
from __future__ import annotations

import sqlite3

from dashboard.core.records_ledger import Ledger, category_text, group_names, money_words
from dashboard.core.schema import target_table

# Lane B's words (workbench/drafts/money_refunds/FLOW.md), kept here so the pages and the checks say the same thing.
UNDO_FIRST = "Undo the money-back link first. The linked records will stay as they are."
OVER_QUESTION = "Money back linked to this purchase would be more than its Money out. Is that right?"
OVER_YES = "Yes, this is more than was paid"
NOT_MATCHING = "These amounts do not match. Check both records or leave the Stock money back unlinked."
PURCHASE_CHANGED = "This purchase changed. Review its money-back link first."
IN_CHANGED = "The amount or day changed. Review this money-back link."
NO_STOCK = "You can link this Money in to a Money out without Household stock."
# Decision 0167: only records a person has saved or accepted are linked, and the purchase came first.
WAITING = "is still waiting on Review. Accept it there first, then link it."
LATER = ("is dated after this money came back. Choose the purchase it came back for, on or before the day it came "
         "back.")


def other_currency(currency: str | None) -> str:
    return (f"These records use different currencies. Choose a Money out in {currency or 'the same currency'} or "
            f"leave this Money in unlinked.")


def table(led: Ledger) -> str | None:
    """The real name of a ledger's money back links table, or None when the ledger has none."""
    return led.table("money_back") if led.rule.get("money_back") else None


# ----- the Stock side (optional, decision 0133) ------------------------------------------------------------------

def stock_info(registry: dict, led: Ledger):
    """The Stock money back table a link may name, or None while Household stock is off or not installed."""
    links = registry.get(table(led) or "")
    if links is None:
        return None
    info = registry.get(target_table(led.module, links.table.columns["stock_refund"]))
    return info if info is not None and info.table.refund else None


def stock_record(conn: sqlite3.Connection, registry: dict, led: Ledger, refund_id) -> dict | None:
    """One Stock money back record with its Stock in, if both are still saved: {"id", "day", "amount", "currency",
    "movement", "paid"}; None otherwise. A record still waiting on Review counts as not saved yet (decision 0167)."""
    info = stock_info(registry, led)
    if info is None or refund_id in (None, ""):
        return None
    rule = info.table.refund
    row = conn.execute(f"SELECT * FROM {info.name} WHERE id = ? AND deleted_at IS NULL AND review_status = "
                       f"'confirmed'", (refund_id,)).fetchone()
    if row is None:
        return None
    movement = registry[target_table(info.module.name, info.table.columns[rule["of"]])]
    stock_in = conn.execute(f"SELECT * FROM {movement.name} WHERE id = ? AND deleted_at IS NULL AND review_status = "
                            f"'confirmed'", (row[rule["of"]],)).fetchone()
    return {"id": row["id"], "day": row[rule["when"]], "amount": row[rule["amount"]], "currency": row[rule["currency"]],
            "movement": dict(stock_in) if stock_in is not None else None, "movement_info": movement,
            "paid": stock_in[rule["paid"]] if stock_in is not None else None}


def stock_choices(conn: sqlite3.Connection, registry: dict, led: Ledger, currency: str | None,
                  money_in: int | None) -> list[dict]:
    """The Stock money back records that may be linked: on a priced Stock in that is still saved, in the Money in's
    currency, and not already in another live link (the Money in's own link excepted)."""
    info = stock_info(registry, led)
    if info is None or not currency:
        return []
    used = {r[0] for r in conn.execute(f"SELECT stock_refund FROM {table(led)} WHERE deleted_at IS NULL AND "
                                       f"stock_refund IS NOT NULL AND money_in IS NOT ?", (money_in,))}
    rule = info.table.refund
    found = []
    for row in conn.execute(f"SELECT id FROM {info.name} WHERE deleted_at IS NULL ORDER BY {rule['when']} DESC, id "
                            f"DESC"):
        record = stock_record(conn, registry, led, row["id"])
        if record and record["id"] not in used and record["movement"] is not None and record["paid"] is not None \
                and record["currency"] == currency:
            found.append(record)
    return found


# ----- checks (from records_ledger.check and the record service) ------------------------------------------------

def _transaction(conn, led: Ledger, record_id) -> dict | None:
    row = conn.execute(f"SELECT t.*, a.currency AS currency FROM {led.table('transactions')} t JOIN "
                       f"{led.table('accounts')} a ON a.id = t.account WHERE t.id = ? AND t.deleted_at IS NULL",
                       (record_id,)).fetchone()
    return dict(row) if row else None


def _linked_total(conn, led: Ledger, money_out, skip_link=None, amounts: dict | None = None) -> tuple[int, bool]:
    """The Money in already linked to one Money out (live links, the one being saved left out) and whether any of
    those links carries the person's "more than was paid" answer. `amounts` overrides a Money in's amount, for a
    correction being checked before it is saved."""
    total, confirmed = 0, False
    for row in conn.execute(
            f"SELECT l.more_than_paid, t.id, t.amount FROM {table(led)} l JOIN {led.table('transactions')} t ON "
            f"t.id = l.money_in WHERE l.deleted_at IS NULL AND l.money_out = ? AND l.id IS NOT ? AND t.deleted_at IS "
            f"NULL", (money_out, skip_link)):
        total += (amounts or {}).get(row["id"], row["amount"]) or 0
        confirmed = confirmed or bool(row["more_than_paid"])
    return total, confirmed


def check(conn: sqlite3.Connection, registry: dict, led: Ledger, whole: dict, record_id: int | None) -> dict:
    """Refuse a link Money cannot keep honestly, as {field: words}: a Money in and an earlier Money out that are both
    still saved and different, in the same currency; one live link for each Money in; the person's own yes when the
    money back linked to one purchase adds up to more than it; and an optional Stock money back record that is still
    on a priced Stock in, has the same amount and currency as the Money in and is in no other live link."""
    problems = {}
    money_in, money_out = _transaction(conn, led, whole.get("money_in")), _transaction(conn, led, whole.get("money_out"))
    if money_in is None:
        problems["money_in"] = "must be a Money in that is still saved."
    elif money_in["direction"] != "in":
        problems["money_in"] = "must be Money in: the money that came back."
    if money_out is None:
        problems["money_out"] = "must be a Money out that is still saved."
    elif money_out["direction"] != "out":
        problems["money_out"] = "must be a Money out: the purchase the money came back for. A move between accounts can't be chosen."
    if problems:
        return problems
    for name, entry in (("money_in", money_in), ("money_out", money_out)):
        if entry.get("review_status", "confirmed") != "confirmed":
            problems[name] = WAITING
    if problems:
        return problems
    if money_in["id"] == money_out["id"]:
        return {"money_out": "can't be the same entry as the Money in."}
    if conn.execute(f"SELECT 1 FROM {table(led)} WHERE deleted_at IS NULL AND money_in = ? AND id IS NOT ?",
                    (money_in["id"], record_id)).fetchone():
        return {"money_in": "is already linked to a purchase. Change or undo that link instead."}
    if money_in["currency"] != money_out["currency"]:
        return {"money_out": other_currency(money_in["currency"])}
    stored = conn.execute(f"SELECT money_in, money_out FROM {table(led)} WHERE id = ?", (record_id,)).fetchone() \
        if record_id is not None else None
    new_pair = stored is None or (stored["money_in"], stored["money_out"]) != (money_in["id"], money_out["id"])
    if new_pair and money_out["happened_on"] > money_in["happened_on"]:
        # Only a new or changed pair: Undo putting back a link saved before this rule never fails on it (0167).
        return {"money_out": LATER}
    earlier, _ = _linked_total(conn, led, money_out["id"], record_id)
    if earlier + money_in["amount"] > money_out["amount"] and not whole.get("more_than_paid"):
        problems["more_than_paid"] = f"{OVER_QUESTION} If it is, choose “{OVER_YES}”."
    refund = whole.get("stock_refund")
    if refund not in (None, ""):
        if stock_info(registry, led) is None:
            problems["stock_refund"] = f"can't be linked while Household stock is switched off. {NO_STOCK}"
            return problems
        record = stock_record(conn, registry, led, refund)
        if record is None:
            problems["stock_refund"] = ("must be a Stock money back record that is still saved and not waiting on "
                                        "Review.")
        elif record["movement"] is None or record["paid"] is None:
            problems["stock_refund"] = ("is for a Stock in that is gone, waiting on Review or has no price saved now. "
                                        "Leave the Stock money back unlinked.")
        elif record["currency"] != money_in["currency"]:
            problems["stock_refund"] = other_currency(money_in["currency"])
        elif record["amount"] != money_in["amount"]:
            problems["stock_refund"] = NOT_MATCHING
        elif conn.execute(f"SELECT 1 FROM {table(led)} WHERE deleted_at IS NULL AND stock_refund = ? AND id IS NOT ?",
                          (refund, record_id)).fetchone():
            problems["stock_refund"] = "is already linked to another Money in. Leave it unlinked here, or undo that link first."
    return problems


def check_transaction(conn: sqlite3.Connection, registry: dict, led: Ledger, whole: dict, current: dict,
                      record_id: int) -> dict:
    """A correction to a Money in or Money out that is in a live link, checked before it is saved: it must stay the
    same direction and currency, a linked Stock money back record must still match a Money in's amount, and the
    money back linked to a purchase may only pass its Money out with the person's earlier yes. Otherwise the
    correction is refused until the person undoes the link; the link is never moved to another entry."""
    if table(led) is None:
        return {}
    as_in = conn.execute(f"SELECT * FROM {table(led)} WHERE deleted_at IS NULL AND money_in = ?", (record_id,)).fetchone()
    as_out = conn.execute(f"SELECT COUNT(*) FROM {table(led)} WHERE deleted_at IS NULL AND money_out = ?",
                          (record_id,)).fetchone()[0]
    if as_in is None and not as_out:
        return {}
    if whole.get("direction") != current.get("direction"):
        return {"direction": f"can't change while this entry is in a money-back link. {UNDO_FIRST}"}
    if whole.get("account") != current.get("account"):
        before = conn.execute(f"SELECT currency FROM {led.table('accounts')} WHERE id = ?", (current["account"],)).fetchone()
        after = conn.execute(f"SELECT currency FROM {led.table('accounts')} WHERE id = ?", (whole.get("account"),)).fetchone()
        if before is None or after is None or before["currency"] != after["currency"]:
            return {"account": f"must stay in {before['currency'] if before else 'the same currency'} while this entry "
                               f"is in a money-back link. {UNDO_FIRST}"}
    day = whole.get("happened_on")
    if day and day != current.get("happened_on"):
        if as_in is not None:
            out = _transaction(conn, led, as_in["money_out"])
            if out is not None and out["happened_on"] > day:
                return {"happened_on": f"can't be before the day of the purchase it is linked to. {UNDO_FIRST}"}
        if as_out and conn.execute(
                f"SELECT 1 FROM {table(led)} l JOIN {led.table('transactions')} t ON t.id = l.money_in WHERE "
                f"l.deleted_at IS NULL AND l.money_out = ? AND t.deleted_at IS NULL AND t.happened_on < ?",
                (record_id, day)).fetchone():
            return {"happened_on": f"can't be after the day money came back for this purchase. {UNDO_FIRST}"}
    amount = whole.get("amount")
    if amount == current.get("amount"):
        return {}
    if as_in is not None:
        if as_in["stock_refund"] is not None:
            record = stock_record(conn, registry, led, as_in["stock_refund"])
            if record is not None and record["amount"] != amount:
                return {"amount": f"{NOT_MATCHING} {UNDO_FIRST}"}
        out = _transaction(conn, led, as_in["money_out"])
        if out is not None:
            total, confirmed = _linked_total(conn, led, out["id"], amounts={record_id: amount})
            if total > out["amount"] and not confirmed:
                return {"amount": f"{IN_CHANGED} It would make the money back linked to its purchase more than that "
                                  f"Money out. Undo the link first, then link it again and choose “{OVER_YES}”."}
    if as_out:
        total, confirmed = _linked_total(conn, led, record_id)
        if total > (amount or 0) and not confirmed:
            return {"amount": f"{PURCHASE_CHANGED} The money back linked to it would be more than this Money out. "
                              f"Undo that link first, then link it again and choose “{OVER_YES}”."}
    return {}


def check_stock_side(conn: sqlite3.Connection, registry: dict, info, whole: dict, current: dict | None,
                     record_id: int | None) -> dict:
    """A correction to a Stock money back record that is in a live money back link must keep the linked Money in's
    amount and currency; otherwise the person undoes the link first (decision 0161)."""
    if current is None or record_id is None:
        return {}
    from dashboard.core import records_ledger as ledger
    for led in ledger.ledgers(registry):
        if table(led) is None or stock_info(registry, led) is not info:
            continue
        row = conn.execute(f"SELECT money_in FROM {table(led)} WHERE deleted_at IS NULL AND stock_refund = ?",
                           (record_id,)).fetchone()
        money_in = _transaction(conn, led, row["money_in"]) if row else None
        if money_in is None:
            continue
        rule = info.table.refund
        if whole.get(rule["amount"]) != money_in["amount"] or (whole.get(rule["currency"]) or money_in["currency"]) \
                != money_in["currency"]:
            return {rule["amount"]: f"is linked to a Money in of the same amount. {NOT_MATCHING} {UNDO_FIRST}"}
    return {}


def check_stock_in(conn: sqlite3.Connection, registry: dict, info, whole: dict, current: dict | None,
                   record_id: int | None) -> dict:
    """A correction to a priced Stock in whose money back is in a live Money link (decision 0167): its price may be
    corrected, but not cleared and not moved to another currency, while the link is there. The person undoes the
    link first; nothing is changed or lost."""
    rule = info.table.price
    if not rule or current is None or record_id is None:
        return {}
    cleared = whole.get(rule["total"]) is None
    moved = (whole.get(rule["currency"]) or current.get(rule["currency"])) != current.get(rule["currency"])
    if not cleared and not moved:
        return {}
    from dashboard.core import records_ledger as ledger
    for led in ledger.ledgers(registry):
        refunds = stock_info(registry, led)
        if refunds is None:
            continue
        of = refunds.table.refund["of"]
        if target_table(refunds.module.name, refunds.table.columns[of]) != info.name:
            continue
        if conn.execute(f"SELECT 1 FROM {table(led)} l JOIN {refunds.name} r ON r.id = l.stock_refund WHERE "
                        f"l.deleted_at IS NULL AND r.deleted_at IS NULL AND r.{of} = ?", (record_id,)).fetchone():
            what = "can't be cleared" if cleared else "can't change currency"
            return {rule["paid"]: f"{what} while money back for this Stock in is linked to Money. {UNDO_FIRST}"}
    return {}


def blocks_delete(registry: dict, info, record_id: int, conn: sqlite3.Connection) -> bool:
    """True when deleting this record would leave a live money back link pointing at it."""
    from dashboard.core import records_ledger as ledger
    for led in ledger.ledgers(registry):
        name = table(led)
        if name is None:
            continue
        links = registry.get(name)
        for column in ("money_in", "money_out", "stock_refund"):
            if links is not None and target_table(led.module, links.table.columns[column]) == info.name and \
                    conn.execute(f"SELECT 1 FROM {name} WHERE deleted_at IS NULL AND {column} = ?",
                                 (record_id,)).fetchone():
                return True
    return False


# ----- live links, read for the pages and totals ----------------------------------------------------------------

def links(conn: sqlite3.Connection, registry: dict, led: Ledger) -> list[dict]:
    """Every link that counts: live, with both transactions still saved and confirmed, a Money in and a Money out
    in the same currency, and, where the money back linked to one purchase passes it, the person's yes. A link that
    breaks a rule (say, from an old backup) is left out of every total rather than guessed at."""
    if table(led) is None:
        return []
    rows = [dict(r) for r in conn.execute(
        f"SELECT l.id, l.money_in, l.money_out, l.stock_refund, l.more_than_paid, "
        f"i.happened_on AS in_day, i.amount AS in_amount, i.category AS in_category, i.payee AS in_payee, "
        f"ai.name AS in_account, ai.currency AS currency, "
        f"o.happened_on AS out_day, o.amount AS out_amount, o.category AS out_category, o.payee AS out_payee, "
        f"ao.name AS out_account FROM {table(led)} l "
        f"JOIN {led.table('transactions')} i ON i.id = l.money_in JOIN {led.table('accounts')} ai ON ai.id = i.account "
        f"JOIN {led.table('transactions')} o ON o.id = l.money_out JOIN {led.table('accounts')} ao ON ao.id = o.account "
        f"WHERE l.deleted_at IS NULL AND l.review_status = 'confirmed' AND i.deleted_at IS NULL AND o.deleted_at IS "
        f"NULL AND i.review_status = 'confirmed' AND o.review_status = 'confirmed' AND i.direction = 'in' AND "
        f"o.direction = 'out' AND ai.currency = ao.currency AND i.id != o.id ORDER BY i.happened_on, l.id")]
    by_out: dict[int, list[dict]] = {}
    for row in rows:
        by_out.setdefault(row["money_out"], []).append(row)
    counted = []
    for group in by_out.values():
        total = sum(r["in_amount"] for r in group)
        if total > group[0]["out_amount"] and not any(r["more_than_paid"] for r in group):
            continue
        counted += group
    for row in counted:
        record = stock_record(conn, registry, led, row["stock_refund"])
        row["stock"] = record if record and record["amount"] == row["in_amount"] and \
            record["currency"] == row["currency"] and record["paid"] is not None else None
    counted.sort(key=lambda r: (r["in_day"], r["id"]))
    return counted


def for_money_in(conn, registry, led: Ledger, money_in: int) -> dict | None:
    return next((r for r in links(conn, registry, led) if r["money_in"] == money_in), None)


def for_money_out(conn, registry, led: Ledger, money_out: int) -> list[dict]:
    return [r for r in links(conn, registry, led) if r["money_out"] == money_out]


def saved_link(conn, led: Ledger, money_in: int) -> dict | None:
    """The live link record of one Money in, valid or not, so it can always be undone."""
    if table(led) is None:
        return None
    row = conn.execute(f"SELECT * FROM {table(led)} WHERE deleted_at IS NULL AND money_in = ?", (money_in,)).fetchone()
    return dict(row) if row else None


def received(conn: sqlite3.Connection, registry: dict, led: Ledger, first, last, currency: str) -> list[dict]:
    """The links whose Money in came in from `first` up to (not including) `last`, in one currency: linked money back
    belongs to the month it was received, whatever month its purchase was in."""
    return [r for r in links(conn, registry, led)
            if r["currency"] == currency and first.isoformat() <= r["in_day"] < last.isoformat()]


def candidates(conn: sqlite3.Connection, led: Ledger, money_in: dict, words: str = "", names: dict | None = None,
               limit: int = 200) -> list[dict]:
    """The Money out a Money in may be linked to: confirmed, still saved, in an account of the same currency (any
    account), on or before the Money in's day (decision 0167), newest first. `words` keeps those whose day, category words or who-or-what contain them."""
    rows = [dict(r) for r in conn.execute(
        f"SELECT t.*, a.name AS account_name FROM {led.table('transactions')} t JOIN {led.table('accounts')} a ON "
        f"a.id = t.account WHERE t.deleted_at IS NULL AND t.review_status = 'confirmed' AND t.direction = 'out' AND "
        f"a.currency = ? AND t.id != ? AND t.happened_on <= ? ORDER BY t.happened_on DESC, t.id DESC",
        (money_in["currency"], money_in["id"], money_in["happened_on"]))]
    wanted = " ".join(str(words or "").lower().split())
    found, groups = [], group_names(conn, led)
    for row in rows:
        row["category_words"] = category_text(conn, led, row["category"], names, groups)
        if wanted and wanted not in " ".join([row["happened_on"], row["category_words"], row.get("payee") or "",
                                              row["account_name"]]).lower():
            continue
        found.append(row)
        if len(found) >= limit:
            break
    return found


def over_original(conn, led: Ledger, money_in: dict, money_out: dict, link_id: int | None) -> dict:
    """The amounts Review shows after Show: the original Money out, the money back already linked to it, and the
    total with this Money in; `over` when that total is more than the original."""
    earlier, _ = _linked_total(conn, led, money_out["id"], link_id)
    proposed = earlier + money_in["amount"]
    currency = money_in["currency"]
    return {"original": money_words(money_out["amount"], currency), "earlier": money_words(earlier, currency),
            "proposed": money_words(proposed, currency), "over": proposed > money_out["amount"],
            "left": money_words(max(0, money_out["amount"] - proposed), currency)}
