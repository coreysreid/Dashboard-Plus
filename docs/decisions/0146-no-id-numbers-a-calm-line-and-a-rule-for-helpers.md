# 0146. No field asks for an ID number, one calm line on adding information, and the same rule for helpers

- **Status:** Accepted
- **Changed by:** [0409](0409-microchip-numbers-are-private.md): a pet's microchip number is now private
- **Date:** 2026-11-28
- **Decided by:** Claude (technical decision delegated by User 1, following User 1's answer below)
- **Builds on:** 0141 (no fraud-grade details), 0138 (the helper guide), 0062 and 0090 (Documents)

## In plain words
Dashboard Plus never asks for a passport, licence, Medicare or other ID number, and it does not try to spot one
being typed. Instead, every add form and every notes box shows one calm line: "Do not keep passwords, ID numbers
or copies of ID, or full card or bank numbers here. Write where they are kept instead." An AI assistant is told
the same rule, in the words it reads when it starts, and Review shows the line beside a helper's notes.

User 1 was asked whether to warn when a passport or licence number seems typed. Their answer, verbatim: "If we dont
prompt a field to store the information then this issue shouldnt really come up, Id like there to be a disclaimer
shown when adding new information and maybe a prompt structure that is given to the helper where they are told not
to store ID information on the application. like idk where there might be a notes section that may have something
like that added."

## What we chose

**1. The audit: no field asks for an ID number.** Every `modules/*/tables.toml` and `labels.toml` was read again,
every column with its label and help. Decision 0141 had already retired the three columns that existed only to hold
such a number; nothing new needed retiring or relabelling.

| Module | Columns looked at | What they ask | Decision |
|---|---|---|---|
| Documents | documents: `name`, `kind`, `holder`, `place`, `renew_by`, `copies`, `notes`; copy_places: `name` | the paper's name and kind (Passport; Birth certificate, licence or other identity paper), whose it is, where it is kept, the review or expiry date, where copies are kept | **Already safe** (0062, 0090): no number, scan or copy field. `name` help already says "keep the document number with the paper"; `notes` help says "Keep scans, numbers and passwords in a place you trust". No change |
| Bills and insurance | commitments: `name`, `kind`, `category`, `provider`, `amount`, `covers`, `vehicle`, `reference_last4`, `notes`; retired `reference` | a bill or policy and when to check it | **No change.** `reference` (the full policy number) was retired by 0141 and stays reachable on /tidy; `reference_last4` keeps the last 4 digits only |
| Utilities | services: `name`, `fault_contact`, `account_last4`, `notes`; retired `account_number` | a service and its fault line | **No change.** `account_number` was retired by 0141 and stays reachable on /tidy |
| Vehicles | vehicles: `name`, `registration`, `registration_due`, `roadside_contact`, `notes`; insurance: `name`, `renew_by`, `notes`; services: `name`, `last_done`, `next_due`, `notes` | the car, its plate, renewals, who to call | **No change.** A plate is not ID (it is printed on the car and opens nothing; private, never travels, 0141). Insurance `name` and `notes` help already say keep the policy number with your papers |
| Vehicle running | readings: `read_at`, `distance`, `notes`; estimates: `scope`, `notes` | odometer readings, quotes | **No change.** Notes help already says leave registration numbers, payment details and passwords out |
| People | people: `name`, `phone`, `other_phone`, `email`, `address`, `birthday`, `notes`; roles: `notes`; important_info: `kind`, `detail` | contacts, who to call, allergies | **No change.** `detail` for access is guarded (0141). No ID, Medicare or health card field |
| Medical | kits: `name`, `notes`; kit_checks: `notes`; training: `provider`, `notes` | first aid kits and training | **No change.** Training `notes` help says "where the certificate is kept", the safe form |
| Medicine doses | doses: `given_at`, `amount` | a private dose log | **No change** |
| Pets | pets: `name`, `breed`, `microchip`, `notes`; treatments, given, weigh_ins, vet_visits: names, `dose`, `weight`, `reason`, `notes` | animals and their care | **No change.** `microchip` is kept as 0141 decided (a registry asks the owner to prove who they are) |
| Home layout | exits, shutoffs, equipment, meters: `name`, `floor`, `route`, `how_to_find`, `notes`, `access_hint`; retired `access_details` | ways out and where things are | **No change.** `access_details` (codes) retired by 0141; `access_hint` is guarded |
| Home care, Routines, Garden, Lent out, Stock, Wine, Pet feeding, Readiness | every `name`, `notes`, `variety`, `bowl`, `food`, `unit`, `currency`, `place`, `producer`, `region`, `grape`, `note`, `own_words`, `record`, `step`, `scenario`, `prompt` | household things | **No change.** None invites an ID, policy, membership or account number. Stock refunds' notes already say leave card and receipt numbers out |

A new test reads every label and help and refuses a label that asks for a passport, licence, Medicare, tax file,
social security, national ID, identity, policy, membership, customer, account or card number, and any help
sentence that mentions one without saying to leave it out. Decision 0141's load-time checker still refuses such a
column name or label in any module.

**2. One calm line on adding new information.** `web/templates/_no_secrets.html` holds the only copy of the words,
as a macro. It shows once per form, never on every field:
- at the top of every add form (`/t/<list>/new`);
- on an edit form, beside its first notes box: `display.free_text` says which (long text, or a column named
  `notes` or `note`), and that box's `aria-describedby` reads the line with it; a form with no notes box has none;
- beside the notes box of Mark done and other action forms, of Review's Make a new item, of a readiness question's
  Note, and of a drill step's own words;
- on Review, beside a helper's suggestion that carries notes or other free text, never on one that does not.
It is not on Home, lists, sheets, timelines or calendars.

**3. Helpers are told the rule.** `connector/tools.py` holds `NEVER_STORE`: "Never store or suggest passwords, PINs,
ID numbers or copies of ID documents, full card or bank account numbers, or alarm, door or safe codes, including in
notes. Write only where a document or code is kept, and at most its last 4 digits (like ••••1234)." Word for word,
it is in the MCP server's `instructions` (what an assistant's app reads at `initialize`), the descriptions of the
`dashboard_how_to_help` and `dashboard_suggest_new_records` tools, the published OpenAPI description (`info` and
the proposals route), and the guide's "How it works" (so the starting message on Settings, Helpers and
`GET /api/v1/guide` carry it, for look-only helpers too). Tests check each place.

