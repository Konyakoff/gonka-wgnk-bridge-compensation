**English** | [Русский](CRITIQUE.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Critique of the method — weak points and open questions

Status: 9 Dec 2026, version 0.2. This file is written against ourselves: it lists where the method is weak, whose
interests may not be covered, what was wrong in the published v0.1 and has been corrected, and what cannot be settled from
on-chain data. Figures are for option 1 unless stated; every figure is reproducible from `model/critique.json` and the CSV
files in `model/critique/`. The reviews behind this file are in `reviews/`: three independent reviews of v0.1, a community
member's review of the published register, and an independent re-check of v0.2 in three rounds.

## 1. Summary

| # | Weak point | Size | Kind | What we did |
|---|---|---|---|---|
| 1 | The ETH price: the attacker's return is still held in ETH | return worth 842,405 USD on 2026-12-09 06:21 UTC against 1,071,794 on arrival; top-up 332,000 instead of 158,825 USD | open decision | disclosed with the three ways to allocate the loss; not in the register |
| 2 | Traders keep profit made during the hack | 102,471 USD, 131 owners | policy | disclosed; the slogan "nobody profits" carries a note |
| 3 | The dividing line is generous to those who bought after the hack was public | 107,761 of 122,254 USD refunded to traders | policy | disclosed with the alternative figure |
| 4 | Payouts are concentrated | one address: 29.8% of the GNK part, 43.0% of money | policy / verification | disclosed; liquidity positions recomputed independently |
| 5 | Bridge claims for unbacked WGNK are pending, old tokens still transferable | 1,280,942 WGNK, 39 owners | risk | disclosed; cancellation proposed as a precondition of payout |
| 6 | One address is one person: a gain on a second address is not deducted | +888.68 USD of payouts against the old rule | policy, cannot be settled on chain | rule adopted in v0.2; price disclosed address by address |
| 7 | Errors found after publication of v0.1 | 63 payees, 157 amounts; top-up 158,074 → 158,825 USD | calculation errors | **fixed** (section 2) |
| 8 | Rules with thresholds chosen from the data | cents to tens of USD | judgement | disclosed (section 3.7) |
| 9 | Contracts among the payees | 27 contracts, 4,744.73 WGNK v2 | cannot be settled by the register | disclosed and flagged per address; needs a decision |
| 10 | The GNK part is paid in the token of a bridge that is not relaunched yet | 13,037,329 WGNK v2 to 845 addresses | dependency | disclosed (section 3.8) |

## 2. Corrected in v0.2 (errors found after publication)

A community member checked the published register row by row and reported six wrong rows and a wrong list of bridge
requests. Every remark was confirmed. We corrected the causes, not the rows, and re-checked the corrections with an
independent reviewer; that re-check found ten defects in our first corrections, all of them fixed as well.

| Group | Payees | Change in payouts, USD (options 1 / 2 / 3) |
|---|---:|---|
| The six rows of the community review | 6 | -165.92 / -174.36 / -187.40 |
| The same causes at other addresses | 49 | +28.14 / +51.64 / +96.74 |
| One address is one person (a rule, not an error; section 3.5) | 8 | +888.68 / +860.05 / +669.46 |
| **All** | **63** | **+750.90 / +737.33 / +578.81** |

The causes (numbering as in `CHANGELOG.md`; every changed amount with its cause is in `registers/changes_vs_v0.1.csv`):

1. **Internal ETH transfers were collected for 1,309 of 3,040 transactions** (only where ETH "could have moved"). Sales
   through Uniswap v4, which settles in native ETH by an internal transfer, looked like free transfers of WGNK: four rows
   of the review were sellers whose proceeds were missing. Collected for every transaction; `verify/run.py` now fails if
   a record is missing.
2. **A converter on the route was counted as a second payer.** The rule "a third party paid" took any address with a
   one-sided money flow for a payer; a converter whose input and output are different addresses (Maker Lite PSM, two
   off-exchange market makers) fits that description, so one payment was counted twice — every DAI payout of v0.1 was
   such a double count. Fees kept by a swap service were counted as the seller's proceeds for the same reason.
3. **Tips to block builders were counted as proceeds or as a purchase price.** A list of six builder addresses was used
   where the data has 23 block fee recipients. The fee recipient is now read from the block; a payer whose whole payment
   reached block fee recipients paid a tip. In the Wormhole row this goes one step beyond the reviewer's figures (two
   more tip-only transactions; 0.35 USD in option 3).
