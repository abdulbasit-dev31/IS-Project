"""HTML page served by app.py (kept in a module so it is always bundled)."""
PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/favicon.ico">
<title>CryptoShare | Secure File Sharing &amp; Digital Authentication System</title>
<style>
:root{--bg:#070d1a;--bg2:#0b1426;--panel:#0f1b31;--panel2:#13223d;--line:#1f3352;--text:#e2ebf7;--muted:#8aa0bd;
--accent:#22d3a6;--accent2:#38bdf8;--pass:#34d399;--fail:#f87171;--warn:#fbbf24;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
body{background:radial-gradient(1200px 600px at 80% -10%,rgba(34,211,166,.08),transparent),radial-gradient(900px 500px at -10% 110%,rgba(56,189,248,.07),transparent),var(--bg);min-height:100vh}
a{color:var(--accent2)}
.top{display:flex;align-items:center;gap:14px;padding:14px 24px;border-bottom:1px solid var(--line);background:rgba(7,13,26,.85);position:sticky;top:0;z-index:5;backdrop-filter:blur(6px)}
.logo{width:38px;height:38px;border-radius:10px;background:linear-gradient(135deg,var(--accent),var(--accent2));display:grid;place-items:center;font-size:20px}
.top h1{font-size:18px;margin:0}.top small{color:var(--muted);display:block;font-size:12px}
.top .tag{margin-left:auto;font-size:12px;color:var(--muted);border:1px solid var(--line);padding:4px 10px;border-radius:999px}
.layout{display:grid;grid-template-columns:260px 1fr}
nav{border-right:1px solid var(--line);padding:16px 12px;height:calc(100vh - 67px);position:sticky;top:67px;overflow:auto;background:rgba(11,20,38,.6)}
nav h4{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin:16px 10px 6px}
nav button{display:flex;align-items:center;gap:10px;width:100%;background:none;border:1px solid transparent;color:var(--text);text-align:left;padding:8px 10px;border-radius:8px;cursor:pointer;font:inherit;font-size:14px}
nav button:hover{background:var(--panel)}
nav button.active{background:var(--panel2);border-color:var(--line);box-shadow:inset 3px 0 0 var(--accent)}
nav .n{min-width:24px;height:24px;border-radius:6px;background:var(--panel2);display:grid;place-items:center;font-size:12px;color:var(--accent);font-weight:700}
main{padding:26px 32px 60px;max-width:1180px;min-width:0}
.page{display:none}.page.show{display:block;animation:fade .25s}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1}}
.ph{margin-bottom:18px}.ph .kick{color:var(--accent);font-size:12px;letter-spacing:.12em;text-transform:uppercase;font-weight:700}
.ph h2{margin:4px 0 6px;font-size:26px}.ph p{margin:0;color:var(--muted);max-width:820px}
.card{background:linear-gradient(180deg,var(--panel),var(--bg2));border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin-bottom:18px}
.card h3{margin:0 0 4px;font-size:17px}.card .sub{color:var(--muted);font-size:13px;margin:0 0 12px}
.how{background:rgba(56,189,248,.06);border:1px solid rgba(56,189,248,.25);border-radius:12px;padding:12px 16px;margin-bottom:18px;font-size:14px}
.how b{color:var(--accent2)}.how ul{margin:6px 0 0;padding-left:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.g2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
label{display:block;font-size:12px;color:var(--muted);margin:0 0 4px;font-weight:600;letter-spacing:.02em}
input,select,textarea{width:100%;background:#060c18;color:var(--text);border:1px solid var(--line);border-radius:8px;padding:9px 10px;font:inherit}
textarea{font-family:var(--mono);font-size:13px;min-height:70px;resize:vertical}
input:focus,select:focus,textarea:focus{outline:none;border-color:var(--accent)}
.btn{background:linear-gradient(135deg,var(--accent),#14b8a6);color:#03130f;border:0;border-radius:8px;padding:10px 16px;font-weight:700;cursor:pointer;font:inherit;font-weight:700;margin-top:12px}
.btn.alt{background:var(--panel2);color:var(--text);border:1px solid var(--line)}
.btn.danger{background:linear-gradient(135deg,#f87171,#ef4444);color:#1a0505}
.btn:disabled{opacity:.6;cursor:wait}
.btns{display:flex;flex-wrap:wrap;gap:8px}
.res{margin-top:14px}
.f{display:grid;grid-template-columns:190px 1fr;gap:10px;padding:7px 0;border-bottom:1px dashed var(--line);font-size:14px}
.f:last-child{border-bottom:0}.f .k{color:var(--muted)}.f .v{word-break:break-all}
.mono{font-family:var(--mono);font-size:13px}
.badge{white-space:nowrap;display:inline-flex;align-items:center;gap:6px;font-weight:700;font-size:13px;padding:4px 10px;border-radius:999px}
.ok{background:rgba(52,211,153,.12);color:var(--pass);border:1px solid rgba(52,211,153,.35)}
.no{background:rgba(248,113,113,.12);color:var(--fail);border:1px solid rgba(248,113,113,.35)}
.info{background:rgba(56,189,248,.12);color:var(--accent2);border:1px solid rgba(56,189,248,.3)}
.big{font-size:16px;padding:8px 14px}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}th{color:var(--muted);font-weight:600}
pre{background:#050a14;border:1px solid var(--line);border-radius:10px;padding:12px;font:12.5px/1.5 var(--mono);white-space:pre-wrap;word-break:break-all;max-height:420px;overflow:auto;margin:8px 0 0}
.hero{display:grid;grid-template-columns:1.3fr 1fr;gap:20px;align-items:center}
.hero h2{font-size:32px;line-height:1.2;margin:6px 0 10px}
.hero .lead{color:var(--muted);font-size:16px}
.shield{font-size:120px;text-align:center;filter:drop-shadow(0 0 30px rgba(34,211,166,.35))}
.svc{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.svc .card{margin:0;cursor:pointer;transition:.15s}.svc .card:hover{border-color:var(--accent);transform:translateY(-2px)}
.svc .ic{font-size:26px}
.flow{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.flow .st{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:8px 12px;font-size:13px}
.flow .ar{color:var(--accent)}
.steps{list-style:none;margin:0;padding:0}
.steps li{display:flex;gap:10px;padding:7px 0;border-bottom:1px dashed var(--line);font-size:13.5px}
.steps li:last-child{border-bottom:0}.steps li>span:last-child{min-width:0;overflow-wrap:anywhere}
.dot{flex-shrink:0;min-width:22px;height:22px;border-radius:50%;display:grid;place-items:center;font-size:12px;font-weight:800}
.dot.pass{background:rgba(52,211,153,.18);color:var(--pass)}.dot.fail{background:rgba(248,113,113,.18);color:var(--fail)}.dot.info{background:rgba(56,189,248,.15);color:var(--accent2)}
.tri{display:grid;grid-template-columns:minmax(0,1fr) 140px minmax(0,1fr);gap:14px;align-items:start}
.net{text-align:center;padding-top:40px;color:var(--muted);font-size:13px}
.net .pipe{height:6px;border-radius:6px;background:repeating-linear-gradient(90deg,var(--accent) 0 12px,transparent 12px 20px);margin:10px 0;animation:move 1s linear infinite;background-size:20px 6px}
@keyframes move{to{background-position:20px 0}}
.net .evil{color:var(--fail);font-weight:700}
.block{border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--bg2);position:relative}
.block.bad{border-color:var(--fail);box-shadow:0 0 0 1px rgba(248,113,113,.4)}
.block.good{border-color:rgba(52,211,153,.5)}
.chain{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.block input{padding:4px 6px;font-size:12.5px;margin-top:2px}
.block .h{font:11.5px var(--mono);color:var(--muted);word-break:break-all}
.spin{display:inline-block;width:14px;height:14px;border:2px solid var(--muted);border-top-color:var(--accent);border-radius:50%;animation:r 1s linear infinite;vertical-align:-2px}
@keyframes r{to{transform:rotate(360deg)}}
.tbl-small td,.tbl-small th{padding:4px 6px;text-align:center;font-family:var(--mono)}
.foot{color:var(--muted);font-size:12px;margin-top:30px;border-top:1px solid var(--line);padding-top:12px}
.err{color:var(--fail);font-weight:600;margin-top:10px}
@media(max-width:900px){.layout{grid-template-columns:1fr}nav{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}.g2,.hero,.tri,.svc{grid-template-columns:1fr}.f{grid-template-columns:1fr}.shield{display:none}main{padding:18px}}
</style>
</head>
<body>
<div class="top"><div class="logo">🔐</div><div><h1>CryptoShare</h1><small>Secure File Sharing &amp; Digital Authentication System</small></div>
<span class="tag">BSCS-7 · Information Security &amp; Cryptography · Python</span></div>
<div class="layout">
<nav id="nav">
  <h4>Overview</h4>
  <button data-p="home"><span class="n">⌂</span>Home</button>
  <h4>Project tasks</h4>
  <button data-p="t1"><span class="n">1</span>Classical ciphers</button>
  <button data-p="t2"><span class="n">2</span>File encryption</button>
  <button data-p="t3"><span class="n">3</span>SHA-256 integrity</button>
  <button data-p="t4"><span class="n">4</span>RSA, ElGamal &amp; MITM</button>
  <button data-p="t5"><span class="n">5</span>Elliptic curves (ECDH)</button>
  <button data-p="t6"><span class="n">6</span>Signatures &amp; certificates</button>
  <button data-p="t7"><span class="n">7</span>Blockchain audit</button>
  <button data-p="t8"><span class="n">8</span>Crypto mathematics</button>
  <h4>Complete system</h4>
  <button data-p="share"><span class="n">⇄</span>Secure file sharing</button>
  <button data-p="attacks"><span class="n">⚠</span>Attack lab</button>
  <button data-p="console"><span class="n">&gt;_</span>Terminal output</button>
</nav>
<main>

<!-- ============================ HOME ============================ -->
<section class="page" id="home">
  <div class="hero card">
    <div>
      <div class="ph"><span class="kick">Semester project · 30 marks</span></div>
      <h2>Share files so that nobody can read, change or fake them.</h2>
      <p class="lead">Alice sends a file to Bob over an untrusted network where Mallory, the attacker, is listening. This system encrypts the file, protects the key, proves who sent it, checks it was not changed, and records every share in a tamper-evident chain.</p>
      <div class="btns"><button class="btn" onclick="go('share')">Try secure file sharing →</button><button class="btn alt" onclick="go('t1')">Start with Task 1</button></div>
    </div>
    <div class="shield">🛡️</div>
  </div>
  <div class="svc">
    <div class="card" onclick="go('t2')"><div class="ic">🔒</div><h3>Confidentiality</h3><p class="sub">AES-256-GCM and ChaCha20-Poly1305 encrypt the file. (Task 2)</p></div>
    <div class="card" onclick="go('t3')"><div class="ic">🧾</div><h3>Integrity</h3><p class="sub">SHA-256 hash before sending and after receiving must match. (Task 3)</p></div>
    <div class="card" onclick="go('t6')"><div class="ic">✍️</div><h3>Authentication</h3><p class="sub">RSA-PSS / Ed25519 digital signature proves the sender. (Task 6)</p></div>
    <div class="card" onclick="go('t4')"><div class="ic">🔑</div><h3>Key distribution</h3><p class="sub">RSA-OAEP wraps the file key; certificates stop MITM. (Task 4)</p></div>
    <div class="card" onclick="go('t5')"><div class="ic">📈</div><h3>Key agreement</h3><p class="sub">X25519 ECDH + HKDF derive a shared key. (Task 5)</p></div>
    <div class="card" onclick="go('t7')"><div class="ic">⛓️</div><h3>Accountability</h3><p class="sub">Every share becomes a block in a hash chain. (Task 7)</p></div>
  </div>
  <div class="card" style="margin-top:18px"><h3>How one file travels (the suggested demonstration flow)</h3><p class="sub">Each step below is a real operation you can run on the pages of this site.</p>
    <div class="flow"><span class="st">1. Pick file + fresh key</span><span class="ar">➜</span><span class="st">2. AES-GCM / ChaCha20 encrypt</span><span class="ar">➜</span><span class="st">3. Protect key: RSA-OAEP / ECDH</span><span class="ar">➜</span><span class="st">4. Sign + certificate check</span><span class="ar">➜</span><span class="st">5. Decrypt + compare SHA-256</span><span class="ar">➜</span><span class="st">6. Add audit block + validate</span></div>
  </div>
  <div class="card"><h3>Suggested order for the demonstration</h3>
    <table><tr><th>Step</th><th>Page</th><th>What to show</th></tr>
    <tr><td>1</td><td>Tasks 1 to 8</td><td>One page per marked task in the brief, each with its own inputs and a "How it works" box</td></tr>
    <tr><td>2</td><td>Secure file sharing</td><td>The full alice → bob workflow with your own message or file</td></tr>
    <tr><td>3</td><td>Attack lab</td><td>Run all attacks at once: every one must be detected</td></tr>
    <tr><td>4</td><td>Terminal output</td><td>The same demos as the command-line program prints them</td></tr></table>
  </div>
</section>

<!-- ============================ TASK 1 ============================ -->
<section class="page" id="t1">
  <div class="ph"><span class="kick">Task 1 · 3 marks</span><h2>Classical ciphers: Caesar &amp; Vigenère</h2><p>Shows the original, encrypted and decrypted text. Educational only, because these ciphers are easy to break.</p></div>
  <div class="how"><b>How it works.</b><ul><li><b>Caesar:</b> shift every letter by k. C = (P + k) mod 26, P = (C − k) mod 26.</li><li><b>Vigenère:</b> the shift changes with each letter of a keyword. C<sub>i</sub> = (P<sub>i</sub> + K<sub>i mod m</sub>) mod 26.</li><li><b>Weakness:</b> Caesar has only 25 keys, so trying all of them breaks it instantly, and it keeps the letter frequency pattern.</li></ul></div>
  <div class="card"><div class="grid">
    <div style="grid-column:1/-1"><label>Plaintext</label><input id="t1text" value="Meet me at the library at 5 PM"></div>
    <div><label>Caesar shift (1–25)</label><input id="t1shift" type="number" min="1" max="25" value="3"></div>
    <div><label>Vigenère key (letters)</label><input id="t1key" value="CRYPTO"></div></div>
    <button class="btn" onclick="t1()">Encrypt &amp; decrypt</button>
    <div class="res" id="t1out"></div></div>
</section>

<!-- ============================ TASK 2 ============================ -->
<section class="page" id="t2">
  <div class="ph"><span class="kick">Task 2 · 5 marks</span><h2>File encryption: stream &amp; block ciphers</h2><p>Encrypt a message or your own file. Then decrypt it at the receiver, and try a wrong key or tampered data.</p></div>
  <div class="how"><b>How it works.</b><ul><li><b>Stream cipher (ChaCha20):</b> ciphertext = plaintext XOR keystream. Without a MAC an attacker can flip bits undetected.</li><li><b>Block cipher mode (AES-256-GCM):</b> AES in counter mode plus a 128-bit authentication tag (GHASH).</li><li><b>ChaCha20-Poly1305:</b> the stream cipher plus a Poly1305 tag. Both AEADs refuse to decrypt if the key, data or header is wrong.</li><li>Keys (256-bit) and nonces (96-bit) come from the OS random generator, and a nonce is never reused with the same key.</li></ul></div>
  <div class="card"><h3>1. Sender: encrypt</h3><div class="grid">
    <div style="grid-column:1/-1"><label>Message (or choose a file below)</label><textarea id="t2text">CONFIDENTIAL: Q4 budget = PKR 645,000. Do not forward.</textarea></div>
    <div><label>File (optional, max 2 MB)</label><input type="file" id="t2file"></div>
    <div><label>Algorithm</label><select id="t2alg"><option value="aes">AES-256-GCM (block cipher, AEAD)</option><option value="chacha">ChaCha20-Poly1305 (stream cipher, AEAD)</option><option value="stream">Raw ChaCha20 (stream, NO authentication)</option></select></div></div>
    <button class="btn" onclick="t2enc()">Generate key + nonce and encrypt</button><div class="res" id="t2encout"></div></div>
  <div class="card" id="t2deccard" style="display:none"><h3>2. Receiver: decrypt</h3><p class="sub">Uses the key, nonce and ciphertext from step 1. Choose what happens on the way:</p>
    <div class="btns"><button class="btn" onclick="t2dec('none')">✔ Decrypt normally</button><button class="btn danger" onclick="t2dec('wrong_key')">Use a wrong key</button><button class="btn danger" onclick="t2dec('flip_bit')">Flip 1 bit of ciphertext</button><button class="btn danger" onclick="t2dec('change_aad')">Change the file name (AAD)</button><button class="btn alt" onclick="t2nonce()">Try to reuse the nonce</button></div>
    <div class="res" id="t2decout"></div></div>
</section>

<!-- ============================ TASK 3 ============================ -->
<section class="page" id="t3">
  <div class="ph"><span class="kick">Task 3 · 3 marks</span><h2>SHA-256 hash &amp; integrity verification</h2><p>The sender hashes the original. The receiver hashes what arrived. Equal hashes mean the file is unchanged.</p></div>
  <div class="how"><b>How it works.</b> SHA-256 maps any input to a 256-bit fingerprint. Changing even one character changes about half of the output bits (the avalanche effect), so any modification shows up as a <b>MISMATCH</b>. Hashes are compared in constant time.</div>
  <div class="card"><div class="g2">
    <div><label>Original (sender side)</label><textarea id="t3a">Pay Ali Khan PKR 100,000</textarea></div>
    <div><label>Received (receiver side) – edit to simulate tampering</label><textarea id="t3b">Pay Ali Khan PKR 900,000</textarea></div>
    <div><label>…or original file</label><input type="file" id="t3f1"></div><div><label>…and received file</label><input type="file" id="t3f2"></div></div>
    <div class="btns"><button class="btn" onclick="t3()">Compute &amp; compare hashes</button><button class="btn alt" onclick="document.getElementById('t3b').value=document.getElementById('t3a').value;t3()">Make them identical</button></div>
    <div class="res" id="t3out"></div></div>
</section>

<!-- ============================ TASK 4 ============================ -->
<section class="page" id="t4">
  <div class="ph"><span class="kick">Task 4 · 5 marks</span><h2>Public-key cryptography &amp; key distribution</h2><p>RSA key generation, RSA-OAEP to protect the file key, hand-worked RSA, ElGamal, and the man-in-the-middle problem.</p></div>
  <div class="how"><b>How it works.</b> RSA is slow and can only encrypt a few hundred bytes, so it protects the <b>32-byte file key</b> (hybrid encryption) while AES encrypts the file. OAEP padding makes RSA randomised and secure. The key-distribution problem: how does Alice know a public key really belongs to Bob? A CA-signed certificate answers that.</div>
  <div class="card"><h3>a) RSA key pair + RSA-OAEP key wrapping</h3><div class="grid"><div><label>Key size</label><select id="t4bits"><option>2048</option><option>3072</option><option>1024</option></select></div></div>
    <button class="btn" onclick="t4rsa()">Generate RSA keys &amp; wrap an AES key</button><div class="res" id="t4rsaout"></div></div>
  <div class="card"><h3>b) Hand-worked textbook RSA (small numbers)</h3><div class="grid">
    <div><label>Prime p</label><input id="tp" value="61"></div><div><label>Prime q</label><input id="tq" value="53"></div><div><label>Public exponent e</label><input id="te" value="17"></div><div><label>Message m (number &lt; n)</label><input id="tm" value="65"></div></div>
    <button class="btn" onclick="t4toy()">Compute every step</button><div class="res" id="t4toyout"></div></div>
  <div class="card"><h3>c) ElGamal encryption (educational)</h3><div class="grid"><div><label>Message (max 12 chars)</label><input id="t4em" value="HELLO BOB" maxlength="12"></div><div><label>Prime size</label><select id="t4eb"><option>128</option><option>64</option><option>192</option></select></div></div>
    <button class="btn" onclick="t4elg()">Generate keys, encrypt twice, decrypt</button><div class="res" id="t4elgout"></div>
    <table style="margin-top:14px"><tr><th>Property</th><th>RSA</th><th>ElGamal</th></tr>
    <tr><td>Hard problem</td><td>Factoring n = p·q</td><td>Discrete logarithm mod p</td></tr>
    <tr><td>Randomised?</td><td>Only with OAEP padding</td><td>Yes, fresh k every time</td></tr>
    <tr><td>Ciphertext size</td><td>= modulus</td><td>2 × modulus (c1, c2)</td></tr>
    <tr><td>Used for</td><td>Key transport, signatures (PSS)</td><td>PGP, basis of DSA / ECIES</td></tr></table></div>
  <div class="card"><h3>d) Key-distribution problem: man-in-the-middle</h3><p class="sub">Mallory swaps Bob's public key for her own. What happens without and with certificates?</p>
    <button class="btn danger" onclick="t4mitm()">Run the MITM attack</button><div class="res" id="t4mitmout"></div></div>
</section>

<!-- ============================ TASK 5 ============================ -->
<section class="page" id="t5">
  <div class="ph"><span class="kick">Task 5 · 3 marks</span><h2>Elliptic curve cryptography: ECDH + HKDF</h2><p>Alice and Bob agree on a secret key without ever sending it.</p></div>
  <div class="how"><b>How it works.</b> Each side has a private number (a, b) and a public point (A = aG, B = bG). Alice computes a·B, Bob computes b·A, and both get abG. An eavesdropper sees only A and B. The raw secret is passed through <b>HKDF-SHA256</b> (salt + context) to make a uniform 256-bit AES key.</div>
  <div class="card"><div class="grid"><div><label>Curve</label><select id="t5c"><option value="x25519">X25519 (Curve25519)</option><option value="p256">NIST P-256</option></select></div>
    <div><label>HKDF context (info)</label><input id="t5i" value="SSP-1|file-key|alice->bob"></div><div><label>Message to encrypt with the derived key</label><input id="t5m" value="Quarterly report attached."></div></div>
    <button class="btn" onclick="t5()">Run key agreement</button><div class="res" id="t5out"></div></div>
</section>

<!-- ============================ TASK 6 ============================ -->
<section class="page" id="t6">
  <div class="ph"><span class="kick">Task 6 · 4 marks</span><h2>Digital signatures &amp; public-key certificates</h2><p>Sign with a private key, verify with the public key, and check that a certificate binds a name to that key.</p></div>
  <div class="how"><b>How it works.</b> The signer hashes the data and signs the hash with the <b>private key</b>, and anyone verifies it with the <b>public key</b>. Any change to the data or the signature makes verification fail. A <b>certificate</b> is the CA's signature over (name, public key). The verifier checks the CA signature, the validity dates, the name, and that it is not a CA certificate.</div>
  <div class="card"><h3>a) Sign &amp; verify</h3><div class="grid">
    <div style="grid-column:1/-1"><label>Document</label><textarea id="t6d">I, Alice, approve the transfer of PKR 50,000 to Bob.</textarea></div>
    <div style="grid-column:1/-1"><label>Modified document (what an attacker changes it to)</label><textarea id="t6t">I, Alice, approve the transfer of PKR 500,000 to Bob.</textarea></div>
    <div><label>…or sign a file</label><input type="file" id="t6f"></div>
    <div><label>Algorithm</label><select id="t6a"><option value="rsa">RSA-PSS (SHA-256)</option><option value="ed25519">Ed25519</option></select></div></div>
    <button class="btn" onclick="t6sign()">Sign &amp; run verification tests</button><div class="res" id="t6sout"></div></div>
  <div class="card"><h3>b) X.509 certificate check</h3><div class="grid"><div><label>User name (CN)</label><input id="t6n" value="alice"></div>
    <div><label>Scenario</label><select id="t6s"><option value="valid">Valid certificate from our CA</option><option value="expired">Expired certificate</option><option value="rogue">Issued by an untrusted (rogue) CA</option><option value="selfsigned">Self-signed fake certificate</option><option value="wrong_identity">Certificate belongs to someone else</option></select></div></div>
    <button class="btn" onclick="t6cert()">Create &amp; verify certificate</button><div class="res" id="t6cout"></div></div>
</section>

<!-- ============================ TASK 7 ============================ -->
<section class="page" id="t7">
  <div class="ph"><span class="kick">Task 7 · 3 marks</span><h2>Blockchain-based audit record</h2><p>Every file-sharing event is a block. Edit any block yourself and watch validation fail.</p></div>
  <div class="how"><b>How it works.</b> Each block stores the event (sender, receiver, file, file hash), the <b>previous block's hash</b> and <b>its own hash</b>, which is SHA-256 over all its fields and must start with 000 (proof-of-work). Changing a block breaks its own hash. Re-computing that hash breaks the link from the next block.</div>
  <div class="card"><div class="grid"><div><label>Sender</label><input id="t7s" value="alice"></div><div><label>Receiver</label><input id="t7r" value="bob"></div><div><label>File name</label><input id="t7f" value="project_report.txt"></div></div>
    <div class="btns"><button class="btn" onclick="t7add()">➕ Add sharing event (mine block)</button><button class="btn alt" onclick="t7val()">✔ Validate chain</button><button class="btn alt" onclick="t7new()">↺ New chain</button></div>
    <div class="res" id="t7status"></div></div>
  <div class="chain" id="t7chain"></div>
</section>

<!-- ============================ TASK 8 ============================ -->
<section class="page" id="t8">
  <div class="ph"><span class="kick">Task 8 · 4 marks</span><h2>Cryptographic mathematics</h2><p>The number theory under RSA, ElGamal, AES and ECC, with every step shown.</p></div>
  <div class="how"><b>Why it matters.</b> <b>GCD</b> checks that e is valid for RSA. The <b>modular inverse</b> gives the private key d. <b>Square-and-multiply</b> makes huge powers fast. <b>Miller-Rabin</b> finds primes. <b>Finite fields</b> make division possible: GF(p) for RSA/DH/ECC, GF(2<sup>8</sup>) inside AES.</div>
  <div class="g2">
    <div class="card"><h3>GCD (Euclid) + extended Euclid</h3><div class="grid"><div><label>a</label><input id="ga" value="3120"></div><div><label>b</label><input id="gb" value="17"></div></div><button class="btn" onclick="t8('gcd',{a:ga.value,b:gb.value},'o1')">Compute</button><div class="res" id="o1"></div></div>
    <div class="card"><h3>Modular inverse a⁻¹ mod m</h3><div class="grid"><div><label>a</label><input id="ia" value="17"></div><div><label>m</label><input id="im" value="3120"></div></div><button class="btn" onclick="t8('inverse',{a:ia.value,m:im.value},'o2')">Compute</button><div class="res" id="o2"></div></div>
    <div class="card"><h3>Modular exponentiation bᵉ mod m</h3><div class="grid"><div><label>b</label><input id="mb" value="65"></div><div><label>e</label><input id="me" value="17"></div><div><label>m</label><input id="mm" value="3233"></div></div><button class="btn" onclick="t8('modpow',{b:mb.value,e:me.value,m:mm.value},'o3')">Compute</button><div class="res" id="o3"></div></div>
    <div class="card"><h3>Primality test (Miller-Rabin)</h3><div class="grid"><div><label>n</label><input id="pn" value="561"></div></div><button class="btn" onclick="t8('prime',{n:pn.value},'o4')">Test</button><div class="res" id="o4"></div></div>
    <div class="card"><h3>Finite field GF(p) multiplication table</h3><div class="grid"><div><label>prime p (2–23)</label><input id="fp" value="7"></div></div><button class="btn" onclick="t8('gfp',{p:fp.value},'o5')">Build</button><div class="res" id="o5"></div></div>
    <div class="card"><h3>GF(2⁸): the AES field</h3><div class="grid"><div><label>a (hex)</label><input id="xa" value="57"></div><div><label>b (hex)</label><input id="xb" value="83"></div></div><button class="btn" onclick="t8('gf256',{a:xa.value,b:xb.value},'o6')">Multiply</button><div class="res" id="o6"></div></div>
    <div class="card" style="grid-column:1/-1"><h3>Elliptic curve y² = x³ + 2x + 2 over GF(17): scalar multiplication k·P</h3><div class="grid"><div><label>k</label><input id="ck" value="5"></div></div><button class="btn" onclick="t8('curve',{k:ck.value},'o7')">Compute k·P</button><div class="res" id="o7"></div></div>
  </div>
</section>

<!-- ============================ SHARE ============================ -->
<section class="page" id="share">
  <div class="ph"><span class="kick">Complete system · Tasks 2-7 together</span><h2>Secure file sharing: alice → bob</h2><p>The full workflow from the project brief. Optionally let Mallory attack the package in transit.</p></div>
  <div class="card"><div class="grid">
    <div style="grid-column:1/-1"><label>Message to send (or choose a file)</label><textarea id="shtext">Employee salaries 2026: Ali 185k, Sara 210k, Usman 195k. Confidential.</textarea></div>
    <div><label>File (optional)</label><input type="file" id="shfile"></div>
    <div><label>Cipher</label><select id="shc"><option value="0">AES-256-GCM</option><option value="1">ChaCha20-Poly1305</option></select></div>
    <div><label>Key protection</label><select id="sht"><option value="0">RSA-OAEP (RSA-3072)</option><option value="1">X25519 ECDH + HKDF</option></select></div>
    <div><label>Mallory's attack</label><select id="sha"><option value="none">No attack</option><option value="flip_ciphertext">Flip 1 bit of encrypted file</option><option value="change_header">Rename file in header</option><option value="corrupt_signature">Corrupt signature</option><option value="forged_certificate">Forge sender certificate</option><option value="wrong_key">Decrypt with wrong key</option><option value="wrong_receiver">Wrong person opens it</option><option value="mitm_fake_receiver_cert">MITM: fake receiver certificate</option></select></div></div>
    <button class="btn" onclick="share()">🔐 Encrypt, sign, send &amp; verify</button></div>
  <div id="shout"></div>
</section>

<!-- ============================ ATTACKS ============================ -->
<section class="page" id="attacks">
  <div class="ph"><span class="kick">Security testing · Task 8</span><h2>Attack lab</h2><p>Runs every attack against a real package. A secure system must detect all of them.</p></div>
  <div class="how"><b>What is tested.</b> Wrong key, altered encrypted file, altered header, invalid signature, forged certificate, wrong receiver, man-in-the-middle certificate swap, and a tampered audit record.</div>
  <div class="card"><button class="btn danger" onclick="attackAll()">⚠ Run all attacks</button><div class="res" id="atout"></div></div>
</section>

<!-- ============================ CONSOLE ============================ -->
<section class="page" id="console">
  <div class="ph"><span class="kick">Command-line version</span><h2>Terminal output</h2><p>The same demonstrations exactly as <span class="mono">python main.py --demo …</span> prints them.</p></div>
  <div class="card"><div class="btns">
    <button class="btn alt" onclick="cons('task1')">Task 1</button><button class="btn alt" onclick="cons('task2')">Task 2</button><button class="btn alt" onclick="cons('task3')">Task 3</button><button class="btn alt" onclick="cons('task4')">Task 4</button><button class="btn alt" onclick="cons('task5')">Task 5</button><button class="btn alt" onclick="cons('task6')">Task 6</button><button class="btn alt" onclick="cons('task7')">Task 7</button><button class="btn alt" onclick="cons('task8')">Task 8</button><button class="btn" onclick="cons('full')">Full demo</button><button class="btn danger" onclick="cons('tests')">Security tests</button></div>
    <pre id="consout" style="max-height:640px">Choose a demo above.</pre></div>
</section>
<div class="foot">Academic prototype. Real protection uses the Python <span class="mono">cryptography</span> library (AES-GCM, ChaCha20-Poly1305, RSA-OAEP, RSA-PSS, Ed25519, X25519, HKDF, X.509). Classical ciphers, textbook RSA and ElGamal are educational only. Keys shown on this site are throw-away demo keys.</div>
</main></div>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const F=(k,v,mono)=>`<div class="f"><div class="k">${k}</div><div class="v ${mono?'mono':''}">${v}</div></div>`;
const B=(ok,t)=>`<span class="badge ${ok?'ok':'no'}">${ok?'✔':'✖'} ${esc(t)}</span>`;
const I=t=>`<span class="badge info">${esc(t)}</span>`;
const short=(h,n=64)=>h&&h.length>n?esc(h.slice(0,n))+'…':esc(h);
function go(p){document.querySelectorAll('.page').forEach(s=>s.classList.toggle('show',s.id===p));document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.p===p));location.hash=p;window.scrollTo(0,0)}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>go(b.dataset.p));
go((location.hash||'#home').slice(1)||'home');
async function api(url,data,out){
  if(out)$(out).innerHTML='<span class="spin"></span> working…';
  try{const opt={method:'POST'};
    if(data instanceof FormData)opt.body=data;else{opt.headers={'Content-Type':'application/json'};opt.body=JSON.stringify(data||{})}
    const r=await fetch(url,opt);const j=await r.json();
    if(j.error&&!('ok' in j)){if(out)$(out).innerHTML=`<div class="err">✖ ${esc(j.error)}</div>`;return null}
    return j}catch(e){if(out)$(out).innerHTML=`<div class="err">Request failed: ${esc(e)}</div>`;return null}}
