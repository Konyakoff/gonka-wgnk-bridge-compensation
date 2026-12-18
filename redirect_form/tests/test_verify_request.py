"""The robot's core, check by check. Every test starts from one valid request and changes one thing."""
import json

import pytest

import helpers as H
import purecrypto as pc
import verify_request as V


def test_valid_request_is_accepted(w):
    r = w.verify(w.request())
    assert (r.status, r.code, r.row, r.state, r.earlier) == ("accepted", "accepted", 1, "redirect", [])
    assert r.record["address_1"] == w.a1 and r.record["address_2"] == w.a2
    assert set(r.record) == set(V.KEYS) - {"v"}
    assert "row 1" in r.text("en") and "строка 1" in r.text("ru")


def test_every_message_exists_in_both_languages():
    for code, m in V.MESSAGES.items():
        assert set(m) == {"en", "ru"} and m["en"] and m["ru"], code
        assert "однозначно" not in m["ru"] and "гарантированно" not in m["ru"]


# ── the two signatures ───────────────────────────────────────────────────────────────────────────────
BOTH = [("signature_1", "k1", "signature_1_other_key", "bad_signature_1"), ("signature_2", "k2", "signature_2_other_key", "bad_signature_2")]


def test_signature_1_by_another_key(w):
    assert w.verify(w.request(priv1=w.k_other)).code == "signature_1_other_key"


def test_signature_2_by_another_key(w):
    assert w.verify(w.request(priv2=w.k_other)).code == "signature_2_other_key"
    assert w.verify(w.request(priv2=w.k1)).code == "signature_2_other_key"       # address 1 cannot vouch for address 2


def test_both_signatures_by_the_key_of_address_1_or_of_address_2(w):
    assert w.verify(w.request(priv1=w.k1, priv2=w.k1)).code == "signature_2_other_key"
    assert w.verify(w.request(priv1=w.k2, priv2=w.k2)).code == "signature_1_other_key"


def test_signatures_swapped(w):
    good = w.request()
    r = w.verify(dict(good, signature_1=good["signature_2"], signature_2=good["signature_1"]))
    assert (r.status, r.code) == ("rejected", "signatures_swapped")


def test_missing_signature_2_and_the_old_one_signature_format(w):
    good = w.request()
    assert w.verify({k: v for k, v in good.items() if k != "signature_2"}).code == "bad_keys"
    assert w.verify({k: v for k, v in good.items() if k != "signature_1"}).code == "bad_keys"
    v1 = {"v": 1, "address_1": w.a1, "address_2": w.a2, "block_number": H.BLOCK, "block_hash": H.BLOCK_HASH,
          "signature": good["signature_1"], "evidence_tx": H.EVIDENCE, "contact_enc": ""}
    r = w.verify(v1)                                              # a valid request of the earlier, one-signature rule
    assert (r.status, r.code) == ("rejected", "old_format") and "both addresses" in r.text("en") and "оба адреса" in r.text("ru")
    assert w.verify(dict(good, v=1)).code == "bad_version"
    assert w.verify(dict(v1, v=2)).code == "old_format"
    assert all(c.calls == 0 for c in w.chains)


@pytest.mark.parametrize("field,key,wrong_key,_", BOTH)
@pytest.mark.parametrize("change", [
    lambda t: t + "\n", lambda t: t + " ", lambda t: t.replace("compensation.", "compensation. "),
    lambda t: t.replace("Gonka", "gonka"), lambda t: t[:-1], lambda t: t.replace("moves no funds", "moves funds"),
    lambda t: t.replace(" hash ", " hash  "), lambda t: t + "\r\n"])
def test_text_altered_by_one_character(w, change, field, key, wrong_key, _):
    text = change(V.canonical_text(w.a1, w.a2, H.BLOCK, H.BLOCK_HASH))
    assert w.verify(w.request(**{field: H.personal_sign(text, getattr(w, key))})).code == wrong_key


