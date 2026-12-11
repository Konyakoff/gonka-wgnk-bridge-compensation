**English** | [Русский](METHODOLOGY.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2; final checks with Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Methodology — compensation after the WGNK bridge hack (18 Nov 2026)

Version 0.3 of 11 Dec 2026 (v0.2 was published on 9 Dec 2026 and v0.1 on 23 Nov 2026; the differences are listed
in sections 12 and 13 and in [`CHANGELOG.md`](CHANGELOG.md)). All times are UTC. All amounts are computed from on-chain data (`data/raw/`) by the code in
`code/`; nothing is entered by hand except the list of the attacker's addresses and the decisions on contracts among the payees (section 5b), both kept with their evidence. The weak points of this method are listed in [`CRITIQUE.md`](CRITIQUE.md). No paid AI services were used for the calculation.

## 1. Principles

1. **What was yours before the hack is yours.** WGNK held at the last block before the unbacked mint is honoured one for one
   in the form it had: WGNK v2 to the same Ethereum address (section 5a; for a smart contract — section 5b).
2. **Lost money is returned in the same currency.** USDT for USDT, USDC for USDC, ETH for ETH — the amount actually lost,
   net of what was received.
3. **Payouts let nobody profit.** Gains are always deducted; WGNK bought after the hack are voided; the attacker gets nothing.
4. **One dividing line.** Up to the project's explicit official warning the project commits to make losses whole; after it,
   compensation is the community's goodwill and three options are offered.
5. **One address is one person.** Addresses are not merged on a guess; a gain is deducted only from the address that made it.

## 2. Moments and windows

| Name | Moment | Ethereum block | Meaning |
|---|---|---|---|
| T0 | 18 Nov 2026 18:00:59 | 26,443,607 | attack starts: the attacker submits the epoch-462 group key to the bridge |
| snapshot | 18 Nov 2026 18:01:59 | 26,443,612 (end of block) | last block before the 22,000,000 unbacked WGNK were minted; balances "B0" |
| T1 | 19 Nov 2026 00:24:07 | 26,445,519 (last block with time ≤ T1; its time is 00:23:59) | official X post "Do not trade WGNK" (post id 2123210678211318257 → 00:24:07.689) |
| T2 | 23 Nov 2026 04:30:00 | 26,475,449 | data freeze; later transactions count in no option |

- **Window A** = blocks 26,443,607 … 26,445,519 (commitment).
- **Window B** = blocks 26,445,520 … 26,475,449 (goodwill).
- Pre-hack price **p0 = 0.142737 USD per WGNK**: volume-weighted price of all 185 swaps of WGNK against a currency
  with a price (USDT, USDC, DAI, ETH) in the Uniswap pools during the 24 hours before T0 (56,741.16 USD / 397,521.78 WGNK):
  118 swaps in two Uniswap v3 WGNK/USDT pools (36,124.39 USD / 252,829.34 WGNK) and 67 swaps in the Uniswap v4
  WGNK/ETH pool (20,616.77 USD / 144,692.44 WGNK; ETH at the Chainlink ETH/USD price in the block of the swap). The other
  Uniswap v4 pools with WGNK had no swap in those 24 hours. v0.1 and v0.2 used the two v3 pools only and had 0.142881.

## 3. Who is an owner

- Balances come from the complete log of WGNK `Transfer` events (`wgnk_transfers`). Check: the sum of balances equals the
  contract's `totalSupply` at the snapshot and at T2 to the last unit.
- **Which transactions are read.** Every transaction from T0 to T2 with a WGNK `Transfer`, with a swap or liquidity
  event of the two Uniswap v3 WGNK pools (not Uniswap's collection of its protocol fee, section 11), or with a `Swap`, `ModifyLiquidity` or `Donate` event of the Uniswap v4 PoolManager in one of
  the 25 pools with WGNK (the pools are listed by their `Initialize` events) — 3,043 transactions. A transfer of
  WGNK is not required: a v4 swap that buys WGNK in one pool and sells it in another is settled inside the PoolManager
  and moves no WGNK. The reference list of v4 events (445 swaps in 375 transactions) is kept in
  `data/raw/eth/v4_swap_events.json.gz`.
- In every transaction of windows A and B the **owner** is the address whose WGNK balance changed by at least 1 WGNK
  (dust threshold ≈ 0.14 USD), not the transaction sender. Pools, the v4 PoolManager, the bridge contract, WETH and known
  routers/settlement contracts (Uniswap routers, 1inch, CoW Settlement, UniswapX reactor, Permit2…) are intermediaries.
- **Third-party settlement.** If, in one transaction, an address received (gave) WGNK with no money leg while another
  address with a one-sided money flow and no WGNK change paid (received) money, the money is attributed to the address
  whose WGNK changed. This covers CoW Swap ETH-flow, relayers/solvers and purchases "to another wallet". Rows are flagged
  `via_third_party`; the column `via_detail` names who was counted and who was excluded, with the reason. Not a party to
  the trade, although its money moves one way (each case was found in the data and is listed by
  `tools/audit_third_party.py`):
  - pools and addresses that moved other tokens in the transaction;
  - a **converter on the route whose input and output are different addresses** (Maker Lite PSM and its pocket, two
    off-exchange market makers; seven addresses, `ROUTE_HOPS`): counting its payout would count the same money twice;
  - the **block's fee recipient** (`miner` of the block) and a payer whose whole ETH payment went to block fee
    recipients: a tip to the block builder is neither proceeds nor a purchase price;
  - an address that only received a **gas refund** from the ERC-4337 EntryPoint;
  - for one seller the proceeds arrive at one address: if several outside addresses received money, the largest one is
    the proceeds and the others are **fees kept by the swap service**;
  - a **recipient of a fee taken in WGNK**: an address with no money that got less than 10% of the WGNK of its side of
    the trade is not a buyer; the whole payment belongs to the main buyer. (In the data such addresses take at most 8.4%.)
- **Liquidity added through a service.** In a transaction with a liquidity operation a party is also the address that
  settled with the pool itself. If the sender of such a transaction only paid money (at least 0.01 USD), his WGNK did
  not change (by 1 WGNK or more — the same dust threshold as above), and a position NFT was minted or transferred to
  him in the transaction, the payment is his: a service
  took the money, bought WGNK, added the liquidity and handed over the position. The payment is recorded to the sender
  as a liquidity operation, and the address that first received his money is not a party to the transaction (column
  `lp_via_service` names it). The mirror rule covers an exit through a service; the data has no such case.
  `tools/audit_unattributed_money.py` lists every address — other than pools, routers and other known infrastructure —
  whose money changed by at least 0.01 USD in a transaction without a row of its own (fees of swap services, profit of
  robots, hops of a route) and fails if a sender of a liquidity transaction or a
  recipient of a position NFT is among them.
- **One address is one person.** Addresses are not merged. v0.1 treated addresses linked by a plain WGNK transfer after
  T0 as one owner; such a link is a guess, and a wrong guess deducts one person's gain from another person's payout, so
  the rule was dropped. Its price is stated in [`CRITIQUE.md`](CRITIQUE.md) section 3.5 and computed in
  `model/critique.json` → `one_address_principle`. The only merge is a fact recorded on chain, not a guess: a private pool and the
  address its creation event names as the creator are one owner (three pairs, `OWN_POOLS`; the calculation stops if the
  list does not match the pool-creation events in the data). Money put into one's own pool is not a purchase; the owner's
  whole payout goes to the creator's address. The attacker's addresses are listed by hand with evidence.
- **Trades with no visible money of the address** (WGNK was paid for in a token outside the tracked set, by the address
  itself or by a service on its behalf). The trade is valued by tracked money that moved in the same transaction; the
  column `valued_how` says which rule applied:
  - `pool_leg` — the money a Uniswap WGNK pool received or paid in that transaction, in the direction of the trade
    (v3 from the pool swap table, v4 from `Swap` events of the PoolManager), counted in USDT. A single main buyer
    (seller) with at least 90% of the pool leg's WGNK gets the whole leg, otherwise its share by WGNK. For a sale, a fee
    the swap service kept in tracked money is subtracted;
  - `route_leg` — for a sale where an outside address that moved an untracked token received at least half of the pool
    leg, and for a trade with no Uniswap WGNK pool in which the address itself paid an untracked token: the tracked
    money that reached the seller's side, in the currency in which it arrived;
  - `counterparty` — a one-to-one trade with no Uniswap WGNK pool (WGNK amounts of the two sides equal within 2%) paid
    for the buyer by a third party in an untracked token: the money the seller received.
  Only the main buyer (seller) of a transaction is valued this way; recipients of a fee in WGNK are not. Money of a third
  party already attributed to the address is replaced by the valuation only if it is at least four times smaller (a fee
  wallet had been taken for the payer). Rows are flagged `valued_by_pool_leg`.
- **Liquidity positions.** Uniswap v3 positions (direct owners and position NFTs) and all 25 Uniswap v4 pools containing
  WGNK. The owner is the NFT holder (or the owning contract). Position content is computed with concentrated-liquidity
  formulas at the snapshot, T1 and T2, plus owed tokens and uncollected fees read from contract state. Check: positions
  add up to the pool's token balances at the snapshot (gap 897 WGNK and 0.42 USDT on 3.65M WGNK and 155k USDT).

## 4. Money

Per transaction and owner: net change of USDT, USDC, DAI, WETH and native ETH (transaction value + internal transfers;
internal transfers are collected for every transaction of the data set — Uniswap v4 settles in native ETH this way).
WETH and ETH are one currency. USD value: stablecoins at 1; ETH at the Chainlink ETH/USD price in the block of the trade
(25-block buckets). Liquidity positions: money in the position at the snapshot counts as "already put in", money still in the
position at the end of a window counts as "still theirs"; ETH inside positions is valued at the snapshot price.

## 5. Formula

For an owner let
- `H` = pre-hack WGNK = wallet balance at the snapshot + WGNK in liquidity positions at the snapshot + WGNK burned before the
  hack but not yet delivered by the bridge;
- `M_A` = money spent − money received for WGNK in window A (incl. liquidity operations and the position change snapshot→T1);
- `M_B` = the same for window B (position change T1→T2);
- `G` = native GNK already delivered by the bridge for burns after T0 (only the attacker has this).

Window B enters with a share `phi`:
- if `M_B ≤ 0` (a gain): `phi = 1` in every option — gains are always deducted;
- if `M_B > 0` (a loss): `phi = 0` (option 1), `phi = k` (option 2), `phi = 1` (option 3).

`M = M_A + phi · M_B` (applied per currency: each currency's window-B quantity is multiplied by `phi`).

- If `M > 0`: every currency with a positive net outlay is refunded **in kind**, scaled so that the total equals `M`
  (currencies in which the owner is net positive are offset proportionally); `GNK = max(0, H − G)`.
- If `M ≤ 0`: no money; `GNK = max(0, H + M / p0 − G)`.

The attacker and linked addresses receive 0. Payouts below 0.5 GNK and 0.01 USD are not listed.

## 5a. Payout form

The formula gives the `GNK` amount in GNK-equivalent (1 WGNK = 1 GNK). Every owner is paid in the form the asset had at
the snapshot; nobody is asked to choose a form or to register an address (the one exception: the owners of the
contracts that are not paid, section 5b).

- **WGNK in a wallet or in a liquidity position** → **WGNK v2**, the token of the relaunched bridge, one for one, to the
  same Ethereum address (for a position — to its owner). The Ethereum address of every payee is read from the chain, so
  an address that never sent a transaction is paid like any other.
- **WGNK burned on the bridge before the attack and not yet delivered** (6,049 WGNK of 4 owners) → **native GNK** to the
  Gonka address the bridge recorded at the burn: these owners had already left WGNK. After deductions this is 1,194.94 GNK
  to 3 addresses in every option.
- An owner with both gets the amount split in proportion to the two parts of `H`.
- **GNK locked by a GNK → WGNK request that was never minted** (section 8a) → **native GNK** back to the sender on
  Gonka: at the attack it was GNK, no WGNK existed.
- USDT, USDC and ETH → the same currency to the Ethereum address.

In base units the native part is cut down and WGNK v2 is the checked total minus the native part, so the two forms always
add up. WGNK v2 is assumed to have 9 decimals, as WGNK has. Totals by form: `registers/payout_form_summary.csv`. The kind
of every payee address (key address, key address with an EIP-7702 delegation, contract) was re-read from the chain on
11 Dec 2026; `tools/check_payee_addresses.py` re-checks every address and the form (`model/payee_address_check.json`).
The order and timing of the payouts are not part of this method.

## 5b. Contracts among the payees

A payee is an Ethereum address, and some addresses are smart contracts: a token sent to a contract does not always
reach the people behind it. An address is a contract if it has code and the code is not an EIP-7702 delegation
pointer. This is a property of the address, not an estimate: it was read from the chain on 11 Dec 2026 for every
payee and compared with the kind recorded on 19 Nov 2026, and for every contract and beneficiary also at the snapshot
block. What a contract does is established once, by hand, from its published source code, standard read-only
calls and its WGNK transfer history, and is recorded with the evidence in `registers/contract_payee_notes.csv`
(`data/raw/eth/contract_evidence.json.gz`). One rule applies to every contract. It changes where an amount goes, never
the amount:

1. **A wallet is paid at its own address** — a multisig, a smart wallet, or a contract whose `owner()` is a key address
   that also owns the contract's proxy admin: its owner disposes of the tokens. 5 contracts,
   296.09 WGNK v2. (Two more multisig wallets are in the register only as recipients under point 2.)
2. **Where the chain shows whose tokens or money the amount stands for, those addresses are paid**
   — the holders of the liquidity-share token of a pool of another protocol, in proportion to their shares at the
   snapshot; the only address that ever deposited into the escrow of a market; the owner of a contract who paid for
   the contract's trades from his own address or from another contract of his
   (`registers/contract_beneficiaries.csv`). 4 contracts; 3,492.40 WGNK v2 and 113.81 /
   163.34 / 416.22 USDT and 0.0016 ETH go to 5 addresses. The share of the pool's own factory (1,000 of
   74,578,969,977 units) is not paid (a fraction of a cent).
3. **Otherwise nothing is paid** — where a token sent to the address would not reach the person it is owed to, and
   Ethereum data does not confirm who that is or that the owner can take the token out: the token bridge of another
   network (1); task contracts of an automation system, fee vaults and collectors, a swap router, helper and
   exchange contracts, the gate of another bridge (10); and contracts whose code is not published and for which
   nothing shows who can dispose of a token sent there (6). 17 contracts, 956.24 WGNK v2 and
   40.00 USDT (and up to 0.0016 ETH) are not in the payout lists and not in the totals.
   Each stays listed with its amount and the reason in `model/critique/contract_payees.csv`; whoever can show the amount
   is theirs can claim it in the objection window.

The amount an address receives under point 2 is not netted with the result of its own trades; the calculation stops if
such an address has a gain that would have to be deducted (there is none in the data). Key addresses, including those
with an EIP-7702 delegation, are not classified by this rule; three of them receive the amount of a contract under point 2.

## 6. Option 2 — the ladder K(t)

`k` = average K(t) over the owner's window-B transactions with a money outlay, weighted by the outlay; for a loss on a
liquidity position after T1 the volume-weighted K of all pool swaps in window B is used (0.218; v3 and v4 pools; a
swap in a pool whose other token has no price is not in it).

| Until (UTC) | K | Notice event |
|---|---|---|
| 19 Nov 01:35:41 | 1/2 | the warning exists on X only; at 01:35:41 it is repeated in the press (TokenPost) |
| 19 Nov 12:03:00 | 1/4 | the warning is in the press; the banner on the project's website is confirmed "no later than" 12:03 |
| 20 Nov 00:24:07 | 1/8 | the warning is on every official channel; one full day in every time zone |
| later | 0 | |

The fractions are a policy choice within a legally recognised form (see `legal/LEGAL_RESEARCH.md`).
Sensitivity variants in `model/summary_three_options.json`: `v0_ignore_b` (window B ignored entirely, including gains),
`v2_exp` (smooth half-life of one hour), `v2_ladder10` (½, ¼, 10%), `v2_ladder0913` (boundaries +1 h / 09:13:37 / +24 h).
The total protocol top-up moves by at most about 2,500 USD between them.

## 7. Categories (by activity in window A)

`holder` (held, no trades) · `holder_sold` (held, only sold) · `holder_traded` (held and bought) · `buyer` (no pre-hack WGNK,
only bought) · `trader_loss` / `trader_profit` (no pre-hack WGNK, bought and sold) · `lp` (liquidity provider) · `b_only`
(active only after the warning) · `transfers` (no money trades) · `hacker`.

## 8. Bridge reserve

The attacker withdrew 884,150.874884 USDT and 647.736653 USDC from the bridge contract. On Gonka these back CW20 "wrapped"
USDT/USDC held by 18 addresses (balances read from contract state before the attack and now; totals reconcile with the
stolen reserve; 0.01 USDT is an unpaid withdrawal from 13 Jun 2026). In every option the reserve is restored in the new
bridge; nothing is sent to these addresses.

## 8a. Bridge requests in flight (GNK → WGNK never minted)

A successful `MsgRequestBridgeMint` on Gonka locks the sender's GNK in the bridge escrow; the sender then mints WGNK on
Ethereum with the bridge signature. Every request carries a bridge request id (event `EventThresholdSigningRequested`,
field `request_id`), and the same 32 bytes are written in the mint event on Ethereum; a request counts as executed only if
a mint with its id exists. 45 successful requests (1,509.96 GNK, 33 senders; 8 of them, 33.9 GNK, made after the
attack) have no mint: every one of the 1,450 genuine mints is matched to a request by its id, these 45 are what remains.
Their GNK is still locked; in every option it is returned to the sender on Gonka as native GNK
(`registers/bridge_requests_in_flight.csv` with the request ids, section 4 of the PDF register): 27 senders with at
least 0.5 GNK, 1,509.70 GNK. The escrow arithmetic explains 1,216 of the
1,476 GNK requested before the attack; the status of each request must be confirmed against the bridge module before payout.

## 9. Sources of funds and protocol top-up

Returned by the attacker: 593.435 ETH to the bridge admin Safe `0x1d806d0e…1768` (2-of-3) and 12,900,401.0037 GNK to the
community pool (two `MsgFundCommunityPool` transactions). **Left in the bridge escrow:** 98,276.76 GNK — the attacker took
13,000,000 of 13,098,243 GNK; the remainder backs the same holders and is counted as a source. Needs: GNK to back WGNK v2 one for one in the relaunched bridge and for the native refunds; USDT/USDC/ETH to people; the bridge
reserve; the network fees of sending the payouts. Stablecoins are assumed to be bought with the returned ETH at the price at calculation time
(1,729.15 USD/ETH, Chainlink, 23 Nov 2026).

**Network fees of sending the payouts** are an estimate, one operation per recipient at the gas price of the data
freeze (0.1019 gwei): a transfer of ETH (21,000 gas) to each recipient of ETH; a token transfer (60,000 gas) to
each recipient of USDT, of USDC and of WGNK v2 (828 addresses), and two for the bridge reserve; a swap of ETH into
each stablecoin that has to be bought (350,000 gas, 2 swaps); on Gonka, 0.001 GNK for each of the 30
native transfers (0.03 GNK, added to the GNK needed). In all: 10.32 / 10.86 / 11.01 USD in options 1 / 2 / 3.
Until v0.3 the transfers of WGNK v2 and the Gonka fee were not counted, and three swaps were counted instead of two. **Not included:** the pool fee and slippage of the conversion of
ETH, the overhead of the multisig, the cost of locking GNK in the new bridge — they depend on how and when it is done
([`CRITIQUE.md`](CRITIQUE.md) section 3.6).
 **Protocol top-up** = (GNK needed − GNK returned − GNK left in the bridge escrow) · p0 +
(ETH needed − ETH returned) · ETH price. GNK needed = payouts to owners + bridge requests in flight (section 8a) + the Gonka fee. A ±10% move in ETH changes the top-up by roughly ∓100,000 USD, because the 884,799 USD reserve is
repaid out of ETH; converting right after the decision removes this exposure. **The register assumes nothing about who
bears a fall of the ETH price:** every stablecoin claim is listed one for one. As of 2026-12-11 07:16 UTC the ETH has not been
converted (ETH at 1,445.29 USD); the question is open, see [`CRITIQUE.md`](CRITIQUE.md) section 3.6.

## 10. Checks (all in `model/`)

- WGNK supply from the transfer log = `totalSupply` at the snapshot and at T2 (difference < 1e-8).
- Liquidity positions = pool balances at the snapshot (see section 3).
- For every owner and option: GNK payout equals the formula; money is paid only when `M > 0`.
- Option 1 ≤ option 2 ≤ option 3 for every owner; owners without window-B activity get identical payouts in all options.
- Gonka address derived from the Ethereum public key equals the owner recorded by the bridge in 1,154 of 1,154 burns.
- Completeness of the raw data, checked by `verify/run.py`: internal ETH transfers for every transaction, the fee
  recipient of every block, the request id of every successful bridge request, the full list of WGNK mint events, every
  transaction with a Uniswap v4 swap or liquidity event of a WGNK pool.
- p0 is recomputed from the raw swaps; its Uniswap v3 part equals the value the collector recorded in `meta.json`
  (0.1428805236181846), and every v4 swap has an ETH price.
- The number of delivery operations in the budget equals the number of recipients by form of payout in
  `registers/payout_form_summary.csv`.
- No sender of a liquidity transaction and no recipient of a position NFT is left with a money movement and no row
  (`model/critique/unattributed_money.csv`).
- Every contract in the register has a decision; a contract is paid only as a wallet; the contract rule conserves the
  amounts — what the formula gives the contracts equals what is paid on plus what is not paid
  (`tools/check_payee_addresses.py`, `verify/run.py`).
- Independent re-check of the contract rule against the chain by a third reviewer, through other nodes; five decisions
  were changed after it (`reviews/independent_recheck_v0.3/`, round 3).
- Two runs of the calculation give bit-identical tables (addresses inside a transaction are processed in a fixed order).
- Independent recomputation of v0.3, as it stood before the contract rule of section 5b, from raw data by a separate
  reviewer with its own engine, which does not use the code of the model: all 1,350 addresses × 3 options × 5 currencies match (20,250 of 20,250 cells), as do all 3,152 rows of the journal and all 3,674 non-zero amounts in base units; the 48 amounts changed by C-15, C-16 and C-20 are the same, and the cause of each was confirmed by recomputing with one correction at a time (see `reviews/independent_recheck_v0.3/`).
- Independent recomputation of v0.2 from raw data by a separate reviewer with its own ledger of movements and its own
  formula: all 1,350 addresses × 3 options × 5 currencies match, and every non-zero amount in base units equals the exact
  floor in rational arithmetic (see `reviews/independent_recheck_v0.2/`).
- Independent recomputation of v0.1 from raw data by a separate reviewer (see `reviews/non_lp_recompute/`).
- Self-audit: `CRITIQUE.md`, `model/critique.json` — the price of the rule “one address is one person” and off-exchange deals, proceeds returned to the buyer,
  money not attributed to anyone, supply reconciliation, bridge requests in
  flight, profit kept, concentration, cut-off sensitivity, pending bridge claims, p0 and ETH sensitivity; an independent
  recomputation of liquidity positions and an adversarial review of the draft by two separate reviewers (`reviews/`).

## 11. Limitations

- Trades settled in tokens other than USDT/USDC/DAI/ETH are valued by tracked money of the same transaction (section 3);
  slippage and fees on the hops before the pool are not refunded. The thresholds of these rules (10% for a fee in WGNK,
  90% and 50% of the pool leg, the factor of four) are chosen from the data, not derived from a principle.
- **Pools whose other token has no price** (AURS, UDS): a swap there is not in the market weight K of option 2 and would
  not be in p0, and what a liquidity position in such a pool earned in that token is not seen. Valuing all 16 such swaps of
  window B would move three payouts of option 2 by under 0.03 USDT in total; for one buyer who put his WGNK into another
  address's position in such a pool the unseen proceeds are up to about 42 USD in option 3 (estimates of the independent
  reviewer; the price of AURS is not confirmed).
- **A service that pays for several users.** The rule of section 3 finds the payer only when the sender of the
  transaction pays himself. Where a service contract pays and the senders differ, the transaction does not show whose
  money it was; in the one such case the amount is paid to the owner of both contracts (section 5b, CRITIQUE section 3.8).
- Two more Uniswap v3 pools with WGNK exist (WGNK/WETH 0.3% `0xfaa8177f2041bef63bb6c4ec4dfd3e80394fd8c2` and WGNK/USDT
  0.05% `0xfeb94ae4574318315486a0d73d1c6cbd132b554b`). They had no event in the 200,000 blocks before the attack or in
  the two windows and held dust at the freeze, so they are not read.
- Transactions in which Uniswap only collected its protocol fee from the v3 pools (14 in the two windows, 126.95 USDT)
  are not in the transaction set; positions are valued by their own state, so no payout depends on them.
- The network fees of sending the payouts are an estimate (section 9); the real figure depends on how the payouts are
  sent and on the gas price of that day.
- The proceeds of one market-making robot are understated by about 570 USD in four transactions with several sources of
  WGNK; its payout is zero either way, only the “profit kept” figure is affected.
- Uncollected fees of v4 positions and the ETH leg inside positions are approximated; the reconciliation gap is shown above.
- Address ownership was not established and addresses are not merged: a person who moved WGNK to a second address and
  sold from there is paid for the holdings and keeps the proceeds (CRITIQUE section 3.5). An objection window is proposed.
- Contracts among the payees are classified by hand (section 5b): each decision rests on published code and transfer
  history as of 11 Dec 2026 and can be wrong; a contract without published code is paid only where its owner key also owns its proxy admin (2
  contracts) or where the owner paid for its trades (2); the others are not paid until their owners come forward; holders of wrapped WGNK on another network are not visible on Ethereum (CRITIQUE section 3.8).
- WGNK v2 does not exist yet: this part of the payout waits for the relaunch of the bridge, and its token is assumed to
  have 9 decimals.
- Trading in pools not containing WGNK directly (e.g. derivative venues) is out of scope; none was found.
- Discord announcements of the project could not be checked; an earlier explicit warning there would move T1 earlier.
- The ETH price used for the top-up is a snapshot; the final figure depends on the conversion date, and who bears a fall
  of the price is not decided.

## 12. What changed since v0.1

The three options, the windows, p0 and the formula were not changed in v0.2. Corrections (numbering as in `CHANGELOG.md` and
`registers/changes_vs_v0.1.csv`): C-1 internal ETH transfers for every transaction; C-2 route converters are not payers,
service fees are not proceeds; C-3 the block's fee recipient is not a party; C-4 bridge requests matched by request id;
C-6 pool legs of Uniswap v4, the EntryPoint, trades settled by a third party in an untracked token; C-8 a tip is not a
purchase price; C-9 a recipient of a fee in WGNK is not a buyer; C-10 a private pool and its creator are one owner;
C-11 valuation rules of section 3; C-12 gas refunds; C-13 K with v4 pools; C-14 exact rounding of base units; P-1 one
address is one person; P-2 pre-hack WGNK is paid as WGNK v2 to the Ethereum address (section 5a; amounts unchanged). Base units: an amount is cut down (never rounded up) to 6 decimals for USDT and USDC and to 9 for
GNK and ETH; a sum of token amounts that differs from a round value only by binary noise of the float is taken as that
value (v0.1 lost one base unit in 78 cells this way).

## 13. What changed since v0.2

The three options, the windows, the formula, the rule “one address is one person” and the form of payout are unchanged.
Corrections (numbering as in `CHANGELOG.md` and `registers/changes_vs_v0.2.csv`): C-15 the transaction set includes
every Uniswap v4 swap of a WGNK pool, with or without a transfer of WGNK (section 3; K of option 2 0.2176048 →
0.2176024); C-16 a payment for liquidity added through a service belongs to the user, and the service is not a party
(section 3); C-17 the network fees of sending the payouts follow the form of payout (section 9); C-18 the case “the
proceeds came back to the buyer” is named in the critique and listed by the self-audit (no change of the calculation);
C-20 p0 over all pools: 0.142881 → 0.142737 (section 2); C-21 contracts among the payees: one rule with three
outcomes (section 5b). 45 addresses change, 139 amounts.