function fileOr(fd,fileId,textId,textName){const f=$(fileId).files[0];if(f)fd.append('file',f);else fd.append(textName||'text',$(textId).value);return fd}

/* ---------- Task 1 ---------- */
async function t1(){const j=await api('/api/t1',{text:$('t1text').value,shift:+$('t1shift').value,key:$('t1key').value},'t1out');if(!j)return;
 const fr=a=>a.map(x=>`${x[0]}:${x[1]}`).join('  ');
 $('t1out').innerHTML=`<div class="g2"><div class="card" style="margin:0"><h3>Caesar (k = ${j.caesar.shift})</h3>${F('Original',esc($('t1text').value))}${F('Encrypted',`<b class="mono">${esc(j.caesar.encrypted)}</b>`)}${F('Decrypted',esc(j.caesar.decrypted))}${B(j.caesar.decrypted===$('t1text').value,'Decrypted = original')}</div>
 <div class="card" style="margin:0"><h3>Vigenère (key ${esc(j.vigenere.key)})</h3>${F('Original',esc($('t1text').value))}${F('Encrypted',`<b class="mono">${esc(j.vigenere.encrypted)}</b>`)}${F('Decrypted',esc(j.vigenere.decrypted))}${B(j.vigenere.decrypted===$('t1text').value,'Decrypted = original')}</div></div>
 <div class="card" style="margin-top:14px"><h3>Attack: brute-force all 25 Caesar keys</h3><p class="sub">The attacker simply tries every key. The readable line is the answer.</p><table>${j.brute_force.map(b=>`<tr${b.k===j.caesar.shift?' style="background:rgba(52,211,153,.12)"':''}><td style="width:60px">k=${b.k}</td><td class="mono">${esc(b.text)}${b.k===j.caesar.shift?' &nbsp;'+B(true,'found!'):''}</td></tr>`).join('')}</table>
 <h3 style="margin-top:14px">Letter frequencies (top 6)</h3>${F('Plaintext',fr(j.freq.plain),1)}${F('Caesar',fr(j.freq.caesar)+'  (same pattern, just shifted)',1)}${F('Vigenère',fr(j.freq.vigenere)+'  (pattern spread out)',1)}</div>`}

