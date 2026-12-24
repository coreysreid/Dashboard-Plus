"""Earlier ticks turned off, once (decision 0372): at the first start after this update, or in an older backup being put back, every connection's ticks for health lists and access hints that no password stood behind are cleared."""
from __future__ import annotations

import json
import sqlite3

from dashboard.core import connections, connections_approval, db, helpers, settings

DONE = "connections.earlier_ticks"  # {"at": when it ran, "notice": True while Connections still says so}
ACTION = "helper_earlier_ticks_off"  # its one line in history, with record_id 0: it is about several connections


def once(conn: sqlite3.Connection, registry: dict, actor: str = "system") -> list[int]:
    """Clear the earlier ticks of this data file, unless that was done before. What was done is kept in the file itself,
    so a backup from before says it was not, and is cleared as it is put back. All of it, its one line in history and
    the mark that it is done are saved together. Returns the connections that had a tick cleared."""
    if settings.get(conn, DONE) is not None:
        return []
    with db.transaction(conn):
        cleared = {}
        for link in connections.load(conn):
            gone = _earlier(conn, registry, link)
            if not gone:
                continue
            for what, (column, _action) in helpers.CONSENTS.items():
                if what in gone:
                    conn.execute(f"UPDATE {connections.TABLE} SET {column} = NULL WHERE id = ?", (link.id,))
            if "lists" in gone:
                connections.write_lists(conn, link.id, sorted(set(link.lists) - set(gone["lists"])))
            cleared[str(link.id)] = gone
        now = settings.now()
        if cleared:
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, ?, ?, ?, 0, ?, NULL)",
                         (now, actor, ACTION, connections_approval.HISTORY, json.dumps(cleared, sort_keys=True)))
        settings.write(conn, DONE, {"at": now, "notice": bool(cleared)})
    return [int(link_id) for link_id in cleared]


def _earlier(conn: sqlite3.Connection, registry: dict, link) -> dict:
    """What of one connection's ticks is cleared: {"health": True, "access_hints": True, "lists": [names]}, each only if
    there is something to clear. A tick an owner gave with their password is never here."""
    yeses, with_password = _confirmed(conn, link.id)
    gone: dict = {what: True for what, (column, _action) in helpers.CONSENTS.items()
                  if getattr(link, column) is not None and what not in yeses}
    if link.lists is None or (link.reads_health and "health" in yeses):
        return gone  # the page an owner said yes on named every health list it had
    with_password |= {name for name, _detail in link.sensitive_yes}
    # A part with one list has no box for it (decision 0308), so clearing it would leave no way to tick it again; the
    # health yes above already keeps it back.
    boxed = {n for names in helpers.part_lists(registry).values() if len(names) > 1 for n in names}
    lists = [n for n in link.lists if n in boxed and registry[n].table.health and n not in with_password]
    return gone | ({"lists": lists} if lists else {})


def _confirmed(conn: sqlite3.Connection, link_id: int) -> tuple[set[str], set[str]]:
    """What history says an owner gave this connection with a password and nobody took back since: which yeses
    ("health", "access_hints") and which lists."""
    given_by = {f"{action}_yes": what for what, (_column, action) in helpers.CONSENTS.items()}
    yeses, lists = set(), set()
    for line in conn.execute("SELECT action, after FROM core__audit WHERE table_name = ? AND record_id = ? ORDER BY id",
                             (connections_approval.HISTORY, link_id)).fetchall():
        after = json.loads(line["after"]) if line["after"] else {}
        password = bool(after.get("password"))
        if line["action"] in given_by:
            (yeses.add if password else yeses.discard)(given_by[line["action"]])
        elif line["action"] == "helper_lists":
            lists -= set(after.get("taken_back", []))
            lists = lists | set(after.get("given", [])) if password else lists - set(after.get("given", []))
    return yeses, lists


def line_for(conn: sqlite3.Connection, link_id: int) -> sqlite3.Row | None:
    """The one line in history, if this connection had a tick cleared."""
    for line in conn.execute("SELECT at, actor, action, before FROM core__audit WHERE table_name = ? AND record_id = 0 "
                             "AND action = ? ORDER BY id DESC", (connections_approval.HISTORY, ACTION)):
        if str(link_id) in json.loads(line["before"] or "{}"):
            return line
    return None


def notice(conn: sqlite3.Connection) -> bool:
    """Whether Connections still says that earlier access was turned off."""
    return bool((settings.get(conn, DONE) or {}).get("notice"))


def dismiss(conn: sqlite3.Connection) -> None:
    """The household has read it: Connections does not say so again."""
    done = settings.get(conn, DONE)
    if done and done.get("notice"):
        settings.put(conn, DONE, done | {"notice": False})
