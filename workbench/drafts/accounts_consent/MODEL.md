# Individual and joint accounts: proposed model

Checked **4 December 2026** against `docs/plans/accounts-and-consent.md`, `workbench/drafts/accounts_consent/RESPONSE.md`, decisions 0067, 0140 and 0145, and `docs/VISION.md`. This is the item 165 model for discussion. No account or permission behavior has been built from it.

An **app account** identifies a person using Dashboard and holds their private space. It is not a Money account, bank account or online registration. An initial version can keep identity and data on the person's computer, with no cloud sign-in. Joining a household never merges private spaces.

## Small entity diagram in words

```text
Person using Dashboard ── owns one Individual account
Person using Dashboard ── has zero or more Memberships ── in Joint accounts
Joint account ── is a Household, Organisation, or Community space
Account ── contains Records and account settings
Record ── has one home account and one or more information owners
Private detail ── may have an information owner narrower than its record
Grant ── lets a named party see or suggest within one account and scope
Agent key ── is bound to one account and its effective approved scope; it owns no account or record
People entry ── describes a person; it is not a login or Membership
```

The account containing a record answers *where it lives*. Information ownership answers *whose approval a wider grant needs*. A link or display from another account is a permission-checked view, not a move or a second owner. An explicit copy is a new record with its own provenance and consent check; it never happens merely because someone joins.

## What each account holds and who sees it

| Kind | Holds | Who can see that it exists |
|---|---|---|
| Individual | The person's local sign-in identity, private records, their own grants and consent history, device sessions and recovery settings. | That person alone. A joint-account invitation can reach them without exposing their private space or listing them to other accounts. |
| Household joint space | Shared home records and settings, Members, approved agents, grants, vote history and joint record provenance. It does not absorb either owner's private records. | Its current members within their role, plus a named invitee while an invitation is pending. Other household or business accounts cannot discover it. |
| Organisation joint space | Work-related records, membership, approved agents, grants and its own history. | Only its members and named invitees. A member's household cannot discover it through their membership. |
| Community joint space | A moderated list of offers or resources members choose to share, membership, grants and history. | Invited members and named invitees only by default. Public discovery, and sharing a neighbour's capabilities, need a separate explicit opt-in decision. |

Each kind uses the same account boundary and consent evaluator. A different label does not grant more access. Settings, search, notifications, printed sheets, exports, backups, helper responses, linked-record names and account switchers must all respect the current person's account and grant. A hidden account must not be suggested by autocomplete or exposed through a broken link count. A person may see only the accounts they may enter; an agent sees only the account and scope its key was issued for.

## Creation, joining and leaving

1. A person starts with an individual account. A local sign-in is distinct from a cloud service; the present one-household installation needs a deliberate migration in item 170. Someone listed in People, including a child, does not receive an app account or access by being listed.
2. An individual owner creates a household, organisation or community space. It starts with that owner and no imported private records. The creator chooses its name and intended kind; no private profile details are copied into it. A second owner joins only by an explicit invitation and acceptance.
3. To invite someone, an owner or authorized administrator prepares an invitation without exposing a directory of other accounts. It stays pending until the required joint owners approve revealing the account name and intended membership to that person; an administrator cannot supply their votes. The invitation then shows the joint account's name, intended role, information scope and who invited them, but no joint records. The invited person signs in to accept or decline. A pending invitation and pending grant confer no record access. An invite to a new user creates an individual account first; the People entry is linked only after the person confirms it is theirs.
4. Widening access to records or adding an agent is a separate consent event. Every required information owner approves the exact account, party, module, list and detail scope, or the grant stays inactive. A refusal, unanswered vote, changed scope, changed ownership or stale invitation requires a new review. An administrator may execute what owners approved but cannot supply their votes or widen an individual's account.
5. A member can leave and loses new access to the joint account at once on reachable devices. Their individual account and records remain theirs. Records they merely showed to the joint account through a grant stop appearing when they withdraw it; existing physical copies already sent cannot be recalled. Records whose home is the joint account remain there, with their provenance and information owners intact. Leaving is not an automatic transfer of ownership, deletion of joint history, or export of other owners' details.
6. If a departing member is an owner, freeze pending grants and invitations while the remaining owners resolve the quorum and shared-record retention. They may continue to use information already within their grants, but cannot treat the departed owner's approval as ongoing for new exposure. If no active owner remains, freeze widening and use a pre-agreed recovery process; an administrator never inherits ownership by default. Items 166–170 must define the screens, ledger and recovery procedure.

