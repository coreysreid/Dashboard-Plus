"""Help (decisions 0189, 0194, 0195, 0203): short pages a household opens from the header, Settings or any page's "Help with this page", one task each, grouped on the index, with the control names they quote listed so tests keep them true."""
from __future__ import annotations

from dataclasses import dataclass

from flask import Blueprint, abort, has_request_context, redirect, render_template, request, url_for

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
           "Amount on hand", "Unit", "Keep at least", "Is this water safe to drink now?", "Batches", "Count this batch",
           "Stock in and out", "Bought or added", "Save and add another", "Shopping list", "Bring in a receipt",
           "Emergency sheet (fridge copy)", "Emergency sheet with private medical details", "Save and exit",
           "Save and exit now", "Saved and closed", "Switch to Read", "Switch to Edit", "All modules", "Menu", "Dashboard+", "The page Dashboard Plus opens on", "Restore from a backup", "Export my records", "Save a report")),
    Topic("private-and-show", "Private details and the Show button",
          "Which details wait behind Show, where they never appear, and where to keep them.",
          ("Show", "Hide details", "Emergency sheet with private medical details", "Important details",
           "What is sensitive", "Mark as sensitive", "Take off the mark", "Show redacted sheet", "Show detailed sheet",
           "Download redacted records", "Download detailed records", "Print it with private Notes",
           "Also print private Notes", "Detailed health download")),
    Topic("detail-levels", "How much you see: Simple, Standard and Advanced",
          "Choose a level, switch one thing on or off, and find something that is not shown.",
          ("Settings", "How much you see", "Sign-in", "Save switches", "Charts and bars", "Show everything for this page")),
    Topic("never-kept", "What Dashboard Plus never keeps",
          "Passwords, codes, full card and account numbers and ID are never kept, and what to write instead.",
          ("Tidy sensitive details", "Show what is saved")),
    Topic("stock-and-batches", "Stock and batches",
          "The Stock page and how food is sorted, Stock in and out, batches and use-by dates, using more than one batch at once, On order, Count this batch, Change unit, My own conversions, running low, the "
          "Shopping list and bringing in a receipt.",
          ("Stock items", "Needs action", "By place", "By category", "Table", "Use soon", "Buy more", "Getting low",
           "How food is sorted", "Sort food", "One Food category", "Fresh, Frozen and Dry food", "Types of food",
           "Amount on hand", "Keep at least", "Where it is", "Batches", "Amount in this batch", "Use by",
           "Stock in and out", "Bought or added", "Thrown away", "Returned to the shop", "Amount to add or use",
           "Which batch", "Where you put it", "Save and add another", "Confirm and record", "Go back", "Count this batch", "You counted",
           "Review count", "Save correction", "Change unit", "New unit", "Change the unit", "Undo this unit change",
           "My own conversions", "See what it means", "Save this conversion", "Changes",
           "Running low", "Needs attention", "Shopping list", "Make a shopping list", "Add what is running low",
           "Add something", "One of your Stock items", "Or type it", "Add to the list", "Tick", "Got it", "Take off",
           "Put it back", "Print the list", "We're home: bring these in", "Day you shopped", "Send to Review",
           "Review", "Accept", "Undo", "Mark it Received instead", "Keep it as a separate purchase", "Bring in a receipt", "Receipt lines", "Date on the receipt",
           "Shop (optional)", "Check the lines", "What is it?", "Decide on Review (Choose item there)",
           "Leave this line out", "How much you brought home", "On order", "Add to On order", "Received today",
           "Change amount or day", "Undo Received", "Cancel", "I have the use-by date", "I have the price")),
    Topic("needs-attention", "Needs attention",
          "What shows there and why: what is overdue, this week and later, running low, routine chores, weights you asked about, Stop telling me "
          "with Undo, and This week at a glance.",
          ("Needs attention", "Days of cover", "See each item counted or left out", "Weights you asked about",
           "Tell me if the weight goes below", "Tell me if the weight goes above", "Orders not here yet", "Received", "Cancel this order", "Running low", "Keep at least",
           "Make a shopping list", "Look at this first", "Overdue", "This week", "Later", "Routine chores", "Worth filling in", "Fill this in",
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
          "medicine plan, deleting and restoring, and private parts behind Show.",
          ("People", "Pets", "Vehicles", "Summary", "Coming up", "Details", "History", "This is a sample", "Not a sample", "Sample records", "Remove all samples…", "Put the samples back", "Edit", "Save changes",
           "Arrange this page", "What happened, newest first", "Tell me if the weight goes below",
           "Tell me if the weight goes above", "Food and weight", "Check as complete", "Add a visit",
           "Who they saw", "Why, in your words", "Go back by", "Remind me before Go back by", "Dismiss", "Plan from", "Record it given", "Save the plan", "Go back", "Show", "Important details", "Medicine plans",
           "Times of day", "Days (leave blank for every day)", "Until (optional)", "Dose calendar",
           "Not recorded yet", "Show details", "Not needed this time", "Mark as missed", "Undo",
           "Hours either side a dose counts", "Hide details", "Treatments and medicine", "Pet treatment plans",
           "Record a treatment", "Treatment calendar", "Treatments given", "Give again by", "Marked as missed",
           "Change the dose or times from a day on", "Undo this change", "Delete", "Restore it", "Erase for good", "Allow Erase for good")),
    Topic("timeline", "What happened: one list for a pet or a person",
          "Everything recorded for one pet, person, car, job or routine, newest first.",
          ("What happened, newest first", "Show", "Earlier")),
    Topic("charts", "Charts and bars",
          "A pet's weights, bars per day, week or month, Food and weight, two measures compared, days of the week, months of the year, when one shifted, a scatter plot of two measures, what was noticed, and empty bars.",
          ("Last 3 months", "Last year", "All dates", "By day", "By week", "By month", "Earlier", "Food put out",
           "Times done", "Work done", "Jobs done", "Services done", "Doses recorded", "Show", "Food and weight",
           "Check as complete", "Compare two measures", "Days of the week", "Show by day of the week", "Months of the year", "Show by month of the year", "When it changed", "Look for a shift", "Going up or down", "Smoothed", "Smooth over", "Show the smoothed line", "Look for a direction", "Scatter plot", "Show scatter plot", "Add a note about", "Look closer in Analysis", "Noticed in your records", "Not now", "Ask again", "Yes, they may be related", "Since the change you linked to a note or entry", "Days of the week since this change", "No", "Not sure", "That doesn't make sense", "Undo", "Say every entry is in", "Take this back", "Leave these days out of Analysis", "Spent per month")),
    Topic("my-views", "My views and arranging a page",
          "Your own pages, as many as you like, each up to twelve tiles, private views, and moving or hiding cards on a page and on Home.",
          ("My views", "Make a new view", "Show a card for it on Home", "Make this view", "Add this panel",
           "Add a panel", "Show only", "Order", "Due this month", "Running costs", "Change this view", "Move earlier",
           "Move later", "Remove", "Change or remove this panel", "Print this view", "Print detailed…", "Delete this view", "Undo",
           "Private view", "Show details", "Pin to a view", "Pin it", "New view", "Who sees it", "Household", "Only me", "Arrange this page", "Hide", "Arrange Home", "This week at a glance",
           "Hidden on these pages", "Hidden on Home", "Show", "Put back as it was", "Done", "Sort by", "Sorted by:",
           "Back to the original order", "Name this view", "Save this view", "Rename or delete a saved view")),
    Topic("month-by-month", "Month by month",
          "Counts for each month once you say every entry is in, taking it back, How worked out, printing, one month with its wins, and Recent activity.",
          ("Thrown away or expired", "Home care jobs done", "Garden jobs done", "Month by month",
           "Not counted yet: you haven't said every entry is in", "Say every entry is in", "First day",
           "Last day (today or before)", "Save: every entry is in", "Change the dates", "Take this back", "Undo",
           "How worked out", "Print these months", "Earlier months", "Export my records", "Recent activity", "Open", "Show", "Older", "Newer", "What your records did", "What our records did", "Wins written down",
           "Add a win", "Was this page useful?", "Worked out from your records", "Show the entries",
           "Did your records help?", "Yes, write it down", "Not this time", "Ask again",
           "Days of cover today", "Running low on the days kept",
           "Questions looked at on the days kept", "Last month in your records")),
    Topic("prices", "What you paid, and money back",
          "Typing what you paid for a Stock in, Spent per month, and recording money back.",
          ("Bought or added", "What you paid (optional)", "Total for these goods", "Price for each one",
           "Review", "Save a price with this Stock in?", "Accept", "Spent per month", "Show", "Record money back",
           "Returned to the shop")),
    Topic("money", "Money: accounts, plans and a year",
          "Accounts and months, monthly plans, bringing in a bank file, money back, a year in Money, and Show.",
          ("What to track", "Money", "Add to Accounts", "Starting balance", "Starting date", "Last 4 digits (optional)",
           "Add to Transactions", "What was this for?", "Not sorted yet", "Move money between my accounts",
           "Money in and out this month", "Show balances", "Show amounts", "Hide amounts",
           "Plan an amount for a month", "Money plan", "Planned", "Money out recorded", "Left in this plan",
           "Carry unused amount into the next month?", "A cost that comes once a year", "Bring in from a bank file",
           "Read the file", "Which column is which", "Check again", "Bring in the ticked rows", "Undo",
           "Link this money back to a purchase", "Review the link", "Link money back",
           "Yes, this is more than was paid", "Undo link", "A year in Money", "Which period?", "Choose this period",
           "One category per month", "Draw this category",
           "One plan over 12 months", "Draw over 12 months", "Under budget", "Set aside for once-a-year costs",
           "How often", "Show set aside", "Putting money aside from (optional)",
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
           "Questions looked at, kept each day",
           "Look at this", "Not now", "Think it through", "Start this practice", "Save and continue later",
           "Save this practice", "Your state and council (optional)", "None picked", "Save", "Sources and local limits", "Emergency sheet (fridge copy)", "Who to call",
           "Call order", "Emergency sheet with private medical details", "Important details", "Set up my home",
           "Our way-out sketch", "Outside meeting place", "Check together",
           "We reviewed this sketch together today", "Print the sketch (A4)", "Print as text", "Home layout",
           "Ways out", "Shut-offs and power board", "Alarms and safety equipment", "Meters", "Our home",
           "Grab list", "Things to take", "What to take", "Take first", "Take next", "Only if there is time",
           "Where it is (printed)", "Where it is, kept private", "Who would carry it", "Show", "Your country pack",
           "Emergency numbers", "Drinking water", "One question for your household", "Due for a re-check",
           "Seasonal checklists you can switch on or off", "Switch on",
           "Comms", "Who to reach and how", "Try which first", "Radios and devices", "Mark tested", "How it is",
           "Channels and frequencies", "Call signs and licences", "Radio log", "Comms plan", "Bills and insurance")),
    Topic("backups", "Backups and restore",
          "Where the daily copies are, looking at one first, putting it back, Undo restore, and encrypting your records.",
          ("Save and exit", "Backups", "Also keep a copy on this computer", "Export my records",
           "Also include my health lists", "Download redacted records", "Download detailed records", "Detailed health download", "Usefulness report", "Save the usefulness report",
           "Restore from a backup", "Is my data healthy?", "What was checked", "Problem", "Check", "Rebuild the quick-find lists", "Make a backup now", "Your backups", "Check passed", "Cannot use this copy", "See what is in it",
           "What is in it", "What will happen", "Restore this backup", "Keep my records as they are",
           "Undo restore", "Keep the restored records", "Encryption", "Make my Emergency Kit",
           "Encrypt my records now", "Remember the Secret Key on this computer", "Lock now", "Lock by itself",
           "Change the password", "Show the Emergency Kit", "Turn encryption off", "Open this backup")),
    Topic("connections-and-review", "Connections and Review",
          "What a connection is, Look only or suggest, its key in Settings, accepting or rejecting on Review with Undo, "
          "and what a connection never sees.",
          ("Review", "Connections", "Add a connection", "What may it do?", "Look only", "Look and suggest new records",
           "Which parts of your records?", "Let it use health lists", "Let it read access hints",
           "Save what it may read", "Make a key", "Connect an AI assistant",
           "Starting message for your assistant", "Make a new key", "Turn off access", "Accept", "Reject",
           "Change the amount", "Save and keep waiting", "Change then accept",
           "Accept ticked", "Reject ticked", "Added together", "Undo", "Look again", "What crossed",
           "Include sensitive details?", "Yes, let it read this", "No, give nothing", "Give it everything",
           "Set a password", "Who gave it what, and when")),
    Topic("sharing", "What your other computers get",
          "Choosing, list by list, what is kept ready for your other computers and what stays on this one, and who "
          "uses Dashboard Plus, each with an optional password, opening it on other devices at home, and keeping two computers the same.",
          ("What your other computers get", "Shared with your other computers", "Only on this computer",
           "Shared, but not the private details", "Shared, but not the amount", "Not answered yet",
           "Share them or keep them here?", "Share them", "Keep them here", "Share, but not the private details",
           "Show all", "Yes, take it over", "Take it back", "Stop seeing", "See it again",
           "Share all of these", "Start sharing these private things?",
           "Undo", "Earlier sharing choices", "Held on this computer", "Replace this detail", "Keep it held",
           "Who uses Dashboard Plus", "This is me in People", "Add this person", "Turn off",
           "Your password", "Set a password", "Change it", "Remove it", "Forgot it?", "Make a new recovery code",
           "An owner can give a new password", "Sign-in", "Sign in", "Sign out", "Set this PIN",
           "Forgotten password", "Turn sign-in off", "Other devices at home", "Turn on for this home network",
           "Make a pairing code", "Secure connection OK", "Pair this device", "Turn off access",
           "Turn off for every device", "Make a new home certificate", "Sync", "Add a computer to this one", "What crosses", "Make a code",
           "Join the main computer", "Sync now", "Take off the list",
           "Needs a choice", "Who sees each list", "Everyone in the household",
           "Only me", "A group", "Groups", "Changes", "What I share", "Save", "Sensitive details", "Stop sharing",
           "Shared with me")),
)
# The pages written for desktop 2.0 (decision 0388), in plain words, each with its own short page
NEW_TOPICS = (
    Topic("read-and-edit", 'Reading without changing anything: Read and Edit', 'Look around without changing anything by accident, and switch back.',
          ('Switch to Read', 'Switch to Edit', 'Show')),
    Topic("text-size", 'Text size: Normal, Larger and Largest', 'Make everything bigger to read, and put it back.',
          ('Settings', 'Text size', 'Menu')),
    Topic("whats-new", "What's new in 2.0", 'Where to find each new part of Dashboard Plus 2.0, in plain words.',
          ()),
    Topic("after-an-update", 'When Dashboard Plus is updated', 'The copy made before an update, what Home says, backing up first and going back.',
          ('Dashboard Plus was updated.', 'See your backups', 'Save and exit', 'Saved and closed', 'Is my data healthy?', 'Restore from a backup')),
    Topic("sorting-and-saved-views", 'Sorting a list and saving the order', 'Press a heading to sort, sort by more than one column, and keep an order under a name.',
          ('Sort by', 'Sorted by:', 'Back to the original order', 'Name this view', 'Save this view', 'Rename or delete a saved view')),
    Topic("filtering-a-list", 'Filtering a list', 'Show only the rows that match up to three plain conditions, and keep them in a saved view.',
          ('Filter', 'Show only rows where', 'Show only these rows', 'Clear filters', 'Save this view', 'Back to the original order')),
    Topic("my-own-conversions", 'My own conversions', 'Say what a scoop, a box or your own cup holds, so amounts still add up.',
          ('My own conversions', 'See what it means', 'Save this conversion', 'Changes')),
    Topic("pets-plan-and-doses", "A pet's plan and its doses", 'The plan says what should be given; the doses say what was given.',
          ('What to track', 'Treatments and medicine', 'Plan from', 'Pet treatment plans', 'Record it given', 'Go back', 'Save the plan', 'Undo')),
    Topic("go-back-by", 'Go back by', 'A date saved with a visit, a reminder on Needs attention, and Dismiss one visit at a time.',
          ('Add a visit', 'Go back by', 'Remind me before Go back by', 'Dismiss', 'Show', 'Undo')),
    Topic("data-health", 'Is my data healthy?', 'One line that says all is well or what to look at, and two safe repairs.',
          ('Is my data healthy?', 'What was checked', 'Problem', 'Check', 'Rebuild the quick-find lists', 'Make a backup now', 'Restore from a backup')),
    Topic("encrypted-records", 'Encrypted records: the password and the Secret Key', 'Turn encryption on, print the Emergency Kit, and what happens if both are lost.',
          ('Encryption', 'Make my Emergency Kit', 'Encrypt my records now', 'Remember the Secret Key on this computer', 'Lock now', 'Change the password', 'Show the Emergency Kit', 'Turn encryption off')),
    Topic("printing-and-health-download", 'Printing and the detailed health download', 'Redacted or detailed sheets, downloading your records, and the detailed health download.',
          ('Emergency sheet with private medical details', 'Show redacted sheet', 'Show detailed sheet', 'Print it with private Notes', 'Download redacted records', 'Download detailed records', 'Also include my health lists', 'Detailed health download')),
    Topic("owners-and-groups", 'Owners and groups: who sees each list', 'Everyone, only one person or a group, and how to make a group.',
          ('Sign-in', 'Who sees each list', 'Everyone in the household', 'Only me', 'A group', 'Groups', 'Yes, take it over', 'Changes')),
    Topic("limited-sharing", 'Sharing some details, and Shared with me', 'Let someone read a few details of a list that is only yours, and see what others share with you.',
          ('Only me', 'What I share', 'Save', 'Shared with me', 'Stop seeing', 'See it again', 'Sensitive details', 'Stop sharing')),
    Topic("other-devices-at-home", 'Other devices at home', 'Open your records on a phone or tablet at home, with a secure connection and a pairing code.',
          ('Other devices at home', 'Turn on for this home network', 'Secure connection OK', 'Make a pairing code', 'Pair this device', 'Turn off access', 'Turn off for every device', 'Make a new home certificate')),
    Topic("sync-between-computers", 'Sync between computers', 'Keep the same records on two or more computers at home, and what to do when both changed the same thing.',
          ('Sign-in', 'Other devices at home', 'Sync', 'Share them or keep them here?', 'Add a computer to this one', 'What crosses', 'Make a code', 'Join the main computer', 'Sync now', 'Needs a choice', "Keep this computer's", "Keep the other computer's", 'Take off the list')),
)
OLD_SLUGS = {"helpers-and-review": "connections-and-review"}  # an old bookmark is sent on (decision 0354)
# The Help index's plain headings (decision 0195), in a household's order; every topic is in exactly one, and TOPICS
# follows the same order so each page's "Other help pages" list reads the same way.
GROUPS = (
    ("First steps", ("getting-started", "whats-new", "after-an-update", "read-and-edit", "detail-levels", "text-size",
                     "private-and-show", "never-kept")),
    ("Every day", ("stock-and-batches", "my-own-conversions", "needs-attention", "things-to-do", "calendars",
                   "sorting-and-saved-views", "my-views", "charts")),
    ("People, pets and vehicles", ("records", "pets-plan-and-doses", "go-back-by", "timeline")),
    ("Money and looking back", ("month-by-month", "prices", "money", "bring-in", "filtering-a-list")),
    ("Being ready", ("emergencies", "backups", "data-health", "encrypted-records", "printing-and-health-download")),
    ("Connections and other computers", ("connections-and-review", "sharing", "owners-and-groups", "limited-sharing",
                                         "other-devices-at-home", "sync-between-computers")),
)
# Every topic in the order of the groups, so each page's "Other help pages" list reads like the index
_ORDER = [slug for _, slugs in GROUPS for slug in slugs]
TOPICS = tuple(sorted(TOPICS + NEW_TOPICS, key=lambda topic: _ORDER.index(topic.slug)))
BY_SLUG = {topic.slug: topic for topic in TOPICS}


