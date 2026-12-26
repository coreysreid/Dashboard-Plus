"""Reading a text file a person may have saved with Notepad, PowerShell or Excel: with or without a byte-order mark, or in UTF-16."""
from __future__ import annotations

import codecs
import tomllib
from pathlib import Path


def decode(raw: bytes) -> str:
    """The text of a file's bytes. Notepad can add a byte-order mark to UTF-8, and PowerShell's `>` saves UTF-16 with one;
    both read as the text they hold. Anything else must be plain UTF-8 (UnicodeDecodeError says it is not)."""
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def read_toml(path: Path) -> dict:
    """A TOML file as a dict. Raises OSError, tomllib.TOMLDecodeError or UnicodeDecodeError."""
    return tomllib.loads(decode(Path(path).read_bytes()))
