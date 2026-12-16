"""Task 5 - Elliptic Curve Cryptography: ECDH key agreement + HKDF.

X25519  : ECDH on Curve25519 (RFC 7748) - used in the file workflow.
P-256   : ECDH on NIST P-256 (secp256r1) - shown for comparison.
HKDF    : RFC 5869 extract-and-expand KDF turns the raw shared secret into a
          uniformly random 256-bit symmetric key bound to a context string.
"""
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def hkdf_sha256(shared_secret: bytes, salt: bytes, info: bytes, length=32) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(shared_secret)


def x25519_keypair():
    priv = x25519.X25519PrivateKey.generate()
    return priv, priv.public_key()


def x25519_shared(priv, peer_pub) -> bytes:
    return priv.exchange(peer_pub)


def p256_keypair():
    priv = ec.generate_private_key(ec.SECP256R1())
    return priv, priv.public_key()


def p256_shared(priv, peer_pub) -> bytes:
    return priv.exchange(ec.ECDH(), peer_pub)


def ecies_sender_key(receiver_pub, context: bytes):
    """Ephemeral-static ECDH (ECIES style) used by the sender:
    returns (file_key, ephemeral_public_key, salt)."""
    eph_priv, eph_pub = x25519_keypair()
    salt = os.urandom(16)
    key = hkdf_sha256(eph_priv.exchange(receiver_pub), salt, context)
    return key, eph_pub, salt


def ecies_receiver_key(receiver_priv, eph_pub, salt: bytes, context: bytes) -> bytes:
    return hkdf_sha256(receiver_priv.exchange(eph_pub), salt, context)


# NIST SP 800-57 Part 1 Rev.5, Table 2 - comparable security strengths
KEY_SIZE_TABLE = [
    # (security bits, symmetric, RSA/DH modulus, ECC key)
    (80, "2TDEA", 1024, "160-223"),
    (112, "3TDEA", 2048, "224-255"),
    (128, "AES-128", 3072, "256-383"),
    (192, "AES-192", 7680, "384-511"),
    (256, "AES-256", 15360, "512+"),
]
