**English** | [Русский](PROPOSAL.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2 and Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Proposal: how to make people whole after the WGNK bridge hack

This is the proposal in words, version 0.4 of 17 Dec 2026. The calculation is specified in [`METHODOLOGY.md`](METHODOLOGY.md); the weak
points of this proposal are in [`CRITIQUE.md`](CRITIQUE.md); what changed since the earlier versions is in [`CHANGELOG.md`](CHANGELOG.md).

## 1. What happened

| Moment (UTC\*) | Event |
|---|---|
| block 26,443,607 (18 Nov 2026 18:00:59 UTC\*) | the attacker submits the epoch-462 group key to the bridge contract |
| blocks 26,443,610 and 26,443,612 (18 Nov 2026 18:01:35 and 18:01:59 UTC\*) | withdraws the bridge reserve: 884,150.87 USDT and 647.74 USDC; the last block before the first withdrawal is 26,443,609 |
| block 26,443,613 (18 Nov 2026 18:02:11 UTC\*) | mints 22,000,000 WGNK with no backing; the last block before the mint is 26,443,612 |
| 18 Nov 2026, 18:04 – 18:24 | dumps WGNK into the Uniswap pools (price −95%); the bridge delivers 13,000,000 GNK to the attacker out of the escrow that backed WGNK |
| 18 Nov 2026, 18:28 | first public alert (a security firm on X) |
| 19 Nov 2026, 00:18 | the project confirms the incident |
| **19 Nov 2026, 00:24:07** — between blocks 26,445,519 and 26,445,520 | **the project's official X account: “Do not trade WGNK”** |
| 19 Nov 2026, 07:40 – 09:07 | the attacker returns 593.435 ETH and 12,900,401 GNK |
| block 26,476,573 (23 Nov 2026 08:15:11 UTC\*) | the compensation rules are published for the first time (draft v0.1 of this proposal) |
| 23–25 Nov 2026 | the 99,599 GNK that the attacker had sent to 18 other Gonka addresses are paid into the community pool by recipients of that GNK (18 contributions) |
| 17 Dec 2026 | the network upgrade v0.2.17 (governance proposal 124) is executed at Gonka height 7,585,000: the bridge completes the burn records left pending before the hack and voids the records made during it |

Returned: all 13,000,000 GNK and 97.8% of the ETH. Not returned: 13.3 ETH. The community pool received
13,000,000.003716951 GNK: 12,900,401 from the attacker on 19 Nov 2026 and the 99,599 that he had
sent to 18 other addresses. 17 of those addresses paid that GNK into the pool by
18 contributions on 23–25 Nov 2026; one had passed its GNK on to another recipient, who contributed
for both (`registers/gnk_returned_to_pool.csv`). That these addresses received a transfer and that the GNK was paid
into the pool are facts of the chain; the data say nothing about who stands behind the addresses.

\* The time of an Ethereum block is set by the protocol (genesis 1606824023 + slot × 12 s) and is read from the block
header; the blocks named in this document were checked against three independent sources
(`data/sources/time_anchors.csv`). The time of the warning is the creation time of the post by the platform's own data.

## 2. Four rules, the same for everyone

The complete list of rules, in five sections, with how each rule is applied and why: [`RULES.md`](RULES.md).

1. **What was yours before the hack is yours.** Everything the bridge and the contracts that keep their own books had
   recorded for an address before the attacker's first action on that asset is returned: WGNK in a wallet and in a
   liquidity position (at the end of block 26,443,612, the last block before the unbacked mint); WGNK burned towards
   Gonka and not delivered; wrapped USDT and USDC on Gonka (at the end of block 26,443,609, the last block before the
   reserve was withdrawn). GNK locked by a request for which no WGNK was minted is returned as well, whatever the date
   of the request: it lies in the bridge escrow and costs the protocol nothing. It is returned in the same form and
   once: what the bridge has already delivered itself is deducted. Money in a liquidity position follows rule 2.

   The form. WGNK in a wallet or in a liquidity position comes back as **WGNK v2** — the token of the relaunched
   bridge — to the same Ethereum address. For wrapped USDT and USDC nothing is sent: their backing is restored in the
   bridge. GNK of a request that was never minted goes back to the sender on Gonka as native GNK. WGNK burned before
   the hack has been paid by the bridge itself (section 7, step 5), so the register holds nothing for it. Nobody is
   asked to choose a form, to register an address or to confirm anything. A smart contract is paid at its own address
   like everyone else. The one exception: where the published code shows that a token sent to the contract would be
   lost there, the amount goes by the contract's own books (a pool, a market, a fee vault and two bridges of other
   networks). What cannot be delivered this way is not issued and stays listed — see section 7, step 3.