@pytest.mark.parametrize("field,key,wrong_key,_", BOTH)
def test_signature_over_another_block_or_address(w, field, key, wrong_key, _):
    priv = getattr(w, key)
    other_block = H.personal_sign(V.canonical_text(w.a1, w.a2, H.BLOCK + 1, H.BLOCK_HASH), priv)
    assert w.verify(w.request(**{field: other_block})).code == wrong_key
    other_hash = H.personal_sign(V.canonical_text(w.a1, w.a2, H.BLOCK, "0x" + "ab" * 32), priv)
    assert w.verify(w.request(**{field: other_hash})).code == wrong_key
    lower = H.personal_sign(V.canonical_text(w.a1.lower(), w.a2.lower(), H.BLOCK, H.BLOCK_HASH), priv)
    assert w.verify(w.request(**{field: lower})).code == wrong_key             # the text has EIP-55 addresses
    third = w.add_address_2("another address 2")
    for_third = H.personal_sign(V.canonical_text(w.a1, third, H.BLOCK, H.BLOCK_HASH), priv)
    assert w.verify(w.request(**{field: for_third})).code == wrong_key         # a signature for one pair is useless for another


@pytest.mark.parametrize("field,key,wrong_key,_", BOTH)
def test_raw_hash_signature_without_the_personal_sign_prefix_is_not_accepted(w, field, key, wrong_key, _):
    # eth_sign-style: the key signs keccak256(text) directly, with no "\x19Ethereum Signed Message" prefix.
    text = V.canonical_text(w.a1, w.a2, H.BLOCK, H.BLOCK_HASH)
    r, s, rec = H.sign_hash(pc.keccak256(text.encode()), getattr(w, key))
    assert w.verify(w.request(**{field: H.sig_hex(r, s, 27 + rec)})).code == wrong_key


@pytest.mark.parametrize("field,key,wrong_key,bad", BOTH)
def test_v_may_be_0_1_27_28(w, field, key, wrong_key, bad):
    good = w.request()[field]
    rec = int(good[-2:], 16) - 27
    for v in (rec, 27 + rec):
        r = w.verify(w.request(**{field: good[:-2] + "%02x" % v}))
        assert r.status == "accepted" and r.record[field] == good     # stored in one normal form
    for v in (1 - rec, 28 - rec):                                     # the other parity recovers another address
        assert w.verify(w.request(**{field: good[:-2] + "%02x" % v})).code == wrong_key
    for v in (2, 26, 29, 35, 255):
        assert w.verify(w.request(**{field: good[:-2] + "%02x" % v})).code == bad


@pytest.mark.parametrize("field,key,wrong_key,bad", BOTH)
def test_high_s_twin_is_the_same_request(w, field, key, wrong_key, bad):
    good = w.request()[field]
    r_, s_, v_ = int(good[2:66], 16), int(good[66:130], 16), int(good[130:], 16)
    twin = H.sig_hex(r_, pc.N - s_, 27 + (1 - (v_ - 27)))
    assert twin != good and int(twin[66:130], 16) > pc.N // 2
    first = w.verify(w.request(**{field: twin}))
    assert first.status == "accepted" and first.record[field] == good
    row = {"request_no": 1, **first.record}
    assert w.verify(w.request(), existing=[row]).status == "duplicate"           # not a second request
    assert w.verify(w.request(**{field: twin}), existing=[row]).status == "duplicate"


@pytest.mark.parametrize("field,key,wrong_key,bad", BOTH)
@pytest.mark.parametrize("r_,s_", [(0, 1), (1, 0), (pc.N, 1), (1, pc.N), (2 ** 256 - 1, 2 ** 256 - 1)])
def test_signature_numbers_out_of_range(w, r_, s_, field, key, wrong_key, bad):
    assert w.verify(w.request(**{field: H.sig_hex(r_, s_, 27)})).code == bad


@pytest.mark.parametrize("field,key,wrong_key,bad", BOTH)
def test_signature_with_r_not_on_the_curve(w, field, key, wrong_key, bad):
    assert w.verify(w.request(**{field: H.sig_hex(5, 1, 27)})).code == wrong_key


# ── addresses and the eligible list ──────────────────────────────────────────────────────────────────
def test_address_1_not_in_register(w):
    stranger = H.key("stranger")
    req = w.request()
    req["address_1"] = H.address(stranger)
    assert w.verify(req).code == "a1_not_in_register"


def test_address_2_not_eligible(w):
    assert w.verify(w.request(a2=w.other)).code == "pair_not_eligible"            # a real payee, but no transfer to it
    assert w.verify(w.request(a2=H.address(H.key("thief")))).code == "pair_not_eligible"


def test_address_2_equal_to_address_1(w):
    assert w.verify(w.request(a2=w.a1)).code == "same_address"


def test_zero_address_and_token_contract_are_never_address_2(w):
    for bad in (V.ZERO, H.TOKEN):
        w.data.pairs[w.a1.lower()].append({"a2": bad, "evidence_tx": H.EVIDENCE})   # even if the list were wrong
        assert w.verify(w.request(a2=pc.to_checksum(bad))).code == "pair_not_eligible"


