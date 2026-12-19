"""Integration tests: Tasks 4, 6, 7 and the full sender -> receiver workflow."""
import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._env import PASSPHRASE
from securefs import (blockchain, certificates as certs, hashing, keystore as ks, pki, pubkey,
                      signatures, symmetric, workflow)

QUIET = lambda *_: None
SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "project_report.txt"


def setUpModule():
    if not pki.pki_exists():
        pki.setup_pki(PASSPHRASE, log=QUIET)


class TestRSA(unittest.TestCase):
    def test_oaep_wrap_unwrap(self):
        priv = pki.load_private("ayesha", "rsa", PASSPHRASE)
        k = symmetric.generate_key()
        w = pubkey.rsa_oaep_encrypt(priv.public_key(), k)
        self.assertEqual(pubkey.rsa_oaep_decrypt(priv, w), k)
        with self.assertRaises(ValueError):
            pubkey.rsa_oaep_decrypt(pki.load_private("hamza", "rsa", PASSPHRASE), w)

    def test_private_keys_encrypted_on_disk(self):
        pem = ks.user_key_path("hamza", "rsa").read_bytes()
        self.assertIn(b"ENCRYPTED PRIVATE KEY", pem)
        with self.assertRaises((ValueError, TypeError)):
            ks.load_private_key(ks.user_key_path("hamza", "rsa"), b"wrong-passphrase")


class TestSignatures(unittest.TestCase):
    def test_rsa_pss(self):
        priv = pki.load_private("hamza", "rsa", PASSPHRASE)
        s = signatures.rsa_pss_sign(priv, b"data")
        self.assertTrue(signatures.rsa_pss_verify(priv.public_key(), s, b"data"))
        self.assertFalse(signatures.rsa_pss_verify(priv.public_key(), s, b"Data"))

    def test_ed25519(self):
        k = ks.generate_ed25519()
        s = signatures.ed25519_sign(k, b"data")
        self.assertEqual(len(s), 64)
        self.assertTrue(signatures.ed25519_verify(k.public_key(), s, b"data"))
        self.assertFalse(signatures.ed25519_verify(k.public_key(), s, b"data!"))


class TestCertificates(unittest.TestCase):
    def setUp(self):
        self.ca = pki.load_ca_cert()
        self.ca_key = ks.load_private_key(ks.CA_KEY_PATH, PASSPHRASE)

    def test_user_certs_valid(self):
        for u in ("hamza", "ayesha"):
            for kind in ("rsa", "x25519"):
                ok, checks = certs.verify_certificate(pki.load_cert(u, kind), self.ca, u)
                self.assertTrue(ok, checks)

    def test_identity_mismatch(self):
        self.assertFalse(certs.verify_certificate(pki.load_cert("ayesha", "rsa"), self.ca, "hamza")[0])

    def test_expired(self):
        k = ks.generate_rsa(2048)
        c = certs.issue_certificate(self.ca_key, self.ca, "hamza", k.public_key(), days=1,
                                    not_before=dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10))
        self.assertFalse(certs.verify_certificate(c, self.ca, "hamza")[0])

    def test_untrusted_issuer(self):
        k = ks.generate_rsa(2048)
        self.assertFalse(certs.verify_certificate(certs.self_signed_certificate(k, "hamza"),
                                                  self.ca, "hamza")[0])


