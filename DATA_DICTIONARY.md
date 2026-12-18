# Data dictionary

Units: WGNK, WGNK v2 (assumed) and GNK have 9 decimals; USDT and USDC 6; ETH, WETH and DAI 18. Amounts are whole tokens (decimal numbers)
unless a column name ends with `_raw`, `_units`, `_ngonka` or `_wei` — those are integers in base units. Timestamps are
Unix seconds, UTC. Ethereum addresses are lower-case (columns ending in `_checksum` repeat the address in the mixed-case
EIP-55 form wallets show). Machine-readable schemas (column names and types) are in
`datapackage.json`; checksums of every file are in `SHA256SUMS`.

## registers/register.csv — the register, simple form

One row per **paid payee address** (a row appears if the address is paid under at least one option).

| Column | Meaning |
|---|---|
| `payee_eth_address` | the Ethereum address that receives the payout: WGNK v2, USDT, USDC and ETH all go to this address |
| `gonka_address` | for reference only, **not a payout address**: the Gonka address of the same secp256k1 key; empty if it could not be derived |
| `gonka_address_status` | for reference only: `derived from signature` / `no outgoing tx - claim needed` / `smart contract - claim needed`; `not checked - claim needed` (since v0.3) for an address that entered the register after v0.2 (wording kept from v0.1; no claim is needed for a payout to the Ethereum address) |
| `category` | activity up to the warning: holder, holder_sold, holder_traded, buyer, trader_loss, trader_profit, lp, b_only, transfers |
| `optionN_gnk`, `optionN_usdt`, `optionN_usdc`, `optionN_dai`, `optionN_eth` | payout under option N (N = 1, 2, 3); `optionN_gnk` is the GNK-equivalent total, paid in the two forms of the next row (no DAI payout remains since v0.2; the column is kept for compatibility) |
| `optionN_wgnk_v2`, `optionN_gnk_native` | the form of `optionN_gnk`: WGNK v2 to the Ethereum address, and native GNK on Gonka for WGNK burned before the attack and not delivered (METHODOLOGY §5a); the two add up to `optionN_gnk` |
| `payee_address_kind` | what the address is, read from the chain on 16 Dec 2026, block 26,642,113 (v0.3: on 11 Dec 2026; v0.2: on 9 Dec 2026): `key address`, `key address with EIP-7702 delegation`, or `contract: …` (multisig wallet, smart account, token bridge of another network, has an owner, other). The label is coarse: what is done with a contract's amount is decided in `contract_payee_notes.csv` (below). A contract is in this table only with the decision `pay_contract` — in v0.4 that is every contract paid at its own address as the holder of record (in v0.3: only a wallet) |
| `payee_eth_address_checksum` | the same address in mixed case (EIP-55) |

## registers/option_1_payouts.csv, option_2_payouts.csv, option_3_payouts.csv — one list per option

One row per address **paid under that option**, sorted by value. The three files are cut from the detailed register.

| Column | Meaning |
|---|---|
| `rank` | position by `value_usd` |
| `payee_eth_address`, `payee_eth_address_checksum` | the payee, lower case and EIP-55 |
| `payee_address_kind` | as in the register; a `contract: …` row is a contract with the decision `pay_contract` in `registers/contract_payee_notes.csv` — in v0.4 it is paid at its own address as the holder of record, whether it is a wallet or not (in v0.3 only wallets had this decision). A contract with the decision `pay_beneficiaries` is not in these lists: its amount is in the rows of the addresses that receive it |
| `category` | as in the register |
| `wgnk_v2`, `usdt`, `usdc`, `eth` | paid **to the payee's Ethereum address** under this option, whole tokens; WGNK v2 is the token of the relaunched bridge |
| `gnk_native`, `gnk_native_gonka_address` | native GNK paid on Gonka (only for WGNK burned before the attack and not delivered) and the Gonka address the bridge recorded at the burn; empty for everyone else |
| `wgnk_v2_units`, `usdt_units`, `usdc_units`, `eth_wei`, `gnk_native_ngonka` | the same in integer base units, cut down (never rounded up); `wgnk_v2_units` + `gnk_native_ngonka` equals the checked GNK-equivalent total |
| `value_usd` | WGNK v2 and native GNK at p0 plus money (ETH at the price on the calculation date) |

## registers/register_detailed.csv — the register, detailed form

One row per payee address (paid or not) of every owner in the model. Since v0.2 an owner is one address (METHODOLOGY §3);
the only owners with two addresses are the three “private pool + its creator” pairs.

Since v0.3 the payout columns are the amounts **after the rule on contracts among the payees** (METHODOLOGY §5b;
`contract_rule` in `code/gonka_research/comp_variants.py`). The amount of a contract is computed by the unchanged
formula; the rule only decides where it goes. The rule of v0.4 (C-22 … C-27) replaced the rule of v0.3 (C-21): the
amount goes to the contract itself — the holder of record (`pay_contract`) — or, where the published code shows that a
token sent there would reach nobody, to the addresses named by the contract's own books, by the shares of
`registers/contract_beneficiaries.csv` (`pay_beneficiaries`). The third decision of v0.3, `not_paid`, is not used in
v0.4. In the row of a contract with the decision `pay_beneficiaries` every payout column is zero and `vN_paid` is
false, while the input columns (`b0_wallet_wgnk`, `honest_wgnk`, `net_a_usd` …) stay as computed; what the formula gave
the contract is in `model/critique/contract_payees.csv`. The row of an address that receives a contract's amount holds
its own result plus its share (the two are not netted), so its `vN_gnk` can exceed `honest_wgnk`. An address that is in
the model only because it receives such a share has a row with that share alone. A WGNK part that the shares do not
cover is in no row of the register: it is listed in `registers/contract_amounts_not_issued.csv`.

