"""The page's JavaScript (docs/lib.js, run under Node) and the robot's Python must give the same answers."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

import helpers as H
import purecrypto as pc
import verify_request as V
from test_hostile_input import PAYLOADS

JS = Path(__file__).parent / "js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def node(script: str, payload):
    done = subprocess.run(["node", str(JS / script)], input=json.dumps(payload), capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def texts_and_keys(n=25):
    for i in range(n):
        priv = H.key(f"js {i}")
        yield V.canonical_text(H.address(priv), H.address(H.key(f"js to {i}")), 26640000 + i, H.BLOCK_HASH), priv
    yield "I♥SF", H.key("unicode")
    yield "", H.key("empty")
    yield "x" * 1000, H.key("long")


def test_python_signs_javascript_recovers():
    cases = []
    for text, priv in texts_and_keys():
        sig = H.personal_sign(text, priv)
        r, s, v = int(sig[2:66], 16), int(sig[66:130], 16), int(sig[130:], 16)
        for variant in (sig, sig[:-2] + "%02x" % (v - 27), H.sig_hex(r, pc.N - s, 55 - v), sig.upper().replace("0X", "0x")):
            cases.append({"text": text, "signature": variant, "expect": H.address(priv).lower(), "normal": sig})
    out = node("lib_cli.mjs", {"recover": cases})["recover"]
    assert len(out) == len(cases) >= 100
    for case, got in zip(cases, out):
        assert got["signer"] == case["expect"] and got["normalized"] == case["normal"]


def test_javascript_signs_python_recovers():
    cases = [{"text": t, "key": "%064x" % k} for t, k in texts_and_keys()]
    sigs = node("sign_cli.mjs", cases)
    for case, sig in zip(cases, sigs):
        priv = int(case["key"], 16)
        assert sig == H.personal_sign(case["text"], priv)                  # RFC 6979: the very same signature
        assert V.recover_signer(case["text"], *V.parse_signature(sig)) == H.address(priv).lower()


def test_bad_signatures_get_the_same_verdict():
    text, priv = "Gonka WGNK bridge compensation. test", H.key("bad sigs")
    good = H.personal_sign(text, priv)
    bad = [good[:-2] + "1d", good[:-2] + "02", "0x" + "00" * 65, H.sig_hex(pc.N, 1, 27), H.sig_hex(1, pc.N, 27), good[:-4],
           good + "00", "0x" + "zz" * 65, "", H.sig_hex(5, 1, 27)]
    out = node("lib_cli.mjs", {"recover": [{"text": text, "signature": s} for s in bad]})["recover"]
    for sig, got in zip(bad, out):
        py = V.parse_signature(sig) if V.RE_SIGNATURE.fullmatch(sig) else None
        assert (got["error"] is None) == (py is not None), sig
        assert got["signer"] == (V.recover_signer(text, *py) if py else None), sig


def test_request_check_gives_the_same_codes_as_the_robot(w):
    """The same texts through lib.js checkRequest and through check_offline: same verdict, same code."""
    good = w.request()
    texts = [json.dumps(good), json.dumps(good, indent=2), json.dumps(good, separators=(",", ":"))]
    for field in V.KEYS:
        for payload in PAYLOADS + [None, True, 0, 1, 2, -1, 2 ** 53, [], {}]:
            if good[field] != payload or type(good[field]) is not type(payload):
                texts.append(json.dumps({**good, field: payload}, ensure_ascii=False))
    swapped = dict(good, signature_1=good["signature_2"], signature_2=good["signature_1"])
    v1 = {k: v for k, v in good.items() if k != "signature_2"}
    v1 = {("signature" if k == "signature_1" else k): (1 if k == "v" else v) for k, v in v1.items()}
    texts += [json.dumps(w.request(priv1=w.k_other)), json.dumps(w.request(priv2=w.k_other)), json.dumps(swapped), json.dumps(v1),
              json.dumps(w.request(priv2=w.k1)), json.dumps(w.request(priv1=w.k2, priv2=w.k2)), json.dumps(dict(good, v=1)),
              json.dumps(w.request(a2=w.other)), json.dumps(w.request(a2=w.a1)),
              json.dumps(w.request(evidence_tx="0x" + "ab" * 32)), json.dumps({**good, "x": 1}), "[]", "null", "{}", "x",
              json.dumps({k: v for k, v in good.items() if k != "v"}),
              json.dumps(dict(good, address_1=H.address(H.key("stranger")))),
              json.dumps(good).replace('"v": 2', '"v": 2.0'), json.dumps(good)[:-1] + ', "v": 2}',
              json.dumps(good).replace('"0x', '"\\u0030x', 1)]
    data = {"payees": w.data.payees, "pairs": w.data.pairs}
    out = node("lib_cli.mjs", {"check": texts, "data": data})["check"]
    assert len(out) == len(texts) > 400
    accepted = 0
    for text, js in zip(texts, out):
        py = V.check_offline(text, w.data, [])
        py_ok, py_code = (True, None) if isinstance(py, dict) else (False, py.code)
        assert js["ok"] == py_ok, text[:200]
        accepted += py_ok
        both = {js["code"], py_code}
        # Ordinary input gets the very same code. For input no form produces (1.0, a repeated key, an escape, a
        # number beyond 2^53) both refuse, and may name different sides of the same problem.
        assert len(both) == 1 or both <= {"not_json", "not_plain_json", "bad_version", "bad_block_number", "bad_keys"}, (text[:200], both)
    assert accepted == 3
    codes = {c["code"] for c in out}
    assert {"signature_1_other_key", "signature_2_other_key", "signatures_swapped", "old_format", "bad_signature_1", "bad_signature_2"} <= codes


def test_address_input_of_the_page(w):
    a = w.a1
    cases = {a: a, a.lower(): a, "0x" + a[2:].upper(): a, "  " + a + "\n": a}
    wrong = a[:5] + a[5:].swapcase()
    out = node("lib_cli.mjs", {"addresses": list(cases) + [wrong, a[:-1], a + "0", "0X" + a[2:], "", "0x" + "g" * 40]})["addresses"]
    assert [o.get("address") for o in out[:4]] == list(cases.values())
    assert [o.get("error") for o in out[4:]] == ["checksum", "format", "format", "format", "format", "format"]


def test_page_explains_common_signing_mistakes(w):
    text = V.canonical_text(w.a1, w.a2, H.BLOCK, H.BLOCK_HASH)
    as_hex = "0x" + text.encode().hex()
    variants = {"trailing_newline": text + "\n", "trailing_crlf": text + "\r\n", "hex_as_text": as_hex, "hex_as_text_no_prefix": as_hex[2:]}
    cases = [{"text": text, "signature": H.personal_sign(v, w.k1), "address": w.a1} for v in variants.values()]
    cases.append({"text": text, "signature": H.personal_sign(text, w.k_other), "address": w.a1})
    assert node("lib_cli.mjs", {"hints": cases})["hints"] == list(variants) + [None]
