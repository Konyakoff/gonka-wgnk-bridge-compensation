# Change of payout address when the key of an address is stolen

Russian version: [README.ru.md](README.ru.md). The form itself: <https://konyakoff.github.io/gonka-wgnk-bridge-compensation/>

The register of this package pays every amount to the Ethereum address it was calculated for. A holder whose key
was stolen has a problem: whoever holds the key can take what arrives at that address. This part of the package
lets such a holder name another delivery address — by a rule that is the same for everyone and is checked by a
program, with no person deciding anything and no server: a static page, a GitHub Actions job ("the robot") that
repeats every check, and public files that anyone can re-check.

The form does not change any amount and does not add anyone to the register. It only says where the payout of an
address that is already in the register is to be delivered. It is switched on separately from the publication of
the package (see "Switching the form on").

## The rule

A payee of the register ("address 1") may name another delivery address ("address 2") if all of this holds:

1. **Address 1 itself sent WGNK to address 2 by a direct transfer not later than Ethereum block 26,476,573**
   (23 Nov 2026 08:15:11 UTC — the first publication of the compensation rules). Only WGNK counts, at least 1 WGNK,
   over the whole history of the token.
2. **Both addresses sign the request.** Address 1 and address 2 sign the same one-line text, each with an
   off-chain text signature (EIP-191 `personal_sign`). Never a transaction, never EIP-712, never `eth_sign`.
3. **Address 2 is an ordinary key address**, not a contract.

**Two different requests — the payout is not issued.** Every valid request is recorded. If the valid requests for
an address 1 all name the same address 2, the payout of address 1 goes there. If they name different addresses 2,
the payout of address 1 is not sent to anyone: it stays listed, the right to it is kept, and what happens to it can
only be decided by a vote of the network's governance — the treatment the package gives to every amount that cannot
be delivered. An identical repeat changes nothing. There are no deadlines: the outcome is what the list of valid
requests says at the moment the payer reads it.

Why each part:

- *The transfer before the boundary.* A signature made with the key of address 1 cannot tell the owner from someone
  who stole the key — both hold it. Only something done before the theft and recorded on chain can. The boundary is
  the moment the rules became public: after it, a transfer could be made in order to qualify.
- *The signature of address 2.* The key of address 1 may also be in a thief's hands. The signature of address 2
  shows that whoever files the request controls the address that will receive the payout — so nobody can name a
  third party's address, or a dead wallet, out of spite.
- *Two different requests.* A thief who holds the key of address 1 gains nothing by filing a second request: the
  payout is then not issued, not sent to him. And an owner whose signature was obtained by deceit can stop the
  redirect by filing a request of their own.

The signed text is exactly one line (ASCII, single spaces, no line break at the end), the same for both signatures:

```
Gonka WGNK bridge compensation. I control the address <A1> and ask that the compensation calculated for it be sent to <A2>. This is not a transaction: it moves no funds and gives no approvals. Ethereum block <N>, hash <H>.
```

`<A1>`, `<A2>` are EIP-55 addresses, `<N>` a decimal block number, `<H>` is `0x` + 64 lower-case hex. The robot
never accepts free text: it rebuilds this line from (A1, A2, N, H) and checks both signatures against it. (N, H) must
be a real Ethereum block not more than 24 h older than the request: a block hash cannot be known in advance, so the
signatures were made after that block. That is the proof of freshness without a server.

## Who can use it

Built from the register of this package (1,029 payees):

| | |
|---|---|
| payees with at least one address 2 that meets the rule | 139 (100 key addresses, 39 key addresses with EIP-7702 delegation) |
| pairs address 1 → address 2 | 195 |
| payees with 1 / 2 / 3 or more such addresses | 109 / 20 / 10 |
| option 1: of those payees, paid / owed ETH, USDT or USDC / only WGNK v2 | 127 / 38 / 89 |
| option 2 | 134 / 47 / 87 |
| option 3 | 139 / 54 / 85 |
| payees owed money (ETH, USDT or USDC) in at least one option | 54 |
| owed to those 139 payees, option 3 | 1,550,196.38 WGNK v2; 40,591.55 USDT; 19,028.31 USDC; 4.4214 ETH |

