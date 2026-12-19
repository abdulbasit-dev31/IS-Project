"""Demonstrations for Tasks 1-8. Each function prints its own evidence.

`ask` returns the default when running non-interactively (python main.py --demo ...).
"""
import json
import os
import time
from pathlib import Path

from cryptography.exceptions import InvalidTag

from . import (blockchain, certificates as certs, classical, crypto_math as cm, ecc,
               elgamal_edu, hashing, keystore as ks, pki, pubkey, signatures, symmetric, workflow)
from .ui import banner, section, kv, ok, fail, info, note, result, short, bold

INTERACTIVE = {"on": False}
ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"


def ask(prompt, default):
    if not INTERACTIVE["on"]:
        return default
    v = input(f"  {prompt} [{default}]: ").strip()
    return v or default


def choose_file():
    files = sorted((p for p in SAMPLES.iterdir() if p.is_file()),
                   key=lambda p: (p.name != "project_report.txt", p.name))
    if not INTERACTIVE["on"]:
        return files[0]
    print("  Sample files:")
    for i, f in enumerate(files, 1):
        print(f"   {i}. {f.name} ({f.stat().st_size} bytes)")
    v = input("  Choose number or type a path [1]: ").strip() or "1"
    p = files[int(v) - 1] if v.isdigit() and 0 < int(v) <= len(files) else Path(v).expanduser()
    if not p.is_file():
        raise FileNotFoundError(p)
    return p


def ensure_pki(passphrase):
    if not pki.pki_exists():
        section("No PKI found - creating test CA and users hamza, ayesha")
        pki.setup_pki(passphrase)


# =============================================================== TASK 1
def task1_classical():
    banner("TASK 1 - Classical Ciphers (educational only)")
    text = ask("Plaintext", "Meet me at the library at 5 PM")
    shift = int(ask("Caesar shift (1-25)", "3"))
    section("Caesar cipher   C = (P + k) mod 26")
    c = classical.caesar_encrypt(text, shift)
    d = classical.caesar_decrypt(c, shift)
    kv("Original text", text); kv("Shift k", shift); kv("Encrypted text", c); kv("Decrypted text", d)
    result(d == text, "Decrypted text equals original", "Mismatch")
    section("Weakness: brute force over all 25 keys")
    for k, cand in classical.caesar_brute_force(c)[:6]:
        info(f"k={k:>2}: {cand}" + (bold("   <-- readable!") if k == shift else ""))
    info("...  (only 25 keys - broken instantly)")

    key = ask("Vigenere key", "CRYPTO")
    section(f"Vigenere cipher   C_i = (P_i + K_(i mod {len(key)})) mod 26")
    c = classical.vigenere_encrypt(text, key)
    d = classical.vigenere_decrypt(c, key)
    kv("Original text", text); kv("Key", key); kv("Encrypted text", c); kv("Decrypted text", d)
    result(d == text, "Decrypted text equals original", "Mismatch")
    note("Frequency of top letters - plaintext vs Caesar vs Vigenere:")
    long = "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG AND THE SECRET MESSAGE IS SENT EVERY EVENING"
    info(f"plain   {classical.letter_frequencies(long)}")
    info(f"caesar  {classical.letter_frequencies(classical.caesar_encrypt(long, shift))}  (same pattern, shifted)")
    info(f"vigen.  {classical.letter_frequencies(classical.vigenere_encrypt(long, key))}  (pattern flattened)")
    note("Classical ciphers are NOT used to protect files in this system.")


