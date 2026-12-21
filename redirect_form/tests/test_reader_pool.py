"""The pool of Ethereum readers: no single node is required and no single node is believed.

The case behind these tests is real (request 1, issue #3, 19 Dec 2026): from GitHub's servers one of the two public
nodes answered "not found" for the receipt of a transaction that the other node returned, every hour for 30 hours.
With two nodes that both had to answer, the request could not be decided.
"""
import io
import json
import urllib.error

import helpers as H
import process_issues as P
import rpc
import verify_request as V


class Extra(H.FakeChain):
    """A reserve node from REDIRECT_RPC_EXTRA: not a public one."""
    public, label = False, "extra-1"


def extra(chain: H.FakeChain) -> Extra:
    e = Extra(chain.blocks, chain.txs, chain.receipts, chain.codes)
    return e


def no_receipt(w) -> H.FakeChain:
    """A node that knows the transaction but answers "not found" for its receipt — what was seen from GitHub."""
    c = w.chain()
    c.receipts = {}
    return c


# ── "found": at least two agree, none contradicts ────────────────────────────────────────────────────
def test_one_node_without_the_receipt_no_longer_blocks_the_request(w):
    assert w.verify(w.request(), chains=[no_receipt(w), w.chain()]).status == "retry"          # two nodes: still undecided
    assert w.verify(w.request(), chains=[no_receipt(w), w.chain(), w.chain()]).status == "accepted"
    assert w.verify(w.request(), chains=[w.chain(), no_receipt(w), no_receipt(w), w.chain()]).status == "accepted"


def test_nodes_that_are_down_do_not_block_the_request(w):
    down = H.FakeChain(down=True)
    assert w.verify(w.request(), chains=[down, w.chain(), down, w.chain(), down]).status == "accepted"
    assert w.verify(w.request(), chains=[down, w.chain(), down, down]).status == "retry"        # one answer is not enough


def test_a_different_answer_of_any_node_decides_nothing(w):
    good = [w.chain() for _ in range(5)]
    for liar in (w.chain(tx={"from": "0x" + "66" * 20}), w.chain(receipt={"status": 0}),
                 w.chain(block={"hash": "0x" + "ee" * 32}), w.chain(codes={w.a2.lower(): "0x60"})):
        r = w.verify(w.request(), chains=[*good, liar])
        assert (r.status, r.code) == ("retry", "chain_unavailable")


def test_the_number_of_agreeing_nodes_comes_from_the_configuration(w):
    w.data.config["rpc_min_agree"] = 3
    down = H.FakeChain(down=True)
    assert w.verify(w.request(), chains=[w.chain(), w.chain(), down]).status == "retry"
    assert w.verify(w.request(), chains=[w.chain(), w.chain(), w.chain(), down]).status == "accepted"


def test_reserve_nodes_alone_decide_nothing(w):
    down = H.FakeChain(down=True)
    assert w.verify(w.request(), chains=[extra(w.chain()), extra(w.chain()), down]).status == "retry"
    assert w.verify(w.request(), chains=[extra(w.chain()), w.chain(), down]).status == "accepted"   # one public node agrees


# ── "not found": only when nobody found it and enough nodes said so ───────────────────────────────────
def test_not_found_needs_three_nodes_when_the_pool_has_three(w):
    def gone():
        return H.FakeChain({H.BLOCK: {"hash": H.BLOCK_HASH, "timestamp": H.CREATED}})
    down = H.FakeChain(down=True)
    assert w.verify(w.request(), chains=[gone(), gone(), gone()]).code == "evidence_not_found"
    assert w.verify(w.request(), chains=[gone(), gone(), down]).status == "retry"                 # two of three: not enough
    assert w.verify(w.request(), chains=[gone(), gone(), gone(), down]).code == "evidence_not_found"
    assert w.verify(w.request(), chains=[gone(), gone(), gone(), w.chain()]).status == "retry"    # one node found it


def test_a_block_that_does_not_exist_is_rejected_by_the_pool(w):
    chains = [w.chain() for _ in range(4)]
    assert w.verify(w.request(block=H.BLOCK + 5), chains=chains).code == "block_not_found"


