# What the live connector test found, checked against the code

Status: **all three questions answered; being built**, 27 December 2026. From User 1's own test of 2.0.0 on Windows with an AI
assistant. Numbers are the findings' own. Names of people, pets and clinics in the test are left out on purpose.

## Decided

- **Decision (User 1):** Household stock opens on **Needs action** every time, and does not remember the last view.
- **Decision (User 1):** no daily limit, and amounts can be changed while a suggestion waits. **Done** (0405).
- **Decision (User 1):** the household chooses how food is categorised, from three ways (0406). **Done.**
- **Decision (User 1):** sharing is by consent, and sensitive lists are labelled where they are ticked. **Done** (0407), with
  the medicines wording put right.
- **Decision (User 1):** a person's own medicines and visits can be shared too, by choice, with an owner's password. **Done**
  (0408).
- **Decision (User 1):** a microchip number is private, and given only with an owner's yes. **Done** (0409).
- Late orders on Home, on Needs attention and for a connection (15). **Done** (0410).
- Sample records that never answer a safety check and go in one step (11). **Done** (0411).

## Each finding, checked

| Finding | Is it so? | What the code does |
|---|---|---|
| 1 Medicines rule | **Yes, the guide is wrong** | With the household's yes to health lists, pets' treatments are meant to be readable, and the tick box says so (0305). Only the guide's sentence says otherwise |
| 2 Answers too large | **Yes** | JSON is indented, and newer assistants are sent the data twice, as text and as structured content. There is no filter by part or list. **Done (0414)** |
| 3 Microchip | **Yes, on purpose until now** | 0141 and 0146 looked at it and kept it as an ordinary detail. Neither asked about connections by itself. Private since 0409 |
| 4 Version in the path | **Yes** | The settings to paste name the Python inside the versioned folder |
| 5 Key in plain text | **Yes** | It sits in the assistant's own settings file. Turning a key off works on the very next request: it is checked each time |
| 6 Web routes in messages | **Yes** | Several refusals name only the route. **Done (0414)** |
| 7 Links to new copies | **Yes** | A list of links cannot point at a record in the same send, and the message does not say so. **Done (0414)** |
| 8 Vehicle insurance | **Partly** | The refusal says what to choose. The guide does not warn first. **Done (0414)** |
| 9 Opening balance | **Yes** | The warning shows when an item with a starting amount and a Stock in for it are in one send. **Done (0414)** |
| 11 Sample data | **Yes** | Nothing marks a record as a sample, so it counts as real everywhere |
| 15 Late orders | **Yes, on both** | How late an order is shows on the item and the list. Needs attention never reads orders, on Home or for a connection |
| 16 No unit | **Yes** | It uses the list's fixed unit and Stock's unit is on each item |
| 17 Place is empty | **Yes** | The place is kept on each batch, and the item is sent without them. **Done (0414)** |
| 18 Needs attention is long | Design | **Done (0413)** |
| 20 Stock page | Design | The four views |
| 22 Getting low | **Yes** | Only below the limit counts |

## Access from other devices (section 8)

Much of this is built: other computers and phones at home open the program over TLS, are paired with a one-use code that
runs out, and need sign-in; a device can be removed (0377). The two checks asked for: the program itself listens only on
this computer (`127.0.0.1`, not encrypted, because it never leaves the computer), and the separate door for other devices
is encrypted, off until turned on, and answers only on home networks. Not built: a QR code for pairing, a tested way in
from away, and a saved copy on a phone. These join [the security plan](secure-by-default-and-joining.md).

## Order of work

1. Answers A, B and C: done.
2. **Safety:** late orders (15), microchip (3) and sample records (11): done.
3. **Stock:** units (16), getting low (22), the choice of food categories (21, 0406) and the four views (20, 0412): done.
   Grouping Needs attention (18, 0413): done.
4. **Connector:** smaller answers (2), tool names and clearer messages (6, 7, 8), batch places (17), opening balance (9):
   done (0414).
5. **Installing:** a path without the version (4), and the key in the system's own store (5).

Still to try by hand: a repeated `request_key`, a key turned off, and rejecting and undoing. Automatic tests cover these;
the live test did not reach them.
