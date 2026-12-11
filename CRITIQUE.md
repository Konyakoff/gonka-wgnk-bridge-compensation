**English** | [Русский](CRITIQUE.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2; final checks with Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Critique of the method — weak points and open questions

Status: 11 Dec 2026, version 0.3. This file is written against ourselves: it lists where the method is weak, whose
interests may not be covered, what was wrong in the published v0.1 and v0.2 and has been corrected, and what cannot be settled from
on-chain data. Figures are for option 1 unless stated; every figure is reproducible from `model/critique.json` and the CSV
files in `model/critique/`. The reviews behind this file are in `reviews/`: three independent reviews of v0.1, two reviews
of the published register by a community member, and independent re-checks of v0.2 and v0.3.

## 1. Summary

| # | Weak point | Size | Kind | What we did |
|---|---|---|---|---|
| 1 | The ETH price: the attacker's return is still held in ETH | return worth 857,686 USD on 2026-12-11 07:16 UTC against 1,071,794 on arrival; top-up 317,407 instead of 158,643 USD | open decision | disclosed with the three ways to allocate the loss; not in the register |
| 2 | Traders keep profit made during the hack | 102,455 USD, 131 owners | policy | disclosed; the slogan "nobody profits" carries a note |
| 3 | The dividing line is generous to those who bought after the hack was public | 107,761 of 122,254 USD refunded to traders | policy | disclosed with the alternative figure |
| 4 | Payouts are concentrated | one address: 29.8% of the GNK part, 43.0% of money | policy / verification | disclosed; liquidity positions recomputed independently |
| 5 | Bridge claims for unbacked WGNK are pending, old tokens still transferable | 1,280,942 WGNK, 39 owners | risk | disclosed; cancellation proposed as a precondition of payout |
| 6 | One address is one person: a gain on a second address is not deducted | +888.68 USD of payouts against the old rule | policy, cannot be settled on chain | rule adopted in v0.2, no exceptions; price disclosed address by address |
| 7 | Errors found after publication | v0.1 → v0.2: 63 payees, 157 amounts, top-up 158,074 → 158,825 USD; v0.2 → v0.3: 45 addresses, 139 amounts (26 addresses and 91 amounts of them — the contract rule, row 9), top-up 158,825 → 158,643 USD | calculation errors | **fixed** (section 2) |
| 8 | Rules with thresholds chosen from the data; pools with a token that has no price; the cost of sending the payouts | cents to tens of USD | judgement | disclosed (section 3.7) |
| 9 | Contracts among the payees | 26 contracts; 17 of them (956.24 WGNK v2 and 40.00 USDT) are not paid | judgement, contract by contract | one rule with three outcomes since v0.3; its weak points in section 3.8 |
| 10 | The GNK part is paid in the token of a bridge that is not relaunched yet | 13,036,324 WGNK v2 to 828 addresses | dependency | disclosed (section 3.8) |

## 2. Corrected after publication

### 2.1 Corrected in v0.3 (after the second community review)

A community member reviewed v0.2 and made four remarks, and later a fifth (numbered 2.1–2.5 in `CHANGELOG.md` and in
the column `thesis` of the table of changes). We checked each one on chain. The first four were also checked by an independent
reviewer without our conclusions, and the figures of the three agree; the rule that answers the fifth was re-checked by
another reviewer, who disputed some of the decisions (section 5).

| Remark | Result | What changed |
|---|---|---|
| 1. An address is paid 1 USDC although the proceeds of its WGNK came back to it | facts confirmed; payout not changed | nothing in the register: the rule “one address is one person” has no exceptions. The case is named in section 3.5 |
| 2. Uniswap v4 swaps are missing | confirmed | three transactions added; three payouts of option 2 change by −0.000121 USD in total |
| 3. Payments for liquidity added through a service are not counted | confirmed | the payment is recorded to the user, whose payout stays zero; the service leaves the register (−0.0105 / −0.0210 USD in options 2 / 3) |
| 4. The cost of sending the payouts is not fully counted | confirmed for network fees | top-up: fees 1.63 → 10.32 USD in option 1; the cost of converting ETH stays open (section 3.6) |
| 5. A pool of another protocol and other contracts are paid at an address where the token may not reach its owners | confirmed | one rule for every contract among the payees: 5 are paid as wallets, for 4 the addresses behind them are paid, 17 are not paid (section 3.8) |

The causes (numbering as in `CHANGELOG.md`; every changed amount with its cause is in `registers/changes_vs_v0.2.csv`):

1. **We looked at events through transfers of WGNK** (remarks 2 and 3, C-15 and C-16). Transactions were collected by
   WGNK transfers, and a party to a trade was an address whose WGNK changed. A Uniswap v4 swap that buys WGNK in one
   pool and sells it in another is settled inside the PoolManager and moves no WGNK — three such transactions of 375
   were missing. And a user who paid a service that bought WGNK, added liquidity and handed him the position had no
   WGNK movement either: his payment of 16.47 USDT in three transactions was recorded to nobody, while the position was
   his. The advice to collect transactions from pool events was already in the red-team review of v0.1; v0.2 followed it
   for liquidity events only.
2. **The budget did not follow a change we made ourselves** (remark 4, C-17). On 9 Dec the form of payout became WGNK v2
   on Ethereum; the formula of delivery fees still assumed GNK paid on Gonka and counted no transfer for the
   recipients of WGNK v2 (845 then, 828 now). It also counted three swaps of ETH into stablecoins where two currencies are bought.
3. **The pre-hack price was computed from the pools the database tracked** (found by the independent reviewer and
   confirmed by us, C-20). In v0.2 the valuation
   of trades and the market weight of option 2 were moved to all 25 Uniswap v4 pools, and p0 was not: 67 swaps of the
   v4 WGNK/ETH pool, 36% of the volume of those 24 hours, were not in it. p0 is 0.142737 instead of 0.142881
   (−0.10%); the GNK part changes at 15 / 15 / 13 addresses, by −49.81 / −47.38 / −45.94 GNK in options 1 / 2 / 3.
   2 of these addresses are below the payout threshold, so 13 / 13 / 11 payees get less; the largest
   change is 30.21 GNK (4.31 USD).
4. **A service stood in the register** (our own finding, C-16). The service of remark 3 topped up the user's deposits
   with two cents of its own; that was recorded as its loss, and it was a payee in options 2 and 3.

5. **A contract was treated as a person** (remark 5, C-21). The formula honours the WGNK an address held, and the
   address of a pool, a vault or a fee collector is an address like any other. The model looked through the Uniswap pools
   only; every other contract became a payee, and the notes on whether a token sent there can be moved were set from a
   few read-only probes, without reading the code. For the largest one, a pool of another protocol, and for a fee vault the note was wrong.

What the same re-check looked for and did not find: another Uniswap v4 pool with WGNK (there are 25, all known); another
transaction with a v4 swap or liquidity event of these pools; a second sender of a liquidity transaction left without a
row (0 after the correction); a difference between the 118 Uniswap v3 swaps of the database and the chain for the 24
hours before the attack.

### 2.2 Corrected in v0.2 (errors found after the publication of v0.1)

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

### 3.1 Someone did profit (102,455 USD)
127 owners with no pre-hack WGNK ended with more money than they spent (99,403 USD); 4 holders took out
3,052 USD more than their holdings were worth at the pre-hack price (their payout is zero, the excess stays). The ten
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
money, 31.6% of all value. 14 providers of liquidity in the Uniswap pools together: 36.8% of the GNK part and 58.6% of money. The ten largest recipients:
60% of value; the median payout is 59 USD and 538 of 929 paid addresses get less than 100 USD. The calculation is
formally consistent — these addresses held the liquidity the attacker bought out — but an error here costs more than in all
small payouts together, and whether any large recipient is related to the project team is not known to us. We propose that
the largest recipients confirm their address by signature and disclose any such link. Liquidity positions were recomputed
for v0.1 by a separate reviewer without access to the model code, directly from Ethereum contract state at the three
blocks: all 200 positions, 544 position-block rows, 45 owners — no mismatch; the position table is numerically the same in
v0.2 and v0.3. See `reviews/lp_recheck/REPORT.md`. List: `model/critique/top_recipients.csv`.

### 3.4 Pending bridge claims and "voided" tokens
After the attack 39 owners (the attacker excluded) burned 1,280,942 cheaply bought WGNK on the bridge to receive native GNK; the
bridge records are `BRIDGE_PENDING` — not executed and not cancelled (182,838 USD at the pre-hack price; the largest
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
`one_address_principle`, `model/critique/plain_transfer_links_not_applied.csv`; both sides are taken before the
contract rule of section 3.8, the difference does not depend on it): payouts are higher by 888.68 USD in
option 1 (5 addresses change, 4 get more), 860.05 USD in option 2 and 669.46 USD in option 3 (8 addresses, 5 get more by
679.43 USD and 3 get less by 9.97 USD). Two addresses account for almost all of it: `0x34b9a31cd689bb73707f671b4cededad87afd99f`
(+668.46 USD) and `0x4fa15a23bc907a05980d024ad296c749756ed86e` (+219.22 USD) — each is a pre-hack holder linked by a transfer of
WGNK to an address that traded at a profit after the hack; the holder's own WGNK were not sold. If each pair is one
person, that person keeps the trading profit and is paid in full for the holdings.

What we checked for the old rule still stands as evidence: the USDT/USDC/DAI/ETH history of 104 of the 113 addresses
in these pairs (for six pairs — five through a hub address and one more — it was not collected), from two days before
the attack to the freeze, shows money moving between the two addresses in 21 pairs, and against
the direction of the WGNK in 11 (7,245 USD in total); these counts take payments of at least 5 USD within 48 hours
of the transfer; with no threshold on the amount, money moved between the two addresses at some time in 36 pairs, and
against the WGNK within 48 hours in 15. By timing and amounts these look like top-ups of an owner's
own trading wallet, not sales. So many of the links probably are one person — but "probably" is not enough to reduce
somebody's payout. What cannot be seen at all: payment off chain; one person with two wallets that never touched each
other. Mitigation: an objection window and signatures for disputed addresses. List: `model/critique/plain_transfer_pairs.csv`.

**The case where the proceeds came back** (remark 1 of the second community review). Address
`0xf91395985887892886c2b7c23ebeec71a8e58ca0` bought 120.466890752 WGNK for 1 USDC after the attack and passed them to
`0x24cbf0feb93c200487f5ee4bb27495000145c4b5`. That address sent 10 WGNK into the bridge, sold 110.466890752 WGNK for
6.915140 USDC and transferred exactly 6.915140 USDC back to the first address. v0.1 treated the two as one owner and
paid nothing. Under the rule “one address is one person” the first address is a buyer who lost 1 USDC and is paid
1 USDC; the gain of the second address is deducted from nobody. The calculation takes money only from the transactions
of the data set — trades and liquidity operations in WGNK pools — so the return of the proceeds by a separate transfer is
not in it. On any reading this address has no
loss — and the rule still makes no exception, because an exception here would again rest on a guess about who stands
behind two addresses, and the next case would be less obvious. The price is 1 USDC in every option. The self-audit lists
every pair in which the sender of WGNK later received the proceeds of their sale back
(`model/critique/proceeds_returned.csv`): 2 pairs, 1 of them to the last unit; the other is a private pool and
its creator, who are one owner already. Counting such returns would lower the payouts of option 1 by 1.00 USD.
A return through a third wallet is not caught by this table, and the money history was collected only for 104 of
the 113 addresses linked by a plain transfer.

**The mirror case: a purchase with another address's money.** `0x0041949f5ada99c8e91b5080080e1ff72ff3a5c9` is paid
the 2.9 ETH it spent, although `0xbc134b3096d32a2e9617640579dff7fb5299948a` had sent it 3 ETH for the purchase and
received all the WGNK bought; the same pattern connects `0xb96e251ece7e8eb0d4903d8b486027d2a28a94e1` and
`0xf5b14661f696a6cc55083f2a1b9af8b06294a96f`. The amounts are right; whether the money goes back to the person who lost
it is not known. It is the same rule seen from the other side.

### 3.6 The ETH price — an open decision, not part of the register
The attacker converted everything he took into ETH (the bridge reserve at 1,769.43 USD per ETH) and returned ETH.
On the day of the return ETH was 1,806.08 USD and the return was worth 1,071,794 USD. As of 2026-12-11 07:16 UTC the
ETH has not been converted (the multisig has made 2 transactions in its whole life), ETH is 1,445.29 USD and
the return is worth 857,686 USD — 214,108 USD less (20.0%). Claims in ETH are paid in ETH and do not
depend on the price. Claims in stablecoins — 235,265 USD to people and the 884,799 USD bridge reserve
that backs bridged USDT/USDC of 18 holders on Gonka — have to be bought with ETH.

The register lists every stablecoin claim one for one and the top-up in this repository is computed at the ETH price of
the data freeze (1,729.15 USD): 158,643 USD in option 1. At the current price it would be 317,407 USD
(options 2 and 3: 320,817 and 334,108 USD). Measured from the attacker's conversion rate, the fall of
ETH adds 181,303 USD to a shortfall of 130,344 USD that existed anyway. Who bears the added part is
for the community to decide; three ways are on the table (option 1 figures):

| Way | Stablecoin claims are paid | Community pool pays in total | Share of the pool |
|---|---|---:|---:|
| 1. The community pool bears it | in full | 317,407 USD | 2.17% |
| 2. Holders of stablecoin claims bear it pro rata | cut by 16.2% (people lose 38,082 USD, reserve holders 143,221 USD) | 136,103 USD | 0.93% |
| 3. Half and half | cut by 8.1% | 226,755 USD | 1.55% |

Things that matter for the choice and are visible in the data: the ETH lay on the bridge administrator's multisig while
it fell, not with the claimants; three addresses hold about 90% of all stablecoin claims (one account with 607,254 USDT of
the reserve, the governance-controlled community-sale contract with 276,751 USDT, and one liquidity provider), so the
choice is mostly about them; the community-sale contract is the community's own money, so under way 2 the community still
bears that part (44,797 USD). Nothing is sent to the reserve holders — the reserve is restored in the bridge —
so a cut of the reserve needs a mechanism of its own (reduce balances on Gonka by governance, or leave the bridged
stablecoins partly unbacked). Every further 1% move of ETH changes the figures by about 8,000 USD until the ETH is
converted. The figures of this section at the current price leave out the network fees of sending the payouts (about
9 USD). The share of the pool is taken at the pre-hack GNK price, against the pool without the GNK the attacker
returned (those are owed to WGNK holders).

**What the conversion itself will cost is not in the top-up either** (remark 4 of the second community review). The
top-up counts the network fees of sending the payouts (10.32 USD in option 1) and nothing for selling ETH for
1,120,064 USD of stablecoins: the fee of the pool, slippage, the overhead of the multisig, locking GNK in the
new bridge. These depend on how and when the conversion is done and belong to the same open decision.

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
- **Deliverability.** Addresses that never sent a transaction, and the rule for contracts among the payees: section 3.8.
- **One base unit.** For one address (`0x5ec2ea4e…adaa7`) the USDC amount of option 3 is one base unit (0.000001 USDC) above
  options 1 and 2 — a trace of rounding where the options are compared; it does not affect a payout.
- **Payout threshold.** 150 addresses have a computed amount below 0.5 GNK and 0.01 USD (10.89 GNK in total) and
  are not paid; they are listed in `registers/below_payout_threshold.csv`.
- **Nobody's WGNK.** 966.4 pre-hack WGNK sat in the CoW Settlement contract and in the WGNK contract itself and are not paid to anyone;
  liquidity positions add up to the pool balances with a gap of 1,126 WGNK (uncollected Uniswap protocol fees).
- **Pre-hack price.** p0 is the 24-hour VWAP over all pools (0.142737). v0.1 and v0.2 had it without the Uniswap v4
  WGNK/ETH pool (0.142881); the correction changed the GNK part of option 1 by −49.81 GNK. With windows from 1 hour to
  7 days the deductions for sellers change by a few thousand GNK at most (these alternatives are computed as before, on
  the WGNK/USDT pools the database tracked, without the v4 WGNK/ETH pool).
- **Pools with a token that has no price.** Swaps of WGNK against AURS or UDS are not in the market weight of option 2,
  and what a liquidity position in such a pool earned in that token is not seen. The independent reviewer valued all 16
  swaps of the AURS/WGNK pool after the warning (4,276.611 WGNK, about 54.83 USD at the price of the nearest v3 swap):
  the weight would be 0.217074 instead of 0.2176024, and three payouts of option 2 would be lower by about 0.027 USDT
  in total. For one buyer (`0x9df59ccf737746743b6a1789a954982926d7d0c1`), who put the WGNK he bought into another
  address's position in the AURS pool, the proceeds of that position are not seen: up to about 42 USD in option 3. The price of AURS is not confirmed, so nothing of this is in the register.
- **Cost of sending the payouts.** The fee part of the top-up assumes one transfer per recipient and 60,000 gas per
  token transfer, at the gas price of the freeze: 8.75 USD for 828 recipients of WGNK v2. A plain WGNK
  transfer in the data takes about 38,115 gas (median of 165 transfers), a mint by the bridge to one recipient about
  292,196 (the only mint in the two windows, the attacker's): a range of 5.56–42.63 USD. Batching and the gas price of
  the day will move it further.
- **Money that is nobody's row.** In 1,972 transactions an address had a money movement of at least 0.01 USD, no
  WGNK movement (of 1 WGNK or more) and no row of its own, and the rule “a third party paid” did not use it: 3,585 cases at 544
  addresses — fees of swap services, profit of robots, hops of a route (`model/critique/unattributed_money.csv`). They
  are not parties to a trade in WGNK. 8 of these addresses are payees for their own holdings or trades; what they
  received as a service in other people's transactions (the largest such amount is 143.40 USDT) is not deducted from
  them. No sender of a liquidity transaction and no recipient of a position NFT is among the cases.
- **After the freeze.** Trades after 23 Nov 04:30 UTC count in no option (0 swaps were recorded between the freeze and the check).

### 3.8 Payout in WGNK v2 to the Ethereum address
Pre-hack WGNK comes back as WGNK v2 to the same Ethereum address: 13,036,324 WGNK v2 to 828 addresses in option 1. The rule
was chosen because the Ethereum address of every payee is known, while only 55 of these keys have ever signed a transaction
on Gonka and for part of the payees no Gonka address can be derived at all. Its weak points:

- **A dependency.** Nothing of this part can be paid before the bridge is relaunched and its token exists; the register
  assumes 9 decimals, as in WGNK. The GNK that backs WGNK v2 one for one (13,039,028 GNK needed in option 1, native refunds
  included) has to be locked in the new bridge first.
- **The holder is not asked.** Someone who would rather hold native GNK has to bridge back himself. The only payouts in
  native GNK are the ones where the asset was already on its way to Gonka or had never left it: 1,194.94 GNK to 3
  addresses for burns made before the attack and 1,509.70 GNK to 27 senders of requests that were never minted.
- **Addresses that never sent a transaction.** 120 payees (766,051 WGNK v2) have never sent an Ethereum transaction. They
  no longer need a claim, but nothing shows that the key is still held: such an address may be a deposit address of a
  service or a lost wallet, and tokens sent there may never move.
- **Contracts.** 26 payees were smart contracts (4,744.73 WGNK v2 and a little money). Until v0.3 each stood in the
  register as a payee at its own address, with a note on whether a token sent there can be moved; who receives the
  amount was left to the community. Since v0.3 one rule applies (METHODOLOGY section 5b): a wallet is paid at its address
  (5 contracts, 296.09 WGNK v2); where the chain shows whose tokens or money the amount stands for, those addresses
  are paid (4 contracts, 3,492.40 WGNK v2 and up to 416.22 USDT, 5 addresses); otherwise nothing is paid
  (17 contracts, 956.24 WGNK v2 and 40.00 USDT). The weak points of this rule:
  - *It is a judgement, contract by contract.* The decisions were made by hand from published code, standard calls and
    the transfer history as of 11 Dec 2026 (`registers/contract_payee_notes.csv`). No formula produces them, and a
    decision can be wrong in either direction.
  - *“Not paid” can hit a real victim.* 6 contracts (34.60 WGNK v2) are not paid only because their
    code is not published and nothing shows that a token sent there can be taken out by an owner (two have an owner key: one
    never moved a token out, the other moved WGNK out only in trades sent by other keys; for four no owner can be read). The owner has to come forward in the
    objection window.
  - *An owner is not always the victim.* For two contracts the amount goes to the owner read by `owner()`. One is a
    trading robot whose owner key paid for its purchase and received the proceeds. The other,
    `0x0faeb60e1b406c2f84454f169a2512a5792e1aa8`, received the WGNK of 23 purchases after the warning; the USDT came
    from a second contract with the same code and the same owner, a multisig wallet, and the amount (0 / 41.15 / 254.91
    USDT in options 1 / 2 / 3) is paid to that wallet. The purchases were started by eight different senders: if the
    owner acted for others, the money reaches them only through the owner.
  - *Another network is invisible.* The token bridge of another network held 431.16 WGNK at the snapshot; they
    back wrapped WGNK on that network, whose holders are real and are not paid by this register. (The 40.00 USDT
    of that row come from other people's trades routed through the bridge.)
  - *Protocol money.* 10 contracts (490.48 WGNK v2) are service contracts of protocols. Their balance is fees and
    remainders of other people's trades; it is not paid because a token sent to such an address would not reach the
    people behind it, not because nobody lost it. Most of it (439.47 WGNK v2) sits in two task contracts of one
    automation system. Part of the 5.93 WGNK of the gate of another bridge backs wrapped WGNK on another network, like
    the tokens of the first bridge.
  - *Shares at the snapshot.* The amount of the pool is split by its liquidity-share token at the snapshot, for the
    losses of both windows; the pool also lends, and borrowed liquidity is not taken into account.
  - *No netting.* What an address receives through a contract is not netted with the result of its own trades; no such
    address has a gain in the present data.
  - *The kind of an address can change.* It has to be re-read before anything is sent; the column `payee_address_kind`
    is only a coarse label.
- **Delegated key addresses.** 246 payees (6,961,172 WGNK v2 in option 1, 53.4% of this part, the largest recipients among them) are key
  addresses with an EIP-7702 delegation: the address runs the code of a wallet contract it points to, and its key can
  change or remove the delegation. They stay under their key and are paid like any key address. The kind of every address
  is a snapshot of 11 Dec 2026 and has to be re-read before anything is sent.
- **Judgement in the split.** One owner had WGNK in the wallet and a burn in transit; he sold the wallet part after the
  attack, and the rule still splits his payout by the composition at the snapshot (762.87 WGNK v2 and 188.92 native GNK).
  Refunds of requests that were never minted are not reduced by a gain made elsewhere: a sender whose payout on Ethereum
  is reduced to zero by his trading gain still gets the GNK of his request back.
- **Old and new token.** WGNK v2 is distributed by the snapshot, not by exchanging old WGNK: an exchange would honour
  the unbacked tokens too. Until the old contract is stopped, void WGNK can still be offered to people as if it had value.
- **Order of payouts.** If WGNK v2 becomes tradable before the money of liquidity providers and buyers is returned, new
  pools open with tokens on one side and no money on the other. The order and timing of the payouts are left to a
  separate decision and are not part of the register.

## 4. Checked and not confirmed

- No WGNK mint after the attack other than the attacker's 22,000,000; every genuine mint is matched to a Gonka request by its request id.
- No pool with WGNK outside the calculation that had a trade: 25 Uniswap v4 pools by their `Initialize` events, all read; on
  the factories of Uniswap v2/v3, Sushi v2/v3 and Pancake v2/v3 (asked for pairs of WGNK with WETH, USDT, USDC, DAI, WBTC,
  AURS and UDS) two more Uniswap v3 pools exist, with no event and dust
  (METHODOLOGY section 11).
- WGNK supply at the snapshot is fully assigned (owners' wallets + pools + two service contracts).
- No liquidity position changed hands between the snapshot and the warning; one v4 position NFT changed owner after it.
- Wrapped USDT/USDC balances of the 18 bridge-reserve holders on Gonka did not change after the attack (read again on 9 Dec 2026 from two nodes).
- In the first five minutes after the warning there were 4 purchases for 103 USD — the exact second of the line is not material.

## 5. Reviews

- **Second community review, of v0.2** (`reviews/community_review_2026-12b/`): four remarks, and later a fifth; three
  confirmed and corrected, one confirmed in fact and left to the rule, the fifth (contracts among the payees) confirmed
  and answered by one rule; see section 2.1. The folder holds our answers, the addendum on contracts and the
  specification of the corrections.
- **Independent re-check of v0.3** (`reviews/independent_recheck_v0.3/`): before the corrections a separate reviewer
  checked the four remarks on chain without our conclusions, confirmed them with the same figures and found the
  pre-hack price computed without the v4 WGNK/ETH pool. After the corrections another reviewer recomputed the register
  of v0.3, as it stood before the contract rule, from the raw data with its own engine: all 1,350 addresses × 3 options × 5 currencies match (20,250 of 20,250 cells), as do all 3,152 rows of the journal and all 3,674 non-zero amounts in base units; the 48 changed amounts are the same, and the cause of each was confirmed by recomputing with one correction at a time. The budget was
  recomputed as well (156 figures, no difference), and both new self-audit tables were reproduced row by row. Its six
  remarks change no payout; what was done about each is in the `README.md` of that folder. A third reviewer then checked
  the contract rule against the chain through other nodes: which payees are contracts (995 addresses read at two
  blocks), every decision, the two look-through cases there were then (the pool and the market escrow) and the arithmetic (90
  checks, all passed). It disputed four decisions and called the evidence for a fifth weak; all five were changed: two
  contracts are now paid to their owners; two small exchange contracts and one contract with a weak proof of control
  are not paid. Its report describes the state before these changes.
- **Community review of v0.1** (`reviews/community_review_2026-12/`): six rows of the register and the list of bridge
  requests; all confirmed, see section 2.2.
- **Independent re-check of v0.2** (`reviews/independent_recheck_v0.2/`): a separate reviewer built its own ledger of
  movements from the raw data without our conclusions. Round 1 found ten defects in our first corrections (one new wrong
  payout, an unvalued purchase of 134 USDC, private pools, tips in purchase prices, fee wallets as buyers and others).
  Round 2 confirmed every changed amount. Round 3, after the rule "one address is one person": all 1,350 addresses ×
  3 options × 5 currencies recomputed and equal to the register (20,250 of 20,250 cells); all 3,676 non-zero amounts in
  base units equal the exact floor; the three per-option lists equal the totals.
- **Reviews of v0.1** (`reviews/red_team/`, `reviews/lp_recheck/`, `reviews/non_lp_recompute/`): they describe v0.1 and
  its pre-publication draft; their numbers differ from this version where section 2 applies. The red-team review had
  advised collecting transactions from pool events; v0.2 did so for liquidity only, which is the cause of remark 2.

## 6. What cannot be checked from on-chain data

Who owns an address and whether recipients are related to the project; payments off chain; announcements on Discord;
the state of the Gonka bridge module for each pending record; what happens after the freeze; who stands behind a contract.
