"""The optional contact: RSA-OAEP (SHA-256). A throw-away key pair is made here; the real private key is not in
the repository and is never needed by a test."""
import base64
import json
import subprocess
import sys
from pathlib import Path

import pytest

import verify_request as V

cryptography = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import hashes, serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding, rsa  # noqa: E402

FORM = Path(__file__).resolve().parents[1]
OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


def test_config_holds_a_4096_bit_public_key():
    config = json.loads((FORM.parent / "docs/config.json").read_text())
    public = serialization.load_der_public_key(base64.b64decode(config["contact_public_key_spki_b64"]))
    assert public.key_size == 4096
    assert V._is_contact(base64.b64encode(public.encrypt(b"x", OAEP)).decode())      # the shape the robot accepts


def test_contact_round_trip_through_decrypt_contact(tmp_path):
    private = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    key_file = tmp_path / "throw_away_key.pem"
    key_file.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    contact = "Телеграм @example, почта a@example.org " + "я" * 150               # 300+ bytes, fits in 446
    assert len(contact.encode()) <= 446
    sealed = base64.b64encode(private.public_key().encrypt(contact.encode(), OAEP)).decode()
    assert V._is_contact(sealed)
    done = subprocess.run([sys.executable, str(FORM / "tools/decrypt_contact.py"), str(key_file), sealed], capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout.strip() == contact
    with pytest.raises(ValueError):
        private.public_key().encrypt(b"x" * 447, OAEP)                            # the limit the page enforces
