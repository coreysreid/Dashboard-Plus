# Storage labels and Find

Status: **pinned for review by User 1**, 27 December 2026. Nothing here is built or decided. The recommendation is
Claude's. The questions for User 1 are at the end.

## What User 1 asked for

- Labels for shelves, boxes and cupboards, not rooms. Each has a short code such as AA22, like a pallet in a warehouse.
- Scanning a label shows what is in that box.
- The reverse too: search "screwdriver set" and see that it is in BW22 in the garage.
- Keep it simple. Compare making our own QR codes, barcodes, and reading plain block letters.

## In plain words

A box is already something the program can hold: a Place inside another Place (Garage › Shelf 2 › Box). This plan
gives a Place a short code, prints it on a sticker, opens the Place when the sticker is scanned, and adds a Find page
that works in both directions. **The code in large letters is the label. The QR code only saves typing it.** So every
label still works if scanning does not.

## What exists already

| Need | Today |
|---|---|
| Boxes on shelves in rooms | Places nest up to eight deep, and moving one moves everything in it (decision 0049) |
| Things that have a place | Stock items and batches, belongings, documents, collections, grab list, first aid kits, home care jobs and more link to Places |
| A phone at home | Other devices at home (decision 0377): encrypted, paired once, at a `.local` name and a port that is kept |
| Printing | Sheets print from the browser; nothing prints stickers |
| Search across lists | None. Each list has its own filter |

## Ways to read a label

"Work" is what the reading costs. It matters little for the first three: the hard part is done by the phone's own
camera app, or by a person.

| Option | Making it | Reading it | Work for our program | Main trouble |
|---|---|---|---|---|
| **A. Code only, typed** | Print large letters | Type AA22 into Find | None | Four characters to type |
| **B. QR holding a home address** | Our own maker, about 70 lines | The phone's ordinary camera opens the page | Under a millisecond to make, none to read | Phone must be paired; the address is printed, so renaming the computer means reprinting |
| **C. QR or barcode holding only "AA22"** | QR as in B, or Code 128, about 40 lines and a table | Needs a scanner page inside the program | A picture decoded several times a second on the phone | Needs a decoding library in the browser, camera permission, and different handling per phone |
| **D. Barcode with a USB or Bluetooth scanner** | Code 128 | The scanner types AA22 into Find, like a keyboard | None | Someone buys a scanner; phone cameras generally do not open plain barcodes |
| **E. Reading block letters from a photo** | Nothing extra | Text recognition | By far the most | A large library or model; confuses O and 0, B and 8, S and 5; no sign when it is wrong |

**Is QR the least computation?** For scanning, yes in practice: with option B the phone's camera app does all of the
reading and our program just opens a page. A plain barcode is simpler to draw, but that saving is lost because the
phone will not open it by itself. Typing the code costs less still. Reading letters is the most work and the least
reliable, because a QR code can repair damage and knows when it has been misread; letters cannot.

## Recommendation: A and B together, with our own QR maker

A is the base and B sits on top of it. D then works with no extra build beyond printing a barcode, if anyone ever
wants it. C and E are not worth their cost.

### Our own QR maker, or a library

| | Our own | `segno` library |
|---|---|---|
| Size | About 70 lines, one fixed size of code | About 76 KB, does every kind of QR code |
| New dependency | None | One (BSD licence, needs nothing else) |
| Upkeep | Ours, but the QR standard does not change | Pin, licence notice and updates |
| Fits us | Only makes our labels | More than we need |

It is small because a label never varies: always the same size of code (version 3, 29 by 29 squares, medium error
repair), capitals and digits only, up to 61 characters. `HTTPS://<COMPUTER>.LOCAL:8443/L/AA22` fits if the computer's
name is 35 characters or fewer. For a longer name, print the letters without a QR code and say why.

**A trial maker was written and tested on 27 December 2026:**

- 300 of 300 random labels were identical, square for square, to those from the `qrcode` library.
- 351 of 400 were identical to `segno`. `segno` adds one extra filler byte in certain lengths, which changes the
  pattern but not the content; in the four such lengths looked at, both versions read back correctly.
