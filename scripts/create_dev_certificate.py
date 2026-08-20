#!/usr/bin/env python3
"""
Generate a DEVELOPMENT/TEST self-signed certificate + private key for the
local PDF signing provider (see backend/app/services/signing/local_provider.py).

    python scripts/create_dev_certificate.py

This is NOT a substitute for a CCA-licensed CA or an Aadhaar eSign
certificate. It exists purely so the application has something to sign
PDFs with out of the box during local development, and it will validate
as "cryptographically valid" but NOT "trusted" - see README.md for the
distinction.

Never commit the generated certificates/*.pem files to version control
(the repository's .gitignore already excludes them) and never use this
certificate in production.
"""
from __future__ import annotations

import datetime
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CERT_DIR = PROJECT_ROOT / "certificates"
CERT_PATH = CERT_DIR / "development-cert.pem"
KEY_PATH = CERT_DIR / "development-key.pem"


def main() -> None:
    CERT_DIR.mkdir(parents=True, exist_ok=True)

    if CERT_PATH.exists() or KEY_PATH.exists():
        if "--force" not in sys.argv:
            print(
                f"Certificate/key already exist at {CERT_PATH} / {KEY_PATH}.\n"
                "Re-run with --force to regenerate (this will invalidate signatures "
                "verified against the old certificate)."
            )
            return

    print("Generating DEVELOPMENT/TEST-ONLY signing certificate ...")

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "IN"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Digital Signature App (Development)"),
            x509.NameAttribute(
                NameOID.COMMON_NAME, "Digital Signature Development Certificate"
            ),
        ]
    )

    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)  # self-signed: issuer == subject
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=825))
        .add_extension(
            x509.BasicConstraints(ca=False, path_length=None), critical=True
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,  # "non-repudiation" - appropriate for signing certs
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.EMAIL_PROTECTION]),
            critical=False,
        )
        .sign(private_key, hashes.SHA256())
    )

    KEY_PATH.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    CERT_PATH.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

    # Private keys should not be world-readable even in development.
    KEY_PATH.chmod(0o600)

    print(f"Wrote certificate: {CERT_PATH}")
    print(f"Wrote private key: {KEY_PATH}")
    print()
    print("IMPORTANT:")
    print("  - This is a DEVELOPMENT/TEST-ONLY, self-signed certificate.")
    print("  - It will NOT be trusted by Adobe Acrobat by default.")
    print("  - It is NOT an Aadhaar eSign certificate.")
    print("  - It is NOT issued by a CCA-licensed Certifying Authority.")
    print("  - Do not use it in production. Do not commit it to git.")


if __name__ == "__main__":
    main()
