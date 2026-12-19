# Qila: Secure File Sharing and Digital Authentication System

BS Computer Science, 7th semester. Information Security & Cryptography semester project (30 marks).

**Qila** (Urdu for *fortress*) is a secure report exchange between a diagnostic lab and a hospital.
**Scenario:** Hamza Raza, a lab technician at Noor Diagnostics, sends a patient's blood report to
Dr. Ayesha Malik at Ravi Medical Centre. An intruder on the guest Wi-Fi tries to read, change or
redirect it. (All organisations, people and patient data are fictional.)

This is a Python prototype in which registered users (hamza, ayesha) exchange files securely. Each file is
**encrypted** with authenticated encryption, the file key is **protected** with RSA-OAEP or established
with X25519-ECDH, the sender **signs** the package, the receiver checks the sender's **X.509 certificate**,
the **SHA-256** hash is compared after decryption, and every share is written to a **blockchain-style audit chain**.

> Academic prototype. It is not a production file-sharing service. Classical ciphers, toy RSA, toy
> ElGamal and the hand-written maths are **educational demonstrations only** and never protect real files.

---

## 1. Requirements

* Python **3.9 or newer** (tested on 3.13)
* The `cryptography` library (≥ 42)

```bash
pip install -r requirements.txt
```

## 2. How to run

```bash
python main.py                 # interactive, menu-driven interface
```

```
   0. Setup: create test CA + users (hamza, ayesha)
   1. Task 1  Classical ciphers (Caesar / Vigenere)
   2. Task 2  File encryption: ChaCha20, AES-GCM, ChaCha20-Poly1305
   3. Task 3  SHA-256 integrity verification
   4. Task 4  RSA-OAEP, ElGamal, key distribution & MITM
   5. Task 5  ECC: ECDH + HKDF, ECC vs RSA
   6. Task 6  Digital signatures & certificates
   7. Task 7  Blockchain audit record
   8. Task 8  Cryptographic mathematics
   S. SENDER:   encrypt, sign and share a file
   R. RECEIVER: verify, decrypt and check a package
   F. Full demonstration (suggested flow)
   T. Security tests (wrong key, altered file, bad signature, ...)
   Q. Quit
```

**First run:** choose **0** and type a key-store passphrase (at least 8 characters). This creates a test
root CA and the users hamza and ayesha. Each user gets an RSA-3072 key pair and an X25519 key pair, and each
key gets a CA-signed certificate. Private keys are saved **encrypted with your passphrase** under `data/keys/`.

Non-interactive runs (useful during the evaluation demo):

```bash
python main.py --demo setup    # create CA + users
python main.py --demo task1    # ... task2 ... task8
python main.py --demo send     # sender: encrypt + sign + package
python main.py --demo receive  # receiver: verify + decrypt + hash check
python main.py --demo full     # complete suggested demonstration flow (Section 8 of the brief)
python main.py --demo tests    # 7 security tests
python main.py --demo all      # everything
```

The passphrase is read with `getpass` (not echoed). For unattended runs you can set it in the environment
instead, so it never appears in the source code:

```bash
# Linux / macOS
export SSP_PASSPHRASE='choose-a-long-passphrase'
# Windows PowerShell
$env:SSP_PASSPHRASE = 'choose-a-long-passphrase'
```

Run the automated test suite (45 unit and integration tests):

```bash
python -m unittest discover -s tests -t . -v
```

### Web version (Vercel)

`app.py` is a Flask web app over the same project code (live: https://is-project-iota.vercel.app).

* **Home page**: the Qila story, an animated diagram of one transfer, the security guarantees and an
  audit chain mined in the browser.
* **Sign up / Sign in**: signing up generates an RSA-3072 and an X25519 key pair for the user, the
  Qila Root CA issues an X.509 certificate for each, the private keys are stored as PKCS#8 encrypted
  with the user's password, and the password itself is stored only as an scrypt hash. Three demo
  accounts (Hamza Raza, Dr. Ayesha Malik, Dr. Usman Qureshi, password `qila-demo-2026`) can be
  created with one click.
* **Send a report**: pick a recipient, drop a file (up to 1 MB), choose AES-256-GCM or
  ChaCha20-Poly1305 and RSA-OAEP or X25519+HKDF. The recipient's certificate is checked first (an
  option simulates a man-in-the-middle certificate swap, which stops the transfer).