- OpenCV read back 397 of 400 clean pictures, 394 tilted 10 degrees and 389 tilted 20 degrees, the tilted ones with
  blur and noise added. The misses were not looked into.
- Each took about 0.4 milliseconds to make.
- **Not tested:** a printed sticker, or any real phone.

The trial is kept at the end of this page. In the build, tests compare it with fixed known-good patterns, so neither
library is needed to run the program or its tests.

## How it would work

### Labels

- Two letters and two digits. I and O are left out, which gives 57,600 codes. The program offers the next free one, or
  the household types its own, such as BW for the back wall of the garage.
- Small letters, spaces and dashes are accepted when typing: "bw 22" finds BW22.
- Only a Place inside another Place is offered a label, so rooms are not. A loose box is first asked which room it is in.
- A code is never used again, even after its box is deleted, so an old sticker cannot open the wrong box. A lost
  sticker can be printed again with the same code.
- Blank labels can be printed first and stuck on. Scanning or typing an unused code asks which box it is for.

### Printing

- One label, chosen boxes, or a sheet, as a print page with real sizes in millimetres.
- Each label shows the code large, the QR code and, if wanted, the box's name. The name is off to start, so a label
  does not tell a visitor what is inside. The contents are never printed or put in the QR code.
- Start with plain paper and scissors plus one common A4 and one common Letter sticker sheet, with a "skip the first N"
  box for a part-used sheet. Rolls for label printers come later.
- The page asks to print and scan one test label before a whole sheet.

### The box page

What a scan or a typed code opens: the code, the box's name, where it is, any boxes inside it, and everything kept
there in groups (Stock with amounts, Belongings, Documents and so on). Buttons: **Put something in**, **Move this box**
and **Print label**. An empty box says so.

### Find

- One box in the main menu and on Home. A whole code goes straight to that box; words list what matches.
- Each result says the thing, its list and where it is: "Screwdriver set · Stock · **BW22** Garage › Shelf 2 › Red box".
  An item inside an unlabelled spot shows the nearest labelled box around it.
- Stock kept in two places shows both, from its batches.
- It looks at names and other ordinary words only. Private details, health lists and private notes are never searched
  or shown. A person finds only what they may already see. Searches are not kept.

## How it would be built

- **Data:** one new Household stock list, `labels`: the code, the Place (blank for an unused label) and whether it is in
  use or retired. A separate list, not a field on Places, is what allows blank labels and codes that are never reused.
  It needs a migration; no existing record changes.
- **Box page and Find:** written once in the core and driven by what modules declare: any list that links to Places
  takes part, with no change to each module.
- **QR maker:** `core/qr.py`, drawn as SVG in the page. No picture library.
- **Address:** `/L/AA22`. It goes through the same door, pairing and sign-in as every other page, and the code alone
  gives nothing away.

## Risks to settle early

1. **Opening from a camera app.** The cookies that remember a paired phone are the strictest kind, which some browsers
   may hold back when another app opens the link. The phone would then be sent to the pairing page. If a real phone
   shows this, a one-step page that reopens the address may fix it. Try this first; do not loosen the cookie.
2. **`.local` names** may not work on every phone or home network. The fallback is this computer's number address, which
   the router can change. Typing the code always works.
3. **The computer must be on** with the program open, Other devices at home and Sign-in turned on.
4. **Two computers that sync** could each give out AA23 before they meet. Sync must notice and ask which box is
   relabelled, never merge them.
5. **Speed of Find** on 20,000 records: measure it, and add an index only if it needs one.

## Stages

Each is useful alone and can be the last.

| Stage | A household can | Size | Needs a decision |
|---|---|---|---|
| 1. Find | Search every list and see where things are. No labels needed | Medium | No |
| 2. Codes and the box page | Give a box a code, type it, see and move its contents | Medium | Code style |
| 3. Print letters | Print stickers with the code in large letters, and blank ones | Small | Sticker sheets |
| 4. QR code | Scan with a phone | Small, after a real phone test | Own maker or library |
| Later, if asked | Barcodes for a USB scanner, label printer rolls, a packing mode for many items at once | Small each | Yes |