2. **Lost money is returned in the same currency.** An address's WGNK trades after the hack are counted in two
   windows — before the official warning and after it. Inside a window purchases and sales are netted into one result.
   A loss of the window before the warning is refunded in full. A loss of the window after the warning is refunded in
   the share of the chosen option: none, by the ladder, or in full. A change in the content of a liquidity position
   counts as a trade of its owner in the window where it happened. A trade belongs to the address that received or
   gave WGNK in the transaction. The refund is paid in the currency of the loss: USDT, USDC, ETH.
3. **Payouts let nobody profit.** A gain of a window is always deducted from the payout in full, whichever window it
   was made in. A loss after the warning reduces this deduction only in the share in which it is refunded under the
   chosen option. WGNK bought after the hack gives no rights. The attacker's addresses of the published list
   (`registers/attacker_addresses.csv`) get nothing.
4. **One address is one person.** Addresses are not merged on a guess: a gain is deducted only from the address that
   made it. (v0.1 merged addresses linked by a plain WGNK transfer; a wrong link would have reduced an innocent person's
   payout by someone else's gain.)

Why a smart contract is paid at the address of the snapshot, like any other holder (rule 1):

- it rests on an indisputable fact — the address and the balance at the snapshot are on chain; who stands behind a
  contract is not;
- one rule for everyone — a person with a wallet and a protocol with a contract are treated alike;
- a stranger cannot get the compensation — the payment goes only to the address of the snapshot; a redirection along a
  chain could hand it to a third party and leave the loser with nothing;
- nobody is worse off than before the hack — the state of the snapshot is restored;
- the one exception is checkable — the published code and the contract's own books;
- nothing is written off — what cannot be delivered stays a row of the register, the right is kept.

Where WGNK and money have to be compared, the pre-hack price **p0 = $0.142737** is used — the volume-weighted price of all
185 Uniswap trades in the 24 hours before the attack, in every pool where WGNK traded against a currency with a price.

## 3. One dividing line

Until the project itself said “do not trade”, people traded while the project was silent; their losses are treated as a
**commitment the project takes on**. After the warning, a trader knew or could have known the risk; compensating those
losses is **goodwill**, and the community decides how much.

| | Swaps | Volume | Share of volume |
|---|---:|---:|---:|
| Window A — attack start to the warning (blocks 26,443,607–26,445,519) | 2,019 | $554,429 | 97% |
| Window B — warning to the first publication of the compensation rules (blocks 26,445,520–26,476,573) | 1,262 | $15,844 | 3% |

Why this second: case law and practice are summarised in [`legal/LEGAL_RESEARCH.md`](legal/LEGAL_RESEARCH.md). In short —
after an official correction a trader bears their own risk; a warning must be able to reach people and leave time to react;
after notice, responsibility is shared rather than all-or-nothing; distributions follow net loss. There is **no direct court
precedent** for a bridge hack, and practice after DeFi incidents is sometimes stricter (a snapshot at the moment of the
hack). The line at the official warning is the latest defensible one, i.e. it favours people. This is not legal advice.

**The end of window B is a rule, not a date of data collection.** Window B ends at block 26,476,573 (23 Nov 2026 08:15:11 UTC\*) — the last block whose
time is not later than the first publication of the compensation rules: the first push of draft v0.1 of this proposal
to the public repository, by the server's record. Trades after that block count in no option — neither as a loss nor
as a gain. Before the rules were published, no trade could have been made in reliance on their text. The data were
first collected at block 26,475,449 (23 Nov 2026 04:29:59 UTC\*); that is a date of collection, and it decides nothing.

## 4. Three options for trades after the warning

A gain made after the warning is deducted in every option. A net loss made after the warning is compensated:

- **Option 1 — not at all.**
- **Option 2 — a declining share**, tied to when the warning reached each channel:

  | Bought | Share | Why |
  |---|---:|---|
  | up to block 26,445,876 — the last block not later than 19 Nov 2026 01:35:41 UTC | ½ | the warning exists on X only |
  | up to block 26,449,000 — not later than 19 Nov 2026 12:03:00 UTC | ¼ | repeated in the press; not yet on the project's website |
  | up to block 26,452,697 — not later than 20 Nov 2026 00:24:07 UTC | ⅛ | on every official channel; one full day in every time zone |
  | later | 0 | |

  The fractions are a policy choice, not a rule of law.
- **Option 3 — in full**, up to the first publication of these rules (block 26,476,573).

| | Option 1 | Option 2 | Option 3 |
|---|---:|---:|---:|
| Recipients (payee addresses) | 982 | 1,021 | 1,029 |
| WGNK v2, to the Ethereum address (rule 1) | 13,037,037 | 13,039,461 | 13,040,898 |
| USDT (rule 2) | 213,385.76 | 215,629.08 | 225,126.85 |
| USDC (rule 2) | 21,879.21 | 22,377.32 | 24,304.06 |
| ETH (rule 2) | 34.0898 | 34.3132 | 35.4626 |
| Native GNK of bridge requests that were never minted (rule 1) | 1,509.90 | 1,509.90 | 1,509.90 |
| Bridge reserve restored (rule 1) | $884,799 | $884,799 | $884,799 |
| — of it, for information only: owed to the governance-controlled community-sale contract | $276,751 | $276,751 | $276,751 |
| **Protocol top-up** | **$152,884** | **$156,013** | **$169,425** |
| Share of the community pool | 0.93% | 0.95% | 1.03% |

Only 83 recipients are paid differently under the three options (81 have a result of their own after the warning, 2 receive the amount of a contract that has one); the other 946 get the same in each, to within a cent. The choice
between options moves the cost by $16,540: it is a choice of principle more than of money. What option 3 adds
is concentrated in few addresses; see [`CRITIQUE.md`](CRITIQUE.md) section 3.3.

The line about the community-sale contract is for information only. 276,751 USDT of the reserve back wrapped
USDT held by a contract that the network's governance controls — the community's own money. The line is shown so that
the reader sees it; the top-up is not reduced by it, and this proposal makes no decision about the order of payouts.

## 5. Who gets what (option 1)

| Who | What they receive | Addresses | Total |
|---|---|---:|---|
| Held WGNK and did not trade | WGNK v2 one for one | 809 | 7,319,558 WGNK v2 |
| Sold cheap after the hack | pre-hack WGNK minus proceeds / p0, in WGNK v2 | 4 | 9,287 WGNK v2 |
| Bought cheap or traded at a loss | money spent minus money received, same currency | 94 | $45,713 + 11.02 ETH |
| Held and traded | WGNK v2 one for one plus net money spent | 54 | 903,931 WGNK v2 + $54,820 + 1.11 ETH |
| Liquidity providers | WGNK of the position one for one, plus the money and fees taken out of it | 21 | 4,804,262 WGNK v2 + $134,732 + 21.96 ETH |
| Burned WGNK before the attack, GNK not delivered at the time | nothing from this register: the bridge delivered the GNK itself at the upgrade v0.2.17 | 4 on Gonka | 6,048.59 GNK, paid by the bridge |
| Holders of bridged USDT/USDC on Gonka | nothing is sent: the backing is restored in the new bridge | 18 on Gonka | 884,150.87 USDT + 647.74 USDC |
| Sent GNK into the bridge, WGNK never minted | the locked GNK goes back to the sender as native GNK | 29 on Gonka | 1,509.90 GNK |
| Parts of a smart contract's amount that cannot be delivered to an Ethereum address | not issued; listed with the amount and the reason | 14 rows of the list (not counted above) | 1,323.13 WGNK v2 not issued |
| Traded at a profit; the attacker's addresses | nothing | — | 0 |

Money columns are USDT and USDC together (nothing is paid in DAI). The rows above include the amounts of the 33
smart contracts that fall under the rule for contracts: 28 contracts are paid at their own address (1,521.93 WGNK v2), and
the amounts of 5 contracts are credited to 10 addresses by the contracts' own books (8 of them paid)
(section 7, step 3). The full per-address list is in
[`registers/`](registers/): one list per option (`option_1_payouts.csv`, `option_2_payouts.csv`, `option_3_payouts.csv`)
and the register with every address. The payout threshold: a row is paid if its GNK part is worth at least 0.01 USD at
the pre-hack price or its money together is more than 0.01 USD. A row below the threshold is not paid, and nothing is
reserved for it.

## 6. Where the money comes from (option 1)

- **Money.** The attacker returned 593.435 ETH ($1,026,136 at $1,729.15). Needed: 34.0898 ETH and
  $235,265 in stablecoins to people, and $884,799 for the bridge reserve. Shortfall: 88.42 ETH. It includes
  the network fees of sending every payout, WGNK v2 included ($10.90, an estimate of one transfer per
  recipient). It does not include what the conversion of ETH into stablecoins itself will cost — pool fee and slippage.
- **GNK.** Needed: 13,038,547 GNK — locked in the relaunched bridge as the one-for-one backing of WGNK v2, plus the
  native GNK refunds. Available: 13,000,000 GNK returned to the community pool and 92,228 GNK still in
  the bridge escrow. Shortfall: none — 53,681 GNK are left over. The calculation does not set this surplus against the shortfall of ETH: they are different assets, and setting one against the other is a separate decision.
- **Protocol top-up** = what is missing at the prices of the calculation = **$152,884**, or 0.93% of the community pool (115,620,110 GNK).
- The stablecoins are bought with the returned ETH, so the figure depends on the ETH price: at ETH −10% the top-up is
  $249,602, at +10% it is $56,166. Converting right after the decision removes this exposure.
- **Open question — the ETH price.** The figures above use the ETH price at the first data collection ($1,729.15). As of
  2026-12-16 10:11 UTC the returned ETH has not been converted and ETH is at $1,371.35: the return is worth $813,807
  instead of $1,071,794 on the day it arrived, and the top-up at this price would be $353,005 (option 1).
  Claims in ETH are paid in ETH and are not affected. Who bears the difference on the stablecoin claims — the community
  pool, the holders of those claims pro rata, or both — is for the community to decide; the register assumes nothing and
  lists every stablecoin claim one for one (see [`CRITIQUE.md`](CRITIQUE.md) section 3.6).
- **What the protocol holds besides the attacker's return** (read on 16 Dec 2026). No free stablecoins and no ETH:
  the bridge's USDT and USDC were all withdrawn, and the community pool holds only GNK. The only USDT under governance
  control that does not depend on the bridge is 1,425 USDT that came from Kava by IBC. So payouts can come
  only from the returned ETH and from the GNK of the community pool.

## 7. Steps to payout

1. **Discussion and vote.** The community agrees on the line and chooses option 1, 2 or 3; payouts from the community pool
   are decided only by on-chain governance. Whether a trader could have seen the warning is settled by the choice of
   one of the three options for everyone; there is no separate review of individual addresses.
2. **Questions and calculation errors.** The proposal is prepared by a community member. The author takes no decisions:
   he prepares the calculation and puts it up for discussion; only the network's governance vote decides. To reach the
   author: Telegram `@Konyakoff`.

   Every version of the proposal is published in an open repository. Anyone may report a calculation error at any time
   by filing an issue in the repository (template “My address is missing or my amount is wrong”). A report is accepted
   if it names a transaction of the calculation set that was misread or missed; a payment made by a separate
   transaction, a second wallet or an off-chain arrangement does not change a payout. A confirmed error is corrected in
   a new version of the register, with an entry in the changelog. A payout requires neither the recipient's consent nor
   a waiver of claims.
3. **Nothing to register, nothing to confirm.** WGNK v2, USDT, USDC and ETH go to the Ethereum address of the register
   row; no Gonka address and no signature is needed. A payee that is a smart contract is paid like everyone: one
   transfer to the address where the asset lay at the snapshot (28 contracts, 1,521.93 WGNK v2). The one
   exception is a contract where, by its published code, a token sent to it would reach nobody: there the amount goes
   by the contract's own books — the net positions of a pool, the makers of the offers on a market, the accounts of a
   fee vault (3 contracts, 3,494.41 WGNK v2), the holders of the wrapped token of a bridge of
   another network (2 bridges, 437.09 WGNK v2). Nothing is redirected by inference — not
   by `owner()`, not by a chain of calls. What cannot be delivered to an Ethereum address is not issued: 1,323.13
   WGNK v2 (about $189), of which 193.00 is wrapped WGNK on Solana and 1,125.83 are balances
   of the Uniswap pools above their positions, for which the pools name no address. There is no reserve; the
   right is kept, and the payout is assigned by an ordinary governance vote. A right to an amount that was not issued
   is proved by a signature with the key of the address recorded in the list. Two lists
   show all of it: `model/critique/contract_payees.csv` (every contract, the decision and where its amount goes) and
   `registers/contract_amounts_not_issued.csv` (every part that is not issued, with the reason). The weak points of
   the rule are in [`CRITIQUE.md`](CRITIQUE.md) section 3.8.
4. **If the key of a payee address was stolen: change of the delivery address.** The default stays as in step 3:
   nothing to register. One case is provided for — a payee whose key is also in someone else's hands. Such a payee
   (“address 1”) may name another delivery address (“address 2”) if all of this holds: address 1 itself sent at least
   1 WGNK to address 2 by a direct `transfer` call not later than block 26,476,573; the request is signed off-chain
   with the keys of both addresses; address 2 is an ordinary key address. Two different requests for one address 1 —
   its payout is not issued and stays listed; an identical repeat changes nothing. There are no deadlines and no
   waiting periods. Only payouts on Ethereum are redirected, not native GNK. Requests are public (`redirects/`) and are
   verified automatically by this one rule; anyone can re-check them, and whoever sends payouts does so first
   (`python redirect_form/tools/verify_requests.py --online --history`). 139 of the 1,029 payees have at least one
   eligible address 2 (195 pairs). Lost keys are not covered: without the key nothing can be signed. The
   form: https://konyakoff.github.io/gonka-wgnk-bridge-compensation/ (the page is in [`docs/`](docs/); the rule, its code and tests are in
   [`redirect_form/`](redirect_form/README.md)). The exact conditions
   are in [`METHODOLOGY.md`](METHODOLOGY.md) section 5c, the risks that remain in [`CRITIQUE.md`](CRITIQUE.md)
   section 3.9.
