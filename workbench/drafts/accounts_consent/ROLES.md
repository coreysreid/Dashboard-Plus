# Proposed roles and actions

Checked **4 December 2026** against `docs/plans/accounts-and-consent.md`, `RESPONSE.md`, `MODEL.md`, and decisions 0067, 0140 and 0145. This is the proposed item 166 role contract, not a statement of shipped permissions. Today there is one household session; a v1 helper has a bearer key, module scope, look or suggest, and no private details. Lane A must not apply the future rows without the account, consent and migration decisions.

An **account owner** controls a joint account's membership and jointly owned information. An **information owner** is the person whose record or detail is exposed; a non-owner member may still own a private detail. The account owner cannot vote for that detail. An **administrator** acts for the joint account within an already approved scope. A **member** belongs to the joint account without owner powers. A **guest** has a narrow invitation or grant. An **agent** uses an account-bound key and has no person session. None of these labels alone reveals Money, health or another private detail.

In the tables, **granted** means the named party has an active, exact account/module/list/detail grant. A blank, pending, refused, withdrawn or stale decision means no. **Prepare** means a person can start a request, but it changes no access until every required information owner has approved. For agent full view, item 164 recommends each information owner's direct approval, without cede or opt-out substitution. Every action still passes the record's ownership and detail checks.

## Individual account

Only its person is an owner. There is no administrator or member role inside it; a person invited to see something is a scoped guest, not a second owner. “Add a person” means offer a scoped guest grant, not create a People record or give away the account.

| Role | See | Suggest | Accept a suggestion | Change consent | Add a person | Add an agent | Remove |
|---|---|---|---|---|---|---|---|
| Owner | Own allowed records; sensitive fields start hidden until Show or View all. | Enter or propose within own account. | Yes, after Review and record checks. | Grant, narrow or withdraw access to own information. | Offer a scoped guest grant; guest starts at none. | Grant a scoped key after the high-risk check; private full view needs every information owner's explicit yes. | Remove own records with history; revoke guests and keys. |
| Administrator | No such role. | No. | No. | No. | No. | No. | No. |
| Member | No such role. | No. | No. | No. | No. | No. | No. |
| Guest | Only active granted scope; private display requires both permission and Show. | Only if explicitly granted suggest scope; always waits on Review. | No. | No; may withdraw their own participation. | No. | No. | Leave the grant; cannot remove account data or another party. |
| Agent | Only active key scope; no browser Show. Private fields remain unavailable under current v1. | Only active suggest scope; always waits on Review. | No. | Never, including proposing a grant. | No. | No. | No; owner revokes the key. |

## Joint account: household, organisation or community

These use the same permission evaluator; kind is a label, not a wider privilege. “Add a person” means invite an app account into this joint account. A People record, including a child's, creates no login or membership. “Remove” distinguishes leaving or revoking a party from deleting a record; a member leaving never deletes the joint history.

| Role | See | Suggest | Accept a suggestion | Change consent | Add a person | Add an agent | Remove |
|---|---|---|---|---|---|---|---|
| Owner | Joint records allowed by current grants; no automatic access to another owner's individually owned detail. Sensitive fields start hidden until Show. | Propose within granted scope. | On information they may change, after Review; a mixed record cannot expose or overwrite another owner's withheld detail. | Vote on joint-owned scope, set or revoke their own cede/opt-out, and withdraw their own information grant. Cannot vote for another person's detail. | Prepare invitation; it is sent and takes effect only after required owners approve and invitee accepts. | Prepare scoped grant/key; required owners approve exact scope and the high-risk check. | Suspend or revoke a joint agent key immediately; member removal and joint-record deletion follow the owner-approved process and ownership checks. May leave or withdraw own data grant. |
| Administrator | Granted joint scope only. No private individual account, undisclosed joint account or ungranted detail. | Only if granted, then Review. | No by default; acceptance changes data, so needs a separate owner-approved editor contract. | Prepare and execute an already approved joint change; cannot cast an owner's vote or change private-account consent. | Prepare invitation; cannot reveal account existence to invitee or activate it before owner approvals. | Prepare and activate only after every required owner approves; cannot issue a key alone. | May suspend a joint agent key to stop suspected misuse; only an owner may restore or reissue it with required approvals. Other member/key removal follows the approved process; cannot remove an owner, erase another's record or seize a private account. |
| Member | Granted joint scope only. | Only if granted, then Review. | No by default. | Can withdraw a grant to their own information; no vote over the whole account unless also an owner. | No by default. | No. | Leave membership and withdraw own grants; cannot delete joint history or other owners' data. |
| Guest | Narrow active grant only; no account directory. | Only if explicitly granted, then Review. | No. | Withdraw own participation, not anyone else's grant. | No. | No. | Leave their guest grant; no record or party removal. |
| Agent | One joint account and active key scope only; no private detail under current v1. | Only active suggest scope; Review waits for a person. | Never. | Never propose, vote, cede, opt out or approve. | No. | No. | No; a joint owner may revoke the key at once. |

## What an administrator may never do

- Open or reveal an individual's private account, a different joint account, or an ungranted field, including through names, search, notifications, linked-record labels, print, export or backups.
- Supply a missing owner's yes, cede or opt out for an owner, approve an agent on their behalf, restore a suspended key, or expand an earlier approval after its scope or owners changed.
- Treat a joint account's ownership as permission to publish a member's own medical, Money or other private detail. A person may withdraw their own information grant without administrator permission.
- Change or delete another owner's record, accept a helper suggestion that would do so, remove an owner, or use a lost-device recovery path to become the owner. Any future editor or recovery power needs a separate named decision.

## Decision checks for the next items

1. A **Person B** who is administrator of **Example Household** can prepare an invite but cannot make it visible or active until its owners approve. Person B cannot see **Person A**'s undisclosed **Example Workshop** organisation account merely because they administer the household.
2. A non-owner member who owns one private detail can withdraw that detail at once without another vote; the joint account's other records stay. A joint owner who does not own that detail cannot approve its disclosure to an agent.
3. A guest with see-only grant cannot suggest or accept. A guest with explicit suggest scope can send a new proposal, but Review still needs an authorized person. An agent cannot enter Review, grant itself access or use View all.
4. If an owner's vote is unanswered or no, a new invitation or wider grant remains inactive. Cede and opt-out apply only in their recorded joint scope; a cycle, missing delegate or everyone opting out grants nothing. Agent full view needs direct approval from every information owner under the recommendation in item 164.
5. A sensitive field stays hidden by default even for an authorized person until Show or View all. Show cannot reveal a field the person lacks permission to see, and does not change consent for print, sync, export or agents.
6. A joint owner revokes a stolen agent key immediately, even while another owner is offline. An administrator may suspend it without seeing its private scope or restoring it. Reissuing or widening the key still needs the normal owner approvals.

**Open choice:** User 1's discussion says administrators may widen joint access, while unanimous owner consent is also required. This matrix treats administrators as preparing or executing an exact owner-approved grant. If User 1 wants standing authority, its upper bound, expiry and revocation must be approved by owners first. Whether a joint owner may accept suggestions for all ordinary shared data, and whether an approved administrator may become an editor, need explicit decisions before code.
