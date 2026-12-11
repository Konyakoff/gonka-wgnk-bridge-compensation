# AGENTS.md — guide for AI assistants auditing this repository

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2; final checks with Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

You are helping a person verify this **draft** compensation proposal after the WGNK bridge hack of 18 Nov 2026. This is
version 0.3 (tag `v0.3-draft`, the current version): it corrects what a second community review and the re-checks that
followed found in v0.2 — Uniswap v4 swaps missing from the transaction set, liquidity added through a service, the
pre-hack price, the delivery cost in the protocol top-up, contracts among the payees (`CHANGELOG.md`). Work at the tag, not at a moving branch, and
quote the tag in what you report; the previous versions are kept unchanged at tags `v0.2-draft` and `v0.1-draft`. Your job is
to check, not to defend. Report what you verified, what you could not verify, and every mismatch with file, row and transaction hash.

## Start here

1. `README.md` → `PROPOSAL.md` (what is proposed) → `METHODOLOGY.md` (how it is computed, section 5 is the formula).
2. `CRITIQUE.md` — weak points the author already knows. Do not re-discover them; test whether they are stated correctly
   and look for what is missing.
3. `DATA_DICTIONARY.md` and `datapackage.json` — every table, column, type and unit.

## Layout

| Path | What | Read as |
|---|---|---|
| `registers/register.csv` | one row per paid payee address: payouts under options 1–3 | CSV, ~1,000 rows |
| `registers/option_1_payouts.csv`, `option_2_payouts.csv`, `option_3_payouts.csv` | one list per option: who is paid, how much, in which form (WGNK v2, USDT, USDC, ETH to the Ethereum address; native GNK on Gonka), also in base units | CSV, ~930–980 rows each |
| `registers/payout_form_summary.csv` | totals and recipients per option and form of payout | CSV, 18 rows |
| `registers/changes_vs_v0.2.csv` | every payout that differs from v0.2, with the reason (`changes_vs_v0.1.csv` is the history of the previous step, v0.1 → v0.2, kept as published with v0.2) | CSV, 139 rows |
| `registers/register_detailed.csv` | every payee address with inputs (pre-hack WGNK, net money by window, phi) and payouts, also in integer base units; the decision on every contract (`contract_decision`) | CSV, 1,353 rows |
| `registers/contract_payee_notes.csv`, `registers/contract_beneficiaries.csv` | contracts among the payees: the decision on each contract (`pay_contract`, `pay_beneficiaries`, `not_paid`) with the reason and the evidence, and the addresses behind a contract with their shares. Kept by hand; an input of the calculation | CSV, small |
| `registers/bridge_requests_in_flight.csv` | GNK → WGNK requests never minted, with bridge request ids | CSV, 45 rows |
| `model/tx_deltas_windows.csv` | per transaction and address: WGNK change, money change by currency, window A/B | CSV, ~3,200 rows |
| `model/variants.csv`, `model/payees.csv` | per owner / per payee address: all intermediate figures and payouts (after the rule on contracts) | CSV |
| `model/lp_positions.csv` | liquidity positions at snapshot / warning / freeze | CSV |
| `model/summary_three_options.json` | totals, protocol top-up, checks; what the rule on contracts did (`contract_rule`) and the totals before it (`before_contract_rule`) | JSON, small |
| `model/critique.json`, `model/critique/*.csv` | figures and address lists behind `CRITIQUE.md`; `model/critique/contract_payees.csv` — every contract with its decision, the amount the formula gives it and where that amount goes | JSON, CSV |
| `model/payee_address_check.json` | re-check of every payee address and of the payout form (`tools/check_payee_addresses.py`) | JSON, small |
| `data/raw/eth/wgnk_transfers.parquet` | every WGNK Transfer event since deployment | Parquet (use pandas) |
| `data/raw/eth/post_receipts.json.gz`, `post_txs.json.gz`, `post_internal.json.gz` | receipts, transactions and internal ETH transfers of every counted transaction | gzip JSON keyed by tx hash |
| `data/raw/eth/v4_swap_events.json.gz`, `v4_swaps_before_attack.json.gz` | reference list of Uniswap v4 events of the pools with WGNK, attack start to data freeze; Uniswap v4 swaps of the 24 hours before the attack with the ETH price of each block (input of p0) | gzip JSON |
| `data/raw/eth/payee_code.json.gz`, `contract_evidence.json.gz` | the code at every paid address, every contract with a decision and every beneficiary (state of 11 Dec 2026); the evidence behind the decisions on contracts: code at the snapshot and now, names of published source code, owners, holders of a pool's share token at the snapshot | gzip JSON |
| `data/raw/gonka/gonka.json.gz` | Gonka side: signing status, bridge transactions, escrow | gzip JSON |
| `code/gonka_research/` | the calculation: `exploit_model.py` → `comp_variants.py` → `critique.py` (comments are in Russian) | Python, pandas only |
| `reviews/` | reviews with their own scripts: three independent reviews of v0.1 (`non_lp_recompute`, `lp_recheck`, `red_team`); two community reviews — `community_review_2026-12` (of v0.1) and `community_review_2026-12b` (of v0.2: our answers and the specification of corrections); independent re-checks `independent_recheck_v0.2` and `independent_recheck_v0.3` | Markdown, Python |

