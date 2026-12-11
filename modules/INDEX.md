# modules/  (summary: optional features; each folder is one module, made of files only)
Each module has module.toml, tables.toml, labels.toml, optional sheets.toml, and numbered migrations. See docs/DESIGN.md section 6 for the module contract.

| Entry | What it is | Open it when |
|---|---|---|
| bills_insurance/ | Bills and insurance: dated bills and policies beside Utilities, provider from People, optional vehicle or place, private amount and cover; one reminder per vehicle policy by the household's choice; a dates sheet | changing bills or policies |
| documents/ | Where important papers are kept, whose they are and the review or renewal dates you choose; a review dates sheet | changing document records |
| g*/ | garden/: vegetable garden beds at your places, crops, plantings, harvests and jobs with a due date, a Garden plan sheet; grab_list/: what your household would take if it had to leave in a hurry, where it is and who carries it, a complete Grab list sheet, private place and notes kept private | changing garden records or the grab list |
| home_care/ | Jobs around the home, where each is, who usually does it, last done and do again by; work done; a Home care sheet | changing home care jobs |
| home_inventory/ | Home inventory: belongings placed at your Household stock places; a complete Home inventory sheet grouped by full place with a count; serial, price and where receipts are kept stay private | changing belongings |
| home_layout/ | Ways out, shut-offs, smoke alarms and safety equipment, meters, each at one of your places; an Our home sheet | changing home layout records |
| lent_out/ | Things lent out: what, to whom (one of your People), lent on, due back and returned on; a Things still lent out sheet | changing loans |
| medical/ | First aid kits and where they are, kit checks, first aid training renewals; a first aid sheet | changing first aid records |
| medicine_*/ | medicine_doses/: Medicine doses: each dose given to a person, chosen from their own medication details, who gave it and an optional private amount; counts and times until Show, never on Home, a sheet, a helper or the export; medicine_plan/: Medicine plan (decision 0184), optional planned times of day the household copied from the pack, shown on the Dose calendar beside doses as Not recorded yet, never missed, private until Show | changing dose records or plans |
| money/ | Money, stage 1 (decision 0147): your own accounts with starting balances, money in and out with starter categories in your country's words and free tags, moves between accounts that are never spending, a month summary; off until chosen, amounts after Show, every list kept on this computer | changing accounts, transactions, moves or categories |
| people/ | Who lives here, who to call, important details, emergency sheets | changing people, contacts or the emergency sheet |
| pet_feeding/ | Pet feeding log: each bowl, refill or treat as food put out (not eaten), honest daily totals by the household's day in matching units, fast Add food, a 14-day sheet | changing feeding records |
| pets/ | Pets, their vet, treatments and medicine with due dates, weigh-ins, vet visits; a pet details sheet | changing pets |
| readiness/ | "Have you thought about…?": 49 questions in seven groups with official sources, the household's answers, and what may already be recorded | changing readiness questions or answers |
| routines/ | Routines: your own repeating tasks with a repeat you choose (days to years), one next date at a time, and each time done or skipped; shown on Things to do | changing routines |
| site_capabilities/ | Site plans, stage (a): things to keep working (a name is enough), situations, supporting supplies, dependencies, chosen use rates, ways to get more and follow-ups, each with an optional link to Stock or People; no calculation, no safe or ready answer; an Our site plan sheet | changing site plan records |
| stock/ | Pantry, water, first aid, tools and hardware, with places (and which rooms connect), minimums and use-by dates | changing stock, running low or days of water |
| utilities/ | Utilities and accounts: each service, its provider, fault contact (from People) and meter (from Home layout, if it is on), a private account reference; a Utility contacts sheet | changing utility records |
| vehicle*/ | Vehicles: each vehicle, who to call if it breaks down, registration, insurance and service dates, a Vehicles sheet; and its running log of dated odometer readings and dealer or independent service estimates, amounts private | changing vehicle records, readings or estimates |
| [cw]*/ | collections/: what you collect and each item with condition, place and whether you still have it, money and notes private, a Collection list sheet; wine/: wines, bottle counts you type, a free-text place, tasting notes, a Wine collection sheet | changing collection or wine records |