# =============================================================== TASK 2
def task2_symmetric():
    banner("TASK 2 - File Encryption: Stream & Block Ciphers")
    path = choose_file()
    data = path.read_bytes()
    kv("Selected file", f"{path.name} ({len(data)} bytes)")
    kv("SHA-256", hashing.sha256_bytes(data))

    section("(a) Stream cipher: raw ChaCha20 = plaintext XOR keystream")
    key = symmetric.generate_key()
    nonce16 = (0).to_bytes(4, "little") + os.urandom(12)
    ks16 = symmetric.chacha20_keystream(key, nonce16, 16)
    ct = symmetric.chacha20_stream_xor(key, nonce16, data)
    kv("Key (os.urandom, 256b)", short(key, 8)); kv("Counter||nonce (128b)", nonce16.hex())
    kv("First 16 plaintext bytes", data[:16].hex()); kv("First 16 keystream bytes", ks16.hex())
    kv("First 16 ciphertext", ct[:16].hex())
    result(bytes(a ^ b for a, b in zip(data[:16], ks16)) == ct[:16],
           "ciphertext = plaintext XOR keystream", "XOR relation failed")
    result(symmetric.chacha20_stream_xor(key, nonce16, ct) == data,
           "Receiver XORs same keystream -> original recovered", "decrypt failed")
    flipped = bytearray(ct); flipped[0] ^= 0x01
    tampered = symmetric.chacha20_stream_xor(key, nonce16, bytes(flipped))
    fail(f"Bit-flip in ciphertext -> plaintext byte 0 silently changed "
         f"{data[0]:#04x} -> {tampered[0]:#04x} (NO integrity!)")
    note("That malleability is why files are protected with AEAD below (Poly1305 / GCM tag).")

    out_dir = ks.OUTBOX; out_dir.mkdir(parents=True, exist_ok=True)
    for alg in symmetric.CIPHERS:
        section(f"(b) {alg}  " + ("(block cipher, counter mode + GHASH)" if alg == symmetric.AES_GCM
                                  else "(stream cipher + Poly1305 MAC)"))
        key = symmetric.generate_key()
        aad = f"file={path.name}".encode()
        t = time.perf_counter()
        nonce, ct = symmetric.aead_encrypt(alg, key, data, aad)
        enc_ms = (time.perf_counter() - t) * 1000
        enc_file = out_dir / f"{path.name}.{alg.split('-')[0].lower()}.enc"
        enc_file.write_bytes(nonce + ct)
        kv("Key (fresh, 256-bit)", short(key, 8)); kv("Nonce (fresh, 96-bit)", nonce.hex())
        kv("Ciphertext", f"{short(ct[:-16], 12)}"); kv("Auth tag (128-bit)", ct[-16:].hex())
        kv("Encrypted file", f"{enc_file.name} ({len(nonce + ct)} bytes, {enc_ms:.2f} ms)")
        blob = enc_file.read_bytes()
        pt = symmetric.aead_decrypt(alg, key, blob[:12], blob[12:], aad)
        result(pt == data, "Receiver decrypted file == original (SHA-256 "
               + hashing.sha256_bytes(pt)[:16] + "...)", "decryption mismatch")
        # wrong key
        try:
            symmetric.aead_decrypt(alg, symmetric.generate_key(), nonce, ct, aad)
            fail("Wrong key accepted!")
        except InvalidTag:
            ok("Wrong key            -> InvalidTag, decryption refused")
        # modified ciphertext
        bad = bytearray(ct); bad[len(bad) // 2] ^= 0x01
        try:
            symmetric.aead_decrypt(alg, key, nonce, bytes(bad), aad)
            fail("Modified ciphertext accepted!")
        except InvalidTag:
            ok("1 bit flipped in data -> InvalidTag, decryption refused")
        try:
            symmetric.aead_decrypt(alg, key, nonce, ct, b"file=other.txt")
            fail("Modified AAD accepted!")
        except InvalidTag:
            ok("Modified header (AAD) -> InvalidTag, decryption refused")
        try:
            symmetric.aead_encrypt(alg, key, b"another file", aad, nonce)
            fail("Nonce reuse allowed!")
        except symmetric.NonceReuseError:
            ok("Re-using the same nonce with this key -> refused (NonceReuseError)")


# =============================================================== TASK 3
def task3_hash():
    banner("TASK 3 - SHA-256 Hash & Integrity Verification")
    path = choose_file()
    section("Sender side")
    h1 = hashing.sha256_file(path)
    kv("File", path.name); kv("SHA-256 (original)", h1)
    section("Receiver side - after decryption (unchanged file)")
    key = symmetric.generate_key()
    n, ct = symmetric.aead_encrypt(symmetric.AES_GCM, key, path.read_bytes())
    received = symmetric.aead_decrypt(symmetric.AES_GCM, key, n, ct)
    h2 = hashing.sha256_bytes(received)
    kv("SHA-256 (recomputed)", h2)
    result(hashing.hashes_match(h1, h2), "Integrity result: MATCH - file unchanged",
           "Integrity result: MISMATCH")
    section("Receiver side - file altered by one character")
    altered = bytearray(received); altered[10] = (altered[10] + 1) % 256
    h3 = hashing.sha256_bytes(bytes(altered))
    kv("SHA-256 (altered file)", h3)
    m = hashing.hashes_match(h1, h3)
    if m:
        fail("unexpected match")
    else:
        fail("Integrity result: MISMATCH - file was modified")
        ok("Modification detected correctly")
    section("Avalanche effect (1 input bit flipped)")
    a, b, diff = hashing.avalanche_demo(path.read_bytes())
    kv("H(m)", a); kv("H(m with 1 bit flipped)", b)
    kv("Output bits changed", f"{diff}/256 ({diff / 2.56:.1f}%  ~ ideal 50%)")
    note("Hashes are compared with hmac.compare_digest (constant time).")


# =============================================================== TASK 4
def task4_public_key():
    banner("TASK 4 - Public-Key Cryptography & Key Distribution")
    section("(a) RSA key-pair generation (cryptography library)")
    t = time.perf_counter()
    priv = ks.generate_rsa(3072)
    ms = (time.perf_counter() - t) * 1000
    pub = priv.public_key()
    nums = pub.public_numbers()
    kv("Key size", f"{pub.key_size} bits (generated in {ms:.0f} ms)")
    kv("Public exponent e", nums.e)
    kv("Modulus n", f"{hex(nums.n)[:42]}...")
    kv("Private key storage", "PKCS#8 PEM, passphrase-encrypted (never hard-coded)")

    section("(b) RSA-OAEP(SHA-256) protects the symmetric file key")
    file_key = symmetric.generate_key()
    wrapped = pubkey.rsa_oaep_encrypt(pub, file_key)
    wrapped2 = pubkey.rsa_oaep_encrypt(pub, file_key)
    kv("AES-256 file key", file_key.hex())
    kv("Wrapped key (OAEP)", short(wrapped, 20))
    kv("Max OAEP plaintext", f"{pubkey.max_oaep_plaintext(pub)} bytes -> RSA wraps KEYS, AES encrypts FILES")
    result(wrapped != wrapped2, "OAEP is randomised: same key wraps to different ciphertexts",
           "OAEP deterministic?!")
    unwrapped = pubkey.rsa_oaep_decrypt(priv, wrapped)
    result(unwrapped == file_key, "Receiver unwrapped key with private key == original key", "mismatch")
    try:
        pubkey.rsa_oaep_decrypt(ks.generate_rsa(2048 if False else 3072), wrapped)
        fail("wrong private key accepted")
    except ValueError:
        ok("Wrong private key -> OAEP decryption error (key not recovered)")

    section("(c) Hand-worked textbook RSA (educational, tiny primes)")
    k = cm.toy_rsa()
    kv("p, q", f"{k['p']}, {k['q']}"); kv("n = p*q", k["n"]); kv("phi(n) = (p-1)(q-1)", k["phi"])
    kv("e (gcd(e,phi)=1)", f"{k['e']}  (gcd = {cm.gcd(k['e'], k['phi'])})")
    kv("d = e^-1 mod phi", f"{k['d']}  (check e*d mod phi = {k['e'] * k['d'] % k['phi']})")
    m = 65
    c = cm.toy_rsa_encrypt(m, k)
    kv("Encrypt m=65", f"c = 65^17 mod 3233 = {c}")
    kv("Decrypt", f"m = {c}^{k['d']} mod 3233 = {cm.toy_rsa_decrypt(c, k)}  (CRT: {cm.rsa_crt_decrypt(c, k)})")

    section("(d) Educational ElGamal over Z_p* (safe prime)")
    epub, epriv = elgamal_edu.keygen(bits=128)
    kv("Safe prime p (128-bit)", epub["p"]); kv("Generator g", epub["g"])
    kv("Private x", "(random, kept secret)"); kv("Public h = g^x mod p", epub["h"])
    msg = "HELLO AYESHA"
    mi = elgamal_edu.int_from_text(msg)
    c1 = elgamal_edu.encrypt(mi, epub)
    c2 = elgamal_edu.encrypt(mi, epub)
    kv("Message", f"'{msg}' -> m = {mi}")
    kv("Ciphertext #1 (c1,c2)", f"({c1[0]}, {c1[1]})")
    kv("Ciphertext #2 (c1,c2)", f"({c2[0]}, {c2[1]})")
    dec = elgamal_edu.text_from_int(elgamal_edu.decrypt(c1, epriv))
    result(dec == msg, f"Decrypted: '{dec}'", "ElGamal decryption failed")
    result(c1 != c2, "Probabilistic: same message -> different ciphertexts (fresh k)", "")
    info("RSA vs ElGamal: RSA security = factoring n; ElGamal = discrete log in Z_p*.")
    info("ElGamal ciphertext is 2x the modulus size and randomised by design;")
    info("RSA needs OAEP padding for randomisation. Both: use only to protect KEYS.")

    key_distribution_mitm()


def key_distribution_mitm():
    section("(e) Key-distribution problem: man-in-the-middle attack")
    pw = os.urandom(16).hex().encode()                  # throw-away demo passphrase
    ca_key = ks.generate_rsa(2048)
    ca_cert = certs.create_ca(ca_key, cn=certs.CA_CN)
    ayesha = ks.generate_rsa(2048)
    intruder = ks.generate_rsa(2048)
    info("Scenario: Hamza asks the network for Ayesha's public key. Intruder intercepts")
    info("the reply and substitutes HER OWN public key.")
    print()
    info(bold("Without authentication (raw public keys):"))
    received_pub = intruder.public_key()                 # substituted
    secret = symmetric.generate_key()
    wrapped = pubkey.rsa_oaep_encrypt(received_pub, secret)
    stolen = pubkey.rsa_oaep_decrypt(intruder, wrapped)
    fail(f"Hamza wrapped the file key for 'Ayesha' -> Intruder decrypts it: {stolen == secret}")
    fail("Intruder re-wraps it with Ayesha's real key; nobody notices the interception.")
    print()
    info(bold("With authenticated public keys (CA-signed X.509 certificates):"))
    bob_cert = certs.issue_certificate(ca_key, ca_cert, "ayesha", ayesha.public_key())
    fake = certs.self_signed_certificate(intruder, "ayesha")
    valid, checks = certs.verify_certificate(bob_cert, ca_cert, expected_cn="ayesha")
    result(valid, "Ayesha's genuine certificate verifies (CA signature, validity, CN=ayesha)", "")
    valid, checks = certs.verify_certificate(fake, ca_cert, expected_cn="ayesha")
    bad = next(c for c in checks if not c[1])
    result(not valid, f"Intruder's forged 'ayesha' certificate REJECTED: {bad[0]} failed",
           "forged certificate accepted!")
    mal_cert = certs.issue_certificate(ca_key, ca_cert, "intruder", intruder.public_key())
    valid, checks = certs.verify_certificate(mal_cert, ca_cert, expected_cn="ayesha")
    result(not valid, "Intruder's real certificate (CN=intruder) REJECTED: identity != ayesha", "")
    note("Intruder cannot forge the CA's signature, so substitution is detected and Hamza")
    note("refuses to send. Residual risk: the CA root itself must be obtained securely.")
    del pw


# =============================================================== TASK 5
def task5_ecc():
    banner("TASK 5 - Elliptic Curve Cryptography: ECDH + HKDF")
    section("(a) X25519 ECDH key agreement (Curve25519)")
    a_priv, a_pub = ecc.x25519_keypair()
    b_priv, b_pub = ecc.x25519_keypair()
    kv("Hamza public (32 B)", ks.raw_public(a_pub).hex())
    kv("Ayesha public   (32 B)", ks.raw_public(b_pub).hex())
    s_a = ecc.x25519_shared(a_priv, b_pub)
    s_b = ecc.x25519_shared(b_priv, a_pub)
    kv("Hamza computes a*B", s_a.hex()); kv("Ayesha computes   b*A", s_b.hex())
    result(s_a == s_b, "Shared secrets are identical (never transmitted)", "secrets differ")

    section("(b) HKDF-SHA256 derives the symmetric key")
    salt = os.urandom(16); info_ = b"SSP-1|file-key|hamza->ayesha"
    k_a = ecc.hkdf_sha256(s_a, salt, info_); k_b = ecc.hkdf_sha256(s_b, salt, info_)
    kv("Salt (random)", salt.hex()); kv("Info (context)", info_.decode())
    kv("Derived AES-256 key", k_a.hex())
    result(k_a == k_b, "Both sides derived the same 256-bit key", "")
    n, ct = symmetric.aead_encrypt(symmetric.AES_GCM, k_a, b"Quarterly report attached.")
    pt = symmetric.aead_decrypt(symmetric.AES_GCM, k_b, n, ct)
    result(pt == b"Quarterly report attached.",
           f"Message encrypted by Hamza with derived key decrypted by Ayesha: '{pt.decode()}'", "")
    eve_priv, _ = ecc.x25519_keypair()
    k_e = ecc.hkdf_sha256(ecc.x25519_shared(eve_priv, b_pub), salt, info_)
    result(k_e != k_a, "Eve (different private key) derives a different key", "")

    section("(c) NIST P-256 ECDH (for comparison)")
    pa, PA = ecc.p256_keypair(); pb, PB = ecc.p256_keypair()
    result(ecc.p256_shared(pa, PB) == ecc.p256_shared(pb, PA),
           "P-256 ECDH shared secrets equal", "")

    section("(d) ECC vs RSA - key size & typical use")
    info(f"{'Security':>9} | {'Symmetric':<9} | {'RSA modulus':>11} | {'ECC key':>8}")
    info("-" * 48)
    for bits, sym, rsa_bits, ecc_bits in ecc.KEY_SIZE_TABLE:
        info(f"{bits:>6} b  | {sym:<9} | {rsa_bits:>8} b  | {ecc_bits:>8}")
    note("Source: NIST SP 800-57 Part 1 Rev. 5, Table 2.")
    t = time.perf_counter(); r = ks.generate_rsa(3072); rsa_ms = (time.perf_counter() - t) * 1000
    t = time.perf_counter(); x = ecc.x25519_keypair()[0]; ecc_ms = (time.perf_counter() - t) * 1000
    rsa_pub = len(ks.public_pem(r.public_key())); x_pub = len(ks.raw_public(x.public_key()))
    info("")
    info(f"Measured here:  RSA-3072 keygen {rsa_ms:8.1f} ms, public key {r.key_size // 8} B modulus "
         f"({rsa_pub} B PEM)")
    info(f"                X25519   keygen {ecc_ms:8.3f} ms, public key {x_pub} B")
    info("Typical use: RSA -> key transport (OAEP), signatures (PSS), legacy PKI.")
    info("             ECC -> key agreement (ECDH in TLS 1.3/Signal), signatures (Ed25519/ECDSA),")
    info("             mobile/IoT where small keys and fast operations matter.")


# =============================================================== TASK 6
def task6_signatures():
    banner("TASK 6 - Digital Signatures & Public-Key Certificates")
    path = choose_file()
    data = path.read_bytes()
    digest = hashing.sha256_bytes(data)
    kv("File", path.name); kv("SHA-256", digest)

    section("(a) RSA-PSS (SHA-256, MGF1) signature")
    priv = ks.generate_rsa()
    sig = signatures.rsa_pss_sign(priv, data)
    kv("Signature", short(sig, 24))
    result(signatures.rsa_pss_verify(priv.public_key(), sig, data),
           "Signature VALID with signer's public key", "")
    altered = data + b" "
    result(not signatures.rsa_pss_verify(priv.public_key(), sig, altered),
           "Modified file (1 byte appended) -> signature INVALID", "")
    bad = bytearray(sig); bad[5] ^= 0xFF
    result(not signatures.rsa_pss_verify(priv.public_key(), bytes(bad), data),
           "Corrupted signature -> INVALID", "")
    result(not signatures.rsa_pss_verify(ks.generate_rsa().public_key(), sig, data),
           "Different public key -> INVALID", "")

    section("(b) Ed25519 signature")
    ed = ks.generate_ed25519()
    s2 = signatures.ed25519_sign(ed, data)
    kv("Signature (64 B)", short(s2, 24))
    result(signatures.ed25519_verify(ed.public_key(), s2, data), "Ed25519 signature VALID", "")
    result(not signatures.ed25519_verify(ed.public_key(), s2, altered),
           "Modified file -> Ed25519 signature INVALID", "")

    section("(c) X.509 certificate binding identity <-> public key")
    pw = ks.get_passphrase()
    ensure_pki(pw)
    ca = pki.load_ca_cert()
    for user in ("hamza", "ayesha"):
        cert = pki.load_cert(user, "rsa")
        kv(f"{user}: subject", cert.subject.rfc4514_string())
        kv("  issuer", cert.issuer.rfc4514_string())
        kv("  public key / serial", f"{certs.key_description(cert)} / {hex(cert.serial_number)[:18]}...")
        valid, checks = certs.verify_certificate(cert, ca, expected_cn=user)
        for n, p, d in checks:
            result(p, f"  {n}: {d}", f"  {n}: {d}")
    section("(d) Invalid certificates are rejected")
    import datetime as dt
    ca_key = ks.load_private_key(ks.CA_KEY_PATH, pw)
    expired = certs.issue_certificate(ca_key, ca, "hamza", priv.public_key(), days=30,
                                      not_before=dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=60))
    v, ch = certs.verify_certificate(expired, ca, "hamza")
    result(not v, "Expired certificate REJECTED (" + next(c[2] for c in ch if not c[1]) + ")", "")
    rogue_ca = ks.generate_rsa(2048)
    forged = certs.issue_certificate(rogue_ca, certs.create_ca(rogue_ca), "hamza", priv.public_key())
    v, ch = certs.verify_certificate(forged, ca, "hamza")
    result(not v, "Certificate from untrusted (rogue) CA REJECTED", "")
    v, ch = certs.verify_certificate(pki.load_cert("ayesha", "rsa"), ca, "hamza")
    result(not v, "Ayesha's certificate presented as 'hamza' REJECTED (identity mismatch)", "")

    section("(e) Sign with certified private key, verify with certificate's public key")
    a_priv = pki.load_private("hamza", "rsa", pw)
    sig = signatures.rsa_pss_sign(a_priv, data)
    acert = pki.load_cert("hamza", "rsa")
    good = certs.verify_certificate(acert, ca, "hamza")[0] and \
        signatures.rsa_pss_verify(acert.public_key(), sig, data)
    result(good, "Certificate valid AND signature valid -> file really comes from hamza", "")


