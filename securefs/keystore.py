"""Key generation and protected key storage.

No key is hard-coded.  Every private key is generated at run time from the OS
CSPRNG and written to disk as PKCS#8 PEM encrypted with a passphrase
(BestAvailableEncryption = PBES2: PBKDF2-HMAC-SHA256 key stretching + AES-256-CBC).
The passphrase is read from the SSP_PASSPHRASE environment variable (for
unattended demos) or typed by the user with getpass (not echoed).
"""
import getpass
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa, x25519

BASE = Path(os.environ.get("SSP_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
KEY_DIR = BASE / "keys"
CERT_DIR = BASE / "certs"
CA_DIR = BASE / "ca"
OUTBOX = BASE / "outbox"
INBOX = BASE / "inbox"
AUDIT_FILE = BASE / "audit_chain.json"

RSA_BITS = 3072          # ~128-bit security (NIST SP 800-57)
RSA_E = 65537


def ensure_dirs():
    for d in (KEY_DIR, CERT_DIR, CA_DIR, OUTBOX, INBOX):
        d.mkdir(parents=True, exist_ok=True)


def get_passphrase(prompt="Key-store passphrase: ") -> bytes:
    pw = os.environ.get("SSP_PASSPHRASE")
    if not pw:
        pw = getpass.getpass(prompt)
    if len(pw) < 8:
        raise ValueError("passphrase must be at least 8 characters")
    return pw.encode()


def generate_rsa(bits=RSA_BITS):
    return rsa.generate_private_key(public_exponent=RSA_E, key_size=bits)


def generate_x25519():
    return x25519.X25519PrivateKey.generate()


def generate_ed25519():
    return ed25519.Ed25519PrivateKey.generate()


def save_private_key(key, path: Path, passphrase: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(passphrase),
    )
    path.write_bytes(pem)
    try:
        os.chmod(path, 0o600)      # owner read/write only (POSIX)
    except OSError:
        pass


def load_private_key(path: Path, passphrase: bytes):
    return serialization.load_pem_private_key(Path(path).read_bytes(), password=passphrase)


def public_pem(public_key) -> bytes:
    return public_key.public_bytes(serialization.Encoding.PEM,
                                   serialization.PublicFormat.SubjectPublicKeyInfo)


def raw_public(public_key) -> bytes:
    return public_key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def user_key_path(user, kind):        # kind: "rsa" | "x25519"
    return KEY_DIR / f"{user}_{kind}_private.pem"


def user_cert_path(user, kind):
    return CERT_DIR / f"{user}_{kind}.crt"


CA_KEY_PATH = CA_DIR / "ca_private.pem"
CA_CERT_PATH = CERT_DIR / "ca_root.crt"