| Column | Meaning |
|---|---|
| `payee_eth_address` | the Ethereum address of this row |
| `owner_group` | key of the owner; equals `payee_eth_address` except for a private pool, where it is the pool's creator |
| `group_size` | number of addresses of the owner (1, or 2 for a pool and its creator) |
| `all_addresses` | all addresses of the owner, `;`-separated |
| `gonka_address`, `gonka_address_status`, `gonka_key_already_signed` | for reference only, not payout addresses (see above); the last one is true if this key has already signed a transaction on Gonka |
| `category` | see above (`hacker` for the attacker's addresses). Since v0.3, for an address that receives a share of a contract's amount: if it has no row of its own it is listed as `lp` where the contract is a pool, otherwise with the category of the contract; if its own category is `transfers` it is listed as `lp` (a pool) or `holder` |
| `b0_wallet_wgnk` | WGNK in the wallet at the end of block 26,443,612 |
| `b0_pending_burn_wgnk` | WGNK burned on the bridge before the hack and not yet delivered as GNK |
| `lp_wgnk_before` | WGNK inside liquidity positions at the snapshot (incl. owed tokens and uncollected fees) |
| `honest_wgnk` | sum of the three columns above — pre-hack WGNK honoured one for one |
| `net_a_usd` / `net_b_usd` | money spent minus money received for WGNK in window A / window B, USD (positive = net loss); owner-level |
| `traded_after_warning` | true if the owner has a result in window B: a transaction of his own or a change of his liquidity position. A position can change through other people's trades, so the flag does not mean that the owner did anything after the warning |
| `phi_option2` | share applied to the owner's window-B result in option 2 (1 if that result is a gain). A payee that receives a share of a contract's whole row (`scope` `all` in `registers/contract_beneficiaries.csv`) and made no trade of its own after the warning shows the coefficient of the contract's own row — the one with which the contract's window-B result entered its share; for the recipients of the Ammalgam pool that is the pool's own k from its trades after the warning, not the market k applied to liquidity providers (shown as `lp`, see `category`) |
| `vN_gnk`, `vN_usdt`, `vN_usdc`, `vN_dai`, `vN_eth` | payout under option N, whole tokens; `vN_gnk` is the GNK-equivalent total |
| `vN_gnk_ngonka`, `vN_usdt_units`, `vN_usdc_units`, `vN_dai_wei`, `vN_eth_wei` | the same in integer base units, rounded down (GNK, DAI and ETH to 9 decimals; USDT and USDC to 6) |
| `vN_value_usd` | payout value: GNK at p0 plus money (ETH at the price on the calculation date) |
| `vN_paid` | true if the address is a recipient under option N: its GNK part (`vN_gnk`) is worth at least 0.01 USD at the pre-hack price p0, or its money (USDT, USDC, DAI and ETH together, ETH at the price on the calculation date) is worth more than 0.01 USD; never for an address of the attacker |
| `payee_eth_address_checksum` | the same address in mixed case (EIP-55) |
| `vN_wgnk_v2`, `vN_gnk_native` | the form of `vN_gnk` (METHODOLOGY §5a): WGNK v2 to the Ethereum address; native GNK on Gonka for the share of `b0_pending_burn_wgnk` in `honest_wgnk` (since v0.3: in `honest_wgnk` plus `via_contract_wgnk`) |
| `vN_wgnk_v2_units`, `vN_gnk_native_ngonka` | the same in integer base units (9 decimals): the native part is cut down, WGNK v2 is `vN_gnk_ngonka` minus the native part |
| `gnk_native_gonka_address` | Gonka address recorded by the bridge for the owner's pre-attack burns; empty if there are none |
| `payee_address_kind`, `payee_is_contract` | kind of the address, read from the chain on 16 Dec 2026, block 26,642,113 (filled for addresses paid in any option and, since v0.3, for every contract with a decision, whether its amount is paid to it or to other addresses), and whether it is a contract (empty where the kind was not read) |
| `contract_decision` | (since v0.3) for a contract that has an amount of its own in the model: the decision of `registers/contract_payee_notes.csv`. In v0.4 it is `pay_contract` or `pay_beneficiaries`; the value `not_paid` of v0.3 is not used. A contract that is in the register only because it receives another contract's amount also carries `pay_contract` (its row in `contract_payee_notes.csv` says so). Empty for every other address |
| `via_contract_wgnk` | (since v0.3) WGNK that a contract held at the snapshot and that is paid to this address: the contract's `honest_wgnk` times the share of the address in `registers/contract_beneficiaries.csv`; 0 for every other address. In v0.4 this covers the WGNK of a pool, a market and a fee vault that the contract's own books give to the address, and also the WGNK that a bridge of another network held for the holder of its wrapped token. It is not part of `honest_wgnk`; for the form of payout it counts as held WGNK (paid as WGNK v2) |

`registers/Gonka_Compensation_Register_3_Options.xlsx` holds the tables of this folder as sheets: `Option 1`, `Option 2`,
`Option 3`, `Payout form`, `All options`, `All addresses (detailed)`, `Changes vs v0.3` (the current comparison),
`v0.3 vs v0.2 (history)` and `v0.2 vs v0.1 (history)` (the comparisons published with v0.3 and v0.2, unchanged),
`Bridge requests in flight`, `Bridge reserve (Gonka)`, `Attacker addresses`, `Parameters and totals`.

## Other files in registers/

- `bridge_requests_in_flight.csv` — GNK → WGNK bridge requests that were never minted (METHODOLOGY §8a): `gonka_sender`
  (payee), `eth_destination`, `gnk`, `gonka_height`, `time_utc`, `gonka_tx`, `after_attack`, `request_id` (the bridge
  request id, hex; no mint event on Ethereum carries it), `match`, `payout_form` (native GNK to the Gonka sender; a sender whose GNK together is worth less than 0.01 USD at the pre-hack price is marked as not paid).
- `contract_payee_notes.csv` — kept by hand; since v0.3 **an input of the calculation**: one row per contract in
  the register (an address that has code and is not an EIP-7702 delegation pointer) with the decision on its amount.
  v0.4: 35 rows — the 33 contracts that have an amount of their own and 2 contracts that only
  receive another contract's amount (a multisig wallet and a smart vault). `tools/run_model.py` and `verify/run.py` copy it into the work directory as
  `raw/decisions/contract_payee_notes.csv`. The columns are those of v0.3; the values of `decision` and `reason`
  changed in v0.4 with the rule (METHODOLOGY §5b). Columns:

  | Column | Meaning |
  |---|---|
  | `payee_eth_address` | the contract |
  | `what_it_is` | what the contract is, in words |
  | `published_code` | name of the published (verified) source code; `proxy -> implementation` for a proxy; `not published` |
  | `decision` | `pay_contract` — the amount is paid to the contract's own address, the address where the asset lay at the snapshot (the default of v0.4; in v0.3 only wallets had it); `pay_beneficiaries` — the exception: the amount goes to other addresses by the shares of `contract_beneficiaries.csv` — by the contract's own books where the published code shows that a token sent to the contract would reach nobody; a part the shares do not cover is not issued. Money in a contract's row is paid to the contract itself (`pay_contract`): by the rule “whose trade” it belongs to the contract that received the WGNK. `not_paid` (v0.3: 17 contracts) is not used in v0.4, and `tools/check_payee_addresses.py` reports a problem if it occurs |
  | `reason` | the group, v0.4. With `pay_contract`: `wallet` (a multisig or smart wallet) and `holder_of_record` (any other contract: the token is returned to its address). With `pay_beneficiaries`: `ledger_pool_shares` (a pool of another protocol: by the net position — liquidity-share token minus liquidity-debt token), `ledger_offers` (an order-book market: to the makers of the offers that hold the WGNK), `ledger_accounts` (a fee vault: by its accounts), `wrapped_token_holders` (a bridge of another network: to the key-address holders of its wrapped token at the snapshot time). The reasons of v0.3 — `owner_key`, `pool_shares`, `single_depositor`, `contract_owner`, `other_network`, `protocol_service`, `not_confirmed` — no longer occur |
  | `note` | the reasoning in a few sentences: what the published code does with a token sent to the address, and where the amount goes |
  | `evidence` | the facts the decision rests on: answers of `owner()` / `getOwners()`, the contract's own books (offers, accounts, share and debt tokens, a bridge's counter and the wrapped supply), WGNK and USDT transfers; the raw answers are in `data/raw/eth/contract_evidence.json.gz` and `data/raw/bridges/bridged_wgnk.json.gz` |
  | `basis` | the source and the date: `contract analysis of 13 Dec 2026`; for the six contracts that the single payout threshold made payable, `on-chain reads and published source names (Sourcify), 16 Dec 2026`, or, for the wallets, the published source code (names from Sourcify and Etherscan), 11 Dec 2026 |

  The classification is a judgement made by hand, dated 13 Dec 2026; the six contracts that the single payout threshold
  made payable were classified on 16 Dec 2026 (see `basis`). The calculation stops if a decision is unknown, an
  address is listed twice, or a contract with a decision is not an owner of exactly one address.
- `contract_beneficiaries.csv` (since v0.3) — kept by hand, also an input of the calculation (copied as
  `raw/decisions/contract_beneficiaries.csv`): the addresses that receive the amount of a contract with the decision
  `pay_beneficiaries`, one row per (contract, address). v0.4: 10 addresses for 5 contracts.
  Columns:

  | Column | Meaning |
  |---|---|
  | `contract_eth_address` | the contract whose amount is shared |
  | `beneficiary_eth_address` | the address that receives the share: a key address, or a contract that has the decision `pay_contract` |
  | `share_numerator`, `share_denominator` | the share as a fraction of integers, in base units of the contract's own books: the net position of the address / all net positions (pool); the balance of the account / the vault's balance (fee vault); units of the wrapped token held / the bridge's WGNK balance in base units (bridge); 1 / 1 where one address receives everything. The shares of one contract may add up to less than one — the remainder is not issued — but not to more |
  | `scope` | (v0.4) `all` — the address carries its share in every currency of the contract's row; `wgnk` — only in the WGNK part (the holders of a bridge's wrapped token: the money of the bridge's row does not go to them) |
  | `basis` | where the share comes from: the token balances and the block, the offers, the call of the vault's books, or the network and block of the wrapped token |

  The amount an address receives is not netted with its own result; the calculation stops if a beneficiary is the
  attacker, an owner of several addresses, or has a gain that would have to be deducted. `tools/check_payee_addresses.py`
  checks every share against the raw data.