4. **Bridge requests were matched to mints by address and amount**, and the mint table lacked the first two mints: 16
   listed requests had in fact been minted and 14 unminted ones were missing. The refund per sender was right; the list
   was not. Matched by request id now (45 requests, 27 senders, 1,509.70 GNK — the same refund).
5. **Trades settled in a token outside USDT/USDC/DAI/ETH were not valued** when the token was paid by a service for the
   user, or when no Uniswap WGNK pool took part: one buyer of 10,957 WGNK for 134.21 USDC was not in the register at all,
   and two sellers were refunded purchases they had already sold. Pool-leg valuation also used one Uniswap v4 pool out
   of 25.
6. **Recipients of a fee taken in WGNK were treated as buyers** and received a share of the payer's money; nine fee
   wallets were paid, and their buyers were credited less than they had paid.
7. **A private pool and its creator were different owners**: the creator's deposit into the own pool was a loss, the
   pool's income stayed "with the pool".
8. **Smaller ones:** a gas refund from the smart-wallet entry point counted as a payment; the market weight of option 2
   computed without v4 pools (0.220 → 0.218); amounts in base units one unit too low in 78 cells (binary noise
   before rounding down).

Before the publication of v0.1 six other errors had been corrected (bridge escrow left out of the sources, bridge
requests in flight, the payee of a multi-address owner, trades in untracked tokens, liquidity operations without a WGNK
movement, option 1 ≤ 2 ≤ 3 per currency); they are described in `CRITIQUE.md` of tag `v0.1-draft`.

## 3. Open weak points

### 3.1 Someone did profit (102,471 USD)
127 owners with no pre-hack WGNK ended with more money than they spent (99,420 USD); 4 holders took out
3,051 USD more than their holdings were worth at the pre-hack price (their payout is zero, the excess stays). The ten
largest hold 77%; the largest, a trading bot, 23,260 USD. This equals 65% of the protocol top-up: the cheap
WGNK they sold were bought by people who are now refunded. The protocol cannot claw this back. The attacker kept
13.3 ETH and 99,599 GNK. The figure is a lower bound: robots that stood between a pool and a person and took the
difference have no WGNK movement of their own and are not in it, and the proceeds of one market-making robot are
understated by about 570 USD (METHODOLOGY section 11). List: `model/critique/profit_kept.csv`.

### 3.2 The line at the official warning is generous
Among owners without liquidity positions, option 1 refunds 122,254 USD to 149 owners. With the line at the first public
alert (Blockaid, 18:28 UTC on 18 Nov) it would be 14,493 USD to 54 owners; with the line at 22:30 (a dozen outlets) the total differs from the line at the warning by
1,092 USD only. Purchases in window A: 209,633 USD, of which 52,861 USD before the alert. Liquidity providers are
not affected by the choice (their USDT was bought out in the first minutes). Counter-argument: nobody is obliged to follow
security firms on X, and the project itself was silent until 00:24:07. The project's Discord was not checked; an earlier
explicit warning there would move the line.

### 3.3 Concentration
The largest recipient, a liquidity provider, receives 3,886,258 WGNK v2 and 126,431 USD — 29.8% of the whole GNK part, 43.0% of all
money, 31.6% of all value. 14 liquidity providers together: 36.8% of the GNK part and 58.6% of money. The ten largest recipients:
60% of value; the median payout is 56 USD and 554 of 946 paid addresses get less than 100 USD. The calculation is
formally consistent — these addresses held the liquidity the attacker bought out — but an error here costs more than in all
small payouts together, and whether any large recipient is related to the project team is not known to us. We propose that
the largest recipients confirm their address by signature and disclose any such link. Liquidity positions were recomputed
for v0.1 by a separate reviewer without access to the model code, directly from Ethereum contract state at the three
blocks: all 200 positions, 544 position-block rows, 45 owners — no mismatch; the position table is numerically the same in
v0.2. See `reviews/lp_recheck/REPORT.md`. List: `model/critique/top_recipients.csv`.

