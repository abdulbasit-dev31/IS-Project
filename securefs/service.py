"""Qila account and transfer service (stateless).

The web version runs on serverless instances that do not share a disk, so the
server keeps no state at all. The browser keeps the organisation directory
(CA certificate, user records, packages waiting in inboxes, audit chain) and
sends the pieces each request needs. Every private key inside a user record is
PKCS#8 PEM encrypted with that user's own password, so the directory never
holds a usable private key.

Prototype limitation (stated in the README): in this demo the CA private key
travels with the directory, encrypted with a random organisation secret. A real
deployment would keep the CA key offline or in an HSM.

Flow for one transfer (same checks as workflow.py, which is the CLI version):
  sender   : unlock own key -> verify recipient certificate -> SHA-256 ->
             fresh file key -> AEAD encrypt (header as AAD) -> wrap key
             (RSA-OAEP or X25519+HKDF) -> RSA-PSS sign -> package
  receiver : addressed to me? -> sender certificate -> signature -> unwrap key
             -> AEAD decrypt + tag -> SHA-256 compare
"""
import base64
import datetime as dt
import hashlib
import hmac
import os
import re
import secrets
import uuid

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from . import certificates as certs
from . import ecc, hashing, keystore as ks, pubkey, signatures, symmetric
from .workflow import ECDH, FORMAT, RSA_OAEP, canonical, signed_data

MAX_FILE = 1024 * 1024                     # 1 MB per file (browser storage limit)
USERNAME_RE = re.compile(r"^[a-z][a-z0-9._-]{2,23}$")
SCRYPT = dict(n=2 ** 14, r=8, p=1)
ROLES = ("Lab technician", "Pathologist", "Doctor", "Nurse", "Pharmacist", "Administrator")
ATTACKS = {
    "none": "No attack, normal delivery",
    "flip_ciphertext": "One bit of the encrypted file was flipped on the hospital Wi-Fi",
    "change_header": "The intruder changed the patient name in the package header",
    "corrupt_signature": "The intruder damaged the digital signature",
    "forged_certificate": "The intruder re-signed the package with a home-made certificate",
    "wrong_key": "Someone tries to open the package with a private key that is not yours",
}


class ServiceError(ValueError):
    pass


def b64e(b: bytes) -> str:
    return base64.b64encode(b).decode()


def b64d(s: str) -> bytes:
    return base64.b64decode(s)


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _step(steps, status, title, detail=""):
    steps.append({"status": status, "title": title, "detail": detail})
    return status == "pass" or status == "info"


def _enc_pem(key, password: bytes) -> str:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.BestAvailableEncryption(password)).decode()


def _load_key(pem: str, password: bytes):
    try:
        return serialization.load_pem_private_key(pem.encode(), password=password)
    except (ValueError, TypeError) as e:
        raise ServiceError("wrong password, the private key could not be unlocked") from e


def _hash_password(password: str, salt: bytes = None):
    salt = salt or os.urandom(16)
    h = Scrypt(salt=salt, length=32, **SCRYPT).derive(password.encode())
    return {"alg": "scrypt", "salt": b64e(salt), "hash": b64e(h), **SCRYPT}


def check_password(record: dict, password: str) -> bool:
    pw = record.get("password") or {}
    try:
        h = Scrypt(salt=b64d(pw["salt"]), length=32, n=pw["n"], r=pw["r"], p=pw["p"]).derive(
            password.encode())
    except (KeyError, ValueError, TypeError):
        return False
    return hmac.compare_digest(h, b64d(pw["hash"]))


def _cert(pem: str):
    try:
        return certs.from_pem(pem.encode())
    except (ValueError, TypeError, AttributeError) as e:
        raise ServiceError("certificate could not be read") from e


def _cert_summary(c):
    return {"subject": c.subject.rfc4514_string(), "issuer": c.issuer.rfc4514_string(),
            "serial": format(c.serial_number, "x")[:24], "key": certs.key_description(c),
            "not_before": c.not_valid_before_utc.isoformat(), "not_after": c.not_valid_after_utc.isoformat(),
            "fingerprint": certs.fingerprint(c)}


# ================================================================ ORGANISATION
def org_init():
    """Create the organisation's root CA. Returns material for the browser directory."""
    ca_key = ks.generate_rsa()
    ca_cert = certs.create_ca(ca_key)
    secret = secrets.token_urlsafe(24)
    return {"ca_cert": certs.to_pem(ca_cert).decode(),
            "ca_key": _enc_pem(ca_key, secret.encode()),
            "org_secret": secret, "ca": _cert_summary(ca_cert), "created": _now()}


