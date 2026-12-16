"""Task 2 - Stream and block cipher file encryption (authenticated encryption).

* AES-256-GCM        : AES block cipher in Galois/Counter mode (AEAD).
* ChaCha20-Poly1305  : ChaCha20 stream cipher + Poly1305 MAC (AEAD, RFC 8439).
* Raw ChaCha20       : stream cipher WITHOUT a MAC - used only to *demonstrate*
                       keystream XOR and why authentication is needed.

Keys come from the OS CSPRNG (os.urandom / secrets).  Every encryption uses a
fresh random 96-bit nonce; a per-process registry additionally refuses any
(key, nonce) pair that has been used before, enforcing "never reuse a nonce
with the same key".
"""
import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

AES_GCM = "AES-256-GCM"
CHACHA20_POLY1305 = "ChaCha20-Poly1305"
CIPHERS = (AES_GCM, CHACHA20_POLY1305)

KEY_BYTES = 32      # 256-bit keys
NONCE_BYTES = 12    # 96-bit nonces (recommended size for both AEADs)
TAG_BYTES = 16      # 128-bit authentication tag appended to ciphertext

__all__ = ["InvalidTag", "AES_GCM", "CHACHA20_POLY1305", "CIPHERS",
           "generate_key", "generate_nonce", "aead_encrypt", "aead_decrypt",
           "NonceReuseError", "chacha20_stream_xor"]


class NonceReuseError(ValueError):
    pass


_used_nonces = set()   # {(sha256(key), nonce)} - never stores the key itself


def generate_key() -> bytes:
    return os.urandom(KEY_BYTES)


def generate_nonce() -> bytes:
    return os.urandom(NONCE_BYTES)


def _register_nonce(key: bytes, nonce: bytes):
    fp = (hashlib.sha256(key).digest(), nonce)
    if fp in _used_nonces:
        raise NonceReuseError("Nonce already used with this key - refusing to encrypt")
    _used_nonces.add(fp)


def _aead(alg: str, key: bytes):
    if len(key) != KEY_BYTES:
        raise ValueError("key must be 256 bits")
    if alg == AES_GCM:
        return AESGCM(key)
    if alg == CHACHA20_POLY1305:
        return ChaCha20Poly1305(key)
    raise ValueError(f"unknown cipher {alg!r}")


def aead_encrypt(alg: str, key: bytes, plaintext: bytes, aad: bytes = b"", nonce: bytes = None):
    """Return (nonce, ciphertext||tag). AAD is authenticated but not encrypted."""
    nonce = nonce or generate_nonce()
    _register_nonce(key, nonce)
    return nonce, _aead(alg, key).encrypt(nonce, plaintext, aad or None)


def aead_decrypt(alg: str, key: bytes, nonce: bytes, ciphertext: bytes, aad: bytes = b"") -> bytes:
    """Raises cryptography.exceptions.InvalidTag if key, nonce, data or AAD is wrong."""
    return _aead(alg, key).decrypt(nonce, ciphertext, aad or None)


def chacha20_stream_xor(key: bytes, nonce16: bytes, data: bytes) -> bytes:
    """Raw ChaCha20 (no MAC). Encryption and decryption are the same XOR operation.
    nonce16 = 4-byte little-endian block counter || 12-byte nonce (library format)."""
    c = Cipher(algorithms.ChaCha20(key, nonce16), mode=None).encryptor()
    return c.update(data) + c.finalize()


def chacha20_keystream(key: bytes, nonce16: bytes, n: int) -> bytes:
    return chacha20_stream_xor(key, nonce16, b"\x00" * n)