* **Inbox**: open a report to run the six receiver checks (addressed to me, sender certificate,
  RSA-PSS signature, key recovery, AEAD tag, SHA-256), preview and download the decrypted file, or
  pick an attack (flipped bit, changed header, damaged signature, forged certificate, wrong key).
* **Audit chain**: every sign-up, transfer, opening and rejection is a mined block; edit a copy of
  history and validate it to see tampering detected.
* **Keys and certificates**, **Directory**, **Security tests** (10 attacks against your own account),
  **Crypto lab** (one page per Task 1 to 8) and **Console output** (the CLI demos).

The server is stateless (`securefs/service.py`, `securefs/qila_api.py`): the browser keeps the
network directory, inboxes and audit chain in localStorage and sends what each request needs.
Prototype limitation: the CA private key travels with that directory, encrypted with a random
organisation secret; a real deployment would keep the CA key offline and the directory on a server.

```bash
pip install -r requirements.txt
python app.py                  # open http://localhost:5000
```

On Vercel it deploys with no extra settings: Vercel finds the Flask `app` in `app.py` automatically.
Keys live in the function's temporary directory, and the key-store passphrase is random for each server instance.

### Google Colab

Open `notebook/SecureFileSharing_Colab.ipynb` in Colab and choose *Runtime → Run all*.

## 3. Mapping to the project brief

| Task (marks) | What the program demonstrates | Code |
|---|---|---|
| 1 Interface + classical cipher (3) | Menu UI for sender/receiver; Caesar + Vigenère showing original, encrypted and decrypted text; brute-force and frequency weakness | `main.py`, `securefs/classical.py` |
| 2 Stream & block ciphers (5) | File selection; raw ChaCha20 keystream XOR (and its malleability); AES-256-GCM and ChaCha20-Poly1305 file encryption; CSPRNG keys and nonces; receiver decryption; wrong key, modified ciphertext and modified header give `InvalidTag`; nonce reuse refused | `securefs/symmetric.py` |
| 3 SHA-256 integrity (3) | Hash before sending, recomputed after decryption, MATCH/MISMATCH result, avalanche effect | `securefs/hashing.py` |
| 4 Public key + key distribution (5) | RSA-3072 key generation; RSA-OAEP-SHA256 wrapping of the file key; hand-worked RSA; ElGamal demo and comparison; MITM key-substitution attack and how CA-signed certificates stop it | `securefs/pubkey.py`, `securefs/elgamal_edu.py`, `securefs/demos.py` |
| 5 ECC (3) | X25519 and P-256 ECDH, HKDF-SHA256 key derivation, NIST key-size table, measured RSA vs ECC key size and speed | `securefs/ecc.py` |
| 6 Signatures + certificates (4) | RSA-PSS and Ed25519 sign/verify; test CA issues X.509 certificates; checks for CA signature, validity, identity and end-entity status; expired, rogue-CA and wrong-identity certificates rejected; modified file or signature fails | `securefs/signatures.py`, `securefs/certificates.py`, `securefs/pki.py` |
| 7 Blockchain audit (3) | One block per share or receive event (sender, receiver, file name, SHA-256); prev-hash + own hash + PoW; tampering and re-hashing detected | `securefs/blockchain.py` |
| 8 Maths + testing (4) | GCD, extended Euclid, modular inverse, square-and-multiply, Miller-Rabin, GF(p), GF(2⁸) (AES), toy elliptic curve; full workflow test; 7 security tests; 45 automated tests | `securefs/crypto_math.py`, `tests/` |

## 4. Secure workflow (suggested demonstration flow)

