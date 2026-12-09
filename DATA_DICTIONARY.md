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
| `gonka_address_status` | for reference only: `derived from signature` / `no outgoing tx - claim needed` / `smart contract - claim needed` (wording kept from v0.1; no claim is needed for a payout to the Ethereum address) |
| `category` | activity up to the warning: holder, holder_sold, holder_traded, buyer, trader_loss, trader_profit, lp, b_only, transfers |
| `optionN_gnk`, `optionN_usdt`, `optionN_usdc`, `optionN_dai`, `optionN_eth` | payout under option N (N = 1, 2, 3); `optionN_gnk` is the GNK-equivalent total, paid in the two forms of the next row (no DAI payout remains in v0.2; the column is kept for compatibility) |
| `optionN_wgnk_v2`, `optionN_gnk_native` | the form of `optionN_gnk`: WGNK v2 to the Ethereum address, and native GNK on Gonka for WGNK burned before the attack and not delivered (METHODOLOGY §5a); the two add up to `optionN_gnk` |
| `payee_address_kind` | what the address is, read from the chain on 9 Dec 2026: `key address`, `key address with EIP-7702 delegation`, or `contract: …` (multisig wallet, smart account, token bridge of another network, has an owner, other) |
| `payee_eth_address_checksum` | the same address in mixed case (EIP-55) |

## registers/option_1_payouts.csv, option_2_payouts.csv, option_3_payouts.csv — one list per option

One row per address **paid under that option**, sorted by value. The three files are cut from the detailed register.

| Column | Meaning |
|---|---|
| `rank` | position by `value_usd` |
| `payee_eth_address`, `payee_eth_address_checksum` | the payee, lower case and EIP-55 |
| `payee_address_kind` | as in the register; a `contract: …` row needs a decision before anything is sent to it |
| `category` | as in the register |
| `wgnk_v2`, `usdt`, `usdc`, `eth` | paid **to the payee's Ethereum address** under this option, whole tokens; WGNK v2 is the token of the relaunched bridge |
| `gnk_native`, `gnk_native_gonka_address` | native GNK paid on Gonka (only for WGNK burned before the attack and not delivered) and the Gonka address the bridge recorded at the burn; empty for everyone else |
| `wgnk_v2_units`, `usdt_units`, `usdc_units`, `eth_wei`, `gnk_native_ngonka` | the same in integer base units, cut down (never rounded up); `wgnk_v2_units` + `gnk_native_ngonka` equals the checked GNK-equivalent total |
| `value_usd` | WGNK v2 and native GNK at p0 plus money (ETH at the price on the calculation date) |

## registers/register_detailed.csv — the register, detailed form

One row per payee address (paid or not) of every owner in the model. In v0.2 an owner is one address (METHODOLOGY §3);
the only owners with two addresses are the three “private pool + its creator” pairs.

