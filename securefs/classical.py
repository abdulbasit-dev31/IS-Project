"""Task 1 - Classical ciphers (EDUCATIONAL ONLY - never used to protect files).

Caesar:   C = (P + k) mod 26          P = (C - k) mod 26
Vigenere: C_i = (P_i + K_(i mod m)) mod 26   (polyalphabetic shift)
Non-letters are passed through unchanged and letter case is preserved.
"""
import string

ALPHA = string.ascii_uppercase


def _shift_char(ch, k):
    if ch.isupper():
        return chr((ord(ch) - 65 + k) % 26 + 65)
    if ch.islower():
        return chr((ord(ch) - 97 + k) % 26 + 97)
    return ch


def caesar_encrypt(text: str, shift: int) -> str:
    return "".join(_shift_char(c, shift) for c in text)


def caesar_decrypt(text: str, shift: int) -> str:
    return caesar_encrypt(text, -shift)


def caesar_brute_force(ciphertext: str):
    """Only 25 possible keys -> exhaustive key search breaks Caesar instantly."""
    return [(k, caesar_decrypt(ciphertext, k)) for k in range(1, 26)]


def _vigenere_shifts(key: str):
    key = [c for c in key.upper() if c.isalpha()]
    if not key:
        raise ValueError("Vigenere key must contain at least one letter")
    return [ord(c) - 65 for c in key]


def _vigenere(text: str, key: str, sign: int) -> str:
    shifts = _vigenere_shifts(key)
    out, i = [], 0
    for ch in text:
        if ch.isalpha():
            out.append(_shift_char(ch, sign * shifts[i % len(shifts)]))
            i += 1          # key only advances on letters
        else:
            out.append(ch)
    return "".join(out)


def vigenere_encrypt(text: str, key: str) -> str:
    return _vigenere(text, key, +1)


def vigenere_decrypt(text: str, key: str) -> str:
    return _vigenere(text, key, -1)


def letter_frequencies(text: str, top=5):
    """Shows why monoalphabetic ciphers leak: frequency pattern survives."""
    letters = [c.upper() for c in text if c.isalpha()]
    counts = {}
    for c in letters:
        counts[c] = counts.get(c, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