Large files: read CSV in chunks or with pandas; do not load `*.json.gz` as text.

## Units and signs

- WGNK, WGNK v2 (assumed) and GNK have 9 decimals; USDT and USDC 6; ETH, WETH and DAI 18. Columns ending in `_raw`, `_units`, `_ngonka`,
  `_wei` are integers in base units; all other amounts are whole tokens.
- Addresses are lower-case. Timestamps are Unix seconds, UTC.
- `d_usd` in `tx_deltas_windows`: negative = the address paid. `net_a_usd` / `net_b_usd`: positive = net loss.
- Key blocks: attack start 26,443,607; snapshot (end of block) 26,443,612; last block before the official warning
  26,445,519; data freeze 26,475,449. Pre-hack price p0 = 0.1427372322301924 USD per WGNK. Since v0.3 the model computes it
  from the raw trades as the volume-weighted average price of every WGNK swap of the 24 hours before the attack in all
  Uniswap v3 and v4 pools whose other token has a price, ETH at the Chainlink price of the block of the swap (v0.1 and
  v0.2 used 0.1428805236181846, from two Uniswap v3 pools).

## Commands

```bash
pip install -r verify/requirements.txt
python verify/run.py            # recompute from data/raw, compare with registers/ and model/; exit code 0 = no differences
sha256sum -c SHA256SUMS         # integrity of every file
```

`verify/run.py` never touches the network. Do not edit files under `data/raw/` — they are the immutable input.

## Review tasks (pick any)

1. **Totals.** Sum each payout column of `registers/register_detailed.csv` over rows where `vN_paid` is true and compare
   with `model/summary_three_options.json` → `variants.vN.totals`.
2. **One address from scratch.** Pick an address; compute its WGNK balance at block 26,443,612 from `wgnk_transfers`;
   rebuild its trades from `post_receipts` / `post_txs` / `post_internal`; apply `METHODOLOGY.md` section 5; compare with
   the register. `tools/tx_dump.py` prints every movement of one transaction; `reviews/independent_recheck_v0.2/` holds
   an independent implementation for v0.2 and `reviews/independent_recheck_v0.3/` the re-check of v0.3
   (`reviews/non_lp_recompute/02_recompute.py` is the implementation for v0.1).
3. **One address is one person.** `model/critique/plain_transfer_links_not_applied.csv` and `plain_transfer_pairs.csv`:
   which addresses would v0.1 have merged, what does each receive now and under the old rule, and who keeps a gain made
   on a second address? Are the three “private pool + creator” pairs in `address_groups.csv` really one owner (check the
   pool-creation events)?
3a. **The third-party rule.** Run `python tools/audit_third_party.py --work DIR` (`DIR` is a work directory made by `tools/run_model.py`): is every excluded payment (block fee recipient, route
   converter, tip, gas refund, service fee, fee in WGNK) rightly excluded, and is any real payer or payee excluded by
   mistake? Are the thresholds (10%, 50%, 90%, ×4 — METHODOLOGY section 3) reasonable?
3b. **Changes against v0.2.** For any row of `registers/changes_vs_v0.2.csv`, is the stated reason the real one?
   (`registers/changes_vs_v0.1.csv` holds the same for the previous step, v0.1 → v0.2.)
3c. **Money attributed to nobody.** Run `python tools/audit_unattributed_money.py --work DIR` (`DIR` is a work
   directory made by `tools/run_model.py`, see `tools/README.md`; the table is `model/critique/unattributed_money.csv`):
   the strict condition must hold — in a liquidity operation neither the sender of the transaction nor the receiver of
   the position NFT is on the list. Among the other rows (service fees, bot profit, route addresses), is any of them a
   real payer or seller who should have a row?
