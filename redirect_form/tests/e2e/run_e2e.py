"""End-to-end check of the page in a real browser (Chromium through Playwright). Local only.

    python redirect_form/tests/e2e/run_e2e.py [--screens DIR]      (needs `playwright` with Chromium and `cryptography`)

It serves docs/ with `python -m http.server` on a free localhost port, opens the page, and walks through every
step as a person would — in English and Russian, at desktop and phone width. A fake wallet (window.ethereum)
signs with TEST keys (one account for address 1, one for address 2, switched as a person would); the Ethereum node
is faked; the register is replaced by a small test register whose "address 1" is a test key, and the contact key
by a throw-away key made here. Each run checks the produced request with the robot's own code, decrypts the
contact, asserts that the page talked to nobody but localhost and the node, and saves screenshots to DIR (a
temporary folder if not given). The server is stopped by its PID at the end.
"""
from __future__ import annotations

import base64
import json
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

FORM = Path(__file__).resolve().parents[2]            # redirect_form/
REPO = FORM.parent                                    # the repository root
SITE = REPO / "docs"
sys.path[:0] = [str(FORM / "tools"), str(FORM / "tests")]
sys.dont_write_bytecode = True

import helpers as H  # noqa: E402
import verify_request as V  # noqa: E402
from cryptography.hazmat.primitives import hashes, serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding, rsa  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402

