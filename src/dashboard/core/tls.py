"""The home certificate (decision 0377): this computer's own certificate authority, good for addresses inside a home only, and the short-lived server certificate it signs; every key and certificate is made by the `cryptography` library and stays in the data folder."""
from __future__ import annotations

import ipaddress
import os
import re
import secrets
import socket
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dashboard.core import db

# `cryptography` is imported inside the functions that need it: a household that never turns this on never loads it.
FOLDER = "secrets/tls"  # in the data folder, never in the data file: no backup, export, sync or report holds a key
HOME_FILE = "home-certificate.pem"  # the home certificate and its key, together so they always match
SERVER_FILE = "server.pem"  # the server certificate and its key, for `ssl` to load
HOME_DAYS = 5 * 365  # each device installs the home certificate once, so it lasts; a new one means installing again
HOME_WARN_DAYS = 60
SERVER_DAYS = 90
SERVER_RENEW_DAYS = 30  # with this many days left a new one is made; no device notices
LEFT_SECONDS = 3600  # a file still being written is never this old
CLOCK_SLACK = timedelta(days=1)  # a device whose clock is a little behind still accepts a new certificate
# The only addresses the home certificate can ever vouch for: the private ranges routers hand out, and this computer.
HOME_NETWORKS = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


@dataclass(frozen=True)
class Serving:
    """What the door serves with: one file holding the certificate and its key, and the names and addresses it covers."""
    file: Path
    names: tuple[str, ...]


def now() -> datetime:
    """The time now (UTC); tests set another."""
    return datetime.now(timezone.utc)


def folder(data_dir: Path) -> Path:
    return Path(data_dir) / FOLDER


def write_private(path: Path, data: bytes) -> None:
    """Write a file whole that only this computer account may read, putting it in place in one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    db.keep_private(path.parent.parent, path.parent)
    fresh = path.with_name(f"{path.name}.{secrets.token_hex(4)}.new")
    try:
        with os.fdopen(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600), "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        db.replace_file(fresh, path)
    finally:
        fresh.unlink(missing_ok=True)
    for left in path.parent.glob(f"{path.name}.*.new"):  # a key half written when the power went, long ago (0390)
        try:
            if time.time() - left.stat().st_mtime > LEFT_SECONDS:
                left.unlink()
        except OSError:
            pass  # another try at the next write


# ----- where this computer can be reached -------------------------------------------------------------------------

def at_home(address: str) -> bool:
    """Whether this is an ordinary private address, the kind a home router hands out."""
    try:
        found = ipaddress.ip_address(address)
    except ValueError:
        return False
    return found.version == 4 and any(found in ipaddress.ip_network(net) for net in HOME_NETWORKS)


def home_addresses() -> list[str]:
    """This computer's private addresses, the one it uses first. Nothing is sent: choosing a route for a datagram that
    is never written only asks this computer which of its own addresses it would use."""
    found: list[str] = []
    for target in ("192.0.2.1", "192.168.255.254", "10.255.255.254", "172.31.255.254"):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            try:
                probe.connect((target, 9))
                found.append(probe.getsockname()[0])
            except OSError:
                pass  # no route that way, such as with no network at all
    try:
        found += [info[4][0] for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    return [a for a in dict.fromkeys(found) if at_home(a) and not a.startswith("127.")]


def local_name() -> str | None:
    """This computer's own name on the network, or None when it cannot be used in an address."""
    label = socket.gethostname().split(".")[0].lower()
    return label if LABEL.fullmatch(label) else None


# ----- making the certificates ------------------------------------------------------------------------------------

def _pem(key, certificate) -> bytes:
    from cryptography.hazmat.primitives import serialization
    return certificate.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())


def _read(path: Path):
    """(key, certificate) from one of our files, or None when it is missing or damaged."""
    if not path.is_file():
        return None
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    try:
        data = path.read_bytes()
        key, certificate = serialization.load_pem_private_key(data, None), x509.load_pem_x509_certificate(data)
    except (OSError, ValueError, TypeError):
        return None
    return (key, certificate) if key.public_key() == certificate.public_key() else None


def _started(kind: str, issuer, public_key, begins: datetime, ends: datetime):
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, kind)])
    return (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer or subject).public_key(public_key)
            .serial_number(x509.random_serial_number()).not_valid_before(begins - CLOCK_SLACK).not_valid_after(ends))