5. **What the network has already done.** Governance proposal 124 passed, and the upgrade v0.2.17 was
   executed at Gonka height 7,585,000 (17 Dec 2026). The bridge completed by itself the 8
   burn records left pending before the hack — 6,048.59 GNK to 4 owners — so these burns are
   not in the register: the formula deducts what the bridge has delivered. The upgrade voided the
   72 records of WGNK burned during the incident and 9 invalid records; a voided
   record pays nothing. The upgrade pays no compensation: “No incident token distribution is included in this upgrade.”
6. **What remains to be done before the payout.**
   - A general rule about burns, not only a list of records: WGNK burned on the bridge after block 26,443,612
     gives no right to GNK, whenever the burn is made. WGNK burned before that block is paid once — by the bridge.
   - The bridge is moved to an administrative mode. The old WGNK contract has no pause: the old token stays
     transferable and gives no rights.
   - The bridge is relaunched with the token WGNK v2. WGNK v2 is issued only to the addresses and in the amounts of the
     register. The old token is not exchanged for the new one in any form.
   - The returned ETH is converted; who bears the fall of its price is the open question of section 6.
   - The sending itself: the kind of every address is re-read just before; a transfer of ETH carries a gas allowance,
     and the batch is built so that one failing recipient cannot revert it ([`CRITIQUE.md`](CRITIQUE.md) section 3.8).
7. **Payout.** WGNK v2 is issued by the relaunched bridge against GNK locked from the community pool and the old escrow;
   native GNK refunds on Gonka; USDT, USDC and ETH from the returned ETH. The order and timing of the
   payouts are not part of this proposal.

## 8. What you are asked to check

- Is the dividing line right — or should it be earlier (the first public alert at 18:28) or softer?
- Which option for trades after the warning?
- Is your address in the register, with the right amounts? An error of the calculation can be reported at any time
  (section 7, step 2).
- The weak points listed in [`CRITIQUE.md`](CRITIQUE.md): profit that stays with traders ($102,455), the generosity of
  the line, the concentration of payouts and of what option 3 adds, the price of the rule “one address is one person”,
  the contracts among the payees, the change of the delivery address, and above all the ETH price.
- Everything else: the code, the data, the arithmetic. See [`AGENTS.md`](AGENTS.md) and [`verify/`](verify/).
