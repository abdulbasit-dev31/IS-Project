"""Task 6 - Digital signatures: RSA-PSS (SHA-256) and Ed25519."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

PSS = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)


def rsa_pss_sign(private_key, data: bytes) -> bytes:
    return private_key.sign(data, PSS, hashes.SHA256())


def rsa_pss_verify(public_key, signature: bytes, data: bytes) -> bool:
    try:
        public_key.verify(signature, data, PSS, hashes.SHA256())
        return True
    except InvalidSignature:
        return False


def ed25519_sign(private_key, data: bytes) -> bytes:
    return private_key.sign(data)


def ed25519_verify(public_key, signature: bytes, data: bytes) -> bool:
    try:
        public_key.verify(signature, data)
        return True
    except InvalidSignature:
        return False
