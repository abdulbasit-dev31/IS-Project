"""Point the key store at a throw-away directory and create a random passphrase
BEFORE any securefs module is imported (no keys/passphrases in source)."""
import os
import secrets
import tempfile

os.environ.setdefault("SSP_DATA_DIR", tempfile.mkdtemp(prefix="ssp_test_"))
os.environ.setdefault("SSP_PASSPHRASE", secrets.token_hex(16))
PASSPHRASE = os.environ["SSP_PASSPHRASE"].encode()