No pattern-matching for ID numbers was added, as User 1 asked. The refusals of decisions 0141 and 0143 (card
numbers, codes after their word, bank accounts, tax and health card numbers after their word) are unchanged.

## Why we chose it
- User 1's answer: do not ask for it, say so calmly when adding, and tell the helper.
- One string in one place, so the words cannot drift between forms; one constant for helpers, held together by tests.
- Once per form keeps forms calm; beside the notes box is where a person would be tempted to type a number.

## What else we considered
- A warning when something looks like a passport or licence number: refused by User 1, and such numbers have no
  shared shape, so it would refuse ordinary serial numbers and miss real ones.
- The line under every text field: clutter, and a household would stop reading it.
- Putting the helper rule only in the human guide page: an assistant's app reads the MCP instructions and the
  OpenAPI description, so the rule goes there too.

## What this costs us (the downsides)
- The line is words only. Nothing stops a person typing an ID number into notes, and a helper may ignore its rule
  (Review is where a person checks; the 0141 and 0143 refusals still catch card numbers and codes after their word).
- One more line on every add form and on record pages that have a notes box.
- The OpenAPI file is edited by hand; a test holds it to the constant, so a change to the words needs both edited.
- Forms outside the record forms (Set up my home, the way-out sketch facts, import, helper names) have no notes box
  and show no line.

## How hard it is to undo
Easy. Remove the macro calls and the `NEVER_STORE` uses; nothing in the data changes.

## We should revisit this if
- Households report the line as noise, or ID numbers turn up in notes anyway (then a gentler prompt at save time).
- A new module adds a field that the audit test or the load checker flags.
