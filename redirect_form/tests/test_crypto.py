"""Known answers from public sources, and the two signature implementations against each other."""
import pytest

import helpers as H
import purecrypto as pc
import verify_request as V

eth_account = pytest.importorskip("eth_account")
from eth_account import Account  # noqa: E402
from eth_account.messages import encode_defunct  # noqa: E402


def test_keccak256_known_answers():
    # Keccak team test vectors as used by Ethereum (keccak256 of "" and of "abc").
    assert pc.keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
    assert pc.keccak256(b"abc").hex() == "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45"
    from eth_utils import keccak
    for n in (135, 136, 137, 272, 1000):                     # around the 136-byte block boundary, against eth-hash
        assert pc.keccak256(b"x" * n) == keccak(b"x" * n)


def test_eip55_known_answers():
    # The examples of EIP-55 itself.
    for a in ("0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed", "0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359",
              "0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB", "0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb"):
        assert pc.to_checksum(a.lower()) == a


def test_address_of_private_key_one():
    # Widely published: the address of the private key 1.
    assert H.address(1) == "0x7E5F4552091A69125d5DfCb7b8C2659029395Bdf"


def test_personal_sign_known_answer():
    # The "Sign a Message" example of the web3.py documentation (eth-account): message "I♥SF".
    key = 0xb25c7db31feed9122727bf0939dc769a96564b2de4c4726d035b36ecf1e5b364
    sig = "0xe6ca9bba58c88611fad66a6ce8f996908195593807c4b38bd528d2cff09d4eb33e5bfbbf4d3e39b1a2fd816a7680c19ebebaf3a141b239934ad43cb33fcec8ce1c"
    assert pc.eip191_hash("I♥SF").hex() == "1476abb745d423bf09273f1afd887d951181d25adc66c4834a70491911b7f750"
    assert H.address(key) == "0x5ce9454909639D2D17A3F753ce7d93fa0b9aB12E"
    r, s, rec = V.parse_signature(sig)
    assert pc.to_checksum(pc.recover_address("I♥SF", r, s, rec)) == "0x5ce9454909639D2D17A3F753ce7d93fa0b9aB12E"
    assert H.personal_sign("I♥SF", key) == sig              # our test signer gives the published signature
    assert Account.recover_message(encode_defunct(text="I♥SF"), signature=bytes.fromhex(sig[2:])) == "0x5ce9454909639D2D17A3F753ce7d93fa0b9aB12E"


def test_pure_python_agrees_with_eth_account_on_many_keys():
    for i in range(40):
        priv = H.key(f"cross {i}")
        text = V.canonical_text(H.address(priv), H.address(H.key(f"to {i}")), 26640000 + i, H.BLOCK_HASH)
        lib = Account.from_key(priv.to_bytes(32, "big")).sign_message(encode_defunct(text=text))
        ours = H.personal_sign(text, priv)
        assert "0x" + lib.signature.hex().removeprefix("0x") == ours
        r, s, rec = V.parse_signature(ours)
        assert pc.recover_address(text, r, s, rec) == H.address(priv).lower()
        assert V.recover_signer(text, r, s, rec) == H.address(priv).lower()     # raises if the two disagree


def test_recover_rejects_impossible_values():
    h = pc.eip191_hash("x")
    for r, s, rec in ((0, 1, 0), (1, 0, 0), (pc.N, 1, 0), (1, pc.N, 0), (1, 1, 2)):
        with pytest.raises(ValueError):
            pc.recover_pubkey(h, r, s, rec)
    with pytest.raises(ValueError):
        pc.recover_pubkey(h, 5, 1, 0)        # x = 5 is not on the curve (5^3 + 7 is not a square mod p)
    assert V.recover_signer("x", 5, 1, 0) is None
