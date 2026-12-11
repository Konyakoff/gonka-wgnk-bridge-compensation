# Changelog

Published content is never rewritten: every change is a new commit and a new tag, listed here with the reason.
Each published version is identified by its commit hash and by the SHA-256 of its release archive; both are quoted in the
discussion thread at the time of publication.

## v0.3-draft — 11 Dec 2026

Corrections after the second community review (of v0.2) and our own re-check. The three options, the dividing line, the
formula, the rule “one address is one person” and the form of payout are unchanged. 45 addresses change
(139 amounts); each changed amount is listed with its reason in `registers/changes_vs_v0.2.csv` (a difference below
0.000000001 is not listed: one more cell differs in the twelfth decimal, and its amount in base units is the same). Recipients:
946 → 929 / 986 → 968 / 994 → 976 (options 1 / 2 / 3); protocol top-up at the ETH price of the data freeze:
158,825 → 158,643 / 162,300 → 162,118 / 175,918 → 175,735 USD; pre-hack price p0: 0.142881 → 0.142737 USD per WGNK.

| | Addresses | Change in payouts, USD (options 1 / 2 / 3) |
|---|---:|---|
| C-21, contracts among the payees (21 contracts and the 5 addresses paid instead) | 26 | −176.89 / −177.80 / −179.20 |
| C-20, the pre-hack price over all pools | 15 | −7.11 / −6.76 / −6.56 |
| C-15, Uniswap v4 swaps that moved no WGNK | 3 | 0 / −0.000121 / 0 |
| C-16, liquidity added through a service | 1 | 0 / −0.0105 / −0.0210 |
| All | 45 | −184.00 / −184.57 / −185.78 |

**The remarks of the review** (four, and a fifth sent later)

| Remark | Result | Correction |
|---|---|---|
| 2.1 An address is paid 1 USDC although the proceeds of its WGNK came back to it from a second address | facts confirmed, payout not changed: the rule “one address is one person” has no exceptions | C-18 (texts and self-audit) |
| 2.2 Uniswap v4 swaps missing from the calculation | confirmed, the reviewer's figures match | C-15 |
| 2.3 A user's payments for liquidity added through a service are not counted | confirmed, the reviewer's figures match; his payout stays zero | C-16 |
| 2.4 The cost of sending the payouts is not fully counted | confirmed for the network fees, the reviewer's figures match; the cost of converting ETH is left open | C-17 |
| 2.5 Contracts among the payees: a pool of another protocol and six more contracts are paid at an address where the token may not reach the people it is owed to | confirmed for the pool and for a fee vault; the other five have no published code | C-21 |

**Corrections** (numbering continues v0.2)

| Id | What was wrong in v0.2 | Rule now |
|---|---|---|
| C-15 | The transaction set was collected from WGNK transfers and liquidity events. A Uniswap v4 swap that buys WGNK in one pool and sells it in another is settled inside the PoolManager and moves no WGNK, so three of the 375 transactions with a v4 swap in a WGNK pool were missing | every transaction with a `Swap`, `ModifyLiquidity` or `Donate` event of a Uniswap v4 pool with WGNK belongs to the set (3,043 transactions); the reference list of events is `data/raw/eth/v4_swap_events.json.gz`, and `verify/run.py` fails if a transaction is missing. Effect: the market weight K of option 2, 0.2176048 → 0.2176024 |
| C-16 | In a liquidity transaction a party was an address whose WGNK changed or which settled with the pool itself. A user who paid a service that bought WGNK, added the liquidity and handed over the position NFT had no row: his payment was recorded to nobody, and the service's own top-up of a few cents was recorded as the service's loss | the sender of a liquidity transaction whose money only went out, whose WGNK did not change and who received the position NFT in the transaction is a party; the address that first received his money is not (journal column `lp_via_service`). The mirror rule for an exit through a service is in the code; the data has no such case |
| C-17 | The cost of sending the payouts, a part of the protocol top-up, did not know the form of payout adopted in v0.2: transfers of WGNK v2 were not counted, and three ETH → stablecoin swaps were counted although nothing is paid in DAI | counted: a token transfer to each of the 828 recipients of WGNK v2, the Gonka fee of 30 native GNK transfers (0.03 GNK), 2 swaps. Network fees: 1.63 → 10.32 / 2.18 → 10.86 / 2.33 → 11.01 USD. The form of payout is now computed by one function for the register and for the budget |
| C-21 | A payee was any address whose WGNK balance the formula honours, a smart contract included; 26 payees were contracts (4,744.73 WGNK v2); each stood in the register as a payee at its own address with a note on whether a token sent there can be moved, set from a few read-only probes, and who receives the amount was left to the community. For a pool of another protocol and for a fee vault the note said “yes” and was wrong: a token sent there is credited to nobody | one rule for every contract, three outcomes, the decision kept with its evidence in `registers/contract_payee_notes.csv`: a wallet is paid at its address (5 contracts, 296.09 WGNK v2); where the chain shows whose tokens or money the amount stands for, those addresses are paid by their shares (4 contracts, 3,492.40 WGNK v2 and 113.81 / 163.34 / 416.22 USDT to 5 addresses, `registers/contract_beneficiaries.csv`); otherwise nothing is paid and the amount is not in the totals (17 contracts, 956.24 WGNK v2 and 40.00 USDT; listed with the reason in `model/critique/contract_payees.csv`). The amounts are computed as before. Recipients before the rule: 946 / 985 / 993 |
| C-20 | The pre-hack price p0 was taken from 118 swaps of two Uniswap v3 pools. In the same 24 hours the Uniswap v4 WGNK/ETH pool had 67 swaps (144,692.44 WGNK for 20,616.77 USD, 36% of the volume), and they were not in it | p0 is computed by the model from the raw swaps of every WGNK pool whose other currency has a price (185 swaps, 56,741.16 USD / 397,521.78 WGNK); ETH at the Chainlink price in the block of the swap. 0.1428805236181846 → 0.1427372322301924 (−0.10%) |

