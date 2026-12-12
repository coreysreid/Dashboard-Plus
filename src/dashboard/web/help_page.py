"""Help (decisions 0189, 0194, 0195): short pages a household opens from the header or Settings, one task each, grouped on the index, with the control names they quote listed so tests keep them true."""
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
    Topic("stock-and-batches", "Stock and batches",
          "Stock in and out, batches and use-by dates, Count this batch, Change unit, running low, the Shopping list "
          "and bringing in a receipt.",
          ("Stock items", "Amount on hand", "Keep at least", "Where it is", "Batches", "Amount in this batch", "Use by",
           "Stock in and out", "Bought or added", "Thrown away", "Returned to the shop", "Amount to add or use",
           "Which batch", "Where you put it", "Save and add another", "Count this batch", "You counted",
           "Review count", "Save correction", "Change unit", "New unit", "Change the unit", "Undo this unit change",
           "Running low", "Needs attention", "Shopping list", "Make a shopping list", "Add what is running low",
           "Add something", "One of your Stock items", "Or type it", "Add to the list", "Tick", "Got it", "Take off",
           "Put it back", "Print the list", "We're home: bring these in", "Day you shopped", "Send to Review",
           "Review", "Accept", "Undo", "Bring in a receipt", "Receipt lines", "Date on the receipt",
           "Shop (optional)", "Check the lines", "What is it?", "Decide on Review (Choose item there)",
           "Leave this line out", "How much you brought home")),
    Topic("needs-attention", "Needs attention",
          "What shows there and why: running low, use-by and due dates, weights you asked about, Stop telling me "
          "with Undo, and This week at a glance.",
          ("Needs attention", "Days of cover", "See each item counted or left out", "Weights you asked about",
           "Tell me if the weight goes below", "Tell me if the weight goes above", "Running low", "Keep at least",
           "Make a shopping list", "Use-by and due dates", "Worth filling in", "Fill this in",
           "Have you thought about…?", "Stop telling me about this one", "Undo", "Arrange Home",
           "See what needs attention", "This week at a glance", "This week in words")),
    Topic("things-to-do", "Things to do, routines and seasonal checklists",
          "Today, This week, This month and This year, finishing a task, your own routines and the seasonal lists.",
          ("Things to do", "Today", "This week", "This month", "This year", "No date yet", "Show:", "Mark done",
           "Open to update", "Undo", "This week at a glance", "This week in words", "Routines", "Task", "Next date",
           "Repeat every", "Skip this time", "Choose a date", "Paused", "Seasonal checklists you can switch on or off",
           "Switch on", "Seasonal checklists", "Done for this season")),
    Topic("calendars", "See the month on a calendar",
          "Things to do's Calendar, each list's own calendar, what each mark means, and fixing a wrong day.",
          ("Things to do", "Calendar", "Show:", "Feeding calendar", "Dose calendar", "Not recorded yet", "Show",
           "Not a done day — remove from the calendar", "Undo")),
    Topic("records", "Records for people, pets and vehicles",
          "A person's, pet's or car's own page: Edit, what is coming up, the timeline, Food and weight, visits, a "
          "medicine plan, and private parts behind Show.",
          ("People", "Pets", "Vehicles", "Summary", "Coming up", "Details", "History", "Edit", "Save changes",
           "Add a reading", "Arrange this page", "What happened, newest first", "Tell me if the weight goes below",
           "Tell me if the weight goes above", "Food and weight", "Check as complete", "Add a visit",
           "Who they saw", "Why, in your words", "Go back by", "Show", "Important details", "Medicine plans",
           "Times of day", "Days (leave blank for every day)", "Until (optional)", "Dose calendar",
           "Not recorded yet", "Hide details")),
    Topic("timeline", "What happened: one list for a pet or a person",
          "Everything recorded for one pet, person, car, job or routine, newest first.",
          ("What happened, newest first", "Show", "Earlier")),
    Topic("charts", "Charts and bars",
          "A pet's weights, bars per day, week or month, Food and weight, and what an empty bar means.",
          ("Last 3 months", "Last year", "All dates", "By day", "By week", "By month", "Earlier", "Food put out",
           "Times done", "Work done", "Jobs done", "Services done", "Doses recorded", "Show", "Food and weight",
           "Check as complete", "Spent per month")),
    Topic("my-views", "My views and arranging a page",
          "Your own page of up to three panels, private views, and moving or hiding cards on a page and on Home.",
          ("My views", "Make a new view", "Show a card for it on Home", "Make this view", "Add this panel",
           "Add a panel", "Show only", "Order", "Due this month", "Running costs", "Change this view", "Move earlier",
           "Move later", "Remove", "Change or remove this panel", "Print this view", "Delete this view", "Undo",
           "Private view", "Show details", "Arrange this page", "Hide", "Arrange Home", "This week at a glance",
           "Hidden on these pages", "Hidden on Home", "Show", "Put back as it was", "Done")),
    Topic("month-by-month", "Month by month",
          "Counts for each month once you say every entry is in, taking it back, How worked out and printing.",
          ("Thrown away or expired", "Home care jobs done", "Garden jobs done", "Month by month",
           "Not counted yet: you haven't said every entry is in", "Say every entry is in", "First day",
           "Last day (today or before)", "Save: every entry is in", "Change the dates", "Take this back", "Undo",
           "How worked out", "Print these months", "Earlier months", "Export my records")),
    Topic("prices", "What you paid, and money back",
          "Typing what you paid for a Stock in, Spent per month, and recording money back.",
          ("Bought or added", "What you paid (optional)", "Total for these goods", "Price for each one",
           "Review", "Save a price with this Stock in?", "Accept", "Spent per month", "Show", "Record money back",
           "Returned to the shop")),
    Topic("money", "Money: accounts, plans and a year",
          "Accounts and months, monthly plans, bringing in a bank file, money back, a year in Money, and Show.",
          ("What to track", "Money", "Add an account", "Starting balance", "Starting date", "Last 4 digits (optional)",
           "Add a transaction", "What was this for?", "Not sorted yet", "Move money between my accounts",
           "Money in and out this month", "Show balances", "Show amounts", "Hide amounts",
           "Plan an amount for a month", "Money plan", "Planned", "Money out recorded", "Left in this plan",
           "Carry unused amount into the next month?", "A cost that comes once a year", "Bring in from a bank file",
           "Read the file", "Which column is which", "Check again", "Bring in the ticked rows", "Undo",
           "Link this money back to a purchase", "Review the link", "Link money back",
           "Yes, this is more than was paid", "Undo link", "A year in Money", "Which period?", "Choose this period",
           "Choose categories to look through for tax time", "Review chosen entries",
           "Remove this entry from this list", "Clear this list")),
    Topic("bring-in", "Bringing in an old tracker",
          "Weigh-ins, feedings, doses or odometer readings you kept in a spreadsheet, brought in with one Undo.",
          ("Bring in earlier entries", "Show", "Read the file", "Match each column to a field", "Check the rows",
           "Rows that need fixing", "Names to match", "Possible repeats", "Add anyway", "Check again",
           "Dates that could be read either way", "These dates are read the way I meant",
           "Import from a spreadsheet")),
    Topic("emergencies", "Getting ready for emergencies",
          "Questions to think through, practice runs, the emergency sheet, the way-out sketch and Home layout, a grab "
          "list, your country pack and seasonal checklists.",
          ("Have you thought about…?", "Yes", "Not relevant", "Not yet", "Look at this again on", "Tell me more",
           "Look at this", "Not now", "Think it through", "Start this practice", "Save and continue later",
           "Save this practice", "Sources and local limits", "Emergency sheet (fridge copy)", "Who to call",
           "Call order", "Emergency sheet with private medical details", "Important details", "Set up my home",
           "Our way-out sketch", "Outside meeting place", "Check together",
           "We reviewed this sketch together today", "Print the sketch (A4)", "Print as text", "Home layout",
           "Ways out", "Shut-offs and power board", "Alarms and safety equipment", "Meters", "Our home",
           "Grab list", "Things to take", "What to take", "Take first", "Take next", "Only if there is time",
           "Where it is (printed)", "Where it is, kept private", "Who would carry it", "Show", "Your country pack",
           "Emergency numbers", "Drinking water", "One question for your household", "Due for a re-check",
           "Seasonal checklists you can switch on or off", "Switch on")),
    Topic("backups", "Backups and restore",
          "Where the daily copies are, looking at one first, putting it back, and Undo restore.",
          ("Save and exit", "Backups", "Also keep a copy on this computer", "Export my records",
           "Restore from a backup", "Your backups", "Check passed", "Cannot use this copy", "See what is in it",
           "What is in it", "What will happen", "Restore this backup", "Keep my records as they are",
           "Undo restore", "Keep the restored records")),
    Topic("helpers-and-review", "Helpers and Review",
          "What a helper is, Look only or suggest, its key in Settings, accepting or rejecting on Review with Undo, "
          "and what helpers never see.",
          ("Review", "Helpers", "Add a helper", "What may it do?", "Look only", "Look and suggest new records",
           "Which parts of your records?", "Make a key", "Connect an AI assistant",
           "Starting message for your assistant", "Make a new key", "Turn off access", "Accept", "Reject",
           "Accept ticked", "Reject ticked", "Added together", "Undo", "Look again")),
    Topic("sharing", "What your other computers get",
          "Choosing, list by list, what is kept ready for your other computers and what stays on this one.",
          ("What your other computers get", "Shared with your other computers", "Only on this computer",
           "Shared, but not the private details", "Shared, but not the amount", "Usual",
           "Share them or keep them here?", "Share them", "Keep them here", "Start sharing these private things?",
           "Undo", "Earlier sharing choices")),
)
BY_SLUG = {topic.slug: topic for topic in TOPICS}
# The Help index's plain headings (decision 0195), in a household's order; every topic is in exactly one, and TOPICS
# follows the same order so each page's "Other help pages" list reads the same way.
GROUPS = (
    ("First steps", ("getting-started", "private-and-show", "never-kept")),
    ("Every day", ("stock-and-batches", "needs-attention", "things-to-do", "calendars", "records", "timeline", "charts",
                   "my-views")),
    ("Money and looking back", ("month-by-month", "prices", "money", "bring-in")),
    ("Being ready", ("emergencies", "backups")),
    ("Helpers and other computers", ("helpers-and-review", "sharing")),
)


@help_pages.get("/help")
def help_index():
    groups = [(heading, [BY_SLUG[slug] for slug in slugs]) for heading, slugs in GROUPS]
    return render_template("help/index.html", topics=TOPICS, groups=groups)


@help_pages.get("/help/<slug>")
def help_topic(slug: str):
    topic = BY_SLUG.get(slug)
    if topic is None:
        abort(404)
    return render_template(f"help/{topic.slug}.html", topic=topic, topics=TOPICS)