| Column | Meaning |
|---|---|
| `payee_eth_address` | the Ethereum address of this row |
| `owner_group` | key of the owner; equals `payee_eth_address` except for a private pool, where it is the pool's creator |
| `group_size` | number of addresses of the owner (1, or 2 for a pool and its creator) |
| `all_addresses` | all addresses of the owner, `;`-separated |
| `gonka_address`, `gonka_address_status`, `gonka_key_already_signed` | for reference only, not payout addresses (see above); the last one is true if this key has already signed a transaction on Gonka |
| `category` | see above (`hacker` for the attacker's addresses) |
| `b0_wallet_wgnk` | WGNK in the wallet at the end of block 26,443,612 |
| `b0_pending_burn_wgnk` | WGNK burned on the bridge before the hack and not yet delivered as GNK |
| `lp_wgnk_before` | WGNK inside liquidity positions at the snapshot (incl. owed tokens and uncollected fees) |
| `honest_wgnk` | sum of the three columns above — pre-hack WGNK honoured one for one |
| `net_a_usd` / `net_b_usd` | money spent minus money received for WGNK in window A / window B, USD (positive = net loss); owner-level |
| `traded_after_warning` | true if the owner has any transaction or position change in window B |
| `phi_option2` | share applied to the owner's window-B result in option 2 (1 if that result is a gain) |
| `vN_gnk`, `vN_usdt`, `vN_usdc`, `vN_dai`, `vN_eth` | payout under option N, whole tokens; `vN_gnk` is the GNK-equivalent total |
| `vN_gnk_ngonka`, `vN_usdt_units`, `vN_usdc_units`, `vN_dai_wei`, `vN_eth_wei` | the same in integer base units, rounded down (GNK, DAI and ETH to 9 decimals; USDT and USDC to 6) |
| `vN_value_usd` | payout value: GNK at p0 plus money (ETH at the price on the calculation date) |
| `vN_paid` | true if the address is a recipient under option N (GNK > 0.5 or money > 0.01 USD) |
| `payee_eth_address_checksum` | the same address in mixed case (EIP-55) |
| `vN_wgnk_v2`, `vN_gnk_native` | the form of `vN_gnk` (METHODOLOGY §5a): WGNK v2 to the Ethereum address; native GNK on Gonka for the share of `b0_pending_burn_wgnk` in `honest_wgnk` |
| `vN_wgnk_v2_units`, `vN_gnk_native_ngonka` | the same in integer base units (9 decimals): the native part is cut down, WGNK v2 is `vN_gnk_ngonka` minus the native part |
| `gnk_native_gonka_address` | Gonka address recorded by the bridge for the owner's pre-attack burns; empty if there are none |
| `payee_address_kind`, `payee_is_contract` | kind of the address, read from the chain on 9 Dec 2026 (filled for addresses paid in any option), and whether it is a contract (empty where the kind was not read) |

`registers/Gonka_Compensation_Register_3_Options.xlsx` holds the tables of this folder as sheets: `Option 1`, `Option 2`,
`Option 3`, `Payout form`, `All options`, `All addresses (detailed)`, `Changes vs v0.1`, `Bridge requests in flight`,
`Bridge reserve (Gonka)`, `Attacker addresses`, `Parameters and totals`.

## Other files in registers/

- `bridge_requests_in_flight.csv` — GNK → WGNK bridge requests that were never minted (METHODOLOGY §8a): `gonka_sender`
  (payee), `eth_destination`, `gnk`, `gonka_height`, `time_utc`, `gonka_tx`, `after_attack`, `request_id` (the bridge
  request id, hex; no mint event on Ethereum carries it), `match`, `payout_form` (native GNK to the Gonka sender; senders with less than 0.5 GNK in total are marked as not paid).
- `contract_payee_notes.csv` — kept by hand, one row per payee that is a contract: `what_it_is`, `tokens_can_be_moved`
  (`yes` / `needs confirmation` / `unlikely` / `no`), `note`, `basis` (the assessment of the independent reviewer from
  read-only probes and the WGNK transfer history; source code was not inspected). Joined with the amounts in
  `model/critique/contract_payees.csv`.
- `payout_form_summary.csv` — per option and form of payout (WGNK v2, native GNK, USDT, USDC, ETH): where it is paid, the
  number of recipients and the total.
- `changes_vs_v0.1.csv` — every payout that differs from the published v0.1: `payee_eth_address`, `option`, `currency`,
  `v0.1`, `v0.2`, `change`, `thesis` (1.1–1.6 — rows of the community review; D-… — the same causes found by ourselves;
  B-1 — one address is one person), `corrections` (C-… and P-1 as in `CHANGELOG.md`), `reason`. Built by
  `tools/payout_changes.py` from `change_reasons.csv` (address → reason, kept by hand); the tool fails if a changed payee
  has no reason.
- `below_payout_threshold.csv` — addresses whose computed amount is below the payout threshold (0.5 GNK and 0.01 USD);
  they are not paid under any option.
- `bridge_reserve_holders_gonka.csv` — Gonka addresses holding wrapped USDT/USDC whose backing is restored: `gonka_address`,
  `token`, `balance_before`, `balance_now` and exact `*_units`.
- `attacker_addresses.csv` — the attacker's addresses on Ethereum and Gonka.
- `parameters_and_totals.csv` — cut-offs, ladder, p0 and the totals of each option.

## model/variants.csv (per owner) and model/payees.csv (per payee address)

Same owners as the register plus diagnostics: `lp_u_before`, `lp_u_t1`, `lp_u_end` (money in liquidity positions at the
snapshot / warning / freeze, USD); `a_*` and `b_*` (window statistics: `w_in`/`w_out` WGNK bought/sold in money trades,
`usd_out`/`usd_in` money spent/received, `lp_usd` liquidity-operation turnover, `n_tx`, `via_usd` money attributed from
third-party settlement); `k_eff`, `k_eff_exp`, `k_eff_ladder10`, `k_eff_ladder0913` (spend-weighted K under each ladder);
`vX_phi`, `vX_pay_*`, `vX_m_usd` (M after applying phi), `vX_money_usd`, `vX_value_usd`, `vX_paid` for X in v1, v2, v3 and
the sensitivity variants v0_ignore_b, v2_exp, v2_ladder10, v2_ladder0913; `differs` (payout differs between options);
`has_b`; `burn_pending_post` (WGNK burned after the attack and stuck — voided); `g_credited` (GNK already delivered by the
bridge after the attack). In `payees.csv`, `entity` is the payee address, `owner` the owner key, `group_size` the number of
addresses of the owner.

## model/tx_deltas_windows.csv

One row per (transaction, address) for every counted transaction from block 26,443,607 to 26,475,449.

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
| `win` | `A` (up to the warning) or `B` (after) |
| `k_ladder`, `k_exp`, `k_ladder10`, `k_ladder0913` | K(t) under the main ladder and the sensitivity ladders |
| `tx_from`, `tx_to` | transaction sender and target |

## model/lp_positions.csv

One row per (position, state). `pos` — position key (`v3:<NFT id>`, `own:<pool>:<owner>:<ticks>`, `v4:<NFT id>`,
`v4own:…`); `state` — `snap` (block 26,443,612), `t1` (26,445,519), `end` (26,475,449); `liquidity`; `owner`, `entity`;
`wgnk` — WGNK in the position incl. owed tokens and fees; `money_token`, `money_amount`, `money_usd` — the other side.

## model/summary_three_options.json

`variants.<v>`: `recipients`, `totals` (per currency), `reserve`, `gnk_need`, `gnk_in_escrow`, `gnk_in_flight`, `eth_need`,
`eth_gap`, `gnk_gap`, `cost_usd` (protocol top-up), `cost_share_pool`, `sensitivity_eth`; `windows` (swap counts and volumes
for A, B and each ladder step); `gradient` (ladder boundaries); `categories` (per option and category); `checks`; `counts`;
`bridge_in_flight`; `escrow_gnk_now`; `k_pool`.

## model/critique.json and model/critique/*.csv

`checks.<id>`: one object per self-audit check — the figures quoted in `CRITIQUE.md`. CSV files list the addresses behind
each figure: `plain_transfer_pairs.csv` (address pairs linked by plain WGNK transfers, the money found between them and
whether v0.1 would have merged the pair), `plain_transfer_links_not_applied.csv` (every address of a group v0.1 would
have formed: payouts under “one address” and under the old grouping, per option and currency),
`address_groups.csv` (owners with more than one address — the pool + creator pairs), `profit_kept.csv`,
`top_recipients.csv`, `pending_burns_after_attack.csv`, `bridge_requests_not_minted.csv`, `untracked_token_trades.csv`.

## data/raw — inputs of the calculation

| File | Content | Source |
|---|---|---|
| `meta.json` | run parameters: p0 and its window, snapshot / warning / freeze blocks | Uniswap swap log |
| `return.json` | verification of the attacker's return (ETH tx, GNK txs, Safe owners), community pool, ETH price and gas at calculation time, cut-off blocks, option-2 ladder | Ethereum RPC, Etherscan, Gonka LCD |
| `extra.json` | alternative pre-hack prices (VWAP 1 h … 30 d, last trade), swaps recorded after the freeze | Uniswap swap log |
| `eth/wgnk_transfers.parquet` | `block_number`, `time`, `tx_hash`, `log_index`, `tx_index`, `from_addr`, `to_addr`, `value_raw` (integer string, 9 decimals), `value_wgnk`; the zero address is mint/burn | Etherscan `getLogs` on the WGNK contract |
| `eth/post_txs.json.gz`, `post_receipts.json.gz`, `post_internal.json.gz` | keyed by transaction hash: `from`, `to`, `value` (hex wei), `blockNumber`; receipt `status` and `logs[]`; internal ETH transfers `from`, `to`, `value`, `isError` (v0.2: internal transfers for every one of the 3,040 transactions; v0.1 had 1,309) | `eth_getTransactionByHash`, `eth_getTransactionReceipt`, Etherscan `txlistinternal` |
| `eth/block_ts.json.gz`, `eth_usd.json.gz` | block timestamps; ETH/USD per 25-block bucket (Chainlink) | `eth_getBlockByNumber`; Chainlink feed via archive `eth_call` |
| `eth/block_miner.json.gz` | fee recipient (`miner`) of every block of the data set (v0.2) | `eth_getBlockByNumber` on a public node (`tools/collect_block_miners.py`) |
| `eth/wgnk_mint_events.json.gz` | every WGNK mint event since deployment with its bridge request id (v0.2) | Etherscan `getLogs` by topic (`tools/collect_mint_events.py`) |
| `eth/lp_extra.json.gz`, `lp_fees.json.gz`, `v4_extra.json.gz`, `v4_modify.parquet` | Uniswap v3 position NFT events and owners, pool `slot0` and balances at the three blocks; owed tokens and uncollected fees; v4 pools, position owners and ModifyLiquidity events | `eth_call`, `getLogs` |
| `eth/forensics.json.gz` | the attacker's transactions, decoded bridge calls, bridge reserves and WGNK supply at key blocks | Etherscan, Ethereum RPC |
| `eth/twins.json.gz`, `twins_bridge_check.json.gz` | per address: account kind, a sample outgoing tx, the Gonka address derived from the same public key; validation of the derivation against the bridge's own records | signature recovery; Gonka LCD |
| `eth/payee_code.json.gz` | per payee paid in any option: size and first bytes of the code at the address on 9 Dec 2026 and, for contracts, the answers to a few read-only probes (v0.2; used for `payee_address_kind`) | `eth_getCode`, `eth_call` on public nodes (`tools/collect_payee_code.py`) |
| `eth/balances_end.json.gz` | USDT and USDC balances of every participant at the freeze block | `eth_call balanceOf` |
| `eth/otc_history.json.gz` | USDT/USDC/DAI/WETH/ETH history of the addresses linked by plain WGNK transfers (used by the self-audit only) | Etherscan `txlist`, `txlistinternal`, `tokentx` |
| `db/swaps.parquet`, `lp_events.parquet`, `pools.parquet`, `bridge_events.parquet` | swap, liquidity and bridge mint/burn events of the tracked pools and of the bridge contract | Uniswap and bridge logs (Etherscan) |
| `db/bridge_requests_status.parquet` | `MsgRequestBridgeMint` messages on Gonka with the transaction success flag | Gonka LCD |
| `db/swaps_after_freeze.parquet` | swaps recorded after the data freeze (empty at collection time) | Uniswap swap log |
| `gonka/gonka.json.gz` | threshold-signing status of every mint and of the attacker's withdrawals, bridge transactions, epoch keys, the attacker's GNK trail, escrow balance | Gonka LCD nodes and explorer |
| `gonka/bridge_request_ids.json.gz` | bridge request id of every `MsgRequestBridgeMint` transaction (v0.2) | Gonka node, transaction events (`tools/collect_bridge_request_ids.py`); 183 ids cross-checked with an independent indexer |
| `gonka/reserve_holders.json.gz` | holders of wrapped USDT/USDC on Gonka before the attack and now | CW20 smart queries |

`data/sources/` holds the timeline of publications about the hack (how the time of the official warning was established).

## legal/case_law.csv

`pass` (research pass), `id`, `name`, `citation`, `jurisdiction`, `year`, `forum`, `rule_or_holding`, `relevance_to_gonka`,
`quote` (verbatim where the source was opened), `urls`, `verification` (`primary` / `secondary` / `unverified`),
`supports` (hard_cutoff, gradient_or_grace, snapshot_at_hack, net_loss_principle, price_paid_remedy, earlier_cutoff,
later_cutoff, no_duty, contradicts, context).