/* ---------- Task 2 ---------- */
let T2=null;
async function t2enc(){const fd=fileOr(new FormData(),'t2file','t2text');fd.append('alg',$('t2alg').value);const j=await api('/api/t2/encrypt',fd,'t2encout');if(!j)return;
 if($('t2alg').value==='stream'){$('t2deccard').style.display='none';
  $('t2encout').innerHTML=`${F('Algorithm',esc(j.alg))}${F('Input',esc(j.file)+' ('+j.size+' bytes)')}${F('Key (256-bit)',esc(j.key),1)}${F('Counter ‖ nonce',esc(j.nonce),1)}${F('Plaintext bytes',esc(j.plaintext_hex),1)}${F('⊕ Keystream',esc(j.keystream_hex),1)}${F('= Ciphertext',esc(j.ciphertext_hex),1)}${F('Receiver XORs again',B(j.decrypted_ok,'original recovered'))}
  ${F('Attacker flips 1 bit',`first byte ${esc(j.bitflip.original_byte)} → ${esc(j.bitflip.after_flip)} &nbsp;${B(false,'NOT detected (no MAC)')}`)}<p class="sub" style="margin-top:8px">This is why files are protected with an AEAD (AES-GCM / ChaCha20-Poly1305) instead.</p>`;return}
 T2={alg:$('t2alg').value,key:j.key,nonce:j.nonce,ciphertext_b64:j.ciphertext_b64,aad:j.aad};
 $('t2encout').innerHTML=`${F('Algorithm',esc(j.alg))}${F('Input',esc(j.file)+' ('+j.size+' bytes), SHA-256 '+short(j.sha256,24))}${F('Key (256-bit, os.urandom)',esc(j.key),1)}${F('Nonce (96-bit, fresh)',esc(j.nonce),1)}${F('Associated data (AAD)',esc(j.aad),1)}${F('Ciphertext (base64)',short(j.ciphertext_b64,180),1)}${F('Authentication tag',esc(j.tag),1)}${F('Size / time',j.ct_size+' bytes (data + 16-byte tag), '+j.ms+' ms')}`;
 $('t2deccard').style.display='';$('t2decout').innerHTML=''}