### 3.4 Pending bridge claims and "voided" tokens
After the attack 39 owners (the attacker excluded) burned 1,280,942 cheaply bought WGNK on the bridge to receive native GNK; the
bridge records are `BRIDGE_PENDING` — not executed and not cancelled (183,022 USD at the pre-hack price; the largest
claim is 500,000 WGNK). 15 of these owners also receive a money refund (26,353 USD). The model treats these claims and all
post-hack WGNK as void, but that is a statement on paper until governance cancels the claims and the old contract is
stopped: 11,639,990 unbacked WGNK are still in wallets and transferable (liquidity left in the old pools at the
freeze: 1,003 USD, so selling them is hardly possible right now). Separately, 6,049 genuine WGNK burned before
the hack await delivery (5,007 of them are records 41–135 days old); they are in the register and must be paid once —
by the bridge or by the register, not both — as native GNK, because these owners had already left WGNK. The
bridge records behind them are still pending: paying by the register has to go together with cancelling the records,
otherwise the bridge can deliver the same GNK a second time. The same holds for the one owner whose payout is reduced to
zero by his trading gain: his records for 4,001 WGNK have to be cancelled, not executed. List: `model/critique/pending_burns_after_attack.csv`.

### 3.5 One address is one person
v0.1 treated addresses linked by a plain WGNK transfer after the attack (no money in the transaction) as one owner and
deducted one address's gain from another address's payout. A link of this kind is a guess: such a transfer also happens
between different people (a gift, a deal settled off chain, a deposit to a custodian). If the guess is wrong, an
innocent holder is paid less because of a stranger's trade — and he cannot disprove it. v0.2 therefore merges nothing:
a gain is deducted only from the address that made it. 45 groups of 100 addresses are no longer merged (58 of the 67
address pairs with such transfers would have been merged under the old rule). The only merge left is a fact recorded on
chain: a private pool and the creator named in its creation event (three pairs).

The price of the rule, computed by running the same data with the old rule (`model/critique.json` →
`one_address_principle`, `model/critique/plain_transfer_links_not_applied.csv`): payouts are higher by 888.68 USD in
option 1 (5 addresses change, 4 get more), 860.05 USD in option 2 and 669.46 USD in option 3 (8 addresses, 5 get more by
679.43 USD and 3 get less by 9.97 USD). Two addresses account for almost all of it: `0x34b9a31cd689bb73707f671b4cededad87afd99f`
(+668.46 USD) and `0x4fa15a23bc907a05980d024ad296c749756ed86e` (+219.22 USD) — each is a pre-hack holder linked by a transfer of
WGNK to an address that traded at a profit after the hack; the holder's own WGNK were not sold. If each pair is one
person, that person keeps the trading profit and is paid in full for the holdings.

What we checked for the old rule still stands as evidence: the USDT/USDC/DAI/ETH history of all 104 addresses involved
from two days before the attack to the freeze shows money moving between the two addresses in 21 pairs, and against
the direction of the WGNK in 11 (7,245 USD in total); by timing and amounts these look like top-ups of an owner's
own trading wallet, not sales. So many of the links probably are one person — but "probably" is not enough to reduce
somebody's payout. What cannot be seen at all: payment off chain; one person with two wallets that never touched each
other. Mitigation: an objection window and signatures for disputed addresses. List: `model/critique/plain_transfer_pairs.csv`.

### 3.6 The ETH price — an open decision, not part of the register
The attacker converted everything he took into ETH (the bridge reserve at 1,769.43 USD per ETH) and returned ETH.
On the day of the return ETH was 1,806.08 USD and the return was worth 1,071,794 USD. As of 2026-12-09 06:21 UTC the
ETH has not been converted (the multisig has made 2 transactions in its whole life), ETH is 1,419.54 USD and
the return is worth 842,405 USD — 229,389 USD less (21.4%). Claims in ETH are paid in ETH and do not
depend on the price. Claims in stablecoins — 235,305 USD to people and the 884,799 USD bridge reserve
that backs bridged USDT/USDC of 18 holders on Gonka — have to be bought with ETH.

The register lists every stablecoin claim one for one and the top-up in this repository is computed at the ETH price of
the data freeze (1,729.15 USD): 158,825 USD in option 1. At the current price it would be 332,000 USD
(options 2 and 3: 335,405 and 348,667 USD). Measured from the attacker's conversion rate, the fall of
ETH adds 195,707 USD to a shortfall of 130,384 USD that existed anyway. Who bears the added part is
for the community to decide; three ways are on the table (option 1 figures):

