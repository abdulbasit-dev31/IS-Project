"""Task 4 - RSA key pairs and RSA-OAEP key transport of the symmetric file key."""
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(), label=None)


def rsa_oaep_encrypt(public_key, data: bytes) -> bytes:
    """Wrap (encrypt) a short secret such as a 32-byte AES key."""
    return public_key.encrypt(data, OAEP)


def rsa_oaep_decrypt(private_key, data: bytes) -> bytes:
    """Raises ValueError on a wrong key or modified ciphertext."""
    return private_key.decrypt(data, OAEP)


def max_oaep_plaintext(public_key) -> int:
    # k - 2*hLen - 2 bytes  (k = modulus bytes, hLen = 32 for SHA-256)
    return public_key.key_size // 8 - 2 * 32 - 2
