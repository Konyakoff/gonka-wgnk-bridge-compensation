# Changelog

Published content is never rewritten: every change is a new commit and a new tag, listed here with the reason.
Each published version is identified by its commit hash and by the SHA-256 of its release archive; both are quoted in the
discussion thread at the time of publication.

## v0.4-draft — 17 Dec 2026

Version 0.4 has two layers; it is published once, as one version.

*The first layer* — corrections after the third community review (of v0.3) and our own re-check of the contracts among
the payees. One thing changes there: where the amount of a smart contract goes. v0.3 left 17 contracts unpaid unless
someone showed that the amount was theirs. Now a contract is paid as the holder of record — the token returns to the
address where it lay at the snapshot block — and only where the published code shows that a token sent there would
reach nobody does the amount go by the contract's own books.

*The second layer* — an internal review of an earlier, unpublished build of v0.4 against its own rules (13 – 16 Dec
2026; the review itself is not published) and two facts that happened after the first data collection: the 99,599 GNK that the attacker had sent to
18 other addresses were paid into the community pool by recipients of that GNK, and the network upgrade v0.2.17
(governance proposal 124) was executed — the bridge itself paid the burns made before the hack. The rules
are now written so that everything the calculation does follows from them, and the steps to payout promise nothing
that nobody could deliver.

The formula, the three options, the start of the windows and the warning as the dividing line, the rule “one address
is one person” and the pre-hack price are unchanged. The form of payout changed in two points: the register no longer
pays native GNK for WGNK burned before the attack — the bridge paid those burns itself (C-29) — and the delivery
address may be changed when the key of a payee address was stolen.
71 addresses change against v0.3 (213 amounts); each
changed amount is listed with its reason in `registers/changes_vs_v0.3.csv`. Recipients:
929 → 982 / 968 → 1,021 / 976 → 1,029 (options 1 / 2 / 3); protocol top-up at the ETH price of the first data collection:
158,643 → 152,884 / 162,118 → 156,013 / 175,735 → 169,425 USD; the GNK part changes by −481.58 GNK in option 1 (paid as WGNK v2).

| | Addresses | Change in payouts, USD (options 1 / 2 / 3) |
|---|---:|---|
| C-22, contracts that are not wallets are paid at their own address | 14 | +73.82 / +73.82 / +73.82 |
| C-23, the fee vault: to the account its books name | 1 | +0.29 / +0.29 / +0.29 |
| C-24, the two bridges: to the key-address holders of their wrapped tokens | 4 | +34.28 / +34.28 / +34.28 |
| C-25, the pool split by net positions | 2 | 0 / 0 / 0 |
| C-30, the money of a contract's row goes to the contract that received the WGNK | 4 | 0 / 0 / 0 |
| C-27, a service contract with a balance at the snapshot is a holder of record | 1 | +100.90 / +100.90 / +100.90 |
| C-28, all the GNK came back to the community pool (no amount of the register changes; the top-up falls) | 0 | 0 / 0 / 0 |
| C-29, the burns made before the hack were paid by the bridge at the upgrade v0.2.17 | 3 | −279.45 / −279.45 / −279.45 |
| C-31, window B ends at the first publication of the compensation rules | 4 | 0 / −0.10 / +0.03 |
| C-32, one payout threshold of 0.01 USD | 39 | +1.49 / +1.49 / +1.49 |
| C-33, rows for information (no amount of the register changes) | 0 | 0 / 0 / 0 |
| All (213 amounts) | 71 | −68.74 / −68.84 / −68.71 |

The table compares payouts: the amount of a paid row, and a computed amount below the payout threshold counts as zero
on both sides. 1 address has two reasons at once (C-32 and C-24) and is counted in both rows.
C-26 is not used in this version.

**The remark of the review**

| Remark | What the check found | What is done |
|---|---|---|
| 3.1 The 17 contracts that v0.3 left unpaid (956.24 WGNK v2 and 40.00 USDT): for most of them the owner of the tokens can be established; pay-to addresses are proposed | every contract was examined again from the chain. The reviewer's figures about the two bridges, the fee vault and the two task contracts are confirmed. Most of the proposed pay-to addresses are not taken: they rest on multi-step chains | the rule of v0.3 for contracts (C-21) is replaced by the rule below: C-22, C-23, C-24 |

**Corrections** (numbering continues v0.3)

