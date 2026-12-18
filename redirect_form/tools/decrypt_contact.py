"""Decrypt the optional contact of a request. Only the holder of the RSA private key can do this.

    python redirect_form/tools/decrypt_contact.py PRIVATE_KEY.pem                 every row of redirects/requests.jsonl with a contact
    python redirect_form/tools/decrypt_contact.py PRIVATE_KEY.pem BASE64          one ciphertext (the "contact_enc" value)

Needs `pip install cryptography`. The private key stays with the owner: it is never committed and never given to
the robot. The contact is not covered by the signature — whoever files the issue writes it — so it is a way to
reach someone and nothing more: it never changes a decision and must not be trusted as proof of anything.
"""
from __future__ import annotations

import base64
import getpass
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    pem = Path(sys.argv[1]).read_bytes()
    password = getpass.getpass("Key password: ").encode() if b"ENCRYPTED" in pem else None
    key = serialization.load_pem_private_key(pem, password)
    oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
    if len(sys.argv) == 3:
        print(key.decrypt(base64.b64decode(sys.argv[2], validate=True), oaep).decode("utf-8"))
        return
    path = Path(__file__).resolve().parents[2] / "redirects/requests.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["contact_enc"]:
            try:
                contact = key.decrypt(base64.b64decode(row["contact_enc"], validate=True), oaep).decode("utf-8")
            except ValueError:
                contact = "(not encrypted with this key)"
            print(f"{row['request_no']}\t{row['address_1']}\t{contact!r}")


if __name__ == "__main__":
    main()
