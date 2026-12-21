**English** | [Русский](METHODOLOGY.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2 and Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Methodology — compensation after the WGNK bridge hack (18 Nov 2026)

Version 0.4 of 17 Dec 2026 (v0.3 was published on 11 Dec 2026, v0.2 on 9 Dec 2026 and v0.1 on 23 Nov 2026; the differences are listed
in sections 12, 13 and 14 and in [`CHANGELOG.md`](CHANGELOG.md)). All times are UTC. All amounts are computed from on-chain data (`data/raw/`) by the code in
`code/`. Entered by hand, each with its evidence: the list of the attacker's addresses; the lists of service addresses that are not parties to a trade (section 3); and, for the contracts among the payees (section 5b), what each contract is, the shares read from a contract's own books and the parts that are not issued — the shares are checked against the raw data. These lists are inputs kept by hand: `verify/run.py` reproduces the register from them and cannot catch an error in them (section 11). The weak points of this method are listed in [`CRITIQUE.md`](CRITIQUE.md). No paid AI services were used for the calculation.

## 1. Principles

1. **What was yours before the hack is yours.** Everything the bridge and the contracts that keep their own books had
   recorded for an address before the attacker's first action on that asset is returned, in the same form and once:
   WGNK in a wallet and in a liquidity position — as WGNK v2 to the same Ethereum address, a key address, a wallet or
   any other contract (section 5a; the one exception, for a contract where the token would be lost, is in section 5b);
   WGNK burned towards Gonka and not delivered; wrapped USDT and USDC on Gonka (section 8); GNK locked by a request for
   which no WGNK was minted, whatever the date of the request (section 8a). What the bridge has already delivered
   itself is deducted.
2. **Lost money is returned in the same currency.** An address's WGNK trades after the hack are counted in two
   windows — before the official warning and after it. Inside a window purchases and sales are netted into one result.
   A loss of the window before the warning is refunded in full, a loss of the window after it in the share of the
   chosen option. A change in the content of a liquidity position counts as a trade of its owner in the window where
   it happened. USDT for USDT, USDC for USDC, ETH for ETH.
3. **Payouts let nobody profit.** A gain of a window is always deducted from the payout in full, whichever window it
   was made in. A loss after the warning reduces this deduction only in the share in which it is refunded under the
   chosen option. WGNK bought after the hack gives no rights. The attacker's addresses of the published list get nothing.
4. **One dividing line.** Up to the project's explicit official warning the project commits to make losses whole; after it,
   compensation is the community's goodwill and three options are offered. The line is a block, the time explains it:
   window A ends at block 26,445,519, the last block whose time is not later than the time of the post; window B begins
   at block 26,445,520.
5. **One address is one person.** Addresses are not merged on a guess; a gain is deducted only from the address that made it.
   Addresses are not linked to people or organisations, neither in the calculation nor in the reference tables.
   Well-known contracts of protocols (a pool, a bridge, a router) are named by their published code; that is not a
   link to a person.

## 2. Moments and windows

| Name | Ethereum block (time, UTC\*) | Meaning |
|---|---|---|
| T0 | 26,443,607 (18 Nov 2026 18:00:59) | attack starts: the attacker submits the epoch-462 group key to the bridge |
| reserve snapshot | 26,443,609, end of block (18 Nov 2026 18:01:23) | last block before the attacker withdrew the bridge reserve (USDT in block 26,443,610, USDC in block 26,443,612); balances of wrapped USDT and USDC on Gonka |
| snapshot | 26,443,612, end of block (18 Nov 2026 18:01:59) | last block before the 22,000,000 unbacked WGNK were minted (block 26,443,613); WGNK balances "B0" |
| T1 | 26,445,519 (19 Nov 2026 00:23:59) — the last block with time ≤ the post; the next block, 26,445,520, is 19 Nov 2026 00:24:11 | official X post "Do not trade WGNK", 19 Nov 2026 00:24:07 (post id 2123210678211318257 → 00:24:07.689) |
| T2 | 26,476,573 (23 Nov 2026 08:15:11) | the first publication of the compensation rules; the end of window B; later transactions count in no option |
| first data collection | 26,475,449 (23 Nov 2026 04:29:59) | where the data of v0.1 – v0.3 ended (the “data freeze” of those versions); a date of collection, not a rule |

\* The time of an Ethereum block is set by the protocol (genesis 1606824023 + slot × 12 s) and is read from the block
header; every boundary block of sections 2 and 6 was checked against three independent sources, with the block hashes
(`data/sources/time_anchors.csv`). The time of the post is its creation time by the platform's own data. A block time
says in which 12-second slot a transaction entered the chain, not when it was sent or when people learned of it.

Each asset is taken at the last block before the attacker's first action on it: the reserve at block 26,443,609, WGNK at
block 26,443,612.

- **Window A** = blocks 26,443,607 … 26,445,519 (commitment).
- **Window B** = blocks 26,445,520 … 26,476,573 (goodwill).
- **The end of window B.** Window B ends at block 26,476,573 (23 Nov 2026 08:15:11 UTC\*) — the last block whose time is not later than the first
  publication of the compensation rules: the first push of draft v0.1 to the public repository, by the server's
  record. Trades after that block count in no option — neither as a loss nor as a gain. Before the rules were
  published, no trade could have been made in reliance on their text. Up to v0.3 window B ended at the block of the
  first data collection (26,475,449); that was a date of collection without a reason of its own. Between the two
  blocks there was one sale of WGNK (264.27 WGNK in block 26,476,227), one transfer without money and no
  purchase (CRITIQUE section 3.7).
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
  the 25 pools with WGNK (the pools are listed by their `Initialize` events) — 3,045 transactions. A transfer of
  WGNK is not required: a v4 swap that buys WGNK in one pool and sells it in another is settled inside the PoolManager
  and moves no WGNK. The reference list of v4 events (445 swaps in 375 transactions) is kept in
  `data/raw/eth/v4_swap_events.json.gz`.
- In every transaction of windows A and B the **owner** is the address whose WGNK balance changed by at least 1 WGNK
  (dust threshold ≈ 0.14 USD), not the transaction sender. Pools, the v4 PoolManager, the bridge contract, WETH and known
  routers/settlement contracts (Uniswap routers, 1inch, CoW Settlement, UniswapX reactor, Permit2…) are intermediaries.
  Since v0.4 the WGNK that such a contract itself held at the snapshot is its own (section 5b, C-27); the trades that
  pass through it are attributed as before. This exception is named in full: an intermediary address receives its
  balance of the snapshot and takes no part in the calculation of trades — its own result after the hack is not
  computed.
- **Whose trade it is — one rule.** A trade belongs to the address that received or gave WGNK in the transaction — at
  its own address or into its own liquidity position. Money paid or received for that WGNK by another address in the
  same transaction counts as the money of that address: the refund goes to it, and the gain is deducted from it. Who
  holds the WGNK after a transaction is a record of the chain; whose the money that passed through a service “really”
  was is a guess; and the loss is borne by whoever is left with the voided token. The rule has two applications and
  one named exception.
  - *Settlement by a third party.* If, in one transaction, an address received (gave) WGNK with no money leg while
    another address with a one-sided money flow and no WGNK change paid (received) money, the money is attributed to
    the address whose WGNK changed. This covers CoW Swap ETH-flow, relayers/solvers, purchases "to another wallet" and
    a trading contract whose purchases are paid by another address. Rows are flagged `via_third_party`; the column
    `via_detail` names who was counted and who was excluded, with the reason.
  - *Liquidity added through a service.* In a transaction with a liquidity operation a party is also the address that
    settled with the pool itself. If the sender of such a transaction only paid money (at least 0.01 USD), his WGNK did
    not change (by 1 WGNK or more — the same dust threshold as above), and a position NFT was minted or transferred to
    him in the transaction, the payment is his: a service took the money, bought WGNK, added the liquidity and handed
    over the position — the WGNK went into his position. The payment is recorded to the sender as a liquidity
    operation, and the address that first received his money is not a party to the transaction (column
    `lp_via_service` names it). The mirror case is an exit through a service; the data has no such case. In a
    transaction with a liquidity operation the settlement by a third party and the valuation by tracked money (below)
    are not applied.
  - *The named exception: the row of a bridge of another network.* The bridge received the WGNK, so by the rule the
    trade is the bridge's. But a bridge is paid through the holders of its wrapped token and only in the WGNK part;
    the money of that row is paid to nobody (section 5b).

  The same rule decides for a contract among the payees: the money of its row belongs to the contract that received
  the WGNK, whether or not it held WGNK at the snapshot (section 5b).

  Not a party to the trade, although its money moves one way. These are parameters of the rule, kept as lists by hand
  (each case was found in the data and is listed by `tools/audit_third_party.py`):
  - pools and addresses that moved other tokens in the transaction;
  - a **converter on the route whose input and output are different addresses** (Maker Lite PSM and its pocket, two
    off-exchange market makers; seven addresses, `ROUTE_HOPS`): counting its payout would count the same money twice;
  - the **block's fee recipient** (`miner` of the block) and a payer whose whole ETH payment went to block fee
    recipients: a tip to the block builder is neither proceeds nor a purchase price. Besides, the addresses of the
    list `BUILDERS` are left out of payers and receivers in every transaction, whether or not they were the fee
    recipient of that block;
  - an address that only received a **gas refund** from the ERC-4337 EntryPoint (`ENTRY_POINTS`);
  - for one seller the proceeds arrive at one address: if several outside addresses received money, the largest one is
    the proceeds and the others are **fees kept by the swap service**;
  - a **recipient of a fee taken in WGNK**: an address with no money that got less than 10% of the WGNK of its side of
    the trade is not a buyer; the whole payment belongs to the main buyer. (In the data such addresses take at most 8.4%.)

  `tools/audit_unattributed_money.py` lists every address — other than pools, routers and other known infrastructure —
  whose money changed by at least 0.01 USD in a transaction without a row of its own (fees of swap services, profit of
  robots, hops of a route) and fails if a sender of a liquidity transaction or a
  recipient of a position NFT is among them.
- **One address is one person.** Addresses are not merged. v0.1 treated addresses linked by a plain WGNK transfer after
  T0 as one owner; such a link is a guess, and a wrong guess deducts one person's gain from another person's payout, so
  the rule was dropped. Its price is stated in [`CRITIQUE.md`](CRITIQUE.md) section 3.5 and computed in
  `model/critique.json` → `one_address_principle`. A private pool and the address its creation event names as the
  creator are counted as one owner (three pairs, `OWN_POOLS`; the calculation stops if the list does not match the
  pool-creation events in the data). This is not a merge of two addresses on a guess: it is the look-through of a pool
  by its own record, the same step as for the Uniswap pools (to the positions) and for the pool of section 5b (to the
  net positions) — here the record names one owner. Money put into one's own pool is not a purchase; the owner's
  whole payout goes to the creator's address. The attacker's addresses are listed by hand with evidence
  (`registers/attacker_addresses.csv`).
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
  formulas at the snapshot, T1 and T2, plus owed tokens and uncollected fees read from contract state. The formulas are
  evaluated in double-precision floating point (`math.sqrt(1.0001 ** tick)`, not the pool's integer TickMath), which
  leaves differences of up to about 1e-6 WGNK against exact integer arithmetic (section 10). Check: positions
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
- `G` = native GNK already delivered by the bridge itself for the owner's burns: for the burns made before the hack and
  completed by the bridge at the upgrade v0.2.17 (4 owners, 6,048.59 GNK; section 5a), and for
  burns after T0 (only the attacker has this).

Window B enters with a share `phi`:
- if `M_B ≤ 0` (a gain): `phi = 1` in every option — gains are always deducted;
- if `M_B > 0` (a loss): `phi = 0` (option 1), `phi = k` (option 2), `phi = 1` (option 3).

`M = M_A + phi · M_B` (applied per currency: each currency's window-B quantity is multiplied by `phi`).

The two windows are counted separately. Inside a window purchases and sales are netted into one result; a gain of
either window is always deducted in full; a loss of window B counts only in the share `phi`. So an address with a gain
before the warning and a larger loss after it has the gain deducted and, in option 1, the loss not refunded — exactly
like every other address with a loss after the warning (CRITIQUE section 3.7).

- If `M > 0`: every currency with a positive net outlay is refunded **in kind**, scaled so that the total equals `M`
  (currencies in which the owner is net positive are offset proportionally); `GNK = max(0, H − G)`.
- If `M ≤ 0`: no money; `GNK = max(0, H + M / p0 − G)`.

Two details of the code that the formula above does not show. The money branch applies when `M` is above half a cent
(0.005 USD), not above zero; below that the owner is treated as `M ≤ 0`. And per currency the payout of option 2 is
never below that of option 1, nor that of option 3 below option 2: where the split by currency would give less, the
amount is raised to that of the previous option. Each of the two changes the amounts of one or two addresses, by
cents (CRITIQUE section 3.7).

The attacker's addresses of the published list (`registers/attacker_addresses.csv`) receive 0.

**One payout threshold: 0.01 USD.** A row is paid if its GNK part is worth at least 0.01 USD at the pre-hack price p0,
or if the money of the row together — USDT, USDC, DAI and ETH, the ETH at the price of the calculation — is more than
0.01 USD. A row that is paid goes out whole: no single currency of it is tested again. A row below the threshold is
not listed: amounts below the threshold are not paid and not reserved. They are shown in
`registers/below_payout_threshold.csv` (113 addresses, 0.50 GNK in all). Up to v0.3 there were two
thresholds of different value (0.5 GNK for the GNK part and 0.01 USD for money), and amounts worth the same were
treated differently; with the single threshold 39 more addresses are paid, 10.42 WGNK v2 in all.

## 5a. Payout form

The formula gives the `GNK` amount in GNK-equivalent (1 WGNK = 1 GNK). Every owner is paid in the form the asset had at
the snapshot; nobody is asked to choose a form, to register an address or to confirm anything. A smart contract is
paid at its own address like any other payee; the one exception is described in section 5b.

- **WGNK in a wallet or in a liquidity position** → **WGNK v2**, the token of the relaunched bridge, one for one, to the
  same Ethereum address (for a position — to its owner). The Ethereum address of every payee is read from the chain, so
  an address that never sent a transaction is paid like any other.
- **WGNK burned on the bridge before the attack and not delivered at the time** (8 burn records of
  4 owners, 6,048.59 GNK) → **paid by the bridge itself**, as native GNK to the Gonka address
  it recorded at the burn. The network upgrade v0.2.17 (governance proposal 124; executed at Gonka height
  7,585,000, 17 Dec 2026) completed these records out of the bridge escrow. A right is paid once: the formula
  deducts GNK delivered by the bridge (`G`), so these burns are not in the register. Against the state before the
  upgrade 1,194.94 native GNK and 762.87 WGNK v2 leave the register, and 3 recipients
  with them. The bridge delivered 4,090.78 GNK more than the formula would have given these owners (CRITIQUE
  section 3.4); the register cannot take that back.
- **GNK locked by a GNK → WGNK request that was never minted** (section 8a) → **native GNK** back to the sender on
  Gonka: at the attack it was GNK, no WGNK existed.
- USDT, USDC and ETH → the same currency to the Ethereum address.

In base units the native part is cut down and WGNK v2 is the checked total minus the native part, so the two forms always
add up. WGNK v2 is assumed to have 9 decimals, as WGNK has, and to be a token at a new address (section 11). Totals by
form: `registers/payout_form_summary.csv`.

**Old and new token.** WGNK v2 is issued only to the addresses and in the amounts of the register. The old token is
not exchanged for the new one in any form: an exchange would honour the unbacked tokens too. WGNK burned on the bridge
after block 26,443,612 gives no right to GNK, whenever the burn is made; WGNK burned before that block is paid once —
by the bridge. The old WGNK contract has no pause: the bridge can be moved to an administrative mode, the old token
stays transferable and gives no rights.

The kind
of every payee address (key address, key address with an EIP-7702 delegation, contract) was re-read from the chain on
16 Dec 2026 (block 26,642,113); `tools/check_payee_addresses.py` re-checks every address and the form (`model/payee_address_check.json`).
The order and timing of the payouts are not part of this method.

## 5b. Contracts among the payees

A payee is an Ethereum address, and some addresses are smart contracts. An address is a contract if it has code and
the code is not an EIP-7702 delegation pointer. This is a property of the address, not an estimate: it was read from
the chain on 16 Dec 2026 (block 26,642,113) for every payee and compared with the kind recorded on 19 Nov 2026, and
for every contract and every address that receives a contract's amount also at the snapshot block. 33 contracts
have an amount of their own, 5,453.43 WGNK v2 in all.

The amount of every row is computed by the unchanged formula of section 5; only the destination is decided here. The
rule of v0.4 replaces the rule of v0.3 completely (what changed: section 14):

1. **Whom the debt is owed to.** The address where the asset lay at the snapshot block — the holder of record. The
   calculation does not look for an “end owner” inside a contract.
2. **How it is paid.** One transfer to that same address — a key address, a wallet or any other contract. No
   verification, no confirmation. The transaction itself is the proof of performance.
3. **The only exception — look-through by the contract's own books.** Where the published code shows that a token sent
   to the address would reach nobody (it is credited to nobody and cannot be taken out), the amount goes by the
   contract's own record of whose tokens it holds: a pool — by the net position (liquidity-share tokens minus
   liquidity-debt tokens); an order-book market — to the makers of the offers; a fee vault — by its accounts; a bridge
   of another network — to the holders of its wrapped token at the snapshot time. Where that holder is itself a pool
   with complete books, the same step is made once more, by the pool's books. A holder on another network is paid
   at the same address on Ethereum only if it is a key address (a contract at the same address on another network is
   not the same owner).
4. **What cannot be delivered is not issued.** A part that rule 3 cannot deliver to an Ethereum address (a holder on a
   network without Ethereum addresses, a contract-holder on another network, fees of a protocol, remainders below the
   payout threshold) stays a row of `registers/contract_amounts_not_issued.csv` with the amount and the reason. The
   same holds for a record of the books that names no address, whichever network it is on: the balances of the
   Uniswap pools above their positions — uncollected protocol fees and a small unexplained remainder — are in the list
   too (1,125.83 WGNK in 3 rows). There is no reserve and nothing to administer. The holder's right
   does not lapse: the payout is assigned by an ordinary governance vote. A right to an amount that was not issued is
   proved by a signature with the key of the address recorded in the list.
5. **No redirection by inference.** Not by `owner()`, not by a “treasury”, not by a chain of calls.

Money in a contract's row follows the rule “whose trade” of section 3: it belongs to the contract that received the
WGNK and is paid at the contract's address under point 2, whether or not the contract held WGNK at the snapshot.

Which point applies to a contract is recorded by hand, with the evidence, in `registers/contract_payee_notes.csv`
(columns `decision` and `reason`). The shares of point 3 are in `registers/contract_beneficiaries.csv`, the
parts of point 4 in `registers/contract_amounts_not_issued.csv`; the table for readers — every contract, its amount
and where it goes — is `model/critique/contract_payees.csv`. The raw answers of the chain are in
`data/raw/eth/contract_evidence.json.gz` (Ethereum: the state at the snapshot block and the state of 16 Dec 2026,
block 26,642,168) and in `data/raw/bridges/bridged_wgnk.json.gz` (the other networks at the snapshot time: Arbitrum
block 525,393,119, HyperEVM block 51,614,095). A contract whose whole amount is below the payout threshold has no
decision row: nothing is paid to it, and it is listed with the other addresses below the threshold.

**What this gives**

| Group | `decision` / `reason` | Contracts | WGNK v2 |
|---|---|---:|---:|
| Wallets (a multisig, smart wallets): paid at their address, as in v0.3 | `pay_contract` / `wallet` | 3 | 287.03 |
| Other contracts: the token is returned to their address | `pay_contract` / `holder_of_record` | 25 | 1,234.90 |
| Both together | `pay_contract` | 28 | 1,521.93 |
| By the contract's own books: the pool (net positions), the market (offers), the fee vault (accounts) | `pay_beneficiaries` / `ledger_pool_shares`, `ledger_offers`, `ledger_accounts` | 3 | 3,494.41 |
| Two bridges of other networks: to the holders of the wrapped token | `pay_beneficiaries` / `wrapped_token_holders` | 2 | 437.09: 239.79 credited to 6 key addresses (239.78 paid to 4), 197.30 not issued |

No contract has the decision `not_paid` (v0.3: 17 contracts, 956.24 WGNK v2 and 40.00 USDT).

**Contracts paid at their own address (point 2).** The 3 wallets and 25 other contracts. Among the
latter: two task contracts of an automation system (425.32 and 14.15 WGNK v2), a fee collector of a protocol (15.42),
a helper of a cross-network swap service (9.90), a fee jar (5.23) and the settlement contract of an exchange protocol
(706.90); 6 contracts with small balances that the single payout threshold made payable (1.80 WGNK v2
together: a staking contract, a second fee collector of the same protocol, two more task contracts of the same
automation system, a fee collector of an exchange protocol and a contract without published code that swaps pass
through); and trading and settlement contracts without published code, operated by keys that called them directly, or
with an owner. In all, the code of 15 of the 25 contracts is not published (56.73
WGNK v2). The settlement contract is new in the register: up to v0.3 the calculation treated
its address as infrastructure, and the fees and surplus that had stayed in it were in no row (C-27). It remains in
the list of intermediaries for trades: it receives its balance of the snapshot, and its own result after the hack is
not computed — the only address treated this way. Nothing shows that a token
sent to one of them is lost, so the token is returned to the address where it lay. What the contract does with it
afterwards is not examined: by the code of the two task contracts, for example, a token leaves them only to the smart
vault of the same system and only under conditions, so a new token may stay there (CRITIQUE section 3.8).

**The pool (point 3, net positions).** The Ammalgam pair `0xd0162a98…`: 2,892.40 WGNK v2 and
113.81 / 122.19 / 161.31 USDT in options 1 / 2 / 3. The pool keeps its books in
tokens of its own. At the snapshot its liquidity-share token was held by three addresses (74,557,932,898 / 21,036,079 /
1,000 units), and its liquidity-debt token (40,019,998,639 units) wholly by the largest of them: that holder had borrowed
liquidity from the pool. The net positions are 34,537,934,259 / 21,036,079 / 1,000 of 34,558,971,338 units, and the
amount is split in this proportion: 2,890.640099 WGNK v2 to `0x57fb0547…` (v0.3, by the share token alone:
2,891.584908) and 1.760607 to the multisig wallet `0x74eb970c…` (v0.3: 0.815844). The 1,000 units of the pool's factory
(0.000084 WGNK v2) are below the payout threshold and are not issued. The units of the two tokens differ by accrued
interest (about 0.08%, which is 0.0016 WGNK between the two holders); no adjustment is made.

**The market (point 3, offers).** GonkaMarketV2 `0xa1e16bc4…`, 600 WGNK v2. The contract's own list of offers shows
whose the tokens are: offers(2) and offers(4), both of one maker, `0xa4a80480…`, hold 300 WGNK in escrow each. The code
is published (Sourcify, exact match); it has no owner and no function that moves a token outside an offer. The amount
goes to the maker — the same result as in v0.3, on a stronger basis.

**The fee vault (point 3, accounts).** AugustusFeeVault `0x00700052…`, 2.011983079 WGNK v2. The vault books fees per
account: `getBalance(WGNK, account)` gives 2.011827327 to `0x45a6e007…` — a smart vault of an automation system, itself
a contract, paid at its address as the holder the books name — and 0.000155752 to a second account (below the payout
threshold, not issued). The vault's `allocatedFees` equals its balance.

**The two bridges (point 3, holders of the wrapped token).** A bridge of another network locks WGNK on Ethereum and
issues a wrapped token on the other network; the holders of the wrapped token are the bridge's own record of whose the
locked WGNK is.

- Wormhole Token Bridge `0x3ee18b22…` held 431.15999168 WGNK. Its own counter `outstandingBridged(WGNK)` = 43115999168
  (8 decimals) equals the balance and the wrapped supply: 238.159991680 on Arbitrum and 193.00000000 on Solana. On
  Arbitrum all but 3,361 base units lay in the Uniswap v4 PoolManager, in one pool (wrapped WGNK / USDC, fee 0.25%)
  with one liquidity position (full range, NFT 205821) owned by the key address `0x824b8734…`; 0.030722183 had accrued
  there as protocol fees. The holder the wrapped token names is thus a pool contract, and the amount goes one step
  further, by the pool's own books. That owner receives 238.129269496 WGNK v2 at the same address on Ethereum (it is already a
  payee of the register). On Solana one wallet holds 192.99999999 and a pool account 0.00000001; they have no Ethereum
  address, so this part is not issued. The Solana part is read from the present state; those accounts have no
  transaction after the snapshot time.
- deBridge gate `0x43de2d77…` held 5.92767249 WGNK: a locked balance of 3.83367249, which backs the wrapped WGNK on
  HyperEVM (supply 3.83367249), and 2.094 of fees collected on Ethereum. On HyperEVM five key addresses held 1.655973857
  in all (the largest 1.631794404); they are paid at the same addresses on Ethereum. The gate itself held 2.09016249
  there (fees collected on HyperEVM) and four contracts 0.087536143; these parts are not issued, and neither are the
  2.094 of fees on Ethereum. The books of the four contracts were not read: together they hold about one cent at the
  pre-hack price. For 2 of the five key addresses the total stays below the payout threshold of
  section 5 (their shares are 0.000326 WGNK v2 in all); they are listed in
  `registers/below_payout_threshold.csv`, like any such address.

A holder of a wrapped token carries its share of the WGNK part only. The money of the Wormhole row (40.00
USDT and fractions of ETH) is not paid — the one named exception to the rule “whose trade” of section 3: the bridge
received the WGNK, so the trade is the bridge's, but a bridge is paid through the holders of its wrapped token and
only in the WGNK part. These are costs of traders who bought WGNK after the hack and sent it on through the bridge: the USDT left two addresses, each of which has a larger trading gain in its own row; the ETH left the wallet of a trading robot whose gain is in the row of its trading contract (as in v0.3).

**Money of a contract's row (the rule “whose trade”, section 3).** Two trading contracts held no WGNK at the snapshot
and have only money in their rows. The 23 purchases of the trading contract `0x0faeb60e…` were paid by another
contract, `0xad2eae16…`; the WGNK went to `0x0faeb60e…`, so the trades are its own and the refund
(0.00 / 41.15 / 254.91 USDT in options 1 / 2 / 3) goes to its address. The purchases were
made after the warning, so option 1 refunds nothing. The trading robot `0xead01808…` was paid for by the key address
that its `owner()` names; the WGNK went to the contract, and the refund (0.00157 ETH) goes to the contract. v0.3
sent the first amount to the multisig wallet that owns both contracts, on the strength of two `owner()` answers, and
the second to the key address that paid. Both were exceptions to the rule that applies to every other purchase paid
by another address; they are dropped (CRITIQUE section 3.8).

**What is not issued (point 4).** 1,323.13 WGNK v2 in 14 rows (about 189 USD), of which
193.00 WGNK v2 is the wrapped WGNK on Solana and 1,125.83 WGNK the balances of the Uniswap pools
above their positions. Every row is in
`registers/contract_amounts_not_issued.csv` with the amount, the reason and the evidence. These amounts are not in the
payout lists and not in the totals.

**Why the rule is fair**

- it rests on an indisputable fact — the address and the balance at the snapshot are on chain; who stands behind a
  contract is not;
- one rule for everyone — a person with a wallet and a protocol with a contract are treated alike;
- a stranger cannot get the compensation — the payment goes only to the address of the snapshot; a redirection along a
  chain could hand it to a third party and leave the loser with nothing;
- nobody is worse off than before the hack — the state of the snapshot is restored;
- the one exception is checkable — the published code and the contract's own books;
- nothing is written off — what cannot be delivered stays a row of the register, the right is kept.

Contracts are not verified case by case, although that is the common practice: the amounts are small (the 25
contracts that are not wallets get 1,234.90 WGNK v2, about 176 USD), a manual review of each address would
cost more than the amounts, and a payment to the address of record cannot reach a third party.

**Looking through a pool, and what is netted.** A pool is looked through by its own record in three places, and the
text should not suggest three different rules. A Uniswap pool is looked through to its positions; the change of a
position is a trade of its owner and is part of the owner's own result (section 5). A private pool whose creation
event names one creator is looked through to that creator; its result is part of the creator's own result
(section 3). The pool of another protocol is looked through by the net positions of its books at the snapshot
(point 3); the share an address receives this way is added to its payout and is not netted with the result of its own
trades — the calculation stops if a listed address has a gain that would have to be deducted (no listed address has
one). The same holds for every amount received under point 3. The amounts of 5 contracts are credited this way
to 10 addresses; 8 of them are paid, the totals of the others stay below the payout threshold. 2 of them are contracts themselves (a multisig wallet and a smart
vault) and are paid at their own address under point 2. Key addresses, including those with an EIP-7702 delegation,
are not classified by this rule.

## 5c. Change of the delivery address when the key of a payee address was stolen

The default of section 5a stays: every payout goes to the address of the register row, and nobody registers or
confirms anything. One case is provided for: a payee whose key is also in someone else's hands. The rule changes where
a payout is delivered; it changes no amount.

A payee address of the register (“address 1”) may name another delivery address (“address 2”) if all three hold:

1. **A transfer before the boundary.** Address 1 itself sent WGNK to address 2 by a direct transfer not later than
   block 26,476,573 (the end of window B, section 2). Exactly: the transaction was sent by address 1; it calls
   `transfer(address 2, amount)` of the WGNK contract; its receipt has the `Transfer` event from address 1 to
   address 2 for at least 1 WGNK (the dust threshold of section 3). Only WGNK counts, at any time in the history of
   the token up to the boundary.
2. **Two signatures.** The request is signed with the keys of both addresses: address 1 and address 2 sign the same
   one-line text off chain (EIP-191 `personal_sign`). It is never a transaction: it moves no funds and gives no
   approvals. The text names both addresses and a recent Ethereum block with its hash, so the signatures cannot be
   older than that block.
3. **Address 2 is an ordinary key address** — not a contract. (An EIP-7702 delegation of a key address is allowed.)

**Two different requests — the payout is not issued.** Every valid request is recorded. If the valid requests for an
address 1 all name the same address 2, the payout of address 1 goes there. If they name different addresses 2, the
payout of address 1 is not sent to anyone: it stays listed, the right is kept, and the payout is assigned by an
ordinary governance vote — as for the amounts of section 5b, point 4. There is no cancel message: a second, different
request does not replace the first. An identical repeat of a recorded request changes nothing.

**No deadlines and no waiting periods.** The outcome is what the list of valid requests says at the moment the payer
reads it.

**No person decides.** Requests are public. Each one is verified automatically by this rule: the eligible pair, the two
signatures, the transfer re-read from the chain on independent nodes (at least two must agree and none may give another answer), the freshness of the block. The page of the
form is in `docs/`; the accepted requests and the outcome per address 1 are public files in `redirects/`, written only
by the verifying job; the rule as the code applies it, the code and its tests are in `redirect_form/`
([`redirect_form/README.md`](redirect_form/README.md)). Anyone can re-check the whole list with one command,
`python redirect_form/tools/verify_requests.py --online --history` (the signatures, the transfers and the blocks on chain,
and that no recorded row was ever removed or changed in the git history); whoever sends payouts runs it before using
`redirects/status.csv`.

**Why these conditions.** A signature with the key of address 1 cannot tell the owner from someone who stole the key:
both hold it. Only something done before the theft and recorded on chain can. The signature of address 2 shows that
whoever files the request controls the address that will receive the payout, so nobody can name a third party's
address. A thief who holds the key of address 1 gains nothing by a second request: the payout is then not issued, not
sent to him.

**Coverage.** 139 of the 1,029 payees have at least one eligible address 2 (195 pairs
“address 1 → address 2”; the list `docs/data/eligible_pairs.json` is built from the transfer log of the package; the
sender and the call of transfers made before the attack, which the package does not hold, were read from Ethereum on
two nodes into `redirect_form/tools/tx_facts.json`). For every other
payee nothing changes. The form is at https://konyakoff.github.io/gonka-wgnk-bridge-compensation/.

**Not covered.** Lost keys: without the key nothing can be signed. An address 1 that is a contract: it cannot make
such a signature. Keys held by an exchange or a custodian. A transfer made through a router or by a smart-account
batch: it is not a direct transfer. Native GNK paid on Gonka — in this version only the refunds of the 29 senders of bridge requests in flight — is not
redirected. A redirect is not followed further:
what is calculated for address 1 goes to address 2 even if address 2 has a request of its own. The result of address 2
is not netted with that of address 1 (principle 5).

The risks that remain are listed in [`CRITIQUE.md`](CRITIQUE.md) section 3.9.


## 6. Option 2 — the ladder K(t)

`k` = average K(t) over the owner's window-B transactions with a money outlay, weighted by the outlay; for a loss on a
liquidity position after T1 the volume-weighted K of all pool swaps in window B is used (0.218; v3 and v4 pools; a
swap in a pool whose other token has no price is not in it).

| Until (UTC) | Last block of the step | K | Notice event |
|---|---|---|---|
| 19 Nov 2026 01:35:41 | 26,445,876 | 1/2 | the warning exists on X only; at 01:35:41 it is repeated in the press (TokenPost) |
| 19 Nov 2026 12:03:00 | 26,449,000 | 1/4 | the warning is in the press; the banner on the project's website is confirmed "no later than" 12:03 |
| 20 Nov 2026 00:24:07 | 26,452,697 | 1/8 | the warning is on every official channel; one full day in every time zone |
| later, up to T2 | 26,476,573 | 0 | |

A step ends with the last block whose time is not later than its second; the calculation compares the time of the
block of a trade with that second.

The fractions are a policy choice within a legally recognised form (see `legal/LEGAL_RESEARCH.md`).
Sensitivity variants in `model/summary_three_options.json`: `v0_ignore_b` (window B ignored entirely, including gains),
`v2_exp` (smooth half-life of one hour), `v2_ladder10` (½, ¼, 10%), `v2_ladder0913` (boundaries +1 h / 09:13:37 / +24 h).
The total protocol top-up moves by at most about 2,500 USD between them.

## 7. Categories (by activity in window A)

`holder` (held, no trades) · `holder_sold` (held, only sold) · `holder_traded` (held and bought) · `buyer` (no pre-hack WGNK,
only bought) · `trader_loss` / `trader_profit` (no pre-hack WGNK, bought and sold) · `lp` (liquidity provider) · `b_only`
(active only after the warning) · `transfers` (no money trades) · `hacker`.

## 8. Bridge reserve

The reserve follows from principle 1: the bridge's books on Gonka record wrapped USDT and USDC for 18 addresses,
and their backing was taken before the snapshot of WGNK. The attacker withdrew 884,150.874884 USDT (block 26,443,610)
and 647.736653 USDC (block 26,443,612) from the bridge contract, so the reserve is taken at the end of block 26,443,609.
On Gonka these back CW20 "wrapped" USDT/USDC (balances read from contract state before the attack and now; totals
reconcile with the stolen reserve; 0.01 USDT is an unpaid withdrawal from 13 Jun 2026). In every option the reserve is
restored in the new bridge; nothing is sent to these addresses.

For information: 276,751 USDT of the reserve back the wrapped USDT of the community-sale contract, which the
network's governance controls; the other 17 holders have 608,048 USD. The top-up is computed for the
whole reserve, and the method makes no decision about the order of payouts (CRITIQUE section 3.6).

Other tokens in the bridge's books (15 SEND, a dust amount of WETH and three tokens that imitate USDT and USDC) are out
of scope of this proposal; their backing is still on the old contract and has to be carried over when the bridge is
relaunched.

## 8a. Bridge requests in flight (GNK → WGNK never minted)

A successful `MsgRequestBridgeMint` on Gonka locks the sender's GNK in the bridge escrow; the sender then mints WGNK on
Ethereum with the bridge signature. Every request carries a bridge request id (event `EventThresholdSigningRequested`,
field `request_id`), and the same 32 bytes are written in the mint event on Ethereum; a request counts as executed only if
a mint with its id exists. 45 successful requests (1,509.96 GNK, 33 senders; 8 of them, 33.9 GNK, made after the
attack) have no mint: every one of the 1,450 genuine mints is matched to a request by its id, these 45 are what remains.
Their GNK is still locked; in every option it is returned to the sender on Gonka as native GNK
(`registers/bridge_requests_in_flight.csv` with the request ids, section 4 of the PDF register): 29 senders above
the payout threshold, 1,509.90 GNK. This follows from principle 1, whatever the date of the request: the
8 requests made after the attack — they were made after the warning as well — are returned for the same
reason as the others: the GNK is locked, no WGNK was minted, and the protocol loses nothing. The bridge escrow
reconciles to the last unit once the 259.5 GNK that the network has already released for mints addressed to the
bridge contract by mistake are counted; the status of each request must still be confirmed against the bridge module
before payout.

## 9. Sources of funds and protocol top-up

Returned by the attacker: 593.435 ETH to the bridge admin Safe `0x1d806d0e…1768` (2-of-3) and 12,900,401.0037 GNK to the
community pool (two `MsgFundCommunityPool` transactions). The 99,599 GNK he had sent to 18
other Gonka addresses were paid into the community pool by 17 of those addresses
(18 contributions on 23–25 Nov 2026; one address had passed its GNK on to another recipient, who
contributed for both), so 13,000,000.003716951 GNK came back against the 13,000,000 taken
(`registers/gnk_returned_to_pool.csv`). **Left in the bridge escrow:** 92,228.17 GNK — the attacker took
13,000,000 of 13,098,243 GNK, and at the upgrade v0.2.17 the bridge paid the burns made before the hack out of the
rest; what remains backs the same holders and is counted as a source. Needs: GNK to back WGNK v2 one for one in the relaunched bridge and for the native refunds; USDT/USDC/ETH to people; the bridge
reserve; the network fees of sending the payouts. Stablecoins are assumed to be bought with the returned ETH at the price of the first data collection
(1,729.15 USD/ETH, Chainlink, 23 Nov 2026). This price is a parameter of the estimate, not a boundary: it did not move with the end of window B.

**Network fees of sending the payouts** are an estimate, one operation per recipient at the gas price of the first
data collection (0.1019 gwei): a transfer of ETH (21,000 gas) to each recipient of ETH; a token transfer (60,000 gas) to
each recipient of USDT, of USDC and of WGNK v2 (883 addresses), and two for the bridge reserve; a swap of ETH into
each stablecoin that has to be bought (350,000 gas, 2 swaps); on Gonka, 0.001 GNK for each of the 29
native transfers (0.03 GNK, added to the GNK needed). In all: 10.90 / 11.44 / 11.59 USD in options 1 / 2 / 3.
Until v0.3 the transfers of WGNK v2 and the Gonka fee were not counted, and three swaps were counted instead of two. **Not included:** the pool fee and slippage of the conversion of
ETH, the overhead of the multisig, the cost of locking GNK in the new bridge — they depend on how and when it is done
([`CRITIQUE.md`](CRITIQUE.md) section 3.6).
 **Protocol top-up** = (GNK needed − GNK returned − GNK left in the bridge escrow) · p0 +
(ETH needed − ETH returned) · ETH price, each bracket not below zero. GNK needed = payouts to owners + bridge requests in flight (section 8a) + the Gonka fee. In option 1: Shortfall: none — 53,681 GNK are left over. The calculation does not set this surplus against the shortfall of ETH: they are different assets, and setting one against the other is a separate decision. (In options 2 / 3 the surplus is 51,257 / 49,821 GNK.) A ±10% move in ETH changes the top-up by ∓96,718 / 96,679 / 96,480 USD in options 1 / 2 / 3, because the 884,799 USD reserve is
repaid out of ETH; converting right after the decision removes this exposure. **The register assumes nothing about who
bears a fall of the ETH price:** every stablecoin claim is listed one for one. As of 2026-12-16 10:11 UTC the ETH has not been
converted (ETH at 1,371.35 USD); the question is open, see [`CRITIQUE.md`](CRITIQUE.md) section 3.6.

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
- Contracts among the payees (`tools/check_payee_addresses.py`, `verify/run.py`): every contract in the register has a
  decision, and none has the decision `not_paid`; a contract is paid at its own address only with the decision
  `pay_contract`; the contract rule conserves the amounts — what the formula gives the contracts equals what is paid
  plus what is not issued (and, for the money of a bridge's row, not paid).
- Every share of `registers/contract_beneficiaries.csv` is checked against the raw data
  (`tools/check_payee_addresses.py`): the shares of the pool are the net positions (share token minus debt token), and
  the pool has no other accounting token in supply; the address paid for the market is the maker of the sell offers
  that hold the contract's WGNK, and their escrow equals its balance; the shares of the fee vault are the balances of
  its accounts, which add up to its allocated fees and its balance; for each bridge, its own books, the wrapped supply
  on the other networks and its balance agree, and the addresses paid are exactly the key-address holders of the
  wrapped token with their units, in the WGNK part only (on Arbitrum — the owner of the only position of the pool,
  with the pool's amount; one base unit of another address is not issued). The parts listed in
  `registers/contract_amounts_not_issued.csv` equal what the shares leave over.
- v0.4, the contracts: every contract was examined from the chain with our own code (the code at the snapshot and now,
  the published source, the addresses the contract names, the full history of WGNK transfers, call traces of the
  transactions that moved WGNK out), except the 6 contracts that the single payout threshold made payable on 16 Dec 2026 (0.10 to 0.45 WGNK v2 each, 1.80 together): they were classified from the names of their published code, their function lists and the owners read on chain, without reading their source line by line, and were not re-checked independently; the facts of the third community review were re-derived, not taken on trust
  (`reviews/community_review_2026-12c/`).
- v0.4, two independent reviewers (separate AI agents): one classified the 26 contracts the register had then from the raw data, our two notes on
  the code and the wording of the rule, without seeing our decisions, and divided the 17 contracts that v0.3 left unpaid the same way — 14 where nothing shows that
  a token sent there is lost, and the fee vault and the two bridges, where the code shows that it reaches nobody; the
  other received only the final table and confirmed from open nodes every number that can be read from the network. Their remarks led to the wording of
  the rule and to the findings D-20 and D-21 (section 14). Both worked before the rule took its final form: the shares
  of the holders of the bridges' wrapped tokens were not part of these two checks.

- v0.4, the re-check of the register of an earlier build, not published (`reviews/independent_recheck_v0.4/round2_register/`). A third reviewer, a separate AI agent with its own code (the code of the model was not imported), rebuilt the register of v0.4 from the published v0.3 and the three decision tables in exact fractions: 20,370 of 20,370 cells match (1,358 addresses × 3 options × 5 currencies: the 1,357 addresses the register had at that time and one that had left it), the paid flags in 4,071 of 4,071 cells, the same 79 changed amounts at 25 addresses, and the 1,319 addresses that the rule does not touch keep every amount. For every contract the paid and the not issued parts add up to the balance of the snapshot (one base unit of the pool is lost to rounding down). All 12 shares were checked against the raw answers of the networks (24 checks of 24), and the state behind them was read again through public nodes of four networks (72 readings on Ethereum at the snapshot block, then Arbitrum, HyperEVM and Solana): no difference. The reviewer found no error in the amounts and questioned three decisions: the step from the bridge's record to the owner of the pool position on Arbitrum, which the text of the rule did not name; the two task contracts, where under the present settings the returned token stays; and the money of the token bridge's row, left unpaid with a reason of one phrase. No amount was changed. The rule now names the second step, the note of the bridge names the addresses the money left and their gains, and all three points are listed among the weak points (`CRITIQUE.md` section 3.8). Smaller remarks were taken into the notes of `registers/contract_payee_notes.csv` (the fee vault, the pool) and into the code (a coefficient shown for one address). After this re-check one more contract entered the register (C-27). A fourth reviewer checked that change alone (`reviews/independent_recheck_v0.4/round3_service_contract/`): the register differs from the re-checked one by one row and nothing else; the balance and its history were read again from the chain (66 settlements, each called by a solver admitted by the protocol); the published code confirms that only such a solver can move a token sent to the contract. Its remarks went into the wording of the note and of the weak points. These re-checks describe the draft of v0.4 as it stood before the corrections C-28, C-29, C-31 and C-32 and before the money of two contracts' rows was moved to the contracts (C-30).

- v0.4, the re-check of the final build (`reviews/independent_recheck_v0.4/round4_final_build/`). A separate reviewer — an AI agent with its own code, without the code of the model — rebuilt the register of this version from the raw files of the package (16 Dec 2026), in exact fractions and with Uniswap's integer TickMath for the liquidity positions: 20,340 of 20,355 cells match (3 options × 5 currencies for each of 1,357 addresses), the paid flags in 4,071 of 4,071 cells, the number of recipients and the protocol top-up in every option, and the same 213 amounts changed against v0.3 at 71 addresses; each of the corrections C-28 … C-32 was checked against the raw data. It found no error in the amounts. The other 15 cells belong to 5 liquidity providers and differ in the last digits — at most 0.00000085 WGNK, and one base unit of USDT: the model computes the content of positions in floating-point arithmetic, the reviewer in exact integer arithmetic; the same values were already in v0.3, and no paid flag, recipient count or top-up changes. The reviewer questioned five decisions, none of which changes an amount by more than cents: the positions in floating point and the coefficient shown for the recipients of a pool's share (both are now described: `METHODOLOGY.md` section 3, `DATA_DICTIONARY.md`), the refund of the liquidity provider of the pool of the sale at the end of window B (named in `CRITIQUE.md` section 3.7), the record of the upgrade v0.2.17, still provisional on the day of the check (it was replaced by the record read from the network after the upgrade, and no amount changed), and the two hand-made tables of decisions on contracts, which it applied as given and did not re-derive from the chain: the decisions of 13 Dec 2026 were checked by the earlier rounds, the 6 contracts that the single payout threshold made payable on 16 Dec 2026 were not re-checked independently. Its report also names the ETH price of the estimate as a parameter, not an error (`CRITIQUE.md` section 3.6).
- History: the contract rule of v0.3, now replaced, was re-checked against the chain by a third reviewer, through other
  nodes; five decisions were changed after it (`reviews/independent_recheck_v0.3/`, round 3).
- Two runs of the calculation give bit-identical tables (addresses inside a transaction are processed in a fixed order).
- Independent recomputation of v0.3, as it stood before its rule on contracts (C-21), from raw data by a separate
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
- **Pools whose other token is outside the set of currencies** (AURS, UDS). The set — USDT, USDC, DAI, ETH — is a
  parameter of the method. AURS has no confirmed price. UDS does have one in the package's own receipts (it is
  swapped for USDC at about 1.001); it is left out because it is not in the
  set, not because it cannot be priced. A swap in such a pool is not in the market weight K of option 2 and would
  not be in p0, and what a liquidity position in such a pool earned or lost in that token is not seen — the provider
  of the WGNK/UDS pool has a loss in UDS that the calculation does not count. 15 buyers paid
  in a token outside the set (1,359.57 USD of purchases); their refund is in USDT, by the money
  that reached the WGNK pool, and what was lost on the hops before the pool is not refunded. Valuing all 16 such swaps of
  window B would move three payouts of option 2 by under 0.03 USDT in total; for one buyer who put his WGNK into another
  address's position in such a pool the unseen proceeds are up to about 42 USD in option 3 (estimates of the independent
  reviewer; the price of AURS is not confirmed).
- **A service that pays for several users.** Where a contract pays for the purchases of another address and the senders
  of the transactions differ, the transaction does not show whose money it was. The rule of section 3 does not ask:
  the refund goes to the address that received the WGNK. In the one such case — a trading contract whose 23 purchases
  were paid by another contract and started by eight different senders — it goes to the trading contract (section 5b,
  CRITIQUE section 3.8).
- Two more Uniswap v3 pools with WGNK exist (WGNK/WETH 0.3% `0xfaa8177f2041bef63bb6c4ec4dfd3e80394fd8c2` and WGNK/USDT
  0.05% `0xfeb94ae4574318315486a0d73d1c6cbd132b554b`). They had no event in the 200,000 blocks before the attack or in
  the two windows and held dust at the first data collection, so they are not read.
- Transactions in which Uniswap only collected its protocol fee from the v3 pools (14 in the two windows, 126.95 USDT)
  are not in the transaction set; positions are valued by their own state, so no payout depends on them.
- The network fees of sending the payouts are an estimate (section 9); the real figure depends on how the payouts are
  sent and on the gas price of that day.
- The proceeds of one market-making robot are understated by about 570 USD in four transactions with several sources of
  WGNK; its payout is zero either way, only the “profit kept” figure is affected.
- Uncollected fees of v4 positions and the ETH leg inside positions are approximated; the reconciliation gap is shown above.
- Address ownership was not established and addresses are not merged: a person who moved WGNK to a second address and
  sold from there is paid for the holdings and keeps the proceeds (CRITIQUE section 3.5). A calculation error can be
  reported at any time; a report is accepted if it names a transaction of the calculation set that was misread or
  missed; a payment by a separate transaction, a second wallet or an off-chain arrangement does not change a payout
  (PROPOSAL section 7).
- **Only Ethereum is counted — a parameter of the rule.** Holders of wrapped WGNK on other networks receive the WGNK
  part of the snapshot (section 5b). What happened on those networks after the hack — the loss of a liquidity
  provider there, the gain of someone who brought cheap WGNK there — is not computed: the data of those networks are
  not in the package. For scale: the only pool position on Arbitrum lost about 25.79 USDC net between the
  snapshot and 13 Dec 2026.
- **Lists kept by hand are outside the automatic check.** `verify/run.py` reproduces the register from the same lists
  and constants the model uses — the intermediaries (`INFRA`), the converters of a route (`ROUTE_HOPS`), the block
  builders (`BUILDERS`), the entry points (`ENTRY_POINTS`), the private pools (`OWN_POOLS`), the attacker's addresses,
  the decisions on contracts — so an error in a list is not caught by it. The lists are checked by reading; every
  entry has its evidence in the code or in the registers.
- Contracts among the payees (section 5b; CRITIQUE section 3.8). The classification is made by hand and dated
  13 Dec 2026 (16 Dec 2026 for the contracts that the single payout threshold added); it can be wrong. A token returned to a contract may stay there unused: the code of 15 of
  the 25 contracts that are not wallets is not published, and the largest amount (425.32 WGNK v2) lies in a
  task contract that passes a token on only under conditions. That “a token would reach nobody” is established by
  reading the published code, not by a test run; it holds for the present code and without an action of the
  contract's administrator. The holders of the wrapped tokens are read on other networks (Arbitrum, HyperEVM) through
  nodes that serve historic state, and the Solana part from the present state. What is not issued (1,323.13 WGNK v2)
  stays unpaid until someone comes forward; there is no deadline and no reserve.
- WGNK v2 does not exist yet: this part of the payout waits for the relaunch of the bridge. Its token is assumed to
  have 9 decimals and to be a token at a new address. The public record of the development points that way: the
  deployed bridge is the token contract itself, it cannot be upgraded or paused, and the open work on the bridge in
  `gonka-ai/gonka` speaks of a new contract registered through governance (pull requests 1551 and 2302, read on
  13 Dec 2026). The method states the rule — WGNK v2 is issued only to the addresses and in the amounts of the
  register, and the old token is not exchanged (section 5a) — but neither the address of the new token nor the
  technical way of issuing it is announced; that is for the team that relaunches the bridge. If the token
  were kept at the old address, a payment to a bridge would restore its backing by itself, and the exception for
  bridges would not be needed.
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
C-20 p0 over all pools: 0.142881 → 0.142737 (section 2); C-21 a rule for the contracts among the payees (replaced in
v0.4, section 14). 45 addresses changed, 139 amounts. This comparison is history; it is kept as published.

## 14. What changed since v0.3

v0.4 has two layers. The first answers the third community review (11 Dec 2026, remark 3.1): a community member
re-checked the 17 contracts that v0.3 left unpaid and showed that for most of them the owner of the tokens can be
established; only the destination of a contract's amount changed (section 5b). Three findings of that layer are our
own (D-20, D-21, D-22). The second layer comes from an internal review of an earlier, unpublished build of v0.4
against its own rules (13 – 16 Dec 2026) and from two facts that happened after the first data collection. Corrections (numbering as in
`CHANGELOG.md` and `registers/changes_vs_v0.3.csv`; the reason of every change is in
`registers/change_reasons_v0.4.csv`):

- C-22 — a contract that is not a wallet is paid at its own address, as the holder of record (14 addresses);
- C-23 — the amount of the fee vault goes to the account its own books name (1);
- C-24 — the amounts of the two bridges go to the key-address holders of the wrapped tokens; the rest is not issued
  (4);
- C-25 (D-20) — the pool is split by the net position, not by the share token alone (2);
- C-30 (D-21) — the money of a contract's row belongs to the contract that received the WGNK and is paid at its
  address — not to the wallet that owns the contract and not to the address that paid (the one rule “whose trade”,
  section 3; 4 addresses);
- C-27 (D-22) — a service contract that held WGNK at the snapshot is a holder of record: the settlement contract of an
  exchange protocol, treated as infrastructure up to v0.3, is paid at its own address (1);
- C-28 — the 99,599 GNK that the attacker had sent to 18 other addresses were paid into the
  community pool by recipients of that GNK; the return of GNK is complete. No amount of the register changes; the top-up
  falls (section 9);
- C-29 — the upgrade v0.2.17 was executed, and the bridge itself paid the 8 burns made before
  the hack; they leave the register as already delivered, term `G` of the formula (3 addresses);
- C-31 — the end of window B is a rule: block 26,476,573, the first publication of the compensation rules, instead
  of the block of the first data collection (4 addresses, sections 2 and 6); with the one sale it adds, the
  volume-weighted K of the pool swaps of window B, which option 2 applies to liquidity positions, becomes
  0.2175681 (v0.3: 0.2176024);
- C-32 — one payout threshold of 0.01 USD instead of two (39 addresses, section 5);
- C-33 — rows for information, no amount: the snapshot block of the bridge reserve, the part of the reserve owed
  to the community-sale contract, the balances of the Uniswap pools above their positions among the parts not issued.

1 address has two reasons at once and is counted under both codes.

Changes of wording that move no amount: principle 1 now covers the bridge reserve and the requests in flight, and the
reserve has its own snapshot block (sections 1, 2, 8, 8a); the separate count of the two windows is written in the
principles (sections 1 and 5); one rule “whose trade” replaces four separate decisions (section 3); the balances of
the Uniswap pools above their positions are listed among the parts not issued (section 5b); the rules on the old
token and on burns after the snapshot (section 5a); the change of the delivery address when a key was stolen
(section 5c); block numbers with times for every moment (sections 2 and 6).

Unchanged: the formula, the three options, the start of the windows and the warning as the dividing line, p0 and the
rule “one address is one person”. The form of payout changed in two points: the register no longer pays native GNK for
WGNK burned before the attack — the bridge paid those burns itself (C-29, section 5a) — and the delivery address
may be changed when the key of a payee address was stolen (section 5c).

71 addresses change against v0.3, 213 amounts. Recipients: 982 / 1,021 / 1,029 in
options 1 / 2 / 3 (v0.3: 929 / 968 / 976). Protocol top-up: 152,884 / 156,013 /
169,425 USD (v0.3: 158,643 / 162,118 / 175,735). The GNK part changes by −481.58 GNK in
option 1.
