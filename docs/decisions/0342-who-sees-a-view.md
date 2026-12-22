# 0342. Who sees a view: Household or Only me

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Each view carries a mark saying who it is for: **Household** (the starting choice) or **Only me**. **Only me is only a
mark today.** Dashboard Plus has no sign-in and no accounts yet, so every view behaves the same for everyone who uses
this computer. The mark is kept so a view made now is already marked when accounts arrive. Nothing here is a lock, and
nothing here is a promise of privacy.

## What User 1 asked
Step 3 of 0340 to 0342 (22 December 2026): each custom view says who sees it. Accounts and per-person ownership are
decided elsewhere (0309 and the design still being settled), so this step invents none of that.

## What we chose
1. **One column.** Core migration 0026 adds `who` (`household` or `only_me`, checked, default `household`) to
   `core__views`. Every existing view is Household. Make a new view and Change this view each offer the two choices as plain
   radio buttons (no script) with the sentence above; the view page and the My views list show the mark. A value that is
   neither is refused in words.
2. **Plain about what it does.** The form, the list and the help all say that Only me is a mark for now. This record says
   the same: **"Only me" only becomes real when accounts arrive.** Until then it hides nothing from anyone using this
   computer, and a private view's name and private lists keep their own protection (0123, 0155), not this mark.
3. **No sign-in invented.** No person, account, owner or session identity is read or written. No sign-in, ownership,
   consent, sharing or helper page or file was changed.
4. **Kept out of every export and read.** The mark lives with the view, which is in no export (the export lists only the
   household's own lists and a few kept-day files), no backup listing for helpers and no helper or program read. Tests
   check the export holds no view and no mark.
5. **History.** The mark is part of a view's history line, so a change to it has Undo. A line written before the mark
   existed reads as Household, so every earlier Undo still works.

## Why we chose it
- It lets the household say what it means now without building accounts early.
- A mark nobody can mistake for a lock is safer than a control that looks like one.

## What else we considered
- Hiding "Only me" views from other people now: there is no "other person" to hide them from, and a fake check would give
  false comfort.
- Waiting until accounts exist: views made in the meantime would all need re-marking.

## What this costs us (the downsides)
- A household may read "Only me" as a lock. The words beside it, here and in Help, say it is not one yet.
- When accounts arrive, a view marked Only me needs an owner; that decision belongs to the accounts design (who owns an
  existing view made before it) and is not made here.

## How hard it is to undo
Easy: the column can stay unused or be dropped by a later migration; no other data depends on it.

## We should revisit this if
- Accounts or per-person ownership are decided. Then this mark gets an owner and starts to mean something.