**Tests:** codes are unique, never reused and forgiving to type; rooms are refused; moving a box keeps its label and
contents; a scan needs pairing and sign-in; Find never shows a private, health or unshared detail; two computers giving
out the same code; the maker against known patterns; labels at their true size in a browser; 20,000 records; and by
hand, one iPhone and one Android phone with real stickers.

## Questions for User 1

1. **QR maker:** our own (recommended) or the `segno` library?
2. **Code style:** two letters and two digits, with the household free to choose the letters (recommended)? Or letters
   that stand for the room, which go wrong when a box moves?
3. **Box name on the sticker:** off to start (recommended) or on?
4. **Sticker sheets:** which size do you have or plan to buy, if any?
5. **Phones:** which phones would scan, so the first test is on the right ones?
6. **When:** after 2.0 is published (recommended), starting with Find?

## The trial QR maker

Kept so the work is not lost; it is not part of the program. `matrix(text)` gives rows of 0 and 1, where 1 is dark; a
label needs four blank squares on every side.

```python
"""One-size QR maker: version 3 (29x29), error level M, capitals/digits only, up to 61 characters."""
CH = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
N, DATA, ECC = 29, 44, 26
EXP = [1]
for _ in range(254):
    n = EXP[-1] << 1
    EXP.append(n ^ 0x11D if n > 255 else n)
LOG = {v: i for i, v in enumerate(EXP)}
mul = lambda a, b: EXP[(LOG[a] + LOG[b]) % 255] if a and b else 0

def words(text):
    if len(text) > 61 or any(c not in CH for c in text):
        raise ValueError("too long, or a character QR capitals mode lacks")
    bits = "0010" + f"{len(text):09b}"
    for i in range(0, len(text), 2):
        p = text[i:i + 2]
        bits += f"{CH.index(p[0]) * 45 + CH.index(p[1]):011b}" if len(p) == 2 else f"{CH.index(p):06b}"
    bits += "0" * min(4, DATA * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    out = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    out += [(0xEC, 0x11)[i % 2] for i in range(DATA - len(out))]
    gen = [1]
    for i in range(ECC):
        gen = [a ^ mul(b, EXP[i]) for a, b in zip(gen + [0], [0] + gen)]
    rest = out + [0] * ECC
    for i in range(DATA):
        k = rest[i]
        for j, g in enumerate(gen):
            rest[i + j] ^= mul(g, k)
    return out + rest[DATA:]

MASKS = [lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
         lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: r * c % 2 + r * c % 3 == 0,
         lambda r, c: (r * c % 2 + r * c % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + r * c % 3) % 2 == 0]

def matrix(text, mask=0):
    m = [[None] * N for _ in range(N)]
    for r0, c0 in ((0, 0), (0, N - 7), (N - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r0 + r < N and 0 <= c0 + c < N:
                    d = max(abs(r - 3), abs(c - 3))
                    m[r0 + r][c0 + c] = int(d in (0, 1, 3))
    for r in range(-2, 3):
        for c in range(-2, 3):
            m[22 + r][22 + c] = int(max(abs(r), abs(c)) != 1)
    for i in range(8, N - 8):
        m[6][i] = m[i][6] = (i + 1) % 2
    f = mask  # level M is 00
    d = f << 10
    for i in range(4, -1, -1):
        if d >> (i + 10) & 1:
            d ^= 0x537 << i
    f = ((f << 10) | d) ^ 0x5412
    b = [f >> i & 1 for i in range(15)]
    for i, (r, c) in enumerate([(0,8),(1,8),(2,8),(3,8),(4,8),(5,8),(7,8),(8,8),(8,7),(8,5),(8,4),(8,3),(8,2),(8,1),(8,0)]):
        m[r][c] = b[i]
    for i in range(8):
        m[8][N - 1 - i] = b[i]
    for i in range(8, 15):
        m[N - 15 + i][8] = b[i]
    m[N - 8][8] = 1
    stream = iter("".join(f"{w:08b}" for w in words(text)) + "0" * 7)
    up, col = True, N - 1
    while col > 0:
        if col == 6:
            col -= 1
        for r in (range(N - 1, -1, -1) if up else range(N)):
            for c in (col, col - 1):
                if m[r][c] is None:
                    m[r][c] = int(next(stream)) ^ MASKS[mask](r, c)
        up, col = not up, col - 2
    return m
```