For the other 890 payees nothing changes: their payout goes to the address in the register.

## How it works

```
 person ── docs/ (the page, GitHub Pages) ───► GitHub issue "Redirect request: <A1>" with one ```json block
            checks everything locally,                        │
            reads one recent block from a public node         ▼
                                              .github/workflows/redirect-request.yml
                                              redirect_form/tools/process_issues.py  (all open requests, oldest first)
                                                └ redirect_form/tools/verify_request.py  (the decision, a pure function)
                                                     ├ docs/data/payouts.json, eligible_pairs.json, docs/config.json
                                                     └ a pool of independent Ethereum nodes (redirect_form/tools/rpc.py)
                                                              │ accepted                     │ rejected
                                                              ▼                              ▼
                                   redirects/requests.csv + .jsonl + status.csv     comment with the reason (EN+RU),
                                   (commit, push); comment "accepted", close;        label redirect-rejected, close
                                   two different requests -> both issues are told
```

| Path in the repository | What it is |
|---|---|
| `docs/index.html`, `app.js`, `lib.js`, `i18n.js`, `style.css` | the page: plain ES modules, no build step, English and Russian |
| `docs/config.json` | repository, token, boundary block and time, block age limit, the Ethereum nodes (two for the page, the whole pool for the robot), the public key for the contact |
| `docs/data/payouts.json`, `eligible_pairs.json` | built from the package by `redirect_form/tools/build_eligible_pairs.py` |
| `docs/data/messages.json` | the robot's replies (EN + RU) — one file for the robot and for the page |
| `docs/vendor/` | pinned copies of `@noble/hashes` (Keccak-256) and `@noble/secp256k1`; hashes in `VENDORED.md` |
| `redirects/` | the public files: every accepted request (`requests.csv`, `requests.jsonl`) and what follows from them per address 1 (`status.csv`) |
| `.github/workflows/redirect-request.yml`, `.github/ISSUE_TEMPLATE/redirect-request.md` | the robot's workflow and the issue template the page fills in |
| `redirect_form/tools/verify_request.py` | the robot's core: checks one request; chain readers are passed in, so tests fake them |
| `redirect_form/tools/purecrypto.py` | Keccak-256 and secp256k1 recovery in plain Python — the independent second implementation |
| `redirect_form/tools/process_issues.py` | the robot around the core: GitHub issues, the three files, git |
| `redirect_form/tools/verify_requests.py` | re-checks the public files, offline or `--online` |
| `redirect_form/tools/rpc.py` | read-only JSON-RPC reader (urllib, no keys) |
| `redirect_form/tools/build_eligible_pairs.py`, `fetch_tx_facts.py`, `tx_facts.json`, `check_pairs_online.py` | how the two lists are built and checked (see "Data") |
| `redirect_form/tools/decrypt_contact.py`, `sign_offline_example.py` | for the holder of the contact key; for a payee who signs offline |
| `redirect_form/tests/` | pytest suite, Node cross-check, browser end-to-end script |
| `redirect_form/requirements.in`, `requirements.txt` | `eth-account==0.14.0` and its 22 dependencies, every file pinned by hash |

The page is in `docs/` and the public files in `redirects/` because GitHub Pages and a reader expect them at the
root; everything else of the form is in `redirect_form/`.

## What the robot checks, in order

1. **Format**, strictly: exactly the nine fields (`v` = 2), each once; addresses in EIP-55 with a matching checksum;
   hashes in lower case; `block_number` a whole number; two signatures of 65 bytes with v = 0/1/27/28; contact empty
   or exactly one RSA-4096 ciphertext; plain ASCII; at most 4096 characters; and the text must be exactly what a
   JSON writer produces from those fields (no repeated key, no escape sequences, no `2.0`) — so the page and the
   robot cannot read the same text differently.
2. **Address 1 is a payee** of the register.
3. **The pair is in the list of eligible pairs**, address 2 is not address 1, the zero address or the token
   contract, and `evidence_tx` is the listed evidence.
4. **Two signatures**: the line is rebuilt; `signature_1` must recover to address 1 and `signature_2` to address 2 —
   each recovered by `eth-account` and by `purecrypto.py`; if the two implementations ever disagree the robot
   refuses to decide. The reply says which of the two signatures is wrong, or that they are swapped.
5. **The same pair already recorded** → no-op ("duplicate").
6. **Evidence, re-read from the chain on at least two independent nodes that agree**: the transaction exists, succeeded, is in a block
   ≤ 26,476,573, `tx.from` is address 1, `tx.to` is the WGNK contract and the call is `transfer(address 2, amount)`,
   the receipt has `Transfer(address 1 → address 2)` of the WGNK contract for ≥ 1 WGNK; and address 2 has no
   contract code today (an EIP-7702 delegation of a key address is fine).
7. **The block** (N, H): exists with this hash on at least two nodes, and no node names another hash; its time is not more than 24 h before the creation
   time of the issue and not more than 5 min after it.

A request that passes is **recorded**, whatever was recorded before. Then the outcome per address 1 is derived
from the whole list and written to `redirects/status.csv` in the same commit: `redirect` (one address 2 named) or
`not_issued` (two different requests). When a request makes it `not_issued`, the robot says so in its reply and
also posts a notice in the issue of every earlier request for that address 1 (a fixed text; a label marks the
issues that have been told, and every run sends what an earlier run failed to send).

Checks 1–5 need no network and come first, so junk never costs a chain read.

**How the chain is read.** The robot asks a pool of public Ethereum nodes of different operators
(`rpc_endpoints` and `rpc_endpoints_more` in `docs/config.json`; an optional reserve node can be added through the
repository secret `REDIRECT_RPC_EXTRA`). A node takes part in a run only if it returns the known hash of the boundary
block. A fact is taken when at least `rpc_min_agree` (2) nodes give the same answer, at least one of them a public
node, and no node gives a different one; nodes that are down or answer “not found” do not block it. “Not found”
is taken only when no node found the thing and at least three nodes said so. No single node is required and no
single node is believed: public nodes limit the request rate, and one of them was seen answering “not found” for
the receipt of an existing transaction. What every node answered is printed in the log of the run.

If too few nodes answer, or two nodes give different answers, nothing is decided: the issue stays open with the
label `redirect-retry`, later requests wait, and the next run (every 20 minutes) tries again. The freshness of the
block is counted from the creation of the issue, so a waiting request does not expire. A rejected or malformed issue never changes the files. Replies are fixed texts: nothing the
requester typed is echoed back.

"Direct transfer" is checked as a direct call: the transaction is signed by address 1 **and** calls `transfer` of
the WGNK contract with address 2 as the recipient. A transfer made for address 1 by a router, a trading bot or a
batch of a smart account does not count even though address 1 signed the transaction: in such a transaction the
recipient is chosen by the contract that was called, and the fee wallet of a bot would otherwise qualify.

## What an outside observer can check

Everything the outcome rests on is public, and none of it has to be taken on trust.

```bash
git clone https://github.com/Konyakoff/gonka-wgnk-bridge-compensation && cd gonka-wgnk-bridge-compensation
python redirect_form/tools/verify_requests.py             # Python 3.10+, nothing to install
python redirect_form/tools/verify_requests.py --online    # plus the chain facts, from the public Ethereum nodes of docs/config.json
python redirect_form/tools/verify_requests.py --history   # plus the git history of redirects/ (a full clone, git installed)
```

- **Every recorded request**: both signatures over the rebuilt text, address 1 in the register, the pair in the
  list, numbering without gaps, no pair recorded twice; that `requests.csv` and `status.csv` say exactly what
  follows from `requests.jsonl`. With `--online`: the evidence transfer and the block of every row on chain.
  One request can also be pasted into "Check a request" on the page.
- **The list of eligible pairs** is rebuilt from the package's own data:
  `python redirect_form/tools/build_eligible_pairs.py` (needs pandas and pyarrow) must reproduce
  `docs/data/payouts.json` and `docs/data/eligible_pairs.json` byte for byte;
  `python redirect_form/tools/check_pairs_online.py` runs the robot's own evidence check for every pair on chain.
- **A removed row** cannot be seen in the files themselves — only in the git history of `redirects/`. Removing
  one of two different requests would turn "not issued" back into a redirect, so whoever pays must check the
  history before using `status.csv`. `--history` does it: no commit ever removed or changed a row, and rows were
  added and `status.csv` changed only by commits of `github-actions[bot]`. A history rewritten by a force push is
  not visible in a fresh clone: compare with the releases (each contains `redirects/`) and with the request issues,
  which are never deleted.
- **The page**: it loads nothing from other sites (its Content-Security-Policy allows only itself and the two
  nodes named in `docs/config.json`); the third-party code in `docs/vendor/` is an unmodified copy whose hashes are
  in `docs/vendor/VENDORED.md`; the page never signs and never sees a private key.
- **The robot**: its workflow and code are in this repository; the actions it uses are pinned by commit, its
  Python dependencies by hash; every decision it made is a public issue comment and a public commit.

## Data

`redirect_form/tools/build_eligible_pairs.py` reads the package and writes the two lists.

- Payees and amounts: `registers/register.csv` and `registers/option_{1,2,3}_payouts.csv`; amounts are exact
  strings cut from the integer base-unit columns.
- Transfers: `data/raw/eth/wgnk_transfers.parquet`, complete up to block 26,476,573.
- Never address 2 (the lists are imported from the package's code, not retyped): the zero address, the WGNK
  contract, the attacker's addresses, `INFRA`, `INFRA_HOLDERS`, `ENTRY_POINTS`, `ROUTE_HOPS`, `BUILDERS`,
  `OWN_POOLS`, the Uniswap v3 pools and the v4 PoolManager, the pool factory, the money tokens, protocol contracts,
  block fee recipients — and every address the package's data shows to be a contract.
- The sender and the call of a transaction are in the package only for transactions after the start of the attack
  (`data/raw/eth/post_txs.json.gz`). For earlier ones they were read from Ethereum by
  `redirect_form/tools/fetch_tx_facts.py` (two independent public nodes, equal answers required) into
  `redirect_form/tools/tx_facts.json` — 167 transactions. Of the 195 pairs, the evidence of 38 is described by
  the package itself and of 157 by that file. The robot reads the evidence transaction from the chain again for
  every request.

Transfers from payees that did not qualify: 920 to pools, 454 to contracts outside the lists, 285 burns, 131 sent
by someone else, 98 to service addresses, 71 below 1 WGNK, 22 sent by address 1 through another contract, 12 to
the payee's own pool.

## Threat model

| Threat | What stops it | What remains |
|---|---|---|
| **Key thief** asks to send the compensation to his own address | Address 2 must have received a direct WGNK transfer from address 1 not later than block 26,476,573, and must sign; a thief's fresh address has no such transfer | A thief who held the key **before** the boundary and moved WGNK from address 1 to his address then has a valid pair and both keys. The owner can answer with a request of their own — then the payout is not issued, not sent to the thief. An owner with no eligible address of their own cannot |
| **Key thief** names a third party's eligible address out of spite (an exchange deposit address, a counterparty, a dead wallet) | Address 2 must sign the request; the thief does not hold that key | None for an address whose key he does not hold |
| **Key thief blocks** the owner's redirect: he holds the key of address 1 and controls another eligible address 2 | He gains nothing: with two different requests the payout is not issued, not sent to him | The owner's redirect is blocked; the payout stays listed until the network's governance decides. This is the price of the rule |
| **Signatures obtained by deceit** (the owner is talked into signing the genuine text) | The text says in plain words where the compensation goes; address 2 must pass the rule and sign; the owner can stop the redirect with a request of their own to a different eligible address | An owner with only one eligible address 2, both of whose signatures were obtained, has no second request to file. (The payout then goes to that address 2 — an address whose key the owner holds) |
| **Past counterparty / recipient** who has no key of address 1 | Needs the signature of address 1 | None without the key. With a stolen key he is the "key thief" of the rows above |
| **Phisher with a fake site** | The only thing ever signed is a text naming address 2, and address 2 must pass the rule and sign, so a fake page cannot redirect to a fresh address. The page repeats: no keys, no seed phrase, no transaction, no approval, no gas | A fake page can still talk a person into revealing a seed phrase or signing a transaction. Not solvable by code; the genuine address of the form is the one in this repository |
| **Replay** of an old or someone else's request | The text binds address 1, address 2 and a block; the block must be ≤ 24 h older than the issue; an identical repeat is a no-op; signatures for one pair are useless for another | A valid signed request can be filed by anyone who sees it within 24 h — it is still exactly what both key holders signed. The attached contact may then be someone else's (it is not signed) |
| **Spam / hostile issues** | The issue is data: never in a shell, file name or format string; strict format; fixed replies; junk costs no chain read; at most 50 issues per run; run time limit | A flood can delay honest requests and use Actions minutes. GitHub's own abuse limits apply |
| **Repository write compromise** | Minimal workflow permissions; actions pinned by commit; dependencies pinned by hash; the robot refuses to add to files that fail their own checks; `status.csv` must equal what follows from the requests; everything is in public git history; anyone can re-run `verify_requests.py` | Someone with write access can change the rules, the list or the files. A forged row cannot pass the signature checks, but a **removed** row is visible only in git history |
| **An Ethereum node lies, is stale or is down** | A pool of nodes of different operators; at least two must give the same answer for every chain fact and none may give a different one; a node must first return the known hash of the boundary block; "not found" is taken only when nobody found the thing; a disagreement decides nothing | Two colluding or equally broken providers that agree while every other node of the pool is silent. If too few nodes answer, requests wait (they do not expire) |
| **An error in this code** | Small code without frameworks; two independent signature implementations that must agree; the page's JavaScript cross-checked against the Python; a test suite; public files re-checkable by anyone; this code pays nothing — it only writes a list | A logic error in the rule itself or in the list of eligible pairs. Both are public and reproducible from the package |
| **GitHub itself** (issue time, account) | The issue creation time is taken from GitHub | GitHub is trusted for the time the block age is measured against. A GitHub account is needed to file a request |

## Limits

- **Lost keys.** Without the keys of address 1 and of address 2 nothing can be signed. The form is for stolen keys,
  not lost ones.
- **Address 1 is a contract** (30 payees of the register: multisig wallets, smart accounts and others). A contract
  cannot make an EIP-191 signature; EIP-1271 is not supported.
- **Keys held by an exchange or a custodian** cannot sign.
- **Address 2 that is a contract**, and transfers made through a router or a batch of a smart account, do not count.
- **Payees with no address 2 that meets the rule**: 890 of 1,029. Their payout goes to the address in the register.
- **No cancel message.** A second, different request does not replace the first: it makes the payout "not issued".
- **Blocking.** Someone who holds the key of address 1 and controls another eligible address 2 can block the
  owner's redirect: with two different requests the payout is not issued. He gains nothing by it.
- **No dispute with one address.** An owner who has only one eligible address 2 and whose two signatures were both
  obtained by deceit has no second, different request to file.
- **A theft before the boundary.** A thief who held the key of address 1 before block 26,476,573 and sent WGNK
  from it to his own address then has a valid pair. The owner can only answer with a request of their own, which
  makes the payout "not issued".
- **No chains.** What is calculated for address 1 goes to address 2 even if address 2 has a request of its own.
- **Ethereum only.** The form redirects payouts on Ethereum. Native GNK paid on the Gonka network is not
  redirected (the register of this version has no such payout).
- **The contact is not signed** — whoever files the issue writes it. It is a way to reach someone and never proof
  of anything. Limit: 300 characters and 446 bytes, so about 220 Cyrillic letters.

## The contact key

The optional contact is encrypted in the browser with the RSA-4096 public key of `docs/config.json`
(RSA-OAEP, SHA-256). The private key is not in the repository: the compiler of the package keeps it outside it, on
their own machine, in the file `redirect_contact_private_key.pem`. `redirect_form/tools/decrypt_contact.py
<key file>` reads the contacts. If that key is lost, the only consequence is that the optional contacts cannot be
read; requests, signatures and outcomes do not depend on it. If it leaks, the contacts become readable to whoever
has it — nothing else.

## How to sign — what was tried

| Way | How it was checked | Notes |
|---|---|---|
| Browser wallet through `personal_sign` | With a simulated wallet in Chromium: the page's request, the order of parameters, the signatures it accepts, switching from the account of address 1 to the account of address 2. MetaMask: by its documentation, <https://docs.metamask.com/wallet/how-to/sign-data/>. Real wallets were not tried | Hardware wallets sign the same way through the wallet extension |
| MyEtherWallet → Message → Sign Message | Not tried | Output is a JSON with `address`, `msg`, `sig`; the value of `sig` goes into the form |
| Etherscan → Verified Signatures → Sign Message | By third-party documentation only | Connects MetaMask or WalletConnect, so it is the same `personal_sign` |
| Foundry `cast wallet sign "<text>"` | By its documentation, <https://www.getfoundry.sh/reference/cast/wallet/sign> | By default the message is prefixed with the Ethereum Signed Message header and hashed (= `personal_sign`). A message starting with `0x` is decoded as hex — this text starts with a letter. Never use `--no-hash` or `--data` |
| `redirect_form/tools/sign_offline_example.py` (eth-account) | Run with test keys of both addresses; the signatures were accepted by the robot | The key is asked at a hidden prompt, never taken from the command line |

Common mistakes the page recognises and names: a line break or a space added at the end of the text; the hex form
of the text typed as text; a signature pasted without `0x`; v given as 0/1; a signature pasted into the box of the
other address.

## Tests

```bash
python -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r redirect_form/requirements.txt
.venv/bin/pip install pytest cryptography
.venv/bin/python -m pytest -c redirect_form/pytest.ini --rootdir redirect_form redirect_form/tests   # needs node and git
python redirect_form/tests/e2e/run_e2e.py --screens /tmp/screens                                      # needs playwright with Chromium
```

To look at the page on your own computer: `python -m http.server 8000 --bind 127.0.0.1 --directory docs` and open
<http://127.0.0.1:8000/>. Served from this computer, the page shows the banner "LOCAL TEST COPY": it reads the real
lists and the real Ethereum nodes of `docs/config.json`, but requests are not to be filed from it. `run_e2e.py`
runs the same page in test mode: a simulated wallet and node, a small test register and a throw-away contact key.

- `test_crypto.py` — public known answers (Keccak, EIP-55 examples, the address of key 1, a published
  `personal_sign` example) and the two implementations against each other.
- `test_verify_request.py`, `test_hostile_input.py` — every check of the core; hostile strings in every field.
- `test_robot.py`, `test_public_file.py` — issue order, replies, notices, the three files, git (a local bare
  repository), and that tampering with the public files or their git history shows.
- `test_js_crosscheck.py` — the page's `lib.js` under Node against the Python: signatures in both directions, and
  the same verdict and code for more than 400 request texts.
- `test_site_files.py`, `test_contact.py` — the shipped files agree with each other (config and the page's policy,
  vendored hashes, texts in both languages, the workflow never puts issue text into a script and runs only for
  this repository); the contact encryption.
- `tests/e2e/run_e2e.py` — the page in Chromium with a simulated wallet and node; English and Russian, desktop and
  phone width; the request the page produces is fed to the robot's core.

Not covered by tests, because it needs the live repository: the workflow run itself and the calls to GitHub
(replies, labels, closing, the notice in an earlier issue). Their logic is tested with a simulated GitHub.

## Switching the form on

The form is not active until these steps are done in the repository settings. They are done once, on the day the
form is opened.

1. **Pages.** Settings → Pages → Build and deployment → Source: *Deploy from a branch*; Branch: the default branch,
   folder `/docs`; Save. The page appears at <https://konyakoff.github.io/gonka-wgnk-bridge-compensation/>.
   The file `docs/.nojekyll` makes GitHub serve the files as they are. No secrets and no extra workflow are needed.
2. **Actions.** Settings → Actions → General: allow actions created by GitHub (the workflow uses only
   `actions/checkout` and `actions/setup-python`, pinned by commit); Workflow permissions: *Read and write
   permissions*. Issues must be enabled (Settings → General → Features).
3. **Labels** (Issues → Labels): `redirect-request`, `redirect-accepted`, `redirect-rejected`,
   `redirect-duplicate`, `redirect-retry`, `redirect-not-issued`.
4. **Rules for the default branch.** Settings → Rules → Rulesets → New branch ruleset; target: the default branch;
   enforcement: Active; rules *Restrict deletions* and *Block force pushes*; no bypass list. Do not add *Require a
   pull request before merging* or *Restrict updates*: the robot pushes its commits straight to the default branch
   with the workflow's own token, and such a rule would stop it (it then fails safe: nothing is recorded and the
   issues stay open). GitHub cannot limit by folder who writes to a public repository (rules that restrict file
   paths exist only for private and internal repositories), so "only the robot appends to `redirects/`" is checked
   after the fact: `python redirect_form/tools/verify_requests.py --history` fails if any commit removed or changed
   a row, or if anyone other than `github-actions[bot]` added rows or changed `status.csv`. The author name of a
   commit is written by whoever makes it, so this check catches mistakes, not an account with write access that
   lies; against that, every row names its issue, where the robot's reply and the run of the workflow are public.
   Keep the number of accounts with write access small.
5. **Rules for release tags.** A second ruleset, target: tags `v*`; rules *Restrict deletions*, *Restrict updates*
   and *Block force pushes*. Every release of the package is made from the default branch and therefore contains
   the folder `redirects/` as it is at that moment; do not leave it out of a release. Each release is an
   independent copy: a row that is in an earlier release and missing later shows a rewritten history.
6. **Request issues are never deleted**, transferred or edited by the maintainers. Spam may be closed, labelled
   or locked, not deleted: the issues are the second public record of every request and of the robot's answer.
7. **One end-to-end test with a throw-away request.** Open the page and see that it loads (enter any address of
   the register in step 1). Then: Issues → New issue → "Redirect request" → submit the template without changing
   anything. Expected within a few minutes: the robot comments "Rejected — `not_ascii`" in English and Russian,
   adds the label `redirect-rejected` and closes the issue; `redirects/` does not change. This exercises the
   trigger, the permissions, the dependencies, the reply and the closing. The write path (commit and push of the
   three files) is first exercised by the first valid request: when it comes, check that the commit
   `redirects: accept request 1 (issue #N)` appeared and that
   `python redirect_form/tools/verify_requests.py --online --history` passes.
8. If the nodes in `rpc_endpoints` of `docs/config.json` are ever changed, change `connect-src` in the
   `Content-Security-Policy` line of `docs/index.html` as well; if the register changes, rebuild the two lists
   (`build_eligible_pairs.py` → `fetch_tx_facts.py` → `build_eligible_pairs.py`, then `check_pairs_online.py`).
9. GitHub switches off the scheduled runs (every 20 minutes) of a public repository after 60 days without activity in it.
   Requests left open with `redirect-retry` are then decided by the run of the next new request, or at once by
   Actions → Redirect request → Run workflow; the scheduled runs come back with Enable workflow.

**Before every payout**, whoever sends payouts re-checks the file instead of trusting it:

```bash
git clone https://github.com/Konyakoff/gonka-wgnk-bridge-compensation && cd gonka-wgnk-bridge-compensation   # a full clone, no --depth
python redirect_form/tools/verify_requests.py --online --history
```

Then they compare `redirects/requests.jsonl` with the same file of the latest release (the rows of the release
must be the first rows of the current file, unchanged), open the issue named in each row to see the robot's
"accepted" reply, and only then use `redirects/status.csv`: `redirect` — deliver the payout of `address_1` to
`address_2`; `not_issued` — send nothing for that `address_1`; not listed — the address in the register.

To switch the form off: disable the workflow (Actions → Redirect request → Disable workflow). The page then still
prepares requests, but nothing is decided until the workflow is enabled again; requests filed meanwhile wait.
