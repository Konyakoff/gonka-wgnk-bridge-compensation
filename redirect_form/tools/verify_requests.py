"""Re-check the whole public file redirects/requests.jsonl. Anyone can run it.

    python redirect_form/tools/verify_requests.py             offline: format, register, eligible list, both signatures of every
                                                row, numbering, no pair recorded twice, and that requests.csv and
                                                status.csv say exactly what follows from requests.jsonl
    python redirect_form/tools/verify_requests.py --online    also the chain facts (two public Ethereum nodes, read-only):
                                                the evidence transfer and the block named in each signed text
    python redirect_form/tools/verify_requests.py --history   also the git history of redirects/ (needs a full clone):
                                                no commit ever removed or changed a row, and every commit that
                                                added rows or changed status.csv was made by the robot

Works with a bare Python 3.10+; with `pip install --require-hashes -r requirements.txt` the signatures are
checked by two independent implementations. Exit code 0 only if every row passes.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import verify_request as V

ROOT = Path(__file__).resolve().parents[2]            # the repository root
CSV_COLUMNS = ("request_no", "accepted_at_utc", "address_1", "address_2", "evidence_tx", "block_number", "block_hash",
               "signature_1", "signature_2", "issue_number")
STATUS_COLUMNS = ("address_1", "state", "address_2", "request_nos")
JSONL_KEYS = CSV_COLUMNS + ("issue_created_at_utc", "contact_enc")


def load_rows(root: Path = ROOT) -> list[dict]:
    lines = (root / "redirects/requests.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def csv_text(rows: list[dict], columns=CSV_COLUMNS) -> str:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(columns)
    w.writerows([r[c] for c in columns] for r in rows)
    return out.getvalue()


def status_text(rows: list[dict]) -> str:
    """redirects/status.csv: per address 1, where its payout goes — or that it is not issued (two different requests)."""
    return csv_text(V.outcomes(rows), STATUS_COLUMNS)


def unix(iso: str) -> int:
    return int(datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def request_text(row: dict) -> str:
    return json.dumps({"v": 2, **{k: row[k] for k in V.KEYS if k != "v"}})


def check_row(row: dict, number: int, before: list[dict], data: V.Data) -> str:
    """'ok' or the reason the row should not be in the file. Offline."""
    if type(row) is not dict or set(row) != set(JSONL_KEYS):
        return "bad_row_keys"
    if row["request_no"] != number:
        return "bad_numbering"
    req = V.check_offline(request_text(row), data, before)
    if isinstance(req, V.Result):
        return req.code
    if any(req[k] != row[k] for k in ("signature_1", "signature_2")):
        return "signature_not_normalised"
    return "ok"


def verify_file(root: Path, data: V.Data) -> list[tuple[dict, str]]:
    """[(row, 'ok' | reason)] for every row, plus a pseudo-row for each derived file that differs from the JSONL."""
    rows = load_rows(root)
    out = [(row, check_row(row, i + 1, rows[:i], data)) for i, row in enumerate(rows)]
    if all(why == "ok" for _, why in out):
        for name, expected in (("requests.csv", csv_text(rows)), ("status.csv", status_text(rows))):
            if (root / "redirects" / name).read_text(encoding="utf-8") != expected:
                out.append(({"request_no": name}, name.split(".")[0] + "_csv_differs_from_jsonl"))
    return out


ROBOT = "github-actions[bot]"
HISTORY_FILES = ("redirects/requests.jsonl", "redirects/requests.csv", "redirects/status.csv")


def history_problems(root: Path) -> tuple[int, list[str]]:
    """(commits that changed the three files, problems) along the first-parent history of the current branch.

    A row is never removed or changed: each new version of requests.jsonl / requests.csv must begin with the previous
    one. Rows are added and status.csv is rewritten only by the robot; anyone may create the files empty (header only).
    A rewritten history (force push) is not visible here: compare with a release or another clone."""
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")

    if git("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        return 0, ["not a full git clone (shallow or not a repository): clone without --depth"]
    log = git("log", "--first-parent", "--reverse", "--format=%H%x1f%an", "--", *HISTORY_FILES).stdout.splitlines()
    empty = {"redirects/requests.jsonl": "", "redirects/requests.csv": csv_text([]), "redirects/status.csv": status_text([])}
    problems = []
    for line in log:
        sha, author = line.split("\x1f", 1)
        for name in HISTORY_FILES:
            old = git("show", f"{sha}^:{name}").stdout if git("cat-file", "-e", f"{sha}^:{name}").returncode == 0 else ""
            new = git("show", f"{sha}:{name}").stdout if git("cat-file", "-e", f"{sha}:{name}").returncode == 0 else ""
            if new == old:
                continue
            if name != "redirects/status.csv" and not new.startswith(old):
                problems.append(f"{sha[:12]} ({author}): removes or changes existing lines of {name}")
            elif author != ROBOT and new not in ("", empty[name]):
                problems.append(f"{sha[:12]} ({author}): changes {name} and is not a commit of the robot ({ROBOT})")
    return len(log), problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--online", action="store_true", help="also read the chain facts from the public nodes of docs/config.json")
    ap.add_argument("--history", action="store_true", help="also check the git history of redirects/ (full clone)")
    args = ap.parse_args()
    data = V.load_data(ROOT)
    print("signature check:", V.ENGINE)
    chains = None
    if args.online:
        from rpc import make_readers, usable
        chains = usable(make_readers(data.config), data.config)
    failed = 0
    print(f"{'no':>4}  {'address 1':42}  {'address 2':42}  offline  chain")
    for row, why in verify_file(ROOT, data):
        chain = "-"
        if why == "ok" and chains:
            bad = V.check_chain(row, unix(row["issue_created_at_utc"]), chains, data)
            chain = "ok" if bad is None else bad.code
        failed += why != "ok" or chain not in ("ok", "-")
        print(f"{row.get('request_no', '?'):>4}  {row.get('address_1', ''):42}  {row.get('address_2', ''):42}  {why}  {chain}")
    states = [o["state"] for o in V.outcomes(load_rows(ROOT))]
    print(f"addresses 1 with a redirect: {states.count('redirect')}; with two different requests (payout not issued): "
          f"{states.count('not_issued')}")
    if args.history:
        commits, problems = history_problems(ROOT)
        print(f"git history: {commits} commits changed {', '.join(HISTORY_FILES)}")
        for p in problems:
            print("  HISTORY:", p)
        print("history passes" if not problems else f"FAILED history checks: {len(problems)}")
        failed += len(problems)
    print("FAILED checks: %d" % failed if failed else "all checks pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
