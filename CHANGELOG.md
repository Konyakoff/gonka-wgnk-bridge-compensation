# Changelog

Published content is never rewritten: every change is a new commit and a new tag, listed here with the reason.
Each published version is identified by its commit hash and by the SHA-256 of its release archive; both are quoted in the
discussion thread at the time of publication.

## v0.2-draft — 9 Dec 2026

Corrections after a community review of v0.1, and two changes of rule. The three options, the dividing line, the pre-hack
price and the formula are unchanged. 63 payee addresses change (157 amounts); each changed amount is listed
with its reason in `registers/changes_vs_v0.1.csv`. Recipients: 948 → 946 / 989 → 986 / 997 → 994 (options 1 / 2 / 3);
protocol top-up at the ETH price of the data freeze: 158,074 → 158,825 / 161,563 → 162,300 / 175,340 → 175,918 USD.

| | Payees | Change in payouts, USD (options 1 / 2 / 3) |
|---|---:|---|
| Six rows reported by the community review | 6 | -165.92 / -174.36 / -187.40 |
| The same causes at other addresses | 49 | +28.14 / +51.64 / +96.74 |
| Rule P-1, one address is one person | 8 | +888.68 / +860.05 / +669.46 |
| All | 63 | +750.90 / +737.33 / +578.81 |

**Changes of rule**

- **P-1. One address is one person.** v0.1 merged addresses linked by a plain WGNK transfer after the attack and deducted
  one address's gain from another's payout. The link is a guess, and a wrong guess reduces an innocent person's payout,
  so nothing is merged any more (45 groups of 100 addresses). The only merge left is recorded on chain: a private pool
  and the creator named by its creation event (C-10). The price of the rule is computed in `model/critique.json`
  (`one_address_principle`) and discussed in `CRITIQUE.md` section 3.5.
- **P-2. The form of payout.** v0.1 paid the GNK part as native GNK to the Gonka address of the same key, on a claim where
  that address could not be derived. Now every asset comes back in the form it had: pre-hack WGNK as WGNK v2 to the same
  Ethereum address once the bridge is relaunched (13,037,329 / 13,039,751 / 13,041,186 WGNK v2 to 845 addresses); WGNK burned before the
  attack and not delivered, and GNK locked by requests that were never minted, as native GNK on Gonka (1,195.80 GNK to
  3 addresses and 1,509.70 GNK to 27 senders). No amount and no recipient changes; the per-option lists no longer carry the Gonka address
  columns (they stay in the detailed register, for reference). Every payee address was re-read from
  the chain and re-checked (`tools/check_payee_addresses.py`); weak points of the rule: `CRITIQUE.md` section 3.8.

**Corrections of the calculation** (C-5 and C-7 are not calculation changes and are omitted)

| Id | What was wrong in v0.1 | Rule now |
|---|---|---|
| C-1 | Internal ETH transfers were collected for 1,309 of 3,040 transactions; sales settled in native ETH by Uniswap v4 were invisible | collected for every transaction; `verify/run.py` fails if a record is missing |
| C-2 | The "a third party paid" rule counted a converter on the route (input and output on different addresses) as a second payer; fees kept by a swap service counted as the seller's proceeds | such converters are never parties (`ROUTE_HOPS`); for one seller the largest outside receiver is the proceeds |
| C-3 | Tips to block builders were ignored for six hard-coded addresses only | the block's fee recipient is read from the block and is never a party |
| C-4 | GNK → WGNK requests were matched to mints by address and amount; the mint table lacked the first two mints | matched by the bridge request id; full list of mint events |
| C-6 | Pool-leg valuation used one Uniswap v4 pool out of 25; an ERC-4337 gas refund counted as a payment; a trade settled for the address by a third party in an untracked token was not valued | v4 legs from PoolManager `Swap` events; the EntryPoint is infrastructure; such trades are valued |
| C-8 | A third party's ETH that went entirely to the block builder was recorded as the purchase price | a tip is not a price (`tip_only`) |
| C-9 | A recipient of a fee taken in WGNK was treated as a buyer | a no-money address with under 10% of its side's WGNK is a fee recipient; the payment belongs to the main buyer |
| C-10 | A private pool and its creator were different owners | one owner, on the evidence of the pool-creation event (three pairs) |
| C-11 | Valuation of trades with no visible money of the address: no direction of the pool leg, no rule when no Uniswap WGNK pool took part, a kept service fee counted as proceeds | `pool_leg`, `route_leg`, `counterparty` (METHODOLOGY section 3) |
| C-12 | A gas refund to the sender of a smart-wallet operation was the WGNK sender's proceeds | an address paid only by the EntryPoint is not a party |
| C-13 | The market weight K of option 2 ignored Uniswap v4 pools | 0.220 → 0.218 |
| C-14 | Amounts in base units were one unit too low in 78 cells (binary noise before rounding down) | exact rounding down, checked against rational arithmetic |