| Id | What was wrong in v0.3 | Rule now |
|---|---|---|
| C-22 | 14 contracts that are not wallets were left unpaid because the owner of their tokens could not be named from Ethereum data. But the debt is owed to the holder of record, and nothing shows that a token sent there is lost | the token is returned to the address where it lay at the snapshot (14 contracts, 517.14 WGNK v2): two task contracts of an automation system, a fee collector, a helper of a cross-network swap service, a fee jar and nine trading / settlement contracts without published code. Two contracts that v0.3 paid on the strength of an owner key (9.06 WGNK v2) are paid as before, now as holders of record too. In all, the reason `holder_of_record` covers 25 contracts with 1,234.90 WGNK v2; the code of 15 of them is not published |
| C-23 | The fee vault of a swap aggregator (2.01 WGNK v2) was left unpaid although its own books name the accounts | paid by the vault's accounts. One account holds 2.011827327 of the vault's 2.011983079 WGNK — a smart vault of an automation system, itself a contract; it is paid at its address as the holder named by the books. A second account of 0.000155752 is below the payout threshold and is not issued |
| C-24 | The two bridges of other networks (a token bridge and a bridge gate, 437.09 WGNK v2) were left unpaid although the holders of the wrapped tokens are the bridges' own record | the WGNK that a bridge held goes to the holders of its wrapped token at the snapshot time; a holder on another network is paid at the same address on Ethereum only if it is a key address. Token bridge (Wormhole), 431.16 WGNK: its own counter of bridged tokens equals the balance and the wrapped supply — 238.16 on Arbitrum and 193.00 on Solana. On Arbitrum all but dust lay in one Uniswap v4 pool with one liquidity position: the holder the wrapped token names is a pool contract, so the same step is made once more, by the pool's own books; its owner, a key address that is already in the register, receives 238.129269496 WGNK v2. The holders on Solana have no Ethereum address, so that part is not issued. Bridge gate (deBridge), 5.93 WGNK: five key addresses that held its wrapped WGNK on HyperEVM receive 1.655973857 WGNK v2; what the gate itself and four contracts held there, and the fees the gate collected on Ethereum, are not issued. In all 239.79 WGNK v2 is credited to 6 key addresses — 239.78 of it paid to 4 of them — and 197.30 is not issued; for 2 of the 6 addresses the total stays below the payout threshold (0.000326 WGNK v2 together, `registers/below_payout_threshold.csv`), so nothing is sent to them. The 40.00 USDT and fractions of ETH in the row of the token bridge stay unpaid, as in v0.3: they are costs of traders who bought WGNK after the hack and sent it on through the bridge: the USDT left two addresses, each of which has a larger trading gain in its own row; the ETH left the wallet of a trading robot whose gain is in the row of its trading contract |
| C-25 (D-20) | The amount of the pool of another protocol (2,892.40 WGNK v2 and 113.81 / 122.19 / 161.31 USDT) was split by the liquidity-share token alone, although the larger holder had borrowed liquidity from the pool | split by the net position in the pool's own books, share tokens minus debt tokens: 34,537,934,259 / 21,036,079 / 1,000 of 34,558,971,338 units. The larger holder receives 2,890.640099 WGNK v2 (v0.3: 2,891.584908), the multisig wallet 1.760607 (v0.3: 0.815844); the 1,000 units of the pool's factory are below the payout threshold. 0.94 WGNK v2 and a few cents move between the two holders; the total does not change. The units of the two tokens differ by accrued interest (about 0.08%, which is 0.0016 WGNK between the two holders); no adjustment is made |
| C-30 (D-21) | The USDT of the purchases of a trading contract that held no WGNK at the snapshot (41.15 / 254.91 USDT in options 2 / 3) went to the multisig wallet that owns the contract — a redirection by two `owner()` answers. The money of a second such contract (a trading robot, 0.00157 ETH) went to the key address that paid. Both were exceptions to the rule that applies to every other purchase paid by another address | the one rule “whose trade”: a trade belongs to the address that received or gave WGNK in the transaction, and money paid or received for that WGNK by another address in the same transaction counts as the money of that address. The money of both rows goes to the contract that received the WGNK; the wallet and the key address leave the register for these amounts. The row of a bridge of another network stays the one named exception: its money is paid to nobody |
| C-27 (D-22) | The settlement contract of an exchange protocol held 706.90 WGNK at the snapshot — fees and surplus left by 47 of the 66 settlements with WGNK that had passed through it, not drawn before the snapshot — and was in no row: since v0.1 the calculation treated routers and settlement contracts as infrastructure | a service contract that held WGNK at the snapshot is a holder of record for that balance and is paid at its own address, like the fees of the other protocols. The trades that pass through it are attributed to the traders as before. Two other service balances stay out, each for a stated reason: the 259.50 WGNK at the address of the WGNK contract itself (five mints addressed to the bridge by mistake; the chain has already released the GNK — `gonka-ai/gonka`, issue 2192) and the 1,125.42 WGNK of uncollected protocol fees in the Uniswap pools (a pool stores no recipient for them: only the controller of the protocol may collect them, and it held no WGNK at the snapshot). Since the internal review these remainders of the Uniswap pools are rows of `registers/contract_amounts_not_issued.csv` (1,125.83 WGNK in 3 rows), like the same kind of fee on Arbitrum |
| C-28 | The data were collected on 23 Nov 2026 04:56 UTC. The texts said that 99,599 GNK were not returned, and the budget counted them as missing. In fact the attacker had sent them to 18 other Gonka addresses, and 17 of those addresses paid them into the community pool by 18 contributions on 23–25 Nov 2026 — one had passed its GNK on to another recipient, who contributed for both | the return is re-read from the chain: 13,000,000.003716951 GNK came back against the 13,000,000 taken (`registers/gnk_returned_to_pool.csv`). No amount of the register changes. No GNK is missing any more, and the top-up falls. About the recipients the texts state only what the chain records: they received a transfer, and the GNK was paid into the pool |
| C-29 | 8 burns of WGNK made before the hack and not delivered at the time (6,048.59 GNK, 4 owners) were in the register as native GNK, and the steps to payout had no rule against paying them twice | the network upgrade v0.2.17 (governance proposal 124, executed at Gonka height 7,585,000 on 17 Dec 2026) completed these records: the bridge paid them out of its escrow. The formula deducts what the bridge has delivered (term `G`), so 1,194.94 native GNK and 762.87 WGNK v2 leave the register, and 3 recipients with them; the escrow counted as a source is lower by the same 6,048.59 GNK. The bridge paid 4,090.78 GNK more than the formula would have given (`CRITIQUE.md` section 3.4). The same upgrade voided the 72 records of WGNK burned during the incident and 9 invalid records |
| C-31 | Window B, and with it option 3, ended at the block of the first data collection (26,475,449) — a date of collection with no reason of its own | window B ends at block 26,476,573 (23 Nov 2026 08:15:11 UTC) — the last block whose time is not later than the first publication of the compensation rules. The data were read on to that block: one sale of 264.27 WGNK, one transfer without money, no purchase. The seller's refund changes by −0.82 / −3.29 USD in options 2 / 3; the sale went through a Uniswap v3 pool, and the refund of the one liquidity provider whose position it crossed changes by +0.72 / +3.32 USDT, because his loss after the warning grew; all payouts together change by 0.00 / −0.10 / +0.03 USD (options 1 / 2 / 3). Trades after the block count in no option. The ETH price of the estimate stays that of the first data collection: it is a parameter of the estimate, not a boundary |
| C-32 | Two payout thresholds of different value: 0.5 GNK for the GNK part (about 0.07 USD at the pre-hack price) and 0.01 USD for money; amounts worth the same were treated differently | one threshold of 0.01 USD: a row is paid if its GNK part is worth at least 0.01 USD at the pre-hack price or the money of the row together (USDT, USDC, DAI and ETH at the price of the calculation) is more than 0.01 USD; a paid row goes out whole. 39 more addresses are paid in every option, 10.42 WGNK v2 in all; 6 of them are contracts, and each got a decision of its own in `registers/contract_payee_notes.csv` (all are paid at their own address as holders of record). 2 more senders of bridge requests in flight get their GNK back (29 of 33 now). The top-up grows only by the network fees of the new transfers: the GNK itself is covered by what came back. Amounts below the threshold are not paid and not reserved |
| C-33 | Three things the texts say were not in the tables: the snapshot block of the bridge reserve, the part of the reserve owed to the governance-controlled community-sale contract, and the balances of the Uniswap pools above their positions. Two notes of the list of reserve holders named an organisation next to an address | rows for information in `registers/parameters_and_totals.csv`; 3 rows in `registers/contract_amounts_not_issued.csv` (1,125.83 WGNK); the notes of `registers/bridge_reserve_holders_gonka.csv` describe the kind of the account only; `gradient_blocks` of `data/raw/return.json` are the blocks of the ladder of option 2. No amount of the register changes |