def make_home(data_dir: Path) -> None:
    """Make a new home certificate. Critical name constraints limit it to addresses inside a home and to this
    computer's own name, so even a stolen key cannot vouch for a bank or any other website."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    key, moment = ec.generate_private_key(ec.SECP256R1()), now()
    allowed: list = [x509.IPAddress(ipaddress.ip_network(net)) for net in HOME_NETWORKS]
    allowed += [x509.DNSName(name) for name in ("local", local_name()) if name]
    # A few letters of its own tell an old one from a new one in a device's list.
    built = (_started(f"Dashboard Plus home certificate {secrets.token_hex(2).upper()}", None, key.public_key(), moment,
                      moment + timedelta(days=HOME_DAYS))
             .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
             .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False,
                                          data_encipherment=False, key_agreement=False, key_cert_sign=True,
                                          crl_sign=True, encipher_only=False, decipher_only=False), critical=True)
             .add_extension(x509.NameConstraints(permitted_subtrees=allowed, excluded_subtrees=None), critical=True)
             .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False))
    write_private(folder(data_dir) / HOME_FILE, _pem(key, built.sign(key, hashes.SHA256())))
    (folder(data_dir) / SERVER_FILE).unlink(missing_ok=True)


def home(data_dir: Path) -> dict | None:
    """The home certificate as pages may show it: {name, der, fingerprint, thumbprint, ends, days_left}; never
    its key. The thumbprint (SHA-1) is only what Windows shows a person to compare; nothing here relies on it."""
    found = _read(folder(data_dir) / HOME_FILE)
    if found is None:
        return None
    from cryptography.hazmat.primitives import hashes, serialization
    certificate = found[1]
    ends = certificate.not_valid_after_utc
    return {"name": certificate.subject.rfc4514_string().removeprefix("CN="), "ends": ends,
            "der": certificate.public_bytes(serialization.Encoding.DER),
            "fingerprint": certificate.fingerprint(hashes.SHA256()).hex(":").upper(),
            "thumbprint": certificate.fingerprint(hashes.SHA1()).hex(" ").upper(),
            "days_left": (ends - now()).days}


def _names(certificate) -> set[str]:
    from cryptography import x509
    held = certificate.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    return set(held.get_values_for_type(x509.DNSName)) | {str(a) for a in held.get_values_for_type(x509.IPAddress)}


def serving(data_dir: Path, addresses: list[str]) -> Serving | None:
    """What to serve these addresses with, making or renewing the server certificate when its names changed or it ends
    soon. None when there is no home certificate that still works.

    This is the one place the door asks for a certificate. A certificate for an address the household owns (a later
    step, decision 0377) is another answer here, for that name; nothing else in the door would change."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID
    found, moment = _read(folder(data_dir) / HOME_FILE), now()
    if found is None or found[1].not_valid_after_utc <= moment:
        return None
    home_key, home_certificate = found
    limits = home_certificate.extensions.get_extension_for_class(x509.NameConstraints).value.permitted_subtrees or []
    label = local_name()
    names = [f"{label}.local"] if label else []
    if label and x509.DNSName(label) in limits:  # a computer renamed since is still reached by its address and .local
        names.append(label)
    names += [a for a in addresses if at_home(a)]
    file = folder(data_dir) / SERVER_FILE
    kept = _read(file)
    if kept is not None and kept[1].issuer == home_certificate.subject and _names(kept[1]) == set(names) \
            and kept[1].not_valid_before_utc <= moment \
            and (kept[1].not_valid_after_utc - moment > timedelta(days=SERVER_RENEW_DAYS)
                 or moment < kept[1].not_valid_after_utc == home_certificate.not_valid_after_utc):  # as long as it can be
        return Serving(file, tuple(names))
    key = ec.generate_private_key(ec.SECP256R1())
    ends = min(moment + timedelta(days=SERVER_DAYS), home_certificate.not_valid_after_utc)
    known = [x509.IPAddress(ipaddress.ip_address(n)) if at_home(n) else x509.DNSName(n) for n in names]
    built = (_started("Dashboard Plus", home_certificate.subject, key.public_key(), moment, ends)
             .add_extension(x509.SubjectAlternativeName(known), critical=False)
             .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
             .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False,
                                          data_encipherment=False, key_agreement=False, key_cert_sign=False,
                                          crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
             .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
             .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
             .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(home_key.public_key()), critical=False))
    write_private(file, _pem(key, built.sign(home_key, hashes.SHA256())))
    return Serving(file, tuple(names))
