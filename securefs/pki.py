"""Set up the demo PKI: a test root CA plus users, each with
  * RSA-3072 key pair  (RSA-OAEP key transport + RSA-PSS signatures) + certificate
  * X25519 key pair    (ECDH key agreement)                           + certificate
All private keys are generated fresh and stored passphrase-encrypted."""
from . import certificates as certs
from . import keystore as ks

DEFAULT_USERS = ("hamza", "ayesha")


def setup_pki(passphrase: bytes, users=DEFAULT_USERS, log=print):
    ks.ensure_dirs()
    ca_key = ks.generate_rsa()
    ca_cert = certs.create_ca(ca_key)
    ks.save_private_key(ca_key, ks.CA_KEY_PATH, passphrase)
    ks.CA_CERT_PATH.write_bytes(certs.to_pem(ca_cert))
    log(f"  Created root CA '{certs.common_name(ca_cert)}' (RSA-{ca_key.key_size}), "
        f"fingerprint {certs.fingerprint(ca_cert)[:32]}...")
    for u in users:
        add_user(u, passphrase, ca_key, ca_cert, log)
    return ca_cert


def add_user(user, passphrase, ca_key, ca_cert, log=print):
    rsa_key = ks.generate_rsa()
    x_key = ks.generate_x25519()
    ks.save_private_key(rsa_key, ks.user_key_path(user, "rsa"), passphrase)
    ks.save_private_key(x_key, ks.user_key_path(user, "x25519"), passphrase)
    for kind, key in (("rsa", rsa_key), ("x25519", x_key)):
        cert = certs.issue_certificate(ca_key, ca_cert, user, key.public_key())
        ks.user_cert_path(user, kind).write_bytes(certs.to_pem(cert))
        log(f"  User '{user}': {certs.key_description(cert):<10} key generated, certificate "
            f"serial {hex(cert.serial_number)[:14]}... issued")


def pki_exists(users=DEFAULT_USERS):
    paths = [ks.CA_CERT_PATH] + [ks.user_cert_path(u, k) for u in users for k in ("rsa", "x25519")]
    return all(p.exists() for p in paths)


def load_ca_cert():
    return certs.from_pem(ks.CA_CERT_PATH.read_bytes())


def load_cert(user, kind):
    return certs.from_pem(ks.user_cert_path(user, kind).read_bytes())


def load_private(user, kind, passphrase):
    return ks.load_private_key(ks.user_key_path(user, kind), passphrase)
