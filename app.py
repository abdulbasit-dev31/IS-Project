"""Qila web app (Flask), deployable on Vercel.

Vercel detects the Flask app named `app` in this root app.py automatically.

* "/" serves the single-page front end (web/index.html): home page, sign up /
  sign in, and the app (send, inbox, audit chain, keys, crypto lab).
* /api/org, /api/auth, /api/transfer, /api/audit (securefs/qila_api.py) are the
  stateless account and transfer service: the browser keeps the directory.
* /api/t1 ... /api/t8 (securefs/webapi.py) power the Crypto lab pages.
* /api/run/<demo> runs the command-line demos and returns their output.

Nothing secret is hard-coded: keys are generated at run time and the demo
key-store passphrase is random per server instance.
"""
import contextlib
import io
import os
import secrets
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SSP_DATA_DIR", os.path.join(tempfile.gettempdir(), "ssp_web"))
os.environ.setdefault("SSP_PASSPHRASE", secrets.token_hex(16))
os.environ.pop("FORCE_COLOR", None)
os.environ["NO_COLOR"] = "1"

from flask import Flask, Response, jsonify, request, send_from_directory  # noqa: E402

from securefs import blockchain, demos, hashing, keystore as ks, pki, symmetric, workflow  # noqa: E402
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
IMG_DIR = ROOT / "public" / "img"

app = Flask(__name__, static_folder=None)
from securefs.webapi import bp as webapi_bp, secure_share  # noqa: E402
app.register_blueprint(webapi_bp)
from securefs.qila_api import bp as qila_bp  # noqa: E402
app.register_blueprint(qila_bp)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024        # 4 MB requests (1 MB files, base64 + records)
LOCK = threading.Lock()                                     # demos share module state
PASS = os.environ["SSP_PASSPHRASE"].encode()

DEMOS = {
    "task1": demos.task1_classical, "task2": demos.task2_symmetric, "task3": demos.task3_hash,
    "task4": demos.task4_public_key, "task5": demos.task5_ecc, "task6": demos.task6_signatures,
    "task7": demos.task7_blockchain, "task8": demos.task8_math, "full": demos.full_demo,
    "tests": demos.security_tests,
}


def _capture(fn, *a, **kw):
    buf = io.StringIO()
    with LOCK, contextlib.redirect_stdout(buf):
        try:
            r = fn(*a, **kw)
            ok = r is not False
        except Exception as e:                              # show errors in the page
            print(f"  [FAIL] Error: {type(e).__name__}: {e}")
            ok = False
    return buf.getvalue(), ok


def _ensure_pki():
    if not pki.pki_exists():
        pki.setup_pki(PASS, log=lambda *_: None)


@app.get("/")
def index():
    return Response(PAGE, mimetype="text/html")


@app.get("/img/<path:name>")
def img(name):
    # on Vercel the files in public/ are served by the CDN; this route is for local runs
    return send_from_directory(IMG_DIR, name, max_age=86400)


@app.get("/favicon.ico")
def favicon():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" rx="9" '
           'fill="#132a45"/><path d="M8 32V14h4v-4h3.5v4h3v-4h3v4h3v-4H28v4h4v18z" fill="#b4532a"/>'
           '<path d="M20 19.5a3.2 3.2 0 0 0-1.6 6v4.5h3.2v-4.5a3.2 3.2 0 0 0-1.6-6z" fill="#fbf8f3"/></svg>')
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})


@app.post("/api/run/<name>")
def run(name):
    if name not in DEMOS:
        return jsonify(error="unknown demo"), 404
    out, ok = _capture(DEMOS[name])
    return jsonify(output=out, ok=ok)


@app.post("/api/classical")
def classical_api():
    from securefs import classical
    d = request.get_json(force=True)
    text, shift, key = d.get("text", "")[:500], int(d.get("shift", 3)) % 26, d.get("key", "KEY")[:50]
    try:
        c, v = classical.caesar_encrypt(text, shift), classical.vigenere_encrypt(text, key)
        return jsonify(caesar=c, caesar_dec=classical.caesar_decrypt(c, shift),
                       vigenere=v, vigenere_dec=classical.vigenere_decrypt(v, key))
    except ValueError as e:
        return jsonify(error=str(e)), 400


@app.post("/api/secure-share")
def secure_share_route():
    return secure_share(LOCK, PASS, _ensure_pki)


@app.post("/api/share")
def share():
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(error="choose a file"), 400
    cipher = symmetric.CIPHERS[int(request.form.get("cipher", 0)) % 2]
    transport = workflow.TRANSPORTS[int(request.form.get("transport", 0)) % 2]
    tamper = request.form.get("tamper", "none")
    up = Path(ks.BASE) / "uploads"; up.mkdir(parents=True, exist_ok=True)
    path = up / Path(f.filename).name
    f.save(path)

    def flow():
        _ensure_pki()
        chain = blockchain.AuditChain(ks.AUDIT_FILE)
        print(f"--- SENDER hamza: {cipher} + {transport} ---")
        pkg = workflow.send_file("hamza", "ayesha", path, PASS, cipher, transport, chain)
        if tamper != "none":
            import json
            p = json.loads(Path(pkg).read_text())
            if tamper == "ciphertext":
                b = bytearray(workflow.b64d(p["ciphertext"])); b[len(b) // 2] ^= 1
                p["ciphertext"] = workflow.b64e(bytes(b))
            elif tamper == "signature":
                s = bytearray(workflow.b64d(p["signature"]["value"])); s[0] ^= 0xFF
                p["signature"]["value"] = workflow.b64e(bytes(s))
            elif tamper == "header":
                p["header"]["file_name"] = "invoice_PAID.txt"
            Path(pkg).write_text(json.dumps(p))
            print(f"\n  !! Attacker modified the package in transit: {tamper}")
        print("\n--- RECEIVER ayesha ---")
        res = workflow.receive_package("ayesha", pkg, PASS, chain)
        print()
        print(("  [PASS] FILE ACCEPTED - confidential, authentic, unmodified") if res["ok"]
              else "  [FAIL] FILE REJECTED - see failed check above")
        return res["ok"]

    out, ok = _capture(flow)
    return jsonify(output=out, ok=ok, sha256=hashing.sha256_file(path))


@app.get("/api/chain")
def chain_api():
    with LOCK:
        if not ks.AUDIT_FILE.exists():
            return jsonify(blocks=[], valid=True, problems=[])
        c = blockchain.AuditChain(ks.AUDIT_FILE)
        v, probs = c.validate()
        return jsonify(blocks=c.blocks[-15:], valid=v, problems=probs, total=len(c))


@app.post("/api/reset")
def reset():
    import shutil
    with LOCK:
        shutil.rmtree(ks.BASE, ignore_errors=True)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=False, port=int(os.environ.get("PORT", 5000)))
