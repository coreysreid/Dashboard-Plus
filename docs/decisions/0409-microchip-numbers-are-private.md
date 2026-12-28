# 0409. A pet's microchip number is private

- **Status:** Accepted
- **Date:** 2026-12-28
- **Decided by:** User 1 ("Only with an owner's yes, label it as sensitive", 28 December 2026)
- **Changes:** 0141 and 0146, which kept it as an ordinary detail
- **Builds on:** 0351 (what is sensitive), 0360 (detailed sheets), 0368 (the second approval), 0407 (labels)

## In plain words
Any connection that could read Pets was sent microchip numbers. Now a number is private like a registration, and a
connection gets it only after an owner says yes with their password.

## Decision
- `pets__pets.microchip` is sensitive, with the reason "a serial, registration or account number".
- **On your own pages** it waits behind Show. The printed Pet details sheet leaves it out unless the detailed version is
  chosen. The spreadsheet export leaves it out, as it does every private detail.
- **A connection** is not sent it until an owner says yes. It can never suggest one.
- **Your other computers** still get it, as before (0089): a number is needed when a pet is lost, whichever computer is to
  hand.
- Numbers already typed are kept. There is no migration.

## What this costs us (the downsides)
- One more press to read it when a pet is missing.
- What a connection read before this cannot be taken back.

## How hard it is to undo
Easy: one line in the module and one in its sheet.