class TestAuditChain(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.chain = blockchain.AuditChain(self.dir / "c.json", difficulty=2)
        for i in range(3):
            self.chain.add_event({"type": "FILE_SHARED", "file_name": f"f{i}"})

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_valid_and_persisted(self):
        self.assertTrue(self.chain.validate()[0])
        reloaded = blockchain.AuditChain(self.dir / "c.json", difficulty=2)
        self.assertEqual(len(reloaded), 4)
        self.assertTrue(reloaded.validate()[0])
        for i in range(1, 4):
            self.assertEqual(reloaded.blocks[i]["previous_hash"], reloaded.blocks[i - 1]["hash"])

    def test_tamper_detected(self):
        self.chain.blocks[1]["event"]["file_name"] = "evil"
        self.assertFalse(self.chain.validate()[0])

    def test_rehash_detected(self):
        self.chain.blocks[1]["event"]["file_name"] = "evil"
        blockchain.mine(self.chain.blocks[1], 2)
        ok, problems = self.chain.validate()
        self.assertFalse(ok)
        self.assertTrue(any("previous_hash" in p for p in problems))

    def test_deleted_block_detected(self):
        del self.chain.blocks[2]
        self.assertFalse(self.chain.validate()[0])


class TestWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp())
        cls.chain = blockchain.AuditChain(cls.out / "audit.json", difficulty=2)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out)

    def _send(self, cipher=symmetric.AES_GCM, transport=workflow.RSA_OAEP):
        return workflow.send_file("hamza", "ayesha", SAMPLE, PASSPHRASE, cipher, transport,
                                  self.chain, outdir=self.out, log=QUIET)

    def _recv(self, pkg, **kw):
        return workflow.receive_package("ayesha", pkg, PASSPHRASE, outdir=self.out / "in",
                                        log=QUIET, **kw)

    def test_all_cipher_transport_combinations(self):
        for c in symmetric.CIPHERS:
            for t in workflow.TRANSPORTS:
                res = self._recv(self._send(c, t), chain=self.chain)
                self.assertTrue(res["ok"], (c, t, res["checks"]))
                self.assertEqual(Path(res["output"]).read_bytes(), SAMPLE.read_bytes())
                self.assertEqual(hashing.sha256_file(res["output"]), hashing.sha256_file(SAMPLE))
        self.assertTrue(self.chain.validate()[0])

    def _tamper(self, fn):
        pkg = self._send()
        p = json.loads(pkg.read_text()); fn(p)
        pkg.write_text(json.dumps(p))
        return self._recv(pkg)

    def test_wrong_key(self):
        res = self._recv(self._send(), override_private_key=ks.generate_rsa(2048))
        self.assertFalse(res["ok"])

    def test_wrong_receiver(self):
        res = workflow.receive_package("hamza", self._send(), PASSPHRASE, log=QUIET)
        self.assertFalse(res["ok"])

    def test_altered_ciphertext(self):
        def f(p):
            b = bytearray(workflow.b64d(p["ciphertext"])); b[0] ^= 1
            p["ciphertext"] = workflow.b64e(bytes(b))
        self.assertFalse(self._tamper(f)["ok"])

    def test_altered_header(self):
        self.assertFalse(self._tamper(lambda p: p["header"].update(file_name="x.exe"))["ok"])

    def test_invalid_signature(self):
        def f(p):
            s = bytearray(workflow.b64d(p["signature"]["value"])); s[-1] ^= 1
            p["signature"]["value"] = workflow.b64e(bytes(s))
        self.assertFalse(self._tamper(f)["ok"])

    def test_forged_sender_certificate(self):
        def f(p):
            m = ks.generate_rsa(2048)
            p["signature"]["value"] = workflow.b64e(signatures.rsa_pss_sign(
                m, workflow.signed_data(p["header"], workflow.b64d(p["ciphertext"]))))
            p["sender_certificate"] = certs.to_pem(certs.self_signed_certificate(m, "hamza")).decode()
        self.assertFalse(self._tamper(f)["ok"])

    def test_rejection_is_audited(self):
        pkg = self._send()
        p = json.loads(pkg.read_text()); p["header"]["file_size"] += 1
        pkg.write_text(json.dumps(p))
        n = len(self.chain)
        res = self._recv(pkg, chain=self.chain)
        self.assertFalse(res["ok"])
        self.assertEqual(self.chain.blocks[n]["event"]["type"], "FILE_REJECTED")


if __name__ == "__main__":
    unittest.main()
