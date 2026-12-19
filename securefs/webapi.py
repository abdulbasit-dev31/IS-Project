"""Interactive JSON API used by the web front end (one group of endpoints per task).

Every operation calls the same project modules as the command-line version.
Inputs are size-limited; keys shown in the browser are fresh, throw-away demo
keys generated for that single request.
"""
import base64
import datetime as dt
import json
import time
from pathlib import Path

from cryptography.exceptions import InvalidTag
from flask import Blueprint, jsonify, request

from . import (blockchain, certificates as certs, classical, crypto_math as cm, ecc, elgamal_edu,
               hashing, keystore as ks, pki, pubkey, signatures, symmetric, workflow)

bp = Blueprint("webapi", __name__)
MAX_TEXT = 20000


def b64e(b):
    return base64.b64encode(b).decode()


def b64d(s):
    return base64.b64decode(s)


def body():
    return request.get_json(force=True, silent=True) or {}


def err(msg, code=400):
    return jsonify(error=msg), code


def _input_bytes():
    """Text from JSON/form field 'text', or an uploaded 'file'."""
    f = request.files.get("file")
    if f and f.filename:
        return f.read(), Path(f.filename).name
    txt = (request.form.get("text") if request.form else None) or body().get("text", "")
    return txt[:MAX_TEXT].encode(), "message.txt"


def _preview(data: bytes, n=600):
    try:
        t = data.decode("utf-8")
        return t[:n] + ("..." if len(t) > n else "")
    except UnicodeDecodeError:
        return f"(binary data, {len(data)} bytes) " + data[:48].hex() + "..."


# ======================================================================= TASK 1
@bp.post("/api/t1")
def t1():
    d = body()
    text = str(d.get("text", ""))[:2000]
    shift = int(d.get("shift", 3)) % 26
    key = str(d.get("key", "KEY"))[:100]
    if not any(c.isalpha() for c in key):
        return err("Vigenère key must contain at least one letter")
    c = classical.caesar_encrypt(text, shift)
    v = classical.vigenere_encrypt(text, key)
    return jsonify(
        caesar={"encrypted": c, "decrypted": classical.caesar_decrypt(c, shift), "shift": shift},
        vigenere={"encrypted": v, "decrypted": classical.vigenere_decrypt(v, key), "key": key.upper()},
        brute_force=[{"k": k, "text": t} for k, t in classical.caesar_brute_force(c)],
        freq={"plain": classical.letter_frequencies(text, 6),
              "caesar": classical.letter_frequencies(c, 6),
              "vigenere": classical.letter_frequencies(v, 6)})


# ======================================================================= TASK 2
ALG = {"aes": symmetric.AES_GCM, "chacha": symmetric.CHACHA20_POLY1305}


@bp.post("/api/t2/encrypt")
def t2_encrypt():
    data, name = _input_bytes()
    alg = request.form.get("alg", "aes")
    key = symmetric.generate_key()
    aad = f"file={name}".encode()
    t = time.perf_counter()
    if alg == "stream":                                   # raw ChaCha20, no MAC
        nonce16 = (0).to_bytes(4, "little") + symmetric.generate_nonce()
        ct = symmetric.chacha20_stream_xor(key, nonce16, data)
        ms = (time.perf_counter() - t) * 1000
        flipped = bytearray(ct); flipped[0] ^= 1
        tampered = symmetric.chacha20_stream_xor(key, nonce16, bytes(flipped))
        ks16 = symmetric.chacha20_keystream(key, nonce16, min(16, len(data)))
        return jsonify(alg="ChaCha20 (raw stream cipher, no MAC)", file=name, size=len(data),
                       key=key.hex(), nonce=nonce16.hex(), ms=round(ms, 3),
                       plaintext_hex=data[:16].hex(), keystream_hex=ks16.hex(), ciphertext_hex=ct[:16].hex(),
                       ciphertext_b64=b64e(ct)[:400],
                       decrypted_ok=symmetric.chacha20_stream_xor(key, nonce16, ct) == data,
                       bitflip={"original_byte": f"{data[0]:#04x}" if data else "-",
                                "after_flip": f"{tampered[0]:#04x}" if data else "-",
                                "detected": False})
    if alg not in ALG:
        return err("unknown algorithm")
    nonce, ct = symmetric.aead_encrypt(ALG[alg], key, data, aad)
    ms = (time.perf_counter() - t) * 1000
    return jsonify(alg=ALG[alg], file=name, size=len(data), key=key.hex(), nonce=nonce.hex(),
                   aad=aad.decode(), ms=round(ms, 3), tag=ct[-16:].hex(), ct_size=len(ct),
                   ciphertext_b64=b64e(ct), sha256=hashing.sha256_bytes(data))