SCREENS = Path(sys.argv[sys.argv.index("--screens") + 1]) if "--screens" in sys.argv else Path(tempfile.mkdtemp(prefix="redirect_form_screens_"))
TEST_KEY = {}                                         # a throw-away RSA key pair for the contact, made in main()
VIEWPORTS = {"desktop": (1280, 900), "mobile": (390, 844)}
CONTACT = "Telegram @example — тест"
FAKE_WALLET = """
window.ethereum = { request: async ({ method, params }) => {
  if (method === 'eth_requestAccounts' || method === 'eth_accounts') return window.__walletAccounts(method);
  if (method === 'wallet_requestPermissions') return window.__walletChooser();
  if (method === 'personal_sign') return window.__walletSign(params[0], params[1]);
  throw new Error('the page asked the wallet for ' + method);
} };
"""


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_flow(browser, base: str, lang: str, viewport: str, world: H.World, stats: dict) -> None:
    config = dict(json.loads((SITE / "config.json").read_text()), contact_public_key_spki_b64=TEST_KEY["public"])
    block = {"number": hex(H.BLOCK), "hash": H.BLOCK_HASH, "timestamp": hex(int(time.time()) - 900)}
    other_hosts, console_errors, wallet_calls, rpc_calls = [], [], [], []
    # The fake wallet: "accounts" is what it shows to the page now; "chooser" is what it shows after the person has
    # gone through the wallet's account chooser (wallet_requestPermissions).
    keys = {world.a1.lower(): world.k1, world.a2.lower(): world.k2, world.other.lower(): world.k_other}
    wallet = {"accounts": [world.other.lower()], "chooser": [world.other.lower()]}
    width, height = VIEWPORTS[viewport]
    page = browser.new_context(viewport={"width": width, "height": height}, locale="en-US").new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))
    page.on("request", lambda r: other_hosts.append(r.url) if urllib.parse.urlsplit(r.url).hostname != "127.0.0.1" else None)

    def fake_node(route):
        call = route.request.post_data_json
        rpc_calls.append((urllib.parse.urlsplit(route.request.url).hostname, call["method"], call["params"][0]))
        if "publicnode" in route.request.url:                    # the first node is "down": the page must try the next
            return route.abort()
        route.fulfill(json={"jsonrpc": "2.0", "id": call["id"], "result": block})

    def sign(hex_text: str, account: str) -> str:
        wallet_calls.append(("personal_sign", account))
        assert account.lower() in wallet["accounts"]            # a wallet signs only with an account it has shown
        return H.personal_sign(bytes.fromhex(hex_text[2:]).decode("utf-8"), keys[account.lower()])

    def accounts(method: str) -> list:
        wallet_calls.append((method, None))
        return wallet["accounts"]

    def chooser() -> list:
        wallet_calls.append(("wallet_requestPermissions", None))
        wallet["accounts"] = list(wallet["chooser"])
        return [{"parentCapability": "eth_accounts"}]

    for url in config["rpc_endpoints"]:
        page.route(url + "**", fake_node)
    page.route("**/config.json", lambda r: r.fulfill(json=config))         # the real config with a throw-away contact key
    page.route("**/data/payouts.json", lambda r: r.fulfill(json={"payees": world.data.payees}))
    page.route("**/data/eligible_pairs.json", lambda r: r.fulfill(json={"pairs": world.data.pairs}))
    page.expose_function("__walletAccounts", accounts)
    page.expose_function("__walletChooser", chooser)
    page.expose_function("__walletSign", sign)
    page.add_init_script(FAKE_WALLET)

    shot_no = [0]

    def shot(name: str, selector: str | None = None) -> None:
        shot_no[0] += 1
        path = SCREENS / f"{viewport}_{lang}_{shot_no[0]:02d}_{name}.png"
        page.wait_for_timeout(100)
        (page.locator(selector) if selector else page).screenshot(path=str(path), **({} if selector else {"full_page": True}))
        stats["screens"] += 1

    def text_of(selector: str) -> str:
        return page.locator(selector).inner_text().strip()

    page.goto(base + "/index.html")
    page.wait_for_selector("body[data-ready]")
    if lang == "ru":
        page.click("#lang-ru")
    assert page.locator("html").get_attribute("lang") == lang
    assert page.locator("#local-test").is_visible()               # served from this computer: the page says so
    assert page.locator("#link-docs").get_attribute("href") == f"https://github.com/{config['repo']}/tree/HEAD/redirect_form"
    assert page.locator("#a2").is_disabled() and page.locator("#prepare").is_disabled()
    rule = text_of(".rule")
    assert ("Two different requests — the payout is not issued" in rule) or ("Две разные заявки — выплата не выпускается" in rule)
    assert "first accepted" not in rule and "первая принятая" not in rule
    shot("start")
    shot("rule_two_different_requests", ".rule")

    # Step 1: wrong forms of address 1, then the right one.
    page.fill("#a1", "0x1234")
    assert "msg bad" in page.locator("#a1-msg").get_attribute("class")
    wrong_case = world.a1[:6] + world.a1[6:].swapcase()
    page.fill("#a1", wrong_case)
    assert ("checksum" in text_of("#a1-msg")) or ("контрольной суммой" in text_of("#a1-msg"))
    stranger = H.address(H.key("stranger"))
    page.fill("#a1", stranger)
    assert page.locator("#a1-msg a").get_attribute("href").endswith("/issues/new?template=address-correction.md")
    shot("step1_not_in_register", "#step1")
    page.fill("#a1", world.a1.lower())                           # lower case as copied from an explorer
    assert "msg ok" in page.locator("#a1-msg").get_attribute("class") and page.locator("#payouts-table tr").count() == 3
    shot("step1_ok", "#step1")

    # Step 2: an address that cannot be named, then the eligible one.
    page.fill("#a2", world.other)
    assert "msg bad" in page.locator("#a2-msg").get_attribute("class") and page.locator("#evidence").is_hidden()
    page.locator("#eligible summary").click()
    shot("step2_not_eligible", "#step2")
    page.fill("#a2", world.a2)
    expect(page.locator("#text")).to_have_value(re.compile("Ethereum block"))       # (the page's CSP forbids eval,
                                                                                    #  so no wait_for_function here)
    assert page.locator("#evidence a").get_attribute("href") == "https://etherscan.io/tx/" + H.EVIDENCE
    shot("step2_ok", "#step2")

    # Step 3: one text, two signatures. 3a — address 1: wrong account in the wallet, pasted mistakes, then the wallet.
    expected_text = V.canonical_text(world.a1, world.a2, H.BLOCK, H.BLOCK_HASH)
    signed = lambda: [c for c in wallet_calls if c[0] == "personal_sign"]
    assert page.input_value("#text") == expected_text
    assert text_of("#signer-1").endswith(world.a1) and text_of("#signer-2").endswith(world.a2)
    assert list(dict.fromkeys(c[0] for c in rpc_calls)) == ["ethereum-rpc.publicnode.com", "mainnet.gateway.tenderly.co"]
    assert rpc_calls[-1][1:] == ("eth_getBlockByNumber", "finalized") and {c[1] for c in rpc_calls} == {"eth_getBlockByNumber"}
    page.click("#sign-wallet-1")
    page.wait_for_selector("#wallet-msg-1.bad")
    assert world.other in text_of("#wallet-msg-1") and world.a1 in text_of("#wallet-msg-1") and signed() == []
    assert ("wallet_requestPermissions", None) in wallet_calls       # the page opened the wallet's account chooser once
    shot("step3a_wallet_wrong_account", "#part1")
    page.fill("#sig-1", H.personal_sign(expected_text, world.k_other))            # a signature of another key, pasted
    page.click("#sig-check-1")
    assert world.other in text_of("#sig-msg-1") and page.locator("#prepare").is_disabled()
    page.fill("#sig-1", H.personal_sign(expected_text, world.k2))                 # the signature of address 2 in box 3a
    page.click("#sig-check-1")
    assert "3b" in text_of("#sig-msg-1") and "msg bad" in page.locator("#sig-msg-1").get_attribute("class")
    page.fill("#sig-1", H.personal_sign(expected_text + "\n", world.k1))          # signed with a line break at the end
    page.click("#sig-check-1")
    assert ("line break" in text_of("#sig-msg-1")) or ("переводом строки" in text_of("#sig-msg-1"))
    shot("step3a_signature_errors", "#part1")
    page.fill("#sig-1", "0x1234")
    page.click("#sig-check-1")
    assert "msg bad" in page.locator("#sig-msg-1").get_attribute("class")
    wallet.update(accounts=[world.a1.lower()], chooser=[world.a1.lower()])
    page.click("#sign-wallet-1")
    page.wait_for_selector("#sig-msg-1.ok")
    assert signed() == [("personal_sign", world.a1)]
    assert page.locator("#prepare").is_disabled() and text_of("#sig-msg-2") == ""    # one signature is not enough
    shot("step3a_signed", "#part1")

    # 3b — address 2: the wallet still shows only address 1; then the person adds the account of address 2.
    page.click("#sign-wallet-2")
    page.wait_for_selector("#wallet-msg-2.bad")
    assert world.a2 in text_of("#wallet-msg-2") and len(signed()) == 1             # refused before asking to sign
    shot("step3b_wallet_wrong_account", "#part2")
    page.fill("#sig-2", H.personal_sign(expected_text, world.k1))                 # the signature of address 1 in box 3b
    page.click("#sig-check-2")
    assert "3a" in text_of("#sig-msg-2") and page.locator("#prepare").is_disabled()
    wallet["chooser"] = [world.a2.lower(), world.a1.lower()]                       # address 2 gets chosen in the wallet
    page.click("#sign-wallet-2")
    page.wait_for_selector("#sig-msg-2.ok")
    assert signed()[-1] == ("personal_sign", world.a2)
    assert page.locator("#prepare").is_enabled()
    shot("step3b_signed", "#part2")
    shot("step3_both_signed", "#step3")

    # Step 4 and 5: contact, the request, the link.
    page.fill("#contact", "я" * 250)
    assert "msg bad" in page.locator("#contact-msg").get_attribute("class")      # 500 bytes do not fit
    page.fill("#contact", CONTACT)
    page.click("#prepare")
    page.wait_for_selector("#submit:not([hidden])")
    shot("step4_step5", "#step5")
    produced = page.input_value("#request-json")
    request = json.loads(produced)
    result = V.verify_request(produced, int(time.time()), world.chains, world.data, [])
    assert (result.status, result.code) == ("accepted", "accepted"), result.code
    assert (request["v"], request["signature_1"], request["signature_2"]) == (
        2, H.personal_sign(expected_text, world.k1), H.personal_sign(expected_text, world.k2))
    oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
    assert TEST_KEY["private"].decrypt(base64.b64decode(request["contact_enc"]), oaep).decode() == CONTACT
    link = urllib.parse.urlsplit(page.locator("#issue-link").get_attribute("href"))
    query = urllib.parse.parse_qs(link.query)
    assert (link.netloc, link.path) == ("github.com", f"/{config['repo']}/issues/new")
    assert query["template"] == ["redirect-request.md"] and query["title"] == ["Redirect request: " + world.a1]
    assert V.extract_request(query["body"][0]) == produced and expected_text in query["body"][0]
    stats["url_chars"] = max(stats.get("url_chars", 0), len(page.locator("#issue-link").get_attribute("href")))

    # "Check a request": the produced request passes, a changed one does not.
    page.fill("#check-json", produced)
    page.click("#check-run")
    page.wait_for_selector("#check-msg.ok")
    assert page.input_value("#check-text") == expected_text
    shot("check_ok", "#checker")
    page.fill("#check-json", produced.replace(world.a2, world.other))
    page.click("#check-run")
    page.wait_for_selector("#check-msg.bad")
    swapped = dict(request, signature_1=request["signature_2"], signature_2=request["signature_1"])
    for bad, code in ((swapped, "signatures_swapped"), (dict(request, signature_2=request["signature_1"]), "signature_2_other_key")):
        page.fill("#check-json", json.dumps(bad, indent=2))
        page.click("#check-run")
        page.wait_for_selector("#check-msg.bad")
        assert text_of("#check-msg") == V.MESSAGES[code][lang]                    # the robot's own wording
    shot("check_rejected", "#checker")

    # Changing address 2 afterwards cancels both signatures and the request.
    page.fill("#a2", world.other)
    assert page.locator("#prepare").is_disabled() and page.locator("#submit").is_hidden()
    page.fill("#a2", world.a2)
    assert page.locator("#prepare").is_disabled() and page.input_value("#sig-1") == "" and page.input_value("#sig-2") == ""

    # Manual block entry: the text follows the entered block.
    page.locator("#manual-block summary").click()
    page.fill("#block-number", str(H.BLOCK + 7))
    page.fill("#block-hash", "0x" + "ab" * 32)
    page.click("#block-apply")
    assert page.input_value("#text") == V.canonical_text(world.a1, world.a2, H.BLOCK + 7, "0x" + "ab" * 32)
    shot("step3_manual_block", "#step3")
    page.click("#block-refresh")
    expect(page.locator("#text")).to_have_value(re.compile(H.BLOCK_HASH))
    for n in ("2", "1"):                                         # the order of the two signatures does not matter
        page.click("#sign-wallet-" + n)
        page.wait_for_selector(f"#sig-msg-{n}.ok")
    page.click("#prepare")
    page.wait_for_selector("#submit:not([hidden])")
    shot("full_page")

    assert other_hosts and all(urllib.parse.urlsplit(u).hostname in ("ethereum-rpc.publicnode.com", "mainnet.gateway.tenderly.co")
                               for u in other_hosts), other_hosts
    assert console_errors == [] or all("net::ERR_FAILED" in e for e in console_errors), console_errors
    stats["flows"] += 1
    page.context.close()