Not changed in the result: the wallets — a multisig and two smart wallets (3 contracts, 287.03 WGNK v2) —
are paid at their address as in v0.3; the escrow of the order-book market is paid to the same address as in v0.3,
now on the basis of the contract's own offers (two offers of one maker, 300 WGNK each) instead of the deposit history.

**Our own findings** (D-20, D-21, D-22)

- D-20. The amount of the pool was split by the share token alone although the larger holder owed liquidity to the
  pool. Corrected by C-25.
- D-21. The money of one contract's purchases went to the wallet that owns two contracts — on two `owner()` answers —
  instead of the contract that received the WGNK. Corrected by C-30.
- D-22. The new rule was applied to everything the snapshot holds, and one service contract turned out to hold WGNK
  of its own that was in no row. Corrected by C-27.

**The rule for contracts, in short** (it replaces the rule of v0.3, C-21, completely; full text: `METHODOLOGY.md`
section 5b; weak points: `CRITIQUE.md` section 3.8)

1. The debt is owed to the address where the asset lay at the snapshot block — the holder of record. The calculation
   does not look for an “end owner” inside a contract.
2. It is paid by one transfer to that same address — a key address, a wallet or any other contract. No verification, no
   confirmation.
3. The only exception is a look-through by the contract's own books. Where the published code shows that a token sent
   to the address would reach nobody, the amount goes by the contract's own record of whose tokens it holds: a pool — by
   net positions; an order-book market — to the makers of the offers; a fee vault — by its accounts; a bridge of another
   network — to the holders of its wrapped token at the snapshot time.
