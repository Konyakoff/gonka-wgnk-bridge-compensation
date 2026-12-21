"""The robot: decide every open "redirect request" issue, oldest first. Run by .github/workflows/redirect-request.yml.

It processes ALL open request issues in the order of their numbers, not only the one that started the run. GitHub
keeps one waiting run per concurrency group and cancels the others, so "one run = one issue" would lose requests.

Every valid request is recorded. redirects/status.csv says what the list means per address 1: one address 2 named
-> the payout goes there; two different requests -> the payout is not issued. When a request makes it "not issued",
the issues of the earlier requests for that address 1 get a notice too.

An issue (title, body, labels) is DATA written by a stranger. It is read as JSON from the GitHub API and from
$GITHUB_EVENT_PATH; it never reaches a shell, a file name or a format string, and replies never quote it.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import verify_request as V
from rpc import make_readers, usable
from verify_requests import ROOT, csv_text, load_rows, status_text, unix, verify_file

LABEL = "redirect-request"
TITLE_PREFIX = "Redirect request: "
MAX_ISSUES_PER_RUN = 50
FILES = ("redirects/requests.csv", "redirects/requests.jsonl", "redirects/status.csv")
NOT_ISSUED_LABEL = "redirect-not-issued"
ROUND_PAUSES = (5, 20)                 # seconds before the chain facts of a request are asked again within one run


class GitHub:
    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.base, self.token = f"{api}/repos/{repo}", token

    def _call(self, method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(self.base + path, None if body is None else json.dumps(body).encode(), method=method,
                                     headers={"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
                                              "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "redirect-form-robot"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read() or b"null")

    def open_issues(self) -> list[dict]:
        found = []
        for page in range(1, 11):                   # at most 1000 open issues are looked at in one run
            batch = self._call("GET", f"/issues?state=open&sort=created&direction=asc&per_page=100&page={page}")
            found += batch
            if len(batch) < 100:
                break
        return found

    def comment(self, number: int, text: str) -> None:
        self._call("POST", f"/issues/{number}/comments", {"body": text})

    def label(self, number: int, label: str) -> None:
        self._call("POST", f"/issues/{number}/labels", {"labels": [label]})

    def labels(self, number: int) -> list[str]:
        return [lb.get("name") for lb in self._call("GET", f"/issues/{number}/labels") if type(lb) is dict]

    def close(self, number: int, labels: list[str], completed: bool) -> None:
        for label in labels:
            self.label(number, label)
        self._call("PATCH", f"/issues/{number}", {"state": "closed", "state_reason": "completed" if completed else "not_planned"})


def is_request(issue) -> bool:
    if type(issue) is not dict or "pull_request" in issue or type(issue.get("number")) is not int:
        return False
    labels = [lb.get("name") for lb in issue.get("labels") or [] if type(lb) is dict]
    title = issue.get("title")
    return issue.get("state") == "open" and (LABEL in labels or (type(title) is str and title.startswith(TITLE_PREFIX)))


def requests_to_process(listed: list, event: dict) -> list[dict]:
    """Open request issues, oldest first. The issue of the event is added in case the list does not show it yet."""
    issues = {i["number"]: i for i in listed if is_request(i)}
    trigger = event.get("issue") if type(event) is dict else None
    if is_request(trigger):
        issues.setdefault(trigger["number"], trigger)
    return [issues[n] for n in sorted(issues)][:MAX_ISSUES_PER_RUN]


FOOTER = ("<sub>Decided automatically by `redirect_form/tools/process_issues.py`; no person took part. Anyone can re-check the whole "
          "file: `python redirect_form/tools/verify_requests.py --online`. / Решение принято автоматически, без участия человека. "
          "Весь файл может перепроверить любой.</sub>")


def reply(result: V.Result) -> str:
    """The robot's comment. Fixed texts and values the checks have validated — never a requester's own words."""
    head = {"accepted": "Accepted / Принято", "duplicate": "Already recorded / Уже записано",
            "retry": "Not decided yet / Решение пока не принято"}.get(result.status, f"Rejected / Отклонено — `{result.code}`")
    state = V.MESSAGES["state_" + result.state] if result.state else {"en": "", "ru": ""}
    lines = [f"**{head}**", "", (result.text("en") + " " + state["en"]).strip(), "", (result.text("ru") + " " + state["ru"]).strip()]
    if result.status == "accepted":
        r = result.record
        lines += ["", f"- address 1: `{r['address_1']}`", f"- address 2: `{r['address_2']}`", f"- evidence: `{r['evidence_tx']}`"]
    return "\n".join(lines + ["", FOOTER])


def notice(row_no: int) -> str:
    """Comment for the issue of an earlier request once another request names a different address 2."""
    texts = [V.MESSAGES["notice_other_request"][lang].format(row=row_no) + " " + V.MESSAGES["state_not_issued"][lang] for lang in ("en", "ru")]
    return "\n".join(["**Two different requests — the payout is not issued / Две разные заявки — выплата не выпускается**", "",
                      texts[0], "", texts[1], "", FOOTER])


def notify_not_issued(rows: list[dict], github) -> None:
    """Every issue behind an address 1 with two different requests carries the notice — once (a label marks it).
    Run after every pass, so a notice lost to a failed call is sent by the next run."""
    for outcome in V.outcomes(rows):
        if outcome["state"] == "not_issued":
            group = [row for row in rows if row["address_1"].lower() == outcome["address_1"].lower()]
            for row in group:
                if NOT_ISSUED_LABEL not in github.labels(row["issue_number"]):
                    github.comment(row["issue_number"], notice(group[-1]["request_no"]))
                    github.label(row["issue_number"], NOT_ISSUED_LABEL)


def write_files(rows: list[dict], root: Path) -> None:
    (root / FILES[1]).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    (root / FILES[0]).write_text(csv_text(rows), encoding="utf-8")
    (root / FILES[2]).write_text(status_text(rows), encoding="utf-8")


def git(*args: str, root: Path = ROOT) -> None:
    subprocess.run(["git", *args], cwd=root, check=True)


def publish(row: dict, root: Path = ROOT) -> None:
    """Commit the three files and push. If someone pushed meanwhile: rebase and try again; a conflict stops the run."""
    git("add", *FILES, root=root)
    git("commit", "-m", f"redirects: accept request {int(row['request_no'])} (issue #{int(row['issue_number'])})", root=root)
    for _ in range(3):
        if subprocess.run(["git", "push"], cwd=root).returncode == 0:
            return
        git("pull", "--rebase", root=root)
    git("push", root=root)


def note(line: str) -> None:
    """A line for the run log and, on GitHub, for the summary page of the run."""
    print(line, flush=True)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "  \n")


def decide(text: str, created_at: int, chains, data: V.Data, rows: list[dict], round_pauses=()) -> V.Result:
    """verify_request, asked again within the run while the readers do not agree; what they answered goes to the log."""
    for pause in (*round_pauses, None):
        V.TRACE.clear()
        result = V.verify_request(text, created_at, chains, data, rows)
        for line in V.TRACE:
            note("  " + line)
        if result.status != "retry" or pause is None:
            return result
        note(f"  the readers did not agree; asking again in {pause} s")
        time.sleep(pause)


def process(issues: list[dict], github, chains, data: V.Data, root: Path, publish_row, now=None, round_pauses=()) -> bool:
    """Decide the issues in order. Returns False if the run had to stop before the end (a request waits for the
    chain readers): later requests must not overtake an earlier undecided one."""
    rows = load_rows(root)
    for issue in issues:
        number = issue["number"]
        text = V.extract_request(issue.get("body"))
        if text is None:
            result = V.Result("rejected", "no_request_block")
        else:
            result = decide(text, unix(issue["created_at"]), chains, data, rows, round_pauses)
        note(f"issue #{number}: {result.status} {result.code}")
        if result.status == "retry":
            print(f"::error title=Request #{number} is waiting::The Ethereum readers did not agree or did not answer; "
                  "the request stays open and is asked again by the next run.")
            if not any(type(lb) is dict and lb.get("name") == "redirect-retry" for lb in issue.get("labels") or []):
                github.label(number, "redirect-retry")
                github.comment(number, reply(result))
            return False
        if result.status == "accepted":
            when = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
            row = {"request_no": result.row, "accepted_at_utc": when, **result.record, "issue_number": number,
                   "issue_created_at_utc": issue["created_at"]}
            write_files(rows + [row], root)
            publish_row(row)                    # the file is public before the issue says "accepted"
            rows.append(row)
        github.comment(number, reply(result))
        labels = [{"accepted": "redirect-accepted", "duplicate": "redirect-duplicate"}.get(result.status, "redirect-rejected")]
        if result.status == "accepted" and result.state == "not_issued":
            labels.append(NOT_ISSUED_LABEL)             # this reply already says it; the earlier issues are told below
        github.close(number, labels, completed=result.status != "rejected")
    notify_not_issued(rows, github)
    return True


def main() -> int:
    if V.Account is None:
        sys.exit("eth-account is not installed: the robot does not run on one signature implementation")
    data = V.load_data(ROOT)
    if len(data.config["rpc_endpoints"]) < 2:
        sys.exit("two independent Ethereum nodes are required in docs/config.json")
    git("pull", "--ff-only")                    # a queued run starts from an old commit: take the current file
    broken = [(r.get("request_no"), why) for r, why in verify_file(ROOT, data) if why != "ok"]
    if broken:
        sys.exit(f"redirects/requests.jsonl does not pass its own checks, refusing to add to it: {broken}")
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        event = json.load(f)
    github = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"], os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    issues = requests_to_process(github.open_issues(), event)
    note(f"open request issues: {[i['number'] for i in issues]}")
    chains = usable(make_readers(data.config), data.config, say=note)
    note(f"readers that can be asked in this run: {len(chains)} ({sum(getattr(r, 'public', True) for r in chains)} public)")
    if len(chains) < 2:
        print("::warning title=Too few Ethereum readers::Fewer than two readers answered the health check; "
              "requests cannot be decided until more of them answer.")
    return 0 if process(issues, github, chains, data, ROOT, publish, round_pauses=ROUND_PAUSES) else 1


if __name__ == "__main__":
    sys.exit(main())
