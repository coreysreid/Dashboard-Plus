# Arrange Home re-walk — 29 November 2026

Batch 26 item 148, checked against shipped decision 0153 in three fresh
invented households. Smith (339 records), Garcia (129) and Taylor (67) were
loaded into separate throwaway data folders. Chromium used 1920×900,
1280×900 and 320×900 viewports. Each household moved a card, widened one,
hid one, reloaded and chose **Put back as it was**. The nine arranged-state
captures are linked below. No shipped code or example data was edited.

## Finding, worst first

### Important: the hidden Needs attention reminder is far below the phone screen

- **Where:** Smith Home at 320px, after hiding Needs attention. The reminder
  begins at document y=7,170px on a 7,723px page, after the other visible
  cards. [Phone capture](arrange_home_2026_11_29/smith/smith-320.png).
- **How to see it:** In the invented Smith household, choose **Arrange Home**,
  hide **Needs attention**, then **Done**. Scroll to the very end.
- **Expected:** If the household hides this card, the retained route back to
  the full attention list should be findable near the Home controls.
- **Actual:** The line reads **“Needs attention is hidden on Home. See what
  needs attention · Arrange Home to show it again.”** It exists and both
  links work, but it follows roughly two dozen long cards. The header's
  **Needs attention** link still opens `/attention` near the top.
- **Suggested change:** Put that single reminder immediately after the Home
  heading and Arrange Home control, outside the arrangeable grid, when the
  card is hidden. Keep the existing header link. This changes placement,
  not the household's choice to hide the card.

## What held

| Household | Move, widen, hide, reload, reset | Cards before changes | Come-and-go check |
|---|---|---:|---|
| Smith | Pets moved earlier; width 3 and hidden Needs attention survived reload; reset restored the exact original order. | 25 | A live empty-attention cycle was impractical with this fixture; the shipped 0153 regression test covers it. |
| Garcia | Vehicles moved earlier and width 3; Vegetable garden hid; reload held all; reset restored all keys and width 1. | 23 | Vehicles was switched off in throwaway data. Medical moved while it was absent. On return, Vehicles regained saved index 20, its same neighbours and width 3. |
| Taylor | Vehicles moved earlier and width 3; Wine hid; reload held all; reset restored the 21-key baseline. | 21 | No separate absent-card cycle; Garcia covers the live module-off case. |

- All nine Home pages fitted their viewport without horizontal document
  overflow. The grid used about 1,888px, 1,248px and 288px at the three
  widths. Smith's grid had 5, 3 and 1 columns respectively; each phone card
  followed the saved order vertically.
- Card sections had accessible names. In Taylor, the Chromium accessibility
  tree's card headings and the DOM matched the top-to-bottom visual order at
  320px. Pressing Enter on **Move Vehicles earlier** saved once and returned
  focus to the named Vehicles section. The arrange banner accurately said
  each press saves straight away and records do not change.
- Smith's hidden Needs attention line appeared in normal Home, and the
  arrange view listed the hidden card with Show. Garcia's hidden Vegetable
  garden also appeared in the hidden list. The header route to Needs
  attention remained available.

## Arranged-state screenshots

Smith and Taylor show normal Home after **Done**. Garcia shows **Arrange
Home** with its controls visible. The saved card order and widths are present
in each capture; the before/reset comparisons were measured in the live run.

| Width | Smith | Garcia | Taylor |
|---|---|---|---|
| 1920px | [Home](arrange_home_2026_11_29/smith/smith-1920.png) | [Home](arrange_home_2026_11_29/garcia/garcia-arranged-1920.png) | [Home](arrange_home_2026_11_29/taylor/taylor-home-arranged-1920.png) |
| 1280px | [Home](arrange_home_2026_11_29/smith/smith-1280.png) | [Home](arrange_home_2026_11_29/garcia/garcia-arranged-1280.png) | [Home](arrange_home_2026_11_29/taylor/taylor-home-arranged-1280.png) |
| 320px | [Home](arrange_home_2026_11_29/smith/smith-320.png) | [Home](arrange_home_2026_11_29/garcia/garcia-arranged-320.png) | [Home](arrange_home_2026_11_29/taylor/taylor-home-arranged-320.png) |

## Limits

This is a Chromium, keyboard and accessibility-tree pass, not a live NVDA,
VoiceOver or TalkBack run. The module-off cycle used only a throwaway copy;
no source example was changed. Needs attention was not made empty in a live
Smith session; the code regression test for that transition was read, not
repeated as a household journey. No external household fact is asserted.
