"""Complete sender -> receiver workflow (the "Suggested Demonstration Flow").

SENDER                                             RECEIVER
1. verify receiver's certificate (anti-MITM)       1. verify sender's certificate vs CA
2. SHA-256 of original file                        2. verify RSA-PSS signature
3. fresh 256-bit file key + 96-bit nonce           3. recover file key (RSA-OAEP / ECDH+HKDF)
4. AEAD-encrypt file (header bound as AAD)         4. AEAD-decrypt (tag check)
5. protect key: RSA-OAEP  or  X25519-ECDH+HKDF     5. recompute SHA-256, compare
6. RSA-PSS sign header + SHA-256(ciphertext)       6. save file, add audit block, validate chain
7. write package, add audit block

Package (.ssp.json): {"format", "header", "ciphertext", "signature", "sender_certificate"}
"""
import base64
import hashlib
import json
import uuid
import datetime as dt
from pathlib import Path

from cryptography.exceptions import InvalidTag

from . import certificates as certs
from . import ecc, hashing, keystore as ks, pki, pubkey, signatures, symmetric
from .ui import green, red

FORMAT = "SSP-1"
RSA_OAEP = "RSA-OAEP-SHA256"
ECDH = "X25519-ECDH+HKDF-SHA256"
TRANSPORTS = (RSA_OAEP, ECDH)


class SecurityError(Exception):
    pass


def b64e(b: bytes) -> str: return base64.b64encode(b).decode()
def b64d(s: str) -> bytes: return base64.b64decode(s)


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def signed_data(header: dict, ciphertext: bytes) -> bytes:
    """What the sender signs: canonical header (incl. plaintext SHA-256) || SHA-256(ciphertext)."""
    return canonical(header) + b"|" + hashlib.sha256(ciphertext).digest()


def _context(sender, receiver) -> bytes:
    return f"{FORMAT}|file-key|{sender}->{receiver}".encode()


def _log_check(log, name, passed, detail=""):
    msg = f"{name}" + (f" - {detail}" if detail else "")
    log(green("  [PASS] " + msg) if passed else red("  [FAIL] " + msg))


def _rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(path)