async function t2dec(attack){if(!T2)return;const j=await api('/api/t2/decrypt',{...T2,attack},'t2decout');if(!j)return;
 const lbl={none:'Normal decryption',wrong_key:'Wrong key',flip_bit:'Ciphertext modified (1 bit)',change_aad:'File name (AAD) changed'}[attack];
 $('t2decout').innerHTML=`${F('Scenario',esc(lbl))}${j.ok?F('Result',B(true,'Decrypted and authenticated'))+F('Recovered text',`<pre>${esc(j.plaintext)}</pre>`)+F('SHA-256',esc(j.sha256),1):F('Result',B(false,j.error))+F('Meaning','The tag check failed, so no plaintext is released. The attack is detected.')}`}
async function t2nonce(){const j=await api('/api/t2/nonce_reuse',{},'t2decout');if(!j)return;$('t2decout').innerHTML=F('Second encryption with the same key + nonce '+esc(j.nonce),B(j.blocked,j.blocked?'Refused: '+j.message:'allowed'))}

/* ---------- Task 3 ---------- */
async function t3(){const fd=new FormData();const f1=$('t3f1').files[0],f2=$('t3f2').files[0];if(f1){fd.append('file1',f1);if(f2)fd.append('file2',f2)}else{fd.append('original',$('t3a').value);fd.append('received',$('t3b').value)}
 const j=await api('/api/t3',fd,'t3out');if(!j)return;
 $('t3out').innerHTML=`${F('SHA-256 (original)',esc(j.h1),1)}${F('SHA-256 (received)',esc(j.h2),1)}${F('Integrity result',j.match?'<span class="badge ok big">✔ MATCH: file unchanged</span>':'<span class="badge no big">✖ MISMATCH: file was modified</span>')}${F('Bits that differ',j.bits_different+' / 256')}${F('Avalanche test',`flip 1 input bit → ${j.avalanche.bits}/256 output bits change (${(j.avalanche.bits/2.56).toFixed(1)}%, ideal ≈ 50%)`)}`}

