# My Views private title: applyable patch

Checked **3 December 2026** against main `ba43786`, decision 0155 and the private-title finding in `../HANDOFF.md`. This is a source patch proposal inside Lane B's workbench. The running app is unchanged until Lane A applies it.

`0002-private-view-titles.patch` treats a saved view as private when any panel uses a private table, its table is unavailable, or its definition is from a newer version. It renders **Private view** on Home, the My Views list, the closed and Show pages, panel editing pages, browser titles, print text, breadcrumbs and action labels. The closed list and Home cards sort by the neutral displayed name, then ID, so the hidden name does not control their order. A public view still shows its own name.

On a private view's Change page, the stored name is not put into the HTML form. A blank Name field keeps the existing name; typing a new name replaces it. This choice is deliberately conservative: Show reveals private panel content, not the stored view title. It avoids exposing the title through a direct GET of Change or a printed Change page. The saved name and its audit history remain in local storage; this patch is a display guard, not private erasure.

## Apply and check

From a clean Lane A branch at `ba43786` or a compatible later main:

```bash
git apply --check workbench/integration_ready/security/patches/0002-private-view-titles.patch
git apply workbench/integration_ready/security/patches/0002-private-view-titles.patch
PYTHONPATH=src:tests python -m unittest test_my_views_0155 -q
python tools/check_all.py
```

The patch applied cleanly to main and **33 My Views tests passed** in a disposable worktree, including new private-title and public-title checks. The new test checks Home, list, closed view, Change and Add pages, the Show response and print wording; it also checks a switched-off source, a newer view and blank-name save.

**Lane A gate:** exercise two private views with invented names in a real browser at 320px, print the closed, shown and Change pages, inspect page titles/accessibility labels and ensure the name never appears before or after Show. Verify a deliberate rename and Undo, disabled/re-enabled modules, and a stale source. A newly created view with **no panels yet** still shows its typed title on Home if pinned: the program cannot infer a private source before one is added. Decide whether all empty pinned views should use a neutral title or whether first-use wording should warn against a sensitive title until the private panel is added. A future private view-name erasure feature needs a separate audit/backup decision.
