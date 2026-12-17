# 0231. Usefulness report: counts only, saved when asked

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (learning whether it works, privately), 0223 (Was this page useful?), 0224 (Could they
  be related?), 0229 (Did your records help?), the non-goal of automatic reporting

## In plain words
Settings has a **Usefulness report** page. It shows every line the report holds: how many months were marked useful
or not, how many Did your records help? answers were yes or not this time, the Could they be related? answers by kind,
how many measures and shifts were set aside, how many questions wait now and the share answered. **Save the
usefulness report** saves those same lines as a small text file. Nothing is sent anywhere.

## What we chose
1. **Counts only.** No names, notes, measure names, record ids, dates of entries or months. The file's only date is
   in its name, the day it was saved.
2. **The page shows the whole file first**, so the household sees exactly what it would share.
3. **Plain text, not JSON.** Anyone can read it before deciding to share it.
4. **The share answered** is answered Could they be related? pairs over those plus the shifts waiting now, worked
   out when the page opens.

## Why
DESIGN 10.4 says usefulness answers, the share of questions answered and the count of "that doesn't make sense" are
kept locally and that a household may choose to send a file of counts to the maintainers. Those answers are now kept
(0223, 0224, 0229), so the report can exist without any new data being collected.

## What else we considered
- **Sending it for them.** A non-goal: there is no automatic reporting of any kind.
- **Including it in Export my records.** The export is for the household's own records; this file is for sharing.
- **Counting every time a question was shown.** It would mean keeping a log of page views, which nothing else needs.

## Downsides
- The share answered compares answers ever given with questions waiting today, so it is a rough guide.

## How hard to undo
Easy. One page, one template and a link in Settings; nothing is stored.

## Revisit if
- Households want to see the report over time, or a new kind of question is added (add its line).