3d. **Completeness of the transaction set.** Fetch the `Swap` events of the Uniswap v4 PoolManager for every pool with
   WGNK from an Ethereum node of your choice (`tools/collect_v4_swaps.py` shows one way) and check that every such
   transaction between the attack start and the data freeze is in `post_receipts`, whether WGNK moved in it or not;
   `data/raw/eth/v4_swap_events.json.gz` is our list. Is any pool with WGNK missing from `pools_initialize`?
4. **Who is missing.** Look for people with a real loss and no row: purchases settled by a third party, tokens outside
   USDT/USDC/DAI/ETH, liquidity operations (also through a service that holds the money), bridge operations in flight,
   contracts that hold WGNK for others.
5. **The line.** Recompute option 1 with the cut-off at the first public alert (18 Nov 18:28 UTC, Unix 1795026480) or at
   the attack start, and compare with `model/critique.json` → `checks.cutoff`.
6. **Liquidity positions.** Recompute a position from chain state with your own Uniswap v3/v4 math;
   `reviews/lp_recheck/lp_recompute.py` shows one way.
7. **Payout form and addresses.** Run `python tools/check_payee_addresses.py`. Is every WGNK v2 amount backed by WGNK the
   address held at the snapshot (wallet, liquidity position, or WGNK a contract held for it — `via_contract_wgnk`)? Is
   native GNK paid only for WGNK burned before the attack?
7a. **Contracts among the payees.** An address is a contract if it has code and the code is not an EIP-7702 delegation
   pointer. Every contract in the register has one of three decisions in `registers/contract_payee_notes.csv`:
   `pay_contract` (a wallet, paid at its own address), `pay_beneficiaries` (its amount goes to the addresses listed in
   `registers/contract_beneficiaries.csv`), `not_paid` (listed with the reason, not in the totals).
   `model/critique/contract_payees.csv` shows what the formula gives each contract and where it goes. Is every decision
   supported by the evidence — `data/raw/eth/contract_evidence.json.gz`, the WGNK transfer history
   (`data/raw/eth/wgnk_transfers.parquet`), the published source code? Is any `not_paid` contract in fact identifiable:
   can you name, from Ethereum data, the person whose tokens it held? Is any `pay_contract` contract a place where a
   token would be stuck? For `pay_beneficiaries`: recompute the shares (holders of the pool's share token at block
   26,443,612; deposits into the escrow) — are they right, and can every beneficiary receive and move a token? Is a
   contract missing from the list (the kind of an address was read only where the address is paid or has a decision)?

## Known limits (stated in `CRITIQUE.md`)

Address ownership is not established; payments off chain are invisible; the fractions of option 2 and the choice of the
line are policy choices; profit already withdrawn by traders is not clawed back; a gain made on a second address is not
deducted (one address is one person); the protocol top-up depends on the ETH price, and who bears its fall is not
decided; some payees are contracts; the GNK part is paid as WGNK v2 of a bridge that is not
relaunched yet, and the order of payouts is not decided; pending bridge claims for unbacked WGNK must be cancelled by governance before any
payout.

Added with v0.3:

- Pools whose other token has no price are not valued: their trades do not enter the market coefficient of option 2,
  and the money side of a liquidity position in such a pool counts as zero.
- A service that buys for several users with its own funds: the real payer cannot be read from the chain. In the one
  such case the amount of the contract that received the WGNK is paid to the multisig wallet that owns both that
  contract and the contract that paid. The rule “liquidity through a service” of v0.3 covers only a sender who pays in the same
  transaction and receives the position NFT.
- The delivery cost in the protocol top-up is an estimate: 60,000 gas per token transfer, one transfer per recipient,
  at the gas price of the calculation date. The cost of swapping the returned ETH into stablecoins (pool fee, slippage)
  is not in the top-up.
- The rule “one address is one person” has no exceptions, including the case where the proceeds of a sale came back to
  the buyer from a second address: table `model/critique/proceeds_returned.csv`.
- The classification of the contracts among the payees is a judgement made by hand, contract by contract, dated
  11 Dec 2026 (`registers/contract_payee_notes.csv`); no formula produces it, and a decision can be wrong in either
  direction. What a contract does with a token that arrives by a plain transfer cannot be read by a script.
- A contract without published code is paid only where its `owner()` key also owns its proxy admin (2 contracts) or
  where its owner paid for its trades (2, paid to the owner); the others (9) are not paid unless someone shows that the
  amount is theirs. Such a contract can stand for
  a person with a real loss.
- Holders of wrapped WGNK on another network are not visible in Ethereum data: the WGNK that the token bridge of
  another network held at the snapshot is not paid to anyone.
