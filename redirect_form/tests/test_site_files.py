"""The shipped files agree with each other: config and CSP, vendored hashes, texts in both languages, the workflow."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import verify_request as V

REPO = Path(__file__).resolve().parents[2]            # the repository root
SITE = REPO / "docs"                                  # the page, served by GitHub Pages


def test_every_node_of_the_config_is_allowed_by_the_page_csp_and_nothing_else_is():
    config = json.loads((SITE / "config.json").read_text())
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', (SITE / "index.html").read_text()).group(1)
    connect = re.search(r"connect-src ([^;]+)", csp).group(1).split()
    assert connect == ["'self'"] + config["rpc_endpoints"] and len(config["rpc_endpoints"]) >= 2
    assert "default-src 'none'" in csp and "script-src 'self'" in csp and "unsafe" not in csp


def test_page_loads_nothing_from_other_sites():
    html = (SITE / "index.html").read_text()
    assert re.findall(r'(?:src|href)="(?!https://)([^"]+)"', html) == ["style.css", "app.js"]
    assert not re.findall(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="https?://', html)
    urls = set(re.findall(r"https?://[A-Za-z0-9.-]+", (SITE / "app.js").read_text() + (SITE / "lib.js").read_text()))
    assert urls == {"https://github.com", "https://etherscan.io"}             # links for the person, never fetched


def test_vendored_files_match_the_recorded_hashes():
    table = (SITE / "vendor/VENDORED.md").read_text()
    files = [p for p in (SITE / "vendor").rglob("*") if p.is_file() and p.name != "VENDORED.md"]
    assert len(files) == 5
    for p in files:
        assert hashlib.sha256(p.read_bytes()).hexdigest() in table, p


def test_config_matches_the_rule_and_the_data():
    config = json.loads((SITE / "config.json").read_text())
    pairs = json.loads((SITE / "data/eligible_pairs.json").read_text())
    payees = json.loads((SITE / "data/payouts.json").read_text())["payees"]
    assert config["token_contract"] == pairs["token_contract"] == "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
    assert config["boundary_block"] == pairs["boundary_block"] and config["min_transfer_units"] == "1000000000"
    assert (config["boundary_block"], config["boundary_time"]) == (26476573, 1795421711) and config["max_block_age_hours"] == 24
    assert config["repo"] == "Konyakoff/gonka-wgnk-bridge-compensation" and not any(k.startswith("TODO") for k in config)
    for a1, listed in pairs["pairs"].items():
        assert a1 in payees and listed
        for p in listed:
            assert p["a2"] != a1 and p["a2"] not in (V.ZERO, config["token_contract"]) and p["block"] <= config["boundary_block"]
            assert V.RE_HASH.fullmatch(p["evidence_tx"]) and p["a2_kind"] != "contract"
            assert float(p["amount"]) >= 1


def test_canonical_text_is_the_agreed_one():
    a1, a2 = "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed", "0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359"
    assert V.canonical_text(a1, a2, 26640000, "0x" + "ab" * 32) == (
        "Gonka WGNK bridge compensation. I control the address 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed and ask that "
        "the compensation calculated for it be sent to 0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359. This is not a "
        "transaction: it moves no funds and gives no approvals. Ethereum block 26640000, hash 0x" + "ab" * 32 + ".")
    template = V.CANONICAL.replace("{a1}", "${a1}").replace("{a2}", "${a2}").replace("{n}", "${blockNumber}").replace("{h}", "${blockHash}")
    js = "".join(re.findall(r"`([^`]*)`", (SITE / "lib.js").read_text().split("export function canonicalText")[1].split("}\n")[0]))
    assert js == template                                                       # the page builds the very same line


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_page_texts_exist_in_both_languages_and_every_key_is_used():
    script = ("import { TEXTS } from '%s'; process.stdout.write(JSON.stringify(TEXTS));" % (SITE / "i18n.js").as_uri())
    texts = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout)
    assert set(texts["en"]) == set(texts["ru"])
    used = (SITE / "index.html").read_text() + (SITE / "app.js").read_text()
    for key in re.findall(r'data-i18n="([^"]+)"', used):
        assert key in texts["en"], key
    for lang in texts.values():
        for key, value in lang.items():
            assert value.strip() and "однозначно" not in value and "гарантированно" not in value, key


def test_workflow_never_puts_issue_text_into_a_script():
    wf = (REPO / ".github/workflows/redirect-request.yml").read_text()
    code = "\n".join(line for line in wf.splitlines() if not line.lstrip().startswith("#"))
    runs = re.findall(r"run: (?:\|\n((?:\s{10,}.*\n?)+)|(.*))", code)
    assert runs and all("${{" not in a + b for a, b in runs)
    assert re.findall(r"\$\{\{([^}]+)\}\}", code) == [" secrets.GITHUB_TOKEN ", " secrets.REDIRECT_RPC_EXTRA "]   # both only in env:
    assert "permissions:\n  contents: write" in code and "issues: write" in code and "cancel-in-progress: false" in code
    assert all(re.fullmatch(r"[0-9a-f]{40}", ref) for ref in re.findall(r"uses: [\w/-]+@(\S+)", code))
    assert "--require-hashes" in code and "pull_request_target" not in code


def test_workflow_runs_only_for_this_repository_and_only_for_request_issues():
    wf = (REPO / ".github/workflows/redirect-request.yml").read_text()
    config = json.loads((SITE / "config.json").read_text())
    assert f"github.repository == '{config['repo']}'" in wf
    assert "contains(github.event.issue.labels.*.name, 'redirect-request')" in wf and "startsWith(github.event.issue.title, 'Redirect request: ')" in wf
    for template in (REPO / ".github/ISSUE_TEMPLATE").glob("*.md"):          # no other template of the repository starts the robot
        head = template.read_text().split("---")[1]
        is_ours = template.name == "redirect-request.md"
        assert ("redirect-request" in head) == is_ours and ('title: "Redirect request: ' in head) == is_ours, template.name


def test_pages_are_served_as_plain_files():
    assert (SITE / ".nojekyll").exists() and (SITE / "index.html").exists()


def test_request_template_submitted_unchanged_is_a_plain_rejection():
    """The throw-away request of the README ("Switching the form on", step 7)."""
    body = (REPO / ".github/ISSUE_TEMPLATE/redirect-request.md").read_text().split("---", 2)[2]
    text = V.extract_request(body)
    assert text is not None
    result = V.verify_request(text, 0, [], V.load_data(REPO), [])
    assert (result.status, result.code) == ("rejected", "not_ascii")

