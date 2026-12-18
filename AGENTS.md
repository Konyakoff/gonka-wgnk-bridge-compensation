# AGENTS.md — guide for AI assistants auditing this repository

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2 and Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

You are helping a person verify this **draft** compensation proposal after the WGNK bridge hack of 18 Nov 2026. This is
version 0.4 (tag `v0.4-draft`, the current version). v0.3 corrected what a second community review and the re-checks that
followed found in v0.2 — Uniswap v4 swaps missing from the transaction set, liquidity added through a service, the
pre-hack price, the delivery cost in the protocol top-up, contracts among the payees. v0.4 answers a third community
review, of v0.3 — the contracts that v0.3 left unpaid are now paid as holders of record — and adds the corrections
C-28 … C-33: the GNK returned to the community pool counted in full, the pre-attack burns paid by the bridge
itself at the network upgrade v0.2.17, the money of a contract's row paid to that contract, the end of window B at the
first publication of the rules, one payout threshold of 0.01 USD, and a way to change the delivery address when the key
of a payee address was stolen (`CHANGELOG.md`). Work at the tag, not at a moving branch, and
quote the tag in what you report; the previous versions are kept unchanged at tags `v0.3-draft`, `v0.2-draft` and `v0.1-draft`. Your job is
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
| `registers/option_1_payouts.csv`, `option_2_payouts.csv`, `option_3_payouts.csv` | one list per option: who is paid, how much, in which form (WGNK v2, USDT, USDC, ETH to the Ethereum address; native GNK on Gonka), also in base units | CSV, 982 / 1,021 / 1,029 rows |
| `registers/payout_form_summary.csv` | totals and recipients per option and form of payout | CSV, 18 rows |
| `registers/changes_vs_v0.3.csv` | every payout that differs from v0.3, with the reason (`changes_vs_v0.2.csv` and `changes_vs_v0.1.csv` are the history of the previous steps, v0.2 → v0.3 and v0.1 → v0.2, kept as published) | CSV, 213 rows |
| `registers/register_detailed.csv` | every payee address with inputs (pre-hack WGNK, net money by window, phi) and payouts, also in integer base units; the decision on every contract (`contract_decision`) | CSV, 1,357 rows |
| `registers/contract_payee_notes.csv`, `registers/contract_beneficiaries.csv` | contracts among the payees. The notes: the decision on each contract — `pay_contract` or `pay_beneficiaries` (`not_paid` is not used in v0.4) — with the reason (`wallet`, `holder_of_record`, `ledger_pool_shares`, `ledger_offers`, `ledger_accounts`, `wrapped_token_holders`) and the evidence; 35 rows: the 33 contracts with an amount of their own and 2 that only receive another contract's amount. The beneficiaries: the addresses paid by a contract's own books, with their shares in base units and the `scope` (`all` — every currency of the contract's row, `wgnk` — only the WGNK part: holders of a bridge's wrapped token). Kept by hand; inputs of the calculation | CSV, small |
| `registers/contract_amounts_not_issued.csv` | the parts of a contract's WGNK that cannot be delivered to an Ethereum address and are not issued, each with the amount in base units and the reason. Kept by hand; checked against the shares by `tools/check_payee_addresses.py` | CSV, 14 rows |
| `registers/bridge_requests_in_flight.csv` | GNK → WGNK requests never minted, with bridge request ids | CSV, 45 rows |
| `model/tx_deltas_windows.csv` | per transaction and address: WGNK change, money change by currency, window A/B | CSV, ~3,200 rows |
| `model/variants.csv`, `model/payees.csv` | per owner / per payee address: all intermediate figures and payouts (after the rule on contracts) | CSV |
| `model/lp_positions.csv` | liquidity positions at the snapshot, at the warning and at the end of window B | CSV |
| `model/summary_three_options.json` | totals, protocol top-up, checks; what the rule on contracts did (`contract_rule`, per reason in `by_reason`) and the totals before it (`before_contract_rule`) | JSON, small |
| `model/critique.json`, `model/critique/*.csv` | figures and address lists behind `CRITIQUE.md`; `model/critique/contract_payees.csv` — every contract with its decision and reason, the amount the formula gives it and where that amount goes (`paid_to`) | JSON, CSV |
| `model/payee_address_check.json` | re-check of every payee address, of the payout form, of every share of a contract's amount and of the parts not issued (`tools/check_payee_addresses.py`; `address_kind` → `contracts_by_reason`, `wgnk_not_issued`) | JSON, small |
| `data/raw/eth/wgnk_transfers.parquet` | every WGNK Transfer event since deployment | Parquet (use pandas) |
| `data/raw/eth/post_receipts.json.gz`, `post_txs.json.gz`, `post_internal.json.gz` | receipts, transactions and internal ETH transfers of every counted transaction | gzip JSON keyed by tx hash |
| `data/raw/eth/v4_swap_events.json.gz`, `v4_swaps_before_attack.json.gz` | reference list of Uniswap v4 events of the pools with WGNK, attack start to the end of window B; Uniswap v4 swaps of the 24 hours before the attack with the ETH price of each block (input of p0) | gzip JSON |
| `data/raw/eth/payee_code.json.gz`, `contract_evidence.json.gz` | the code at every paid address, every contract with a decision and every beneficiary (state of 16 Dec 2026, block 26,642,113: 1,036 addresses); the evidence behind the decisions on contracts (re-read on 16 Dec 2026, block 26,642,168): code at the snapshot and now, names of published source code, owners, holders of a pool's share token and debt token at the snapshot, and the contracts' own books under `ledgers` — the offers of the market, the accounts of the fee vault | gzip JSON |
| `data/raw/bridges/bridged_wgnk.json.gz` | the WGNK of the two bridges of other networks: on Ethereum the bridge's balance and its own counters; on Arbitrum and HyperEVM the wrapped token at the snapshot time — supply, holders with their units and the kind of each address, on Arbitrum also the Uniswap v4 pool and its liquidity position with the owner; on Solana the wrapped mint with its accounts, read from the present state (`tools/collect_bridged_wgnk.py`) | gzip JSON |
| `data/raw/gonka/gonka.json.gz` | Gonka side: signing status, bridge transactions, escrow | gzip JSON |
| `data/raw/gonka/bridge_upgrade_v0217.json` | the bridge records that the network upgrade v0.2.17 completes (the burns made before the attack); the calculation deducts them as GNK already delivered by the bridge | JSON |
| `registers/gnk_returned_to_pool.csv` | every contribution to the community pool that returned the GNK taken from the bridge escrow | CSV, 20 rows |
| `data/sources/time_anchors.csv`, `data/sources/facts_v0.4.json` | the blocks the rules name, with time and hash; the facts the texts quote that the model does not compute, each with its source (`tools/build_facts.py`) | CSV, JSON |
| `redirect_form/` | the form for a change of the delivery address when the key of a payee address was stolen (`METHODOLOGY.md` section 5c): the rule (`redirect_form/README.md`), the code that verifies every request (the robot), the re-check of the public list (`tools/verify_requests.py --online --history`), tests | Python |
| `docs/` | the page of that form (GitHub Pages, https://konyakoff.github.io/gonka-wgnk-bridge-compensation/) and the two lists it reads: payees with their amounts (`docs/data/payouts.json`) and the eligible pairs (`docs/data/eligible_pairs.json`) | static page, JSON |
| `redirects/` | the public list of accepted requests (`requests.csv`, `requests.jsonl`) and the outcome per payee address (`status.csv`); written only by the robot | CSV, JSON lines |
| `.github/` | the robot's workflow (`workflows/redirect-request.yml`) and the issue templates, among them the request the form fills in | YAML, Markdown |
| `code/gonka_research/` | the calculation: `exploit_model.py` → `comp_variants.py` → `critique.py` (comments are in Russian) | Python, pandas only |
| `reviews/` | reviews with their own scripts: three independent reviews of v0.1 (`non_lp_recompute`, `lp_recheck`, `red_team`); three community reviews — `community_review_2026-12` (of v0.1), `community_review_2026-12b` (of v0.2: our answers and the specification of corrections) and `community_review_2026-12c` (of v0.3: our answer, in Russian, with the analysis tables); independent re-checks `independent_recheck_v0.2`, `independent_recheck_v0.3` and `independent_recheck_v0.4` | Markdown, Python |

Large files: read CSV in chunks or with pandas; do not load `*.json.gz` as text.

## Units and signs

- WGNK, WGNK v2 (assumed) and GNK have 9 decimals; USDT and USDC 6; ETH, WETH and DAI 18. Columns ending in `_raw`, `_units`, `_ngonka`,
  `_wei` are integers in base units; all other amounts are whole tokens.
- Addresses are lower-case. Timestamps are Unix seconds, UTC.
- `d_usd` in `tx_deltas_windows`: negative = the address paid. `net_a_usd` / `net_b_usd`: positive = net loss.
- Key blocks: attack start 26,443,607; snapshot of the bridge reserve (end of block) 26,443,609; snapshot of WGNK (end
  of block) 26,443,612; last block before the official warning 26,445,519; end of window B 26,476,573 — the first
  publication of the compensation rules (the block of the first data collection, 26,475,449, is not a boundary).
  The blocks with their times and hashes: `data/sources/time_anchors.csv`. Pre-hack price p0 = 0.1427372322301924 USD per WGNK. Since v0.3 the model computes it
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
3b. **Changes against v0.3.** For any row of `registers/changes_vs_v0.3.csv`, is the stated reason the real one? Does
   any address differ from v0.3 in any value for a reason other than the corrections listed in `CHANGELOG.md`
   (contracts and the addresses that receive a contract's amount; the burns that the bridge paid itself; the end of
   window B; the payout threshold) — none should?
   (`registers/changes_vs_v0.2.csv` and `changes_vs_v0.1.csv` hold the same for the previous steps, v0.2 → v0.3 and
   v0.1 → v0.2.)
3c. **Money attributed to nobody.** Run `python tools/audit_unattributed_money.py --work DIR` (`DIR` is a work
   directory made by `tools/run_model.py`, see `tools/README.md`; the table is `model/critique/unattributed_money.csv`):
   the strict condition must hold — in a liquidity operation neither the sender of the transaction nor the receiver of
   the position NFT is on the list. Among the other rows (service fees, bot profit, route addresses), is any of them a
   real payer or seller who should have a row?
3d. **Completeness of the transaction set.** Fetch the `Swap` events of the Uniswap v4 PoolManager for every pool with
   WGNK from an Ethereum node of your choice (`tools/collect_v4_swaps.py` shows one way) and check that every such
   transaction between the attack start and the end of window B is in `post_receipts`, whether WGNK moved in it or not;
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
   native GNK paid only for bridge requests that were never minted, and are the burns that the bridge completed at the
   upgrade v0.2.17 deducted as already delivered?
7b. **The end of window B.** Is block 26,476,573 the last block whose time is not later than the first publication of
   the rules (the first push to the public repository)? Is any trade after it counted, or any trade up to it left out?
7c. **The change of the delivery address** (`METHODOLOGY.md` section 5c, `redirect_form/`). Is every pair of the eligible
   list a direct `transfer` call of at least 1 WGNK, signed by the payee address itself, not later than block 26,476,573,
   to a key address? Can a request be accepted without both signatures? Can a payout be redirected to an address that
   never received WGNK from the payee address? Do the lists in `docs/data/` follow from the package
   (`redirect_form/tools/build_eligible_pairs.py`), and do the files of `redirects/` pass
   `redirect_form/tools/verify_requests.py --online --history`?
7a. **Contracts among the payees.** An address is a contract if it has code and the code is not an EIP-7702 delegation
   pointer. The rule of v0.4 (`METHODOLOGY.md` section 5b): the debt is owed to the address where the asset lay at the
   snapshot block — the holder of record — and is paid to that same address; only where the published code shows that
   a token sent to the address would reach nobody does the amount go by the contract's own books. Every contract in
   the register has a decision and a reason in `registers/contract_payee_notes.csv`: `pay_contract` (reason `wallet`
   or `holder_of_record`: paid at its own address) or `pay_beneficiaries` (reason `ledger_pool_shares`,
   `ledger_offers`, `ledger_accounts` or `wrapped_token_holders`: its amount goes to the addresses
   listed in `registers/contract_beneficiaries.csv`). Money in a contract's row belongs to the contract that received
   the WGNK (the rule “whose trade”, `METHODOLOGY.md` section 3) and is paid at its address. `model/critique/contract_payees.csv` shows what the formula gives
   each contract and where it goes; `registers/contract_amounts_not_issued.csv` lists what is not issued. The evidence:
   `data/raw/eth/contract_evidence.json.gz`, `data/raw/bridges/bridged_wgnk.json.gz`, the WGNK transfer history
   (`data/raw/eth/wgnk_transfers.parquet`), the published source code. Check:
   - **Holders of record.** Is every `holder_of_record` contract really not a wallet? Is there anything in published
     code showing that a token sent to one of them is lost — credited to nobody and impossible to take out? (Then it
     should be paid by its books, not at its address.)
   - **Look-through shares.** Recompute them from the raw data or from the chains at block 26,443,612 and at the
     snapshot time on the other networks: the net positions of the pool (liquidity-share token minus liquidity-debt
     token), the offers of the market, the accounts of the fee vault, the holders of the wrapped tokens on Arbitrum,
     HyperEVM and Solana. Does the bridge's own counter equal its balance and the wrapped supply?
   - **Holders on another network.** Is every holder paid at the same address on Ethereum a key address, on that
     network and on Ethereum (a contract at the same address on another network is not the same owner)?
   - **Not issued.** Is anything listed in `registers/contract_amounts_not_issued.csv` in fact deliverable to an
     Ethereum address? Do the parts not issued equal what the shares leave over?
   - **No inference.** Is any amount redirected by `owner()`, by a “treasury” or by a chain of calls? Is the money
     of the two contracts without WGNK at the snapshot paid to the contract that received the WGNK, like every other
     purchase paid by another address?
   - **Completeness.** Is a contract missing from the list (the kind of an address was read only where the address is
     paid or has a decision)?

## Known limits (stated in `CRITIQUE.md`)

Address ownership is not established; payments off chain are invisible; the fractions of option 2 and the choice of the
line are policy choices; profit already withdrawn by traders is not clawed back; a gain made on a second address is not
deducted (one address is one person); the protocol top-up depends on the ETH price, and who bears its fall is not
decided; some payees are contracts; the GNK part is paid as WGNK v2 of a bridge that is not
relaunched yet, and the order of payouts is not decided; the old token cannot be stopped and is still traded, so the
rules “a burn after the snapshot gives no right to GNK” and “WGNK v2 only by the register” have to be kept by the
relaunched bridge.

Added with v0.3:

- Pools whose other token has no price are not valued: their trades do not enter the market coefficient of option 2,
  and the money side of a liquidity position in such a pool counts as zero.
- A service that buys for several users with its own funds: the real payer cannot be read from the chain, and the
  rule “whose trade” does not ask: the refund goes to the address that received the WGNK. In the one such case it goes
  to the trading contract that received it (v0.3 paid the multisig wallet that owns both that contract and the
  contract that paid). Liquidity added through a service is covered only for a sender who pays in the same
  transaction and receives the position NFT.
- The delivery cost in the protocol top-up is an estimate: 60,000 gas per token transfer, one transfer per recipient,
  at the gas price of the calculation date. The cost of swapping the returned ETH into stablecoins (pool fee, slippage)
  is not in the top-up.
- The rule “one address is one person” has no exceptions, including the case where the proceeds of a sale came back to
  the buyer from a second address: table `model/critique/proceeds_returned.csv`.

Added with v0.4 (the rule for contracts among the payees; `CRITIQUE.md` section 3.8):

- A token returned to a contract may stay there unused. The code of 15 of the 25 contracts paid at their
  own address as holders of record is not published, and the largest amount (425.32 WGNK v2) sits in a task contract
  that passes a token on only under conditions. These are protocols and trading bots, not ordinary holders; nobody is
  worse off than at the snapshot, but the real owner may never use the token.
- “A token sent there would reach nobody” is established by reading the published code, not by a test run. It holds
  for the present code and without an action of the administrator; an upgrade could change it.
- The rule assumes that WGNK v2 is a token at a new address. The public record of the development points that way
  (the deployed bridge cannot be upgraded or paused; `gonka-ai/gonka` pull requests 1551 and 2302 speak of a new
  contract), but neither the address nor the technical way of issuing it is announced — a question to the team
  that relaunches the bridge. The proposal states the rule: only to the addresses and in the amounts of the register. At the old address a payment to a bridge would restore its backing by itself.
- A service contract that held WGNK at the snapshot (the settlement contract of an exchange protocol, 706.90 WGNK) is
  a holder of record since v0.4 (C-27). Two other service balances stay out of the register: 259.50 WGNK at the
  address of the WGNK contract itself (the chain has already released the GNK) and 1,125.42 WGNK of uncollected
  protocol fees in the Uniswap pools (a pool stores no recipient; the controller that may collect them held no WGNK). `CRITIQUE.md` section 3.8, weak point 12.
- The burns left pending before the attack (6,048.59 GNK of 4 owners) were paid by the bridge itself at
  the network upgrade v0.2.17 and are not in the register; the bridge paid 4,090.78 GNK more than the formula
  would have given (`CRITIQUE.md` section 3.4).
- The change of the delivery address when a key was stolen helps few payees and adds risks of its own
  (`CRITIQUE.md` section 3.9).
- Sending ETH to an address with an EIP-7702 delegation needs a gas allowance; one failing recipient must not revert
  a batch (`CRITIQUE.md` section 3.8).
- Bridges: the holders are read on other networks (Arbitrum, HyperEVM, Solana) through nodes that serve historic
  state; the Solana part is read from the present state (no transaction of those accounts after the snapshot time).
  The holder of 193.00 wrapped WGNK on Solana gets nothing unless he comes forward. On Arbitrum the whole amount of
  the pool is given to the owner of its only liquidity position; the pool's protocol fees are not issued.
- “The same address on Ethereum” is safe only for key addresses; contracts that held wrapped tokens on another
  network are not paid (0.09 WGNK v2).
- The pool: the units of the share token and of the debt token differ by accrued interest (about 0.08%, which is 0.0016 WGNK between the two holders); no adjustment
  is made.
- Fees of protocols (1,170.28 WGNK v2 — a settlement contract, 4 task contracts, 3 fee collectors, a fee jar, a
  fee vault) are income of protocols, not a loss of a person; they are paid by the same rule.
- What is not issued (1,323.13 WGNK v2) in fact stays unpaid until someone comes forward; there is no deadline and no
  reserve.
- The classification of the contracts is still made by hand, contract by contract, and dated 13 Dec 2026 (16 Dec 2026 for the contracts that the single payout threshold added)
  (`registers/contract_payee_notes.csv`); no formula produces it.