/* ---------- Task 4 ---------- */
async function t4rsa(){const j=await api('/api/t4/rsa',{bits:+$('t4bits').value},'t4rsaout');if(!j)return;
 $('t4rsaout').innerHTML=`${F('Key size',j.bits+' bits, generated in '+j.gen_ms+' ms')}${F('Public exponent e',j.e,1)}${F('Modulus n',short(j.n_hex,120),1)}${F('Public key (PEM)',`<pre>${esc(j.public_pem)}</pre>`)}${F('AES-256 file key',esc(j.file_key),1)}${F('Wrapped with RSA-OAEP',short(j.wrapped1,120),1)}${F('Wrapped again',short(j.wrapped2,120)+'<br>'+B(j.different,'different every time (OAEP is randomised)'),1)}${F('Bob unwraps with private key',esc(j.unwrapped)+'<br>'+B(j.unwrap_ok,'equals the original key'),1)}${F('Mallory tries her private key',B(j.wrong_key==='rejected','decryption error, key NOT recovered'))}${F('Why hybrid?','OAEP can encrypt at most '+j.max_plain+' bytes with this key, so RSA wraps the key and AES encrypts the file.')}`}
async function t4toy(){const j=await api('/api/t4/toyrsa',{p:$('tp').value,q:$('tq').value,e:$('te').value,m:$('tm').value},'t4toyout');if(!j)return;
 const p=$('tp').value,q=$('tq').value,e=$('te').value,m=$('tm').value;
 $('t4toyout').innerHTML=`${F('n = p × q',`${p} × ${q} = <b>${j.n}</b>`)}${F('φ(n) = (p−1)(q−1)',`<b>${j.phi}</b>`)}${F('gcd(e, φ)',`gcd(${e}, ${j.phi}) = ${j.gcd} ✔`)}${F('d = e⁻¹ mod φ',`<b>${j.d}</b> (check: e·d mod φ = ${j.check})`)}${F('Public / private key',`(e=${e}, n=${j.n}) / (d=${j.d}, n=${j.n})`)}${F('Encrypt c = mᵉ mod n',`${m}<sup>${e}</sup> mod ${j.n} = <b>${j.c}</b>`)}${F('Square-and-multiply steps',`<pre>${esc(j.trace.join('\n'))}</pre>`)}${F('Decrypt m = cᵈ mod n',`${j.c}<sup>${j.d}</sup> mod ${j.n} = <b>${j.decrypted}</b> ${B(String(j.decrypted)===String(+m),'recovered')}`)}${F('With CRT',j.crt)}`}