# ======================================================================= SENDER
def send_file(sender, receiver, file_path, passphrase, cipher=symmetric.AES_GCM,
              transport=RSA_OAEP, chain=None, outdir=None, log=print):
    file_path = Path(file_path)
    plaintext = file_path.read_bytes()
    ca = pki.load_ca_cert()

    # 1. obtain and AUTHENTICATE receiver's public key via its certificate
    kind = "rsa" if transport == RSA_OAEP else "x25519"
    rcert = pki.load_cert(receiver, kind)
    valid, checks = certs.verify_certificate(rcert, ca, expected_cn=receiver)
    _log_check(log, f"Receiver certificate ({receiver}, {certs.key_description(rcert)})", valid,
               "; ".join(f"{n}: {'ok' if p else 'NO'}" for n, p, _ in checks))
    if not valid:
        raise SecurityError("receiver certificate invalid - refusing to send (possible MITM)")

    # 2. hash of original
    digest = hashing.sha256_bytes(plaintext)
    log(f"  SHA-256(original)        : {digest}")

    # 3+5. file key + key protection
    if transport == RSA_OAEP:
        key = symmetric.generate_key()
        kt = {"method": RSA_OAEP,
              "wrapped_key": b64e(pubkey.rsa_oaep_encrypt(rcert.public_key(), key))}
        log(f"  File key (CSPRNG, 256b)  : {key.hex()[:16]}... (never stored in clear)")
        log(f"  RSA-OAEP wrapped key     : {kt['wrapped_key'][:44]}... "
            f"({len(b64d(kt['wrapped_key']))} bytes)")
    else:
        key, eph_pub, salt = ecc.ecies_sender_key(rcert.public_key(), _context(sender, receiver))
        kt = {"method": ECDH, "ephemeral_public": b64e(ks.raw_public(eph_pub)), "salt": b64e(salt)}
        log(f"  Ephemeral X25519 public  : {ks.raw_public(eph_pub).hex()}")
        log(f"  HKDF-SHA256 file key     : {key.hex()[:16]}... (never stored in clear)")

    # 4. authenticated encryption; header is bound as associated data
    nonce = symmetric.generate_nonce()
    header = {
        "package_id": str(uuid.uuid4()),
        "sender": sender, "receiver": receiver,
        "file_name": file_path.name, "file_size": len(plaintext),
        "plaintext_sha256": digest,
        "cipher": cipher, "nonce": b64e(nonce), "key_transport": kt,
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    nonce, ct = symmetric.aead_encrypt(cipher, key, plaintext, canonical(header), nonce)
    log(f"  {cipher:<24} : nonce {nonce.hex()}, ciphertext {len(ct)} bytes "
        f"(incl. 16-byte tag)")

    # 6. signature
    srsa = pki.load_private(sender, "rsa", passphrase)
    sig = signatures.rsa_pss_sign(srsa, signed_data(header, ct))
    log(f"  RSA-PSS signature        : {sig.hex()[:44]}... ({len(sig)} bytes)")

    package = {
        "format": FORMAT,
        "header": header,
        "ciphertext": b64e(ct),
        "signature": {"algorithm": "RSA-PSS-SHA256", "value": b64e(sig)},
        "sender_certificate": certs.to_pem(pki.load_cert(sender, "rsa")).decode(),
    }
    outdir = Path(outdir or ks.OUTBOX)
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"{file_path.name}.{header['package_id'][:8]}.ssp.json"
    out.write_text(json.dumps(package, indent=2))
    log(f"  Package written          : {_rel(out)}")

    if chain is not None:
        b = chain.add_event({"type": "FILE_SHARED", "sender": sender, "receiver": receiver,
                             "file_name": file_path.name, "file_sha256": digest,
                             "cipher": cipher, "key_transport": transport,
                             "package_id": header["package_id"]})
        log(f"  Audit block #{b['index']} added      : {b['hash'][:32]}...")
    return out


# ===================================================================== RECEIVER
def receive_package(receiver, package_path, passphrase, chain=None, outdir=None,
                    log=print, override_private_key=None):
    """Return dict(ok, checks, output, header). Fail-closed: stops at first failure."""
    checks = []

    def check(name, passed, detail=""):
        checks.append((name, passed, detail))
        _log_check(log, name, passed, detail)
        return passed

    def finish(ok, output=None, header=None):
        if chain is not None and header is not None:
            ev = {"type": "FILE_RECEIVED_VERIFIED" if ok else "FILE_REJECTED",
                  "sender": header.get("sender"), "receiver": receiver,
                  "file_name": header.get("file_name"),
                  "file_sha256": header.get("plaintext_sha256"),
                  "package_id": header.get("package_id")}
            if not ok:
                ev["reason"] = next((n for n, p, _ in checks if not p), "unknown")
            b = chain.add_event(ev)
            log(f"  Audit block #{b['index']} added      : {ev['type']} {b['hash'][:24]}...")
            valid, problems = chain.validate()
            check("Audit chain validation", valid, f"{len(chain)} blocks" if valid else problems[0])
        return {"ok": ok, "checks": checks, "output": output, "header": header}

    try:
        pkg = json.loads(Path(package_path).read_text())
        header, ct = pkg["header"], b64d(pkg["ciphertext"])
        sig = b64d(pkg["signature"]["value"])
        scert = certs.from_pem(pkg["sender_certificate"].encode())
    except Exception as e:                                         # malformed package
        check("Package format", False, f"{type(e).__name__}: {e}")
        return finish(False)
    if not check("Package addressed to me", header.get("receiver") == receiver,
                 f"receiver field = {header.get('receiver')}"):
        return finish(False, header=header)

    # 1. sender certificate
    valid, cchecks = certs.verify_certificate(scert, pki.load_ca_cert(), expected_cn=header["sender"])
    if not check(f"Sender certificate ({header['sender']})", valid,
                 "; ".join(f"{n}: {'ok' if p else 'NO (' + d + ')'}" for n, p, d in cchecks)):
        return finish(False, header=header)

    # 2. signature
    sig_ok = signatures.rsa_pss_verify(scert.public_key(), sig, signed_data(header, ct))
    if not check("RSA-PSS signature (sender authenticity)", sig_ok,
                 ("header + ciphertext hash signed by " + certs.common_name(scert)) if sig_ok else
                 "InvalidSignature - header, ciphertext or signature was modified"):
        return finish(False, header=header)

    # 3. recover symmetric key
    kt = header["key_transport"]
    try:
        if kt["method"] == RSA_OAEP:
            priv = override_private_key or pki.load_private(receiver, "rsa", passphrase)
            key = pubkey.rsa_oaep_decrypt(priv, b64d(kt["wrapped_key"]))
        else:
            priv = override_private_key or pki.load_private(receiver, "x25519", passphrase)
            eph = ecc.x25519.X25519PublicKey.from_public_bytes(b64d(kt["ephemeral_public"]))
            key = ecc.ecies_receiver_key(priv, eph, b64d(kt["salt"]),
                                         _context(header["sender"], receiver))
        check(f"File key recovered ({kt['method']})", True)
    except ValueError as e:
        check(f"File key recovered ({kt['method']})", False, f"decryption error: {e}")
        return finish(False, header=header)

    # 4. AEAD decrypt
    try:
        pt = symmetric.aead_decrypt(header["cipher"], key, b64d(header["nonce"]), ct,
                                    canonical(header))
        check(f"{header['cipher']} decryption + tag check", True, f"{len(pt)} bytes")
    except InvalidTag:
        check(f"{header['cipher']} decryption + tag check", False,
              "InvalidTag - wrong key or ciphertext/header modified")
        return finish(False, header=header)

    # 5. integrity
    h = hashing.sha256_bytes(pt)
    log(f"  SHA-256 (sender)         : {header['plaintext_sha256']}")
    log(f"  SHA-256 (recomputed)     : {h}")
    if not check("SHA-256 integrity", hashing.hashes_match(h, header["plaintext_sha256"]),
                 "MATCH" if h == header["plaintext_sha256"] else "MISMATCH"):
        return finish(False, header=header)

    outdir = Path(outdir or ks.INBOX)
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"{receiver}_received_{Path(header['file_name']).name}"
    out.write_bytes(pt)
    log(f"  Decrypted file saved     : {_rel(out)}")
    return finish(True, out, header)
