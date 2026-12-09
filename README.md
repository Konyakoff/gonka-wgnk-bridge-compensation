**English** | [Русский](README.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# WGNK bridge hack (18 Nov 2026): three compensation options — open data for community review

On 18 November 2026 an attacker drained the Gonka ↔ Ethereum bridge reserve and minted 22,000,000 unbacked WGNK, then
returned 593.435 ETH and 12,900,401 GNK. This repository is a community member's proposal for how to make people
whole, with everything needed to check it: the method, the raw on-chain data, the calculation code, a per-address register
under three options, a critique of the method itself, and three independent reviews.

**Current version: 0.2** — tag [`v0.2-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.2-draft), published 9 Dec 2026. It corrects the calculation
errors found by a community review of v0.1 and by our own re-check, and it no longer merges addresses: one address is one
person. What changed and why — section [“What changed since v0.1”](#what-changed-since-v01) below and
[`CHANGELOG.md`](CHANGELOG.md). **The previous version, 0.1, stays available unchanged:**
[files at `v0.1-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.1-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.1-draft). All versions with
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
| **1** — before the warning only | 946 | 13,037,329 | 213,425.76 | 21,879.21 | 34.0900 | $158,825 | 0.96% |
| **2** — plus a declining share after (½ → ¼ → ⅛ → 0 within a day) | 986 | 13,039,751 | 215,668.56 | 22,377.95 | 34.3139 | $162,300 | 0.98% |
| **3** — plus everything after (until the data freeze) | 994 | 13,041,186 | 225,164.32 | 24,306.58 | 35.4641 | $175,918 | 1.07% |

In every option the bridge reserve (884,150.87 USDT and 647.74 USDC) is restored, and 27 senders of GNK → WGNK
bridge requests that were never minted get 1,509.70 GNK back; 3 addresses that had burned WGNK before the attack and
were still waiting for delivery get 1,195.80 native GNK on Gonka instead of WGNK v2. “Protocol top-up” is what is missing beyond the attacker's
return and the GNK left in the bridge escrow, at ETH = $1,729.15 on 23 Nov 2026. Data is frozen at 23 Nov 2026 04:30 UTC
(Ethereum block 26,475,449).

**One open question is larger than the choice of option: the ETH price.** The attacker's return still sits in ETH; at
$1,419.54 per ETH (2026-12-09 06:21 UTC) it is worth $229,389 less than on the day of the return, and the top-up
would be $332,000 instead of $158,825 in option 1. Who bears that — the community pool, the holders of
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
[`option_3_payouts.csv`](registers/option_3_payouts.csv). If you sent GNK into the bridge and never received WGNK, look in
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
| What changed since v0.1, address by address | [`registers/changes_vs_v0.1.csv`](registers/changes_vs_v0.1.csv), [`CHANGELOG.md`](CHANGELOG.md) |
| What the reviewers found (three reviews of v0.1, the community review, the re-check of v0.2) | [`reviews/`](reviews/) |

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
| [`CRITIQUE.md`](CRITIQUE.md) | self-audit: weak points, errors corrected in v0.2, open questions |
| [`registers/`](registers/) | `register.csv` (payee → payouts), one payout list per option, `register_detailed.csv`, the same as XLSX, changes against v0.1 with reasons, bridge requests in flight, bridge reserve holders, attacker addresses, parameters and totals |
| [`data/`](data/) | raw on-chain data exactly as the calculation reads it (Ethereum, Gonka) and the timeline of publications |
| [`model/`](model/) | computed tables: per-transaction deltas with windows, liquidity positions, owners, payees, summary, checks, critique figures |
| [`verify/`](verify/) | recomputation of the register from `data/raw` |
| [`code/`](code/) | the calculation code (runs with pandas only) and, for reference, the data collector |
| [`tools/`](tools/) | helpers: recompute and compare, dump one transaction, audit of the third-party rule, rebuild the registers |
| [`reviews/`](reviews/) | three independent reviews of v0.1, our answers to the community review, the independent re-check of v0.2 |
| [`legal/`](legal/) | case-law dossier on why the official warning is the dividing line |
| [`presentations/`](presentations/) | slides and the register as PDF, in English and Russian |

## Versions

| Version | Published | Tag (browse the files) | Commit | SHA-256 of the release archive | Software Heritage |
|---|---|---|---|---|---|
| **0.2 — current** | 9 Dec 2026 | [`v0.2-draft`](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/tree/v0.2-draft) · [release](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.2-draft) | in the [release notes](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.2-draft) and in the discussion thread | in the [release notes](https://github.com/Konyakoff/gonka-wgnk-bridge-compensation/releases/tag/v0.2-draft) and in the discussion thread | `swh:1:rev:<commit>` |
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
git rev-parse 'v0.2-draft^{commit}'         # must equal the commit hash in the table above and in the discussion
git checkout v0.2-draft && sha256sum -c SHA256SUMS      # must report OK for every file
sha256sum gonka-wgnk-bridge-compensation-v0.2-draft.zip # the release archive: must equal the SHA-256 in the discussion
gh release verify v0.2-draft                # GitHub CLI: confirms the release is immutable and attested by GitHub
```

Published content is never rewritten. Any correction is a new commit and a new tag, listed in
[`CHANGELOG.md`](CHANGELOG.md) and announced in the discussion with its new fingerprint; GitHub shows the exact difference
between two tags. An independent snapshot of the repository is kept by Software Heritage (identifier in the discussion and
in the changelog).

## What changed since v0.1

A community member reviewed v0.1 line by line and reported six wrong rows of the register and a wrong list of bridge
requests. All of it was confirmed. We corrected the causes, not the rows, so the same causes were corrected for every
address; an independent reviewer then re-computed the whole register from the raw data twice. Separately, the rule that
merged addresses linked by a plain WGNK transfer was dropped: a link is a guess, and a wrong guess reduces an innocent
person's payout by someone else's gain. And the form of the payout was fixed: pre-hack WGNK comes back as WGNK v2 to the
same Ethereum address, not as native GNK to a Gonka address that had to be derived or claimed (amounts do not change).

| | Option 1 | Option 2 | Option 3 |
|---|---:|---:|---:|
| Recipients, v0.1 → v0.2 | 948 → 946 | 989 → 986 | 997 → 994 |
| Protocol top-up, v0.1 → v0.2 | $158,074 → $158,825 | $161,563 → $162,300 | $175,340 → $175,918 |
| Change in payouts, USD | +750.90 | +737.33 | +578.81 |
| — the six rows of the community review | -165.92 | -174.36 | -187.40 |
| — the same causes at other addresses (49 payees) | +28.14 | +51.64 | +96.74 |
| — one address = one person (8 payees) | +888.68 | +860.05 | +669.46 |

63 payee addresses changed (157 amounts); every changed amount is listed with its reason in
[`registers/changes_vs_v0.1.csv`](registers/changes_vs_v0.1.csv). No payout in DAI remains: every DAI amount of v0.1 was a
double-counted intermediate conversion. The list of bridge requests never minted was rebuilt by request id
(45 requests; the refund per sender is unchanged). The three options, the dividing line, the pre-hack price and
the formula are the same as in v0.1.

## Discussion and objections

- **Method, the dividing line, which option** — in the discussion thread: https://github.com/gonka-ai/gonka/discussions/2306
- **“My address is missing / my amount is wrong”** — [open an issue](../../issues/new/choose) here.
- Any payout from the community pool is decided only by on-chain governance; this repository decides nothing.

## Author, status, licence

Prepared by Sergey Konyakov ([@Konyakoff](https://github.com/Konyakoff)), a Gonka community member acting in a personal
capacity — not a member of the Core Team and not speaking for it. The research and the calculation were done with Claude
Code (Fable 5.2); the address ownership was not established and the author has not independently verified every address
and amount. The legal dossier is not legal advice. Version 0.2 owes its corrections to a community member's review of
v0.1.

Code: MIT ([`LICENSE`](LICENSE)). Data and texts: CC BY 4.0 ([`LICENSE-DATA`](LICENSE-DATA)).