def test_evidence_tx_must_be_the_listed_one(w):
    assert w.verify(w.request(evidence_tx="0x" + "ab" * 32)).code == "evidence_mismatch"


@pytest.mark.parametrize("form", [str.lower, str.upper, lambda a: "0x" + a[2:].upper(), lambda a: a[:-1] + ("a" if a[-1] != "a" else "b"),
                                  lambda a: a.swapcase().replace("X", "x", 1)])
def test_address_forms_other_than_eip55_are_rejected(w, form):
    for field in ("address_1", "address_2"):
        req = w.request()
        req[field] = form(req[field])
        assert w.verify(req).code in ("bad_address_" + field[-1], "bad_checksum_" + field[-1])


def test_checksum_error_in_one_letter(w):
    i = next(i for i, c in enumerate(w.a2) if c.isalpha() and i > 1)
    wrong = w.a2[:i] + w.a2[i].swapcase() + w.a2[i + 1:]
    assert w.verify(w.request(address_2=wrong)).code == "bad_checksum_2"


# ── the evidence transfer, re-read from the chain ────────────────────────────────────────────────────
def both(w, **changes):
    return [w.chain(**changes), w.chain(**changes)]


def test_evidence_after_the_boundary(w):
    late = H.CONFIG["boundary_block"] + 1
    r = w.verify(w.request(), chains=both(w, tx={"block_number": late}, receipt={"block_number": late}))
    assert r.code == "evidence_after_boundary"
    edge = H.CONFIG["boundary_block"]
    assert w.verify(w.request(), chains=both(w, tx={"block_number": edge}, receipt={"block_number": edge})).status == "accepted"


def test_evidence_sent_by_someone_else_transferFrom(w):
    router = "0x" + "66" * 20
    assert w.verify(w.request(), chains=both(w, tx={"from": router})).code == "evidence_not_sent_by_a1"
    assert w.verify(w.request(), chains=both(w, tx={"from": w.a2.lower()})).code == "evidence_not_sent_by_a1"


def test_evidence_sent_by_address_1_through_another_contract(w):
    assert w.verify(w.request(), chains=both(w, tx={"to": "0x" + "66" * 20})).code == "evidence_not_direct"
    assert w.verify(w.request(), chains=both(w, tx={"to": None})).code == "evidence_not_direct"
    approve = "0x095ea7b3" + H.topic(w.a2)[2:] + "%064x" % 10 ** 12
    assert w.verify(w.request(), chains=both(w, tx={"input": approve})).code == "evidence_not_direct"
    to_other = "0xa9059cbb" + H.topic(w.other)[2:] + "%064x" % 10 ** 12
    assert w.verify(w.request(), chains=both(w, tx={"input": to_other})).code == "evidence_not_direct"
    assert w.verify(w.request(), chains=both(w, tx={"input": "0xa9059cbb"})).code == "evidence_not_direct"


def test_evidence_failed_or_missing(w):
    assert w.verify(w.request(), chains=both(w, receipt={"status": 0})).code == "evidence_failed_tx"
    gone = [H.FakeChain({H.BLOCK: {"hash": H.BLOCK_HASH, "timestamp": H.CREATED}}) for _ in range(2)]
    assert w.verify(w.request(), chains=gone).code == "evidence_not_found"


@pytest.mark.parametrize("log", [
    {"data": "0x%064x" % (10 ** 9 - 1)},                                    # just under 1 WGNK
    {"address": "0x" + "77" * 20},                                          # a Transfer of another token
    {"topics": ["0x" + "11" * 32, "A1", "A2"]},                             # another event
    {"topics": [V.TOPIC_TRANSFER, "A2", "A1"]},                             # the other direction
    {"topics": [V.TOPIC_TRANSFER, "A1", "OTHER"]},                          # to someone else
    {"topics": [V.TOPIC_TRANSFER, "A1"]},                                   # malformed
])
def test_evidence_without_a_matching_transfer_log(w, log):
    names = {"A1": H.topic(w.a1), "A2": H.topic(w.a2), "OTHER": H.topic(w.other)}
    base = w.chain().receipts[H.EVIDENCE]["logs"][0]
    bad = {**base, **{k: [names.get(t, t) for t in v] if k == "topics" else v for k, v in log.items()}}
    assert w.verify(w.request(), chains=both(w, receipt={"logs": [bad]})).code == "evidence_no_transfer"
    assert w.verify(w.request(), chains=both(w, receipt={"logs": [bad, base]})).status == "accepted"