- `contract_amounts_not_issued.csv` (v0.4) — kept by hand and checked, not read by the calculation: the parts of the
  WGNK amounts of contracts with the decision `pay_beneficiaries` that cannot be delivered to an Ethereum address, and
  the balances of 3 Uniswap pools above their liquidity positions, which the pools' own accounting books to no
  address (1,125.83 WGNK); none of them is issued (14 rows, 1,323.13 WGNK v2). They are in no payout list and in no total.
  `tools/check_payee_addresses.py` fails if, for a contract, the listed parts do not equal what the shares of
  `contract_beneficiaries.csv` leave over (one base unit of rounding per share is allowed; the two shares of the pool
  leave one such unit). Two things are not in this file: a share credited to an address whose total stays below the
  payout threshold is in the row of that address and in `below_payout_threshold.csv`, like any such address
  (2 holders of a bridge's wrapped token, 0.000326 WGNK v2 together); and the money of the
  token bridge's row, which is not paid, is in `model/summary_three_options.json` → `contract_rule` → `unassigned`.
  Columns:

  | Column | Meaning |
  |---|---|
  | `contract_eth_address` | the contract whose amount the part belongs to |
  | `part` | what the part is: wrapped WGNK on Solana, protocol fees of the pool on Arbitrum, wrapped WGNK held on another network by a contract (or, one base unit, by an address of another network), fees collected by a bridge, a remainder below the payout threshold |
  | `wgnk_units` | the part in base units (integer, 9 decimals) |
  | `wgnk` | the same in whole tokens |
  | `reason` | why it is not issued, in words: the holders have no Ethereum address; held by a contract on another network (the same address on Ethereum is not the same owner); a fee of a protocol; below the payout threshold |
  | `evidence` | the call or the record the figure comes from |
- `payout_form_summary.csv` — per option and form of payout (WGNK v2, native GNK, USDT, USDC, ETH): where it is paid, the
  number of recipients and the total.
- `changes_vs_v0.3.csv` (v0.4) — the current comparison: every payout that differs from the published v0.3
  (71 addresses, 213 amounts): `payee_eth_address`, `option`, `currency`, `v0.3`, `v0.4`, `change`,
  `thesis` (`3.1` — the remark of the third community review about the contracts that v0.3 left unpaid; `D-20`, `D-22` —
  the author's own findings; `F-02`, `F-05`, `F-06`, `F-16` — labels of points of an internal review of an earlier,
  unpublished build of v0.4, which is not published: the GNK of the pre-attack burns that the bridge pays itself, the
  money of a contract's row, the end of window B and the payout threshold; a row may carry two labels separated by
  `; `), `corrections` (codes as in `CHANGELOG.md`: C-22 … C-25 and C-27 — the rule for contracts; C-29 — the
  pre-attack burns paid by the bridge at the upgrade v0.2.17; C-30 — the money of a contract's row to that contract;
  C-31 — the end of window B at block 26,476,573; C-32 — the single payout threshold of 0.01 USD; a row may carry two
  codes separated by a comma; C-28 — the GNK returned to the community pool — and C-33 — rows for information
  only — change no payout and have no rows here), `reason`.
  Built by `tools/payout_changes.py` from `change_reasons_v0.4.csv` (v0.4; `address`, `thesis`, `corrections`, `reason`,
  kept by hand); the tool fails if a changed payee has no reason or a listed payee did not change.
- `changes_vs_v0.2.csv`, `change_reasons_v0.3.csv` — history, kept exactly as published with v0.3 and not rebuilt:
  every payout of v0.3 that differed from the published v0.2, in the same columns (`v0.2`, `v0.3` instead of `v0.3`,
  `v0.4`; `thesis`: `2.2` — a point of the second community review; `2.5` — the remark of a community member about
  contracts among the payees; `D-13`, `D-17` — found by the author's own and the independent re-checks; `D-19` — the
  rule of v0.3 on contracts applied by the author to the other contracts; `corrections` C-15, C-16, C-20, C-21 as in
  `CHANGELOG.md`). The amounts in its `v0.3` column are those of v0.3, not of this version; its rows on contracts
  describe the rule of v0.3, which v0.4 replaced.
- `changes_vs_v0.1.csv`, `change_reasons.csv` — history of the step before that, kept exactly as published with v0.2
  and not rebuilt: every payout of v0.2 that differed from the published v0.1, in the same columns (`v0.1`, `v0.2`;
  `thesis` 1.1–1.6 — rows of the first community review; D-… — the same causes found by ourselves;
  B-1 — one address is one person; `corrections` C-… and P-1 as in `CHANGELOG.md`). The amounts in its `v0.2` column are
  those of v0.2, not of this version.
- `below_payout_threshold.csv` — addresses whose computed amount stays below the payout threshold under every option:
  the GNK part is worth less than 0.01 USD at the pre-hack price and the money together not more than 0.01 USD; they are
  not paid under any option, and nothing is reserved for them.
- `bridge_reserve_holders_gonka.csv` — Gonka addresses holding wrapped USDT/USDC whose backing is restored: `gonka_address`,
  `token`, `balance_before`, `balance_now` and exact `*_units`.
- `attacker_addresses.csv` — the attacker's addresses on Ethereum and Gonka.
- `parameters_and_totals.csv` — `parameter`, `value`: cut-offs, ladder, p0 and the totals of each option. Rows added in
  v0.3: `p0_swaps_in_24h_before_attack`, `p0_volume_usd`, `p0_volume_wgnk` (the swaps p0 is computed from and their
  volumes; `p0_usd_per_wgnk` is the second divided by the third), `p0_published_in_v0.1_and_v0.2_two_v3_pools` (the
  earlier value, for comparison), and per option the delivery operations counted in the protocol top-up:
  `vN_delivery_eth_transfers`, `vN_delivery_stablecoin_transfers`, `vN_delivery_wgnk_v2_transfers`,
  `vN_delivery_native_gnk_transfers`, `vN_delivery_eth_to_stablecoin_swaps`, `vN_delivery_gas_eth`,
  `vN_delivery_gas_usd`, `vN_delivery_gonka_fee_gnk` (the keys `n_eth` … `gonka_fee_total_gnk` of
  `model/summary_three_options.json`, described below).

## model/variants.csv (per owner) and model/payees.csv (per payee address)

Since v0.3 both are the tables **after the rule on contracts among the payees** (see the detailed register above; in
v0.4 the rule of v0.4): the `vX_pay_*` columns of a contract with the decision `pay_beneficiaries` are zero in the
options and in the sensitivity variants, the addresses that receive its amount carry their shares, and an address that
only receives such a share has a row of its own. Two columns were added in v0.3, with the same meaning as in the detailed register:
`contract_decision` and `via_contract_wgnk`. The other columns of a row (`honest_wgnk`, `vX_phi`, `vX_m_usd`, window
statistics) are not changed by the rule. What the formula gave each contract before the rule is in
`model/critique/contract_payees.csv`; the totals before the rule are in `model/summary_three_options.json` →
`before_contract_rule`.

Same owners as the register plus diagnostics: `lp_u_before`, `lp_u_t1`, `lp_u_end` (money in liquidity positions at the
snapshot / warning / end of window B, USD); `a_*` and `b_*` (window statistics: `w_in`/`w_out` WGNK bought/sold in money trades,
`usd_out`/`usd_in` money spent/received, `lp_usd` liquidity-operation turnover, `n_tx`, `via_usd` money attributed from
third-party settlement); `k_eff`, `k_eff_exp`, `k_eff_ladder10` (spend-weighted K under each ladder; there is no such column for `ladder0913`);
`vX_phi`, `vX_pay_*`, `vX_m_usd` (M after applying phi), `vX_money_usd`, `vX_value_usd`, `vX_paid` for X in v1, v2, v3 and
the sensitivity variants v0_ignore_b, v2_exp, v2_ladder10, v2_ladder0913; `differs` (payout differs between options);
`has_b`; `burn_pending_post` (WGNK burned after the attack and stuck — voided); `g_credited` (GNK already delivered by the
bridge after the attack). In `payees.csv`, `entity` is the payee address, `owner` the owner key, `group_size` the number of
addresses of the owner.

## model/tx_deltas_windows.csv

One row per (transaction, address) for every counted transaction from block 26,443,607 to the end of window B, block
26,476,573 (the data were first collected up to block 26,475,449 and extended to the end of window B in v0.4).

| Column | Meaning |
|---|---|
| `tx_hash`, `block`, `ts` | transaction, block number, block time |
| `address`, `entity` | address and its owner (cluster key) |
| `d_wgnk` | change of the address's WGNK balance in the transaction |
| `d_usd` | net money change in USD (negative = paid) |
| `tokens` | JSON: net change per currency (USDT, USDC, DAI, WETH, ETH), in tokens |
| `eth_usd` | ETH price used for this block |
| `is_lp_tx` | the transaction contains a liquidity operation on a WGNK pool |
| `via_third_party` | address(es) whose money was attributed to this row (third-party settlement), else empty |
| `via_detail` | JSON: `used` (who was counted: address, USD, currency, log index), `opposite`, `excluded` (who was not counted and why: `fee_recipient`, `route_hop`, `gas_refund`, `tip_only`, `service_fee`, `wgnk_fee`), `replaced_by` |
| `valued_by_pool_leg` | true if the money of this row was taken from tracked money of the transaction (trade settled in an untracked token) |
| `valued_how` | which valuation applied: `pool_leg`, `route_leg`, `counterparty` (METHODOLOGY §3) |
| `lp_via_service` | (v0.3) filled where the row was created by the rule “liquidity through a service”: in a liquidity operation the sender of the transaction only paid money (or only received it), its WGNK changed by less than 1 WGNK (the dust threshold of the model), and the position NFT was transferred to it (or from it) in the same transaction — the money is recorded to the sender. The value is the address(es), `;`-separated, that took the sender's money (or handed it over) and are not parties to the transaction; empty in all other rows |
| `win` | `A` (up to the warning) or `B` (after) |
| `k_ladder`, `k_exp`, `k_ladder10`, `k_ladder0913` | K(t) under the main ladder and the sensitivity ladders |
| `tx_from`, `tx_to` | transaction sender and target |

## model/lp_positions.csv

One row per (position, state). `pos` — position key (`v3:<NFT id>`, `own:<pool>:<owner>:<ticks>`, `v4:<NFT id>`;
`npm?:<tx hash>` — an empty v3 position whose NFT id is not known); `version` (`v3`/`v4`), `pool_id`, `pair`,
`tick_lower`, `tick_upper`; `unpriced` — true if the other token of the pool has no price (the money side is then
not valued); `state` — `snap` (block 26,443,612), `t1` (26,445,519), `end` (26,476,573, the end of window B); `liquidity`; `owner`, `entity`;
`wgnk` — WGNK in the position incl. owed tokens and fees; `money_token`, `money_amount`, `money_usd` — the other side.

## model/checks_reconciliation.json

Reconciliation figures of the model run: `supply_snap`, `supply_end` (WGNK supply from the transfer log against the
contract's `totalSupply`), `lp_vs_pool_snap`, `lp_vs_pm_snap`, `lp_vs_pool_all_states` (liquidity positions against the
token balances of the pools), `honest_vs_supply`, `lp_liquidity_mismatch`, `unknown_owner_positions`,
`unpriced_positions`, `txs_scanned`. Three keys concern the pre-hack price: `p0_check` and `p0_v3_part` are the price
over the Uniswap v3 pools only — the p0 of v0.1 and v0.2, kept for comparison; `p0_all_pools` (v0.3) is the p0 the
calculation uses.

## model/summary_three_options.json

`p0` — the pre-hack price, USD per WGNK. Since v0.3 the model computes it from the raw trades (`exploit_model.p0_vwap`):
the volume-weighted average price of every WGNK swap in the 24 hours before the attack-start block — Uniswap v3 swaps from
`data/raw/db/swaps.parquet`, Uniswap v4 swaps from `data/raw/eth/v4_swaps_before_attack.json.gz`, an ETH amount valued at
the Chainlink ETH/USD price of the block of the swap; a pool whose other token has no price is left out. v0.1 and v0.2
took the value from `data/raw/meta.json`, where it covers two Uniswap v3 pools only. `p0_detail` (v0.3): `swaps`, `usd`,
`wgnk` (number of swaps and the two volumes; `p0` = `usd` / `wgnk`), `window_ts` (Unix seconds), `v3` and `v4` (the same
per Uniswap version, with `vwap`; in `v4` also `pools_with_swaps` and `swaps_in_unpriced_pools`), `p0_v02` (the price
published in v0.1 and v0.2).

`variants.<v>`: `recipients`, `totals` (per currency), `reserve`, `gnk_need`, `gnk_in_escrow`, `gnk_in_flight`, `eth_need`,
`eth_gap`, `gnk_gap`, `cost_usd` (protocol top-up), `cost_share_pool`, `sensitivity_eth`, and the delivery operations
counted in the top-up:

| Key | Meaning |
|---|---|
| `n_eth` | ETH transfers to payees |
| `n_token_transfers` | USDT, USDC and DAI transfers to payees |
| `n_wgnk_v2_transfers` | (v0.3) WGNK v2 transfers: one per payee with a WGNK v2 amount |
| `n_native_gnk_transfers` | (v0.3) native GNK transfers on Gonka: payees of WGNK burned before the attack plus the paid senders of bridge requests never minted |
| `n_swaps` | (v0.3) swaps of returned ETH into stablecoins: one per stablecoin with a non-zero need (payouts plus bridge reserve); v0.1 and v0.2 always counted three |
| `gas_eth`, `gas_usd` | estimated Ethereum gas of these operations: 21,000 gas per ETH transfer, 60,000 per token transfer (stablecoins, since v0.3 also WGNK v2, and the two transfers that restore the bridge reserve), 350,000 per swap, at the gas price and the ETH price of `data/raw/return.json`; `gas_eth` is part of `eth_need` |
| `gonka_fee_total_gnk` | (v0.3) Gonka network fee of the native GNK transfers: 0.001 GNK each, the fee the attacker's return transactions paid (`return.json`, `fee_ngonka`); part of `gnk_need` and `gnk_gap` |

Since v0.3 `variants.<v>` and `categories` are computed after the rule on contracts among the payees. Two top-level
keys were added (v0.3):

`contract_rule` — what the rule did with the amounts of the contracts (in v0.4 the rule of METHODOLOGY §5b; the key
`by_reason` is new, the key `not_paid_by_reason` is absent):

| Key | Meaning |
|---|---|
| `contracts` | number of contracts with a decision that have an amount of their own in the model (33 in v0.4; a contract that is in the register only because it receives another contract's amount is not counted) |
| `by_decision.<decision>` | per decision (v0.4: `pay_contract`, `pay_beneficiaries`; there is no `not_paid` entry): `contracts` and `vN_gnk`, `vN_usdt`, `vN_usdc`, `vN_eth` — what the formula gives these contracts under option N, before the rule |
| `by_reason.<reason>` | (v0.4) the same per reason of `registers/contract_payee_notes.csv` (`wallet`, `holder_of_record`, `ledger_pool_shares`, `ledger_offers`, `ledger_accounts`, `wrapped_token_holders`): `contracts`, `decision` and the amounts `vN_gnk`, `vN_usdt`, `vN_usdc`, `vN_eth` |
| `unassigned` | `vN_unassigned_<currency>`: the part of the amounts of `pay_beneficiaries` contracts that the listed shares do not cover (only non-zero entries are listed). In v0.4: `vN_unassigned_gnk` is the WGNK not issued, row by row in `registers/contract_amounts_not_issued.csv`; `vN_unassigned_usdt` and `vN_unassigned_eth` are money that is not paid — the money of the row of one bridge (the holders of a wrapped token carry the WGNK part only) and a fraction of a cent of the pool's USDT that falls to the share of its factory |
| `beneficiaries` | the addresses that receive the amount of a `pay_beneficiaries` contract |
| `conservation_max_diff` | the rule only moves amounts or leaves them unissued: for every option and currency, the total before the rule minus the total after it minus the amounts that go to nobody (`unassigned`; in v0.3 also `not_paid`); the largest absolute difference. `verify/run.py` fails if it exceeds 1e-6 |

The key `not_paid_by_reason` of v0.3 (the unpaid contracts per reason `other_network`, `protocol_service`,
`not_confirmed`) is absent in v0.4: no contract has the decision `not_paid`.

`before_contract_rule.<v>` (v = `v1`, `v2`, `v3`): `recipients` and `cost_usd` (the protocol top-up) as they would be
without the rule. The self-audit figure “the price of the rule one address is one person” compares both sides before the
contract rule and takes its “one address” side from here.

Other top-level keys: `windows` (swap counts and volumes for A, B and each ladder step); `gradient` (ladder boundaries);
`categories` (per option and category); `checks` (the checks of the formula are run on the owners before the contract
rule, the check of the split by address after it); `counts`; `bridge_in_flight`; `escrow_gnk_now`; `k_pool`.

## model/critique.json and model/critique/*.csv

`checks.<id>`: one object per self-audit check — the figures quoted in `CRITIQUE.md`. CSV files list the addresses behind
each figure: `plain_transfer_pairs.csv` (address pairs linked by plain WGNK transfers, the money found between them and
whether v0.1 would have merged the pair), `plain_transfer_links_not_applied.csv` (every address of a group v0.1 would
have formed: payouts under “one address” and under the old grouping, per option and currency),
`address_groups.csv` (owners with more than one address — the pool + creator pairs), `profit_kept.csv`,
`top_recipients.csv`, `pending_burns_after_attack.csv`, `bridge_requests_not_minted.csv`, `untracked_token_trades.csv`,
`contract_payees.csv` (described below).

Added in v0.3: the checks `proceeds_returned` and `unattributed_money` with the two tables below, and two keys of the
check `p0` — `p0_two_v3_pools` (the price of v0.1 and v0.2) and `alternatives_basis` (a note: the prices under other
windows in `alternatives` are still computed as in v0.2, from `data/raw/extra.json`, not from all pools).

Also added in v0.3: the check `contract_payees` — the same content as `contract_rule` of
`model/summary_three_options.json` (keys above; in v0.4: `contracts`, `by_decision`, `by_reason`, `unassigned`,
`beneficiaries`, `conservation_max_diff`) — and the key `basis` of the check `one_address_principle`: a note that both
sides of that comparison (one address is one person against the grouping of v0.1) are taken before the contract rule;
its `top_up_one_address_usd` and `recipients_one_address` are therefore the figures of `before_contract_rule`, not of
`variants`.

`contract_payees.csv` — the table for readers: one row per contract of `registers/contract_payee_notes.csv` (35 rows in
v0.4), sorted by amount: the decision, what the formula gives the contract and where the amount goes. Since v0.3 it is
written by `tools/build_outputs.py` (in v0.2 by `tools/check_payee_addresses.py`, which now only reads it); the v0.2
columns `category` and `tokens_can_be_moved` are gone. The parts that are not issued are in
`registers/contract_amounts_not_issued.csv`.

| Column | Meaning |
|---|---|
| `payee_eth_address` | the contract |
| `payee_address_kind` | kind of the address as in the detailed register (`contract: …`) |
| `what_it_is`, `published_code`, `decision`, `reason`, `note`, `evidence`, `basis` | copied from `registers/contract_payee_notes.csv` |
| `paid_to` | where the amount goes: the contract itself (`pay_contract`), or the addresses that receive it, `;`-separated (`pay_beneficiaries`) |
| `vN_wgnk_v2`, `vN_usdt`, `vN_usdc`, `vN_eth` | the amount the formula gives the contract under option N (N = 1, 2, 3), before the rule: the GNK-equivalent amount, which would be paid as WGNK v2, and money. For `pay_contract` this is what the contract is paid; with `pay_beneficiaries` the register pays the contract nothing, and the amount, less the part not issued, is in the rows of the addresses of `paid_to`. For a contract that is in the register only because it receives another contract's amount — what it receives |

`proceeds_returned.csv` (v0.3) — one row per payment by which the receiver of a plain WGNK transfer paid the sender back
no more than it had received for selling WGNK. The calculation does not count such a payment (one address is one
person; money is taken only from the transactions of the data set — trades and liquidity operations in WGNK pools); the table shows what would change
if it did. Money between addresses is known only for the addresses of `data/raw/eth/otc_history.json.gz`. In
`critique.json`: `payments`, `pairs`, `exact_return_of_proceeds`, `pairs_with_a_payout`, `payout_less_if_counted` (per
option), `addresses_with_a_payout`.

| Column | Meaning |
|---|---|
| `wgnk_sender`, `wgnk_receiver` | the pair: who sent WGNK by plain transfer and who received it |
| `same_owner_in_model` | true if the model already treats the two as one owner (a private pool and its creator) |
| `wgnk_sent`, `first_transfer_block` | WGNK sent from the sender to the receiver up to the return payment; block of the first transfer |
| `token`, `receiver_sold_for` | currency of the return payment; what the receiver got in that currency for WGNK sold between the first transfer and the return |
| `returned`, `return_tx`, `return_block` | the payment from the receiver to the sender: amount in `token`, transaction, block |
| `return_equals_proceeds` | true if the returned amount equals the proceeds of one sale or of all of them |
| `vN_payout_of_sender_in_token` | the sender's payout in that currency under option N |
| `vN_payout_less_if_counted` | by how much that payout would be lower if the return were counted (not applied) |

`unattributed_money.csv` (v0.3) — money conservation per transaction: one row per (transaction, address) where the
address's money changed by at least 0.01 USD, its WGNK changed by less than 1 WGNK, it has no row in `model/tx_deltas_windows.csv`
and no rule of the model used it (pools, routers, block fee recipients and other known infrastructure are skipped). The
changes are recomputed from the receipts independently of the model. Most rows are expected — fees of swap services,
profit of bot operators, intermediate addresses of a route: a party to a trade is the address whose WGNK changed. In
`critique.json`: `cases`, `txs`, `addresses`, `by_kind`, `lp_sender_or_nft_recipient_without_row` (the strict condition:
must be 0), `lp_cases`, `addresses_in_register`, `addresses_with_a_payout`. Rebuilt by `tools/audit_unattributed_money.py`.

| Column | Meaning |
|---|---|
| `tx_hash`, `block`, `window` | transaction, block number, `A` (up to the warning) or `B` (after) |
| `is_lp_tx` | the transaction contains a liquidity operation on a WGNK pool |
| `address` | the address whose money change is recorded to nobody |
| `role` | `tx_sender`, `nft_recipient` (received a liquidity position NFT in the transaction) or `other` |
| `kind` | `only received money`, `money in both directions`, `moved tokens outside the currency list`, `transaction sender, only paid`, `other payer`, or `liquidity operation: sender or NFT recipient without a row` (the strict condition; no such row in v0.3) |
| `d_usd` | net money change in USD (negative = paid) |
| `tokens` | JSON: net change per currency, in tokens |

## model/payee_address_check.json

Result of `tools/check_payee_addresses.py`, the re-check of every payee address and of the form of payout:
`payees_paid_in_any_option`; `address_format` (malformed addresses, checksum mismatches, duplicates, attacker addresses
paid — all must be 0); `wallet_balance_at_snapshot` (the wallet WGNK of every row recomputed from the raw transfer log;
`largest_difference_wgnk`); `wgnk_v2_basis` (`without_wgnk_at_snapshot` — payees with a WGNK v2 amount and no WGNK in
the wallet, in a liquidity position or, since v0.3, held for them by a contract — `via_contract_wgnk`; `lp_wgnk_not_position_owner`);
`payout_form.<v>` (recipients and exact totals of WGNK v2 and native GNK); `requests_in_flight`;
`never_sent_a_transaction`; `problems` (an empty list if every check passed) and `address_kind`:

| Key of `address_kind` | Meaning |
|---|---|
| `read_at_block`, `read_at_utc` | the block and time `data/raw/eth/payee_code.json.gz` was read at (v0.4: block 26,642,113, 16 Dec 2026) |
| `by_kind` | payees paid in any option, per `payee_address_kind` |
| `key_addresses_that_got_a_7702_delegation_since_19_nov`, `delegated_7702` | payees that were plain key addresses on 19 Nov 2026 and have an EIP-7702 delegation now; all paid key addresses with such a delegation and their WGNK v2 per option |
| `contracts` | contracts paid in any option (30 in v0.4); since v0.3 each of them has the decision `pay_contract` |
| `contracts_in_the_register` | (since v0.3) rows of `registers/contract_payee_notes.csv`: every contract with a decision (35 in v0.4) |
| `contracts_by_decision` | (since v0.3) per decision: `contracts` and `vN_wgnk_v2`, `vN_usdt`, `vN_eth` — the amounts of `model/critique/contract_payees.csv`, i.e. what the formula gives these contracts; a contract that is also a beneficiary of another contract is left out |
| `contracts_by_reason` | (v0.4) the same contracts per reason of `registers/contract_payee_notes.csv`: `contracts`, `decision`, `vN_wgnk_v2`, `v3_usdt` |
| `wgnk_not_issued` | (v0.4) the parts of `registers/contract_amounts_not_issued.csv`: `rows`, `wgnk` (the total) and `by_contract` (the total per contract). The tool fails if, for a contract, they do not equal what the shares of `registers/contract_beneficiaries.csv` leave over |
| `contracts_not_paid_by_reason` | (v0.3) the contracts with the decision `not_paid`, per reason. Empty (`{}`) in v0.4: there is no such contract |
| `contracts_wgnk_v2`, `contracts_usdt`, `contracts_eth` | per option: what the paid contracts receive in the register |

Since v0.4 the tool also checks every share of `registers/contract_beneficiaries.csv` against the raw data
(`data/raw/eth/contract_evidence.json.gz`, `data/raw/bridges/bridged_wgnk.json.gz`) — the net positions of the pool,
the makers of the market's sell offers, the accounts of the fee vault, the key-address holders of the wrapped tokens —
and lists every mismatch in `problems`. The key `contracts_by_whether_tokens_can_be_moved` of v0.2 no longer exists.

## data/raw — inputs of the calculation

| File | Content | Source |
|---|---|---|
| `meta.json` | run parameters: the blocks of the snapshot, of the warning, of the first data collection and of the end of window B; `p0_vwap24h`, `p0_swaps`, `p0_usd`, `p0_wgnk`, `p0_window` — the pre-hack price as published in v0.1 and v0.2 (two Uniswap v3 pools). The file is unchanged in v0.3 and these fields are kept for comparison: the model now computes p0 itself (see `model/summary_three_options.json`), and `verify/run.py` checks that the Uniswap v3 part of the new price equals them | Uniswap swap log |
| `return.json` | verification of the return (the attacker's ETH transaction and GNK transactions, the contributions by which the other 99,599 GNK came back to the community pool, Safe owners), community pool, ETH price and gas at the first data collection, cut-off blocks, option-2 ladder. `statement_block` is block 26,451,248 (19 Nov 2026 19:33:11 UTC): the time of a statement on X by a member of the project team; the calculation does not use it | Ethereum RPC, Etherscan, Gonka LCD |
| `extra.json` | alternative pre-hack prices (VWAP 1 h … 30 d, last trade; computed as in v0.2, from the database table of the four tracked WGNK/USDT pools — the Uniswap v4 WGNK/ETH pool is not among them), swaps recorded in the first blocks after the first data collection (the record of the first check) | Uniswap swap log |
| `eth/wgnk_transfers.parquet` | `block_number`, `time`, `tx_hash`, `log_index`, `tx_index`, `from_addr`, `to_addr`, `value_raw` (integer string, 9 decimals), `value_wgnk`; the zero address is mint/burn | Etherscan `getLogs` on the WGNK contract |
| `eth/post_txs.json.gz`, `post_receipts.json.gz`, `post_internal.json.gz` | keyed by transaction hash: `from`, `to`, `value` (hex wei), `blockNumber`; receipt `status` and `logs[]`; internal ETH transfers `from`, `to`, `value`, `isError` (v0.2: internal transfers for every one of the 3,040 transactions, v0.1 had 1,309; v0.3: 3,045 transactions — three with a Uniswap v4 swap of a WGNK pool and no WGNK transfer were appended at the end of the three files) | `eth_getTransactionByHash`, `eth_getTransactionReceipt`, Etherscan `txlistinternal`; the three transactions of v0.3: `tools/collect_v4_swaps.py`, `tools/collect_internal.py` |
| `eth/block_ts.json.gz`, `eth_usd.json.gz` | block timestamps (v0.3: one block added); ETH/USD per 25-block bucket (Chainlink) | `eth_getBlockByNumber`; Chainlink feed via archive `eth_call` |
| `eth/block_miner.json.gz` | fee recipient (`miner`) of every block of the data set (v0.2; v0.3: one block added) | `eth_getBlockByNumber` on a public node (`tools/collect_block_miners.py`) |
| `eth/v4_swap_events.json.gz` | (v0.3) reference list of Uniswap v4 events of the pools that hold WGNK, from the attack start to the end of window B, read from the PoolManager logs independently of WGNK transfers: 25 pools, 445 `Swap` events in 375 transactions; keys below | `eth_getLogs` on a public node (`tools/collect_v4_swaps.py`) |
| `eth/v4_swaps_before_attack.json.gz` | (v0.3) Uniswap v4 `Swap` events of the same pools in the 24 hours before the attack, with the ETH price of each block — the Uniswap v4 part of p0: 67 events, all of one WGNK/ETH pool; keys below | `eth_getLogs` and `eth_call` of the Chainlink feed on public nodes (`tools/collect_p0_v4_swaps.py`) |
| `eth/wgnk_mint_events.json.gz` | every WGNK mint event since deployment with its bridge request id (v0.2) | Etherscan `getLogs` by topic (`tools/collect_mint_events.py`) |
| `eth/lp_extra.json.gz`, `lp_fees.json.gz`, `v4_extra.json.gz`, `v4_modify.parquet` | Uniswap v3 position NFT events and owners, pool `slot0` and balances at the three blocks; owed tokens and uncollected fees; v4 pools, position owners and ModifyLiquidity events | `eth_call`, `getLogs` |
| `eth/forensics.json.gz` | the attacker's transactions, decoded bridge calls, bridge reserves and WGNK supply at key blocks | Etherscan, Ethereum RPC |
| `eth/twins.json.gz`, `twins_bridge_check.json.gz` | per address: account kind, a sample outgoing tx, the Gonka address derived from the same public key; validation of the derivation against the bridge's own records | signature recovery; Gonka LCD |
| `eth/payee_code.json.gz` | per payee paid in any option and, since v0.3, per contract with a decision and per address that receives a contract's amount: size and first bytes of the code at the address and, for contracts, the answers to a few read-only probes. Read again for v0.4 on 16 Dec 2026, block 26,642,113: 1,036 addresses (v0.3: 11 Dec 2026, block 26,606,439; v0.2: 9 Dec 2026). Used for `payee_address_kind`. Keys: `read_at_block`, `block_time_utc`, `method`, `addresses` (address → `code_bytes`, `code_head`, `probes`) | `eth_getCode`, `eth_call` on public nodes (`tools/collect_payee_code.py`) |
| `eth/contract_evidence.json.gz` | (since v0.3) what stands behind every contract of `registers/contract_payee_notes.csv` — the evidence the decisions rest on. Read again for v0.4 on 16 Dec 2026 (block 26,642,168; v0.3: 11 Dec 2026, block 26,606,435): code at the snapshot and now, names of the published source code, who controls the contract, code of the addresses that receive a contract's amount, and the contracts' own books at the snapshot block — the holders of a pool's liquidity-share token and, new in v0.4, of its liquidity-debt token, the offers of the market, the accounts of the fee vault; keys below | `eth_getCode`, `eth_getStorageAt`, `eth_call`, `eth_getLogs` on public nodes; Sourcify for the names of published source code (`tools/collect_contract_evidence.py`) |
| `bridges/bridged_wgnk.json.gz` | (v0.4) who held the WGNK that two token bridges of other networks kept on Ethereum at the snapshot: the bridges' own accounting on Ethereum, and the supply and every holder of their wrapped WGNK on Arbitrum and HyperEVM at the snapshot time (Arbitrum block 525,393,119; HyperEVM block 51,614,095), with the Uniswap v4 pool and its liquidity position on Arbitrum; for Solana the present state of the wrapped token and its accounts. The shares of the bridges in `registers/contract_beneficiaries.csv` are derived from it by hand and checked by `tools/check_payee_addresses.py`; the calculation does not read it; keys below | `eth_call`, `eth_getCode`, `eth_getLogs` on nodes that serve historic state (Ethereum, Arbitrum, HyperEVM) and a Solana node (`tools/collect_bridged_wgnk.py`) |
| `eth/balances_end.json.gz` | USDT and USDC balances of every participant at the end of window B (block 26,476,573) | `eth_call balanceOf` |
| `eth/otc_history.json.gz` | USDT/USDC/DAI/WETH/ETH history of the addresses linked by plain WGNK transfers (used by the self-audit only) | Etherscan `txlist`, `txlistinternal`, `tokentx` |
| `db/swaps.parquet`, `lp_events.parquet`, `pools.parquet`, `bridge_events.parquet` | swap, liquidity and bridge mint/burn events of the tracked pools and of the bridge contract; the Uniswap v3 part of p0 is computed from `swaps.parquet` | Uniswap and bridge logs (Etherscan) |
| `db/bridge_requests_status.parquet` | `MsgRequestBridgeMint` messages on Gonka with the transaction success flag | Gonka LCD |
| `db/swaps_after_freeze.parquet` | swaps recorded in the first blocks after the first data collection (empty at collection time; the record of the first check, not read again) | Uniswap swap log |
| `gonka/gonka.json.gz` | threshold-signing status of every mint and of the attacker's withdrawals, bridge transactions, epoch keys, the attacker's GNK trail, escrow balance | Gonka LCD nodes and explorer |
| `gonka/bridge_request_ids.json.gz` | bridge request id of every `MsgRequestBridgeMint` transaction (v0.2) | Gonka node, transaction events (`tools/collect_bridge_request_ids.py`); 183 ids cross-checked with an independent indexer |
| `gonka/reserve_holders.json.gz` | holders of wrapped USDT/USDC on Gonka before the attack and now | CW20 smart queries |

Keys of `eth/v4_swap_events.json.gz` (v0.3):

| Key | Meaning |
|---|---|
| `source`, `blocks`, `topics` | the node and contract queried; first and last block; the event signatures (`initialize`, `swap`, `modify_liquidity`, `donate`, `v3_collect_protocol`) |
| `pools_source`, `pools_initialize` | how the list of pools was built; one record per `Initialize` event with WGNK as one of the two currencies: `pool_id`, `block`, `currency0`, `currency1` |
| `swap` | one record per `Swap` event of those pools: `block`, `tx_hash`, `log_index`, `pool_id`, `sender`, `amount0`, `amount1` (signed integers in base units of `currency0` / `currency1`, as strings) |
| `donate` | `Donate` events of the same pools (there were none) |
| `modify_liquidity_txs` | hashes of the transactions with a `ModifyLiquidity` event of those pools — a cross-check of `v4_modify.parquet` |
| `v3_collect_protocol`, `v3_collect_protocol_note` | for reference only: Uniswap's protocol-fee collections from the two Uniswap v3 pools (20 events in 14 transactions: `block`, `tx_hash`, `log_index`, `pool`, `amount0`, `amount1`). No WGNK moves in them; the transactions are not part of the data set and change no payout |

`verify/run.py` fails if a transaction of `swap`, `donate` or `modify_liquidity_txs` is missing from `post_receipts`, or if
the `Swap` events of these pools in the receipts are not exactly the `swap` list.

Keys of `eth/v4_swaps_before_attack.json.gz` (v0.3): `source`, `window_ts` (start and end of the 24 hours, Unix seconds),
`blocks_scanned`, `pools_queried` (number of pools), `eth_usd_source`, `swaps` — one record per event: `block`, `ts`,
`tx_hash`, `log_index`, `pool_id`, `amount0`, `amount1` (as above), `eth_usd` (the Chainlink ETH/USD answer at the block of
the swap; present for pools paired with ETH).

Keys of `eth/contract_evidence.json.gz` (since v0.3; `debt_token`, `other_tokens_supply_at_snapshot` and `ledgers` are
new in v0.4):

| Key | Meaning |
|---|---|
| `snapshot_block`, `read_at_block`, `collected_utc` | the snapshot block; the block the present state was read at (26,642,168 in v0.4); the time of collection |
| `method`, `nodes` | the calls used; the public nodes queried (`history_and_logs` — state at the snapshot block and logs; `now` — two independent nodes for the present state) |
| `contracts.<address>` | one record per row of `contract_payee_notes.csv`: `code_bytes_at_snapshot`, `code_bytes_now` (size of the code at the address at the two blocks); `published_source` (`name` of the verified source code and `match` as Sourcify reports them; `status` — `not published (HTTP 404)` where Sourcify has no source; `error` where there was no answer); `eip1967` (`implementation`, `beacon`, `admin` — the EIP-1967 storage slots, null if empty) and `eip1967_at_snapshot` (the same slots at the snapshot block); `implementation` (the contract behind a proxy: from the EIP-1967 slot, from the beacon, or from the code of a minimal proxy) and `implementation_source` (as `published_source`, for the implementation; null if there is none); `owner` and `owner_at_snapshot` (the answer of `owner()` now and at the snapshot block, null if none); for a Safe also `safe_owners` and `safe_threshold` (`getOwners()`, `getThreshold()`) |
| `share_tokens.<pool>` | for the pool whose amount is split by its own books: `token` (the liquidity-share token) and `what`; `holders_at_snapshot` (address → balance in base units, as strings), rebuilt from the token's `Transfer` events (`first_event_block`, `transfer_events_to_snapshot`); `sum_of_holders` and `total_supply_at_snapshot` (`totalSupply()` at the snapshot block) — the two are equal when the list of holders is complete. New in v0.4: `debt_token` — the same keys for the pool's liquidity-debt token (the split is by the net position: share token minus debt token); `other_tokens_supply_at_snapshot` — the supply of the pool's four other accounting tokens (`DEPOSIT_X`, `DEPOSIT_Y`, `BORROW_X`, `BORROW_Y`) at the snapshot block, all zero |
| `ledgers.market_offers` | (v0.4) the order-book market's own list of offers at the snapshot block: `contract`, `count`, `offers` (offer id → `maker`, `sells`, `escrow`, `remaining`, `proceeds`, `quote`, `status`; amounts in base units), `wgnk_balance` (the contract's WGNK) and `wgnk_in_escrow_of_sell_offers` — the two are equal when the sell offers account for the whole balance |
| `ledgers.fee_vault_accounts` | (v0.4) the fee vault's own books at the snapshot block: `contract`, `accounts` (account → WGNK booked to it, `getBalance(WGNK, account)`, base units), `sum_of_accounts`, `allocatedFees` (the vault's own total for WGNK) and `wgnk_balance` — the three are equal when the accounts read are all the accounts |
| `beneficiaries.<address>` | for every address of `contract_beneficiaries.csv` and every holder of a share token: `code_bytes_at_snapshot`, `code_bytes_now`, `transactions_sent_now` (a key address has no code — or only an EIP-7702 delegation pointer of 23 bytes — and has sent transactions) |

What a contract does with a token that arrives by a plain transfer cannot be read by a script: that part of each note
was written by hand from the published source code and from the WGNK transfer history
(`eth/wgnk_transfers.parquet`).

Keys of `bridges/bridged_wgnk.json.gz` (v0.4). Amounts are integers in base units, as strings: 9 decimals on Ethereum,
Arbitrum and HyperEVM, 8 decimals for the Wormhole counter and on Solana.

| Key | Meaning |
|---|---|
| `snapshot_block_ethereum`, `snapshot_time`, `collected_utc`, `method` | the snapshot block on Ethereum and its time (Unix seconds); the time of collection; the calls used |
| `ethereum.wormhole` | the Wormhole Token Bridge on Ethereum at the snapshot block (`ethereum.snapshot_block`, `ethereum.snapshot_time`): `bridge` (its address), `wgnk_balance_units`, `outstandingBridged_8_decimals` (the bridge's own counter of WGNK sent to other networks) |
| `ethereum.debridge` | the deBridge gate on Ethereum at the snapshot block: `gate` (its address), `wgnk_balance_units`, `debridge_id` and `token_in_record` (the gate's record for WGNK), `locked_balance_units` (what backs the wrapped token), `collected_fees_units`, `withdrawn_fees_units` |
| `arbitrum` | the wrapped WGNK of the Wormhole Token Bridge on Arbitrum: `network`, `wrapped_token`, `decimals`, `block_at_snapshot_time` (the last block not later than the snapshot time), `token_first_block`, `transfer_events`, `total_supply_units`, `sum_of_holders_units` (equal to the supply when the list is complete) and `holders[]`: `address`, `units` (rebuilt from `Transfer` events), `balance_of_at_block` (the same read by `balanceOf`), `kind_on_arbitrum`, `kind_on_ethereum_now` (key address, key address with EIP-7702 delegation, or contract), `transactions_sent_on_ethereum` |
| `arbitrum.uniswap_v4` | for the Uniswap v4 PoolManager among the holders: `pool_manager`, `position_manager`, `token_balance_units` (the wrapped WGNK it holds), `protocol_fees_accrued_units`, and `pools[]` — every pool with the token: `pool_id`, `currency0`, `currency1`, `fee`, `tick_spacing`, `hooks`, `initialized_block`, and `positions[]`: `nft_id`, `liquidity`, `tick_lower`, `tick_upper`, `salt`, `sender`, `events`, `owner_at_block` (the owner of the position NFT at that block), `owner_kind_on_arbitrum`, `owner_kind_on_ethereum_now` |
| `hyperevm` | the wrapped WGNK of deBridge on HyperEVM, in the same shape as `arbitrum` without `uniswap_v4` (the kind of a holder there is `kind_on_hyperevm`); also `gate` and `debridge_id` |
| `solana` | the wrapped WGNK of the Wormhole Token Bridge on Solana, **present state**: `network`, `wrapped_mint`, `mint_authority`, `decimals`, `supply_units_now`, `sum_of_accounts_units_now` and `accounts[]`: `token_account`, `owner`, `owner_program`, `units_now`, `transactions_read`, `last_transaction_time`, `transactions_after_snapshot_time` (0 for every account read) |

`data/sources/` holds the timeline of publications about the hack (how the time of the official warning was established);
the files added in v0.4 are described below.

## Added and changed in v0.4 by the corrections C-28 … C-33

New files:

- `data/raw/gonka/bridge_upgrade_v0217.json` — the bridge records that the Gonka upgrade v0.2.17 (governance proposal
  124, height 7,585,000) completes: the WGNK burns made before the attack whose GNK the bridge had not
  delivered (`records`: `id`, `epoch`, `ethereum_block`, `receipt_index`, `owner`, `amount_ngonka`, `status`);
  `total_ngonka`; `escrow_paid_out_ngonka` — what the bridge pays from its escrow; `status` — `provisional` (from the
  upgrade code) or `on-chain` (re-read after execution, with `upgrade_block_time_utc`, `escrow_before_upgrade`,
  `escrow_after_upgrade` and `voided_records` — the statuses read for the 72 + 9 records the upgrade voids,
  which must all be `BRIDGE_VOIDED`). Input of the calculation: these burns stay in the snapshot amount and are deducted as GNK
  already delivered by the bridge. Written by `tools/collect_bridge_upgrade.py`.
- `registers/gnk_returned_to_pool.csv` — every payment into the Gonka community pool that returned the GNK taken from
  the bridge escrow: `gonka_height`, `time_utc`, `depositor_gonka_address`, `depositor` (address of the attacker /
  address that had received GNK from the attacker), `gnk`, `ngonka`, `message`, `tx_hash`. 20 rows;
  written by `tools/build_outputs.py` from `data/raw/return.json`.
- `data/sources/facts_v0.4.json` — facts the texts quote that are not in the model summary: `anchors` (blocks with
  times), `corrections` (codes of the corrections), `facts` (name → value), `sources` (name → where the value comes
  from). Built by `tools/build_facts.py`; nothing is typed in.
- `data/sources/time_anchors.csv` — the blocks the rules name: `id`, `block`, `time_utc`, `unix`, `hash`, `what`, `source`.
- `data/sources/research_facts_v0.4.json` — numbers of the research of 13–16 Dec 2026 that the package does not
  compute, each with `value`, `source` (the research note it comes from: its date and what was read), `key` (what the
  value is in that note), `network_read_at` and, where it applies, `computed_on`.
- `data/sources/redirect_tx_facts.json` — sender, target and call data of transactions with WGNK transfers made before
  the attack that the data set does not hold (tx hash → `from`, `to`, `input`); used to tell a direct transfer for the
  rule on the change of the delivery address. `tools/build_facts.py` also reads the form's own reading of such
  transactions, `redirect_form/tools/tx_facts.json` (two nodes, equal answers required), so every pair it counts has a
  known sender and call.

Changes in existing files:

- `registers/register_detailed.csv`: new last column `bridge_delivered_gnk` — term G of the formula: GNK the bridge
  itself delivered to the owner (a burn it completed after the attack started; since the upgrade v0.2.17 also the
  pre-attack burns it had left pending). `gnk_native_gonka_address` is filled only for a pre-attack burn the bridge
  has not completed (none after the upgrade), and the columns `*_gnk_native` are zero for the same reason.
- `registers/parameters_and_totals.csv`: new rows — `data_freeze_block_first_collection`, `window_B_end_time_utc`,
  `window_B_end_block_hash`, `window_B_end_note`, `eth_usd_at_calculation_note`, `bridge_reserve_snapshot_block`,
  `bridge_reserve_snapshot_time_utc`, `bridge_reserve_snapshot_note`, `bridge_reserve_usdt`, `bridge_reserve_usdc`,
  `bridge_reserve_holders_on_gonka`, `vN_reserve_owed_to_community_sale_contract_usdt`,
  `vN_protocol_top_up_usd_excluding_community_sale` (negative = a remainder; for information only) with its note,
  `bridge_upgrade_*`, `bridge_escrow_gnk_at_first_collection`, `bridge_escrow_gnk_after_upgrade`,
  `gnk_taken_from_bridge_escrow`, `gnk_returned_*`, `gnk_not_returned`, `payout_threshold_usd`,
  `payout_threshold_gnk_part_at_p0`, `in_flight_recipients`, `in_flight_senders_below_threshold`.
  `last_block_window_B_T2` is the end of window B (block 26,476,573); `data_freeze_time_utc` stays as the time of the
  first data collection.
- `registers/contract_amounts_not_issued.csv`: 3 more rows — the balance of each of the two Uniswap v3
  pools and of the Uniswap v4 PoolManager above its positions at the snapshot (`part` contains "above its positions").
- `registers/changes_vs_v0.3.csv`: compares payouts — the amount of a paid row; a computed amount below the payout
  threshold counts as zero on both sides. `corrections` may hold two codes separated by a comma.
- `registers/bridge_requests_in_flight.csv`, `payout_form`: a sender whose total is below the payout threshold
  (0.01 USD at the pre-hack price, per sender) is marked as not paid.
- `registers/bridge_reserve_holders_gonka.csv`: the column `note` describes the kind of the account only; no address
  is linked to a person or an organisation.
- `data/raw/meta.json`: `s_end_block` / `s_end_time` — the end of window B; new `first_collection_block`,
  `first_collection_time`, `window_b_end_ts`, `window_b_end_hash`, `window_b_extension` (what was read and when);
  `freeze_ts` is the first data collection.
- `data/raw/return.json`: 18 more records in `gnk_txs`; `community_pool.now` and
  `distribution_balance.now` carry `height` and `read_at_utc` (the values of the first collection are kept under
  `at_first_collection_2026_11_23`); `gnk_return_recollection`; `gradient_blocks` are the blocks of the ladder of
  option 2, with `gradient_blocks_note`.
- `data/raw/eth/forensics.json.gz`, `reserves`: two more blocks — the snapshot of the bridge reserve (block 26,443,609)
  and the end of window B.
- `data/raw/eth/lp_extra.json.gz`, `lp_fees.json.gz`, `v4_extra.json.gz` (tag `end`), `balances_end.json.gz`: read at
  the end of window B (block 26,476,573).
- `data/raw/eth/v4_swap_events.json.gz`: `blocks` runs from the attack start to the end of window B.
- `data/raw/eth/otc_history.json.gz`: `added` — the addresses of plain WGNK transfers in the blocks added for the end
  of window B.
- `data/raw/db/swaps_after_freeze.parquet` and `data/raw/extra.json` are the record of the first check (swaps seen in
  the first blocks after the first data collection) and were not read again.
- `model/summary_three_options.json`: new `t2_hash`, `first_collection_block`, `first_collection_ts`,
  `reserve_snap_block`, `reserve_snap_ts`, `payout_threshold_usd`, `bridge_upgrade`; `t2_ts` is the time of the end of
  window B; `escrow_gnk_now` is the escrow after the upgrade.
- `model/critique.json`: `bridge_in_flight` gets `senders_paid`, `gnk_paid`, `senders_below_threshold`,
  `gnk_below_threshold` (`senders_ge_half_gnk` stays as a statistic); `pending_burns` gets
  `pre_hack_completed_by_upgrade_wgnk` / `_owners`. `after_freeze.swaps` still describes the first check.
- `model/payee_address_check.json`, `wgnk_not_issued`: `rows` and `wgnk` cover all rows; `contract_rule_rows` /
  `contract_rule_wgnk` (the rows of the contract rule) and `uniswap_pools_rows` / `uniswap_pools_wgnk` give the two parts.
- `model/variants.csv`, `model/payees.csv`: new column `g_upgrade` — the part of `g_credited` delivered by the bridge
  for pre-attack burns.

## redirects/ and docs/data/ — the change of the delivery address (v0.4)

The rule, the checks and the signed text are described in `redirect_form/README.md`; the files of `redirects/` also in
`redirects/README.md`. Nothing here is an input of the calculation.

- `redirects/requests.csv` — every accepted request, in the order of acceptance; rows are never changed or removed:
  `request_no`, `accepted_at_utc`, `address_1` (the payee of the register), `address_2` (the delivery address named by
  the request), `evidence_tx` (the transaction in which address 1 itself sent WGNK to address 2, not later than block
  26,476,573), `block_number`, `block_hash` (the block named in the signed text), `signature_1`, `signature_2` (the
  signatures of the two addresses over the same text), `issue_number`. `redirects/requests.jsonl` holds the same rows
  plus `issue_created_at_utc` and `contact_enc` (an optional contact, encrypted).
- `redirects/status.csv` — what the requests mean per address 1, derived from the requests: `address_1`, `state`
  (`redirect` — every request names the same address 2; `not_issued` — the requests name different addresses 2, and
  the payout is not issued), `address_2` (empty when not issued), `request_nos`.
- `docs/data/eligible_pairs.json` — the pairs the form accepts, built from `data/raw/eth/wgnk_transfers.parquet`:
  `boundary_block`, `min_transfer_units`, `token_contract`, `rule`, `note`, `transfer_log`, and `pairs` (address 1 → list
  of `a2`, `a2_kind`, `amount`, `total`, `transfers`, `block`, `time_utc`, `evidence_tx`, `sender_checked` — false where
  the package does not hold the sender of the transaction and the robot reads it from the chain).
- `docs/data/payouts.json` — the payout of every payee per option as exact decimal strings cut from the integer
  base-unit columns of the registers: `assets`, `note`, `source`, `payees` (address → `1`, `2`, `3` with `wgnk_v2`,
  `gnk_native`, `usdt`, `usdc`, `dai`, `eth`, and `kind`).
- `docs/data/messages.json` — the texts of the robot's answers, in English and Russian (key → `en`, `ru`).

## legal/case_law.csv

`pass` (research pass), `id`, `name`, `citation`, `jurisdiction`, `year`, `forum`, `rule_or_holding`, `relevance_to_gonka`,
`quote` (verbatim where the source was opened), `urls`, `verification` (`primary` / `secondary` / `unverified`),
`supports` (hard_cutoff, gradient_or_grace, snapshot_at_hack, net_loss_principle, price_paid_remedy, earlier_cutoff,
later_cutoff, no_duty, contradicts, context).
