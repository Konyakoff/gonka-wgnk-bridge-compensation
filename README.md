**English** | [Русский](README.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2; final checks with Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# WGNK bridge hack (18 Nov 2026): three compensation options — open data for community review

On 18 November 2026 an attacker drained the Gonka ↔ Ethereum bridge reserve and minted 22,000,000 unbacked WGNK, then
returned 593.435 ETH and 12,900,401 GNK. This repository is a community member's proposal for how to make people
whole, with everything needed to check it: the method, the raw on-chain data, the calculation code, a per-address register
under three options, a critique of the method itself, and the reviews it has been through.

**Current version: 0.3** — tag [`v0.3-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.3-draft), published 11 Dec 2026. It answers the second community
review, of v0.2: three of its first four remarks are corrected, the fifth is answered by one rule for smart contracts among the
payees, and the pre-hack price is now computed over every pool. 45 addresses change — apart from the contracts and
the addresses that receive their amounts, by cents to a few dollars each. What changed and why — section
[“What changed since v0.2”](#what-changed-since-v02) below and [`CHANGELOG.md`](CHANGELOG.md). **The previous versions
stay available unchanged:** 0.2 — [files at `v0.2-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.2-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.2-draft);
0.1 — [files at `v0.1-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.1-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.1-draft). All versions with
their fingerprints — section [“Versions”](#versions).

**Nothing here is decided.** The purpose is to let anyone — with or without an AI assistant — verify the logic, the
addresses and the amounts, and to reach a shared position in the discussion: https://github.com/gonka-ai/gonka/discussions/2306

## The proposal in one minute

1. **What was yours before the hack is yours.** WGNK held at the last block before the unbacked mint is honoured one for one
   in the form it had: as WGNK v2 of the relaunched bridge, sent to the same Ethereum address.
2. **Lost money is returned in the same currency** — USDT for USDT, USDC for USDC, ETH for ETH, net of what was received.
3. **Payouts let nobody profit.** Gains are deducted; WGNK bought after the hack is voided; the attacker gets nothing.
4. **One dividing line:** the project's official warning “Do not trade WGNK”, 19 Nov 2026 00:24:07 UTC. Losses on trades
   before it are a commitment; for trades after it the community chooses one of three options.

| Option | Recipients | WGNK v2 | USDT | USDC | ETH | Protocol top-up | Share of community pool |
|---|---:|---:|---:|---:|---:|---:|---:|
| **1** — before the warning only | 929 | 13,036,324 | 213,385.76 | 21,879.21 | 34.0898 | $158,643 | 0.96% |
| **2** — plus a declining share after (½ → ¼ → ⅛ → 0 within a day) | 968 | 13,038,748 | 215,628.55 | 22,377.95 | 34.3132 | $162,118 | 0.98% |
| **3** — plus everything after (until the data freeze) | 976 | 13,040,184 | 225,124.30 | 24,306.58 | 35.4626 | $175,735 | 1.07% |

In every option the bridge reserve (884,150.87 USDT and 647.74 USDC) is restored, and 27 senders of GNK → WGNK
bridge requests that were never minted get 1,509.70 GNK back; 3 addresses that had burned WGNK before the attack and
were still waiting for delivery get 1,194.94 native GNK on Gonka instead of WGNK v2. “Protocol top-up” is what is missing beyond the attacker's
return and the GNK left in the bridge escrow, at ETH = $1,729.15 on 23 Nov 2026; it includes the network fees of
sending the payouts. Data is frozen at 23 Nov 2026 04:30 UTC
(Ethereum block 26,475,449).

**One open question is larger than the choice of option: the ETH price.** The attacker's return still sits in ETH; at
$1,445.29 per ETH (2026-12-11 07:16 UTC) it is worth $214,108 less than on the day of the return, and the top-up
would be $317,407 instead of $158,643 in option 1. Who bears that — the community pool, the holders of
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
vault), look in [`model/critique/contract_payees.csv`](model/critique/contract_payees.csv): it says whether the contract
is paid, whether its amount goes to the addresses behind it, or why it is not paid. If you sent GNK into the bridge and never received WGNK, look in
[`registers/bridge_requests_in_flight.csv`](registers/bridge_requests_in_flight.csv).

Not there, or the amount looks wrong? [Open an issue](../../issues/new/choose) with your address and the transactions you
think were missed. Nothing is final; an objection window before any payout is part of the proposal.

## What you are asked to check

| What | Where |
|---|---|
| The logic: the line, the formula, the three options | [`PROPOSAL.md`](PROPOSAL.md), [`METHODOLOGY.md`](METHODOLOGY.md) |
| The addresses and amounts | [`registers/`](registers/) |
| Where the method is weak and whose interests it may miss | [`CRITIQUE.md`](CRITIQUE.md) — read this first if you are looking for what could be wrong |
| That the register follows from the raw data | [`verify/`](verify/) — one command, no network, no API keys |
| What changed since v0.2, address by address | [`registers/changes_vs_v0.2.csv`](registers/changes_vs_v0.2.csv), [`CHANGELOG.md`](CHANGELOG.md) |
| What the reviewers found (three reviews of v0.1, two community reviews, independent re-checks of v0.2 and v0.3) | [`reviews/`](reviews/) |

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
| [`CRITIQUE.md`](CRITIQUE.md) | self-audit: weak points, errors corrected in v0.2 and v0.3, open questions |
| [`registers/`](registers/) | `register.csv` (payee → payouts), one payout list per option, `register_detailed.csv`, the same as XLSX, changes against v0.2 with reasons (and the earlier changes against v0.1), bridge requests in flight, bridge reserve holders, attacker addresses, parameters and totals |
| [`data/`](data/) | raw on-chain data exactly as the calculation reads it (Ethereum, Gonka) and the timeline of publications |
| [`model/`](model/) | computed tables: per-transaction deltas with windows, liquidity positions, owners, payees, summary, checks, critique figures |
| [`verify/`](verify/) | recomputation of the register from `data/raw` |
| [`code/`](code/) | the calculation code (runs with pandas only) and, for reference, the data collector |
| [`tools/`](tools/) | helpers: recompute and compare, dump one transaction, audits of the third-party rule and of money not attributed to anyone, rebuild the registers |
| [`reviews/`](reviews/) | three independent reviews of v0.1, our answers to the two community reviews, the independent re-checks of v0.2 and v0.3 |
| [`legal/`](legal/) | case-law dossier on why the official warning is the dividing line |
| [`presentations/`](presentations/) | slides and the register as PDF, in English and Russian |

## Versions

| Version | Published | Tag (browse the files) | Commit | SHA-256 of the release archive | Software Heritage |
|---|---|---|---|---|---|
| **0.3 — current** | 11 Dec 2026 | [`v0.3-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.3-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.3-draft) | in the [release notes](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.3-draft) and in the discussion thread | in the [release notes](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.3-draft) and in the discussion thread | `swh:1:rev:<commit>` |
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
git rev-parse 'v0.3-draft^{commit}'         # must equal the commit hash in the table above and in the discussion
git checkout v0.3-draft && sha256sum -c SHA256SUMS      # must report OK for every file
sha256sum gonka-wgnk-bridge-compensation-v0.3-draft.zip # the release archive: must equal the SHA-256 in the discussion
gh release verify v0.3-draft                # GitHub CLI: confirms the release is immutable and attested by GitHub
```

Published content is never rewritten. Any correction is a new commit and a new tag, listed in
[`CHANGELOG.md`](CHANGELOG.md) and announced in the discussion with its new fingerprint; GitHub shows the exact difference
between two tags. An independent snapshot of the repository is kept by Software Heritage (identifier in the discussion and
in the changelog).

## What changed since v0.2

A community member reviewed v0.2 and made four remarks, and later a fifth. Three of the first four were confirmed with
the reviewer's own figures and are corrected. In the fourth case — an address that bought WGNK for 1 USDC, passed them to
a second address, received the proceeds of their sale back and is still paid 1 USDC — the facts were confirmed as well,
but the payout stays: it follows from the rule “one address is one person”, which has no exceptions; the case is now
named in [`CRITIQUE.md`](CRITIQUE.md) section 3.5. The fifth remark was about smart contracts among the payees: a pool of
another protocol was to be paid at its own address, where a token reaches none of the people it is owed to. It was
confirmed and led to one rule for every contract. During the same re-check an independent reviewer found one more thing,
and we confirmed it: the pre-hack price had been computed without the Uniswap v4 WGNK/ETH pool, which carried
36% of the trading volume of that day.

| | Option 1 | Option 2 | Option 3 |
|---|---:|---:|---:|
| Recipients, v0.2 → v0.3 | 946 → 929 | 986 → 968 | 994 → 976 |
| Protocol top-up, v0.2 → v0.3 | $158,825 → $158,643 | $162,300 → $162,118 | $175,918 → $175,735 |
| — of it network fees of sending the payouts | $1.63 → $10.32 | $2.18 → $10.86 | $2.33 → $11.01 |
| Change in payouts, USD | −184.00 | −184.57 | −185.78 |
| — contracts among the payees (26 addresses: 21 contracts and the 5 addresses paid instead) | −176.89 | −177.80 | −179.20 |
| — pre-hack price over all pools (15 addresses) | −7.11 | −6.76 | −6.56 |
| — Uniswap v4 swaps that moved no WGNK (3 payees) | 0 | −0.000121 | 0 |
| — liquidity added through a service (1 payee) | 0 | −0.0105 | −0.0210 |

The top-up falls mostly because of the contract rule: what is not paid does not have to be funded. Apart from that, the
lower pre-hack price takes off about $13, and the network fees add about $9.

- **Contracts among the payees:** 26 payees were smart contracts (4,744.73 WGNK v2 and some USDT, about
  $834–1,139 in all). One rule now applies to every one of them, with three outcomes. A wallet
  (5 contracts) is paid at its own address. Where the chain shows whose tokens or money these are
  (4 contracts — a pool of another protocol, the escrow of a market, two contracts whose owner paid for their
  trades) the amount goes to those 5 addresses. Where a token would not reach the person it is owed to, and Ethereum data does not confirm who that is or that the
  owner can take the token out (17 contracts, 956.24 WGNK v2 and 40.00 USDT), nothing is paid, and
  the row stays listed with the reason so that whoever can show the amount is theirs can claim it. Amounts are computed
  as before; what changes is where they go — or that they are withheld. The weak points of the rule: [`CRITIQUE.md`](CRITIQUE.md) section 3.8.
- **Pre-hack price:** 0.142881 → 0.142737 USD per WGNK (−0.10%). It is the same volume-weighted price of the
  24 hours before the attack, now over 185 swaps in all pools instead of 118 swaps in two. Only the GNK
  part of sellers whose gain is deducted depends on it; the largest change is 30.21 GNK (4.31 USD).
- **Transactions:** three transactions with Uniswap v4 swaps that moved no WGNK were missing from the data set; it is now collected from
  pool events (3,043 transactions). The market weight of option 2 moves in the sixth decimal.
- **A service between a user and a pool:** a user who added liquidity through a service had no row for that payment,
  and the service itself stood in the register with one cent in option 2 and two cents in option 3. The payment is now
  recorded to the user (his payout stays zero), and the service leaves the register.
- **The budget:** the fees of sending WGNK v2 and native GNK to their recipients were not in the top-up. They are now
  (828 transfers of WGNK v2, 30 of native GNK). The cost of converting the returned ETH into
  stablecoins is still not in it — an open question.

45 addresses changed (139 amounts); every changed amount is listed with its reason in
[`registers/changes_vs_v0.2.csv`](registers/changes_vs_v0.2.csv). The three options, the dividing line, the formula and
the rule “one address is one person” are the same as in v0.2. What changed between v0.1 and v0.2 is in
[`CHANGELOG.md`](CHANGELOG.md) and [`registers/changes_vs_v0.1.csv`](registers/changes_vs_v0.1.csv).

## Discussion and objections

- **Method, the dividing line, which option** — in the discussion thread: https://github.com/gonka-ai/gonka/discussions/2306
- **“My address is missing / my amount is wrong”** — [open an issue](../../issues/new/choose) here.
- Any payout from the community pool is decided only by on-chain governance; this repository decides nothing.

## Author, status, licence

Prepared by Sergey Konyakov ([@Konyakoff](https://github.com/Konyakoff)), a Gonka community member acting in a personal
capacity — not a member of the Core Team and not speaking for it. The research and the calculation were done with Claude
Code (Fable 5.2; final checks with Opus 5.5); the address ownership was not established and the author has not independently verified every address
and amount. The legal dossier is not legal advice.

Thanks to the members of the Gonka community who checked their addresses in the register and questioned the method,
and to [Sqwero](https://github.com/Sqwero) for remarks on v0.1 and v0.2, some of which are taken into v0.3. Being
thanked does not mean endorsing the proposal; the work and every remaining error are the author's.

Code: MIT ([`LICENSE`](LICENSE)). Data and texts: CC BY 4.0 ([`LICENSE-DATA`](LICENSE-DATA)).
