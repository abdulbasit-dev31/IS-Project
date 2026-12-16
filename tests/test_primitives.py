"""Unit tests: Tasks 1, 2, 3, 5, 8 (primitives and maths)."""
import unittest

from tests import _env  # noqa: F401
from securefs import classical, crypto_math as cm, ecc, elgamal_edu, hashing, symmetric


class TestClassical(unittest.TestCase):
    def test_caesar_roundtrip(self):
        self.assertEqual(classical.caesar_encrypt("Hello, World!", 3), "Khoor, Zruog!")
        self.assertEqual(classical.caesar_decrypt("Khoor, Zruog!", 3), "Hello, World!")

    def test_vigenere_known_vector(self):
        # classic textbook vector
        self.assertEqual(classical.vigenere_encrypt("ATTACKATDAWN", "LEMON"), "LXFOPVEFRNHR")
        self.assertEqual(classical.vigenere_decrypt("LXFOPVEFRNHR", "LEMON"), "ATTACKATDAWN")

    def test_brute_force_finds_key(self):
        c = classical.caesar_encrypt("attack at dawn", 7)
        self.assertIn((7, "attack at dawn"), classical.caesar_brute_force(c))


class TestSymmetric(unittest.TestCase):
    def setUp(self):
        self.data = b"secret file contents" * 50

    def test_aead_roundtrip_both_ciphers(self):
        for alg in symmetric.CIPHERS:
            k = symmetric.generate_key()
            n, ct = symmetric.aead_encrypt(alg, k, self.data, b"hdr")
            self.assertEqual(len(n), 12)
            self.assertEqual(len(ct), len(self.data) + 16)
            self.assertEqual(symmetric.aead_decrypt(alg, k, n, ct, b"hdr"), self.data)

    def test_wrong_key_fails(self):
        for alg in symmetric.CIPHERS:
            n, ct = symmetric.aead_encrypt(alg, symmetric.generate_key(), self.data)
            with self.assertRaises(symmetric.InvalidTag):
                symmetric.aead_decrypt(alg, symmetric.generate_key(), n, ct)

    def test_modified_ciphertext_fails(self):
        for alg in symmetric.CIPHERS:
            k = symmetric.generate_key()
            n, ct = symmetric.aead_encrypt(alg, k, self.data)
            bad = bytearray(ct); bad[3] ^= 1
            with self.assertRaises(symmetric.InvalidTag):
                symmetric.aead_decrypt(alg, k, n, bytes(bad))

    def test_modified_aad_fails(self):
        k = symmetric.generate_key()
        n, ct = symmetric.aead_encrypt(symmetric.AES_GCM, k, self.data, b"a")
        with self.assertRaises(symmetric.InvalidTag):
            symmetric.aead_decrypt(symmetric.AES_GCM, k, n, ct, b"b")

    def test_nonce_reuse_refused(self):
        k = symmetric.generate_key()
        n, _ = symmetric.aead_encrypt(symmetric.CHACHA20_POLY1305, k, b"x")
        with self.assertRaises(symmetric.NonceReuseError):
            symmetric.aead_encrypt(symmetric.CHACHA20_POLY1305, k, b"y", nonce=n)

    def test_fresh_keys_and_nonces(self):
        self.assertNotEqual(symmetric.generate_key(), symmetric.generate_key())
        self.assertNotEqual(symmetric.generate_nonce(), symmetric.generate_nonce())

    def test_raw_chacha20_is_xor(self):
        k, n = symmetric.generate_key(), bytes(16)
        ct = symmetric.chacha20_stream_xor(k, n, self.data)
        self.assertEqual(symmetric.chacha20_stream_xor(k, n, ct), self.data)

    def test_chacha20_rfc8439_keystream(self):
        # RFC 8439 section 2.4.2 test vector (block counter = 1)
        key = bytes(range(32))
        nonce16 = (1).to_bytes(4, "little") + bytes.fromhex("000000000000004a00000000")
        pt = (b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip "
              b"for the future, sunscreen would be it.")
        ct = symmetric.chacha20_stream_xor(key, nonce16, pt)
        self.assertEqual(ct[:16].hex(), "6e2e359a2568f98041ba0728dd0d6981")


