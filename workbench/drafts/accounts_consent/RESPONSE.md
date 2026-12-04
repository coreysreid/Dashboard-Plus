# Response to the account and consent discussion

Checked **4 December 2026** against `docs/plans/accounts-and-consent.md`, decisions 0067, 0140 and 0145, and `docs/VISION.md`. This responds to an open discussion; it creates no new permission rule. Today's helper and sharing limits remain in force until User 1 and Lane A choose a new contract.

## Where I agree

- **Individual accounts first.** A person should be able to keep a private account apart from a household, business or community account. Membership in one must reveal neither the existence nor the records of another. A People record for someone who does not use the app is not a login.
- **Owner and administrator are different.** An owner decides access to information they own. An administrator maintains a joint account and carries out approved changes. They cannot approve for an absent owner, open an individual's private account, or silently expand what a member or agent sees.
- **Every information owner must agree to exposure.** A joint account's owners are the starting quorum. If a joint record includes an individually owned detail, an account-wide yes cannot speak for that person. A proposed grant should name the account, party, module, list and details it would expose.
- **Agents never take part in consent.** They may read or suggest within a grant, but may not vote, cede, administer, approve, suggest a grant, or accept their own suggestions. Current v1 gives them no private details and should remain so until a separate reviewed decision.
- **Layered choices fit the product.** Module, list and detail permissions let a person start simply and go deeper. A broad choice must not override a narrower denial. “View all” only reveals information this signed-in person may already see; it is no sharing, export or agent grant.

## Changes I recommend before design becomes code

1. **Make administrator power an execution power.** For a new member, agent or wider joint-account grant, the administrator may prepare and apply the change after the required owners approve its exact scope. The grant stays inactive while anyone required has not answered or has said no; stale approvals need a new check if the owners or scope change. If an administrator may act without a fresh vote, owners should first approve a bounded scope and expiry. The administrator cannot go beyond that ceiling.
2. **Define cede and opt out separately.** Cede names the owner who may cast this owner's vote, the joint account, the scope and its end. Within a named scope, opting out means accepting what the remaining owners decide; outside it, this owner's own yes is still required. Neither choice is a blanket yes. Both are recorded and revocable by the owner, and never expose an individual account. A cede cycle, absent delegate or every owner opting out means no grant. Revoking a vote arrangement stops future decisions; withdrawing an existing grant is a separate action. For an agent's full view, I recommend every information owner's direct approval, with no cede or opt-out shortcut.
3. **Name information owners, not only containers.** “Every record has an owner” is too simple for a household record about several people. A record may be jointly owned and a private detail may belong to another person. Item 165 should define defaults, corrections and mixed records before a permission screen is drawn. Creating a record must not make its creator sole owner of another person's private information.
4. **Make withdrawal honest.** Each information owner can withdraw their own grant without an administrator's permission or another owner's vote. New reads, suggestions, pages, prints, exports and queued sync on reachable copies stop when it is withdrawn. This disables access; it does not erase information someone already viewed or cached. Already printed, exported or sent copies cannot be recalled; decision 0140 says so. An offline device applies withdrawal on contact, so the screen must not promise instant erasure there. The ledger should distinguish the effective stop from delivery to each device.
5. **Give each owner an independent second check.** An agent grant to a joint account, especially full view, needs each owner's own approval and a fresh high-risk check. “Password plus one-time code” needs enrollment, lost-device and recovery rules before it is promised. Do not put either value in a household record or let one browser session stand for every owner. “Offline agent” is a description, not proof its key cannot reach an online service.
6. **Resolve local-account wording.** `docs/VISION.md` says “No account, no cloud” and “with no internet and no account.” Separate a local identity from cloud registration in product words. Explain how a one-computer household starts and recovers without an online service account, and how today's records migrate.

## Hard cases to settle

| Case | Recommended safe behavior | Open decision |
|---|---|---|
| An owner leaves | Freeze new grants and pending votes while owners and record ownership are reconciled. Preserve history without turning private information into joint information. | Which joint records stay as agreed copies, and who corrects their ownership? |
| Death or inability to act | Use a pre-agreed recovery policy; no automatic survivor or administrator vote. | Who may invoke recovery, with what evidence, and can the owner arrange it ahead of time? |
| Separation | Revoke sessions and future access promptly; freeze pending grants and explain the limit on copies already received. | How are joint records retained or divided without deleting another owner's history? |
| Lost device or key | Revoke the session and helper keys, suspend high-risk approvals and re-enroll the second check. | How can a person recover locally if that was the only device? |
| A child later makes an account | Start with no automatic claim to older People, Medical or joint records; offer a reviewed transfer or sharing choice. | Who owns earlier records and when may the young person claim, correct or withhold them? |

## Questions for User 1

1. May an administrator grant within a scope owners approved in advance, or should every wider grant get a fresh vote?
2. Should cede or opt out cover one grant, a module, or a time-limited class of grants? I recommend a named, narrow, revocable scope.
3. Should agent full view always need each information owner's direct yes, even if they have ceded other joint votes? I recommend yes.
4. What recovery must exist before two-owner accounts or full-view agents: another trusted device, recovery codes kept outside the app, or a named human process?
5. When a member leaves, which joint records may the account retain as copies and which wait for ownership to be settled?

Items 165–170 can turn agreed answers into the account model, role matrix, screens, ledger, agent rules and migration checks. No accounts or consent code should be promoted from this response alone.
