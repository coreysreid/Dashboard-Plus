"""Home's optional count of planned doses not yet recorded today (decision 0348): one calm line, no names, nothing private."""
from __future__ import annotations

from datetime import datetime, timezone

from dashboard.core import daily, plans


def line(conn, registry: dict, now: datetime | None = None) -> dict | None:
    """{"words": "3 planned doses today, not recorded yet", "href": the plan list}, or None when nothing is planned
    and unrecorded (zero shows nothing at all)."""
    moment = now or datetime.now(timezone.utc)
    here = daily.local(moment if moment.tzinfo else moment.astimezone(), daily.household_zone(conn))
    count, table = plans.not_recorded_today(conn, registry, here)
    if not count:
        return None
    return {"words": f"{count} planned dose{'' if count == 1 else 's'} today, not recorded yet", "href": f"/t/{table}"}