# =============================================================== TASK 7
def task7_blockchain(path=None):
    banner("TASK 7 - Blockchain-Based Audit Record")
    import tempfile
    tmp = Path(path) if path else Path(tempfile.mkdtemp()) / "demo_chain.json"
    chain = blockchain.AuditChain(tmp)
    events = [("hamza", "ayesha", "project_report.txt"), ("ayesha", "hamza", "budget.csv"),
              ("hamza", "ayesha", "design.pdf")]
    for s, r, f in events:
        chain.add_event({"type": "FILE_SHARED", "sender": s, "receiver": r, "file_name": f,
                         "file_sha256": hashing.sha256_bytes(f.encode())})
    section(f"Chain with {len(chain)} blocks (PoW difficulty {chain.difficulty})")
    for b in chain.blocks:
        e = b["event"]
        desc = e["type"] if e["type"] == "GENESIS" else f"{e['sender']} -> {e['receiver']}: {e['file_name']}"
        info(f"#{b['index']} {desc}")
        info(f"    prev_hash: {b['previous_hash'][:40]}...")
        info(f"    hash     : {b['hash'][:40]}...  nonce={b['nonce']}")
    v, probs = chain.validate()
    result(v, "Chain validation: VALID (all hashes and links correct)", probs[0] if probs else "")

    section("Attack 1: change receiver of block #1 from ayesha to intruder")
    saved = json.loads(json.dumps(chain.blocks))
    chain.blocks[1]["event"]["receiver"] = "intruder"
    v, probs = chain.validate()
    result(not v, "Chain validation: INVALID - tampering detected", "tampering NOT detected")
    for p in probs:
        info("  -> " + p)

    section("Attack 2: attacker also recomputes block #1 hash")
    chain.blocks[1] = blockchain.mine(chain.blocks[1], chain.difficulty)
    v, probs = chain.validate()
    result(not v, "Still INVALID - block #2's previous_hash no longer matches", "not detected")
    for p in probs:
        info("  -> " + p)
    note("To hide the change the attacker must re-mine EVERY later block; keeping a copy of")
    note("the latest hash elsewhere (or distributing the chain) makes that detectable too.")
    chain.blocks = saved
    result(chain.validate()[0], "Original chain restored -> VALID again", "")
    return chain


