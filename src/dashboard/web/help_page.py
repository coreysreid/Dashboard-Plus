"""Help (decision 0189): short pages a household opens from the header or Settings, one task each, with the control names they quote listed so tests keep them true."""
from __future__ import annotations

from dataclasses import dataclass

from flask import Blueprint, abort, render_template

help_pages = Blueprint("help_pages", __name__)


@dataclass(frozen=True)
class Topic:
    """One help page: its address, title, a line for the Help index, and every name it quotes in bold.

    `controls` is the curated list a test checks twice: the page's bold words are exactly these, and each one is
    a button, link, heading or field name that the app's own templates, code or labels still use."""
    slug: str
    title: str
    summary: str
    controls: tuple[str, ...]


TOPICS = (
    Topic("getting-started", "Getting started",
          "Your first ten minutes: who lives here, people to call, places and stock, a printed sheet, closing safely "
          "and backups.",
          ("Welcome to Dashboard Plus", "What to track", "People", "Household stock", "Finish setup", "Settings",
           "Start here", "Who to call", "Emergency contact", "Call order", "Places", "Inside", "Stock items",
           "Amount on hand", "Keep at least", "Is this water safe to drink now?", "Batches", "Count this batch",
           "Stock in and out", "Bought or added", "Save and add another", "Shopping list", "Bring in a receipt",
           "Emergency sheet (fridge copy)", "Emergency sheet with private medical details", "Save and exit",
           "Save and exit now", "Saved and closed", "Restore from a backup", "Export my records", "Save a report")),
    Topic("private-and-show", "Private details and the Show button",
          "Which details wait behind Show, where they never appear, and where to keep them.",
          ("Show", "Hide details", "Emergency sheet with private medical details", "Important details")),
    Topic("never-kept", "What Dashboard Plus never keeps",
          "Passwords, codes, full card and account numbers and ID are never kept, and what to write instead.",
          ("Tidy sensitive details", "Show what is saved")),
    Topic("sharing", "What your other computers get",
          "Choosing, list by list, what is kept ready for your other computers and what stays on this one.",
          ("What your other computers get", "Shared with your other computers", "Only on this computer",
           "Shared, but not the private details", "Shared, but not the amount", "Usual",
           "Share them or keep them here?", "Share them", "Keep them here", "Start sharing these private things?",
           "Undo", "Earlier sharing choices")),
    Topic("calendars", "See the month on a calendar",
          "Things to do's Calendar, each list's own calendar, what each mark means, and fixing a wrong day.",
          ("Things to do", "Calendar", "Show:", "Feeding calendar", "Dose calendar", "Not recorded yet", "Show",
           "Not a done day — remove from the calendar", "Undo")),
    Topic("charts", "Charts and bars",
          "A pet's weights, bars per day, week or month, Food and weight, and what an empty bar means.",
          ("Last 3 months", "Last year", "All dates", "By day", "By week", "By month", "Earlier", "Food put out",
           "Times done", "Work done", "Jobs done", "Services done", "Doses recorded", "Show", "Food and weight",
           "Check as complete", "Spent per month")),
    Topic("timeline", "What happened: one list for a pet or a person",
          "Everything recorded for one pet, person, car, job or routine, newest first.",
          ("What happened, newest first", "Show", "Earlier")),
    Topic("prices", "What you paid, and money back",
          "Typing what you paid for a Stock in, Spent per month, and recording money back.",
          ("Bought or added", "What you paid (optional)", "Total for these goods", "Price for each one",
           "Review", "Save a price with this Stock in?", "Accept", "Spent per month", "Show", "Record money back",
           "Returned to the shop")),
    Topic("bring-in", "Bringing in an old tracker",
          "Weigh-ins, feedings, doses or odometer readings you kept in a spreadsheet, brought in with one Undo.",
          ("Bring in earlier entries", "Show", "Read the file", "Match each column to a field", "Check the rows",
           "Rows that need fixing", "Names to match", "Possible repeats", "Add anyway", "Check again",
           "Dates that could be read either way", "These dates are read the way I meant",
           "Import from a spreadsheet")),
)
BY_SLUG = {topic.slug: topic for topic in TOPICS}


@help_pages.get("/help")
def help_index():
    return render_template("help/index.html", topics=TOPICS)


@help_pages.get("/help/<slug>")
def help_topic(slug: str):
    topic = BY_SLUG.get(slug)
    if topic is None:
        abort(404)
    return render_template(f"help/{topic.slug}.html", topic=topic, topics=TOPICS)