@bp.post("/api/t2/decrypt")
def t2_decrypt():
    d = body()
    alg = ALG.get(d.get("alg"))
    if not alg:
        return err("unknown algorithm")
    try:
        key, nonce = bytes.fromhex(d["key"]), bytes.fromhex(d["nonce"])
        ct = b64d(d["ciphertext_b64"])
    except (KeyError, ValueError):
        return err("bad key, nonce or ciphertext")
    aad = d.get("aad", "").encode()
    attack = d.get("attack", "none")
    if attack == "wrong_key":
        key = symmetric.generate_key()
    elif attack == "flip_bit":
        b = bytearray(ct); b[len(b) // 2] ^= 1; ct = bytes(b)
    elif attack == "change_aad":
        aad = b"file=hacked.exe"
    try:
        pt = symmetric.aead_decrypt(alg, key, nonce, ct, aad)
        return jsonify(ok=True, plaintext=_preview(pt), sha256=hashing.sha256_bytes(pt))
    except InvalidTag:
        return jsonify(ok=False, error="InvalidTag: authentication failed, decryption refused")
    except ValueError as e:
        return jsonify(ok=False, error=str(e))


@bp.post("/api/t2/nonce_reuse")
def t2_nonce():
    key, nonce = symmetric.generate_key(), symmetric.generate_nonce()
    symmetric.aead_encrypt(symmetric.AES_GCM, key, b"first file", b"", nonce)
    try:
        symmetric.aead_encrypt(symmetric.AES_GCM, key, b"second file", b"", nonce)
        return jsonify(blocked=False)
    except symmetric.NonceReuseError as e:
        return jsonify(blocked=True, message=str(e), nonce=nonce.hex())


# ======================================================================= TASK 3
@bp.post("/api/t3")
def t3():
    f1, f2 = request.files.get("file1"), request.files.get("file2")
    if f1 and f1.filename:
        a = f1.read()
        b = f2.read() if f2 and f2.filename else a
    else:
        a = (request.form.get("original") or "")[:MAX_TEXT].encode()
        b = (request.form.get("received") or "")[:MAX_TEXT].encode()
    h1, h2 = hashing.sha256_bytes(a), hashing.sha256_bytes(b)
    _, flipped, diff = hashing.avalanche_demo(a or b"\x00")
    return jsonify(h1=h1, h2=h2, match=hashing.hashes_match(h1, h2),
                   bits_different=hashing.bit_difference(h1, h2), size1=len(a), size2=len(b),
                   avalanche={"flipped_hash": flipped, "bits": diff})


# ======================================================================= TASK 4
@bp.post("/api/t4/rsa")
def t4_rsa():
    d = body()
    bits = int(d.get("bits", 2048))
    if bits not in (1024, 2048, 3072):
        return err("bits must be 1024, 2048 or 3072")
    t = time.perf_counter()
    priv = ks.generate_rsa(bits)
    gen_ms = (time.perf_counter() - t) * 1000
    pub = priv.public_key()
    nums = pub.public_numbers()
    file_key = symmetric.generate_key()
    w1 = pubkey.rsa_oaep_encrypt(pub, file_key)
    w2 = pubkey.rsa_oaep_encrypt(pub, file_key)
    unwrapped = pubkey.rsa_oaep_decrypt(priv, w1)
    try:
        pubkey.rsa_oaep_decrypt(ks.generate_rsa(1024 if bits == 1024 else 2048), w1)
        wrong = "accepted"
    except ValueError:
        wrong = "rejected"
    return jsonify(bits=bits, gen_ms=round(gen_ms), e=nums.e, n_hex=hex(nums.n),
                   public_pem=ks.public_pem(pub).decode(), file_key=file_key.hex(),
                   wrapped1=w1.hex(), wrapped2=w2.hex(), different=w1 != w2,
                   unwrapped=unwrapped.hex(), unwrap_ok=unwrapped == file_key,
                   wrong_key=wrong, max_plain=pubkey.max_oaep_plaintext(pub))


@bp.post("/api/t4/toyrsa")
def t4_toy():
    d = body()
    try:
        p, q, e, m = (int(d.get(k)) for k in ("p", "q", "e", "m"))
    except (TypeError, ValueError):
        return err("p, q, e and m must be integers")
    if max(p, q) > 10 ** 6:
        return err("keep p and q below 1,000,000 for the hand-worked demo")
    if not (cm.is_probable_prime(p) and cm.is_probable_prime(q)) or p == q:
        return err("p and q must be two different primes")
    n, phi = p * q, (p - 1) * (q - 1)
    g = cm.gcd(e, phi)
    if g != 1:
        return err(f"gcd(e, phi) = gcd({e}, {phi}) = {g}; choose e coprime to phi(n)")
    if not 0 <= m < n:
        return err(f"message m must be between 0 and n-1 = {n - 1}")
    dkey = cm.modinv(e, phi)
    trace = []
    c = cm.modpow(m, e, n, trace)
    k = {"p": p, "q": q, "n": n, "phi": phi, "e": e, "d": dkey}
    return jsonify(n=n, phi=phi, gcd=g, d=dkey, check=(e * dkey) % phi, c=c,
                   decrypted=cm.modpow(c, dkey, n), crt=cm.rsa_crt_decrypt(c, k), trace=trace)


@bp.post("/api/t4/elgamal")
def t4_elgamal():
    d = body()
    msg = str(d.get("message", "HELLO"))[:12]
    bits = int(d.get("bits", 128))
    bits = bits if bits in (64, 128, 192) else 128
    m = elgamal_edu.int_from_text(msg)
    while True:
        pub, priv = elgamal_edu.keygen(bits=bits)
        if m < pub["p"]:
            break
    c1, c2 = elgamal_edu.encrypt(m, pub), elgamal_edu.encrypt(m, pub)
    dec = elgamal_edu.text_from_int(elgamal_edu.decrypt(c1, priv))
    return jsonify(p=str(pub["p"]), g=pub["g"], h=str(pub["h"]), x=str(priv["x"]), m=str(m),
                   c_first=[str(c1[0]), str(c1[1])], c_second=[str(c2[0]), str(c2[1])],
                   decrypted=dec, ok=dec == msg, different=c1 != c2)


@bp.post("/api/t4/mitm")
def t4_mitm():
    ca_key = ks.generate_rsa(2048)
    ca_cert = certs.create_ca(ca_key)
    ayesha, intruder = ks.generate_rsa(2048), ks.generate_rsa(2048)
    secret = symmetric.generate_key()
    stolen = pubkey.rsa_oaep_decrypt(intruder, pubkey.rsa_oaep_encrypt(intruder.public_key(), secret))
    bob_cert = certs.issue_certificate(ca_key, ca_cert, "ayesha", ayesha.public_key())
    fake = certs.self_signed_certificate(intruder, "ayesha")
    mal_cert = certs.issue_certificate(ca_key, ca_cert, "intruder", intruder.public_key())

    def chk(c):
        v, checks = certs.verify_certificate(c, ca_cert, "ayesha")
        return {"valid": v, "checks": [{"name": n, "ok": p, "detail": dt_} for n, p, dt_ in checks]}

    return jsonify(unprotected={"stolen": stolen == secret, "file_key": secret.hex()},
                   genuine=chk(bob_cert), forged=chk(fake), mallory_real=chk(mal_cert))


# ======================================================================= TASK 5
@bp.post("/api/t5")
def t5():
    d = body()
    curve = d.get("curve", "x25519")
    info = str(d.get("info", "SSP-1|file-key|hamza->ayesha"))[:200].encode()
    message = str(d.get("message", "Quarterly report attached."))[:500].encode()
    if curve == "p256":
        a, A = ecc.p256_keypair(); b, B = ecc.p256_keypair(); e, _ = ecc.p256_keypair()
        sa, sb, se = ecc.p256_shared(a, B), ecc.p256_shared(b, A), ecc.p256_shared(e, B)
        from cryptography.hazmat.primitives import serialization as s
        enc = lambda k: k.public_bytes(s.Encoding.X962, s.PublicFormat.CompressedPoint).hex()
        pa, pb = enc(A), enc(B)
    else:
        a, A = ecc.x25519_keypair(); b, B = ecc.x25519_keypair(); e, _ = ecc.x25519_keypair()
        sa, sb, se = ecc.x25519_shared(a, B), ecc.x25519_shared(b, A), ecc.x25519_shared(e, B)
        pa, pb = ks.raw_public(A).hex(), ks.raw_public(B).hex()
    import os
    salt = os.urandom(16)
    ka, kb, ke = (ecc.hkdf_sha256(s_, salt, info) for s_ in (sa, sb, se))
    nonce, ct = symmetric.aead_encrypt(symmetric.AES_GCM, ka, message)
    pt = symmetric.aead_decrypt(symmetric.AES_GCM, kb, nonce, ct)
    t = time.perf_counter(); r = ks.generate_rsa(3072); rsa_ms = (time.perf_counter() - t) * 1000
    t = time.perf_counter(); ecc.x25519_keypair(); ecc_ms = (time.perf_counter() - t) * 1000
    return jsonify(curve="X25519 (Curve25519)" if curve != "p256" else "NIST P-256",
                   alice_pub=pa, bob_pub=pb, shared_alice=sa.hex(), shared_bob=sb.hex(), shared_equal=sa == sb,
                   salt=salt.hex(), info=info.decode(), key_alice=ka.hex(), key_bob=kb.hex(), key_equal=ka == kb,
                   eve_key=ke.hex(), eve_different=ke != ka, ciphertext=ct.hex()[:96],
                   decrypted=pt.decode(errors="replace"),
                   table=[list(r_) for r_ in ecc.KEY_SIZE_TABLE],
                   measured={"rsa_ms": round(rsa_ms, 1), "ecc_ms": round(ecc_ms, 3),
                             "rsa_pub_bytes": r.key_size // 8, "ecc_pub_bytes": 32})


# ======================================================================= TASK 6
@bp.post("/api/t6/sign")
def t6_sign():
    data, name = _input_bytes()
    alg = (request.form.get("alg") if request.form else None) or body().get("alg", "rsa")
    tampered_txt = (request.form.get("tampered") if request.form else None)
    tampered = tampered_txt.encode() if tampered_txt else data + b" "
    if alg == "ed25519":
        k = ks.generate_ed25519()
        sig = signatures.ed25519_sign(k, data)
        ver = lambda s, m: signatures.ed25519_verify(k.public_key(), s, m)
        pub = ks.raw_public(k.public_key()).hex()
        label = "Ed25519"
    else:
        k = ks.generate_rsa(2048)
        sig = signatures.rsa_pss_sign(k, data)
        ver = lambda s, m: signatures.rsa_pss_verify(k.public_key(), s, m)
        pub = hex(k.public_key().public_numbers().n)[:80] + "..."
        label = "RSA-PSS (SHA-256, 2048-bit)"
    bad = bytearray(sig); bad[3] ^= 0xFF
    other = ks.generate_ed25519() if alg == "ed25519" else ks.generate_rsa(2048)
    other_ok = (signatures.ed25519_verify(other.public_key(), sig, data) if alg == "ed25519"
                else signatures.rsa_pss_verify(other.public_key(), sig, data))
    return jsonify(alg=label, file=name, sha256=hashing.sha256_bytes(data), public_key=pub,
                   signature=sig.hex(), sig_bytes=len(sig),
                   results=[{"test": "Original data + correct public key", "valid": ver(sig, data)},
                            {"test": "Modified data", "valid": ver(sig, tampered)},
                            {"test": "Corrupted signature", "valid": ver(bytes(bad), data)},
                            {"test": "Someone else's public key", "valid": other_ok}])


@bp.post("/api/t6/cert")
def t6_cert():
    d = body()
    name = "".join(ch for ch in str(d.get("name", "hamza")) if ch.isalnum())[:30] or "hamza"
    scenario = d.get("scenario", "valid")
    ca_key = ks.generate_rsa(2048)
    ca = certs.create_ca(ca_key)
    user_key = ks.generate_rsa(2048)
    expected = name
    if scenario == "expired":
        c = certs.issue_certificate(ca_key, ca, name, user_key.public_key(), days=30,
                                    not_before=dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=60))
    elif scenario == "rogue":
        rk = ks.generate_rsa(2048)
        c = certs.issue_certificate(rk, certs.create_ca(rk), name, user_key.public_key())
    elif scenario == "selfsigned":
        c = certs.self_signed_certificate(user_key, name)
    elif scenario == "wrong_identity":
        c = certs.issue_certificate(ca_key, ca, "intruder", user_key.public_key())
    else:
        c = certs.issue_certificate(ca_key, ca, name, user_key.public_key())
    v, checks = certs.verify_certificate(c, ca, expected)
    return jsonify(valid=v, expected=expected, subject=c.subject.rfc4514_string(),
                   issuer=c.issuer.rfc4514_string(), serial=hex(c.serial_number),
                   not_before=f"{c.not_valid_before_utc:%Y-%m-%d %H:%M} UTC",
                   not_after=f"{c.not_valid_after_utc:%Y-%m-%d %H:%M} UTC",
                   key=certs.key_description(c), fingerprint=certs.fingerprint(c),
                   ca_subject=ca.subject.rfc4514_string(), pem=certs.to_pem(c).decode(),
                   checks=[{"name": n, "ok": p, "detail": x} for n, p, x in checks])


# ======================================================================= TASK 7
def _chain_from(blocks):
    c = blockchain.AuditChain(None, difficulty=3)
    if blocks:
        c.blocks = blocks
    return c


@bp.post("/api/t7/new")
def t7_new():
    return jsonify(blocks=_chain_from(None).blocks)


@bp.post("/api/t7/add")
def t7_add():
    d = body()
    c = _chain_from(d.get("blocks"))
    if len(c.blocks) >= 30:
        return err("chain limited to 30 blocks in the demo")
    ev = d.get("event", {})
    file_name = str(ev.get("file_name", "file.txt"))[:60]
    event = {"type": "FILE_SHARED", "sender": str(ev.get("sender", "hamza"))[:20],
             "receiver": str(ev.get("receiver", "ayesha"))[:20], "file_name": file_name,
             "file_sha256": hashing.sha256_bytes(str(ev.get("content", file_name)).encode())}
    t = time.perf_counter()
    b = c.add_event(event)
    return jsonify(blocks=c.blocks, mined_ms=round((time.perf_counter() - t) * 1000, 1), nonce=b["nonce"])


@bp.post("/api/t7/validate")
def t7_validate():
    c = _chain_from(body().get("blocks"))
    v, problems = c.validate()
    recomputed = [blockchain.compute_hash(b) for b in c.blocks]
    return jsonify(valid=v, problems=problems, recomputed=recomputed)


@bp.post("/api/t7/remine")
def t7_remine():
    d = body()
    c = _chain_from(d.get("blocks"))
    i = int(d.get("index", 1))
    if 0 <= i < len(c.blocks):
        blockchain.mine(c.blocks[i], c.difficulty)
    return jsonify(blocks=c.blocks)


# ======================================================================= TASK 8
@bp.post("/api/t8")
def t8():
    d = body()
    op = d.get("op")
    try:
        if op == "gcd":
            a, b = int(d["a"]), int(d["b"])
            tr = []
            g = cm.gcd(a, b, tr)
            g2, x, y = cm.egcd(a, b)
            return jsonify(result=g, steps=tr, extra=f"Extended Euclid: {a}·({x}) + {b}·({y}) = {g2}")
        if op == "inverse":
            a, m = int(d["a"]), int(d["m"])
            try:
                inv = cm.modinv(a, m)
                return jsonify(result=inv, steps=[f"gcd({a}, {m}) = 1, so the inverse exists",
                                                  f"{a} × {inv} mod {m} = {a * inv % m}"])
            except ValueError as e:
                return jsonify(result="does not exist", steps=[str(e)])
        if op == "modpow":
            b, e, m = int(d["b"]), int(d["e"]), int(d["m"])
            if e.bit_length() > 64:
                return err("keep the exponent below 2^64 so the steps fit on screen")
            tr = []
            r = cm.modpow(b, e, m, tr)
            return jsonify(result=r, steps=[f"exponent {e} = {bin(e)[2:]} (binary)"] + tr,
                           extra=f"Python pow() gives {pow(b, e, m)}")
        if op == "prime":
            n = int(d["n"])
            if n.bit_length() > 4096:
                return err("number too large")
            pr = cm.is_probable_prime(n)
            small = [p for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37) if n % p == 0 and n != p]
            return jsonify(result="probably prime" if pr else "composite",
                           steps=[f"Miller-Rabin with 40 random bases: {'passed' if pr else 'failed'}"]
                           + ([f"divisible by {small[0]}"] if small else []))
        if op == "gf256":
            a, b = int(str(d["a"]), 16), int(str(d["b"]), 16)
            if not (0 <= a < 256 and 0 <= b < 256):
                return err("use bytes 00-FF")
            return jsonify(result=f"{{{cm.gf256_mul(a, b):02x}}}",
                           steps=[f"{{{a:02x}}} + {{{b:02x}}} = {{{cm.gf256_add(a, b):02x}}} (addition is XOR)",
                                  f"{{{a:02x}}} × {{{b:02x}}} = {{{cm.gf256_mul(a, b):02x}}} mod x^8+x^4+x^3+x+1",
                                  f"inverse of {{{a:02x}}} = {{{cm.gf256_inv(a):02x}}}"])
        if op == "gfp":
            p = int(d["p"])
            if not (2 <= p <= 23 and cm.is_probable_prime(p)):
                return err("choose a prime p between 2 and 23")
            _, mul, inv = cm.gfp_tables(p)
            return jsonify(result=f"GF({p})", table=mul,
                           steps=[", ".join(f"{a}⁻¹={b}" for a, b in inv.items())])
        if op == "curve":
            k = int(d.get("k", 5))
            E = cm.ToyCurve(2, 2, 17)
            P = (5, 1)
            pts = [E.mul(i, P) for i in range(1, min(max(k, 1), 19) + 1)]
            return jsonify(result=str(E.mul(k, P) or "point at infinity (O)"),
                           steps=[f"{i}P = {pt if pt else 'O'}" for i, pt in enumerate(pts, 1)],
                           extra="Curve y² = x³ + 2x + 2 over GF(17), P = (5, 1), order 19")
    except (KeyError, ValueError) as e:
        return err(f"invalid input: {e}")
    return err("unknown operation")


# ============================================================= SECURE SHARE
ATTACKS = ["none", "flip_ciphertext", "change_header", "corrupt_signature", "wrong_key",
           "forged_certificate", "wrong_receiver", "mitm_fake_receiver_cert"]


def _steps(lines):
    out = []
    for l in lines:
        s = l.strip()
        if not s:
            continue
        status = "pass" if s.startswith("[PASS]") else "fail" if s.startswith("[FAIL]") else "info"
        out.append({"status": status, "text": s.replace("[PASS] ", "").replace("[FAIL] ", "")})
    return out


def secure_share(lock, passphrase, ensure_pki):
    data, name = _input_bytes()
    form = request.form
    cipher = symmetric.CIPHERS[int(form.get("cipher", 0)) % 2]
    transport = workflow.TRANSPORTS[int(form.get("transport", 0)) % 2]
    attack = form.get("attack", "none")
    if attack not in ATTACKS:
        return err("unknown attack")
    if not data:
        return err("type a message or choose a file")
    with lock:
        ensure_pki()
        up = Path(ks.BASE) / "uploads"; up.mkdir(parents=True, exist_ok=True)
        path = up / name
        path.write_bytes(data)
        chain = blockchain.AuditChain(ks.AUDIT_FILE)
        sender, receiver = [], []

        if attack == "mitm_fake_receiver_cert":
            intruder = ks.generate_rsa(2048)
            fake = certs.self_signed_certificate(intruder, "ayesha")
            v, checks = certs.verify_certificate(fake, pki.load_ca_cert(), "ayesha")
            sender.append({"status": "info", "text": "Intruder intercepts the directory and hands hamza a "
                                                     "certificate for 'ayesha' that contains INTRUDER's public key"})
            for n, p, x in checks:
                sender.append({"status": "pass" if p else "fail", "text": f"{n}: {x}"})
            sender.append({"status": "fail", "text": "Receiver certificate invalid, so hamza REFUSES to send. "
                                                     "The man-in-the-middle attack is blocked."})
            return jsonify(accepted=False, blocked_at="sender", sender=sender, receiver=[],
                           attack=attack, chain_tail=chain.blocks[-3:])

        pkg = workflow.send_file("hamza", "ayesha", path, passphrase, cipher, transport, chain,
                                 log=lambda s: sender.append(s))
        p = json.loads(Path(pkg).read_text())
        attack_note = None
        override = None
        who = "ayesha"
        if attack == "flip_ciphertext":
            b = bytearray(b64d(p["ciphertext"])); b[len(b) // 2] ^= 1; p["ciphertext"] = b64e(bytes(b))
            attack_note = "Attacker flipped 1 bit of the encrypted file in transit"
        elif attack == "change_header":
            p["header"]["file_name"] = "invoice_PAID.txt"
            attack_note = "Attacker renamed the file in the package header to invoice_PAID.txt"
        elif attack == "corrupt_signature":
            s = bytearray(b64d(p["signature"]["value"])); s[0] ^= 0xFF; p["signature"]["value"] = b64e(bytes(s))
            attack_note = "Attacker corrupted the digital signature"
        elif attack == "forged_certificate":
            m = ks.generate_rsa(2048)
            p["signature"]["value"] = b64e(signatures.rsa_pss_sign(
                m, workflow.signed_data(p["header"], b64d(p["ciphertext"]))))
            p["sender_certificate"] = certs.to_pem(certs.self_signed_certificate(m, "hamza")).decode()
            attack_note = "Intruder re-signed the package with their own key and a home-made 'hamza' certificate"
        elif attack == "wrong_key":
            override = ks.generate_rsa(2048) if transport == workflow.RSA_OAEP else ks.generate_x25519()
            attack_note = "Receiver tries to decrypt with a private key that is NOT ayesha's"
        elif attack == "wrong_receiver":
            who = "hamza"
            attack_note = "The package is opened by hamza instead of the intended receiver ayesha"
        Path(pkg).write_text(json.dumps(p, indent=2))
        res = workflow.receive_package(who, pkg, passphrase, chain, log=lambda s: receiver.append(s),
                                       override_private_key=override)
        out = Path(res["output"]).read_bytes() if res["ok"] else None
        preview = dict(p)
        preview["ciphertext"] = p["ciphertext"][:80] + "..."
        preview["signature"] = {"algorithm": p["signature"]["algorithm"], "value": p["signature"]["value"][:60] + "..."}
        preview["sender_certificate"] = p["sender_certificate"][:90] + "..."
        return jsonify(accepted=res["ok"], attack=attack, attack_note=attack_note,
                       sender=_steps(sender), receiver=_steps(receiver), package=preview,
                       plaintext=_preview(out) if out is not None else None,
                       identical=out == data if out is not None else False,
                       chain_tail=chain.blocks[-3:], chain_len=len(chain))
