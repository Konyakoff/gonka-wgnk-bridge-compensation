"""tools/verify_requests.py: the public file is re-checked offline and any tampering shows."""
import json
import shutil
import subprocess

import pytest

import helpers as H
import process_issues as P
import purecrypto as pc
import verify_request as V
import verify_requests as F
from test_robot import FakeGitHub, body_of, issue, repo  # noqa: F401  (repo is a fixture)


@pytest.fixture
def filled(w, repo):  # noqa: F811
    k1b, k2b = H.key("payee b"), H.key("payee b address 2")       # a second payee with its own pair
    a1b, a2b = H.address(k1b), H.address(k2b)
    w.data.payees[a1b.lower()] = w.data.payees[w.a1.lower()]
    w.data.pairs[a1b.lower()] = [{**w.data.pairs[w.a1.lower()][0], "a2": a2b.lower()}]
    text = V.canonical_text(a1b, a2b, H.BLOCK, H.BLOCK_HASH)
    req_b = {"v": 2, "address_1": a1b, "address_2": a2b, "block_number": H.BLOCK, "block_hash": H.BLOCK_HASH,
             "signature_1": H.personal_sign(text, k1b), "signature_2": H.personal_sign(text, k2b),
             "evidence_tx": H.EVIDENCE, "contact_enc": ""}
    tx = {"from": a1b.lower(), "to": H.TOKEN, "input": "0xa9059cbb" + H.topic(a2b)[2:] + "%064x" % 10 ** 9, "block_number": 26000000}
    log = {"address": H.TOKEN, "topics": [V.TOPIC_TRANSFER, H.topic(a1b), H.topic(a2b)], "data": "0x%064x" % 10 ** 9}
    chains_b = [H.FakeChain({H.BLOCK: {"hash": H.BLOCK_HASH, "timestamp": H.CREATED}}, {H.EVIDENCE: tx},
                            {H.EVIDENCE: {"status": 1, "block_number": 26000000, "logs": [log]}}) for _ in range(2)]
    assert P.process([issue(1, body_of(w.request()))], FakeGitHub(), w.chains, w.data, repo, lambda r: None)
    assert P.process([issue(2, body_of(req_b))], FakeGitHub(), chains_b, w.data, repo, lambda r: None)
    return repo


def reasons(w, repo):  # noqa: F811
    return [why for _, why in F.verify_file(repo, w.data)]


def rewrite(repo, change):  # noqa: F811
    rows = F.load_rows(repo)
    change(rows)
    P.write_files(rows, repo)


def test_row_without_signature_2_shows(w, filled):
    path = filled / "redirects/requests.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    del rows[1]["signature_2"]
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    assert reasons(w, filled) == ["ok", "bad_row_keys"]


def test_untouched_file_passes(w, filled):
    assert reasons(w, filled) == ["ok", "ok"]


def test_empty_file_passes(w, repo):  # noqa: F811
    assert reasons(w, repo) == []


@pytest.mark.parametrize("change,expected", [
    (lambda rows: rows[0].update(address_2=rows[1]["address_2"]), "pair_not_eligible"),
    (lambda rows: rows[0].update(address_2=H.address(H.key("payee b"))), "pair_not_eligible"),
    (lambda rows: rows[0].update(signature_1=rows[1]["signature_1"]), "signature_1_other_key"),
    (lambda rows: rows[0].update(signature_2=rows[1]["signature_2"]), "signature_2_other_key"),
    (lambda rows: rows[0].update(signature_2=rows[0]["signature_1"]), "signature_2_other_key"),
    (lambda rows: rows[0].update(signature_1=rows[0]["signature_2"], signature_2=rows[0]["signature_1"]), "signatures_swapped"),
    (lambda rows: rows[0].update(block_number=rows[0]["block_number"] + 1), "signature_1_other_key"),
    (lambda rows: rows[0].update(block_hash="0x" + "00" * 32), "signature_1_other_key"),
    (lambda rows: rows[0].update(request_no=5), "bad_numbering"),
    (lambda rows: rows.reverse(), "bad_numbering"),
    (lambda rows: rows[0].update(extra="x"), "bad_row_keys"),
    (lambda rows: rows[0].pop("contact_enc"), "bad_row_keys"),
    (lambda rows: rows[0].update(evidence_tx="0x" + "ab" * 32), "evidence_mismatch"),
])
def test_tampering_with_a_row_shows(w, filled, change, expected):
    rewrite(filled, change)
    assert expected in reasons(w, filled)


def test_the_same_pair_recorded_twice_shows(w, filled):
    rewrite(filled, lambda rows: rows.append({**rows[0], "request_no": 3}))
    assert reasons(w, filled)[2] == "duplicate"