```
SENDER (hamza)                                         RECEIVER (ayesha)
1 verify ayesha's certificate against the CA (anti-MITM)  1 check package is addressed to ayesha
2 SHA-256 of the original file                         2 verify hamza's certificate against the CA
3 fresh 256-bit key + 96-bit nonce (os.urandom)        3 verify RSA-PSS signature
4 AES-256-GCM or ChaCha20-Poly1305, header as AAD      4 recover key (RSA-OAEP or X25519 + HKDF)
5 protect key: RSA-OAEP(ayesha) or ephemeral X25519 ECDH  5 AEAD decrypt (tag check)
6 RSA-PSS sign (header || SHA-256(ciphertext))         6 recompute SHA-256 and compare
7 write package, add audit block                       7 save file, add audit block, validate chain
```

Package file `outbox/<file>.<id>.ssp.json`:

```json
{ "format": "SSP-1",
  "header": { "package_id", "sender", "receiver", "file_name", "file_size",
              "plaintext_sha256", "cipher", "nonce", "key_transport": {...}, "timestamp" },
  "ciphertext": "<base64 ciphertext||tag>",
  "signature": { "algorithm": "RSA-PSS-SHA256", "value": "<base64>" },
  "sender_certificate": "-----BEGIN CERTIFICATE----- ..." }
```

## 5. Project structure

```
SecureFileSharing/
├── main.py                 menu-driven interface and --demo runner
├── app.py                  Flask web app (deployed on Vercel)
├── web/index.html          the Qila front end (home, sign in, app, crypto lab)
├── public/img/             photos (Shixart1985, CC BY 2.0, via Wikimedia Commons)
├── vercel.json             Vercel function settings
├── notebook/               Google Colab notebook
├── requirements.txt
├── securefs/
│   ├── ui.py               console formatting
│   ├── classical.py        Task 1  Caesar, Vigenère (educational)
│   ├── symmetric.py        Task 2  AES-GCM, ChaCha20-Poly1305, raw ChaCha20, nonce guard
│   ├── hashing.py          Task 3  SHA-256, constant-time compare, avalanche
│   ├── pubkey.py           Task 4  RSA-OAEP
│   ├── elgamal_edu.py      Task 4  educational ElGamal
│   ├── ecc.py              Task 5  X25519 / P-256 ECDH, HKDF
│   ├── signatures.py       Task 6  RSA-PSS, Ed25519
│   ├── certificates.py     Task 6  X.509 test CA, issuing and verification
│   ├── pki.py              CA + user key/certificate setup
│   ├── keystore.py         key generation, passphrase-encrypted PEM storage, paths
│   ├── blockchain.py       Task 7  hash-chained audit log
│   ├── crypto_math.py      Task 8  GCD, inverse, modpow, Miller-Rabin, GF(p), GF(2^8), toy curve
│   ├── workflow.py         sender/receiver protocol (command line)
│   ├── service.py          stateless accounts and transfers for the web app
│   ├── qila_api.py         web API: sign up, sign in, send, open, audit chain
│   ├── webapi.py           web API for the Crypto lab (Tasks 1 to 8)
│   └── demos.py            all demonstrations + security tests
├── tests/                  45 unittest tests (RFC/FIPS test vectors included)
├── samples/                sample input files (project_report.txt, salaries.csv, binary_sample.bin)
├── docs/
│   ├── Project_Report.docx
│   ├── screenshots/        15 screenshots of every demonstration
│   └── test_results/       plain-text output of every demo and of the test suite
└── data/                   created at run time: keys/, certs/, ca/, outbox/, inbox/, audit_chain.json
```

## 6. Security guidelines followed

* Only the well-maintained `cryptography` library is used for real encryption, key exchange, signatures
  and certificates. No new cryptographic algorithm is designed.
* File protection always uses **authenticated encryption** (AES-GCM or ChaCha20-Poly1305).
* A **fresh random key and a fresh 96-bit nonce** are used for every file. A registry also refuses any
  reuse of a (key, nonce) pair.
* **No keys are hard-coded.** All keys are generated at run time and private keys are stored as
  passphrase-encrypted PKCS#8.
* Public keys are used only after their **certificate has been verified** (prevents MITM key substitution).
* Hashes are compared in constant time (`hmac.compare_digest`).
* Classical ciphers, toy RSA and ElGamal are labelled as educational only.

## 7. Resetting

Delete the `data/` folder (or choose menu option **0**) to start again with new keys and an empty audit chain.