# =============================================================== TASK 8
def task8_math():
    banner("TASK 8 - Cryptographic Mathematics")
    section("(a) GCD - Euclidean algorithm  gcd(a,b) = gcd(b, a mod b)")
    tr = []
    g = cm.gcd(3120, 17, tr)
    for s in tr:
        info(s)
    kv("gcd(3120, 17)", f"{g}  -> 17 is a valid RSA exponent for phi=3120")
    tr = []
    kv("gcd(1071, 462)", f"{cm.gcd(1071, 462, tr)}  ({' ; '.join(tr)})")

    section("(b) Extended Euclid & modular inverse")
    g, x, y = cm.egcd(17, 3120)
    kv("egcd(17, 3120)", f"g={g}, x={x}, y={y}   (17*{x} + 3120*{y} = {17 * x + 3120 * y})")
    kv("17^-1 mod 3120", f"{cm.modinv(17, 3120)}  (check 17*2753 mod 3120 = {17 * 2753 % 3120})")
    try:
        cm.modinv(6, 9)
    except ValueError as e:
        kv("6^-1 mod 9", f"does not exist: {e}")

    section("(c) Modular exponentiation - square-and-multiply")
    tr = []
    r = cm.modpow(65, 17, 3233, tr)
    info("65^17 mod 3233,  17 = 10001b")
    for s in tr:
        info("  " + s)
    kv("Result", f"{r}  (Python pow: {pow(65, 17, 3233)})")
    info("Only ~log2(e) squarings: a 3072-bit exponent needs ~3072 steps, not 2^3072.")

    section("(d) Fermat / Euler & primality (Miller-Rabin)")
    kv("Fermat: 3^(101-1) mod 101", cm.modpow(3, 100, 101))
    kv("Miller-Rabin(561)", f"{cm.is_probable_prime(561)}  (561 = 3*11*17, a Carmichael number)")
    kv("Miller-Rabin(2^127-1)", cm.is_probable_prime(2 ** 127 - 1))
    p = cm.random_prime(256)
    kv("Random 256-bit prime", f"{str(p)[:40]}...")

    section("(e) Finite field GF(7): every non-zero element has an inverse")
    _, mul, inv = cm.gfp_tables(7)
    info("  x |" + "".join(f"{b:>3}" for b in range(7)))
    info("  --+" + "-" * 21)
    for a in range(7):
        info(f"  {a} |" + "".join(f"{v:>3}" for v in mul[a]))
    kv("Inverses mod 7", ", ".join(f"{a}^-1={b}" for a, b in inv.items()))

    section("(f) Binary field GF(2^8) - the field AES works in")
    kv("Polynomial", "x^8 + x^4 + x^3 + x + 1  (0x11B)")
    kv("{57} + {83}", f"{{{cm.gf256_add(0x57, 0x83):02x}}}  (addition = XOR)")
    kv("{57} x {83}", f"{{{cm.gf256_mul(0x57, 0x83):02x}}}  (FIPS-197 example = {{c1}})")
    inv53 = cm.gf256_inv(0x53)
    kv("{53}^-1", f"{{{inv53:02x}}}  (check {{53}} x {{{inv53:02x}}} = {{{cm.gf256_mul(0x53, inv53):02x}}})")
    info("Used in AES S-box (inverse) and MixColumns (multiply by {02},{03}); GHASH in GCM")
    info("uses GF(2^128); Poly1305 uses the prime field GF(2^130 - 5).")

    section("(g) Elliptic curve over GF(17):  y^2 = x^3 + 2x + 2")
    E = cm.ToyCurve(2, 2, 17)
    P = (5, 1)
    kv("P on curve?", E.on_curve(P))
    pts = [E.mul(k, P) for k in range(1, 6)]
    kv("P, 2P, 3P, 4P, 5P", ", ".join(str(q) for q in pts))
    kv("Order of P", f"{E.order(P)}  (19P = point at infinity)")
    a, b = 3, 7
    A, B = E.mul(a, P), E.mul(b, P)
    kv("Toy ECDH a=3,b=7", f"A=aP={A}, B=bP={B}, aB={E.mul(a, B)}, bA={E.mul(b, A)}")
    result(E.mul(a, B) == E.mul(b, A), "Toy ECDH: a(bP) = b(aP) - same shared point", "")
    note("Slopes use modular inverses -> ECC is built on GF(p) arithmetic. X25519 does the")
    note("same over GF(2^255 - 19) with 255-bit numbers.")