4. What cannot be delivered to an Ethereum address is not issued. It stays a row of
   `registers/contract_amounts_not_issued.csv` with the amount and the reason: 1,323.13 WGNK v2 in 14 rows (about
   189 USD), of which 193.00 WGNK v2 is the wrapped WGNK on Solana. There is no reserve and nothing to
   administer. The holder's right does not lapse: if the holder comes forward, the payout is assigned by an ordinary
   governance vote.
5. No redirection by inference — not by `owner()`, not by a “treasury”, not by a chain of calls.

Money in a contract's row follows the general rule “whose trade” (`METHODOLOGY.md` section 3): it belongs to the
contract that received the WGNK and is paid at its address.

Result for the 33 contracts with an amount of their own (5,453.43 WGNK v2): 28 are paid at their own address
(1,521.93 WGNK v2; two of them have only money in their rows); 3 by their own books — the pool, the market, the fee vault (3,494.41 WGNK v2);
2 bridges through the holders of their wrapped tokens (437.09 WGNK v2).
No contract has the decision `not_paid` any more.

**Rules and wording changed without a change of amounts**

- All the rules are collected in one list, [`RULES.md`](RULES.md) (Russian: [`RULES.ru.md`](RULES.ru.md)):
  23 rules in five sections, each with how it is applied, why and a link to the section where it is written out in
  full. It adds no rule of its own; every change of the package is checked against it.
- Rule 1 of `PROPOSAL.md` section 2 and principle 1 of `METHODOLOGY.md`: “everything the bridge and the contracts that
  keep their own books had recorded for an address before the attacker's first action on that asset”. The bridge
  reserve (884,799 USD) and the requests in flight now follow from the rule; the reserve has its own snapshot
  moment, the end of block 26,443,609.
- Rules 2 and 3: the two windows are counted separately — a gain of a window is always deducted, a loss after the
  warning counts only in the share of the chosen option; a change of a liquidity position is a trade of its owner in
  the window where it happened. Two recommendations of the internal review that would have changed amounts
  were withdrawn after a second look; the cases are named in `CRITIQUE.md` section 3.7.
- Rule 3: “the attacker's addresses of the published list get nothing” instead of “the attacker and linked
  addresses” — the calculation never had a test for a “linked address”.
- One rule “whose trade” in `METHODOLOGY.md` section 3 instead of four separate decisions; the row of a bridge of
  another network is its one named exception.
- Every moment is given as a block with its time, and each document says where the time comes from
  (`data/sources/time_anchors.csv`). The steps of the ladder of option 2 end at blocks 26,445,876, 26,449,000 and
  26,452,697; the field `gradient_blocks` of `data/raw/return.json` named the blocks of an alternative ladder and is
  corrected (the calculation compares times and did not depend on it).
- The procedure of `PROPOSAL.md` section 7: no objection window with a term and no “separate review for those who
  could not have seen the warning”. Every version is published in the open repository; a calculation error can be
  reported at any time; a report is accepted if it names a transaction of the calculation set that was misread or
  missed; a payment by a separate transaction, a second wallet or an off-chain arrangement does not change a payout;
  a payout requires neither consent nor a waiver. The author's contact is given, with the note that the author takes
  no decisions.
- New rules about the old token: WGNK burned on the bridge after block 26,443,612 gives no right to GNK, whenever the
  burn is made; WGNK v2 is issued only to the addresses and in the amounts of the register, and the old token is not
  exchanged for the new one in any form; a right to an amount that was not issued is proved by a signature with the
  key of the address recorded in the list. “Stop the old WGNK contract” is replaced: the contract has no pause; the
  bridge is moved to an administrative mode, the old token stays transferable and gives no rights.