async function t4elg(){const j=await api('/api/t4/elgamal',{message:$('t4em').value,bits:+$('t4eb').value},'t4elgout');if(!j)return;
 $('t4elgout').innerHTML=`${F('Safe prime p',esc(j.p),1)}${F('Generator g',j.g,1)}${F('Private key x',esc(j.x),1)}${F('Public key h = gˣ mod p',esc(j.h),1)}${F('Message as number m',esc(j.m),1)}${F('Encryption #1 (c1, c2)','('+esc(j.c_first[0])+', '+esc(j.c_first[1])+')',1)}${F('Encryption #2 (c1, c2)','('+esc(j.c_second[0])+', '+esc(j.c_second[1])+')<br>'+B(j.different,'different ciphertexts for the same message'),1)}${F('Decrypt m = c2·(c1ˣ)⁻¹ mod p',`<b>${esc(j.decrypted)}</b> ${B(j.ok,'correct')}`)}`}
async function t4mitm(){const j=await api('/api/t4/mitm',{},'t4mitmout');if(!j)return;
 const ck=c=>c.checks.map(x=>`<li><span class="dot ${x.ok?'pass':'fail'}">${x.ok?'✔':'✖'}</span><span><b>${esc(x.name)}</b>: ${esc(x.detail)}</span></li>`).join('');
 $('t4mitmout').innerHTML=`<div class="g2"><div class="block bad"><h3>❌ Without certificates</h3><ul class="steps"><li><span class="dot info">1</span>Alice asks for Bob's public key</li><li><span class="dot fail">2</span>Mallory replies with HER key</li><li><span class="dot fail">3</span>Alice wraps the file key with it</li><li><span class="dot fail">4</span>Mallory decrypts the file key: <b>${j.unprotected.stolen?'SUCCESS, key stolen':'failed'}</b></li></ul></div>
 <div class="block good"><h3>✅ With CA-signed certificates</h3><p class="sub">Bob's genuine certificate ${B(j.genuine.valid,j.genuine.valid?'accepted':'rejected')}</p><ul class="steps">${ck(j.genuine)}</ul>
 <p class="sub" style="margin-top:10px">Mallory's forged "bob" certificate ${B(!j.forged.valid,'REJECTED')}</p><ul class="steps">${ck(j.forged)}</ul>
 <p class="sub" style="margin-top:10px">Mallory's own real certificate used as "bob" ${B(!j.mallory_real.valid,'REJECTED')}</p><ul class="steps">${ck(j.mallory_real)}</ul></div></div>`}