# ── the readers: construction, the health check, what reaches the log ─────────────────────────────────
SECRET_URL = "https://node.example/v2/SECRET-KEY-123"


def test_pool_is_the_public_nodes_plus_the_reserve_from_the_environment():
    config = {"rpc_endpoints": ["https://a.example", "https://b.example/x"], "rpc_endpoints_more": ["https://c.example"]}
    readers = rpc.make_readers(config, env={"REDIRECT_RPC_EXTRA": f" {SECRET_URL},\nhttp://plain.example not-a-url "})
    assert [(r.label, r.public) for r in readers] == [("a.example", True), ("b.example", True), ("c.example", True), ("extra-1", False)]
    assert readers[-1].url == SECRET_URL
    assert len(rpc.make_readers(config, env={})) == 3 and len(rpc.make_readers(config, env={"REDIRECT_RPC_EXTRA": ""})) == 3


def test_the_real_configuration_has_a_pool_of_independent_public_nodes():
    config = json.loads((V.REPO / "docs/config.json").read_text())
    pool = rpc.make_readers(config, env={})
    hosts = [r.label for r in pool]
    assert len(pool) >= 6 and len(set(hosts)) == len(hosts) and all(r.public and r.url.startswith("https://") for r in pool)
    assert int(config["rpc_min_agree"]) >= 2 and config["boundary_block_hash"] in config["boundary_note"]
    assert not set(config["rpc_endpoints"]) & set(config["rpc_endpoints_more"])


def test_health_check_keeps_only_nodes_that_know_the_boundary_block(w):
    config = {"boundary_block": 100, "boundary_block_hash": "0x" + "aa" * 32}
    good = H.FakeChain({100: {"hash": "0x" + "aa" * 32, "timestamp": 1}})
    other_chain = H.FakeChain({100: {"hash": "0x" + "bb" * 32, "timestamp": 1}})
    behind, down = H.FakeChain(), H.FakeChain(down=True)
    said = []
    assert rpc.usable([good, other_chain, behind, down], config, say=said.append) == [good]
    assert [s.split(": ", 1)[1] for s in said] == ["ok", "another hash for the boundary block", "boundary block not found", "node is down"]


def test_reader_reports_the_reason_and_never_its_address(monkeypatch):
    def refuse(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests: " + req.full_url, {}, io.BytesIO(b"key SECRET-KEY-123"))
    monkeypatch.setattr(rpc.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(rpc.time, "sleep", lambda s: None)
    reader = rpc.make_readers({"rpc_endpoints": []}, env={"REDIRECT_RPC_EXTRA": SECRET_URL})[0]
    said = []
    assert rpc.usable([reader], {"boundary_block": 1}, say=said.append) == []
    assert said == ["reader extra-1: HTTP 429"]
    V.TRACE.clear()
    try:
        V._agree([reader, reader], "block", 1)
    except V.ChainError as e:
        said.append(str(e))
    assert "SECRET" not in " ".join(said + V.TRACE) and "node.example" not in " ".join(said + V.TRACE)
    assert any("extra-1: block: failed (HTTP 429)" in line for line in V.TRACE)


# ── the robot around the pool ────────────────────────────────────────────────────────────────────────
def test_robot_logs_what_every_reader_answered_and_asks_again_within_the_run(w, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    waits = []
    monkeypatch.setattr(P.time, "sleep", waits.append)
    late = w.chain()
    late.forgetful = 3                          # "not found" through the first round; the second round finds the facts
    result = P.decide(json.dumps(w.request()), H.CREATED, [w.chain(), late], w.data, [], round_pauses=(5, 20))
    assert result.status == "accepted" and 5 in waits and 20 not in waits        # one pause between the rounds
    out = capsys.readouterr().out
    assert "reader: transaction: not found" in out and "asking again in 5 s" in out
    assert "pool: transaction: UNDECIDED" in (tmp_path / "summary.md").read_text()


def test_waiting_reply_tells_the_requester_that_nothing_has_to_be_redone():
    reply = P.reply(V.Result("retry", "chain_unavailable"))
    assert "nothing for you to redo" in reply and "переделывать вам ничего не нужно" in reply
    assert "both signatures have been checked" in reply and "обе подписи проверены" in reply
