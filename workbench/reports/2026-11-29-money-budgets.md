# Money plans re-walk — 29 November 2026

Batch 26 item 149 checks shipped decision 0154 in two separate invented
households. I used May 2026 as a completed month so a later day cannot change
the displayed days-left sentence. AU and UK were loaded into throwaway data
folders. Chromium checks used a 320px phone viewport, and the plan was printed
to A4 and Letter before and after **Show amounts**. The evidence files are
linked below; no real bank statement or household data was used.

## Findings, worst first

### Important: phone plan rows lose their column names

- **Where:** AU and UK Money plan at 320px after Show. See the [AU phone
  capture](money_budgets_2026_11_29/au/au-plan-320-shown.png) and [UK phone
  capture](money_budgets_2026_11_29/uk/uk-320-shown.png).
- **How to see it:** Open a month with two plans at 320px. Under **Each plan**,
  read the stacked rows without using the desktop heading order.
- **Expected:** Each value should retain **Planned**, **Money out recorded**
  or **Left in this plan**, as the desktop table and decision 0154 do.
- **Actual:** The desktop headings disappear in the phone layout. Cells begin
  with a bare colon, such as **“: Planned 400.00 AUD”** and **“: 2 entries,
  210.00 AUD”**; the money-back note starts with a colon too. The caption
  wraps into roughly 20 short, sometimes one-word lines. The numbers are
  correct, but a person cannot reliably tell which number is which from the
  row labels.
- **Suggested change:** Add the matching `data-label` to every plan table
  value cell (and handle the full-width money-back note separately), or use
  explicit visible labels in the phone row template. Give the caption the
  full phone width above the stacked rows. `ledger_plan.html:39–45` has the
  cells; `base.html:98` builds the mobile prefix from `data-label`.

### Minor: print includes screen controls and splits off a short second page

- **Where:** Both invented two-plan months on A4 and Letter. The print files
  below have two pages. In the AU shown A4 copy, the plan chart and full
  four-column table fit on page 1; **Outside these plans** and the footer
  occupy only the top of page 2. The navigation and **Hide amounts** control
  are printed on page 1; before Show, **Show amounts** is printed too.
- **Expected:** A paper copy should put the comparison and its coverage words
  together when they fit, without controls that cannot work on paper.
- **Suggested change:** Hide navigation and Show/Hide controls in print, and
  keep the short Outside these plans/coverage block with the table when it
  fits. Preserve the current four-column legibility and privacy behavior.

## Arithmetic and words that held

| Month and plan | Planned | Money out recorded | Money in, separate | Transfer, excluded | Result shown |
|---|---:|---:|---:|---:|---|
| AU Groceries, May 2026 | 400.00 AUD | 120.00 + 90.00 = 210.00 AUD | 20.00 AUD | 50.00 AUD | 190.00 AUD left in this plan |
| AU Vehicle registration | 100.00 AUD | 130.00 AUD | 0 | — | 30.00 AUD more recorded than planned |
| UK Groceries, May 2026 | 250.00 GBP | 80.00 + 35.00 = 115.00 GBP | 12.00 GBP | 40.00 GBP | 135.00 GBP left in this plan |
| UK Vehicle tax | 60.00 GBP | 75.00 GBP | 0 | — | 15.00 GBP more recorded than planned |

The page said **“Money back is shown separately for now; it has not reduced
Money out.”** Each transfer appeared under **Outside these plans** as a move
left out, not spending. UK used **Vehicle tax** and AU **Vehicle registration**.
No **failed**, **overspent** or affordability claim appeared. The page said
the comparison uses only Money recorded and that missing entries can make a
month look lower. Both households showed **May has ended.** for this past
month.

Amounts were **Private** before Show; the names and entry counts remained
visible. A session-checked Show revealed the chart and amounts on that
response. Reload closed them again. The closed A4/Letter PDFs contained no
plan amounts; the shown PDFs contained the same values as the screen. All
four columns, including **Left in this plan**, were present in both paper
sizes without clipping in these two-plan examples. Each copy had two pages.

The yearly-cost helper gave the invented AU 1,200.00 AUD over 12 months as
100.00 AUD a month, and the invented UK 720.00 GBP over 12 as 60.00 GBP a
month. Both offered a carried monthly plan from December 2026 through
November 2027 and explained that the plan does not move or reserve money.
The AU spread plan was saved in the throwaway data and kept `carry = yes`;
no real payment or account transfer was created.

## Evidence

| View | AU | UK |
|---|---|---|
| Phone before Show | [PNG](money_budgets_2026_11_29/au/au-plan-320-closed.png) | [PNG](money_budgets_2026_11_29/uk/uk-320-closed.png) |
| Phone after Show | [PNG](money_budgets_2026_11_29/au/au-plan-320-shown.png) | [PNG](money_budgets_2026_11_29/uk/uk-320-shown.png) |
| Yearly-cost helper | [PNG](money_budgets_2026_11_29/au/au-irregular-320.png) | [PNG](money_budgets_2026_11_29/uk/uk-irregular-320.png) |
| A4 before/after Show | [closed](money_budgets_2026_11_29/au/au-plan-a4-closed.pdf) · [shown](money_budgets_2026_11_29/au/au-plan-a4-shown.pdf) | [closed](money_budgets_2026_11_29/uk/uk-closed-a4.pdf) · [shown](money_budgets_2026_11_29/uk/uk-shown-a4.pdf) |
| Letter before/after Show | [closed](money_budgets_2026_11_29/au/au-plan-letter-closed.pdf) · [shown](money_budgets_2026_11_29/au/au-plan-letter-shown.pdf) | [closed](money_budgets_2026_11_29/uk/uk-closed-letter.pdf) · [shown](money_budgets_2026_11_29/uk/uk-shown-letter.pdf) |

## Limits

This checked two invented months with two plans each; it did not test a
long multi-page plan table, a real screen reader or a physical printer. The
AU shown A4 copy was visually inspected; all four A4/Letter variants per
household were checked for page count and extracted text. The phone finding
is visual and repeats in both regions. The printed PDFs were made from the
current local app after the user-visible Show state, not from exported data.