| Way | Stablecoin claims are paid | Community pool pays in total | Share of the pool |
|---|---|---:|---:|
| 1. The community pool bears it | in full | 332,000 USD | 2.26% |
| 2. Holders of stablecoin claims bear it pro rata | cut by 17.5% (people lose 41,113 USD, reserve holders 154,594 USD) | 136,293 USD | 0.93% |
| 3. Half and half | cut by 8.7% | 234,146 USD | 1.60% |

Things that matter for the choice and are visible in the data: the ETH lay on the bridge administrator's multisig while
it fell, not with the claimants; three addresses hold about 90% of all stablecoin claims (one account with 607,254 USDT of
the reserve, the governance-controlled community-sale contract with 276,751 USDT, and one liquidity provider), so the
choice is mostly about them; the community-sale contract is the community's own money, so under way 2 the community still
bears that part (48,354 USD). Nothing is sent to the reserve holders — the reserve is restored in the bridge —
so a cut of the reserve needs a mechanism of its own (reduce balances on Gonka by governance, or leave the bridged
stablecoins partly unbacked). Every further 1% move of ETH changes the figures by about 8,000 USD until the ETH is
converted. The share of the pool is taken at the pre-hack GNK price, against the pool without the GNK the attacker
returned (those are owed to WGNK holders).

### 3.7 Smaller assumptions
- **Third-party settlement.** For 64 owners the purchase (or sale) was paid by an intermediary in the same transaction (relayers,
  CoW Swap); the refund currency and the payee are inferred from that transaction (4,163 USD net in window A).
- **Thresholds chosen from the data.** A no-money address with under 10% of the WGNK of its side is a fee recipient
  (the largest such share in the data is 8.4%); a single main buyer with at least 90% of a pool leg gets the whole leg;
  an outside receiver of at least 50% of a pool leg is the seller's payout address; attributed third-party money is
  replaced by a valuation only if four times smaller. Different thresholds within reason move a few payouts by cents to
  tens of USD; an independent reviewer who valued three cases differently differs by 0.03, 0.11 and 0.17 USD.
- **Tips.** A tip paid to a block builder is neither proceeds nor a purchase price. Where the payer of a sale also paid
  the tip out of the same wallet, his net flow is taken.
- **Window-B netting.** In options 1–2 a net loss after the warning is ignored (or scaled) as a whole, including proceeds of
  sales inside it; the red team measured 2,606 USD of such proceeds for 22 owners in v0.1.
- **Deliverability.** Addresses that never sent a transaction and contracts among the payees: section 3.8.
- **One base unit.** For one address (`0x5ec2ea4e…adaa7`) the USDC amount of option 3 is one base unit (0.000001 USDC) above
  options 1 and 2 — a trace of rounding where the options are compared; it does not affect a payout.
- **Payout threshold.** 151 addresses have a computed amount below 0.5 GNK and 0.01 USD (10.89 GNK in total) and
  are not paid; they are listed in `registers/below_payout_threshold.csv`.
- **Nobody's WGNK.** 966.4 pre-hack WGNK sat in the CoW Settlement contract and in the WGNK contract itself and are not paid to anyone;
  liquidity positions add up to the pool balances with a gap of 1,126 WGNK (uncollected Uniswap protocol fees).
- **Pre-hack price.** p0 is the 24-hour VWAP; with windows from 1 hour to 7 days the deductions for sellers change by a few thousand GNK at most.
- **After the freeze.** Trades after 23 Nov 04:30 UTC count in no option (0 swaps were recorded between the freeze and the check).

### 3.8 Payout in WGNK v2 to the Ethereum address
Pre-hack WGNK comes back as WGNK v2 to the same Ethereum address: 13,037,329 WGNK v2 to 845 addresses in option 1. The rule
was chosen because the Ethereum address of every payee is known, while only 55 of these keys have ever signed a transaction
on Gonka and for part of the payees no Gonka address can be derived at all. Its weak points:

- **A dependency.** Nothing of this part can be paid before the bridge is relaunched and its token exists; the register
  assumes 9 decimals, as in WGNK. The GNK that backs WGNK v2 one for one (13,040,034 GNK needed in option 1, native refunds
  included) has to be locked in the new bridge first.
- **The holder is not asked.** Someone who would rather hold native GNK has to bridge back himself. The only payouts in
  native GNK are the ones where the asset was already on its way to Gonka or had never left it: 1,195.80 GNK to 3
  addresses for burns made before the attack and 1,509.70 GNK to 27 senders of requests that were never minted.