- A new rule: change of the delivery address when the key of a payee address was stolen (`PROPOSAL.md` section 7,
  step 4; `METHODOLOGY.md` section 5c; the risks in `CRITIQUE.md` section 3.9). The form: the page in `docs/`
  (https://konyakoff.github.io/gonka-wgnk-bridge-compensation/), the public list of accepted requests in `redirects/`, the rule, the code that verifies every
  request and its tests in `redirect_form/` (`redirect_form/README.md`), the workflow of the robot and the issue template of a
  request in `.github/`.
- The 276,751 USDT of the reserve that belong to the governance-controlled community-sale contract are shown
  as a separate line, for information only; no decision about the order of payouts is made.
- `CRITIQUE.md` names what the internal review found and what stays as it is: the price of the rule “one address is one person”
  for links made before the hack; the line at the warning seen from both sides; the service contract
  that receives its balance and is not put through the calculation of trades; three ways to look through a
  pool; trades on other networks; tokens outside the set of currencies; two branches of the code
  and the lists kept by hand; the concentration of what option 3 adds; the sending of ETH to addresses with an
  EIP-7702 delegation.
- No organisation is named next to an address: two notes of `registers/bridge_reserve_holders_gonka.csv` are
  rewritten.

**New files:** `RULES.md` and `RULES.ru.md` (the complete list of rules); `registers/contract_amounts_not_issued.csv`, `changes_vs_v0.3.csv`, `change_reasons_v0.4.csv`;
`data/raw/bridges/bridged_wgnk.json.gz`; `tools/collect_bridged_wgnk.py`; `reviews/community_review_2026-12c/`,
`reviews/independent_recheck_v0.4/`; from the second layer — `registers/gnk_returned_to_pool.csv` (the 20
contributions that returned the GNK), `data/raw/gonka/bridge_upgrade_v0217.json` (the bridge records the upgrade
completes), `data/sources/time_anchors.csv` (the blocks the rules name, with their times and hashes),
`data/sources/facts_v0.4.json` with its inputs `research_facts_v0.4.json` and `redirect_tx_facts.json` (the facts the
texts quote that the model does not compute, each with its source), `tools/collect_gnk_return.py`,
`collect_bridge_upgrade.py`, `collect_window_b_end.py`, `collect_bridge_reserve_at.py`, `build_facts.py`; and the form
for a change of the delivery address: `docs/` (the page, served by GitHub Pages, and the two lists it reads),
`redirects/` (the public list of accepted requests and the outcome per payee address, written only by the robot),
`redirect_form/` (the rule, the code that verifies every request, the re-check of the public list, tests),
`.github/workflows/redirect-request.yml` (the robot) and `.github/ISSUE_TEMPLATE/redirect-request.md` (the request the
page fills in).
`registers/changes_vs_v0.2.csv` with `change_reasons_v0.3.csv` and
`changes_vs_v0.1.csv` with `change_reasons.csv` are kept exactly as published; the sheets of the XLSX register are
“Changes vs v0.3”, “v0.3 vs v0.2 (history)” and “v0.2 vs v0.1 (history)”.

**Changed files:** `registers/contract_payee_notes.csv` has the same columns and 35 rows — the 33 contracts with an
amount of their own and 2 contracts that only receive another contract's amount (a multisig, a smart vault).
The values of `reason` are new: `wallet`, `holder_of_record`, `ledger_pool_shares`,
`ledger_offers`, `ledger_accounts`, `wrapped_token_holders`; the reasons of v0.3 (`other_network`,
`protocol_service`, `not_confirmed`, `owner_key`, `pool_shares`, `single_depositor`, `contract_owner`) and the decision
`not_paid` are no longer used. `registers/contract_beneficiaries.csv` has a new column `scope`: `all` — the address
carries its share in every currency of the contract's row, `wgnk` — only in the WGNK part (holders of a bridge's
wrapped token); the shares are in base units. `data/raw/eth/contract_evidence.json.gz` was re-read on 16 Dec 2026
(block 26,642,168) and now also holds the debt token of the pool, the offers of the market and the accounts of the fee
vault. `data/raw/eth/payee_code.json.gz` was re-read on 16 Dec 2026 (block 26,642,113): 1,036 addresses.
`model/summary_three_options.json` → `contract_rule` has a new key `by_reason` (`not_paid_by_reason` is gone);
`model/payee_address_check.json` → `address_kind` has new keys `contracts_by_reason` and `wgnk_not_issued`. In the code,
`contract_rule()` of `code/gonka_research/comp_variants.py` knows the `scope` of a beneficiary; `tools/check_payee_addresses.py`,
`collect_contract_evidence.py`, `build_outputs.py`, `payout_changes.py` and `run_model.py` are updated, and every
comparison is now made against the published v0.3. The presentations and the PDF register are rebuilt for v0.4. In
`model/critique/pending_burns_after_attack.csv` rows with equal amounts are now ordered by address (the order used to
depend on the run; one row moved, no value changed); the same is done for the register, the detailed register and
the list of addresses below the payout threshold, so the order of rows with equal values differs from v0.3. In
`code/gonka_research/exploit_model.py` the set `INFRA_HOLDERS` names the service contract of C-27.

