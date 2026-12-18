"""Sign the request text offline (personal_sign / EIP-191). Needs `pip install eth-account`.

    python redirect_form/tools/sign_offline_example.py

A request carries two signatures over the same line: one by the key of address 1 and one by the key of address 2.
Run this once for each key and paste each result into its own box of the form (3a for address 1, 3b for address 2).
Run it on a computer you trust, ideally without network. The key is asked at a hidden prompt: it is never taken
from the command line (that would leave it in the shell history) and is not written anywhere.
"""
import getpass

from eth_account import Account
from eth_account.messages import encode_defunct

text = input("Text to sign (one line, exactly as the form shows it): ")
if not text.startswith("Gonka WGNK bridge compensation.") or text != text.strip():
    raise SystemExit("This is not the text of the form (or it has spaces around it).")
key = getpass.getpass("Private key of the address that signs — address 1 or address 2 (hidden): ").strip()
signer = Account.from_key(key)
if signer.address not in text:
    raise SystemExit(f"This key belongs to {signer.address}, which is neither address 1 nor address 2 of the text.")
which = "address 1 -> box 3a" if text.index(signer.address) < text.index(" and ask that") else "address 2 -> box 3b"
print("address  :", signer.address, f"({which})")
print("signature: 0x" + signer.sign_message(encode_defunct(text=text)).signature.hex().removeprefix("0x"))