def test_a_second_different_request_is_a_normal_row_and_status_says_not_issued(w, filled):
    other = w.add_address_2("another address 2")
    assert P.process([issue(3, body_of(w.request(a2=other)))], FakeGitHub(), w.chains, w.data, filled, lambda r: None)
    assert reasons(w, filled) == ["ok", "ok", "ok"]
    status = (filled / "redirects/status.csv").read_text().splitlines()
    assert status[1] == f"{w.a1},not_issued,,1 3" and status[2].split(",")[1] == "redirect"


@pytest.mark.parametrize("change", [
    lambda t: t.replace("redirect", "not_issued", 1),                       # a redirect hidden
    lambda t: t.replace(",1\n", ",1 2\n"),
    lambda t: "\n".join(t.splitlines()[:-1]) + "\n",                         # a line removed
    lambda t: t + "0x" + "11" * 20 + ",redirect,0x" + "22" * 20 + ",9\n",    # a line invented
])
def test_status_csv_that_does_not_follow_from_the_requests_shows(w, filled, change):
    path = filled / "redirects/status.csv"
    path.write_text(change(path.read_text()))
    assert reasons(w, filled) == ["ok", "ok", "status_csv_differs_from_jsonl"]


def test_status_that_hides_two_different_requests_shows(w, filled):
    other = w.add_address_2("another address 2")
    assert P.process([issue(3, body_of(w.request(a2=other)))], FakeGitHub(), w.chains, w.data, filled, lambda r: None)
    path = filled / "redirects/status.csv"
    path.write_text(path.read_text().replace(f"{w.a1},not_issued,,1 3", f"{w.a1},redirect,{other},1 3"))
    assert reasons(w, filled)[-1] == "status_csv_differs_from_jsonl"


def test_high_s_form_of_a_stored_signature_shows(w, filled):
    def flip(rows):
        s = rows[0]["signature_2"]
        rows[0]["signature_2"] = H.sig_hex(int(s[2:66], 16), pc.N - int(s[66:130], 16), 55 - int(s[130:], 16))
    rewrite(filled, flip)
    assert reasons(w, filled)[0] == "signature_not_normalised"


def test_csv_that_differs_from_the_jsonl_shows(w, filled):
    path = filled / "redirects/requests.csv"
    lines = path.read_text().splitlines()
    path.write_text("\n".join([lines[0], lines[1].replace(w.a2, H.address(H.key("thief"))), lines[2]]) + "\n")
    assert reasons(w, filled) == ["ok", "ok", "requests_csv_differs_from_jsonl"]


def test_online_recheck_of_a_row_uses_the_stored_creation_time(w, filled):
    row = F.load_rows(filled)[0]
    assert V.check_chain(row, F.unix(row["issue_created_at_utc"]), w.chains, w.data) is None
    old = [w.chain(block={"timestamp": H.CREATED - 25 * 3600}) for _ in range(2)]
    assert V.check_chain(row, F.unix(row["issue_created_at_utc"]), old, w.data).code == "block_too_old"


def test_repository_files_as_shipped_pass():
    data = V.load_data(F.ROOT)
    assert [why for _, why in F.verify_file(F.ROOT, data)] == []
    assert (F.ROOT / "redirects/requests.csv").read_text() == ",".join(F.CSV_COLUMNS) + "\n"
    assert (F.ROOT / "redirects/status.csv").read_text() == ",".join(F.STATUS_COLUMNS) + "\n"


def commit(repo, author):  # noqa: F811
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "--allow-empty", "-m", "x"]):
        if args[0] != "init" or not (repo / ".git").exists():
            subprocess.run(["git", "-c", f"user.name={author}", "-c", "user.email=x@example.invalid", *args], cwd=repo,
                           check=True, capture_output=True)


@pytest.fixture
def history(w, repo):  # noqa: F811
    """A real local git history: a person creates the empty files, the robot commits one accepted request."""
    commit(repo, "a person")
    assert P.process([issue(1, body_of(w.request()))], FakeGitHub(), w.chains, w.data, repo, lambda r: commit(repo, F.ROBOT))
    return repo


needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


@needs_git
def test_history_of_robot_commits_passes(history):
    assert F.history_problems(history) == (2, [])


@needs_git
def test_history_shows_a_row_removed_by_a_later_commit(history):
    P.write_files([], history)                      # the files look valid again: only the history shows the removal
    commit(history, "a person")
    commits, problems = F.history_problems(history)
    assert commits == 3 and len(problems) == 2 and all("removes or changes existing lines" in p for p in problems)


@needs_git
def test_history_shows_a_row_added_by_someone_other_than_the_robot(w, history):
    other = w.add_address_2("another address 2")
    assert P.process([issue(2, body_of(w.request(a2=other)))], FakeGitHub(), w.chains, w.data, history,
                     lambda r: commit(history, "a person"))
    problems = F.history_problems(history)[1]
    assert len(problems) == 3 and all("is not a commit of the robot" in p for p in problems)


@needs_git
def test_history_needs_a_full_clone(history, tmp_path):
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{history}", str(shallow)], check=True, capture_output=True)
    assert F.history_problems(shallow) == (0, ["not a full git clone (shallow or not a repository): clone without --depth"])