Changed by the second layer: the raw data were read on from the block of the first data collection to the end of
window B (`wgnk_transfers.parquet`, `swaps.parquet`, `post_txs`, `post_receipts`, `post_internal`, block times and fee
recipients, the ETH/USD price, the state of pools and positions, `forensics.json.gz`, `v4_swap_events.json.gz`,
`meta.json`); `data/raw/return.json` holds the contributions that returned the GNK and the corrected `gradient_blocks`;
`registers/register_detailed.csv` has a new last column `bridge_delivered_gnk` (term `G` of the formula), and
`model/variants.csv` and `model/payees.csv` the column `g_upgrade`; `registers/parameters_and_totals.csv` has new rows
(the end of window B, the first data collection, the snapshot of the bridge reserve, the community-sale part, the
upgrade, the return of GNK, the payout threshold); `registers/contract_beneficiaries.csv` has no rows for the two contracts without WGNK at the snapshot;
`registers/changes_vs_v0.3.csv` compares payouts; `registers/bridge_reserve_holders_gonka.csv` is written from the raw
file, with neutral notes; `.github/ISSUE_TEMPLATE/address-correction.md` says what a report of a calculation error has
to name. In the code: `exploit_const.py` (the end of window B, the first data collection),
`exploit_model.py` (burns completed by the upgrade, the escrow available), `comp_variants.py` (one
threshold), `critique.py`, `tools/build_outputs.py`, `check_payee_addresses.py`,
`payout_changes.py`. Every column and row is described in `DATA_DICTIONARY.md`.

**Checked:** every contract was examined from the chain with our own code — the code at the snapshot and now, the
published source, the addresses the contract names, the full history of WGNK transfers, call traces of the
transactions that moved WGNK out — except the 6 contracts that the single payout threshold made payable on 16 Dec 2026 (0.10 to 0.45 WGNK v2 each, 1.80 together): they were classified from the names of their published code, their function lists and the owners read on chain, without reading their source line by line, and were not re-checked independently; the facts of the third review were re-derived, not taken on trust. Two independent
reviewers (separate AI agents) took part: one classified the 26 contracts the register had then from the raw data, our two notes on the code and the wording of
the rule, without seeing our decisions, and divided the 17 contracts that v0.3 left unpaid the same way — 14 where nothing shows that a token sent
there is lost, and the fee vault and the two bridges, where the code shows that it reaches nobody; the other received only the final table and
confirmed from open nodes every number that can be read from the network. Their remarks led to the wording of the rule and to the findings D-20 and
D-21. `python verify/run.py` reproduces the register from `data/raw` (0 differences).
`python tools/check_payee_addresses.py` now also checks every share of `registers/contract_beneficiaries.csv` against
the raw data — net positions of the pool, offers of the market, accounts of the fee vault, key-address holders of the
wrapped tokens — and that the parts not issued equal what the shares leave over.

**Independent re-checks of an earlier build of v0.4, not published** (`reviews/independent_recheck_v0.4/round2_register/`). A third reviewer, a separate AI agent with its own code (the code of the model was not imported), rebuilt the register of v0.4 from the published v0.3 and the three decision tables in exact fractions: 20,370 of 20,370 cells match (1,358 addresses × 3 options × 5 currencies: the 1,357 addresses the register had at that time and one that had left it), the paid flags in 4,071 of 4,071 cells, the same 79 changed amounts at 25 addresses, and the 1,319 addresses that the rule does not touch keep every amount. For every contract the paid and the not issued parts add up to the balance of the snapshot (one base unit of the pool is lost to rounding down). All 12 shares were checked against the raw answers of the networks (24 checks of 24), and the state behind them was read again through public nodes of four networks (72 readings on Ethereum at the snapshot block, then Arbitrum, HyperEVM and Solana): no difference. The reviewer found no error in the amounts and questioned three decisions: the step from the bridge's record to the owner of the pool position on Arbitrum, which the text of the rule did not name; the two task contracts, where under the present settings the returned token stays; and the money of the token bridge's row, left unpaid with a reason of one phrase. No amount was changed. The rule now names the second step, the note of the bridge names the addresses the money left and their gains, and all three points are listed among the weak points (`CRITIQUE.md` section 3.8). Smaller remarks were taken into the notes of `registers/contract_payee_notes.csv` (the fee vault, the pool) and into the code (a coefficient shown for one address). After this re-check one more contract entered the register (C-27). A fourth reviewer checked that change alone (`reviews/independent_recheck_v0.4/round3_service_contract/`): the register differs from the re-checked one by one row and nothing else; the balance and its history were read again from the chain (66 settlements, each called by a solver admitted by the protocol); the published code confirms that only such a solver can move a token sent to the contract. Its remarks went into the wording of the note and of the weak points. These re-checks describe the draft of v0.4 as it stood before the corrections C-28, C-29, C-31 and C-32 and before the money of two contracts' rows was moved to the contracts (C-30).