## Record ownership within an account

- New data entered **for the individual account** starts with that individual as information owner. A joint-account record starts with the joint account's named owners as proposed information owners, then asks for a narrower owner when it contains a person's own sensitive detail. Until that owner is identified and agrees, the personal detail stays inaccessible to other members and out of sync and exports. The creator's typing alone does not make them sole owner of someone else's information.
- A record has exactly one home account. Moving or copying between accounts requires a review that names the source, destination, fields and resulting owners. A link across accounts is shown only to viewers allowed on both sides; otherwise it shows no name, suggestion, count or metadata that reveals the hidden side.
- Ownership corrections are dated and attributable. A person can withdraw a grant to their own information without another owner's vote; they cannot erase another owner's joint history. A joint record with unresolved ownership cannot be used to justify a wider grant. Module, list and detail consent narrows access; broad access never overrides a detail denial.
- When a non-owner member leaves, joint records remain with the account. When an owner leaves, joint records remain stored but new grants involving their information are frozen pending the retention decision. An export for the leaver contains only information they may currently take. A recipient's prior paper or exported copy cannot be deleted remotely.

## Invented walk-through

Person A and Person B each create a local individual app account. Person A keeps a private Medicine note; Person B cannot see that account or infer the note from search. They open **Example Household** together. Person A creates it, invites Person B as an owner, and Person B accepts. The household has a shared pantry record. Both owners must approve a new agent's access to the pantry; neither approval exposes Person A's private Medicine note.

Person A also belongs to **Example Workshop**, a small-business joint account with a service schedule. Person B is not a member. Example Workshop never appears in Person B's account switcher, search, notifications or export. A workshop administrator can apply an owner-approved schedule grant but cannot open Person A's individual account or invite Person B without the required approval.

Person A opens **Example Neighbours**, an invited-member community space. A member offers use of a hand drill; the entry contains no address or private phone number. Another neighbour's skills or supplies do not appear by default. Public discovery or publishing a neighbour's offer needs a separate opt-in from that information owner. If Person A leaves Example Household, their individual Medicine note remains private, access to the household stops, and the pantry record remains in the joint account while its owner and retention choices are reviewed. No other account inherits Person A's vote.

## Decisions and build gates still needed

- **Ownership of mixed records:** Which person owns a child's earlier People or Medical information, and what happens when that child later has an account? How are joint records split when owners separate or one dies? Item 164 leaves these open; default to no automatic transfer or wider grant.
- **Invitation identity and recovery:** How does a local account prove that an invite reached the intended person, and how does someone recover after losing the only device? Do not promise a second factor or automatic survivor access before this is chosen.
- **Cede and opt out:** Item 164 proposes named, revocable scope and direct approval for full-view agents. Item 167 must turn agreed rules into exact screens. A cycle, missing delegate or all owners opting out cannot grant access.
- **Storage and enforcement:** The current app has one household database. Lane A must decide how accounts partition storage and backups, how account switching binds the session, and how one permission check protects every page, sync projection, import, export, print and helper route. Existing records must migrate without silently assigning another person's data to the first local user.
- **External copies:** A withdrawn grant stops new access and queued delivery on reachable devices, but cannot recall what was printed, exported or already synced. Offline copies enforce withdrawal when they reconnect. This limitation must appear wherever a grant is widened.

Acceptance examples for item 165: Person B sees no trace of Example Workshop; a declined invite shows no pantry records; an agent granted only household pantry access sees neither private Medicine nor community offers; a departing owner causes pending grants to stop; a child People entry creates no login; and a joint record remains attributable after one owner leaves. Later items specify the exact role permissions and consent votes.
