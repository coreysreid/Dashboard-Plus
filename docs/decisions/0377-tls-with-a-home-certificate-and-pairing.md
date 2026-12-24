# 0377. Other devices at home connect over TLS, with a home certificate first and one-time pairing

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 (TLS, local certificate first, the library); Claude (how it is built)

## In plain words
A phone, a tablet or another computer in the home can open Dashboard Plus over an encrypted connection. It is off until the household turns it on in Settings, Other devices at home. Each device is set up once and can be turned off again. Nothing goes over the internet.

## What we chose
**Decision (User 1), 23 December 2026:** "Okay I would like TLS for data in transit".
**Decision (User 1):** certificates "Both, local first": the computer that holds the data makes its own certificate, each new device is paired once and trusts it after that, with no internet and no website name; a certificate for an address the household already owns comes later.
**Decision (User 1), 24 December 2026,** asked whether paired devices should be allowed while Sign-in is off: chose "Pairing needs Sign-in on first".
**Decision (User 1):** adding one well-known library, `cryptography`, is approved (recorded in 0371).

The rest is **Project decision**:

- **Serving.** This computer's own pages are unchanged: Waitress on `http://127.0.0.1`. While the feature is on, a small door in the same process (`web/tls_door.py`) listens on this computer's private addresses, takes the TLS off with Python's `ssl`, and carries the bytes, unread, to a **second Waitress** on `127.0.0.1`. That server marks every request as coming from another device, in a place no header can reach. TLS 1.2 at least, 1.3 where the device can, with Python's own cipher list.
- **Where it answers.** Only on private IPv4 addresses, never `0.0.0.0`, and only to private addresses. Only on networks somebody said yes to, and only on the computer it was turned on at: a laptop in a café, or a USB stick in another computer, stays shut and says why. One port, 8443 (or the next free one, then kept).
- **Certificates** (`core/tls.py`). A home certificate for 5 years, whose critical name constraints let it vouch only for private addresses, `.local` names and this computer's own name. It signs a server certificate for 90 days, renewed by itself with 30 days left or when an address changes. Both use P-256 keys. Keys are in `data/secrets/tls/`, readable by this computer account only, and never in `config.toml`, the data file, a backup, an export, a report or the log.
- **Pairing.** The device opens `http://<address>:8443/connect`, downloads the home certificate and follows the steps for its system. The person compares its fingerprint with the one on the main computer's own screen. `/connect/check` then says **Secure connection OK** and takes the code: 8 characters, 10 minutes, one use, one at a time, stopped by the fifth wrong try. The code is in memory only. The device then holds a random key in a `__Host-` cookie (`Secure`, `HttpOnly`, `SameSite=Strict`); this computer keeps only its SHA-256.
- **What a paired device may do.** Open and change the same records as this computer, as the person who signed in on it. Settings, setup, backups, export, connections, closing the program and `/api/` answer only on the main computer.
- **Sign-in first.** Turning this on, making a pairing code and pairing all need Sign-in on (0369), which needs two or more people, each with a password. With fewer people the Settings page says so in plain words and what to do (add the other person, give each a password, turn on Sign-in); with enough people it says to turn on Sign-in. Nothing is changed. A paired device is never an owner by default: it shows the sign-in page, each person signs in on it, private lists stay private, and History names the person. If Sign-in is turned off later (or no owner has a password any more), the door closes at once, every request is answered with why, and Settings says "This is paused". The device list is kept, so turning Sign-in on again needs no new pairing.
- **Who says yes.** Once an owner has a password, it is asked for to turn this on, make a code, accept a network or make a new home certificate (as in 0368). Turning access off asks nobody.
- **History** says when it was turned on or off and which device was paired or turned off, by name; never a code, key or address.
- **Without TLS** the port gives out the steps and the public certificate, and sends everything else to `https`. It takes nothing typed.
- **No HSTS.** Browsers ignore it for a bare address, and for a name it would force `https` on every port of this computer, breaking the first step and any other program there.
- **Library.** `cryptography` 51.0.1, with `cffi` and `pycparser`, which it needs. It is loaded only once the feature is used.

## Why we chose it
- The encryption and the certificates are done by OpenSSL, through Python and `cryptography`. We wrote none.
- Carrying the bytes unread means there is only one reading of HTTP, so the door and the program cannot disagree about where a request ends.
- A second server makes "this came from another device" a fact about the socket, not about a header somebody could send.
- Name constraints keep a stolen home key from being used to imitate a bank or any other website to the household's devices.
- It works the same on Windows, macOS and Linux with no extra service and no administrator.

## What else we considered
- **TLS inside Waitress:** it has none, and wrapping its sockets fights its own non-blocking loop.
- **Another server** (Cheroot, Hypercorn, Uvicorn): a further dependency, and a different server for every page.
- **Flask's development server** with a certificate: not made for real use.
- **nginx, Caddy or stunnel in front:** another program to install, update and explain.
- **Adding a header at the door** to mark other devices: the door would have to read HTTP, and mistakes there are a known kind of hole.
- **A self-signed certificate and "press through the warning":** teaches people to ignore the one warning that matters.
- **A longer server certificate:** nobody sees the renewal, so short costs nothing.

What was tried: the tests connect over real sockets with a client that trusts the home certificate, one that does not, and one limited to TLS 1.2. By hand on Linux, OpenSSL verified the chain with TLS 1.3, curl refused it without the certificate and was refused with TLS 1.1, and Chromium went through the steps, the code, the records and Turn off access. **Not tried:** a real iPhone, Android phone, Mac or Windows computer, a real home network, or a firewall question.

## What this costs us (the downsides)
- For the first time the program can listen on the network. A mistake in the door matters more than one behind `127.0.0.1`.
- Trusting a certificate takes several steps, most on phones, and the system's wording changes. Our steps will go out of date.
- The first download has no TLS. Somebody already inside the home network at that moment could swap the certificate; only comparing the fingerprint catches that, and some people will skip it.
- The home key is a plain file. Whoever copies the data folder or USB stick can imitate this computer to paired devices. Make a new home certificate is the way out.
- A household that is one person cannot use this until a second person is added, because Sign-in needs two (0369).
- Home networks are told apart by their address range only, so another network with the same range counts as home. There, an unpaired device still reaches only the connect pages.
- `cryptography` has had no ready-made file for Intel Macs since version 49, so the Intel Mac app, not built today (0096), could not be built with this version.

## How hard it is to undo
Easy while it is off: remove the two `tls` files in `web/`, the two in `core/`, two templates, and the lines in `app.py` and `server.py`. No migration. A household turns it off with one press, and removes the certificate from each device's settings.

## Open items
- **A certificate for an owned address** (User 1: later). `core/tls.serving` is the one place the door asks for a certificate, so it gives another answer there. How it is obtained and renewed is not designed.
- **Sync between computers** is a later stage. It can use this door and pairing, but its own rules are not built.
- **Phone and tablet apps** are a later stage. Today a phone uses its browser.
- **Scanning a code** instead of typing the address: it needs a way to draw the square code, so a library to ask about or our own drawing.
- **Encrypting the home key** together with the stored data, once that is built.
- **IPv6** and names on networks that do not support `.local`.

## We should revisit this if
- People press through warnings or give up during the certificate steps.
- A system stops accepting certificates a household adds itself.
- A security problem is found in the door, `ssl` or `cryptography`.
