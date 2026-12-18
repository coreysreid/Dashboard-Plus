# 0288. A pet's vet visits marked on its charts

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0047 (Pets), 0145 (pet health kept apart), 0214 (notes on charts), 0286 (vet visits as bars)

## In plain words
A pet's weight chart already shows the household's own notes as numbered lines. Now each vet visit is marked on the
same chart too, as a numbered dotted line on its day, and listed under the chart as **Also on these dates**: "Vet
visit", the date and an Open link to the visit. Seeing a visit beside a change in weight is easier than looking it up
on the timeline. The chart never says why the pet went, which vet, or what it cost, and never says the visit caused
anything.

## What we chose
A new table declaration, `chart_event = { per, when, words }`. `per` is a required link to the charted record, `when`
a required date that is not private, and `words` the module's own short label (30 characters at most); a private table
cannot declare one. The chart code reads confirmed, undeleted rows for the record in the chart's dates and marks each
like a note, numbered after the notes, with a dotted line (notes keep the dashed one) and its own list with one
sentence in the chart's words. Only the label and the date are shown. Pets declares it on vet visits and goes to
version 1.2.0. Vet visits stay a health table (decision 0145), so Analysis still does not read them.

## Why
User 1 wants to be able to see the data, and graphing comes first in the plan. The weight chart is where a household
looks when something changed; a visit already written down should not have to be written again as a note to show
there.

## What else we considered
- **Copying each visit into a chart note.** Two records of one visit drift apart, and a note can be edited to say
  anything.
- **Showing the reason for the visit.** It is health detail a chart printed for a sitter does not need, and it reads
  like an explanation of the weight.
- **Shading the days around a visit.** A band suggests an effect over a time; a visit happens on one day.

## Downsides
- A chart with many notes and visits gets busy; each still has its own number and line in the list.
- A visit not written down is not marked, and no mark only means none was recorded.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Another module wants entries on its charts, such as a vehicle's services on its meter chart.
- Households ask to hide the marks on one chart.