@help_pages.get("/help")
def help_index():
    groups = [(heading, [BY_SLUG[slug] for slug in slugs]) for heading, slugs in GROUPS]
    return render_template("help/index.html", topics=TOPICS, groups=groups)


@help_pages.get("/help/<slug>")
def help_topic(slug: str):
    if slug in OLD_SLUGS:  # the browser keeps the "#" part, and the page still answers to its old headings
        return redirect(url_for("help_pages.help_topic", slug=OLD_SLUGS[slug]))
    topic = BY_SLUG.get(slug)
    if topic is None:
        abort(404)
    return render_template(f"help/{topic.slug}.html", topic=topic, topics=TOPICS)


# Help with this page (decision 0203): the one place that says which help topic, and which of its sections, each page
# points to. A target is "slug" or "slug#section-id"; None means the Help index on purpose (no one topic fits yet).
# A page not named here follows the list it shows (LIST_HELP), and anything else falls back to the Help index.
PAGE_HELP: dict[str, str | None] = {
    "home": "getting-started",
    "start": "getting-started",
    "close_page": "getting-started#save-and-exit",
    "setup.setup_page": "getting-started#your-first-ten-minutes",
    "tile_pages.overview": None,  # the Settings tiles (decision 0389)
    "setup.settings_page": None,  # Settings reaches every part of the program, so the whole index is the best help
    "attention_page": "needs-attention",
    "all_modules.page": "getting-started#all-modules",  # decision 0337
    "open_launch_page": "getting-started#all-modules",  # only forwards (decision 0374)
    "chart_pages.supply_page": "needs-attention#what-shows-there-and-why",
    "chart_pages.running_low_by_day": "needs-attention#what-shows-there-and-why",
    "checklist.today_page": "things-to-do#today-this-week-this-month-this-year",
    "checklist.week_page": "things-to-do#today-this-week-this-month-this-year",
    "checklist.month_page": "things-to-do#today-this-week-this-month-this-year",
    "checklist.year_page": "things-to-do#today-this-week-this-month-this-year",
    "checklist.undated_page": "things-to-do#today-this-week-this-month-this-year",
    "seasonal_pages.page": "things-to-do#seasonal-checklists",
    "calendar_pages.todo_calendar": "calendars",
    "calendar_pages.calendar_page": "calendars#calendars-for-one-pet-or-person",
    "chart_pages.dots_page": "charts#a-pets-weight",
    "bar_pages.bars_page": "charts#bars-over-time",
    "compare_pages.compare_page": "charts#food-and-weight",
    "compare_month_pages.compare_page": "charts",
    "analysis_pages.page": "charts#compare-two-measures",
    "analysis_pages.week_page": "charts#days-of-the-week",
    "analysis_pages.month_page": "charts#months-of-the-year",
    "analysis_pages.change_page": "charts#when-it-changed",
    "analysis_pages.trend_page": "charts#going-up-or-down",
    "analysis_pages.scatter_page": "charts#scatter-plot",  # decision 0339
    "analysis_pages.smooth_page": "charts#smoothed-over-n-days",
    "noticed_pages.page": "charts#noticed-in-your-records",
    "timeline_pages.timeline_page": "timeline",
    "plan_change.change_page": "records#changing-a-plan",  # decision 0349
    "clinic_pages.clinic_page": "records#visits-to-a-doctor-dentist-or-other-clinic",  # decision 0330
    "pages.count_batch": "stock-and-batches#count-this-batch",
    "pages.split_done": "stock-and-batches#use-across-batches",
    "pages.received_form": "stock-and-batches#on-order",  # Received with a change (decision 0324)
    "pages.unit_change_form": "stock-and-batches#change-unit",
    "shopping.shopping_list": "stock-and-batches#shopping-list",
    "shopping.home": "stock-and-batches#shopping-list",
    "shopping.print_list": "stock-and-batches#shopping-list",
    "receipt.start": "stock-and-batches#bring-in-a-receipt",
    "receipt_line.choose": "stock-and-batches#bring-in-a-receipt",
    "my_views_pages.views_page": "my-views",
    "my_views_pages.view_page": "my-views#change-print-or-delete",
    "my_views_pages.edit_page": "my-views#change-print-or-delete",
    "my_views_pages.add_page": "my-views#kinds-of-panel",
    "my_views_pages.pin_page": "my-views#pin-to-a-view",
    "outcome_pages.page": "month-by-month",
    "outcome_pages.how_worked_out": "month-by-month#how-a-number-was-worked-out",
    "outcome_pages.print_view": "month-by-month#print-and-keep",
    "outcome_month.page": "month-by-month#what-your-records-did",
    "recent_pages.recent_page": "month-by-month#recent-activity",  # decision 0338
    "ledger_pages.accounts_page": "money#accounts-and-each-month",
    "ledger_pages.account_page": "money#accounts-and-each-month",
    "ledger_pages.month_page": "money#accounts-and-each-month",
    "ledger_pages.categories_page": "money#accounts-and-each-month",
    "ledger_pages.category_page": "money#accounts-and-each-month",
    "ledger_plans.plan_page": "money#monthly-plans",
    "ledger_plans.change_page": "money#monthly-plans",
    "ledger_plans.irregular_page": "money#monthly-plans",
    "ledger_import.start": "money#bring-in-a-file-from-your-bank",
    "ledger_import.done": "money#bring-in-a-file-from-your-bank",
    "ledger_money_back.status_page": "money#money-back",
    "ledger_year.year_page": "money#a-whole-year",
    "bring_in.start": "bring-in",
    "bring_in.done": "bring-in",
    "imports.choose": "bring-in",
    "questions.all_questions": "emergencies#questions-to-think-through",
    "questions.question_list": "emergencies#questions-to-think-through",
    "questions.question_page": "emergencies#questions-to-think-through",
    "drills.all_drills": "emergencies#practice-think-it-through",
    "drills.drill_list": "emergencies#practice-think-it-through",
    "drills.drill_page": "emergencies#practice-think-it-through",
    "drills.run_page": "emergencies#practice-think-it-through",
    "drills.step_page": "emergencies#practice-think-it-through",
    "exit_sketch.page": "emergencies#the-way-out-sketch-and-home-layout",
    "exit_sketch.text": "emergencies#the-way-out-sketch-and-home-layout",
    "exit_sketch.sheet": "emergencies#the-way-out-sketch-and-home-layout",
    "home_setup.page": "emergencies#the-way-out-sketch-and-home-layout",
    "home_setup.place_page": "emergencies#the-way-out-sketch-and-home-layout",
    "country_pack_pages.country_pack": "emergencies#your-country-pack",
    "moves.review": None,  # moving a reminder between lists has no help topic yet
    "review.review": "connections-and-review#checking-what-was-suggested",
    "review.earlier": "connections-and-review#checking-what-was-suggested",
    "review.change_form": "connections-and-review#checking-what-was-suggested",
    "helper_settings.helpers_page": "connections-and-review#add-a-connection-and-its-key",
    "helper_settings.old_address": "connections-and-review#add-a-connection-and-its-key",  # forwards (decision 0354)
    "sharing_pages.sharing_page": "sharing",
    "helper_settings.crossed": "connections-and-review#what-crossed",  # decision 0353
    "sensitive_pages.page": "private-and-show#what-is-sensitive",  # decision 0351
    "detail_pages.page": "detail-levels",  # decision 0379
    "text_size_pages.page": "text-size",  # decision 0391
    "who_uses_pages.who_uses": "sharing#who-uses-dashboard-plus",  # decision 0309
    "approval_pages.page": "connections-and-review#sensitive-details",  # decision 0368
    "owner_pages.lists_page": "owners-and-groups",  # decision 0375
    "owner_pages.list_page": "owners-and-groups",
    "owner_pages.groups_page": "owners-and-groups",
    "share_pages.shared_with_me": "limited-sharing#shared-with-me",  # decision 0378
    "conversion_pages.page": "my-own-conversions",  # decision 0383
    "share_pages.shares_page": "limited-sharing",
    "share_pages.share_page": "limited-sharing",
    "sign_in_pages.page": "sharing#signing-in",  # decision 0369
    "sign_in_pages.forgotten": "sharing#signing-in",
    "sign_in_pages.settings_page": "sharing#signing-in",
    "tls_pages.page": "other-devices-at-home",  # decision 0377
    "sync_pages.page": "sync-between-computers",  # decision 0381
    "password_pages.page": "sharing#your-password",  # decision 0367
    "pages.replace_detail_form": "sharing",  # Replace this detail is explained with sharing (decision 0303)
    "tidy.page": "never-kept",
    "stock_pages.page": "stock-and-batches#the-stock-page", "stock_pages.food_setting": "stock-and-batches#how-food-is-sorted",
    "stock_pages.sort_food": "stock-and-batches#how-food-is-sorted",  # decisions 0412 and 0406
    "samples.page": "records#sample-records", "samples.confirm": "records#sample-records",  # decision 0411
    "erase.confirm": "records#deleting-a-record",  # decision 0335
    "export_pages.export_page": "printing-and-health-download#downloading-your-records",
    "usefulness_pages.usefulness_page": "backups#where-the-copies-are",
    "whats_new_pages.page": "whats-new",  # decision 0388
    "integrity_pages.page": "data-health",  # decision 0382
    "integrity_pages.preview": "data-health",
    "restore.backup_list": "backups#where-the-copies-are",
    "restore.preview": "backups#look-at-a-copy-first",
    "restore.restored": "backups#undo-a-restore",
    "encryption_pages.page": "encrypted-records",  # decision 0376
}
# Pages that show one list or one of its records (the grid, a record's page, its forms, a daily page) point to the
# topic for that list: a "module__table" entry first, then the module's own entry.
LIST_HELP: dict[str, str] = {
    "stock": "stock-and-batches#items-and-batches",
    "stock__movements": "stock-and-batches#stock-in-and-out",
    "stock__refunds": "prices",
    "stock__orders": "stock-and-batches#on-order",  # On order (decision 0324)
    "people": "records#a-records-page",
    "people__important_info": "private-and-show",
    "pets": "records#a-records-page",
    "pets__weigh_ins": "records#pets-weights-and-food",
    "pets__vet_visits": "records#visits-to-a-doctor-dentist-or-other-clinic",
    "pet_feeding": "records#pets-weights-and-food",
    "person_visits": "records#visits-to-a-doctor-dentist-or-other-clinic",
    "medicine_plan": "records#a-medicine-plan",
    "medicine_doses": "records#a-medicine-plan",
    "pet_treatment_plan": "pets-plan-and-doses",
    "vehicles": "records#a-records-page",
    "vehicle_running": "records#a-records-page",
    "routines": "things-to-do#routines",
    "home_care": "things-to-do",
    "garden": "things-to-do",
    "money": "money#accounts-and-each-month",
    "money__budgets": "money#monthly-plans",
    "money__money_back": "money#money-back",
    "readiness": "emergencies#questions-to-think-through",
    "grab_list": "emergencies#a-grab-list",
    "home_layout": "emergencies#the-way-out-sketch-and-home-layout",
    "medical": "emergencies",
    "site_capabilities": "emergencies",
    "bills_insurance": "records#a-records-page",
    "collections": "records#a-records-page",
    "comms": "emergencies#comms",
    "documents": "records#a-records-page",
    "home_inventory": "records#a-records-page",
    "lent_out": "records#a-records-page",
    "utilities": "records#a-records-page",
    "wine": "records#a-records-page",
    "wins": "records#a-records-page",
}
# A printable sheet points to the part of help about it; any other sheet to printing one.
SHEET_HELP: dict[str, str] = {
    "people": "emergencies#the-emergency-sheet",
    "stock": "emergencies#the-emergency-sheet",
    "grab_list": "emergencies#a-grab-list",
    "home_layout": "emergencies#the-way-out-sketch-and-home-layout",
    "comms": "emergencies#comms",
}
SHEET_DEFAULT = "getting-started#print-a-sheet-to-keep-handy"


def help_target(endpoint: str | None, view_args: dict | None = None) -> str | None:
    """The help topic, with its section, for one page: "slug" or "slug#section", or None for the Help index."""
    args = view_args or {}
    if endpoint == "sheets.show_sheet":
        return SHEET_HELP.get(str(args.get("module", "")), SHEET_DEFAULT)
    if endpoint in PAGE_HELP:
        return PAGE_HELP[endpoint]
    table = str(args.get("table", ""))
    module = str(args.get("module", "")) or table.split("__")[0]
    return LIST_HELP.get(table) or LIST_HELP.get(module)


def help_href(endpoint: str | None, view_args: dict | None = None) -> str:
    """The address of the help for one page, falling back to the Help index when no topic is named."""
    target = help_target(endpoint, view_args)
    return f"/help/{target}" if target else "/help"


@help_pages.app_context_processor
def help_with_this_page():
    """Every page's "Help with this page" address; none on the help pages themselves or outside a request."""
    if not has_request_context() or (request.endpoint or "").startswith("help_pages."):
        return {"page_help": None}
    return {"page_help": help_href(request.endpoint, request.view_args)}