def run_real_data(browser, base: str, stats: dict) -> None:
    """The page with the real register and the real list (no signing): first payee with an eligible address."""
    pairs = json.loads((SITE / "data/eligible_pairs.json").read_text())["pairs"]
    payees = json.loads((SITE / "data/payouts.json").read_text())["payees"]
    a1 = sorted((a for a in pairs if payees[a]["kind"].startswith("key")), key=lambda a: -len(pairs[a]))[0]
    page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
    page.route("https://**", lambda r: r.abort())                # no node: the page must say so and offer manual entry
    page.goto(base + "/index.html")
    page.wait_for_selector("body[data-ready]")
    page.fill("#a1", a1)
    page.wait_for_selector("#a1-msg.ok")
    page.locator("#eligible summary").click()
    assert page.locator("#eligible-list li").count() == len(pairs[a1])
    page.locator("#eligible-list button").first.click()
    page.wait_for_selector("#block-line.bad")
    page.screenshot(path=str(SCREENS / "realdata_en_steps_1_2_no_node.png"), full_page=True)
    stats["screens"] += 1
    page.context.close()


def main() -> int:
    SCREENS.mkdir(parents=True, exist_ok=True)
    private = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    public = private.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    TEST_KEY.update(private=private, public=base64.b64encode(public).decode())
    for old in SCREENS.glob("*.png"):
        old.unlink()
    port = free_port()
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(SITE)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    stats = {"flows": 0, "screens": 0}
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            print("browser: Chromium", browser.version)
            for viewport in VIEWPORTS:
                for lang in ("en", "ru"):
                    run_flow(browser, base, lang, viewport, H.World(), stats)
                    print(f"flow ok: {viewport} {lang}")
            run_real_data(browser, base, stats)
            browser.close()
    finally:
        server.terminate()                                       # only the server this script started, by its PID
        server.wait(timeout=10)
        print(f"http.server pid {server.pid} stopped")
    print(f"flows passed: {stats['flows']}/4, screenshots: {stats['screens']} in {SCREENS}, longest issue link: {stats.get('url_chars')} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
