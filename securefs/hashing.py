"""Task 3 - SHA-256 hashing and integrity verification."""
import hashlib
import hmac

CHUNK = 64 * 1024


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path) -> str:
    """Stream the file in 64 KiB chunks so large files do not need to fit in RAM."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def hashes_match(h1: str, h2: str) -> bool:
    """Constant-time comparison (avoids timing side channels)."""
    return hmac.compare_digest(h1.lower(), h2.lower())


def bit_difference(hex1: str, hex2: str) -> int:
    return bin(int(hex1, 16) ^ int(hex2, 16)).count("1")


def avalanche_demo(data: bytes):
    """Flip ONE bit of the input and count how many of the 256 output bits change."""
    flipped = bytearray(data)
    flipped[0] ^= 0x01
    h1, h2 = sha256_bytes(data), sha256_bytes(bytes(flipped))
    return h1, h2, bit_difference(h1, h2)