def _ca(org):
    try:
        ca_cert = _cert(org["ca_cert"])
        ca_key = serialization.load_pem_private_key(org["ca_key"].encode(), org["org_secret"].encode())
    except (KeyError, ValueError, TypeError) as e:
        raise ServiceError("organisation directory is damaged, reset it from the sign-in page") from e
    return ca_key, ca_cert


# ===================================================================== ACCOUNTS
def signup(org, username, password, name, role, organisation, email=""):
    username = (username or "").strip().lower()
    if not USERNAME_RE.match(username):
        raise ServiceError("username must be 3 to 24 characters: lowercase letters, digits, . _ -")
    if len(password or "") < 8:
        raise ServiceError("password must be at least 8 characters")
    name = (name or "").strip()[:60]
    if len(name) < 2:
        raise ServiceError("please enter your full name")
    role = role if role in ROLES else "Doctor"
    organisation = (organisation or "").strip()[:60] or "Independent"
    ca_key, ca_cert = _ca(org)
    rsa_key, x_key = ks.generate_rsa(), ks.generate_x25519()
    rsa_cert = certs.issue_certificate(ca_key, ca_cert, username, rsa_key.public_key())
    x_cert = certs.issue_certificate(ca_key, ca_cert, username, x_key.public_key())
    pw = password.encode()
    return {
        "username": username, "name": name, "role": role, "organisation": organisation,
        "email": (email or "").strip()[:80], "created": _now(),
        "password": _hash_password(password),
        "keys": {"rsa": _enc_pem(rsa_key, pw), "x25519": _enc_pem(x_key, pw)},
        "certs": {"rsa": certs.to_pem(rsa_cert).decode(), "x25519": certs.to_pem(x_cert).decode()},
        "summary": {"rsa": _cert_summary(rsa_cert), "x25519": _cert_summary(x_cert)},
    }


def signin(org, record, password):
    steps = []
    if not check_password(record, password):
        _step(steps, "fail", "Password check", "scrypt hash does not match")
        return {"ok": False, "steps": steps}
    _step(steps, "pass", "Password check", "scrypt (N=16384, r=8, p=1) hash matches")
    ca_cert = _cert(org["ca_cert"])
    ok = True
    for kind in ("rsa", "x25519"):
        valid, checks = certs.verify_certificate(_cert(record["certs"][kind]), ca_cert,
                                                 expected_cn=record["username"])
        ok &= valid
        _step(steps, "pass" if valid else "fail", f"{kind.upper()} certificate",
              "; ".join(f"{n}: {'ok' if p else 'no'}" for n, p, _ in checks))
    try:
        _load_key(record["keys"]["rsa"], password.encode())
        _step(steps, "pass", "Private key unlocked", "PKCS#8 key decrypted with your password")
    except ServiceError as e:
        ok = False
        _step(steps, "fail", "Private key unlocked", str(e))
    return {"ok": ok, "steps": steps}


def change_password(record, old, new):
    if not check_password(record, old):
        raise ServiceError("current password is wrong")
    if len(new or "") < 8:
        raise ServiceError("new password must be at least 8 characters")
    rec = dict(record)
    rec["keys"] = {k: _enc_pem(_load_key(v, old.encode()), new.encode()) for k, v in record["keys"].items()}
    rec["password"] = _hash_password(new)
    return rec


# ==================================================================== TRANSFERS
def _context(sender, receiver) -> bytes:
    return f"{FORMAT}|file-key|{sender}->{receiver}".encode()


