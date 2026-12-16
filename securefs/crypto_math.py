"""Task 8 - Cryptographic mathematics (EDUCATIONAL implementations).

GCD (Euclid), extended Euclid, modular inverse, square-and-multiply modular
exponentiation, Miller-Rabin primality, toy RSA, and finite-field arithmetic
in GF(p), GF(2^8) (the AES field) and on a small elliptic curve over GF(p).
"""
import secrets


# ---------------------------------------------------------------- GCD
def gcd(a: int, b: int, trace=None) -> int:
    """Euclid: gcd(a, b) = gcd(b, a mod b)."""
    while b:
        if trace is not None:
            trace.append(f"{a} = {a // b} x {b} + {a % b}")
        a, b = b, a % b
    return abs(a)


def egcd(a: int, b: int):
    """Extended Euclid: returns (g, x, y) with a*x + b*y = g = gcd(a, b)."""
    old_r, r = a, b
    old_x, x = 1, 0
    old_y, y = 0, 1
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_x, x = x, old_x - q * x
        old_y, y = y, old_y - q * y
    return old_r, old_x, old_y


def modinv(a: int, m: int) -> int:
    """a^-1 mod m exists iff gcd(a, m) = 1."""
    g, x, _ = egcd(a % m, m)
    if g != 1:
        raise ValueError(f"{a} has no inverse modulo {m} (gcd = {g})")
    return x % m


# ------------------------------------------------- modular exponentiation
def modpow(base: int, exp: int, mod: int, trace=None) -> int:
    """Left-to-right square-and-multiply: O(log exp) multiplications."""
    if mod == 1:
        return 0
    result = 1
    base %= mod
    for bit in bin(exp)[2:]:
        result = (result * result) % mod                     # square
        step = f"bit {bit}: square -> {result}"
        if bit == "1":
            result = (result * base) % mod                   # multiply
            step += f", multiply by {base} -> {result}"
        if trace is not None:
            trace.append(step)
    return result


# ------------------------------------------------------------ primality
_SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]


def is_probable_prime(n: int, rounds: int = 40) -> bool:
    """Miller-Rabin; error probability <= 4^-rounds for composite n."""
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def random_prime(bits: int) -> int:
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if is_probable_prime(c):
            return c


def random_safe_prime(bits: int) -> int:
    """p = 2q + 1 with q prime (used by the toy ElGamal group)."""
    while True:
        q = random_prime(bits - 1)
        p = 2 * q + 1
        if is_probable_prime(p):
            return p


# --------------------------------------------------------------- toy RSA
def toy_rsa(p=61, q=53, e=17):
    """Textbook RSA with tiny primes - shows every number. NOT secure."""
    n = p * q
    phi = (p - 1) * (q - 1)
    if gcd(e, phi) != 1:
        raise ValueError("e must be coprime to phi(n)")
    d = modinv(e, phi)
    return {"p": p, "q": q, "n": n, "phi": phi, "e": e, "d": d}


def toy_rsa_encrypt(m, k):  return modpow(m, k["e"], k["n"])
def toy_rsa_decrypt(c, k):  return modpow(c, k["d"], k["n"])


def rsa_crt_decrypt(c, k):
    """RSA decryption with the Chinese Remainder Theorem (~4x faster)."""
    p, q, d = k["p"], k["q"], k["d"]
    mp, mq = pow(c, d % (p - 1), p), pow(c, d % (q - 1), q)
    h = (modinv(q, p) * (mp - mq)) % p
    return mq + h * q


# ---------------------------------------------------- finite field GF(p)
def gfp_tables(p: int):
    """Addition/multiplication tables and inverses of the prime field GF(p)."""
    add = [[(a + b) % p for b in range(p)] for a in range(p)]
    mul = [[(a * b) % p for b in range(p)] for a in range(p)]
    inv = {a: modinv(a, p) for a in range(1, p)}
    return add, mul, inv


# ---------------------------------------------------- binary field GF(2^8)
AES_POLY = 0x11B   # x^8 + x^4 + x^3 + x + 1 (irreducible)


def gf256_add(a, b):
    return a ^ b                       # addition = XOR (characteristic 2)


def xtime(a):
    a <<= 1
    return (a ^ AES_POLY) & 0xFF if a & 0x100 else a


def gf256_mul(a, b):
    """Russian-peasant multiplication modulo the AES polynomial."""
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = xtime(a)
        b >>= 1
    return r


def gf256_inv(a):
    """a^254 = a^-1 in GF(2^8) (Fermat: a^(2^8-1) = 1). 0 maps to 0 as in AES."""
    if a == 0:
        return 0
    r, e = 1, 254
    while e:
        if e & 1:
            r = gf256_mul(r, a)
        a = gf256_mul(a, a)
        e >>= 1
    return r


# ------------------------------------- toy elliptic curve over GF(p)
class ToyCurve:
    """y^2 = x^3 + a x + b over GF(p). Point at infinity is None."""

    def __init__(self, a=2, b=2, p=17):
        self.a, self.b, self.p = a, b, p

    def on_curve(self, P):
        if P is None:
            return True
        x, y = P
        return (y * y - (x ** 3 + self.a * x + self.b)) % self.p == 0

    def add(self, P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        p = self.p
        (x1, y1), (x2, y2) = P, Q
        if x1 == x2 and (y1 + y2) % p == 0:
            return None                                       # P + (-P) = O
        if P == Q:
            s = (3 * x1 * x1 + self.a) * modinv(2 * y1, p) % p   # tangent slope
        else:
            s = (y2 - y1) * modinv(x2 - x1, p) % p              # chord slope
        x3 = (s * s - x1 - x2) % p
        return (x3, (s * (x1 - x3) - y1) % p)

    def mul(self, k, P):
        """Double-and-add scalar multiplication k*P."""
        R = None
        while k:
            if k & 1:
                R = self.add(R, P)
            P = self.add(P, P)
            k >>= 1
        return R

    def order(self, P):
        n, Q = 1, P
        while Q is not None:
            Q = self.add(Q, P)
            n += 1
        return n