# ========================================================= SENDER / RECEIVER
def sender_menu():
    banner("SENDER - Share a file securely")
    pw = ks.get_passphrase()
    ensure_pki(pw)
    sender = ask("Sender", "hamza"); receiver = ask("Receiver", "ayesha")
    path = choose_file()
    c = ask("Cipher 1) AES-256-GCM  2) ChaCha20-Poly1305", "1")
    t = ask("Key protection 1) RSA-OAEP  2) X25519 ECDH+HKDF", "1")
    cipher = symmetric.CIPHERS[int(c) - 1]; transport = workflow.TRANSPORTS[int(t) - 1]
    chain = blockchain.AuditChain(ks.AUDIT_FILE)
    return workflow.send_file(sender, receiver, path, pw, cipher, transport, chain)


def receiver_menu(package=None):
    banner("RECEIVER - Verify and decrypt a package")
    pw = ks.get_passphrase()
    receiver = ask("Receiver", "ayesha")
    if package is None:
        pkgs = sorted(ks.OUTBOX.glob("*.ssp.json"), key=lambda p: p.stat().st_mtime)
        if not pkgs:
            fail("No packages in outbox - run the sender first"); return None
        package = Path(ask("Package path", str(pkgs[-1])))
    chain = blockchain.AuditChain(ks.AUDIT_FILE)
    res = workflow.receive_package(receiver, package, pw, chain)
    result(res["ok"], "FILE ACCEPTED - confidential, authentic, unmodified",
           "FILE REJECTED - see failed check above")
    return res


