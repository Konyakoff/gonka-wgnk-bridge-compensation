**English** | [Русский](README.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2 and Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# WGNK bridge hack (18 Nov 2026): three compensation options — open data for community review

On 18 November 2026 an attacker drained the Gonka ↔ Ethereum bridge reserve and minted 22,000,000 unbacked WGNK, then
returned 593.435 ETH and 12,900,401 GNK; the other 99,599 GNK, which he had sent to other addresses,
were paid into the community pool by recipients of that GNK. This repository is a community member's proposal for how to make people
whole, with everything needed to check it: the method, the raw on-chain data, the calculation code, a per-address register
under three options, a critique of the method itself, and the reviews it has been through.

**Version 0.4 of 17 Dec 2026** — tag [`v0.4-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.4-draft). It does three things.
It answers the third community review, of v0.3, which re-checked the 17 smart contracts that v0.3 left unpaid:
contracts are now paid as holders of record — the token returns to the address where it lay at the snapshot block, and
only where the published code shows that a token sent there would reach nobody does the amount go by the contract's
own books. It takes in two facts that happened after the first data collection: all the GNK came back, and the
network upgrade v0.2.17 made the bridge itself pay the burns made before the hack. And it tightens the rules after an
internal review of an earlier, unpublished build against its own rules: the four rules now cover the bridge reserve and say how the two windows are
counted; the end of window B is a rule with a block number; one rule says whose a trade is; one payout threshold;
no objection window with a term — a calculation error can be reported at any time; and a way to change the delivery
address when the key of a payee address was stolen. 71 addresses change against v0.3. What changed and why — section
[“What changed since v0.3”](#what-changed-since-v03) below and [`CHANGELOG.md`](CHANGELOG.md). **The previous versions
stay available unchanged:** 0.3 — [files at `v0.3-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.3-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.3-draft);
0.2 — [files at `v0.2-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.2-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.2-draft);
0.1 — [files at `v0.1-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.1-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.1-draft). All versions with
their fingerprints — section [“Versions”](#versions).

**All the rules in one place:** [`RULES.md`](RULES.md) — 23 rules in five sections, each with how it is applied, why,
and where it is written out in full. Every change of the package is checked against this list.

**Nothing here is decided.** The purpose is to let anyone — with or without an AI assistant — verify the logic, the
addresses and the amounts, and to reach a shared position in the discussion: https://github.com/gonka-ai/gonka/discussions/2306

## The proposal in one minute

1. **What was yours before the hack is yours.** Everything the bridge and the contracts that keep their own books had
   recorded for an address before the attacker's first action on that asset is returned, in the same form and once:
   WGNK — as WGNK v2 of the relaunched bridge, sent to the same Ethereum address; the wrapped USDT and USDC on Gonka —
   by restoring the bridge reserve; GNK locked by a bridge request that was never minted — as native GNK.
2. **Lost money is returned in the same currency** — USDT for USDT, USDC for USDC, ETH for ETH. Trades are counted in
   two windows, before the official warning and after it; inside a window purchases and sales are netted.
3. **Payouts let nobody profit.** A gain of either window is always deducted; WGNK bought after the hack gives no
   rights; the attacker's addresses of the published list get nothing.
4. **One dividing line:** the project's official warning “Do not trade WGNK”, 19 Nov 2026 00:24:07 UTC (between blocks
   26,445,519 and 26,445,520). Losses on trades before it are a commitment; for trades after it, up to the first
   publication of the compensation rules, the community chooses one of three options.

| Option | Recipients | WGNK v2 | USDT | USDC | ETH | Protocol top-up | Share of community pool |
|---|---:|---:|---:|---:|---:|---:|---:|
| **1** — before the warning only | 982 | 13,037,037 | 213,385.76 | 21,879.21 | 34.0898 | $152,884 | 0.93% |
| **2** — plus a declining share after (½ → ¼ → ⅛ → 0 within a day) | 1,021 | 13,039,461 | 215,629.08 | 22,377.32 | 34.3132 | $156,013 | 0.95% |
| **3** — plus everything after (until the first publication of the rules) | 1,029 | 13,040,898 | 225,126.85 | 24,304.06 | 35.4626 | $169,425 | 1.03% |

In every option the bridge reserve (884,150.87 USDT and 647.74 USDC) is restored, and 29 senders of GNK → WGNK
bridge requests that were never minted get 1,509.90 GNK back. The 4 owners who had burned WGNK before the attack and
were still waiting for delivery have been paid by the bridge itself — 6,048.59 GNK at the network upgrade v0.2.17
(governance proposal 124, executed on 17 Dec 2026) — so these burns are not in the register.
“Protocol top-up” is what is missing beyond the returned ETH and GNK
and the GNK left in the bridge escrow, at ETH = $1,729.15 on 23 Nov 2026; it includes the network fees of
sending the payouts. Of the reserve, 276,751 USDT back the wrapped USDT of the governance-controlled
community-sale contract; [`PROPOSAL.md`](PROPOSAL.md) shows that as a separate line, for information only. Trades are
counted up to block 26,476,573 (23 Nov 2026 08:15:11 UTC\*) — the first publication of the compensation rules. The payout threshold is 0.01 USD: a row
is paid if its GNK part is worth at least 0.01 USD at the pre-hack price or its money together is more than 0.01 USD;
a row below the threshold is not paid, and nothing is reserved for it.

\* The time of an Ethereum block is set by the protocol (genesis 1606824023 + slot × 12 s) and is read from the block
header; checked against three independent sources (`data/sources/time_anchors.csv`).

**One open question is larger than the choice of option: the ETH price.** The attacker's return still sits in ETH; at
$1,371.35 per ETH (2026-12-16 10:11 UTC) it is worth $257,986 less than on the day of the return, and the top-up
would be $353,005 instead of $152,884 in option 1. Who bears that — the community pool, the holders of
stablecoin claims, or both — is not decided and is not part of the register; see [`CRITIQUE.md`](CRITIQUE.md) section 3.6.

<p>
<img src="presentations/preview/en-02.png" width="32%" alt="One line, three options">
<img src="presentations/preview/en-05.png" width="32%" alt="One address is one person">
<img src="presentations/preview/en-10.png" width="32%" alt="The three options side by side">
</p>

**Slides** — a visual summary for a first read; the source of truth is the data, the method and the code in this repository:
[proposal (EN)](presentations/Gonka_Compensation_3_Options_EN.pdf) ·
[предложение (RU)](presentations/Gonka_Compensation_3_Options_RU.pdf) ·
[critique of the method (EN)](presentations/Gonka_Compensation_Critique_EN.pdf) ·
[критика метода (RU)](presentations/Gonka_Compensation_Critique_RU.pdf) ·
[register as PDF (EN)](presentations/Gonka_Compensation_Register_3_Options_EN.pdf) ·
[реестр PDF (RU)](presentations/Gonka_Compensation_Register_3_Options_RU.pdf)

## Find your address

Open [`registers/register.csv`](registers/register.csv) — GitHub shows it as a searchable table — and type your Ethereum
address into the search box. Addresses are stored in lower case; the last column holds the same address in the mixed-case
form wallets show, so either spelling is found. Each line is one payee address with the payout under options 1, 2 and 3.
Every amount of the line goes to that address — WGNK v2 once the bridge is relaunched, USDT, USDC and ETH; no Gonka
address has to be registered. The same payouts as one list per option:
[`option_1_payouts.csv`](registers/option_1_payouts.csv), [`option_2_payouts.csv`](registers/option_2_payouts.csv),
[`option_3_payouts.csv`](registers/option_3_payouts.csv). If your address is a smart contract (a multisig, a pool, a
vault, a bridge), look in [`model/critique/contract_payees.csv`](model/critique/contract_payees.csv). A contract is paid
like any other holder: the token returns to the address where it lay at the snapshot block. Only where the published
code shows that a token sent there would reach nobody, the amount goes by the contract's own books — to the addresses
the table names. If you held WGNK wrapped by a bridge on another network (Arbitrum, HyperEVM, Solana) at the snapshot
time: a key address is paid at the same address on Ethereum; what cannot be delivered to an Ethereum address is not
issued and stays listed, with the right kept, in
[`registers/contract_amounts_not_issued.csv`](registers/contract_amounts_not_issued.csv). The rule itself is in
[`METHODOLOGY.md`](METHODOLOGY.md) section 5b. If you sent GNK into the bridge and never received WGNK, look in
[`registers/bridge_requests_in_flight.csv`](registers/bridge_requests_in_flight.csv).

Not there, or the amount looks wrong? A calculation error can be reported at any time:
[open an issue](../../issues/new/choose) with your address and the transactions you think were misread or missed. A
report is accepted if it names such a transaction of the calculation set; a payment made by a separate transaction, a
second wallet or an off-chain arrangement does not change a payout. A confirmed error is corrected in a new version of
the register. Nothing here is final: only the network's governance vote decides.

## If the key of your address was stolen

By default nothing has to be registered: every payout goes to the address of the register. One case is provided for —
a payee address whose key is also in someone else's hands. Such a payee may name another delivery address if all of
this holds:

- the payee address itself sent at least 1 WGNK to the new address by a direct transfer not later than block
  26,476,573: a transaction signed by the payee address that calls `transfer` of the WGNK contract (a transfer made
  through a router, a trading bot or a batch of a smart account does not count);
- the request is signed off chain with the keys of both addresses — one line of text, never a transaction;
- the new address is an ordinary key address, not a contract.

Two different requests for one payee address — its payout is not issued and stays listed. An identical repeat changes
nothing. There are no deadlines and no waiting periods. Only payouts on Ethereum are redirected; native GNK paid on
Gonka — the refunds of the 29 senders of bridge requests in flight — are not. Requests are public, each is verified automatically by this one
rule, and anyone can re-check the whole list: `python redirect_form/tools/verify_requests.py --online --history` repeats
the checks of every recorded request on chain and in the git history; whoever sends payouts runs it before using the
list. 139 of the 1,029 payees have at least one eligible second address (195 pairs). Lost keys
are not covered.

How to use it: the form is at https://konyakoff.github.io/gonka-wgnk-bridge-compensation/ (the page is in [`docs/`](docs/)); the public list of requests is in
[`redirects/`](redirects/README.md); the rule, the code that verifies every request and its tests are in
[`redirect_form/`](redirect_form/README.md). The form checks every step
in the browser and tells you whether your pair of addresses is eligible before you sign anything. It never asks for a
private key, a seed phrase, a transaction or an approval; nobody genuine will ask you for them. The rule:
[`PROPOSAL.md`](PROPOSAL.md) section 7, [`METHODOLOGY.md`](METHODOLOGY.md) section 5c; what may go wrong:
[`CRITIQUE.md`](CRITIQUE.md) section 3.9.

## What you are asked to check

| What | Where |
|---|---|
| The logic: the line, the formula, the three options | [`PROPOSAL.md`](PROPOSAL.md), [`METHODOLOGY.md`](METHODOLOGY.md) |
| The addresses and amounts | [`registers/`](registers/) |
| Where the method is weak and whose interests it may miss | [`CRITIQUE.md`](CRITIQUE.md) — read this first if you are looking for what could be wrong |
| That the register follows from the raw data | [`verify/`](verify/) — one command, no network, no API keys |
| Contracts among the payees: is a contract paid at its own address a place where a token would be lost; are the shares by a contract's own books right; is anything listed as not issued in fact deliverable | [`model/critique/contract_payees.csv`](model/critique/contract_payees.csv), [`registers/contract_beneficiaries.csv`](registers/contract_beneficiaries.csv), [`registers/contract_amounts_not_issued.csv`](registers/contract_amounts_not_issued.csv); the rule — [`METHODOLOGY.md`](METHODOLOGY.md) section 5b |
| The change of the delivery address when a key was stolen: are the conditions right, can the form be misused | [`PROPOSAL.md`](PROPOSAL.md) section 7, [`METHODOLOGY.md`](METHODOLOGY.md) section 5c, [`CRITIQUE.md`](CRITIQUE.md) section 3.9, [`redirect_form/`](redirect_form/README.md) |
| What changed since v0.3, address by address | [`registers/changes_vs_v0.3.csv`](registers/changes_vs_v0.3.csv), [`CHANGELOG.md`](CHANGELOG.md) |
| What the reviewers found (three reviews of v0.1, three community reviews, independent re-checks of v0.2, v0.3 and v0.4) | [`reviews/`](reviews/) |

## Verify it yourself

```bash
pip install -r verify/requirements.txt      # pandas, pyarrow, openpyxl
python verify/run.py                        # recomputes the register from data/raw and compares; expected: 0 differences
sha256sum -c SHA256SUMS                     # every file matches its checksum
```

Working with an AI assistant? Point it at [`AGENTS.md`](AGENTS.md): it explains the layout, the units and gives ready-made
review tasks. Table schemas are in [`datapackage.json`](datapackage.json), column meanings in
[`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).

## Repository map

| Path | Content |
|---|---|
| [`PROPOSAL.md`](PROPOSAL.md) | the proposal in words (same content as the slides) |
| [`METHODOLOGY.md`](METHODOLOGY.md) | windows, formula, options, liquidity positions, checks, limitations |
| [`RULES.md`](RULES.md) | the complete list of rules: five sections, each rule with how it is applied, why and where it is written out in full |
| [`CRITIQUE.md`](CRITIQUE.md) | self-audit: weak points, errors corrected in v0.2, v0.3 and v0.4, open questions |
| [`redirect_form/`](redirect_form/README.md) | the form for changing the delivery address when the key of a payee address was stolen: the rule, the code that verifies every request (the robot), the re-check of the public list, tests |
| [`docs/`](docs/) | the page of that form (served by GitHub Pages at https://konyakoff.github.io/gonka-wgnk-bridge-compensation/) and the two lists it reads: payees and eligible pairs |
| [`redirects/`](redirects/README.md) | the public list of accepted requests for a change of the delivery address and the outcome per payee address; written only by the robot |
| [`.github/`](.github/) | the robot's workflow (`workflows/redirect-request.yml`) and the issue templates, among them the request the form fills in |
| [`registers/`](registers/) | `register.csv` (payee → payouts), one payout list per option, `register_detailed.csv`, the same as XLSX, changes against v0.3 with reasons (`changes_vs_v0.3.csv`; the earlier changes against v0.2 and v0.1 are kept as published), contracts among the payees: the decision on each, the shares by a contract's own books and the parts not issued (`contract_payee_notes.csv`, `contract_beneficiaries.csv`, `contract_amounts_not_issued.csv`), bridge requests in flight, bridge reserve holders, attacker addresses, the GNK returned to the community pool (`gnk_returned_to_pool.csv`), parameters and totals |
| [`data/`](data/) | raw on-chain data exactly as the calculation reads it (Ethereum, Gonka), the wrapped WGNK of two bridges on other networks with its holders (`data/raw/bridges/bridged_wgnk.json.gz`), the timeline of publications and the blocks with their times that the rules name (`data/sources/time_anchors.csv`) |
| [`model/`](model/) | computed tables: per-transaction deltas with windows, liquidity positions, owners, payees, summary, checks, critique figures |
| [`verify/`](verify/) | recomputation of the register from `data/raw` |
| [`code/`](code/) | the calculation code (runs with pandas only) and, for reference, the data collector |
| [`tools/`](tools/) | helpers: recompute and compare, dump one transaction, audits of the third-party rule and of money not attributed to anyone, the check of payee addresses and of the shares of contracts, collectors of the evidence on contracts and bridges, rebuild the registers |
| [`reviews/`](reviews/) | three independent reviews of v0.1, our answers to the three community reviews (the third, of v0.3, is in `community_review_2026-12c/`), the independent re-checks of v0.2, v0.3 and v0.4 (`independent_recheck_v0.4/`) |
| [`legal/`](legal/) | case-law dossier on why the official warning is the dividing line |
| [`presentations/`](presentations/) | slides and the register as PDF, in English and Russian |

## Versions

| Version | Published | Tag (browse the files) | Commit | SHA-256 of the release archive | Software Heritage |
|---|---|---|---|---|---|
| **0.4 — current** | 17 Dec 2026 | [`v0.4-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.4-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.4-draft) | in the [release notes](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.4-draft) and in the discussion thread | in the [release notes](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.4-draft) and in the discussion thread | `swh:1:rev:<commit>` |
| 0.3 | 11 Dec 2026 | [`v0.3-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.3-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.3-draft) | `362642dea506557eda3bd8d2ad6e54767196f676` | `9f8237c39ad7106db2d637d29c2c54b8b8802eaecc133a939f7f645545062bc8` | [`swh:1:rev:362642de…`](https://archive.softwareheritage.org/swh:1:rev:362642dea506557eda3bd8d2ad6e54767196f676;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation) |
| 0.2 | 9 Dec 2026 | [`v0.2-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.2-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.2-draft) | `8105e3e036f4b1f79c472ef92f1b53e64539f28f` | `bbf210b3102d91be67f65fd2cf9da664d34d673ff42d27ea179023bff52aa8a2` | [`swh:1:rev:8105e3e0…`](https://archive.softwareheritage.org/swh:1:rev:8105e3e036f4b1f79c472ef92f1b53e64539f28f;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation) |
| 0.1 | 23 Nov 2026 | [`v0.1-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.1-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.1-draft) | `6339c5b446f3b5ca51411b4149759bd294d95b75` | `3176c3ce9533edbdfbffe64e61c229df290d865941b3f0310b244dfd009649cc` | [`swh:1:rev:6339c5b4…`](https://archive.softwareheritage.org/swh:1:rev:6339c5b446f3b5ca51411b4149759bd294d95b75;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation) |

A version is a Git tag and never changes. The files you see on the `main` branch are the current version plus, at most,
later commits that only add links and fingerprints (a commit cannot contain its own hash); such commits change no data,
register, method or code and are listed in [`CHANGELOG.md`](CHANGELOG.md). To cite or to check, use the tag.

## How to check that nothing was changed

This repository belongs to the author, so do not trust it — trust the fingerprints recorded outside it and the locks the
author cannot lift:

- **The discussion thread** quotes the commit hash and the SHA-256 of the release archive of each published version; GitHub
  keeps the edit history of every post there, and the thread is not in the author's repository.
- **GitHub locks the release.** The repository has *immutable releases* turned on: since v0.2 the tag and the attached
  archive of a release cannot be changed or deleted, not even by the owner. A ruleset forbids moving or deleting any
  version tag (`v*`), `v0.1-draft` included, and the history of `main` cannot be rewritten.
- **Software Heritage** keeps an independent snapshot of every version (identifiers in the table above).

```bash
git rev-parse 'v0.4-draft^{commit}'         # must equal the commit hash in the table above and in the discussion
git checkout v0.4-draft && sha256sum -c SHA256SUMS      # must report OK for every file
sha256sum gonka-wgnk-bridge-compensation-v0.4-draft.zip # the release archive: must equal the SHA-256 in the discussion
gh release verify v0.4-draft                # GitHub CLI: confirms the release is immutable and attested by GitHub
```

The commands are written for the current tag, `v0.4-draft`. To check a previous version, put its tag in its place
(`v0.3-draft`, `v0.2-draft`, `v0.1-draft`; releases are immutable since v0.2, so the last command applies from v0.2 on).

Published content is never rewritten. Any correction is a new commit and a new tag, listed in
[`CHANGELOG.md`](CHANGELOG.md) and announced in the discussion with its new fingerprint; GitHub shows the exact difference
between two tags. An independent snapshot of the repository is kept by Software Heritage (identifier in the discussion and
in the changelog).

## What changed since v0.3

Version 0.4 has two layers.

**The third community review.** A community member reviewed v0.3 and re-checked the 17 smart contracts that v0.3 left
unpaid (remark 3.1 in [`CHANGELOG.md`](CHANGELOG.md)). He showed that for most of them the owner of the tokens can be
established. We re-derived his facts from the chain and replaced the rule for contracts: a contract is now paid like
every other holder, at the address where the asset lay at the snapshot block. The same work brought three findings of
our own (D-20, D-21, D-22).

**An internal review against its own rules, and two facts.** Before publication an earlier, unpublished build of v0.4
was reviewed internally against the rules it states (the review itself is not published). Two facts had happened after the first data collection: the
99,599 GNK that the attacker had sent to other addresses were paid into the community pool by recipients of
that GNK, and the network upgrade v0.2.17 made the bridge pay the burns made before the hack. The other points of the review are
about wording: where a rule did not say what the calculation does, or said it in two different ways.

| | Option 1 | Option 2 | Option 3 |
|---|---:|---:|---:|
| Recipients, v0.3 → v0.4 | 929 → 982 | 968 → 1,021 | 976 → 1,029 |
| Protocol top-up, v0.3 → v0.4 | $158,643 → $152,884 | $162,118 → $156,013 | $175,735 → $169,425 |
| — of it network fees of sending the payouts | $10.32 → $10.90 | $10.86 → $11.44 | $11.01 → $11.59 |
| Change in payouts, USD (71 addresses) | −68.74 | −68.84 | −68.71 |
| — C-22, contracts paid at their own address (14 addresses) | +73.82 | +73.82 | +73.82 |
| — C-23, the fee vault: to the account its books name (1 address) | +0.29 | +0.29 | +0.29 |
| — C-24, the two bridges: to the holders of their wrapped tokens (4 addresses) | +34.28 | +34.28 | +34.28 |
| — C-25, the pool split by net positions (2 addresses) | 0 | 0 | 0 |
| — C-30, the money of a contract's row goes to the contract that received the WGNK (4 addresses) | 0 | 0 | 0 |
| — C-27, a service contract with a balance at the snapshot is a holder of record (1 address) | +100.90 | +100.90 | +100.90 |
| — C-29, the burns made before the hack were paid by the bridge itself (3 addresses) | −279.45 | −279.45 | −279.45 |
| — C-31, window B ends at the first publication of the rules (4 addresses) | 0 | −0.10 | +0.03 |
| — C-32, one payout threshold of 0.01 USD (39 addresses) | +1.49 | +1.49 | +1.49 |

The GNK part changes by −481.58 GNK in option 1 (paid as WGNK v2). C-28, the full return of the GNK, changes no
amount of the register: it lowers the top-up, because no GNK is missing any more. C-33 adds rows for
information and changes no amount either. 1 address has two reasons at once and is counted in both
rows.

- **The third review (remark 3.1).** In v0.3, 17 contracts (956.24 WGNK v2 and 40.00 USDT) were not paid unless someone
  showed that the amount was theirs. The reviewer's figures about the two bridges, the fee vault and the two task
  contracts were confirmed on chain. Most of the pay-to addresses he proposed were not taken: they rest on multi-step
  chains, and a redirection along a chain could hand a payout to a third party.
- **The rule for contracts now.** The debt is owed to the address where the asset lay at the snapshot block — the holder of record —
  and is paid by one transfer to that same address: a key address, a wallet or any other contract (28 contracts,
  1,521.93 WGNK v2). The only exception: where the published code shows that a token sent to the address would reach
  nobody, the amount goes by the contract's own books — a pool by net positions, a market to the makers of its offers,
  a fee vault by its accounts (3 contracts, 3,494.41 WGNK v2), a bridge of another network to the
  holders of its wrapped token at the snapshot time (2 bridges, 437.09 WGNK v2). Nothing is
  redirected by inference — not by `owner()`, not by a “treasury”, not by a chain of calls. The full rule:
  [`METHODOLOGY.md`](METHODOLOGY.md) section 5b; every contract with its decision and where its amount goes:
  [`model/critique/contract_payees.csv`](model/critique/contract_payees.csv); the weak points:
  [`CRITIQUE.md`](CRITIQUE.md) section 3.8.
- **What the corrections for contracts do.** Of the 17 contracts, 14 are now paid at their own address (517.14 WGNK v2,
  C-22). The fee vault's amount goes to the account its books name (C-23). The WGNK of the two bridges goes to the
  6 key addresses that held their wrapped tokens — directly or through a liquidity position — on Arbitrum and
  HyperEVM, at the same addresses on Ethereum (239.79 WGNK v2 credited, 239.78 of it paid, C-24); for 2 of them the total stays
  below the payout threshold (0.000326 WGNK v2 together), so nothing is sent to them. Three findings of our own: the amount of
  a pool was split by the share token alone although the larger holder owed liquidity to the pool — it is now split by
  the net position, and 0.94 WGNK v2 moves between the two holders (D-20, C-25); the money of one contract's purchases
  went to the wallet that owns two contracts — it now goes to the contract that received the WGNK, by the one rule
  “whose trade”, and that wallet leaves the register (D-21, C-30); the settlement contract of an exchange protocol held 706.90 WGNK at the snapshot, but the
  calculation treated the address as infrastructure and its balance was in no row — it is now paid at the contract's
  address like the fees of the other protocols (D-22, C-27).
- **The rules, said in full.** Rule 1 now covers everything the bridge's books recorded before the attacker touched
  it — so the bridge reserve and the bridge requests that were never minted follow from the rule, and the reserve has
  its own snapshot block (26,443,609). Rules 2 and 3 say in words that the two windows are counted separately: a gain
  is always deducted, a loss after the warning counts only in the share of the chosen option. One rule says whose a
  trade is — the address that received or gave the WGNK. Rule 3 names the attacker's addresses of the published list
  instead of “linked addresses”.
- **The end of window B is a rule.** Block 26,476,573, the last block not later than the first publication of the
  compensation rules, instead of the block of the first data collection (26,475,449). Before the rules were
  published, no trade could have been made in reliance on them. Option 3 is “in full, up to the first publication of
  these rules”.
- **One payout threshold, 0.01 USD.** A row is paid if its GNK part is worth at least 0.01 USD at the pre-hack price
  or its money together is more than 0.01 USD. Up to v0.3 the GNK part had a threshold seven times higher in value;
  39 more addresses are paid now (10.42 WGNK v2 in all). Amounts below the threshold are not paid and
  not reserved.
- **The procedure.** No objection window with a term and no “separate review”: every version is published in this
  repository, and a calculation error can be reported at any time. A payout requires neither consent nor a waiver.
- **The old token.** WGNK burned on the bridge after block 26,443,612 gives no right to GNK, whenever the burn is
  made. WGNK v2 is issued only to the addresses and in the amounts of the register; the old token is not exchanged
  for the new one. The old contract cannot be paused: the bridge can be moved to an administrative mode, the old
  token stays transferable and gives no rights.
- **A stolen key.** A new rule lets a payee whose key was stolen name another delivery address, on strict conditions
  (section [“If the key of your address was stolen”](#if-the-key-of-your-address-was-stolen)).
- **What is not issued.** 1,323.13 WGNK v2 in 14 rows (about $189) cannot be delivered to an Ethereum
  address. Of it 193.00 WGNK v2 is wrapped WGNK on Solana, whose holders have no Ethereum address; the rest is
  fees of protocols — the balances of the Uniswap pools above their positions among them, new in the list —, wrapped
  tokens held by contracts on another network and remainders below the payout threshold.
  Each part is a row of [`registers/contract_amounts_not_issued.csv`](registers/contract_amounts_not_issued.csv) with
  the amount and the reason. There is no reserve and nothing to administer. The holder's right does not lapse: the
  payout is assigned by an ordinary governance vote, and the right is proved by a signature with the key of the
  address recorded in the list. Besides, 40.00 USDT and
  fractions of ETH in the row of one bridge are not paid, as in v0.3: they are costs of traders who bought WGNK after the hack and sent it on through the bridge: the USDT left two addresses, each of which has a larger trading gain in its own row; the ETH left the wallet of a trading robot whose gain is in the row of its trading contract.
- **What did not change.** The formula, the three options, the start of the windows and the warning as the dividing
  line, the rule “one address is one person” and the pre-hack price are the same as in v0.3. The form of payout
  changed in two points: the register no longer pays native GNK for WGNK burned before the attack — the bridge paid
  those burns itself (C-29) — and the delivery address may be changed when the key of a payee address was stolen. The
  question of the ETH price stays open ([`CRITIQUE.md`](CRITIQUE.md) section 3.6).

71 addresses changed (213 amounts); every changed amount is listed with its reason in
[`registers/changes_vs_v0.3.csv`](registers/changes_vs_v0.3.csv). What changed in the earlier steps (v0.2 → v0.3 and
v0.1 → v0.2) is in [`CHANGELOG.md`](CHANGELOG.md), [`registers/changes_vs_v0.2.csv`](registers/changes_vs_v0.2.csv)
and [`registers/changes_vs_v0.1.csv`](registers/changes_vs_v0.1.csv).

## Discussion, questions and calculation errors

- **Method, the dividing line, which option** — in the discussion thread: https://github.com/gonka-ai/gonka/discussions/2306
- **“My address is missing / my amount is wrong”** — [open an issue](../../issues/new/choose) here, at any time. There
  is no objection window and no closing date: every version is published in this open repository, and a confirmed
  error is corrected in the next one, with an entry in [`CHANGELOG.md`](CHANGELOG.md).
- **To reach the author:** Telegram `@Konyakoff`. The author takes no decisions: he prepares the calculation and puts
  it up for discussion.
- Any payout from the community pool is decided only by on-chain governance; this repository decides nothing. A payout
  requires neither the recipient's consent nor a waiver of claims.

## Author, status, licence

Prepared by Sergey Konyakov ([@Konyakoff](https://github.com/Konyakoff)), a Gonka community member acting in a personal
capacity — not a member of the Core Team and not speaking for it. The research and the calculation were done with Claude
Code (Fable 5.2 and Opus 5.5); the address ownership was not established and the author has not independently verified every address
and amount. The legal dossier is not legal advice.

Thanks to the members of the Gonka community who checked their addresses in the register and questioned the method,
and to [Sqwero](https://github.com/Sqwero) for remarks on v0.1, v0.2 and v0.3, some of which are taken into v0.3 and
v0.4. Being thanked does not mean endorsing the proposal; the work and every remaining error are the author's.

Code: MIT ([`LICENSE`](LICENSE)). Data and texts: CC BY 4.0 ([`LICENSE-DATA`](LICENSE-DATA)).