def test_exactly_one_wgnk_is_enough(w):
    one = {**w.chain().receipts[H.EVIDENCE]["logs"][0], "data": "0x%064x" % 10 ** 9}
    assert w.verify(w.request(), chains=both(w, receipt={"logs": [one]})).status == "accepted"


def test_address_2_with_contract_code_is_rejected_but_a_delegated_key_address_is_not(w):
    a2 = w.a2.lower()
    assert w.verify(w.request(), chains=both(w, codes={a2: "0x6080604052"})).code == "a2_is_contract"
    assert w.verify(w.request(), chains=both(w, codes={a2: "0xef0100" + "ab" * 20})).status == "accepted"
    assert w.verify(w.request(), chains=both(w, codes={a2: "0xef0100" + "ab" * 21})).code == "a2_is_contract"


# ── the block in the signed text ─────────────────────────────────────────────────────────────────────
def test_stale_block(w):
    day = 24 * 3600
    assert w.verify(w.request(), chains=both(w, block={"timestamp": H.CREATED - day - 1})).code == "block_too_old"
    assert w.verify(w.request(), chains=both(w, block={"timestamp": H.CREATED - day})).status == "accepted"
    assert "24" in w.verify(w.request(), chains=both(w, block={"timestamp": H.CREATED - 2 * day})).text("en")


def test_block_later_than_the_request(w):
    assert w.verify(w.request(), chains=both(w, block={"timestamp": H.CREATED + 301})).code == "block_after_request"
    assert w.verify(w.request(), chains=both(w, block={"timestamp": H.CREATED + 300})).status == "accepted"


def test_block_that_does_not_exist(w):
    assert w.verify(w.request(block=H.BLOCK + 5)).code == "block_not_found"


def test_block_hash_that_is_not_the_hash_of_that_block(w):
    made_up = "0x" + "cd" * 32
    assert w.verify(w.request(block_hash=made_up)).code == "block_hash_mismatch"      # signed correctly, but no such block


def test_block_hash_mismatch_between_rpc_endpoints_decides_nothing(w):
    liar = w.chain(block={"hash": "0x" + "ee" * 32})
    for chains in ([w.chain(), liar], [liar, w.chain()]):
        r = w.verify(w.request(), chains=chains)
        assert (r.status, r.code) == ("retry", "chain_unavailable")


def test_endpoints_disagree_on_the_evidence_or_are_down(w):
    assert w.verify(w.request(), chains=[w.chain(), w.chain(tx={"from": "0x" + "66" * 20})]).status == "retry"
    assert w.verify(w.request(), chains=[w.chain(), w.chain(receipt={"status": 0})]).status == "retry"
    assert w.verify(w.request(), chains=[w.chain(), w.chain(codes={w.a2.lower(): "0x60"})]).status == "retry"
    assert w.verify(w.request(), chains=[w.chain(), H.FakeChain(down=True)]).status == "retry"
    assert w.verify(w.request(), chains=[w.chain(), H.FakeChain()]).status == "retry"     # one node does not know the tx


def test_node_that_answers_not_found_at_first_is_asked_again(w):
    flaky = w.chain()
    flaky.forgetful = 2
    assert w.verify(w.request(), chains=[w.chain(), flaky]).status == "accepted"
    both_flaky = [w.chain(), w.chain()]
    for c in both_flaky:
        c.forgetful = 1                                         # both say "not found" once: still not a rejection
    assert w.verify(w.request(), chains=both_flaky).status == "accepted"
    never = w.chain()
    never.forgetful = 10 ** 6
    assert w.verify(w.request(), chains=[w.chain(), never]).status == "retry"


def test_one_endpoint_is_never_enough(w):
    assert w.verify(w.request(), chains=[w.chain()]).status == "retry"
    assert w.verify(w.request(), chains=[]).status == "retry"


def test_junk_never_costs_a_chain_read(w):
    for req in (w.request(priv1=w.k_other), w.request(priv2=w.k_other), w.request(a2=w.other), "not json", w.request(v=3)):
        w.verify(req)
    assert all(c.calls == 0 for c in w.chains)


# ── two different requests — the payout is not issued ────────────────────────────────────────────────
def accepted_row(w, existing=(), **kw):
    r = w.verify(w.request(**kw), existing=existing)
    assert r.status == "accepted"
    return {"request_no": r.row, **r.record}


