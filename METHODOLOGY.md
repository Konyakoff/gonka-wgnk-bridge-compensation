**English** | [Русский](METHODOLOGY.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Methodology — compensation after the WGNK bridge hack (18 Nov 2026)

Version 0.2 of 9 Dec 2026 (v0.1 was published on 23 Nov 2026; the differences are listed in section 12 and in
[`CHANGELOG.md`](CHANGELOG.md)). All times are UTC. All amounts are computed from on-chain data (`data/raw/`) by the code in
`code/`; nothing is entered by hand. The weak points of this method are listed in [`CRITIQUE.md`](CRITIQUE.md). No paid AI services were used for the calculation.

## 1. Principles

1. **What was yours before the hack is yours.** WGNK held at the last block before the unbacked mint is honoured one for one
   in the form it had: WGNK v2 to the same Ethereum address (section 5a).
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
- Pre-hack price **p0 = 0.142881 USD per WGNK**: volume-weighted price of all 118 swaps in the four tracked WGNK/USDT pools
  during the 24 hours before T0 (36,124.39 USD / 252,829.34 WGNK).

## 3. Who is an owner

- Balances come from the complete log of WGNK `Transfer` events (`wgnk_transfers`). Check: the sum of balances equals the
  contract's `totalSupply` at the snapshot and at T2 to the last unit.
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
- **One address is one person.** Addresses are not merged. v0.1 treated addresses linked by a plain WGNK transfer after
  T0 as one owner; such a link is a guess, and a wrong guess deducts one person's gain from another person's payout, so
  the rule was dropped. Its price is stated in [`CRITIQUE.md`](CRITIQUE.md) section 3.5 and computed in
  `model/critique.json` → `one_address_principle`. The only exception is a fact recorded on chain: a private pool and the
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
the snapshot; nobody is asked to choose a form or to register an address.

- **WGNK in a wallet or in a liquidity position** → **WGNK v2**, the token of the relaunched bridge, one for one, to the
  same Ethereum address (for a position — to its owner). The Ethereum address of every payee is read from the chain, so
  an address that never sent a transaction is paid like any other.
- **WGNK burned on the bridge before the attack and not yet delivered** (6,049 WGNK of 4 owners) → **native GNK** to the
  Gonka address the bridge recorded at the burn: these owners had already left WGNK. After deductions this is 1,195.80 GNK
  to 3 addresses in every option.
- An owner with both gets the amount split in proportion to the two parts of `H`.
- **GNK locked by a GNK → WGNK request that was never minted** (section 8a) → **native GNK** back to the sender on
  Gonka: at the attack it was GNK, no WGNK existed.
- USDT, USDC and ETH → the same currency to the Ethereum address.

In base units the native part is cut down and WGNK v2 is the checked total minus the native part, so the two forms always
add up. WGNK v2 is assumed to have 9 decimals, as WGNK has. Totals by form: `registers/payout_form_summary.csv`. The kind
of every payee address (key address, key address with an EIP-7702 delegation, contract) was re-read from the chain on
9 Dec 2026; `tools/check_payee_addresses.py` re-checks every address and the form (`model/payee_address_check.json`).
The order and timing of the payouts are not part of this method.

## 6. Option 2 — the ladder K(t)

`k` = average K(t) over the owner's window-B transactions with a money outlay, weighted by the outlay; for a loss on a
liquidity position after T1 the volume-weighted K of all pool swaps in window B is used (0.218; v3 and v4 pools).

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
13,000,000 of 13,098,243 GNK; the remainder backs the same holders and is counted as a source. Needs: GNK to back WGNK v2 one for one in the relaunched bridge and for the native refunds; USDT/USDC/DAI/ETH to people; the bridge
reserve; gas. Stablecoins are assumed to be bought with the returned ETH at the price at calculation time
(1,729.15 USD/ETH, Chainlink, 23 Nov 2026). **Protocol top-up** = (GNK needed − GNK returned − GNK left in the bridge escrow) · p0 +
(ETH needed − ETH returned) · ETH price. GNK needed = payouts to owners + bridge requests in flight (section 8a). A ±10% move in ETH changes the top-up by roughly ∓100,000 USD, because the 884,799 USD reserve is
repaid out of ETH; converting right after the decision removes this exposure. **The register assumes nothing about who
bears a fall of the ETH price:** every stablecoin claim is listed one for one. As of 2026-12-09 06:21 UTC the ETH has not been
converted (ETH at 1,419.54 USD); the question is open, see [`CRITIQUE.md`](CRITIQUE.md) section 3.6.

## 10. Checks (all in `model/`)

- WGNK supply from the transfer log = `totalSupply` at the snapshot and at T2 (difference < 1e-8).
- Liquidity positions = pool balances at the snapshot (see section 3).
- For every owner and option: GNK payout equals the formula; money is paid only when `M > 0`.
- Option 1 ≤ option 2 ≤ option 3 for every owner; owners without window-B activity get identical payouts in all options.
- Gonka address derived from the Ethereum public key equals the owner recorded by the bridge in 1,154 of 1,154 burns.
- Completeness of the raw data, checked by `verify/run.py`: internal ETH transfers for every transaction, the fee
  recipient of every block, the request id of every successful bridge request, the full list of WGNK mint events.
- Two runs of the calculation give bit-identical tables (addresses inside a transaction are processed in a fixed order).
- Independent recomputation of v0.2 from raw data by a separate reviewer with its own ledger of movements and its own
  formula: all 1,350 addresses × 3 options × 5 currencies match, and every non-zero amount in base units equals the exact
  floor in rational arithmetic (see `reviews/independent_recheck_v0.2/`).
- Independent recomputation of v0.1 from raw data by a separate reviewer (see `reviews/non_lp_recompute/`).
- Self-audit: `CRITIQUE.md`, `model/critique.json` — the price of the rule “one address is one person” and off-exchange deals, supply reconciliation, bridge requests in
  flight, profit kept, concentration, cut-off sensitivity, pending bridge claims, p0 and ETH sensitivity; an independent
  recomputation of liquidity positions and an adversarial review of the draft by two separate reviewers (`reviews/`).

## 11. Limitations

- Trades settled in tokens other than USDT/USDC/DAI/ETH are valued by tracked money of the same transaction (section 3);
  slippage and fees on the hops before the pool are not refunded. The thresholds of these rules (10% for a fee in WGNK,
  90% and 50% of the pool leg, the factor of four) are chosen from the data, not derived from a principle.
- The proceeds of one market-making robot are understated by about 570 USD in four transactions with several sources of
  WGNK; its payout is zero either way, only the “profit kept” figure is affected.
- Uncollected fees of v4 positions and the ETH leg inside positions are approximated; the reconciliation gap is shown above.
- Address ownership was not established and addresses are not merged: a person who moved WGNK to a second address and
  sold from there is paid for the holdings and keeps the proceeds (CRITIQUE section 3.5). An objection window is proposed.
- Some payees are contracts (a bridge of another network, a pool outside Uniswap): the beneficiary is behind the contract
  and the register does not say who it is; a token sent to such an address may be stuck (CRITIQUE section 3.8).
- WGNK v2 does not exist yet: this part of the payout waits for the relaunch of the bridge, and its token is assumed to
  have 9 decimals.
- Trading in pools not containing WGNK directly (e.g. derivative venues) is out of scope; none was found.
- Discord announcements of the project could not be checked; an earlier explicit warning there would move T1 earlier.
- The ETH price used for the top-up is a snapshot; the final figure depends on the conversion date, and who bears a fall
  of the price is not decided.

## 12. What changed since v0.1

The three options, the windows, p0 and the formula are unchanged. Corrections (numbering as in `CHANGELOG.md` and
`registers/changes_vs_v0.1.csv`): C-1 internal ETH transfers for every transaction; C-2 route converters are not payers,
service fees are not proceeds; C-3 the block's fee recipient is not a party; C-4 bridge requests matched by request id;
C-6 pool legs of Uniswap v4, the EntryPoint, trades settled by a third party in an untracked token; C-8 a tip is not a
purchase price; C-9 a recipient of a fee in WGNK is not a buyer; C-10 a private pool and its creator are one owner;
C-11 valuation rules of section 3; C-12 gas refunds; C-13 K with v4 pools; C-14 exact rounding of base units; P-1 one
address is one person; P-2 pre-hack WGNK is paid as WGNK v2 to the Ethereum address (section 5a; amounts unchanged). Base units: an amount is cut down (never rounded up) to 6 decimals for USDT and USDC and to 9 for
GNK and ETH; a sum of token amounts that differs from a round value only by binary noise of the float is taken as that
value (v0.1 lost one base unit in 78 cells this way).