class TestHashing(unittest.TestCase):
    def test_sha256_known_vector(self):
        self.assertEqual(hashing.sha256_bytes(b"abc"),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_file_hash_and_compare(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"hello")
        try:
            h = hashing.sha256_file(f.name)
            self.assertTrue(hashing.hashes_match(h, hashing.sha256_bytes(b"hello")))
            self.assertFalse(hashing.hashes_match(h, hashing.sha256_bytes(b"hellO")))
        finally:
            os.unlink(f.name)

    def test_avalanche(self):
        _, _, diff = hashing.avalanche_demo(b"some input data")
        self.assertTrue(80 < diff < 176)


class TestECC(unittest.TestCase):
    def test_x25519_and_hkdf(self):
        a, A = ecc.x25519_keypair(); b, B = ecc.x25519_keypair()
        self.assertEqual(ecc.x25519_shared(a, B), ecc.x25519_shared(b, A))
        k1 = ecc.hkdf_sha256(ecc.x25519_shared(a, B), b"s", b"i")
        k2 = ecc.hkdf_sha256(ecc.x25519_shared(b, A), b"s", b"i")
        self.assertEqual(k1, k2); self.assertEqual(len(k1), 32)
        self.assertNotEqual(k1, ecc.hkdf_sha256(ecc.x25519_shared(a, B), b"s", b"other"))

    def test_p256(self):
        a, A = ecc.p256_keypair(); b, B = ecc.p256_keypair()
        self.assertEqual(ecc.p256_shared(a, B), ecc.p256_shared(b, A))

    def test_ecies(self):
        r, R = ecc.x25519_keypair()
        k, eph, salt = ecc.ecies_sender_key(R, b"ctx")
        self.assertEqual(k, ecc.ecies_receiver_key(r, eph, salt, b"ctx"))


class TestMath(unittest.TestCase):
    def test_gcd_egcd_inverse(self):
        self.assertEqual(cm.gcd(1071, 462), 21)
        g, x, y = cm.egcd(240, 46)
        self.assertEqual((g, 240 * x + 46 * y), (2, 2))
        self.assertEqual(cm.modinv(17, 3120), 2753)
        with self.assertRaises(ValueError):
            cm.modinv(6, 9)

    def test_modpow_matches_builtin(self):
        for b, e, m in [(65, 17, 3233), (2, 1000, 1009), (123456789, 65537, 2 ** 61 - 1)]:
            self.assertEqual(cm.modpow(b, e, m), pow(b, e, m))

    def test_miller_rabin(self):
        self.assertTrue(cm.is_probable_prime(2 ** 127 - 1))
        self.assertFalse(cm.is_probable_prime(561))
        self.assertFalse(cm.is_probable_prime(2 ** 127 + 1))

    def test_toy_rsa(self):
        k = cm.toy_rsa()
        for m in (0, 1, 65, 3000):
            c = cm.toy_rsa_encrypt(m, k)
            self.assertEqual(cm.toy_rsa_decrypt(c, k), m)
            self.assertEqual(cm.rsa_crt_decrypt(c, k), m)

    def test_gf256(self):
        self.assertEqual(cm.gf256_mul(0x57, 0x83), 0xC1)      # FIPS-197 4.2
        self.assertEqual(cm.gf256_mul(0x57, 0x13), 0xFE)
        for a in range(1, 256):
            self.assertEqual(cm.gf256_mul(a, cm.gf256_inv(a)), 1)

    def test_gfp_inverses(self):
        _, mul, inv = cm.gfp_tables(11)
        for a, b in inv.items():
            self.assertEqual(mul[a][b], 1)

    def test_toy_curve(self):
        E = cm.ToyCurve(2, 2, 17)
        self.assertEqual(E.add((5, 1), (5, 1)), (6, 3))
        self.assertEqual(E.order((5, 1)), 19)
        self.assertEqual(E.mul(3, E.mul(7, (5, 1))), E.mul(7, E.mul(3, (5, 1))))

    def test_elgamal(self):
        pub, priv = elgamal_edu.keygen(p=467, g=2)
        for m in (1, 100, 466):
            self.assertEqual(elgamal_edu.decrypt(elgamal_edu.encrypt(m, pub), priv), m)
        pub, priv = elgamal_edu.keygen(bits=96)
        m = elgamal_edu.int_from_text("HI")
        self.assertEqual(elgamal_edu.text_from_int(
            elgamal_edu.decrypt(elgamal_edu.encrypt(m, pub), priv)), "HI")


if __name__ == "__main__":
    unittest.main()