/* ---------- Task 5 ---------- */
async function t5(){const j=await api('/api/t5',{curve:$('t5c').value,info:$('t5i').value,message:$('t5m').value},'t5out');if(!j)return;
 $('t5out').innerHTML=`<div class="g2"><div class="block"><h3>👩 Alice</h3>${F('Public key A',esc(j.alice_pub),1)}${F('a · B',esc(j.shared_alice),1)}${F('HKDF key',esc(j.key_alice),1)}</div><div class="block"><h3>👨 Bob</h3>${F('Public key B',esc(j.bob_pub),1)}${F('b · A',esc(j.shared_bob),1)}${F('HKDF key',esc(j.key_bob),1)}</div></div>
 <div style="margin-top:12px">${F('Curve',esc(j.curve))}${F('Shared secret',B(j.shared_equal,'identical on both sides, never transmitted'))}${F('HKDF salt / info',esc(j.salt)+' / '+esc(j.info),1)}${F('Derived AES-256 key',B(j.key_equal,'both derived the same key'))}${F('Alice encrypts → Bob decrypts',`"${esc(j.decrypted)}" ${B(true,'works')}`)}${F('Eve (other private key)',short(j.eve_key,40)+' '+B(j.eve_different,'gets a different key'),1)}</div>
 <h3 style="margin-top:16px">ECC vs RSA</h3><table><tr><th>Security</th><th>Symmetric</th><th>RSA modulus</th><th>ECC key</th></tr>${j.table.map(r=>`<tr><td>${r[0]} bits</td><td>${r[1]}</td><td>${r[2]} bits</td><td>${r[3]} bits</td></tr>`).join('')}</table><p class="sub" style="margin-top:6px">NIST SP 800-57. Measured now: RSA-3072 key generation <b>${j.measured.rsa_ms} ms</b> (${j.measured.rsa_pub_bytes}-byte modulus) vs X25519 <b>${j.measured.ecc_ms} ms</b> (${j.measured.ecc_pub_bytes}-byte key). Typical use: RSA for key transport and signatures, ECC for key agreement (TLS 1.3, Signal) and small, fast devices.</p>`}

/* ---------- Task 6 ---------- */
async function t6sign(){const fd=fileOr(new FormData(),'t6f','t6d');fd.append('alg',$('t6a').value);if(!$('t6f').files[0])fd.append('tampered',$('t6t').value);const j=await api('/api/t6/sign',fd,'t6sout');if(!j)return;
 $('t6sout').innerHTML=`${F('Algorithm',esc(j.alg))}${F('Signed data',esc(j.file)+', SHA-256 '+short(j.sha256,32))}${F('Public key',short(j.public_key,90),1)}${F('Signature ('+j.sig_bytes+' bytes)',short(j.signature,160),1)}<table style="margin-top:10px"><tr><th>Verification test</th><th>Result</th></tr>${j.results.map(r=>`<tr><td>${esc(r.test)}</td><td>${r.valid?B(true,'VALID'):'<span class="badge no">✖ INVALID</span>'}</td></tr>`).join('')}</table><p class="sub" style="margin-top:8px">Only the original data checked with the signer's public key verifies. Every change is detected.</p>`}
async function t6cert(){const j=await api('/api/t6/cert',{name:$('t6n').value,scenario:$('t6s').value},'t6cout');if(!j)return;
 $('t6cout').innerHTML=`${F('Verdict',j.valid?'<span class="badge ok big">✔ CERTIFICATE VALID: key belongs to '+esc(j.expected)+'</span>':'<span class="badge no big">✖ CERTIFICATE REJECTED</span>')}${F('Subject (identity)',esc(j.subject))}${F('Issuer',esc(j.issuer))}${F('Trusted CA',esc(j.ca_subject))}${F('Public key',esc(j.key))}${F('Serial',esc(j.serial),1)}${F('Valid from / to',esc(j.not_before)+' → '+esc(j.not_after))}${F('SHA-256 fingerprint',short(j.fingerprint,64),1)}
 <ul class="steps" style="margin-top:10px">${j.checks.map(c=>`<li><span class="dot ${c.ok?'pass':'fail'}">${c.ok?'✔':'✖'}</span><span><b>${esc(c.name)}</b>: ${esc(c.detail)}</span></li>`).join('')}</ul><details style="margin-top:8px"><summary class="sub" style="cursor:pointer">Show certificate (PEM)</summary><pre>${esc(j.pem)}</pre></details>`}

/* ---------- Task 7 ---------- */
let CH=[];let BAD=new Set();
function t7render(){$('t7chain').innerHTML=CH.map((b,i)=>{const e=b.event;const ed=i>0;return `<div class="block ${BAD.has(i)?'bad':''}"><div style="display:flex;justify-content:space-between"><b>Block #${b.index}</b>${BAD.has(i)?'<span class="badge no">✖ invalid</span>':''}</div>
 <div class="sub" style="margin:2px 0 6px">${esc(b.timestamp)}</div>${ed?`<label>Sender</label><input value="${esc(e.sender)}" oninput="CH[${i}].event.sender=this.value"><label style="margin-top:4px">Receiver</label><input value="${esc(e.receiver)}" oninput="CH[${i}].event.receiver=this.value"><label style="margin-top:4px">File</label><input value="${esc(e.file_name)}" oninput="CH[${i}].event.file_name=this.value"><div class="h">file SHA-256: ${esc(e.file_sha256.slice(0,24))}…</div>`:'<div class="sub">GENESIS block</div>'}
 <div class="h" style="margin-top:6px">prev: ${esc(b.previous_hash.slice(0,28))}…</div><div class="h" style="color:var(--accent)">hash: ${esc(b.hash.slice(0,28))}…</div><div class="h">nonce: ${b.nonce}</div>${ed?`<button class="btn alt" style="padding:4px 8px;font-size:12px;margin-top:6px" onclick="t7remine(${i})">Re-compute this hash</button>`:''}</div>`}).join('')}
async function t7new(){const j=await api('/api/t7/new',{},'t7status');if(!j)return;CH=j.blocks;BAD=new Set();t7render();$('t7status').innerHTML=I('New chain with genesis block. Add some events.')}
async function t7add(){const j=await api('/api/t7/add',{blocks:CH,event:{sender:$('t7s').value,receiver:$('t7r').value,file_name:$('t7f').value}},'t7status');if(!j)return;CH=j.blocks;BAD=new Set();t7render();$('t7status').innerHTML=I(`Block #${CH.length-1} mined in ${j.mined_ms} ms (nonce ${j.nonce}, hash starts with 000). Now edit any field and press Validate.`)}
async function t7val(){const j=await api('/api/t7/validate',{blocks:CH},'t7status');if(!j)return;BAD=new Set(j.problems.map(p=>+p.match(/Block (\d+)/)[1]));t7render();
 $('t7status').innerHTML=j.valid?'<span class="badge ok big">✔ CHAIN VALID: all hashes and links are correct</span>':'<span class="badge no big">✖ CHAIN INVALID: tampering detected</span><ul class="steps" style="margin-top:8px">'+j.problems.map(p=>`<li><span class="dot fail">✖</span>${esc(p)}</li>`).join('')+'</ul>'}
