# Dashboard Plus

**Look after what your household has.**
Know what you have, where it is, and when it's running out.

## What it is

Dashboard Plus is a free program for your own computer. It keeps track of
what your home has: the pantry and when to reorder, emergency water, tools,
your pets, the people to call in an emergency, and anything else you care
about. It shows you in plain pictures and gentle questions what is running low
and what needs doing. You do not need to be good with computers.

## What 2.0 includes

- **Modules, one for each part of a home** (28 come with it, each can be switched
  on or off): People, Household stock, Pets and their feeding and treatment plans,
  Medical readiness, Medicine doses and plan, Doctor and other visits, Vehicles and
  their running log, Home layout, Home inventory, Home care, Vegetable garden,
  Routines, Bills and insurance, Utilities, Money, Important documents, Things
  lent out, Collections, Wine, Readiness, Site plans, Grab list, What our
  records did and Comms (who to reach if phones are down; newly built, with its
  release, 2.0 or 2.1, not yet chosen). A module is made of plain files, so you can [write your own](docs/MODULES.md).
- **A cleaner look**, and **How much you see**: Simple, Standard or Advanced.
- **Read and Edit**, so you can look around without changing anything.
- **Text size** (Normal, Larger or Largest), kept for each person, so everything is easy to read.
- **Sorting, filters and saved views:** press a heading to sort, show only the rows
  you want, and keep a sort with its filters under a name.
- **Accounts and sharing:** each person can have a password and sign in; each list
  can belong to everyone, one person or a group, and you can share just a few
  details of a list. **Shared with me** shows what others share with you.
- **Encrypted records** (optional), **Is my data healthy?**, and a copy made
  before every update.
- **Backups and restore:** a copy every day and when you close, a preview of any
  copy, **Restore from a backup** with Undo, and **Export my records**.