# ===================================================== FULL DEMO (Section 8)
def full_demo():
    banner("COMPLETE DEMONSTRATION - Sender to Receiver workflow")
    pw = ks.get_passphrase()
    ensure_pki(pw)
    chain = blockchain.AuditChain(ks.AUDIT_FILE)
    path = choose_file()
    runs = [(symmetric.AES_GCM, workflow.RSA_OAEP), (symmetric.CHACHA20_POLY1305, workflow.ECDH)]
    results = []
    for cipher, transport in runs:
        section(f"SENDER hamza: {cipher} + {transport}")
        pkg = workflow.send_file("hamza", "ayesha", path, pw, cipher, transport, chain)
        section("RECEIVER ayesha")
        res = workflow.receive_package("ayesha", pkg, pw, chain)
        same = res["ok"] and Path(res["output"]).read_bytes() == path.read_bytes()
        result(same, "Received file byte-identical to original", "workflow failed")
        results.append(same)
    section("Audit chain")
    v, probs = chain.validate()
    info(f"{len(chain)} blocks in {ks.AUDIT_FILE.name}; last hash {chain.blocks[-1]['hash'][:32]}...")
    result(v, "Audit chain VALID", "; ".join(probs))
    return all(results) and v


# ==================================================== SECURITY TESTS (Task 8)
def security_tests():
    banner("SECURITY TESTS - attacks must be detected")
    pw = ks.get_passphrase()
    ensure_pki(pw)
    chain = blockchain.AuditChain(ks.AUDIT_FILE)
    path = choose_file()
    quiet = lambda *_: None
    summary = []

    def record(name, detected):
        summary.append((name, detected))
        result(detected, f"{name}: attack DETECTED / blocked", f"{name}: NOT detected")

    section("Baseline: legitimate package")
    pkg = workflow.send_file("hamza", "ayesha", path, pw, chain=chain, log=quiet)
    res = workflow.receive_package("ayesha", pkg, pw, chain=None, log=quiet,
                                   outdir=ks.INBOX / "tests")
    result(res["ok"], "Legitimate package accepted", "baseline failed!")
    original = json.loads(Path(pkg).read_text())

    def tampered(mutator, name):
        p = json.loads(json.dumps(original)); mutator(p)
        tdir = ks.BASE / "tampered"; tdir.mkdir(parents=True, exist_ok=True)
        out = tdir / f"TAMPERED_{name}.ssp.json"
        out.write_text(json.dumps(p, indent=2))
        return out

    section("Test 1: wrong decryption key (a private key that is not ayesha's)")
    res = workflow.receive_package("ayesha", pkg, pw, chain=None, outdir=ks.INBOX / "tests",
                                   override_private_key=ks.generate_rsa())
    record("Wrong key", not res["ok"])

    section("Test 2: altered encrypted file (1 bit flipped in ciphertext)")
    def flip(p):
        ct = bytearray(workflow.b64d(p["ciphertext"])); ct[len(ct) // 2] ^= 1
        p["ciphertext"] = workflow.b64e(bytes(ct))
    tp = tampered(flip, "ciphertext")
    res = workflow.receive_package("ayesha", tp, pw, outdir=ks.INBOX / "tests")
    # defence in depth: even if the signature step were skipped, the AEAD tag rejects it
    p = json.loads(tp.read_text()); h = p["header"]
    key = pubkey.rsa_oaep_decrypt(pki.load_private("ayesha", "rsa", pw),
                                  workflow.b64d(h["key_transport"]["wrapped_key"]))
    try:
        symmetric.aead_decrypt(h["cipher"], key, workflow.b64d(h["nonce"]),
                               workflow.b64d(p["ciphertext"]), workflow.canonical(h))
        tag_ok = False
    except InvalidTag:
        tag_ok = True
    result(tag_ok, f"Defence in depth: {h['cipher']} tag check alone also rejects it (InvalidTag)",
           "AEAD accepted modified ciphertext")
    record("Altered ciphertext", not res["ok"] and tag_ok)

    section("Test 3: altered metadata (file name changed in header)")
    res = workflow.receive_package("ayesha", tampered(
        lambda p: p["header"].update(file_name="invoice_PAID.txt"), "header"), pw,
        outdir=ks.INBOX / "tests")
    record("Altered header", not res["ok"])

    section("Test 4: invalid signature (signature bytes corrupted)")
    def badsig(p):
        s = bytearray(workflow.b64d(p["signature"]["value"])); s[0] ^= 0xFF
        p["signature"]["value"] = workflow.b64e(bytes(s))
    res = workflow.receive_package("ayesha", tampered(badsig, "signature"), pw, outdir=ks.INBOX / "tests")
    record("Invalid signature", not res["ok"])

    section("Test 5: impersonation - intruder re-signs with own key + self-made 'hamza' cert")
    def impersonate(p):
        m = ks.generate_rsa()
        ct = workflow.b64d(p["ciphertext"])
        p["signature"]["value"] = workflow.b64e(
            signatures.rsa_pss_sign(m, workflow.signed_data(p["header"], ct)))
        p["sender_certificate"] = certs.to_pem(certs.self_signed_certificate(m, "hamza")).decode()
    res = workflow.receive_package("ayesha", tampered(impersonate, "impersonation"), pw,
                                   outdir=ks.INBOX / "tests")
    record("Forged certificate", not res["ok"])

    section("Test 6: altered decrypted file (hash comparison)")
    good = Path(workflow.receive_package("ayesha", pkg, pw, log=quiet, outdir=ks.INBOX / "tests")["output"])
    data = bytearray(good.read_bytes()); data[0] ^= 0x20
    h = hashing.sha256_bytes(bytes(data))
    kv("Expected SHA-256", original["header"]["plaintext_sha256"]); kv("Altered SHA-256", h)
    record("Altered file", not hashing.hashes_match(h, original["header"]["plaintext_sha256"]))

    section("Test 7: tampered audit record (earlier block edited on disk)")
    tmp = ks.BASE / "audit_chain_TAMPER_TEST.json"
    tmp.write_text(ks.AUDIT_FILE.read_text())
    tc = blockchain.AuditChain(tmp)
    target = 1 if len(tc) > 1 else 0
    tc.blocks[target]["event"]["receiver"] = "intruder"; tc.save()
    v, probs = blockchain.AuditChain(tmp).validate()
    for p_ in probs:
        info("  -> " + p_)
    record("Tampered audit record", not v)
    tmp.unlink()

    section("Summary")
    for n, d in summary:
        info(f"{n:<24} {'DETECTED' if d else 'MISSED'}")
    result(all(d for _, d in summary), f"All {len(summary)} security tests passed",
           "Some attacks were not detected")
    return all(d for _, d in summary)


def setup_menu():
    banner("SETUP - Create test CA and users")
    pw = ks.get_passphrase("New key-store passphrase (min 8 chars): ")
    users = ask("Users (comma separated)", "hamza,ayesha")
    pki.setup_pki(pw, tuple(u.strip() for u in users.split(",") if u.strip()))
    if ks.AUDIT_FILE.exists():
        ks.AUDIT_FILE.unlink()
    blockchain.AuditChain(ks.AUDIT_FILE)
    ok("PKI ready; fresh audit chain created")
