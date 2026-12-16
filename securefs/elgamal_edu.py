"""Task 4 - Educational ElGamal encryption over Z_p* (NOT used for real files).

Key generation : choose safe prime p = 2q+1, generator g, secret x, public h = g^x mod p
Encryption     : random k;  c1 = g^k mod p,  c2 = m * h^k mod p
Decryption     : s = c1^x mod p;  m = c2 * s^-1 mod p
ElGamal is probabilistic: the same message encrypts differently every time.
"""
import secrets

from .crypto_math import modinv, modpow, random_safe_prime


def find_generator(p: int) -> int:
    """For safe prime p = 2q+1, g generates Z_p* iff g^2 != 1 and g^q != 1 (mod p)."""
    q = (p - 1) // 2
    for g in range(2, p):
        if pow(g, 2, p) != 1 and pow(g, q, p) != 1:
            return g
    raise ValueError("no generator found")


def keygen(p: int = None, g: int = None, bits: int = 128):
    p = p or random_safe_prime(bits)
    g = g or find_generator(p)
    x = secrets.randbelow(p - 3) + 2          # private key in [2, p-2]
    h = modpow(g, x, p)
    return {"p": p, "g": g, "h": h}, {"p": p, "x": x}


def encrypt(m: int, pub, k: int = None):
    p, g, h = pub["p"], pub["g"], pub["h"]
    if not 0 < m < p:
        raise ValueError("message must be in [1, p-1]")
    k = k or secrets.randbelow(p - 3) + 2      # fresh ephemeral key EVERY time
    return modpow(g, k, p), (m * modpow(h, k, p)) % p


def decrypt(c, priv):
    c1, c2 = c
    p, x = priv["p"], priv["x"]
    s = modpow(c1, x, p)
    return (c2 * modinv(s, p)) % p


def int_from_text(t: str) -> int:
    return int.from_bytes(t.encode(), "big")


def text_from_int(n: int) -> str:
    return n.to_bytes((n.bit_length() + 7) // 8, "big").decode()
