# 0266. Days of a supply as a meter on Home

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0109 (charts), 0153 (Arrange Home), 0230 (days of cover beside the aim)

## In plain words
Home's Days of water card was a sentence: "About 2.3 days of drinking water", with "Aim: 3 days." under it. Now
the card also draws one bar for the days there are, a dashed line where the aim is, and both numbers written beside
them, so a household sees at a glance how far it is from its aim. The sentence stays as it was. Nothing is drawn
when the days cannot be worked out, such as before the number of people is entered.

## What we chose
`charts.meter` draws one horizontal bar from zero, the aim as a dashed line with "Aim 3 days" above it, the value
written after the bar and a scale from 0 to a round number at or above both. It uses the same server-drawn SVG,
title and description as the other charts, and the same colours, with forced-colours and print rules. Home's
`days_meter` builds it from the supply figure Home already has, so the page asks the database nothing more.

## Why
User 1 said the first version "felt like an excel sheet" and asked for more graphing. Days of cover is the figure
Home leads with, and a bar against a line reads faster than two numbers on separate lines. The bar is never
coloured red or green and no word judges the figure, as decision 0230 keeps for the same figure elsewhere.

## What else we considered
- **A round gauge.** Harder to read exactly, and harder for a screen reader and in print; one straight bar is the
  plainest picture of "this much of that".
- **Colouring the bar by how close it is to the aim.** Colour alone would carry meaning, and it would judge the
  household; the dashed line shows the same without a verdict.
- **A meter on every card with a target**, such as Stock minimums. Days of cover is the one figure with one aim per
  card; minimums are per item and already listed.

## Downsides
- The card is about 66 pixels taller.
- When the days are far over the aim, the aim line sits near the start of the bar and the scale grows with the
  days; the written numbers stay exact.

## How hard to undo
Easy. Remove the figure from home.html; nothing is stored.

## Revisit if
- Households ask for the meter on other figures with an aim, or say the card has grown too tall on a phone.
