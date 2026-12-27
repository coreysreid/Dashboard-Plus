# 0403. Comms: who to reach if phones are down, radios, channels, call signs and a radio log

- **Status:** Accepted
- **Date:** 2026-12-27
- **Decided by:** User 1 asked for a Ham radio module and widened it to Comms; the details by Claude (technical decision delegated by User 1)

## In plain words
A new optional module for two questions: "If phones are down, who do we reach, how, and on what channel?" and, for
a radio hobbyist, "what gear, call signs, channels and contacts do I have?" A household with two UHF CB handhelds
finds it as easy as a ham does. Whether it ships in 2.0 or 2.1 is User 1's choice and is not made here.

## What we chose
- **Decision (User 1):** Comms rather than a ham-only module. Ham radio is a main part of it, not the whole.
- A declarative module, `modules/comms/`, requiring People (phone numbers print through links) with Household stock
  optional (places only), and no outbound hosts. No core change beyond one help-page mapping and an icon.
- Six lists: **Who to reach and how** (one row is one way to reach someone, with the order to try), **Radios and
  devices**, **Tests done**, **Channels and frequencies**, **Call signs and licences**, **Radio log**.
- **Mark tested** works like Home care's Mark done, with Undo. It cannot set "How it is" from the result, because an
  action only sets fixed values, so the person changes it; the form says so.
- "Not in use any more" is a tick of its own, not a third choice of "How it is". Reminder filters only test equality and
  a blank choice matches nothing, so a choice would have silenced every device whose state was left blank. A blank
  tick counts as "no". A device ticked is not reminded about and not printed.
- Reminders: a test due 14 days before; a radio licence renewal 90 days before.
- Two gap questions, only about rows that exist: a radio row with no channel, and a phone-call row whose person has no
  phone number.
- **Frequencies are free text** ("a number with MHz, or a channel number"), never parsed, and **none are prefilled**,
  nor any emergency number, licence rule or claim that anyone may transmit. The household checks its country's rules.
- **The Comms plan sheet** prints who to reach in try order (with the channel, its frequency and tone, when to listen,
  and both of the person's phones), then channels, then devices in use with place and power. **Call signs are left off
  altogether** (a printed page gets left around, and in some countries a public register turns a call sign into a
  name and address), as are the log and every notes box.
- **The radio log holds other people's details**, so it starts only on this computer (`travels = "never"`) and no
  connection may add to it (`suggestions = false`), as Site plans' lists do; its notes are private and never travel.
  As with other lists kept here, the ordinary export includes it without the private notes, and a connection the
  household grants Comms to may read it without them.
- **Log times are the household's own local time**, the same as every date and time in the program. The label says so
  and says that hobbyists often log in UTC.
- **No licence, registration or ID number, encryption key, login or PIN** is asked for (decision 0141). Help says
  not to write them, and the core refuses a card number or "PIN 4821" in any box.
- Column names that differ from the plan: `listen_times` (not the reserved word "when"), `repeater_offset` (OFFSET is
  a word the database reserves), `details_from` ("source" is a system column), `mounting` (handheld, vehicle or home).

## How it sits beside other modules
- **Site plans** keeps abstract things that must keep working ("Keeping in touch"); Comms is the contacts, gear and
  channels that would do it. Nothing is linked or worked out between them.
- **Readiness** asks questions; Comms keeps records. No question was added.
- **Home inventory** can still list a radio as a belonging, with its serial number; Comms keeps what matters to use it.
- **Bills and insurance** is where a satellite messenger's subscription and cost belong.

## Why we chose it
- The "phones are down" answer has to fit on one printed page and be quick to fill in, so most fields sit under
  More details.
- Free text and nothing prefilled means the program can never be wrong about a frequency or a law.

## What else we considered
- A ham-only module: no use to most households.
- Columns added to Site plans or People: mixes abstract plans or contacts with radio gear.
- Putting call signs on the sheet under their own title: little use in an emergency for the privacy cost.
- A gap for a radio with no place: a link into an optional module (Stock) cannot be a gap question (decision 0115).

## What this costs us (the downsides)
- A frequency cannot be checked, sorted as a number or exported to a radio.
- "How it is" can disagree with the latest test until the person changes it.
- A log copied from a UTC log book has to be converted by hand.
- Who to reach is not shared between computers until the household says so, like every list.
- No month calendar is declared for test or renewal dates, and no chart counts log entries by month: a whole-list
  count was tried and left out, because Analysis then offered "Radio log entries" as the first measure for every
  household, and one existing Analysis check failed with it (a mostly empty measure compared "since a change").

## Left for later
ADIF import and export, repeater directories, band plans, radio programming files.

## How hard it is to undo
Easy. Switch the module off, or remove `modules/comms/`; its tables stay in the data file untouched.

## We should revisit this if
- Households without radios find the module's words off-putting.
- Hobbyists need UTC times or ADIF.