def test_two_different_valid_requests_are_both_recorded_and_the_payout_is_not_issued(w):
    first = accepted_row(w)
    third_party = w.add_address_2("another address 2")
    r = w.verify(w.request(a2=third_party), existing=[first])
    assert (r.status, r.code, r.row, r.state, r.earlier) == ("accepted", "accepted", 2, "not_issued", [1])
    rows = [first, {"request_no": 2, **r.record}]
    assert V.outcomes(rows) == [{"address_1": w.a1, "state": "not_issued", "address_2": "", "request_nos": "1 2"}]
    assert V.outcomes([first]) == [{"address_1": w.a1, "state": "redirect", "address_2": w.a2, "request_nos": "1"}]


def test_second_request_needs_the_key_of_its_own_address_2(w):
    first = accepted_row(w)
    someone_elses = w.add_address_2("address of a third party")
    spite = w.request(a2=someone_elses, priv2=w.k1)             # the holder of key 1 names an address he does not control
    assert w.verify(spite, existing=[first]).code == "signature_2_other_key"


def test_identical_repeat_is_a_no_op(w):
    row = accepted_row(w)
    r = w.verify(w.request(), existing=[row])
    assert (r.status, r.code, r.row, r.state) == ("duplicate", "duplicate", 1, "redirect")
    assert all(c.calls == 4 for c in w.chains)                 # only the first request read the chain (4 questions)


def test_three_requests_a2_other_a2_stay_not_issued(w):
    first = accepted_row(w)
    other = w.add_address_2("another address 2")
    second = accepted_row(w, existing=[first], a2=other)
    r = w.verify(w.request(), existing=[first, second])          # address 2 of the first request again
    assert (r.status, r.row, r.state) == ("duplicate", 1, "not_issued")
    r = w.verify(w.request(a2=other), existing=[first, second])
    assert (r.status, r.row, r.state) == ("duplicate", 2, "not_issued")
    third = w.add_address_2("a third address 2")
    r = w.verify(w.request(a2=third), existing=[first, second])
    assert (r.status, r.row, r.state, r.earlier) == ("accepted", 3, "not_issued", [1, 2])
    assert V.outcomes([first, second, {"request_no": 3, **r.record}])[0]["request_nos"] == "1 2 3"


def test_requests_of_other_payees_do_not_interfere(w):
    row = accepted_row(w)
    other_row = {**row, "address_1": w.other, "request_no": 7}
    r = w.verify(w.request(), existing=[other_row])
    assert (r.status, r.row, r.state) == ("accepted", 8, "redirect")
    assert [o["state"] for o in V.outcomes([other_row, {"request_no": 8, **r.record}])] == ["redirect", "redirect"]


def test_unsigned_repeat_cannot_be_used_to_probe_or_block(w):
    row = accepted_row(w)
    assert w.verify(w.request(priv1=w.k_other), existing=[row]).code == "signature_1_other_key"
    other = w.add_address_2("another address 2")
    assert w.verify(w.request(a2=other, priv1=w.k_other), existing=[row]).code == "signature_1_other_key"


# ── contact ──────────────────────────────────────────────────────────────────────────────────────────
def test_contact_must_be_empty_or_a_4096_bit_ciphertext(w):
    import base64
    ok = base64.b64encode(b"\x01" * 512).decode()
    assert w.verify(w.request(contact_enc=ok)).status == "accepted"
    for bad in ("hello", ok[:-4], ok + "AAAA", base64.b64encode(b"\x01" * 511).decode(), ok.replace("A", "*", 1), " " + ok, ok[:-1] + "A"):
        assert w.verify(w.request(contact_enc=bad)).code in ("bad_contact", "not_plain_json"), bad


# ── the issue body ───────────────────────────────────────────────────────────────────────────────────
def test_extract_request_takes_exactly_one_fenced_json_block():
    block = '{"v": 1}'
    assert V.extract_request(f"hello\n```json\n{block}\n```\nbye") == block
    assert V.extract_request(f"hello\r\n```json\r\n{block}\r\n```\r\n") == block
    assert V.extract_request(f"```json\n{block}\n```\n```json\n{block}\n```") is None        # two blocks
    assert V.extract_request(f"```json\n{block}\n```\n```\nother\n```") is None              # a second fence of any kind
    assert V.extract_request(block) is None
    assert V.extract_request(None) is None and V.extract_request(123) is None
    assert V.extract_request("```json\n" + "x" * 20000 + "\n```") is None                    # too long
    assert V.extract_request("```JSON\n{}\n```") is None
