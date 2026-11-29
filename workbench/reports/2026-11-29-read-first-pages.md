# Read-first record pages — 29 November 2026

Batch 25 item 146 checks decision 0148 after it reached `main`. I loaded fresh
invented Smith, Garcia and Taylor households into separate temporary data
folders and opened one pet, person and vehicle in Chromium at 1920, 1280 and
320px. Taylor's example has no pet, so I added an invented pet, two weights and
two treatment dates **only in its temporary test folder**. No shipped file or
example was changed. The 27 full-page captures are indexed below.

## Findings, worst first

### Important: phone actions delay the first facts

- **Where:** Smith and Garcia pet and vehicle pages at 320px; also Taylor's
  vehicle. The Summary card begins at y=783 for Smith and Garcia pets, and
  y=707 for all three vehicles. The latest weight and due dates sit farther
  down the card. On Smith and Garcia's 320×900 viewport, they are not
  available at a glance. Taylor's vehicle was checked at 320×720; its
  Summary starts near that viewport's bottom.
- **How to see it:** Open the 320px pet or vehicle capture. After the title
  and Edit, the linked Add actions, Arrange this page and the full Skip to
  list precede Summary. The example pet's latest weight and upcoming dates
  are below that stack.
- **Expected:** The newest weight or reading and what is due should be visible
  promptly on a read-first page, with Edit easy to find.
- **Actual:** Edit is easy to find (y=303), and no form blocks the facts, but
  the actions and navigation occupy most of the first phone screen.
- **Suggested change:** Put Summary immediately after the title and Edit on
  narrow screens. Keep a working skip link at the top for keyboard users;
  move the longer linked-action group below Summary or fold it under one
  clearly named control. Keep individual Add controls in their relevant cards.

### Important: at 1280px, a spare column sits beside Summary

- **Where:** Pet and vehicle pages in all three households at 1280px. Their
  Summary cards start near y=288–313. The chart card starts on the next row,
  near y=557–663, while the space to the right of Summary remains unused.
- **How to see it:** Compare a 1280px capture with its 1920px counterpart.
  At 1920px, Summary and chart start together at y=288; at 1280px, each
  two-column card cannot share a three-column row.
- **Expected:** The grid should use a laptop screen so the latest reading and
  its chart can be read together when there is room.
- **Actual:** The grid has three tracks at 1280px. Two cards that each span
  two tracks wrap instead of pairing, leaving one empty track by Summary.
- **Suggested change:** At this width, use two balanced columns with Summary
  and chart one column each, or let Summary span one of three tracks and chart
  the other two after checking narrow text and the chart table. Preserve the
  DOM reading order and the one-column phone layout.

## What held

- All 27 record URLs returned 200. Each default page is read-first; no visible
  edit form precedes the facts. The Edit link is near the title (y=185 at
  desktop widths, y=303 at 320px). `?mode=edit` remains the form route.
- Pets show the latest dated weight, change in the recorded unit, watched due
  date, linked coming-up dates and a recorded-weights chart. Vehicles show
  due/coming-up dates and a reading chart when the example has readings.
  People have no declared weight chart; their Summary shows the available
  person facts. Private dose content stays behind Show.
- At 1920px, pet and vehicle Summary and chart sit side by side. The card
  grid uses about 1,888px of the 1,920px viewport. At 1280px it uses about
  1,248px, and at 320px about 288px. None of the 27 pages had horizontal
  document overflow. The phone grid has one card per row.
- Taylor's temporary pet has its two invented weights and due treatments on
  the read page. Its absence from the committed Taylor example is not a
  product failure.

## Screenshot index

Each link names household, page and viewport width. These are full-page
captures; the starting y positions above are document coordinates, not the
full image height. Smith and Garcia used a 900px-high viewport at every
width. Taylor used heights of 1,080px at width 1920, 800px at 1280, and
720px at 320.

| Page and width | Smith | Garcia | Taylor |
|---|---|---|---|
| Pet 1920 | [capture](read_first_2026_11_29/smith/smith-pet-1920.png) | [capture](read_first_2026_11_29/garcia/garcia-pet-1920.png) | [capture](read_first_2026_11_29/taylor/taylor-pet-1920.png) |
| Pet 1280 | [capture](read_first_2026_11_29/smith/smith-pet-1280.png) | [capture](read_first_2026_11_29/garcia/garcia-pet-1280.png) | [capture](read_first_2026_11_29/taylor/taylor-pet-1280.png) |
| Pet 320 | [capture](read_first_2026_11_29/smith/smith-pet-320.png) | [capture](read_first_2026_11_29/garcia/garcia-pet-320.png) | [capture](read_first_2026_11_29/taylor/taylor-pet-320.png) |
| Person 1920 | [capture](read_first_2026_11_29/smith/smith-person-1920.png) | [capture](read_first_2026_11_29/garcia/garcia-person-1920.png) | [capture](read_first_2026_11_29/taylor/taylor-person-1920.png) |
| Person 1280 | [capture](read_first_2026_11_29/smith/smith-person-1280.png) | [capture](read_first_2026_11_29/garcia/garcia-person-1280.png) | [capture](read_first_2026_11_29/taylor/taylor-person-1280.png) |
| Person 320 | [capture](read_first_2026_11_29/smith/smith-person-320.png) | [capture](read_first_2026_11_29/garcia/garcia-person-320.png) | [capture](read_first_2026_11_29/taylor/taylor-person-320.png) |
| Vehicle 1920 | [capture](read_first_2026_11_29/smith/smith-vehicle-1920.png) | [capture](read_first_2026_11_29/garcia/garcia-vehicle-1920.png) | [capture](read_first_2026_11_29/taylor/taylor-vehicle-1920.png) |
| Vehicle 1280 | [capture](read_first_2026_11_29/smith/smith-vehicle-1280.png) | [capture](read_first_2026_11_29/garcia/garcia-vehicle-1280.png) | [capture](read_first_2026_11_29/taylor/taylor-vehicle-1280.png) |
| Vehicle 320 | [capture](read_first_2026_11_29/smith/smith-vehicle-320.png) | [capture](read_first_2026_11_29/garcia/garcia-vehicle-320.png) | [capture](read_first_2026_11_29/taylor/taylor-vehicle-320.png) |

## Limits

This is a visual Chromium pass on invented households. It did not run a real
screen reader or test a personally rearranged card grid. A person record
without a watched due date should not invent one. The findings concern card
placement and scan time; they do not claim a missing weight, date or chart.