**Bridge requests never minted:** 47 → 45 requests (16 listed ones had been minted, 14 unminted ones were missing);
the refund per sender is unchanged (27 senders, 1,509.70 GNK).

**New files:** `registers/option_1_payouts.csv`, `option_2_payouts.csv`, `option_3_payouts.csv`, `changes_vs_v0.1.csv`,
`change_reasons.csv`, `below_payout_threshold.csv`, `payout_form_summary.csv`, `contract_payee_notes.csv`; `model/critique/plain_transfer_links_not_applied.csv`,
`untracked_token_trades.csv`, `contract_payees.csv`; `model/payee_address_check.json`; `data/raw/eth/block_miner.json.gz`,
`wgnk_mint_events.json.gz`, `payee_code.json.gz`,
`data/raw/gonka/bridge_request_ids.json.gz`; `tools/`; `reviews/community_review_2026-12/`,
`reviews/independent_recheck_v0.2/`. `data/raw/eth/post_internal.json.gz` now covers every transaction. The registers
have a new column with the address in mixed case and new columns with the form of payout and the kind of the address. The slide decks were rebuilt for v0.2 (the proposal and the critique of the method, in English and Russian).

**Not changed and still open:** who bears the fall of the ETH price while the returned ETH stays unconverted
(`CRITIQUE.md` section 3.6); contracts among the payees; the choice of the option; the order and timing of the payouts.

**Credit:** the six rows and the bridge-request list were found by a community member who reviewed v0.1 line by line.

Fingerprints of `v0.2-draft`:

- commit `8105e3e036f4b1f79c472ef92f1b53e64539f28f`
- release archive `gonka-wgnk-bridge-compensation-v0.2-draft.zip`, SHA-256 `bbf210b3102d91be67f65fd2cf9da664d34d673ff42d27ea179023bff52aa8a2`; the release is immutable (GitHub locks its tag and archive)
- Software Heritage: `swh:1:rev:8105e3e036f4b1f79c472ef92f1b53e64539f28f` — https://archive.softwareheritage.org/swh:1:rev:8105e3e036f4b1f79c472ef92f1b53e64539f28f;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation
- discussion thread, where the same fingerprints are quoted: https://github.com/gonka-ai/gonka/discussions/2306

### 10 Dec 2026 — fingerprints added (no new tag)

`README.md`, `README.ru.md` and this file now list the fingerprints above. No data, register, method or code file was
changed; `SHA256SUMS` was regenerated because the three text files changed.

## v0.1-draft — 23 Nov 2026

First public draft: three compensation options with the dividing line at the official warning (19 Nov 2026 00:24:07 UTC),
data frozen at 23 Nov 2026 04:30 UTC (Ethereum block 26,475,449).

Fingerprints of `v0.1-draft`:

- commit `6339c5b446f3b5ca51411b4149759bd294d95b75`
- release archive `gonka-wgnk-bridge-compensation-v0.1-draft.zip`, SHA-256 `3176c3ce9533edbdfbffe64e61c229df290d865941b3f0310b244dfd009649cc`
- Software Heritage: `swh:1:rev:6339c5b446f3b5ca51411b4149759bd294d95b75` — https://archive.softwareheritage.org/swh:1:rev:6339c5b446f3b5ca51411b4149759bd294d95b75;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation
- discussion thread, where the same fingerprints are quoted: https://github.com/gonka-ai/gonka/discussions/2306

Later commits on the main branch that do not carry a new tag only add links (the discussion thread, the archive
identifier); they do not change data, registers, method or code.

### 23 Nov 2026 — links added (no new tag)

`README.md`, `README.ru.md` and this file now link to the discussion thread and list the fingerprints above. No data, register,
method or code file was changed; `SHA256SUMS` was regenerated because the three text files changed.
