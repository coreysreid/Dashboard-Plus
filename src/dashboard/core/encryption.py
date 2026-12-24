"""Encrypted files (decision 0376): the Secret Key as it is printed and typed, the key made from it and the password, and one file format whose contents open whole or not at all; every step is done by the `cryptography` library."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sys
import time
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

from dashboard.core import db
from dashboard.errors import PlainError

# `cryptography` is imported inside the functions that need it: a household that never turns this on never loads it.
#
# The file: MAGIC, four bytes giving the length of the head, the head (JSON), then the records as AES-256-GCM left them.
# The head holds nothing secret: a number for the data key, how the password key is made (rounds and salt), the data
# key wrapped by that password key, the nonce, and for a backup the time it was made. It is part of what AES-GCM checks,
# so a file with any byte changed, head included, does not open.
MAGIC = db.ENCRYPTED
VERSION = 1
MOST_HEAD = 4096
KEY_BYTES, NONCE_BYTES, SALT_BYTES, SECRET_BYTES = 32, 12, 16, 16
ROUNDS = 650_000  # PBKDF2-HMAC-SHA256, 1Password's own published number; kept in each file, so it can grow later
MOST_ROUNDS = 10_000_000  # a damaged or hostile file cannot keep this computer busy for hours

LETTERS = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # 32 of them, without I, L, O and U: easy to copy by hand
LOOKALIKES = str.maketrans({"O": "0", "I": "1", "L": "1"})
SECRET_LETTERS, CHECK_LETTERS = 26, 4  # 128 bits, then a check that only catches a slip in typing
START = "DP1"

WRONG = "That did not open the records. Check the password and the Secret Key. Nothing was changed."
MISTYPED = ("That is not a whole Secret Key, or a letter is mistyped. It starts with DP1 and has six groups of five "
            "letters and numbers. Nothing was changed.")
DAMAGED = "This file is damaged or was changed by something else, so it cannot be opened."


class EncryptionError(PlainError):
    """An encrypted file could not be opened, or a change to encryption was refused. Nothing was changed."""


class WrongKeys(EncryptionError):
    """The password and Secret Key are not the ones for this file."""


class Damaged(EncryptionError):
    """The file is not whole, or was changed by something else."""


@dataclass(frozen=True)
class Lock:
    """What a file says in the open about its keys: enough to try a password and Secret Key, not enough to open it."""
    id: str  # the data key's own number, the same for every file it encrypts; also printed on the Emergency Kit
    rounds: int
    salt: str
    wrap_nonce: str
    wrapped: str


@dataclass(frozen=True)
class Head:
    lock: Lock
    nonce: str
    made: str | None  # a backup's own time (decision 0327); None in the file in use
    raw: bytes  # MAGIC, length and head exactly as they stand in the file


# ----- the Secret Key ---------------------------------------------------------------------------------------------

def new_secret() -> bytes:
    """128 random bits from the operating system."""
    return secrets.token_bytes(SECRET_BYTES)


def show_secret(secret: bytes) -> str:
    """The Secret Key as it is printed: DP1 and six groups of five, the last four letters a check against slips."""
    number = int.from_bytes(secret, "big")
    text = "".join(LETTERS[number >> (5 * i) & 31] for i in reversed(range(SECRET_LETTERS))) + _slip_check(secret)
    return "-".join([START] + [text[i:i + 5] for i in range(0, len(text), 5)])


def _slip_check(secret: bytes) -> str:
    number = int.from_bytes(hashlib.sha256(b"dashboard-plus secret key check" + secret).digest()[:4], "big")
    return "".join(LETTERS[number >> (5 * i) & 31] for i in range(CHECK_LETTERS))


def read_secret(text) -> bytes:
    """A typed Secret Key: capitals or not, with or without dashes and spaces, O read as 0 and I or L as 1."""
    plain = "".join(ch for ch in text.upper() if ch.isalnum()) if isinstance(text, str) else ""
    plain, size = plain.translate(LOOKALIKES), SECRET_LETTERS + CHECK_LETTERS
    plain = plain[len(START):] if len(plain) == len(START) + size and plain.startswith(START) else plain
    if len(plain) != size or any(ch not in LETTERS for ch in plain):
        raise EncryptionError(MISTYPED)
    number = 0
    for ch in plain[:SECRET_LETTERS]:
        number = number << 5 | LETTERS.index(ch)
    if number >> (8 * SECRET_BYTES):
        raise EncryptionError(MISTYPED)
    secret = number.to_bytes(SECRET_BYTES, "big")
    if not secrets.compare_digest(_slip_check(secret), plain[SECRET_LETTERS:]):
        raise EncryptionError(MISTYPED)
    return secret


# ----- keys -------------------------------------------------------------------------------------------------------

def _password_key(password: str, secret: bytes, salt: bytes, rounds: int) -> bytes:
    """The key that wraps the data key: PBKDF2-HMAC-SHA256 over the Secret Key (always 16 bytes) followed by the
    password, so neither is any use without the other."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    typed = unicodedata.normalize("NFKC", password).strip().encode() if isinstance(password, str) else b""
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=KEY_BYTES, salt=salt, iterations=rounds).derive(secret + typed)


def _wrap_words(key_id: str) -> bytes:
    return f"dashboard-plus data key {VERSION} {key_id}".encode()