- **Addresses that never sent a transaction.** 120 payees (766,051 WGNK v2) have never sent an Ethereum transaction. They
  no longer need a claim, but nothing shows that the key is still held: such an address may be a deposit address of a
  service or a lost wallet, and tokens sent there may never move.
- **Contracts.** 27 payees are contracts (4,744.73 WGNK v2 and a little money). An independent reviewer looked at each of them
  with read-only probes and the WGNK transfer history; the result is kept in `registers/contract_payee_notes.csv` (source
  code was not inspected). For 15 of them (3,227.62 WGNK v2) — a multisig, smart wallets, contracts that keep moving tokens
  out — a token sent to the address can be moved. For 2 (1,031.16 WGNK v2) it must not be sent to the address at all: the token
  bridge of another network, where a plain transfer is credited to nobody and the real owners hold wrapped WGNK on the
  other network (its money amounts come from other people's trades routed through the bridge), and a vault whose WGNK
  was deposited by one address before the attack and taken back by the same address afterwards. 6 (46.48 WGNK v2) are fee
  collectors, routers and pass-through contracts where a token would most likely stay for ever, and 4 (439.47 WGNK v2)
  need a confirmation from whoever controls them. The amounts stay in the register; who receives them is a decision for
  the community. The column `payee_address_kind` is only a coarse label from a few probes.
- **Delegated key addresses.** 245 payees (6,958,314 WGNK v2 in option 1, 53.4% of this part, the largest recipients among them) are key
  addresses with an EIP-7702 delegation: the address runs the code of a wallet contract it points to, and its key can
  change or remove the delegation. They stay under their key and are paid like any key address. The kind of every address
  is a snapshot of 9 Dec 2026 and has to be re-read before anything is sent.
- **Judgement in the split.** One owner had WGNK in the wallet and a burn in transit; he sold the wallet part after the
  attack, and the rule still splits his payout by the composition at the snapshot (766.32 WGNK v2 and 189.77 native GNK).
  Refunds of requests that were never minted are not reduced by a gain made elsewhere: a sender whose payout on Ethereum
  is reduced to zero by his trading gain still gets the GNK of his request back.
- **Old and new token.** WGNK v2 is distributed by the snapshot, not by exchanging old WGNK: an exchange would honour
  the unbacked tokens too. Until the old contract is stopped, void WGNK can still be offered to people as if it had value.
- **Order of payouts.** If WGNK v2 becomes tradable before the money of liquidity providers and buyers is returned, new
  pools open with tokens on one side and no money on the other. The order and timing of the payouts are left to a
  separate decision and are not part of the register.

## 4. Checked and not confirmed

- No WGNK mint after the attack other than the attacker's 22,000,000; every genuine mint is matched to a Gonka request by its request id.
- WGNK supply at the snapshot is fully assigned (owners' wallets + pools + two service contracts).
- No liquidity position changed hands between the snapshot and the warning; one v4 position NFT changed owner after it.
- Wrapped USDT/USDC balances of the 18 bridge-reserve holders on Gonka did not change after the attack (read again on 9 Dec 2026 from two nodes).
- In the first five minutes after the warning there were 5 purchases for 103 USD — the exact second of the line is not material.

## 5. Reviews

- **Community review of v0.1** (`reviews/community_review_2026-12/`): six rows of the register and the list of bridge
  requests; all confirmed, see section 2.
- **Independent re-check of v0.2** (`reviews/independent_recheck_v0.2/`): a separate reviewer built its own ledger of
  movements from the raw data without our conclusions. Round 1 found ten defects in our first corrections (one new wrong
  payout, an unvalued purchase of 134 USDC, private pools, tips in purchase prices, fee wallets as buyers and others).
  Round 2 confirmed every changed amount. Round 3, after the rule "one address is one person": all 1,350 addresses ×
  3 options × 5 currencies recomputed and equal to the register (20,250 of 20,250 cells); all 3,676 non-zero amounts in
  base units equal the exact floor; the three per-option lists equal the totals.
- **Reviews of v0.1** (`reviews/red_team/`, `reviews/lp_recheck/`, `reviews/non_lp_recompute/`): they describe v0.1 and
  its pre-publication draft; their numbers differ from this version where section 2 applies.

## 6. What cannot be checked from on-chain data

Who owns an address and whether recipients are related to the project; payments off chain; announcements on Discord;
the state of the Gonka bridge module for each pending record; what happens after the freeze; who stands behind a contract.