def send(org, sender, password, recipient, data: bytes, file_name, cipher, transport,
         subject="", patient="", mitm=False):
    """Seal one file for one recipient. Returns {ok, steps, package?}."""
    steps = []
    if len(data) == 0:
        raise ServiceError("the file is empty")
    if len(data) > MAX_FILE:
        raise ServiceError("files up to 1 MB can be sent in this demo")
    if cipher not in symmetric.CIPHERS or transport not in (RSA_OAEP, ECDH):
        raise ServiceError("unknown algorithm")
    if not check_password(sender, password):
        raise ServiceError("wrong password, please sign in again")
    ca_cert = _cert(org["ca_cert"])
    s_rsa = _load_key(sender["keys"]["rsa"], password.encode())
    _step(steps, "pass", "Your signing key unlocked", "RSA-3072 private key decrypted in memory only")

    # 1. recipient certificate (MITM check)
    kind = "rsa" if transport == RSA_OAEP else "x25519"
    rcert = _cert(recipient["certs"][kind])
    if mitm:
        fake_key = ks.generate_rsa(2048) if kind == "rsa" else ks.generate_x25519()
        if kind == "rsa":
            rcert = certs.self_signed_certificate(fake_key, recipient["username"])
        else:   # X25519 cannot self-sign: the intruder signs with an RSA key of their own
            rogue = ks.generate_rsa(2048)
            rogue_ca = certs.create_ca(rogue)
            rcert = certs.issue_certificate(rogue, rogue_ca, recipient["username"], fake_key.public_key())
        _step(steps, "info", "Intruder swapped the certificate",
              f"A fake certificate for {recipient['username']} with the intruder's public key was "
              "handed to you instead of the real one")
    valid, checks = certs.verify_certificate(rcert, ca_cert, expected_cn=recipient["username"])
    _step(steps, "pass" if valid else "fail",
          f"Recipient certificate ({recipient['username']}, {certs.key_description(rcert)})",
          "; ".join(f"{n}: {'ok' if p else 'NO, ' + d}" for n, p, d in checks))
    if not valid:
        _step(steps, "fail", "Transfer stopped",
              "The certificate is not signed by Qila Root CA, so the file was not encrypted for it. "
              "The man-in-the-middle attack is blocked.")
        return {"ok": False, "steps": steps}

    # 2. hash
    digest = hashing.sha256_bytes(data)
    _step(steps, "pass", "SHA-256 fingerprint of the file", digest)

    # 3 + 5. file key and key protection
    if transport == RSA_OAEP:
        key = symmetric.generate_key()
        wrapped = pubkey.rsa_oaep_encrypt(rcert.public_key(), key)
        kt = {"method": RSA_OAEP, "wrapped_key": b64e(wrapped)}
        _step(steps, "pass", "File key wrapped with RSA-OAEP",
              f"fresh 256-bit key from the OS random generator, wrapped to {len(wrapped)} bytes "
              "for the recipient's public key")
    else:
        key, eph_pub, salt = ecc.ecies_sender_key(rcert.public_key(), _context(sender["username"],
                                                                               recipient["username"]))
        kt = {"method": ECDH, "ephemeral_public": b64e(ks.raw_public(eph_pub)), "salt": b64e(salt)}
        _step(steps, "pass", "File key agreed with X25519 + HKDF",
              f"ephemeral public key {ks.raw_public(eph_pub).hex()[:24]}..., key derived with HKDF-SHA256")

    # 4. AEAD
    nonce = symmetric.generate_nonce()
    header = {
        "package_id": str(uuid.uuid4()), "sender": sender["username"], "receiver": recipient["username"],
        "sender_name": sender.get("name", ""), "sender_org": sender.get("organisation", ""),
        "subject": (subject or "")[:120], "patient": (patient or "")[:60],
        "file_name": os.path.basename(file_name or "file.bin")[:100], "file_size": len(data),
        "plaintext_sha256": digest, "cipher": cipher, "nonce": b64e(nonce), "key_transport": kt,
        "timestamp": _now(),
    }
    nonce, ct = symmetric.aead_encrypt(cipher, key, data, canonical(header), nonce)
    _step(steps, "pass", f"Encrypted with {cipher}",
          f"96-bit nonce {nonce.hex()}, {len(ct)} bytes incl. 16-byte tag, header bound as associated data")

    # 6. signature
    sig = signatures.rsa_pss_sign(s_rsa, signed_data(header, ct))
    _step(steps, "pass", "Signed with RSA-PSS (SHA-256)", f"{len(sig)}-byte signature over header and ciphertext hash")
    package = {"format": FORMAT, "header": header, "ciphertext": b64e(ct),
               "signature": {"algorithm": "RSA-PSS-SHA256", "value": b64e(sig)},
               "sender_certificate": sender["certs"]["rsa"]}
    return {"ok": True, "steps": steps, "package": package}