async function t7remine(i){const j=await api('/api/t7/remine',{blocks:CH,index:i},'t7status');if(!j)return;CH=j.blocks;t7render();t7val()}

/* ---------- Task 8 ---------- */
async function t8(op,args,out){const j=await api('/api/t8',{op,...args},out);if(!j)return;
 let h=F('Result',`<b class="mono" style="font-size:16px">${esc(j.result)}</b>`);
 if(j.table)h+=`<table class="tbl-small" style="margin-top:8px"><tr><th>×</th>${j.table.map((_,i)=>`<th>${i}</th>`).join('')}</tr>${j.table.map((r,i)=>`<tr><th>${i}</th>${r.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</table>`;
 if(j.steps&&j.steps.length)h+=`<pre>${esc(j.steps.join('\n'))}</pre>`;if(j.extra)h+=`<p class="sub" style="margin-top:6px">${esc(j.extra)}</p>`;$(out).innerHTML=h}

/* ---------- Secure share ---------- */
const stepsHtml=a=>'<ul class="steps">'+a.map(s=>`<li><span class="dot ${s.status}">${s.status==='pass'?'✔':s.status==='fail'?'✖':'•'}</span><span class="${s.status==='info'?'mono':''}">${esc(s.text)}</span></li>`).join('')+'</ul>';
async function share(){const fd=fileOr(new FormData(),'shfile','shtext');fd.append('cipher',$('shc').value);fd.append('transport',$('sht').value);fd.append('attack',$('sha').value);
 const j=await api('/api/secure-share',fd,'shout');if(!j)return;
 const pkg=j.package?`<details style="margin-top:10px"><summary class="sub" style="cursor:pointer">Show the encrypted package sent over the network</summary><pre>${esc(JSON.stringify(j.package,null,2))}</pre></details>`:'';
 $('shout').innerHTML=`<div class="card">${j.accepted?'<span class="badge ok big">✔ FILE ACCEPTED: confidential, authentic and unmodified</span>':'<span class="badge no big">✖ FILE REJECTED: attack detected'+(j.blocked_at==='sender'?' (sender refused to send)':'')+'</span>'}
 ${j.attack_note?'<p class="err" style="margin-top:10px">⚠ '+esc(j.attack_note)+'</p>':''}
 <div class="tri" style="margin-top:14px"><div class="block"><h3>👩 Sender: alice</h3>${stepsHtml(j.sender)}</div>
 <div class="net"><div>untrusted network</div><div class="pipe"></div>${j.attack!=='none'?'<div class="evil">😈 Mallory attacks</div>':'<div>📦 package</div>'}</div>
 <div class="block ${j.accepted?'good':'bad'}"><h3>👨 Receiver: bob</h3>${j.receiver.length?stepsHtml(j.receiver):'<p class="sub">Nothing was sent.</p>'}</div></div>
 ${j.plaintext!==null&&j.plaintext!==undefined?F('Bob reads',`<pre>${esc(j.plaintext)}</pre>`)+F('Byte-identical to original',B(j.identical,j.identical?'yes':'no')):''}${pkg}
 ${j.chain_tail?`<h3 style="margin-top:14px">Latest audit blocks${j.chain_len?' ('+j.chain_len+' in chain)':''}</h3><table><tr><th>#</th><th>Event</th><th>From → to</th><th>File</th><th>Hash</th></tr>${j.chain_tail.map(b=>`<tr><td>${b.index}</td><td>${esc(b.event.type)}</td><td>${esc((b.event.sender||'')+' → '+(b.event.receiver||''))}</td><td>${esc(b.event.file_name||'')}</td><td class="mono">${esc(b.hash.slice(0,18))}…</td></tr>`).join('')}</table>`:''}</div>`}

/* ---------- Attack lab ---------- */
const ATT=[['none','Legitimate package (baseline, must be ACCEPTED)'],['wrong_key','Wrong decryption key'],['flip_ciphertext','Altered encrypted file (1 bit)'],['change_header','Altered metadata (file name)'],['corrupt_signature','Invalid signature'],['forged_certificate','Impersonation with forged certificate'],['wrong_receiver','Package opened by wrong user'],['mitm_fake_receiver_cert','Man-in-the-middle certificate swap']];
async function attackAll(){const out=$('atout');let rows=[];let passed=0;
 const draw=(extra='')=>out.innerHTML=`<table><tr><th>#</th><th>Attack</th><th>Detected at</th><th>Result</th></tr>${rows.join('')}</table>${extra}`;
 for(let i=0;i<ATT.length;i++){const [a,name]=ATT[i];rows.push(`<tr><td>${i+1}</td><td>${esc(name)}</td><td colspan="2"><span class="spin"></span></td></tr>`);draw();
  const fd=new FormData();fd.append('text','Attack-lab test file: salaries 2026');fd.append('cipher',i%2);fd.append('transport',i%2);fd.append('attack',a);
  const j=await api('/api/secure-share',fd);let where='-',good=false;
  if(j){const f=[...j.sender,...j.receiver].find(s=>s.status==='fail');where=f?f.text.split(' - ')[0].split(':')[0]:'-';good=a==='none'?j.accepted:!j.accepted}
  if(good)passed++;
  rows[i]=`<tr><td>${i+1}</td><td>${esc(name)}</td><td>${esc(a==='none'?'all checks passed':where)}</td><td>${a==='none'?B(good,good?'ACCEPTED':'rejected'):B(good,good?'DETECTED':'missed')}</td></tr>`;draw()}
 const r=await api('/api/t7/new',{});let blocks=r.blocks;for(const f of['a.txt','b.txt']){blocks=(await api('/api/t7/add',{blocks,event:{sender:'alice',receiver:'bob',file_name:f}})).blocks}
 blocks[1].event.receiver='mallory';const v=await api('/api/t7/validate',{blocks});const ok=!v.valid;if(ok)passed++;
 rows.push(`<tr><td>${ATT.length+1}</td><td>Tampered audit record (block #1 receiver → mallory)</td><td>${esc(v.problems[0]||'')}</td><td>${B(ok,ok?'DETECTED':'missed')}</td></tr>`);
 const total=ATT.length+1;draw(`<p style="margin-top:12px">${passed===total?`<span class="badge ok big">✔ ${passed}/${total} tests passed: every attack was detected</span>`:`<span class="badge no big">${passed}/${total} passed</span>`}</p>`)}

/* ---------- Console ---------- */
async function cons(n){$('consout').innerHTML='<span class="spin"></span> running…';const r=await fetch('/api/run/'+n,{method:'POST'});const j=await r.json();
 $('consout').innerHTML=esc(j.output).split('\n').map(l=>/\[PASS\]/.test(l)?`<span style="color:var(--pass)">${l}</span>`:/\[FAIL\]/.test(l)?`<span style="color:var(--fail)">${l}</span>`:/^---/.test(l)?`<span style="color:var(--warn)">${l}</span>`:/^=+$/.test(l)?`<span style="color:var(--accent2)">${l}</span>`:l).join('\n')}
t7new();
</script>
</body></html>
"""