- **Other devices at home** (a phone's browser) and **Sync** between your own
  computers, both optional and kept inside your home.
- **Printing and sheets:** an emergency sheet for the fridge and a sheet for most
  modules, in black on white, leaving private details out unless you ask.
- Your own unit conversions, a pet's plan kept apart from its doses, and short
  **Help** pages for every part. After an update, Home links to **What's new in 2.0**.

**Not in 2.0:** phone and tablet apps (planned for 3.0; a phone can use its
browser at home), automatic sync, and the four modules planned after it (Mapping,
Meal plan, Paper copies and Fitness). See [`docs/ROADMAP.md`](docs/ROADMAP.md).

## How to install it

There is no installer and no administrator password: you unpack a folder and open
it. Your records are kept in a `data` folder you can see (on a Mac, in your
Library folder), and they stay on your computer. Get the download for your
computer from the [Releases page](https://github.com/coreysreid/Dashboard-Plus/releases):

| Your computer | Download | Then |
|---|---|---|
| Windows 10 or 11 | `Dashboard-Plus-2.0.0-windows.zip` | Right-click it, choose *Extract All*, then double-click **Open Dashboard**. |
| Mac with Apple silicon (M1 or later) | `Dashboard-Plus-2.0.0-macos-arm64-unsigned.zip` | Drag **Dashboard Plus** into Applications and open it. |
| Linux, 64-bit Intel or AMD | `Dashboard-Plus-2.0.0-linux-x86_64.tar.gz` | Unpack it, then run `./open-dashboard.sh`. |

Windows and macOS **will warn you the first time**, because this free program is
not signed with a paid certificate. That is expected, and each guide says
exactly what to click: [Windows](#using-it-on-windows),
[Mac](#on-a-mac-preview-not-signed-yet) and [Linux](#on-linux-preview). Each
guide also says how to check your download, update, get your records back and
uninstall without losing them.

To **update**, click **Save and exit**, copy your `data` folder somewhere safe,
and put the new program in place without touching `data` (the
[release notes](docs/releases/v2.0.0.md) have the steps). A copy of your records is made
before anything changes.

## Our promise about your privacy

- **Your records stay on your own computer.** Nothing is sent anywhere unless
  you choose to: make a connection (a program or AI assistant you give a key) or keep
  another computer of your own in step over your home network (Sync).
- **No passwords, ID numbers or full card or bank numbers are ever kept.** It
  asks who to call, where something is kept, or only the last four digits.
- There is no online account, no company server and no advertising. A password, if you set one, is only for telling the people in your home apart on your own computer.
- Encryption is off until you turn it on. If you do, keep the Emergency Kit
  safe: if you lose both the password and the Secret Key, the records cannot be
  opened by anyone.

**See it first:** [`docs/EXAMPLES.md`](docs/EXAMPLES.md) shows four made-up
households (a family with pets in Australia, three generations in the United
States, one person in the United Kingdom, and the Nguyens with four years of
records for charts and timelines) at every stage, from the first start
to saving and exiting. To load the fourth: `python tools/load_example.py nguyen --data <an empty folder>`.

**Status: beta.** Version 2.0 is made for Windows, Mac (preview, Apple silicon) and Linux
(preview) ([release notes](docs/releases/v2.0.0.md), decision 0386). It works, but
it is new: keep a copy of anything important somewhere else too, and tell us
what goes wrong on the
[Issues page](https://github.com/coreysreid/Dashboard-Plus/issues). See
[`docs/ROADMAP.md`](docs/ROADMAP.md) for what comes next.

## What it does today

- **No passwords, codes or full numbers, ever:** Dashboard Plus never keeps
  passwords, PINs, alarm or door codes, full card or bank account numbers, ID
  numbers or copies of ID, so a copy of your records cannot be used for major
  fraud. It asks instead who to ask, where it is kept ("In the password
  manager"), or only the last 4 digits (••••1234), and refuses a full card
  number typed anywhere. Anything like that saved before is hidden until you
  tidy it on **Tidy sensitive details** (Home tells you), with a backup first
  and Undo. Every add form and notes box shows one calm line saying so, and an
  AI assistant is told the same rule when it starts.
- **People:** who lives here, family, neighbours, the doctor and the vet; *Who
  to call*, in order; important details such as allergies, hidden on screen
  until you choose to show them.
- **Help:** short pages, one task each, from **Help** at the top of every page
  or in Settings, under six plain headings: getting started, what is new in 2.0, updates, Read and Edit, Text size, sorting and filtering a list, private details
  and Show, what is never kept, stock and batches with the Shopping list and
  receipts, Needs attention, Things to do and routines, calendars, records for
  people, pets and vehicles, the timeline, charts, My views, Month by month,
  prices, Money, bringing in an old tracker, getting ready for emergencies,
  backups, Is my data healthy?, encrypted records, connections and Review, sharing, owners and groups, other devices at home and sync. They work without the internet and
  print cleanly.
- **How much you see:** choose Simple, Standard or Advanced in **Settings**, and
  switch single things on or off. Each person has their own with sign-in on.
  Every page with something left out has **Show everything for this page**, and
  backups, sharing and approvals show at every level.
- **A one-page emergency sheet** to print and put on the fridge. It needs no
  internet. A second version also lists the medical details. It prints your
  country's emergency number from its country pack, with where it came from,
  and, with Utilities on, each service's outage or fault line.
- **Your country pack** (Australia, New Zealand, the United Kingdom and the
  United States so far): national emergency numbers, national bodies and the
  drinking water amount an official page gives, each linked to that page with
  the day it was checked, ending with a question to check with your local
  authority. Other countries see "No country pack yet". When a state or council
  is chosen, its numbers print on the emergency sheet too; none has been checked
  and added yet (decision 0385).
- **Pets are off until chosen:** naming a pet in the welcome questions switches
  Pets on. A treatment's plan (what, how much, how often, from when) is kept
  apart from each dose given, so changing the plan never changes a dose
  (decision 0385).
- **Set up my home:** one page, offered after the welcome questions and always
  on Home and in Settings, to add your rooms and areas, the storage spots inside
  them (Kitchen › Pantry › Shelf 3), and which rooms connect, through a door,
  an open doorway, stairs or a door to outside.
- **Our way-out sketch:** your rooms drawn as boxes, floor by floor, with lines
  for the ways between them, doors to outside and your outside meeting place,
  plus the same facts as a list. It marks what still needs checking, prints on
  as many numbered pages as it needs, and always says it is a practice aid, not
  a certified or safe route. Codes and private details never appear on it.
- **Household stock:** what you have, where it is kept, how many to keep at
  least, and when it expires. Record what comes in and goes out (bought, used,
  expired, thrown away, given away) and the count updates itself.
- **Needs attention:** what is running low, what expires soon, about how many
  days of water you have for the people (and pets) in the house, drawn as a
  bar against the aim on Home (decision 0266), and details
  worth filling in, such as an emergency contact with no phone number.
- **Things to do:** Today, This week, This month and This year (and No date
  yet) in one place, from the dates you already recorded: Home care and Garden
  jobs, alarm and kit checks, pet treatments, vehicle dates, document reviews,
  things lent out, and **Routines**, your own repeating tasks such as watering
  the pot plants or putting the bins out. Each task is finished the same way
  as on its own page (Home care's Mark done, Garden's Mark done, a vehicle
  service's Record it done, or Open
  to update). Something late shows once, as "Due since", never as a pile of
  missed days or a streak; a repeat only ever offers the next date, and Undo
  puts a tick (or a press of Mark done or Mark returned) back straight after.
  Weeks start on the day you choose in Settings. **Seasonal checklists**
  (with Routines, for Australia, the United Kingdom and the United States) are
  off until you switch one on; then This month shows it in its season only,
  with a link to a national source beside each item, and each item can be
  ticked done for this season and undone.
- **Charts:** *What is counted* on Home's water card shows each
  water item behind the days of drinking water, as a bar with its litres, and
  every item left out with the reason (not safe to drink, or not in litres).
  A pet's page shows its recorded weights as dots by date, and you can choose
  the pet and the dates. **Add a note to this chart** puts your own words on a
  day or a few days ("Started the new dry food", "Stayed at the kennel") as a
  numbered line or band, listed under the chart; a vehicle's odometer chart
  takes notes too. Each chart has a table with the same values, prints,
  and works with a keyboard or screen reader. They show what was written down,
  never a health or safety verdict.
- **Compare two measures:** pick two things you record day by day, such as a
  pet's food put out and its weight, and see whether they tended to go up and
  down together, on the same day or up to a week later, as dots and a table.
  It says how many days that rests on, says nothing below 20, never says one
  caused the other, and counts an empty day as 0 only once you say every entry
  is in for those dates. **Days of the week** shows one of them by day of the
  week, and says whether some days tended to be higher or lower, only once
  every day of the week has at least 3 days. A note on a pet's or vehicle's
  chart can ask for its days to be left out of Analysis, such as a week at the
  kennel, and the page lists them. **When it changed** finds the one day a
  measure's level shifted most, only when it is clear, with the middle value
  before and after and your notes near that day; with no note near it, it asks
  whether you know what happened and opens a note for that day. **Going up
  or down** says whether a measure tended to rise or fall, such as a pet's
  weight over months, and about how fast, never why. Each chart
  ends with **Look closer in Analysis**, linking these pages for what it shows.
  **Noticed in your records**, linked from Home, checks everything at once and
  asks about up to 3 clear shifts from the last 3 months, never saying why.
  When you wrote a note near one, it asks whether they could be related and
  remembers your answer, and asks the same about a pet's first feeding of a
  new food. A pet's weight that tended to go up or down over the last 3
  months is noticed too, and asked about, never explained. A Yes shows under
  that note on the record's chart,
  where you can take it back. While one waits, Home shows a card for it.
- **What our records did:** when your records help, such as noticing a pet
  eating less before a vet visit or using food before its use-by date, **Add
  a win** in a few words, with an amount only if you know it. Only you write
  these, never a connection or Dashboard Plus, and Month by month counts them once
  you say every win is in. The list draws them per month or week as bars.
  **What your records did** shows one month on one
  page: its wins, amounts added up only when the unit is the same, and each
  Month by month count beside the month before. With Stock on, it also says
  how many things used that month were used by their batch's use-by date,
  and how many after. After a vet visit it asks **Did your records help?**;
  Yes opens Add a win on that day for you to say what helped. It also shows
  today's days of drinking water beside the aim.
  **Usefulness report** in Settings saves how often the program's questions got
  an answer, as counts only, for you to share if you choose.
- **Pet feeding log:** each time you put food in a pet's bowl, refill it or
  give a treat, from the pet's page with **Add food** (a phone-sized form that
  fills in the time now and, for you to check, your last choices). An amount is
  food *put out*, not food eaten. Home says, for each pet, "Rex · 2 feedings
  recorded today · 240 g put out", and the day's page adds up only matching
  units ("120 g and 1 pouch put out"; a scoop is never turned into grams) and
  says when an entry has no amount. A day with no entry says "No feeding entry
  recorded today", never that a pet was not fed. Days follow your household's
  own time zone. A **Pet feeding log** sheet prints every entry for the last 14
  days (or dates you choose) with each day's totals, or says the range is too
  long and offers shorter ones. A connected program may suggest feedings; one that looks
  like an entry already there, or like another waiting, is marked **Possible
  repeat feeding entry** on Review with **Accept as another feeding** and
  **Reject this copy**. Off until you choose, **Food taken from Stock** says
  which Stock item a food comes from; saving food put out as that food then
  asks "Take 0.12 kg off Example dry dog food in Stock?" before saving, only in
  the same unit or grams and kg (or ml and litres), never guessed. Editing,
  deleting, Restore and Undo move that Stock out with the feeding, once.
- **Calendars and trends:** a pet's page shows a **Feeding calendar**: the
  month as a grid where each day with a feeding shows ● and how many, and
  Previous month and Next month. Each of a pet's treatments and medicines has
  a **Times given calendar** of the days it was given, and **Times given per
  month** as bars; its Give again by date stays on the treatment's page. **Things to do → Calendar** shows every dated list together: ✓ Done and – Skipped on the day it happened, and each routine's
  next date once, ○ Due or ◇ Planned. Every mark has its own symbol as well
  as a colour, there is a legend, and the same days are listed in words. A
  blank day only means nothing was recorded; nothing is ever called missed.
  A pet's weights can be shown for the last 3 months, the last year or all
  dates, with "Since the reading before: up 0.3 kg, from 4.4 kg to 4.7 kg" in
  words and a line between readings, on a scale that still starts at zero.
  When the weights clearly tended to go up or down over those dates, the
  chart says so and about how fast, never why.
  It shows Home care's work
  done and Do again by dates, Garden jobs marked done and their due dates,
  each vehicle's registration, insurance and service dates, and each bill or
  policy's check date, each paper's review or renewal date, first aid kit
  checks, smoke alarm tests and the day a lent thing is due back, with each line in words starting with its list
  ("Home care · Clear the gutters: Job done"). **Show: All / Home care /
  Vegetable garden / ...** links keep one list at a time. A bill's amount and
  any private detail are never on a calendar.
  Earlier times show too: each earlier day a vehicle service, an alarm test,
  a return or a garden job was recorded as done stays on its day, read from
  the record's own history, marked "(an earlier time, from its history)". A
  date typed back to fix it or changed again the same day never counts, and
  an undone Mark done never shows. A date cleared a day or more after it was
  typed (a thing lent again) stays as a done day, and an old Mark done with a
  Done on typed later counts once, on the typed day. If one of these earlier
  days is wrong, **Not a done day — remove from the calendar** under its line
  takes it off (and off Jobs done per month), with **Undo**; the record's
  history keeps a line for it, with **Put back on the calendar**.
- **Bars over time:** a pet's page shows **Food put out per day** (or per
  week or month), in one unit at a time, such as grams or pouches, never added
  together or converted; a routine's page shows **Times done per month**; a
  person's page shows **Doses recorded per week**, every medicine together,
  with each medicine's own bars only after **Show**; until then the chart says
  "this person" and its chooser lists people by number. Every bar has its value in
  words and the same values are in a table; a day, week or month with nothing
  written down says "nothing recorded", never "missed", and this week or month
  is striped and says "so far".
  Garden jobs now keep a **Done on** date (Mark done fills in today; older
  jobs keep no date, never a guessed one), and the Garden calendar and list
  link to **Jobs done per month**: every job together, one count for each day
  a job was done. Each planting's page also draws what was **Harvested** per
  week or month, in kilograms, items or bunches one at a time, never added
  together (decision 0257).
  A garden job can also say **Who usually does it**, one of your People, shown on
  the list and the Garden plan sheet (with People switched off, the job saves
  without one and says how to add it).
- **Food and weight:** a pet's page puts the food put out each week beside its
  recorded weights: two charts on the same weeks, each in its own unit, and the
  same weeks in a table. It says plainly that food put out is not food eaten,
  that records moving together do not say why a weight changed, and that it is
  not feeding or medical advice. A week counts only after someone presses
  **Check as complete** for it (and **Take back** undoes that); a week with
  nothing written down says "No entries", never zero. Until there are 12 checked
  weeks and 6 weigh-ins over 12 weeks it draws nothing side by side and says
  what is missing. It never works out a correlation number.
- **Fuel and distance:** write down each time fuel goes into a vehicle (L, US
  or UK gallons). For each month someone checks as complete that has two
  odometer readings, the vehicle's page shows the fuel put in between them
  beside the distance, as fuel economy in the unit you choose in Settings (L per
  100 km, km per L, or miles per US or UK gallon), converted exactly, with a
  dot for each compared month. Any other month says why it is not compared, and
  with nothing to compare yet it says "Not enough to compare yet". It never says
  why the figures changed and gives no advice.
- **My views:** make as many pages of your own as you like (up to twenty), each up to twelve tiles: a chart, calendar,
  bars, timeline or food and weight for one pet, person or car and a period, or
  a simple table of one list (up to six of its columns, one filter such as
  "Pet is Rex", and an order). A panel can also show a car's **running costs**
  (the Money out you linked to it, by category, amounts after Show) or one table
  of everything **due this month** or next month across every list. A view can have a card on Home, which draws
  its first chart or bars small when nothing in the view is private (decision 0265). A view only shows
  records, can be marked Household or Only me (a mark only until accounts exist), can have cards pinned to it from anywhere in the app with **Pin to a view**, and every change can be undone. Private details stay behind **Show**
  and are never printed from a view.
- **What you paid and Spent per month:** when you save a bought Stock in, or
  later, you can type what you paid and say whether it is the total or the
  price for each one, in your household's currency (chosen in Settings). A
  receipt price a connected program read stays on Review for checking and is never saved
  by itself. **Spent per month** (on Household stock) counts your Stock ins;
  **Show** adds up the prices, overall and for each category, one currency at
  a time. A Stock in without a price is counted, never read as zero, and the
  page says it covers only prices that were typed in. Prices are never on
  lists, sheets or the export, or given to a connection. They stay on this computer
  unless you choose to share them with your other computers.
- **Used per week:** each Stock item's page draws how much was marked **used**
  each week or month, in the unit saved on each Stock out, so you can see how
  fast you go through rice or water. Thrown away, given away and stocktake
  corrections are not counted as use (decision 0258).
- **Thrown away or expired:** the same page draws how much of the item went off
  or past its date each week or month, so you can see when you buy more than you
  get through (decision 0262), and how much was **bought or added**, so what
  came in sits beside what went out (decision 0264).
- **Amount on hand by day:** each Stock item's page draws the amount on hand
  at the end of each day its records changed, as dots for the last year, with
  a table of the same days and a dashed line at today's **Keep at least**.
  A day with no dot means nothing changed in your records that day; a change
  typed in late shows on the day it was typed. After **Change unit**, only the
  days in the new unit are drawn and earlier days stay in the table in their
  own unit. No prices and no guesses about the future (decision 0320).
- **On order:** things you have ordered or paid for that have not arrived yet
  have their own list and their own column beside the amount on hand, and never
  count as on hand. Press **Received** when one comes: that saves an ordinary
  Stock in dated that day (change the amount or day first if needed; only how
  much came is asked, and the day, use-by date and price are tick boxes for
  what you have now, decision 0380), with Undo. An order can be cancelled with Undo, a late one says how many days late,
  and a Stock in dated after today points you to On order instead. Its cost is
  private and stays on this computer (decision 0324).
- **Use across batches:** a Stock out larger than the oldest batch is no longer
  refused. A step says what comes from each batch ("This takes 2 from the batch
  used by 01/05/27 and 1 from the batch used by 01/11/27. Use the oldest
  first."), oldest use-by first and undated last; **Confirm and record** saves
  one Stock out per batch, with one Undo for all, and **Go back** saves nothing.
  A batch you choose is never split, and more than you have in all is still
  refused (decision 0370).
- **Running low by day:** Needs attention links to a page showing, for the last
  90 days, how many Stock items were below their **Keep at least** on each day
  the Running low list was saved, as dots and a table of the same days with how
  many had none left. A day with no dot was not saved because the dashboard was
  not opened that day, never a day with nothing low. Counts only, no item names
  or prices (decision 0321).
- **Go back by nudge:** with Doctor and other visits switched on, Settings offers
  **Remind me before Go back by** (off, 2, 3 or 7 days; off until chosen). When
  on, Needs attention shows one line such as "2 visits to go back to soon", or
  that a Go back by day has passed. It never names a person, clinic, reason or
  date, links to the closed Visits list and shows nothing when the count is zero.
  Each visit has its own **Dismiss**, which puts away that visit only, with
  **Undo**; it returns only if its date is edited (decisions 0350 and 0385).
- **Money back and a price on Review:** on a Stock in with a price, **Record
  money back** saves a refund tied to it, in the same currency and never more
  than was paid unless you tick that it is. **Spent per month** says it in
  words and in its table ("3.80 AUD spent, less 3.00 refunded") and never
  draws a negative bar. A refund never changes the stock; if the goods went
  back, you also record a Stock out with the reason **Returned to the shop**.
  On Review, a bought Stock in has **Save a price with this Stock in?**: you
  type the price (the paper's is shown beside it for checking and never
  filled in) and it is saved when you press Accept. A Stock in's page also
  shows its worked-out **Line total** after **Show**.
- **What happened, newest first:** a pet's page and a person's page end with
  one list of everything recorded for them, under month headings: each
  weigh-in with the change since the one before ("up 0.3 kg since 2 Oct"),
  each vet visit and treatment given, feedings as one line a day ("3 feedings
  recorded on Tue 24 Nov · 240 g put out"), and doses as one line a day that
  says only how many until **Show** names each medicine. Every kind has its
  own symbol beside its words, and **Earlier** goes back a page.
  A vehicle's page lists its odometer readings ("up 1,240 km since 2 Oct",
  only between readings in the same unit, never converted) and service
  estimates (never an amount); a Home care job's page lists the work done; a
  routine's page lists each time it was done or skipped. After **Show**, a
  dose reads in the medicine's own words, with no id.
- **Medicine doses:** each dose of medicine given to a person, from **Record a
  dose** on their page: the medicine is chosen from that person's own
  medication details (People → Important details), with the time now and, for
  you to check, the last medicine and who gave it filled in; an amount is
  optional and never copied from an earlier dose. The person's page says "1
  dose entry recorded today" and the times, nothing more; **Dose history**
  shows each medicine and amount only after **Show details**. The same
  medicine for the same person within two hours asks first, with **Keep this
  as another dose**. Doses are never on Home, a printed sheet, the
  spreadsheet export or given to a connection, and Dashboard Plus never says by
  itself that a dose was missed. People only: pets keep their treatments in Pets. A **Dose
  calendar** on the person's page shows the month with ● and how many doses
  on each day, never which medicine or how much; **Show** on the calendar
  lists each day's doses. The list of every dose and each dose's own page say
  only "Private history — press Show to see it." until **Show** is pressed
  (a button, never a link), and so does any list marked private.
- **Vehicle running log:** what each vehicle's odometer showed and when, as
  dots on the vehicle's page ("Last recorded: 48,500 km on 20/11/26"), in the
  km or miles you choose in Settings and never converted. A reading lower than
  the last one, or in another unit, asks **Go back** or **Save as entered**
  first. A service's page lists its dealer, independent or other quotes with
  their dates; the amounts and what each covers stay private behind **Show
  estimated cost and scope**. They are estimates, not a bill or a
  recommendation, and the service date you typed stays the only reminder.
- **Meter readings:** what an electricity, gas or water meter showed and when,
  on the service's page in Utilities as dots joined by a line, with "up 180 kWh
  since the reading before" and about how much a day that was, in words. Under it, **Average a day between
  readings** draws one bar for each pair of readings, so a winter or a new appliance shows up. A lower reading, or
  another unit, asks first; nothing works out a cost or a bill.
- **Bills and insurance:** each bill or policy with who provides it (from
  People), how often it comes and the next date you want to check it, and
  optionally a vehicle or a place. Thirty days before, Needs attention and
  Things to do say "bill check due", "policy check due" or "vehicle insurance
  review or renewal due"; nothing works out the next date and nothing says a
  bill was paid or cover is active. The amount, what it covers, the last 4
  digits of the policy or account and notes stay private on this computer. If Vehicles already reminds you
  about car insurance, nothing moves until you choose **Keep reminders in
  Vehicles** or **Review and move to Bills**, one policy at a time, with
  **Transfer back** to undo; each policy keeps one reminder.
- **Money** (switched on only if you choose it in Settings): your own
  accounts (everyday, savings, credit card, cash, loan or other), each with a
  starting balance and date, its currency and, if you like, only its last 4
  digits. Record money in or out with what it was for, chosen from 120 starter
  categories in your country's words (rename or put any away; past
  transactions keep theirs), and as many tags as you like, typed freely.
  **Move money between my accounts** saves one move that changes both
  balances and is never spending or income. **Accounts and balances**, each
  account's entries newest first with the balance after each and the balance
  at the end of each day as dots for the last year (decision 0260), and **Money in
  and out this month** by group and category (a chart and the same amounts in
  a table) show amounts only after **Show**. It never connects to a bank, and
  every Money list stays on this computer until you choose to share it.
  **Bring in from a bank file** reads a CSV you downloaded from your bank into
  one account: you check which column is the date, description and amount
  (remembered for that account's next file), every row is previewed with likely
  repeats unticked, full card and account numbers are masked to their last 4
  digits, and one Undo takes them all off again. The file itself is never kept.
  A **Money plan** sets an amount each month for one group or one category,
  in one currency, and shows it beside the Money out you recorded: planned,
  recorded, and what is left ("Under budget: 190.00 AUD left in this plan", or
  "30.00 AUD more recorded than planned" when it goes over), with the days left in the month. Moves between your accounts
  never count, money back is shown on its own line, and an unused amount
  carries into the next month only if you choose. **A cost that comes once a
  year** works out a monthly share of something like vehicle registration.
  A yearly bill or policy also shows **Set aside**, on its own page and on the
  Money plan page: how much to put aside each week, fortnight or month to have
  it by its date (decision 0326).
  A plan never moves or keeps money aside, and its amounts show only after
  **Show**. After Show, **One plan over 12 months** draws one plan's Money out
  recorded each month for the year, with what was available or that it had no
  plan that month (decision 0263). **Link this money back to a purchase**, on a Money in's own page,
  lets you say which earlier Money out a refund was for (and, if you like, the
  same money back recorded in Household stock). You choose it, review it and
  save it; nothing is ever linked for you. The month page then names linked
  money back as part of Money in, in the month it came back; the purchase
  keeps its own month and amount, and a plan's Left never changes. One
  **Undo link** removes only the link. **A year in Money** adds up a calendar
  year, a 12-month year from a month you choose, or your own dates, one
  currency at a time: only a count until **Show**, then Money out and Money in
  by category and by month, with bars per month (decision 0259) and any one
  category per month (decision 0261), moves left
  out and money back kept in Money in. You can tick categories to look through for tax time and take single
  entries off that list; it is never saved, never calls anything deductible,
  and there is no download yet. A connection you tick Money for sees names, dates and categories only,
  never an amount, a balance, who was paid, a note or a bank file layout, and
  it can never add anything to Money.
- **Have you thought about…?** (Readiness) 49 calm questions about fire,
  flood, storms, heat, power cuts, medical needs and leaving home quickly, each
  with the official page it came from and the date that page was checked. Only
  the questions that fit what you told Settings are asked (storeys, the things
  that can happen where you live, pets, mobility needs). Answer Yes, Not
  relevant or Not yet, or open Tell me more. When one of your records may
  already answer a question (a first aid kit with its place, an emergency
  contact with a phone number) it is offered for you to confirm, never
  answered for you; if that record changes, the question comes back. Home
  shows at most two at a time, and the count says how many you have looked
  at, never whether you are "safe".
- **Think it through** (Readiness) eight calm practice runs, one question at
  a time: water behind a bathroom wall, a bedroom fire at night, a kitchen
  fire, a break-in at 2 am, the car stopping far from home, three days without
  power, a regional tap-water warning and a cyclone forecast (where cyclones
  are ticked in Settings). Each step shows the records that may help, such as
  your water shut-off and its place, or says exactly what is not recorded yet
  with a link to add it. Your own words stay private on this computer: never
  exported, sent or given to a connection. Stop part-way and continue later, or
  save the practice with the date you choose to look again. Every drill first
  says to phone the emergency service if anyone is in danger (000, 111, 911 or 999
  by country, otherwise your local number) and lists its sources with the date
  each was checked; it never says your home is safe.
- **Comms** if phones are down: who to reach, how and on what channel, in the
  order to try, on one printable page. Also your radios (from two UHF CB
  handhelds to ham gear) with **Mark tested**, channels and frequencies you
  type yourself (none are filled in), call signs with a renewal reminder, and a
  radio log that starts only on this computer. It never says anyone may
  transmit.
- **Connections (early, called Helpers before):** the programs and AI
  assistants allowed to read or suggest changes, each with its own permissions.
  Nothing is shared until you tick it. Give one a key in Settings so it can
  look at the parts of your records you choose, and only the
  lists you leave ticked inside each part (decision 0308), and suggest
  new ones, or changes to ones you have. Nothing is added or changed until you
  accept it on the Review page, where a change shows each field as it was and as
  suggested, and can be accepted only while the record is still as it was
  read. A connection can never delete a record. Private
  details (the fields marked private) are not shared with a connection, unless an
  owner says yes to them for it on a second page, with their password (decision 0368). Health
  lists (pet treatments, vet visits, food and weight notes, important details)
  and Home layout's access hints are kept from it too, whichever parts you
  tick, unless you tick **Let it use health lists** or **Let it read access
  hints** for that connection; both start unticked, and unticking takes the yes back
  at once (decisions 0301 and 0305). Those ticked before passwords existed were
  turned off once, to be ticked again (decision 0372). Medicine doses, medicine plans and doctor
  visits stay private and are never given. **Settings, What is sensitive** lists
  every private detail with its reason, and lets you mark more, such as where
  something is kept, so no connection is sent it (decision 0351). Each connection
  says how many records it read and suggested, and **What crossed** shows it by
  day and list, counts only (decision 0353). What a connection reads can leave this
  computer: an AI assistant sends what it reads to the company that runs it,
  unless it runs entirely on this computer. Do not type
  codes or medicines into ordinary notes. A program reading a receipt can show
  the line and price each row came from (for checking only, never saved), and
  can send a new Stock item with its first Stock in as one group: accepting
  the Stock in adds the item too, rejecting the item rejects both. A new Stock
  item can also arrive as one suggestion with its amount on hand, unit, use-by
  date and place, just like your own Add form: accepting it adds the item and
  its first batch together. Review says each Stock in plainly ("Add 1 pack
  of Red lentils on 20/11/26") and, after Accept all, what was added. A
  receipt line it could not match waits on Review with **Choose
  item** (pick one of your Stock items or make a new one, then confirm the
  amount and date) and **Skip line**, which you can undo until **Finish
  receipt review**. If a receipt looks like one already sent, by a program or
  a spreadsheet import, Review says so and waits until you choose **Reject
  this copy** or **Keep this as another purchase**. After Accept, Accept all,
  Accept ticked or a Reject, one **Undo** takes off what that press added and
  puts the suggestions back as waiting; it changes nothing once something it
  added was edited or used since.
- **Bring in a receipt:** on Stock items or Stock in and out, type or paste
  the lines of one shopping receipt with the shop and date. You see how each
  line was read and matched (only an item with the same name is matched;
  close items and common goods are offered), then it goes to Review as one
  receipt, with the same repeat check and Undo. Card, payment and total lines
  are left out first, the price is for checking only, and photos of receipts
  are not read yet (decision 0170).
- **Shopping list:** from Stock items or Needs attention, **Add what is
  running low** lists each item below its Keep at least with how much brings
  it back up, in the item's own unit, never twice. Add anything else, change
  amounts, tick lines off in the shop or print a one-page list; none of this
  changes Stock. **We're home: bring these in** sends the ticked lines to
  Review as one receipt, so Stock rises only when you accept, with Undo. The
  list stays on this computer and keeps no prices (decision 0177).
- **Starting message for your assistant:** each one in Settings, Connections
  has a message to copy into the assistant's chat. It lists the lists that
  connection may use, their fields, what is private, how stock amounts work and
  today's limits. It gives one invented example for each list with its own ways
  of working (pet weigh-ins, feedings, odometer readings, a routine's times, Garden
  jobs) and says what is never given to a connection (medicines and health unless you said yes, prices, money back, codes:
  you type those in yourself), and that units and times follow your own day. It
  holds no records, private details or key. The assistant
  can read the same guide itself (the `dashboard_how_to_help` tool). While
  moving records in, Review warns when a new item's amount and a Stock in for
  it would count twice, and when a suggestion's text holds a private detail
  you already keep; a program that names a place instead of picking it is told
  the exact matches and to ask you.
- **Connect an AI assistant:** assistant apps that support MCP can use a
  connection through the connector that comes with Dashboard Plus
  (`python -m dashboard.connector`). Settings, Connections shows the settings to
  paste in. The key is a password, and an online assistant sees what it
  reads. Before sending the key, the connector checks that the address
  really is your Dashboard Plus, so an old address cannot catch it. The
  settings point to a small address file in the Dashboard Plus folder, so you
  paste them once and an ordinary restart needs no new copy. If a key was lost
  or may have been seen, **Make a new key** replaces it and keeps the connection's
  name, access and Review history.
- **Import from a spreadsheet:** bring rows from a CSV file into any list
  (Settings). You see which rows are ready and what is wrong with the rest
  before anything is sent, and nothing is added until you accept it on the
  Review page.
- **Bring in earlier entries:** weigh-ins, food given, medicine doses, a
  pet's treatments given and vet visits, odometer and meter readings you kept in an old spreadsheet can be added in one go
  from that list's page, with every row shown first and one **Undo** for the
  whole lot. See [Bringing in your old tracker](#bringing-in-your-old-tracker).
- **What your other computers get:** in Settings, every list and each of its
  details says whether it will be **Shared with your other computers** or kept
  **Only on this computer** (and, for a list with private details, **Shared,
  but not the amount**). Nothing is shared until someone in the household says
  yes: each list starts **Not answered yet**, so it stays on this computer, and
  you answer list by list or with **Share all of these** for a whole part. Money
  lists start on this computer only, and codes and access details are never shared.
  Keeping something here happens at once; starting to share something private
  asks first, says what will start going, and has **Undo**. Nothing is sent
  until you turn on **Sync** and connect a computer.
- **Who uses Dashboard Plus:** in Settings, the people who use the program on
  this computer, each an owner or a member (decision 0309). Rename a person,
  link them to their own People record with **This is me in People**, add a
  person or turn one off; at least one owner always stays on. The list stays on this computer: never exported, shared or given
  to a connection. Changes made before sign-in show in history as "You"
  while one person is listed, and as "Someone using this computer (before
  sign-in)" once there are two or more.
- **Your password and Sign-in**, both optional: in Settings, each person can
  have one password. It is asked for before a connection is given something
  sensitive. When two or more people use this computer, an owner can turn on
  **Sign-in**, so everyone opens Dashboard Plus with their name and password,
  or a PIN for this computer. History then says who did what. Only a scrambled check of a password or PIN
  is kept, never the password itself, and it is never exported or shared.
- **Other devices at home**, off until you turn it on in Settings: open
  Dashboard Plus on a phone, a tablet or another computer in your home, over a
  secure (TLS) connection that needs no internet. Each device trusts this
  computer's own certificate once and is paired with a one-use code. A paired
  device opens the same records, but not Settings, and **Turn off access** stops
  it. Your records stay on this computer.
- **Sync** (decision 0381), off until you turn it on in Settings: two or more
  computers in one home each keep a full copy of the lists you share, and swap
  changes over your home network when you press **Sync now**. No internet, no
  company and no server. If the same detail was changed on both, **Needs a
  choice** on Review shows what each computer has and you pick; nothing is
  overwritten silently. A sync that is interrupted goes on at the next press.
  Another person's computer never gets a list that is only yours. Money, files
  and group lists do not sync yet.
- **Who sees each list and Groups** (decision 0375): with Sign-in on, a list
  can belong to everyone, to **Only me**, or to a group, such as the leaders of
  a scout troop. Nobody else sees it: not in menus, search, counts, prints,
  exports or what a connection reads. Every list starts with everyone.
- **What I share and Shared with me** (decision 0378): the owner of a list
  that is only theirs can let a person or a group read just the details they
  tick, such as a name and an emergency phone number. Sensitive ones need a
  password. **Shared with me** shows it all on one screen, with whose it is on
  every row. **Stop seeing** puts away what you do not want to see, and a list
  somebody gives you is yours only after you say yes (decision 0383).
- **My own conversions** (decision 0383): the usual units convert by
  themselves (g and kg, ml and cups). Add your own, such as 1 scoop = 25 g for
  the dog food, and it is used when food comes off Stock and in totals. You see
  what it means before saving, and can remove it.
- **Printing private details** (decision 0383): a view of yours has *Print
  detailed…*, and a sheet can carry private Notes. Both name what would be on
  the paper and ask first, every time.
- **Lists that sort like a sheet** (decision 0380): press a heading for A to Z,
  again for Z to A, add a second and third column in **Sort by**, and
  **Save this view** to keep a sort as a button above the list, for you only.
  Printed sheets are not affected.
- **Filters on every list** (decision 0394): open **Filter** above a list and say, in
  plain words, **Show only rows where** a column is, is not, contains, is before,
  is after, is empty or is not empty something; up to three conditions, all of which
  a row must pass. The list says **Showing 12 of 40**, works together with sorting,
  and **Save this view** keeps the filters too. Private details are never filtered on
  or counted. Printing prints the rows shown; Export my records always has every record.
- **One look on every page** (decisions 0374 and 0384): a menu on the left, white
  and grey tiles that sit slightly raised, quiet grey buttons, one purple button
  for the one thing you are expected to do on a screen, red only for a risky action
  or a problem, and a yellow or red dot with a word for status (nothing for fine).
  The unlock and device pages match the rest, tables keep their column names in view
  on long lists, and printed sheets stay plain black on white.
- **Read or Edit, wide pages and a health check** (decision 0382): one switch at
  the top of every page makes the whole program look-only (nothing can be
  changed, even by a form sent another way; printing and Review still work), kept
  for each person. Lists, Analysis and calendars use the full width of the
  window. **Is my data healthy?** in Settings gives one pass-or-problem line with
  the day it was checked, what was checked in plain words, safe fix-it buttons
  that show what they will do first, and a yellow or red alert on Home only when
  something is wrong.
- **Automatic backups**, every day and every time you close it safely, and
  **Restore from a backup** in Settings: check a backup and compare it with
  now, put it back, and undo that if it was the wrong one.

## Bringing in your old tracker

If you kept pets' weights, feedings, treatments, vet visits or medicine doses in a
spreadsheet before,
you do not have to type them again:

1. Add the pets and people first, for doses each person's medicines
   (People, Important details, kind Medication), and for treatments given each
   pet's treatments (Pets, Treatments and medicine). Nothing new is made from the
   file: a name has to match one you already have, or you choose it.
2. In your spreadsheet, choose Save As, then "CSV UTF-8". A heading row such as
   `Pet, Date, Weight` or `Date, Time, Given to, Medicine, Amount, Unit` works.
   Dates your usual way or as 2026-02-13; times like 8:00 am or 20:00, in the
   date column or their own. Weights in kg or lb: write the unit after the
   weight (21.3 kg) or in a Unit column; without one, your usual unit from
   Settings is used and shown on every row. Nothing is converted.
3. Open the list (for example Weigh-ins or Medicine doses) and press **Bring in
   earlier entries**. For doses press **Show** first, when nobody else is
   looking: the next pages show the medicines and amounts.
4. Choose the file, check the matches, then look over every row: rows to fix,
   names to choose, and possible repeats (the same pet or person at the same
   time as an entry already there), which are skipped unless you tick
   **Add anyway**.
5. Press **Bring in**. The next page has **Undo** if anything looks wrong.

The file is read on this computer only. It is never saved and never sent
anywhere, and connections can never use this.

## Using it on Windows

You need 64-bit Windows 10 or 11. Nothing is installed, no administrator rights are
needed, and no settings on the computer are changed. A second backup copy is kept in
your account's local app data folder. It runs happily from a
USB stick.

1. **Get the zip.** Open the [Releases page](https://github.com/coreysreid/Dashboard-Plus/releases) and, under the newest
   release, download `Dashboard-Plus-<version>-windows.zip`. (Before the first
   release, or to try a newer test build: open the newest run on `main` with a
   green tick on the [Actions page](https://github.com/coreysreid/Dashboard-Plus/actions)
   and download **dashboard-plus-windows** under *Artifacts*; you need to be
   signed in to GitHub, and the zip is inside a zip.)
2. **Unzip it** where you want it to live: your Documents folder or a USB stick.
   Right-click the zip, choose *Extract All…*, then *Extract*. You get a folder
   called `Dashboard Plus`. Opening it inside the zip does not work; it tells
   you to extract it first. Leave it out of a folder that syncs to the internet, such as OneDrive.
3. **Double-click `Open Dashboard`.** Windows will probably warn you first
   (see "Warnings you may see" below: click *More info*, then *Run anyway*). Then
   a small black window opens (leave it open while you use the dashboard) and
   your browser shows the dashboard. If no page appears, double-click it again;
   if your browser cannot be opened, the black window shows an address to copy
   into it.
4. **Answer the setup questions:** who lives here, your country and type of
   home, and what you want to track. You can change these later in *Settings*.

### Checking a download (if you like)

Each release has a file `SHA256SUMS.txt`: one long code for each download. If
the code of your file is the same, your copy is complete and is the one GitHub
built. In File Explorer, open the folder with your download, right-click an
empty space and choose *Open in Terminal* (or type `powershell` in the address
bar and press Enter). Type this, with your file's name, and press Enter:

```
Get-FileHash Dashboard-Plus-<version>-windows.zip
```

Compare the code under *Hash* with the line for that file. Capitals do not
matter. If they differ, delete the file and download it again.

### Warnings you may see, and why

Dashboard Plus is free and not signed with a paid certificate, so Windows does
not know who made it. **Nothing is wrong with the file.** You can check it is
the one GitHub built, as above.

- **A blue box, "Windows protected your PC", "Unknown publisher".** Click
  **More info**, check the file is `Open Dashboard.bat`, then click **Run anyway**.
- **Or a smaller box, "Open File - Security Warning".** Click **Run**.
- Windows may ask again for *Save and exit Dashboard*; answer the same way. To
  stop these questions for good, before unzipping, right-click the zip, choose
  *Properties*, tick **Unblock** at the bottom and click *OK*. Only do this for a
  zip you downloaded from this project's GitHub page.
- **Your antivirus removes or blocks a file.** A new, unsigned program is
  sometimes flagged by mistake. Check the download as above. If it matches, open your
  antivirus's history of blocked items, restore the file and allow the
  `Dashboard Plus` folder, or tell us on the Issues page which antivirus and
  which file. If it does not match, delete the download.
- **The Windows firewall asks about "Python".** It only does this if you turn on
  *Other devices at home* in Settings, because Dashboard Plus uses its own copy of
  Python. Tick **Private networks** only, then *Allow access*. Choose *Cancel*
  if you do not use other devices.

Dashboard Plus listens only on this computer (the address starts with
`127.0.0.1`), so no other device can open it. That changes only if you turn on
*Other devices at home*. It finds a free port by itself, so another program using
one never stops it. If a security program stops it from listening at all, the
black window says so.

### Closing it

Click **Save and exit** at the top of the page, or double-click `Save and exit
Dashboard` in the folder. It makes a backup and finishes writing before it stops.
**Always do this before unplugging a USB stick.** If you close the black window or
shut the computer down instead, nothing is lost, but the closing backup is
skipped; the next start carries on as normal.

### Where your data is

- Your records are in the `data` folder inside `Dashboard Plus`. **This folder
  is not encrypted unless you turn that on:** anyone who has the folder (or the
  USB stick) can read it. Keep the stick somewhere safe.
- To **encrypt your records and backups**, open Settings, then *Encryption*. You
  choose a password and print an Emergency Kit with a Secret Key. Opening the
  records then takes both. **If you lose both, the records are gone for good**
  (decision 0376).
- Backups are kept in two places: `data\backups`, and on the computer itself in
  `%LOCALAPPDATA%\Dashboard Plus\backups` (paste that into the File Explorer
  address bar to open it). The last 14 daily backups and 10 closing backups
  are kept.
- To **erase a deleted record for good**, first switch on *Allow Erase for good*
  in Settings (it starts off). The deleted record's page then offers it, asks
  you to type ERASE, and wipes its details and their history. This cannot be
  undone, and older backups may still hold the details (decision 0335).
- To **go back to a backup**, open Settings, then *Restore from a backup*. Your
  records as they are now are copied first, so *Undo restore* can put them
  back. Connection keys are not part of a backup, and a restore never brings back
  a sharing, connection or pairing yes you took back since.
- *Export my records* in Settings makes spreadsheet files. Lists of health
  details are left out unless you tick *Also include my health lists*, and
  their private details are only in the separate *Detailed health download*,
  which asks for a password every time (decision 0383).
- To **update**, close the dashboard, then replace everything in the
  `Dashboard Plus` folder **except the `data` folder**. To be safe, copy the
  `data` folder somewhere else first. The next start backs up your data before
  changing anything; Home then says so, and *Restore from a backup* lists that
  copy as *Before an update*.
- An **older version cannot open** records a newer one has updated. It says so
  and leaves them alone. To go back, use the `data` folder you copied.
- To **start a fresh copy** for someone else, copy the folder without its
  `data` folder; they get their own setup questions.
- To **move to a new computer**, copy the whole folder with its `data` folder.

### Uninstalling

Click **Save and exit**. Copy the `data` folder out if you want to keep your
records, then delete the `Dashboard Plus` folder. Nothing else was installed.
The second backup copy in `%LOCALAPPDATA%\Dashboard Plus` stays until you
delete that folder too; leave it if you may want your records back.

### If something goes wrong

Error pages explain the problem in plain words and offer **Save a report**,
which writes a file in the `data\reports` folder. It holds technical details
about the problem; read it before sharing it with anyone. Report problems on the
[Issues page](https://github.com/coreysreid/Dashboard-Plus/issues), and never
include real names, phone numbers or other personal details.

## On a Mac (preview, not signed yet)

The Mac app is a **preview**. It is not signed or checked
("notarised") by Apple, so macOS will warn you before it opens. It has only been built
and checked automatically on GitHub's Apple silicon Macs, not yet tried by a
person on a real Mac. You need macOS 11 (Big Sur) or later and a Mac with
Apple silicon.

**Intel Macs:** there is no version for them. A library that encrypts records
and connections is no longer made for Intel Macs, and we do not ship an old copy
of it (decision 0386). If another computer at home runs Dashboard Plus, an Intel
Mac can open it in its browser: see *Other devices at home* in Settings there.

**Check your Mac first.** Choose **Apple menu, About This Mac**. Continue only
if **Chip** begins with M1, M2, M3 or a later Apple chip and your macOS version
is 11 or later. If it says **Processor: Intel**, this download is not for your
Mac.

To check the download (if you like), open **Terminal** (in Applications,
Utilities), type `shasum -a 256 ` with a space after it, drag the zip into the
window and press Return. The code should match the line for that file in the
release's `SHA256SUMS.txt`. If it does not, delete the zip and download it again.

1. **Get the zip.** Open the [Releases page](https://github.com/coreysreid/Dashboard-Plus/releases) and, under the newest
   release, download `Dashboard-Plus-<version>-macos-arm64-unsigned.zip`, then
   open it in Finder. (For a newer test build: sign in to GitHub, open the
   newest run on **main** with a green tick on the
   [Actions page](https://github.com/coreysreid/Dashboard-Plus/actions) and
   download **dashboard-plus-macos-arm64-unsigned** under *Artifacts*. That is
   a ZIP inside a ZIP: open the outer one, then the inner one.)
2. **Drag `Dashboard Plus.app` into your Applications folder.**
3. **Double-click Dashboard Plus.** The first time, macOS says it could not
   verify that Dashboard Plus is free of malware. This is because the app is
   not signed by Apple, and every app downloaded from the internet is checked
   like this; it does not mean anything is wrong. Click **Done** (not *Move to
   Trash*, which is called *Move to Bin* on some Macs). Then open **System
   Settings**, choose **Privacy & Security**, scroll down to the message about
   Dashboard Plus and click **Open Anyway**, then confirm with your password or
   Touch ID. The button only appears after you have tried to open the app once,
   and for about an hour afterwards. You may need to allow each new unsigned
   preview build separately. If the warning or button is different from these
   steps, stop and tell us your macOS version and the words on screen. Do not
   turn off Mac security checks. On macOS 14 or earlier you can instead
   Control-click the app, choose **Open**, then **Open** again.
4. Your browser shows the dashboard. Answer the setup questions as on Windows.

There is no separate app window or Dock icon: after opening the app, look for a
new Dashboard Plus page in your browser. If it is not visible after about 20
seconds, bring your browser to the front and check its tabs. If you closed only
the tab, open the app once to bring the page back. To stop Dashboard Plus
itself, click **Save and exit** on that page and wait for **Saved and closed**.
If a failure alert appears, note its words (without personal details) for the
Issues page.

**If you close the browser tab,** Dashboard Plus is still running: open the app
again to get the page back. If you restart the Mac without clicking **Save and
exit**, your records are safe and the app simply starts again next time.

**Where your data is:** in this Mac account's Application Support folder,
separate from the app: `Library/Application Support/Dashboard Plus` inside your
home folder (in Finder, choose *Go*, *Go to Folder…* and paste
`~/Library/Application Support/Dashboard Plus`). Someone with access to this Mac
account or its backups may be able to read it. Replacing the app does not erase
it.

**To update:** choose **Save and exit** and wait for **Saved and closed**. To be
safe, copy the folder above somewhere else first.
Download and unzip the new preview, then drag its **Dashboard Plus** app into
Applications; if Finder asks, choose **Replace**. Open it, follow any new
unsigned-app warning, and check that your existing records are still there. Do
not delete the Application Support folder during an update.

**To uninstall without losing your records:** click **Save and exit**, then
delete only **Dashboard Plus** from Applications. Your records stay where they
are, and a new copy of the app finds them. Delete the folders below only if you
deliberately want to erase your local copies, after checking any backup you want
to keep. They are separate folders:

- `~/Library/Application Support/Dashboard Plus` (your records)
- `~/Library/Application Support/Dashboard Plus Backups` (the second backup copy)
- `~/.local/share/dashboard-plus` (second copies from before they moved; only on
  a Mac that used an earlier version)

## On Linux (preview)

There is a portable **preview** folder for Linux (decision 0290). It is built,
unpacked, started and closed automatically on GitHub for every change, but has
not yet been tried by a person on every kind of Linux. You need a 64-bit Intel
or AMD computer (`uname -m` says `x86_64`) with a current Linux, such as Ubuntu
20.04 or later (not a very small one such as Alpine). It is not for ARM computers
such as a Raspberry Pi; those run it from the project folder (see *For
contributors*). Nothing is installed and no administrator rights are needed. The
download is about 27 MB, and about 100 MB once unpacked.

1. **Get the tar.gz.** Open the [Releases page](https://github.com/coreysreid/Dashboard-Plus/releases) and, under the newest
   release, download `Dashboard-Plus-<version>-linux-x86_64.tar.gz`. To check
   it, compare `sha256sum` of the file with the line for it in the release's
   `SHA256SUMS.txt`.
2. **Unpack it** where you want it to live, for example your home folder or a
   USB stick: `tar -xzf Dashboard-Plus-<version>-linux-x86_64.tar.gz`. You get a
   folder called `Dashboard Plus`.
3. **Start it.** In a terminal, in that folder, run `./open-dashboard.sh`. Your
   browser shows the dashboard; there is no app window. Answer the setup
   questions as on Windows.
4. **Stop it** with **Save and exit** on the page (or `./save-and-exit.sh`)
   before you move the folder or unplug a USB stick.

`./add-to-menu.sh` lists it in your applications menu (decision 0243); it
writes one file in your home folder, and `./remove-from-menu.sh` takes it out. If it cannot start from the menu, a
window says why. If no browser opens, run it in a terminal: it shows an address
to copy.
Your records are in the `data` folder beside the launchers, so the folder you
unpacked is the one to look after. **To update:** Save and exit, copy `data`
somewhere safe, then replace everything in the folder except `data`. The next
start backs up your records first and Home says so. Backups are also kept in
`data/backups` and in `~/.local/share/dashboard-plus`; *Restore from a backup*
in Settings brings one back.

**To uninstall without losing your records:** Save and exit, run
`./remove-from-menu.sh` if you added it to the menu, copy `data` somewhere safe
if you want your records, then delete the `Dashboard Plus` folder. Nothing else
was installed. The second backup copies in `~/.local/share/dashboard-plus` stay
until you delete that folder.

## About the project

Start with the documents in `docs/`:

- [`docs/VISION.md`](docs/VISION.md): what this is, who it is for, what it will never be
- [`docs/CORE.md`](docs/CORE.md): the one-page v1 promise
- [`docs/ROADMAP.md`](docs/ROADMAP.md): the milestones and what comes first
- [`docs/JOURNEYS.md`](docs/JOURNEYS.md): short stories of real use
- [`docs/DESIGN.md`](docs/DESIGN.md): how it is built
- [`docs/INFLUENCES.md`](docs/INFLUENCES.md): the ideas we build on, and their authors

## Licence

Dashboard Plus is free software: you can share it and change it under the
terms of the GNU Affero General Public License, version 3 or (at your choice)
any later version. See [`LICENSE`](LICENSE). Copyright (C) 2026 the Dashboard Plus contributors.

In plain words: use it at home freely. If you share a changed copy, or run a
changed copy for other people over a network, you must share your changes
under the same licence. It comes with no warranty (decision 0065).

## For contributors

The checks need only Python. The program and its tests need a few pinned
libraries, installed with their checksums verified. From the project folder:

```bash
python tools/check_all.py            # every check below, with one command
python tools/check_privacy.py        # nothing personal may be committed
python tools/check_indexes.py        # every folder has a current INDEX.md
python tools/check_sources.py        # every official link has a check date; add --online to open each (by hand)
python tools/make_project_map.py     # regenerate PROJECT_MAP.md
pip install --require-hashes -r requirements.lock
PYTHONPATH=src python tools/run_tests.py        # every test, on all your CPUs (add --serial for one process)
PYTHONPATH=src python -m dashboard --data <a folder outside this project>   # opens the dashboard in your browser
python tools/make_migration.py <module> --name <what_changed>   # after editing a module's tables.toml
```

On Linux (64-bit Intel or AMD), `python tools/build_linux.py` makes a portable
folder like the Windows one, packed as a tar.gz: unpack it and run
`./open-dashboard.sh` (decision 0233, offered as a preview download from 0290); `./add-to-menu.sh`
lists it in the applications menu (decision 0243). On other Linux
computers, run from the project folder as above. Macs have their own app, built
with `python tools/build_macos.py` on a Mac (unsigned for now, decision 0096).

**Making a release** (decisions 0291 and 0386): set the version in `src/dashboard/__init__.py` and
`pyproject.toml`, write `docs/releases/v<version>.md`, merge, then push the tag
`v<version>` on `main` (`v<version>-beta` marks it as a beta). GitHub builds the Windows, Mac and Linux downloads, checks each holds
every file, starts fresh and updates older records, and makes a **draft** release with them and their checksums. Publishing the draft is
User 1's step. Without a computer at hand, User 1 can instead publish a release on GitHub's website
with that new tag on `main`: GitHub then builds the same downloads, checks them and adds
them, with the notes and checksums, to that release (about half an hour).

GitHub runs the same checks on Windows, Linux and macOS for every change. A pull request that changes only
modules runs the tests that use those modules; everything runs again on `main` after the merge (decision 0212). Start at
[`INDEX.md`](INDEX.md) and follow the index in each folder. See
[`AGENTS.md`](AGENTS.md) for the working rules.
