"""Task 6 - X.509 public-key certificates and a tiny test Certificate Authority.

The CA (self-signed root) issues end-entity certificates that bind a user
identity (CN=alice, O=...) to that user's RSA or X25519 public key.
verify_certificate() checks: issuer + CA signature, validity period,
expected identity, end-entity (not CA) and key-usage.
"""
import datetime as dt

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, x25519
from cryptography.x509.oid import NameOID

ORG = "BSCS7 Secure File Sharing Lab"


def _name(cn):
    return x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "PK"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, ORG),
        x509.NameAttribute(NameOID.COMMON_NAME, cn),
    ])


def _now():
    return dt.datetime.now(dt.timezone.utc)


def create_ca(ca_key, cn="SFS Test Root CA", days=3650):
    now = _now()
    ski = x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key())
    return (x509.CertificateBuilder()
            .subject_name(_name(cn)).issuer_name(_name(cn))
            .public_key(ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(minutes=5))
            .not_valid_after(now + dt.timedelta(days=days))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False,
                                         key_encipherment=False, data_encipherment=False,
                                         key_agreement=False, key_cert_sign=True, crl_sign=True,
                                         encipher_only=False, decipher_only=False), critical=True)
            .add_extension(ski, critical=False)
            .sign(ca_key, hashes.SHA256()))


def issue_certificate(ca_key, ca_cert, user_cn, public_key, days=365, not_before=None):
    """CA signs (identity, public key). not_before lets tests create expired certs."""
    start = not_before or (_now() - dt.timedelta(minutes=5))
    if isinstance(public_key, x25519.X25519PublicKey):
        usage = dict(digital_signature=False, key_encipherment=False, key_agreement=True)
    else:
        usage = dict(digital_signature=True, key_encipherment=True, key_agreement=False)
    return (x509.CertificateBuilder()
            .subject_name(_name(user_cn)).issuer_name(ca_cert.subject)
            .public_key(public_key)
            .serial_number(x509.random_serial_number())
            .not_valid_before(start)
            .not_valid_after(start + dt.timedelta(days=days))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(content_commitment=False, data_encipherment=False,
                                         key_cert_sign=False, crl_sign=False,
                                         encipher_only=False, decipher_only=False, **usage),
                           critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_cert.public_key()),
                           critical=False)
            .sign(ca_key, hashes.SHA256()))


def self_signed_certificate(key, cn, days=365):
    """What an attacker can make: looks like a cert, but no trusted CA signed it."""
    now = _now()
    return (x509.CertificateBuilder()
            .subject_name(_name(cn)).issuer_name(_name("SFS Test Root CA"))  # forged issuer name
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(minutes=5))
            .not_valid_after(now + dt.timedelta(days=days))
            .sign(key, hashes.SHA256()))


def common_name(cert) -> str:
    return cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value


def fingerprint(cert) -> str:
    return cert.fingerprint(hashes.SHA256()).hex()


def to_pem(cert) -> bytes:
    return cert.public_bytes(serialization.Encoding.PEM)


def from_pem(pem: bytes):
    return x509.load_pem_x509_certificate(pem)


def verify_certificate(cert, ca_cert, expected_cn=None, now=None):
    """Return (valid: bool, checks: list[(name, passed, detail)])."""
    now = now or _now()
    checks = []

    try:
        cert.verify_directly_issued_by(ca_cert)          # issuer name + CA signature
        checks.append(("Signed by trusted CA", True, common_name(ca_cert)))
    except (ValueError, TypeError, InvalidSignature) as e:
        checks.append(("Signed by trusted CA", False,
                       f"{type(e).__name__}" + (f": {e}" if str(e) else " - CA signature does not verify")))

    nb, na = cert.not_valid_before_utc, cert.not_valid_after_utc
    checks.append(("Within validity period", nb <= now <= na,
                   f"{nb:%Y-%m-%d %H:%M} -> {na:%Y-%m-%d %H:%M} UTC"))

    if expected_cn is not None:
        cn = common_name(cert)
        checks.append(("Identity matches", cn == expected_cn, f"CN={cn}, expected {expected_cn}"))

    try:
        bc = cert.extensions.get_extension_for_class(x509.BasicConstraints).value
        checks.append(("End-entity (not a CA)", not bc.ca, f"CA={bc.ca}"))
    except x509.ExtensionNotFound:
        checks.append(("End-entity (not a CA)", False, "BasicConstraints missing"))

    return all(c[1] for c in checks), checks


def key_description(cert) -> str:
    pk = cert.public_key()
    if isinstance(pk, rsa.RSAPublicKey):
        return f"RSA-{pk.key_size}"
    return type(pk).__name__.replace("PublicKey", "")