def make_lock(password: str, secret: bytes, key: bytes | None = None, key_id: str | None = None) -> tuple[Lock, bytes]:
    """(lock, data key): a fresh random data key wrapped by this password and Secret Key, or the one given wrapped
    again, which is all a password change needs."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = key or AESGCM.generate_key(bit_length=8 * KEY_BYTES)
    key_id = key_id or secrets.token_hex(8)
    salt, nonce = os.urandom(SALT_BYTES), os.urandom(NONCE_BYTES)
    wrapped = AESGCM(_password_key(password, secret, salt, ROUNDS)).encrypt(nonce, key, _wrap_words(key_id))
    return Lock(key_id, ROUNDS, salt.hex(), nonce.hex(), wrapped.hex()), key


def open_lock(lock: Lock, password: str, secret: bytes) -> bytes:
    """The data key, or WrongKeys. AES-GCM cannot say which of the two was wrong, and neither can we."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        return AESGCM(_password_key(password, secret, bytes.fromhex(lock.salt), lock.rounds)).decrypt(
            bytes.fromhex(lock.wrap_nonce), bytes.fromhex(lock.wrapped), _wrap_words(lock.id))
    except InvalidTag:
        raise WrongKeys(WRONG) from None


# ----- files ------------------------------------------------------------------------------------------------------

def seal(lock: Lock, key: bytes, records: bytes, made: str | None = None) -> bytes:
    """A whole encrypted file, with a nonce of its own."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(NONCE_BYTES)
    head = json.dumps({"v": VERSION, **asdict(lock), "nonce": nonce.hex(), "made": made}, sort_keys=True).encode()
    raw = MAGIC + len(head).to_bytes(4, "big") + head
    return raw + AESGCM(key).encrypt(nonce, records, raw)


def parse_head(data: bytes) -> Head:
    try:
        begin = len(MAGIC) + 4
        length = int.from_bytes(data[len(MAGIC):begin], "big")
        if not data.startswith(MAGIC) or length > MOST_HEAD or len(data) < begin + length:
            raise ValueError
        found = json.loads(data[begin:begin + length])
        if found["v"] != VERSION:
            raise EncryptionError("This file was encrypted by a newer version of Dashboard Plus. Update Dashboard Plus "
                                  "first, then try again.")
        lock = Lock(*(found[k] for k in ("id", "rounds", "salt", "wrap_nonce", "wrapped")))
        if type(lock.rounds) is not int or not 0 < lock.rounds <= MOST_ROUNDS or not lock.id.isalnum() or len(lock.id) > 64:
            raise ValueError
        for part, size in ((lock.salt, SALT_BYTES), (lock.wrap_nonce, NONCE_BYTES), (lock.wrapped, KEY_BYTES + 16),
                           (found["nonce"], NONCE_BYTES)):
            if len(bytes.fromhex(part)) != size:
                raise ValueError
        made = found["made"]
        return Head(lock, found["nonce"], made if isinstance(made, str) else None, data[:begin + length])
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise Damaged(DAMAGED) from None


def read_head(path: Path) -> Head | None:
    """What an encrypted file says in the open, or None when it is missing or not an encrypted file of ours."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(len(MAGIC) + 4 + MOST_HEAD)
    except OSError:
        return None
    if not data.startswith(MAGIC):
        return None
    return parse_head(data)


def unseal(data: bytes, key: bytes) -> bytes:
    """The records in a whole encrypted file, or Damaged. Nothing of a file that fails its check is ever returned."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    head = parse_head(data)
    try:
        return AESGCM(key).decrypt(bytes.fromhex(head.nonce), memoryview(data)[len(head.raw):], head.raw)
    except (InvalidTag, ValueError):
        raise Damaged(DAMAGED) from None


def write_whole(path: Path, data: bytes, beside: str = ".new") -> None:
    """Put a whole file in place in one step: written beside it and flushed to the drive first, so a crash or a pulled
    stick leaves the file from before or the new one, never half of one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name(path.name + beside)
    with os.fdopen(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600), "wb") as handle:
        db.keep_private(fresh)
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    for wait in (.05, .1, .2, .4, .8, None):
        try:
            os.replace(fresh, path)
            break
        except PermissionError:  # on Windows a virus scanner can hold the old file for a moment
            if wait is None:
                raise
            time.sleep(wait)
    flush_folder(path.parent)


def flush_folder(folder: Path) -> None:
    """Make a rename itself reach the drive (Mac and Linux; Windows does not open folders this way)."""
    if os.name != "posix":
        return
    try:
        descriptor = os.open(folder, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


# ----- remember the Secret Key on this computer -------------------------------------------------------------------

def default_keys_dir(platform: str | None = None, home: Path | None = None) -> Path:
    """Where a remembered Secret Key is kept: this computer account's own folder, never the data folder, so a copied
    data folder or USB stick does not carry it. `platform` and `home` are for tests."""
    from dashboard.data_location import mac_application_support
    platform = sys.platform if platform is None else platform
    if platform == "win32" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "Dashboard Plus" / "keys"
    home = Path.home() if home is None else home
    if platform == "darwin":
        return mac_application_support(home).with_name("Dashboard Plus Keys")
    return home / ".local" / "share" / "dashboard-plus" / "keys"


def _key_file(keys_dir: Path, key_id: str) -> Path:
    return Path(keys_dir) / f"secret-key-{key_id}.txt"


def remember(keys_dir: Path, key_id: str, secret: bytes) -> None:
    """Keep the Secret Key in a file only this computer account can read. The password is never kept."""
    path = _key_file(keys_dir, key_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    db.keep_private(path.parent)
    write_whole(path, (show_secret(secret) + "\n").encode())


def forget(keys_dir: Path | None, key_id: str) -> None:
    if keys_dir is not None:
        _key_file(keys_dir, key_id).unlink(missing_ok=True)


def remembered(keys_dir: Path | None, key_id: str) -> bytes | None:
    """The Secret Key kept on this computer for these records, or None."""
    if keys_dir is None:
        return None
    try:
        return read_secret(_key_file(keys_dir, key_id).read_text(encoding="utf-8"))
    except (OSError, ValueError, EncryptionError):
        return None