def tamper(package, attack, ca_cert=None):
    """Apply one simulated attack to a copy of the package. Returns (package, note)."""
    p = {**package, "header": dict(package["header"]), "signature": dict(package["signature"])}
    if attack == "flip_ciphertext":
        b = bytearray(b64d(p["ciphertext"]))
        b[len(b) // 2] ^= 1
        p["ciphertext"] = b64e(bytes(b))
    elif attack == "change_header":
        p["header"]["patient"] = "Someone Else"
        p["header"]["file_name"] = "report_corrected.pdf"
    elif attack == "corrupt_signature":
        s = bytearray(b64d(p["signature"]["value"]))
        s[0] ^= 0xFF
        p["signature"]["value"] = b64e(bytes(s))
    elif attack == "forged_certificate":
        m = ks.generate_rsa(2048)
        p["signature"]["value"] = b64e(signatures.rsa_pss_sign(
            m, signed_data(p["header"], b64d(p["ciphertext"]))))
        p["sender_certificate"] = certs.to_pem(
            certs.self_signed_certificate(m, p["header"]["sender"])).decode()
    return p, ATTACKS.get(attack)


def open_package(org, receiver, password, package, attack="none"):
    """Verify and decrypt. Fail-closed: stops at the first failed check."""
    if attack not in ATTACKS:
        raise ServiceError("unknown attack")
    if not check_password(receiver, password):
        raise ServiceError("wrong password, please sign in again")
    steps, note = [], None
    if attack != "none":
        package, note = tamper(package, attack)
        _step(steps, "info", "Simulated attack", note)

    def done(ok, data=None, header=None):
        failed = next((s["title"] for s in steps if s["status"] == "fail"), None)
        return {"ok": ok, "steps": steps, "attack_note": note, "failed_at": failed,
                "data": b64e(data) if data is not None else None, "header": header}

    try:
        header, ct = package["header"], b64d(package["ciphertext"])
        sig = b64d(package["signature"]["value"])
        scert = _cert(package["sender_certificate"])
    except (KeyError, TypeError, ValueError) as e:
        _step(steps, "fail", "Package format", f"{type(e).__name__}")
        return done(False)
    if not _step(steps, "pass" if header.get("receiver") == receiver["username"] else "fail",
                 "Addressed to you", f"receiver field: {header.get('receiver')}"):
        return done(False, header=header)

    ca_cert = _cert(org["ca_cert"])
    valid, cchecks = certs.verify_certificate(scert, ca_cert, expected_cn=header["sender"])
    if not _step(steps, "pass" if valid else "fail", f"Sender certificate ({header['sender']})",
                 "; ".join(f"{n}: {'ok' if p else 'NO, ' + d}" for n, p, d in cchecks)):
        return done(False, header=header)

    sig_ok = signatures.rsa_pss_verify(scert.public_key(), sig, signed_data(header, ct))
    if not _step(steps, "pass" if sig_ok else "fail", "RSA-PSS signature",
                 f"signed by {certs.common_name(scert)}" if sig_ok else
                 "signature does not match: header, file or signature was changed"):
        return done(False, header=header)

    kt = header["key_transport"]
    try:
        if attack == "wrong_key":
            priv = ks.generate_rsa(2048) if kt["method"] == RSA_OAEP else ks.generate_x25519()
        else:
            priv = _load_key(receiver["keys"]["rsa" if kt["method"] == RSA_OAEP else "x25519"],
                             password.encode())
        if kt["method"] == RSA_OAEP:
            key = pubkey.rsa_oaep_decrypt(priv, b64d(kt["wrapped_key"]))
        else:
            eph = ecc.x25519.X25519PublicKey.from_public_bytes(b64d(kt["ephemeral_public"]))
            key = ecc.ecies_receiver_key(priv, eph, b64d(kt["salt"]), _context(header["sender"],
                                                                              header["receiver"]))
        _step(steps, "pass", "File key recovered", kt["method"])
    except ValueError as e:
        _step(steps, "fail", "File key recovered", f"{kt['method']}: {e}")
        return done(False, header=header)

    try:
        pt = symmetric.aead_decrypt(header["cipher"], key, b64d(header["nonce"]), ct, canonical(header))
        _step(steps, "pass", f"{header['cipher']} decryption", f"authentication tag valid, {len(pt)} bytes")
    except InvalidTag:
        _step(steps, "fail", f"{header['cipher']} decryption",
              "authentication tag invalid: wrong key, or file or header changed")
        return done(False, header=header)

    h = hashing.sha256_bytes(pt)
    if not _step(steps, "pass" if hashing.hashes_match(h, header["plaintext_sha256"]) else "fail",
                 "SHA-256 integrity", f"{h[:32]}... matches the sender's fingerprint"):
        return done(False, header=header)
    return done(True, pt, header)


def describe_record(record):
    """Public part of a user record (what the directory shows to other users)."""
    return {k: record.get(k) for k in ("username", "name", "role", "organisation", "certs", "summary")}


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()