Not calculation changes: **C-18** — the case of remark 2.1 is named in `CRITIQUE.md` section 3.5, and the self-audit
has a new table of such pairs, `model/critique/proceeds_returned.csv` (2 pairs, one of them with a payout);
**C-19** — every comparison is now made against the published v0.2.

**Found by our own re-check and by the independent reviewer** (D-13 … D-18)

- D-13. The service of remark 2.3 stood in the register itself (one cent in option 2, two cents in option 3). Corrected by C-16; it leaves the register.
- D-14. Nothing checked that every money movement of a transaction is attributed to somebody. New self-audit table
  `model/critique/unattributed_money.csv` (3,585 cases: fees of swap services, profit of robots, hops of a
  route) and a strict condition in `verify/run.py`: no sender of a liquidity transaction and no recipient of a position
  NFT is left without a row (0 cases).
- D-15. Three ETH → stablecoin swaps in the budget with two currencies to buy. Corrected by C-17.
- D-16. Two more Uniswap v3 pools with WGNK exist (WGNK/WETH 0.3% and WGNK/USDT 0.05%). They had no event in the
  200,000 blocks before the attack or in the two windows and hold dust; nothing changes.
- D-17. The pre-hack price without the Uniswap v4 WGNK/ETH pool. Corrected by C-20.
- D-18. Uniswap collected its protocol fee from the v3 pools in 14 transactions of the two windows (20 events,
  126.95 USDT, no WGNK). They are not in the transaction set and do not affect a payout (positions are valued by their own
  state); the events are listed in `data/raw/eth/v4_swap_events.json.gz` for reference.
- D-19. The rule of C-21 applied to the contracts the remark did not name: the token bridge of another network, task
  contracts of an automation system, fee collectors, a bridge gate, a swap router, helper and exchange contracts of
  protocols, two contracts with an owner key and no proof of control, a market escrow whose only depositor is paid
  instead of it, two contracts whose owner paid for their trades.

**New files:** `registers/changes_vs_v0.2.csv`, `change_reasons_v0.3.csv`, `contract_beneficiaries.csv`;
`model/critique/proceeds_returned.csv`, `unattributed_money.csv`; `data/raw/eth/v4_swap_events.json.gz`,
`v4_swaps_before_attack.json.gz`, `contract_evidence.json.gz`; `tools/collect_v4_swaps.py`, `collect_p0_v4_swaps.py`,
`collect_internal.py`, `audit_unattributed_money.py`, `collect_contract_evidence.py`;
`reviews/community_review_2026-12b/`, `reviews/independent_recheck_v0.3/`. Three transactions were added to
`data/raw/eth/post_txs.json.gz`, `post_receipts.json.gz` and `post_internal.json.gz`. `registers/changes_vs_v0.1.csv`
and `change_reasons.csv` are kept exactly as published with v0.2. `registers/contract_payee_notes.csv` now holds the decision for every contract with its evidence
(the column `tokens_can_be_moved` is gone) and is an input of the calculation; `model/critique/contract_payees.csv` lists
every contract with its amount and where the amount goes; `registers/register_detailed.csv` (and `model/payees.csv`, `model/variants.csv`) has two new
columns, `contract_decision` and `via_contract_wgnk`. The kind of every payee address was re-read from the chain on
11 Dec 2026. The slide decks and the PDF register were rebuilt for v0.3; the last page of the PDF register of v0.2 said
“all 2 mints are matched to requests” where the number is 1,450 — a counting error of the PDF generator only, corrected.

**Not changed and still open:** who bears the fall of the ETH price while the returned ETH stays unconverted, and now
also what the conversion itself will cost — pool fee and slippage are not in the top-up (`CRITIQUE.md` section 3.6);
the contracts that are not paid unless someone shows that the amount is theirs, and a contract whose amount is paid to its owner although several senders started its purchases (section 3.8); pools
with a token that has no price (section 3.7); the choice of the option; the order and timing of the payouts.

**Credit:** the remarks of this section were made by a member of the Gonka community, [Sqwero](https://github.com/Sqwero), who also commented on v0.1; thanks also to the community members who checked their addresses and questioned the method.

Fingerprints of `v0.3-draft`:

- commit `362642dea506557eda3bd8d2ad6e54767196f676`
- release archive `gonka-wgnk-bridge-compensation-v0.3-draft.zip`, SHA-256 `9f8237c39ad7106db2d637d29c2c54b8b8802eaecc133a939f7f645545062bc8`; the release is immutable (GitHub locks its tag and archive)
- Software Heritage: `swh:1:rev:362642dea506557eda3bd8d2ad6e54767196f676` — https://archive.softwareheritage.org/swh:1:rev:362642dea506557eda3bd8d2ad6e54767196f676;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation
- discussion thread, where the same fingerprints are quoted: https://github.com/gonka-ai/gonka/discussions/2306

### 11 Dec 2026 — fingerprints added (no new tag)

`README.md`, `README.ru.md` and this file now list the fingerprints above. No data, register, method or code file was
changed; `SHA256SUMS` was regenerated because the three text files changed.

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