**Independent re-check of the final build** (`reviews/independent_recheck_v0.4/round4_final_build/`). A separate reviewer — an AI agent with its own code, without the code of the model — rebuilt the register of this version from the raw files of the package (16 Dec 2026): 20,340 of 20,355 cells match (3 options × 5 currencies for each of 1,357 addresses), the paid flags in 4,071 of 4,071 cells, the number of recipients and the protocol top-up in every option, and the same 213 amounts changed against v0.3 at 71 addresses; the corrections C-28 … C-32 were each checked against the raw data. It found no error in the amounts. The other 15 cells, at 5 liquidity providers, differ in the last digits (at most 0.00000085 WGNK, and one base unit of USDT): the model computes the content of liquidity positions in floating-point arithmetic, the reviewer in exact integer arithmetic; the same values were already in v0.3. Of its five remarks, two are now described in the texts (positions in floating point — `METHODOLOGY.md` section 3; the coefficient shown for a recipient of a pool's share — `DATA_DICTIONARY.md`), and the effect of the end of window B on the liquidity provider of the pool of the sale is named (`CRITIQUE.md` section 3.7); no amount was changed.

**Not changed and still open:** who bears the fall of the ETH price while the returned ETH stays unconverted, and what
the conversion itself will cost (`CRITIQUE.md` section 3.6); the choice of the option; the order and timing of the
payouts; how WGNK v2 will be issued — the rule assumes a new address, and the public record of the development points
that way (the deployed bridge cannot be upgraded or paused; `gonka-ai/gonka` pull requests 1551 and 2302 speak of a new
contract), but neither the address nor the technical way of issuing it is announced (a question to the team that
relaunches the bridge); the two rules about the old token, which work only once the bridge follows them
(`CRITIQUE.md` section 3.4); the part that is not issued (1,323.13 WGNK v2), which in fact stays
unpaid until someone comes forward, with no deadline and no reserve; a token returned to a contract may stay there
unused (section 3.8); pools with a token outside the set of currencies (section 3.7); the concentration of what
option 3 adds (section 3.3); the risks of the change of the delivery address (section 3.9).

**Credit:** the remark of this section was made by a member of the Gonka community, [Sqwero](https://github.com/Sqwero); thanks also to the community members who checked their addresses and questioned the method.

Fingerprints of `v0.4-draft`:

- commit `feafe3ea3790143c3db15a1cecaf140cd4ec33d2`
- release archive `gonka-wgnk-bridge-compensation-v0.4-draft.zip`, SHA-256 `9450358acb3173d2781a9a3cfe7a4e3b511357cbffc96e37f7d4c8171146ca81`; the release is immutable (GitHub locks its tag and archive)
- Software Heritage: `swh:1:rev:feafe3ea3790143c3db15a1cecaf140cd4ec33d2` — https://archive.softwareheritage.org/swh:1:rev:feafe3ea3790143c3db15a1cecaf140cd4ec33d2;origin=https://github.com/Konyakoff/gonka-wgnk-bridge-compensation
- discussion thread, where the same fingerprints are quoted: https://github.com/gonka-ai/gonka/discussions/2306

### 18 Dec 2026 — fingerprints added (no new tag)

`README.md`, `README.ru.md` and this file now list the fingerprints above. No data, register, method or code file was
changed; `SHA256SUMS` was regenerated because the three text files changed.

### 21 Dec 2026 — the robot of the address-change form reads Ethereum from a pool of nodes (no new tag)

The first real request to change a delivery address (issue #3, filed 19 Dec 2026) was correct but stayed undecided for
more than 30 hours. The robot asked two public Ethereum nodes and needed both; from GitHub's servers one of them
answered “not found” for the receipt of the evidence transaction, which the other node returned. The request did not
expire: the corrected robot decides it without any action of the requester.

Changed, on the default branch only: `redirect_form/tools/` (the robot asks a pool of eight public nodes of eight
operators; a fact needs the same answer of at least two nodes and no different answer; a node takes part only if it
returns the known hash of the boundary block; what every node answered is printed in the run log), the tests,
`docs/config.json` (the pool; the page still reads a recent block from the same two nodes, its Content-Security-Policy
is unchanged), `docs/data/messages.json` (the “not decided yet” reply now says that nothing has to be redone), the
workflow (a run every 20 minutes; an optional reserve node from a repository secret), and the texts that describe
this. The rule of the form, the list of eligible pairs, the register, the method and every amount are unchanged; tag
`v0.4-draft` and its archive stay as published. `SHA256SUMS` was regenerated.

The first accepted request also showed that `SHA256SUMS` listed the three files the robot appends to
(`redirects/requests.csv`, `requests.jsonl`, `status.csv`), so `sha256sum -c` on the default branch failed on them as
soon as a request was recorded. These three files are no longer in `SHA256SUMS`; they are checked by
`redirect_form/tools/verify_requests.py --online --history` (every signature, every chain fact, the history of the
files). On tag `v0.4-draft` the three files are empty and `sha256sum -c` passes as before.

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
| C-15 | The transaction set was collected from WGNK transfers and liquidity events. A Uniswap v4 swap that buys WGNK in one pool and sells it in another is settled inside the PoolManager and moves no WGNK, so three of the 375 transactions with a v4 swap in a WGNK pool were missing | every transaction with a `Swap`, `ModifyLiquidity` or `Donate` event of a Uniswap v4 pool with WGNK belongs to the set (3,045 transactions); the reference list of events is `data/raw/eth/v4_swap_events.json.gz`, and `verify/run.py` fails if a transaction is missing. Effect: the market weight K of option 2, 0.2176048 → 0.2175681 |
| C-16 | In a liquidity transaction a party was an address whose WGNK changed or which settled with the pool itself. A user who paid a service that bought WGNK, added the liquidity and handed over the position NFT had no row: his payment was recorded to nobody, and the service's own top-up of a few cents was recorded as the service's loss | the sender of a liquidity transaction whose money only went out, whose WGNK did not change and who received the position NFT in the transaction is a party; the address that first received his money is not (journal column `lp_via_service`). The mirror rule for an exit through a service is in the code; the data has no such case |
| C-17 | The cost of sending the payouts, a part of the protocol top-up, did not know the form of payout adopted in v0.2: transfers of WGNK v2 were not counted, and three ETH → stablecoin swaps were counted although nothing is paid in DAI | counted: a token transfer to each of the 828 recipients of WGNK v2, the Gonka fee of 29 native GNK transfers (0.03 GNK), 2 swaps. Network fees: 1.63 → 10.32 / 2.18 → 10.86 / 2.33 → 11.01 USD. The form of payout is now computed by one function for the register and for the budget |
| C-21 | A payee was any address whose WGNK balance the formula honours, a smart contract included; 26 payees were contracts (4,744.73 WGNK v2); each stood in the register as a payee at its own address with a note on whether a token sent there can be moved, set from a few read-only probes, and who receives the amount was left to the community. For a pool of another protocol and for a fee vault the note said “yes” and was wrong: a token sent there is credited to nobody | one rule for every contract, three outcomes, the decision kept with its evidence in `registers/contract_payee_notes.csv`: a wallet is paid at its address (5 contracts, 296.09 WGNK v2); where the chain shows whose tokens or money the amount stands for, those addresses are paid by their shares (4 contracts, 3,492.40 WGNK v2 and 113.81 / 163.34 / 416.22 USDT to 5 addresses, `registers/contract_beneficiaries.csv`); otherwise nothing is paid and the amount is not in the totals (17 contracts, 956.24 WGNK v2 and 40.00 USDT; listed with the reason in `model/critique/contract_payees.csv`). The amounts are computed as before. Recipients before the rule: 946 / 985 / 993 |
| C-20 | The pre-hack price p0 was taken from 118 swaps of two Uniswap v3 pools. In the same 24 hours the Uniswap v4 WGNK/ETH pool had 67 swaps (144,692.44 WGNK for 20,616.77 USD, 36% of the volume), and they were not in it | p0 is computed by the model from the raw swaps of every WGNK pool whose other currency has a price (185 swaps, 56,741.16 USD / 397,521.78 WGNK); ETH at the Chainlink price in the block of the swap. 0.1428805236181846 → 0.1427372322301924 (−0.10%) |

Not calculation changes: **C-18** — the case of remark 2.1 is named in `CRITIQUE.md` section 3.5, and the self-audit
has a new table of such pairs, `model/critique/proceeds_returned.csv` (2 pairs, one of them with a payout);
**C-19** — every comparison is now made against the published v0.2.

**Found by our own re-check and by the independent reviewer** (D-13 … D-18)

- D-13. The service of remark 2.3 stood in the register itself (one cent in option 2, two cents in option 3). Corrected by C-16; it leaves the register.
- D-14. Nothing checked that every money movement of a transaction is attributed to somebody. New self-audit table
  `model/critique/unattributed_money.csv` (3,586 cases: fees of swap services, profit of robots, hops of a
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
