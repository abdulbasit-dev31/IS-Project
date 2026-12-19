#!/usr/bin/env python3
"""Secure File Sharing and Digital Authentication System - entry point.

Interactive menu:      python main.py
Non-interactive demos: python main.py --demo all | task1 ... task8 | send | receive | full | tests | setup
"""
import argparse
import sys

from securefs import demos
from securefs.ui import banner, bold, cyan, red

MENU = [
    ("0", "Setup: create test CA + users (hamza, ayesha)", demos.setup_menu),
    ("1", "Task 1  Classical ciphers (Caesar / Vigenere)", demos.task1_classical),
    ("2", "Task 2  File encryption: ChaCha20, AES-GCM, ChaCha20-Poly1305", demos.task2_symmetric),
    ("3", "Task 3  SHA-256 integrity verification", demos.task3_hash),
    ("4", "Task 4  RSA-OAEP, ElGamal, key distribution & MITM", demos.task4_public_key),
    ("5", "Task 5  ECC: ECDH + HKDF, ECC vs RSA", demos.task5_ecc),
    ("6", "Task 6  Digital signatures & certificates", demos.task6_signatures),
    ("7", "Task 7  Blockchain audit record", demos.task7_blockchain),
    ("8", "Task 8  Cryptographic mathematics", demos.task8_math),
    ("S", "SENDER:   encrypt, sign and share a file", demos.sender_menu),
    ("R", "RECEIVER: verify, decrypt and check a package", demos.receiver_menu),
    ("F", "Full demonstration (suggested flow)", demos.full_demo),
    ("T", "Security tests (wrong key, altered file, bad signature, ...)", demos.security_tests),
]

DEMOS = {
    "setup": demos.setup_menu, "task1": demos.task1_classical, "task2": demos.task2_symmetric,
    "task3": demos.task3_hash, "task4": demos.task4_public_key, "task5": demos.task5_ecc,
    "task6": demos.task6_signatures, "task7": demos.task7_blockchain, "task8": demos.task8_math,
    "send": demos.sender_menu, "receive": demos.receiver_menu, "full": demos.full_demo,
    "tests": demos.security_tests,
}


def interactive():
    demos.INTERACTIVE["on"] = True
    while True:
        banner("Secure File Sharing & Digital Authentication System")
        for key, label, _ in MENU:
            print(f"   {bold(cyan(key))}. {label}")
        print(f"   {bold(cyan('Q'))}. Quit")
        choice = input("\n  Select option: ").strip().upper()
        if choice == "Q":
            return
        action = next((fn for k, _, fn in MENU if k == choice), None)
        if not action:
            print(red("  Invalid choice")); continue
        try:
            action()
        except KeyboardInterrupt:
            print(red("\n  Cancelled"))
        except Exception as e:                       # keep the menu alive in a demo
            print(red(f"  Error: {type(e).__name__}: {e}"))
        input("\n  Press Enter to return to the menu...")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--demo", choices=list(DEMOS) + ["all"], help="run a demo non-interactively")
    a = ap.parse_args()
    if not a.demo:
        return interactive()
    names = ["task1", "task2", "task3", "task4", "task5", "task6", "task7", "task8",
             "full", "tests"] if a.demo == "all" else [a.demo]
    ok = True
    for n in names:
        r = DEMOS[n]()
        ok = ok and r is not False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
