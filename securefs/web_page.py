"""HTML page served by app.py (kept in a module so it is always bundled)."""
PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Secure File Sharing &amp; Digital Authentication System</title>
<style>
  :root { --bg:#0f1419; --panel:#171d25; --panel2:#1e2630; --line:#2a3441; --text:#dfe6ee; --muted:#8a97a8;
          --accent:#4fb3c8; --pass:#6fd08c; --fail:#f07070; --warn:#e5c07b; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); }
  header { padding:28px 32px 18px; border-bottom:1px solid var(--line); }
  header h1 { margin:0; font-size:24px; }
  header p { margin:6px 0 0; color:var(--muted); }
  .wrap { display:grid; grid-template-columns:320px 1fr; gap:0; min-height:calc(100vh - 100px); }
  aside { border-right:1px solid var(--line); padding:18px; overflow:auto; }
  aside h3 { font-size:12px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin:18px 0 8px; }
  button.task { display:block; width:100%; text-align:left; background:var(--panel); color:var(--text);
     border:1px solid var(--line); border-radius:8px; padding:10px 12px; margin-bottom:8px; cursor:pointer; font:inherit; }
  button.task:hover, button.task.active { border-color:var(--accent); background:var(--panel2); }
  button.task small { display:block; color:var(--muted); font-size:12px; }
  main { padding:22px 28px; overflow:auto; }
  .card { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:18px; margin-bottom:18px; }
  .card h2 { margin:0 0 10px; font-size:17px; }
  label { display:block; font-size:13px; color:var(--muted); margin:10px 0 4px; }
  input, select { width:100%; background:var(--bg); color:var(--text); border:1px solid var(--line); border-radius:6px; padding:8px; font:inherit; }
  .row { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; }
  .btn { background:var(--accent); color:#04141a; border:0; border-radius:6px; padding:9px 16px; font-weight:600; cursor:pointer; margin-top:14px; font:inherit; font-weight:600; }
  .btn.secondary { background:transparent; color:var(--muted); border:1px solid var(--line); }
  pre#out { background:#0b0f14; border:1px solid var(--line); border-radius:10px; padding:16px; min-height:300px;
     font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; white-space:pre-wrap; word-break:break-all; margin:0; }
  .pass { color:var(--pass); } .fail { color:var(--fail); } .sec { color:var(--warn); font-weight:bold; }
  .ban { color:var(--accent); font-weight:bold; } .note { color:var(--muted); }
  .status { font-size:13px; color:var(--muted); margin:0 0 8px; }
  .kv { font-family:ui-monospace,Menlo,Consolas,monospace; font-size:13px; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  td, th { border-bottom:1px solid var(--line); padding:6px 8px; text-align:left; }
  th { color:var(--muted); font-weight:500; }
  .mono { font-family:ui-monospace,Menlo,Consolas,monospace; }
  footer { color:var(--muted); font-size:12px; padding:14px 32px; border-top:1px solid var(--line); }
  @media (max-width:800px) { .wrap { grid-template-columns:1fr; } aside { border-right:0; border-bottom:1px solid var(--line); } }
</style>
</head>
<body>
<header>
  <h1>🔐 Secure File Sharing &amp; Digital Authentication System</h1>
  <p>BSCS 7th semester · Information Security &amp; Cryptography · Python + <span class="mono">cryptography</span> library. Every button runs the real project code on the server.</p>
</header>
<div class="wrap">
<aside>
  <h3>Project tasks</h3>
  <button class="task" data-run="task1">Task 1 · Classical ciphers<small>Caesar, Vigenère, brute force</small></button>
  <button class="task" data-run="task2">Task 2 · File encryption<small>ChaCha20, AES-256-GCM, ChaCha20-Poly1305</small></button>
  <button class="task" data-run="task3">Task 3 · SHA-256 integrity<small>match / mismatch, avalanche</small></button>
  <button class="task" data-run="task4">Task 4 · Public-key &amp; key distribution<small>RSA-OAEP, ElGamal, MITM</small></button>
  <button class="task" data-run="task5">Task 5 · Elliptic curves<small>X25519 ECDH + HKDF, ECC vs RSA</small></button>
  <button class="task" data-run="task6">Task 6 · Signatures &amp; certificates<small>RSA-PSS, Ed25519, X.509</small></button>
  <button class="task" data-run="task7">Task 7 · Blockchain audit record<small>hash chain, tamper detection</small></button>
  <button class="task" data-run="task8">Task 8 · Crypto mathematics<small>GCD, inverse, modpow, finite fields</small></button>
  <h3>Workflow &amp; testing</h3>
  <button class="task" data-run="full">Complete demonstration<small>alice → bob, both cipher suites</small></button>
  <button class="task" data-run="tests">Security tests<small>7 attacks, all must be detected</small></button>
  <button class="task" data-panel="share">Share your own file<small>upload, encrypt, sign, verify, decrypt</small></button>
  <button class="task" data-panel="classical">Try classical ciphers<small>your own text and keys</small></button>
  <button class="task" data-panel="chain">View audit chain<small>blocks recorded on the server</small></button>
</aside>
<main>
  <div class="card" id="panel-share" hidden>
    <h2>Share a file securely (sender alice → receiver bob)</h2>
    <form id="shareForm">
      <label>File (max 2 MB)</label><input type="file" name="file" required>
      <div class="row">
        <div><label>Cipher</label><select name="cipher"><option value="0">AES-256-GCM (block)</option><option value="1">ChaCha20-Poly1305 (stream)</option></select></div>
        <div><label>Key protection</label><select name="transport"><option value="0">RSA-OAEP-SHA256</option><option value="1">X25519 ECDH + HKDF</option></select></div>
        <div><label>Simulate attacker</label><select name="tamper"><option value="none">No attack</option><option value="ciphertext">Flip a ciphertext bit</option><option value="signature">Corrupt signature</option><option value="header">Change file name in header</option></select></div>
      </div>
      <button class="btn" type="submit">Encrypt, send and verify</button>
    </form>
  </div>
  <div class="card" id="panel-classical" hidden>
    <h2>Classical ciphers (educational only)</h2>
    <div class="row">
      <div><label>Plaintext</label><input id="ctext" value="Meet me at the library at 5 PM"></div>
      <div><label>Caesar shift</label><input id="cshift" type="number" value="3" min="1" max="25"></div>
      <div><label>Vigenère key</label><input id="ckey" value="CRYPTO"></div>
    </div>
    <button class="btn" id="cbtn">Encrypt &amp; decrypt</button>
    <table id="ctable" style="margin-top:14px"></table>
  </div>
  <div class="card" id="panel-chain" hidden>
    <h2>Audit chain</h2><p class="status" id="chainStatus"></p>
    <table id="chainTable"></table>
    <button class="btn secondary" id="resetBtn">Reset server keys &amp; chain</button>
  </div>
  <p class="status" id="status">Choose a task on the left. Each button runs the real Python code on the server.</p>
  <pre id="out"><span class="ban">Welcome! What this system does</span>

  Alice sends a file to Bob over an untrusted network. The system:
  <span class="pass">[1]</span> encrypts the file      AES-256-GCM or ChaCha20-Poly1305 (authenticated encryption)
  <span class="pass">[2]</span> protects the key       RSA-OAEP or X25519 ECDH + HKDF
  <span class="pass">[3]</span> proves the sender      RSA-PSS digital signature + X.509 certificate from a test CA
  <span class="pass">[4]</span> checks integrity       SHA-256 before sending and after decryption
  <span class="pass">[5]</span> records the event      blockchain-style audit chain (tamper-evident)

<span class="sec">Suggested order for the demonstration</span>
  1. Task 1 to Task 8 (left)       one button per marked task in the brief
  2. Complete demonstration        the full alice to bob workflow
  3. Security tests                7 attacks, all must be detected
  4. Share your own file           upload any file, optionally simulate an attacker
  5. View audit chain              see every recorded event and its validation</pre>
</main>
</div>
<footer>Academic prototype. Keys are generated fresh on the server and protected with a random per-instance passphrase. Classical ciphers, toy RSA and ElGamal are educational only.</footer>
<script>
const out = document.getElementById('out'), status = document.getElementById('status');
const esc = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function render(text) {
  out.innerHTML = text.split('\n').map(l => {
    const e = esc(l);
    if (/\[PASS\]/.test(l)) return `<span class="pass">${e}</span>`;
    if (/\[FAIL\]|!!/.test(l)) return `<span class="fail">${e}</span>`;
    if (/^={10,}/.test(l)) return `<span class="ban">${e}</span>`;
    if (/^  [A-Z].* - /.test(l) && /TASK|SECURITY|COMPLETE|SENDER|RECEIVER/.test(l)) return `<span class="ban">${e}</span>`;
    if (/^--- /.test(l)) return `<span class="sec">${e}</span>`;
    if (/^\s+\* /.test(l)) return `<span class="note">${e}</span>`;
    return e;
  }).join('\n');
}
function showPanel(name) {
  ['share','classical','chain'].forEach(p => document.getElementById('panel-'+p).hidden = p !== name);
}
function activate(btn) { document.querySelectorAll('button.task').forEach(b => b.classList.toggle('active', b === btn)); }
async function run(name, btn) {
  activate(btn); showPanel(null); status.textContent = 'Running… (RSA key generation can take a few seconds)'; out.textContent = '';
  const t = performance.now();
  try {
    const r = await fetch('/api/run/' + name, {method:'POST'}); const j = await r.json();
    render(j.output || j.error);
    const passes = (j.output.match(/\[PASS\]/g)||[]).length;
    status.textContent = `Finished in ${((performance.now()-t)/1000).toFixed(1)} s · ${passes} checks passed` + (j.ok ? '' : ' · see red lines');
  } catch (e) { status.textContent = 'Request failed: ' + e; }
}
document.querySelectorAll('button[data-run]').forEach(b => b.onclick = () => run(b.dataset.run, b));
document.querySelectorAll('button[data-panel]').forEach(b => b.onclick = () => {
  activate(b); showPanel(b.dataset.panel); out.textContent = ''; status.textContent = '';
  if (b.dataset.panel === 'chain') loadChain();
});
document.getElementById('shareForm').onsubmit = async e => {
  e.preventDefault(); status.textContent = 'Encrypting, signing and verifying…'; out.textContent = '';
  const r = await fetch('/api/share', {method:'POST', body:new FormData(e.target)});
  const j = await r.json();
  if (j.error) { status.textContent = j.error; return; }
  render(j.output); status.textContent = j.ok ? '✅ File accepted by receiver' : '❌ File rejected by receiver (attack detected)';
};
document.getElementById('cbtn').onclick = async () => {
  const r = await fetch('/api/classical', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({text:ctext.value, shift:+cshift.value, key:ckey.value})});
  const j = await r.json();
  document.getElementById('ctable').innerHTML = j.error ? `<tr><td class="fail">${esc(j.error)}</td></tr>` :
    `<tr><th></th><th>Encrypted</th><th>Decrypted</th></tr>
     <tr><td>Caesar (k=${+cshift.value})</td><td class="mono">${esc(j.caesar)}</td><td class="mono">${esc(j.caesar_dec)}</td></tr>
     <tr><td>Vigenère (${esc(ckey.value)})</td><td class="mono">${esc(j.vigenere)}</td><td class="mono">${esc(j.vigenere_dec)}</td></tr>`;
};
async function loadChain() {
  const j = await (await fetch('/api/chain')).json();
  document.getElementById('chainStatus').innerHTML = j.blocks.length ?
    `${j.total} blocks · validation: ${j.valid ? '<span class="pass">VALID</span>' : '<span class="fail">INVALID</span>'} (showing latest 15)` :
    'No blocks yet. Run the complete demonstration or share a file.';
  document.getElementById('chainTable').innerHTML = j.blocks.length ? '<tr><th>#</th><th>Event</th><th>Sender → receiver</th><th>File</th><th>Hash</th></tr>' +
    j.blocks.map(b => `<tr><td>${b.index}</td><td>${esc(b.event.type)}</td><td>${esc((b.event.sender||'')+(b.event.receiver?' → '+b.event.receiver:''))}</td><td>${esc(b.event.file_name||'')}</td><td class="mono">${b.hash.slice(0,20)}…</td></tr>`).join('') : '';
}
document.getElementById('resetBtn').onclick = async () => { await fetch('/api/reset', {method:'POST'}); loadChain(); };
</script>
</body>
</html>
"""
