**English** | [Русский](CRITIQUE.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2 and Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# Critique of the method — weak points and open questions

Status: 17 Dec 2026, version 0.4. This file is written against ourselves: it lists where the method is weak, whose
interests may not be covered, what was wrong in the published v0.1, v0.2 and v0.3 and has been corrected, and what cannot be settled from
on-chain data. Figures are for option 1 unless stated; every figure is reproducible from `model/critique.json` and the CSV
files in `model/critique/`. The reviews behind this file are in `reviews/`: three independent reviews of v0.1, three reviews
of the published register by a community member, independent re-checks of v0.2, v0.3 and v0.4, and an internal review
of an earlier, unpublished build of v0.4 against its own rules.

## 1. Summary

| # | Weak point | Size | Kind | What we did |
|---|---|---|---|---|
| 1 | The ETH price: the attacker's return is still held in ETH | return worth 813,807 USD on 2026-12-16 10:11 UTC against 1,071,794 on arrival; top-up 353,005 instead of 152,884 USD | open decision | disclosed with the three ways to allocate the loss; not in the register |
| 2 | Traders keep profit made during the hack | 102,455 USD, 131 owners | policy | disclosed; the slogan "nobody profits" carries a note |
| 3 | The dividing line is generous to those who bought after the hack was public | 107,761 of 122,254 USD refunded to traders | policy | disclosed with the alternative figure |
| 4 | Payouts are concentrated, and so is what option 3 adds | one address: 29.8% of the GNK part, 43.0% of money; of the refunds that option 3 adds (16,652 USD), 49% goes to four addresses | policy / verification | disclosed; liquidity positions recomputed independently; no cap per address is proposed (section 3.3) |
| 5 | The old token stays transferable and is still traded; the bridge paid two owners more than the formula gives | 11,639,730 unbacked WGNK in wallets; 4,090.78 GNK above the formula | risk / fact | the network upgrade v0.2.17 voided the claims made during the incident; a general rule on burns and “WGNK v2 only by the register” are stated (section 3.4) |
| 6 | One address is one person: a gain on a second address is not deducted | +888.68 USD of payouts against the old rule; 2,712.60 USD more by links made before the hack | policy, cannot be settled on chain | rule adopted in v0.2, no exceptions; price disclosed address by address |
| 7 | Errors found after publication | v0.3 → v0.4: 71 addresses, 213 amounts — contracts and addresses that receive a contract's amount (row 9), the burns that the bridge paid itself, the amounts between the two old thresholds and the end of window B; top-up 158,643 → 152,884 USD; earlier steps: v0.1 → v0.2 — 63 payees, 157 amounts, top-up 158,074 → 158,825 USD; v0.2 → v0.3 — 45 addresses, 139 amounts, top-up 158,825 → 158,643 USD | calculation errors; in v0.3 also a wrong rule for contracts | **fixed** (section 2) |
| 8 | Rules with thresholds chosen from the data; pools with a token that has no price; the cost of sending the payouts | cents to tens of USD | judgement | disclosed (section 3.7) |
| 9 | Contracts among the payees. The amount goes to the holder of record — the address where the token lay at the snapshot; only where the published code shows that the token would be lost there does it go by the contract's own books; what cannot be delivered is not issued | 33 contracts, 5,453.43 WGNK v2; 25 of them, which are not wallets, are paid at their own address (1,234.90 WGNK v2) and may never use the token; not issued: 1,323.13 WGNK v2 | rule; judgement in the one exception | rule replaced in v0.4 — v0.3 left 17 contracts unpaid (section 2.1); weak points in section 3.8. Check a contract in `model/critique/contract_payees.csv`; if the result is wrong, say so in the discussion |
| 10 | The GNK part is paid in the token of a bridge that is not relaunched yet | 13,037,037 WGNK v2 to 883 addresses | dependency | disclosed (section 3.8); whether WGNK v2 will be a token at a new address is a question to the team that relaunches the bridge |
| 11 | Sending ETH to addresses with an EIP-7702 delegation | 259 payee addresses, 26 of them owed ETH | risk of execution | a gas allowance and a batch that one failing recipient cannot revert (section 3.8) |
| 12 | Change of the delivery address when a key was stolen: helps few and adds a risk of its own | 139 of 1,029 payees can use it; of the 7 payee addresses swept on 12 Dec 2026 it helps 1 | rule | new in v0.4; the risks that remain are listed (section 3.9) |

## 2. Corrected after publication

### 2.1 Corrected in v0.4 (after the third community review)

On 11 Dec 2026 a community member reviewed v0.3 (remark 3.1 in `CHANGELOG.md` and in the column `thesis` of the table
of changes). v0.3 left 17 contracts unpaid — 956.24 WGNK v2 and 40.00 USDT — until their owners came forward. He
re-checked these 17 and reported that for 16 of them it can be established whose tokens they hold (for twelve the whole
amount, for four a part of it), and proposed to consider paying 755.78 WGNK v2 to 20 Ethereum addresses. In the main
point he was right: v0.3 withheld 956.24 WGNK v2, and for most of it there was no good reason. v0.4 pays or lists every unit of it:
758.94 WGNK v2 is paid; 0.000326 WGNK v2 is credited to 2 addresses whose totals stay below the payout threshold; the rest — 197.30 WGNK v2 of the two bridges and 0.000155752 WGNK v2 of the fee
vault — cannot be delivered to an Ethereum address or is below the payout threshold and is listed row by row in
`registers/contract_amounts_not_issued.csv`. The 40.00 USDT of one bridge's row are still not paid: they
are costs of traders who bought WGNK after the hack and sent it on through the bridge: the USDT left two addresses, each of which has a larger trading gain in its own row; the ETH left the wallet of a trading robot whose gain is in the row of its trading contract.

We examined each of the 33 contracts again from the chain with our own code — the code at the snapshot and now,
the published source, the addresses the contract names, the full history of its WGNK transfers, call traces of the
transactions that moved WGNK out — and re-derived the reviewer's facts instead of taking them on trust (section 5), except the 6 contracts that the single payout threshold made payable on 16 Dec 2026 (0.10 to 0.45 WGNK v2 each, 1.80 together): they were classified from the names of their published code, their function lists and the owners read on chain, without reading their source line by line, and were not re-checked independently.

| What the review said | What our check found | What v0.4 does |
|---|---|---|
| 17 contracts are left unpaid, although for 16 of them it can be said whose tokens they hold | confirmed in the main point: the debt is owed to the address where the token lay, and for 14 of the 17 nothing shows that a token sent there is lost | no contract is left unpaid (C-22, C-23, C-24) |
| The token bridge of another network: the WGNK it held backs wrapped WGNK; on Arbitrum the wrapped WGNK belongs to the owner of one liquidity position | figures confirmed: the bridge's own counter equals its balance, 431.15999168 WGNK, and the wrapped supply — 238.159991680 on Arbitrum and 193.00000000 on Solana; on Arbitrum all but 3,361 base units lay in one pool with one liquidity position, and its owner is a key address | that owner is paid 238.129269496 WGNK v2 at the same address on Ethereum; the Solana part is not issued (C-24) |
| The gate of a second bridge: a fee collector and two holders | both holders are confirmed, and three more key addresses held the wrapped token on HyperEVM (1.655973857 in all, the largest 1.631794404); the rest is fees — 2.094 collected on Ethereum and 2.09016249 held by the gate on HyperEVM, withdrawable only through the gate's own accounting — and 0.087536143 held by four contracts | the key-address holders are paid at the same addresses on Ethereum; the fees and the contracts' part are not issued (C-24) |
| The fee vault: an account with 2.011827327 WGNK is found in its books, but the link is not proven; nothing is proposed | the vault's own books name the account, and the accounts add up to the balance, 2.011983079 | paid to that account, which is itself a contract (C-23) |
| Two task contracts of an automation system (439.47 WGNK v2): pay the treasuries configured for them | confirmed that tokens did go from the system's vaults to the addresses he names; but from a task contract to such an address is a chain of three links, and by the code a token leaves the task contract only under conditions | paid at the contracts' own addresses (C-22) |
| Seven contracts: pay the contract itself | the same result | paid at their own addresses (C-22) |
| Four contracts: pay an owner, a multisig wallet, a solver, four signers | not taken over (below) | paid at their own addresses (C-22) |
| One contract: the owner of the remainder is not established | the same: not established | paid at its own address (C-22) |

**What we did not take over, and why.** Where the reviewer proposes the contract's own address, v0.4 does the same.
Where he proposes another address, we took it over only for the holders of the bridges' wrapped tokens, because there
the bridge's own record names them. His other addresses rest on chains of several links, on other networks or on
off-chain signatures; the four addresses he names for one trading contract have never sent a transaction on Ethereum.
An answer of `owner()`, `pendingOwner()` or `solver()` says who administers or operates a contract, not whose money it
is: a helper contract names its solver, but by the code a remainder is taken out only by its guardian; the `owner()` of
a fee jar is the burn address. A payment to the address of record needs no such statement, and it cannot reach a third
party.

What was wrong in v0.3 itself (the ids are those of `CHANGELOG.md`; every changed amount with its cause is in
`registers/changes_vs_v0.3.csv`):

1. **“The owner cannot be named” was treated as a reason not to pay** (remark 3.1; C-22, C-23, C-24). v0.3 asked of
   every contract who the people behind it are, and withheld the amount where Ethereum data gave no answer. That was
   the wrong question. The debt is owed to the address where the token lay at the snapshot; a contract is a holder like
   any other, and a payment there restores what was there before the hack. Not paying needs a reason of its own — that
   the token would be lost. For 14 contracts nothing shows that (517.14 WGNK v2, now paid at their own
   addresses). For the fee vault and the two bridges a token sent to the address would indeed reach nobody, but their
   own books name the holders, and v0.3 did not read them (2.01 and 239.78 WGNK v2 now paid).
2. **The pool was split by one of its two tokens** (our own finding, D-20; C-25). The pool of another protocol keeps a
   liquidity-share token and a liquidity-debt token. v0.3 read the share token and ignored the debt token of the same
   pool, although the larger holder had borrowed liquidity from it: 40,019,998,639 units of debt against 74,557,932,898
   units of shares. By the net position that holder gets 2,890.640099 WGNK v2 instead of 2,891.584908, and the second
   holder, a multisig wallet, 1.760607 instead of 0.815844. The amounts are small; for the smaller holder the error was
   more than twofold.
3. **A money row was routed by two `owner()` answers** (our own finding, D-21; C-30). The row of contract
   `0x0faeb60e1b406c2f84454f169a2512a5792e1aa8` is the USDT of 23 purchases (0.00 / 41.15 /
   254.91 USDT in options 1 / 2 / 3). v0.3 paid it to the multisig wallet that `owner()` names both for
   this contract and for the contract the USDT came from — a chain of two links, of the kind we refused elsewhere. v0.4
   applies the one rule “whose trade”: the WGNK of those purchases went to this contract, so the money is its own and
   is paid at its address; the wallet leaves the register. The second such row, 0.00157 ETH of a trading robot, now goes to the robot's contract and not to the key address
   that paid.
4. **The description of two contracts said more than was known** (description only). v0.3 called two trading contracts
   “a contract wallet of one key” and paid them as wallets. The transactions that moved WGNK out of them before the
   snapshot were sent by other keys — two for one contract, three for the other; the owner key is not among the
   senders. They are trading contracts with operators, like the others. They are paid at their own addresses as
   before, but as holders of record, not as wallets: v0.3 counted 5 wallets (296.09 WGNK v2), v0.4 counts
   3 (287.03 WGNK v2).
5. **A service contract with a balance of its own was in no row** (our own finding, D-22; C-27). The calculation has
   always treated routers and settlement contracts as infrastructure: a trade that passes through them belongs to the
   trader. But the settlement contract of one exchange protocol also held 706.90 WGNK of its own at the snapshot — fees
   and surplus left by 47 of the 66 settlements with WGNK, not drawn before the snapshot. Under the rule “holder of record” this balance is returned to the
   contract's address, like the fees of the other protocols. The finding came from applying the new rule to everything
   the snapshot holds, not from the review.

| Id | What was wrong in v0.3 | What is done | Addresses | Effect, USD (options 1 / 2 / 3) |
|---|---|---|---:|---|
| C-22 | 14 contracts that are not wallets were left unpaid because the owner of their tokens could not be named from Ethereum data. But the debt is owed to the holder of record, and nothing shows that a token sent there is lost | paid at their own address | 14 | +73.82 / +73.82 / +73.82 |
| C-23 | the fee vault was left unpaid although its own books name the accounts | paid to the account the books name | 1 | +0.29 / +0.29 / +0.29 |
| C-24 | the two bridges were left unpaid although the holders of the wrapped tokens are the bridges' own record | paid to the key-address holders of the wrapped tokens; the rest is not issued | 4 | +34.28 / +34.28 / +34.28 |
| C-25 (D-20) | the pool was split by the share token alone | split by the net position (shares minus debt); 0.94 WGNK v2 and a few cents move between the two holders | 2 | 0 in total |
| C-30 (D-21) | the money of `0x0faeb60e…` went to the owner wallet by two `owner()` answers; the money of a second trading contract went to the key address that paid | the money of a contract's row belongs to the contract that received the WGNK and is paid at its address | 4 | 0 / 0 / 0 |
| C-27 (D-22) | the settlement contract of an exchange protocol held 706.90 WGNK at the snapshot and was in no row: the address was treated as infrastructure | paid at its own address as a holder of record | 1 | +100.90 / +100.90 / +100.90 |
| C-28 | the text and the budget said that 99,599 GNK were not returned; the data had been collected ten hours before the first of the 18 contributions that returned them | the return is counted in full; no amount of the register changes, the top-up falls | 0 | 0 |
| C-29 | 8 burns made before the hack were in the register as native GNK, while the network upgrade v0.2.17 completes the same records | the bridge has paid them; they leave the register as already delivered | 3 | −279.45 / −279.45 / −279.45 |
| C-31 | window B ended at the block of the first data collection — a date without a reason of its own | it ends at block 26,476,573, the first publication of the compensation rules | 4 | 0 / −0.10 / +0.03 |
| C-32 | two payout thresholds of different value: 0.5 GNK for the GNK part and 0.01 USD for money | one threshold of 0.01 USD | 39 | +1.49 / +1.49 / +1.49 |
| **All** | | | **71** | **−68.74 / −68.84 / −68.71** |

The corrections from C-28 on come from an internal review of an earlier, unpublished build of v0.4 against its own
rules (13 – 16 Dec 2026) and from two facts that happened after the first data collection — the return of the remaining GNK and
the network upgrade. The same review changed wording that moves no amount: the largest items of the budget — the bridge
reserve and the money of liquidity positions — did not follow from the four rules as they were written, and the rules
now say it; the separate count of the two windows was only in the formula; “linked addresses” had no definition and
is replaced by the published list of the attacker's addresses; the end of window B and of option 3 was a date of data
collection; the steps to payout promised an objection window and a separate review that nobody could have run. Two
of its recommendations were withdrawn after a second look — to net the two windows into one
result and to refund in full a liquidity position left in the pool after the warning; both cases are named in
section 3.7.

Unchanged: the formula, the three options, the start of the windows and the warning as the dividing line, the
rule “one address is one person” and the pre-hack price. The form of payout changed in two points: the register no longer pays native GNK for WGNK burned before the attack —
the bridge paid those burns itself (C-29) — and the delivery address may be changed when the key of a payee address was
stolen. 71 addresses change against
v0.3 (213 amounts). Recipients:
929 → 982 / 968 → 1,021 / 976 → 1,029 (options 1 / 2 / 3); protocol
top-up: 158,643 → 152,884 / 162,118 → 156,013 / 175,735 → 169,425 USD; the GNK part
changes by −481.58 GNK in option 1. For the market escrow the result is the same as in v0.3 and the basis is
stronger: v0.3 relied on the transfer history (one address ever deposited), v0.4 reads the contract's own offers.

### 2.2 Corrected in v0.3 (after the second community review)

A community member reviewed v0.2 and made four remarks, and later a fifth (numbered 2.1–2.5 in `CHANGELOG.md` and in
the column `thesis` of the table of changes). We checked each one on chain. The first four were also checked by an independent
reviewer without our conclusions, and the figures of the three agree; the rule that answers the fifth was re-checked by
another reviewer, who disputed some of the decisions (section 5).

| Remark | Result | What changed |
|---|---|---|
| 1. An address is paid 1 USDC although the proceeds of its WGNK came back to it | facts confirmed; payout not changed | nothing in the register: the rule “one address is one person” has no exceptions. The case is named in section 3.5 |
| 2. Uniswap v4 swaps are missing | confirmed | three transactions added; three payouts of option 2 change by −0.000121 USD in total |
| 3. Payments for liquidity added through a service are not counted | confirmed | the payment is recorded to the user, whose payout stays zero; the service leaves the register (−0.0105 / −0.0210 USD in options 2 / 3) |
| 4. The cost of sending the payouts is not fully counted | confirmed for network fees | top-up: fees 1.63 → 10.32 USD in option 1 (10.90 USD in v0.4); the cost of converting ETH stays open (section 3.6) |
| 5. A pool of another protocol and other contracts are paid at an address where the token may not reach its owners | confirmed | one rule for every contract among the payees: 5 were paid as wallets, for 4 the addresses behind them were paid, 17 were not paid. That rule went too far and is replaced in v0.4 (section 2.1) |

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
   recipients of WGNK v2 (845 then, 883 now). It also counted three swaps of ETH into stablecoins where two currencies are bought.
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
   The answer of v0.3 overcorrected: it stopped paying every contract whose owner it could not name (section 2.1).

What the same re-check looked for and did not find: another Uniswap v4 pool with WGNK (there are 25, all known); another
transaction with a v4 swap or liquidity event of these pools; a second sender of a liquidity transaction left without a
row (0 after the correction); a difference between the 118 Uniswap v3 swaps of the database and the chain for the 24
hours before the attack.

### 2.3 Corrected in v0.2 (errors found after the publication of v0.1)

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
largest hold 77%; the largest, a trading bot, 23,260 USD. This equals 67% of the protocol top-up: the cheap
WGNK they sold were bought by people who are now refunded. The protocol cannot claw this back. The attacker kept
13.3 ETH. The 99,599 GNK he had sent to 18 other Gonka addresses were paid into the
community pool by recipients of that GNK on 23–25 Nov 2026 (17 of those addresses,
18 contributions), so all the GNK came back. The figure is a lower bound: robots that stood between a pool and a person and took the
difference have no WGNK movement of their own and are not in it, and the proceeds of one market-making robot are
understated by about 570 USD (METHODOLOGY section 11). List: `model/critique/profit_kept.csv`.

### 3.2 The line at the official warning is generous
Among owners without liquidity positions, option 1 refunds 122,254 USD to 149 owners. With the line at the first public
alert (Blockaid, 18:28 UTC on 18 Nov) it would be 14,493 USD to 54 owners; with the line at 22:30 (a dozen outlets) the total differs from the line at the warning by
1,092 USD only. Purchases in window A by these owners (without liquidity positions): 209,633 USD, of which 52,861 USD before the alert. Liquidity providers are
not affected by the choice (their USDT was bought out in the first minutes). Counter-argument: nobody is obliged to follow
security firms on X, and the project itself was silent until 00:24:07. The project's Discord was not checked; an earlier
explicit warning there would move the line.

The line is disputed from both sides. From the side of the treasury: of the 211,334 USD that 279
addresses paid for WGNK in window A, 99.7% was paid at less than half the pre-hack price — the buyer had
an option at no cost: a gain stays with him, a loss is refunded. From the side of the buyer: window B begins seconds
after the post, the first purchase in it came within seconds, and in the first hour 27 addresses
bought for 1,507 USD; they can hardly have read the warning. Whether a trader could have seen the warning
is settled by the choice of one of the three options for everyone; there is no separate review of individual
addresses.

### 3.3 Concentration
The largest recipient, a liquidity provider, receives 3,886,258 WGNK v2 and 126,431 USD — 29.8% of the whole GNK part, 43.0% of all
money, 31.6% of all value. 14 providers of liquidity in the Uniswap pools together: 36.8% of the GNK part and 58.6% of money. The ten largest recipients:
60% of value; the median payout is 48 USD and 592 of 982 paid addresses get less than 100 USD. The calculation is
formally consistent — these addresses held the liquidity the attacker bought out — but an error here costs more than in all
small payouts together, and whether any large recipient is related to the project team is not known to us. The proposal
asks no recipient to confirm anything; whether the largest recipients should disclose such a link is for the
community to ask. Liquidity positions were recomputed
for v0.1 by a separate reviewer without access to the model code, directly from Ethereum contract state at the three
blocks: all 200 positions, 544 position-block rows, 45 owners — no mismatch; the position table is numerically the same in
v0.2, v0.3 and v0.4. See `reviews/lp_recheck/REPORT.md`. List: `model/critique/top_recipients.csv`.

**What option 3 adds is concentrated too.** Option 3 costs 16,540 USD more than option 1 (83
addresses are paid differently), option 2 costs 3,128 USD more. Of the refunds of losses after the
warning that option 3 adds (16,652 USD by the formula), 49% goes to four addresses and
68% to ten; the largest such refund to one address is 4,250 USD in option 3 and
980 USD in option 2.

Where the money of those buyers went. After the warning buyers paid 23,137 USD for WGNK. 9,093
USD of it was received directly, in the same transactions, by one address that sold through offers at a fixed price.
That address had got its WGNK after the hack by transfers without payment and held none before the hack, so its gain
(11,161 USD) is deducted from nobody and stays with it, like every gain of section 3.1 (the address is in
`model/critique/profit_kept.csv`). Its 31 buyers are paid 1,079 / 3,148 /
12,141 USD in options 1 / 2 / 3, their purchases from other sellers included. If a seller and a buyer were one
person, option 3 would refund that person a trade with himself.

No link on chain between this seller, the address its WGNK came from, and its buyers was found in the transfers that
were read: the transfers of ETH, WETH, USDT, USDC, DAI and WGNK of 132 addresses from 18 Sep to
16 Dec 2026 show no direct transfer of money between them and no common ordinary address that sent money to them or
received it from them. The limits of that search: transfers of at least 0.002 ETH or 5 USD; not every one of the
31 buyers could be read; a counterparty shared by five or more addresses of the set was treated as
public infrastructure; a link through a third address, through an exchange or off chain cannot be seen this way.
Nothing here is a statement about anyone's intent: a buyer who bought on the fall through an aggregator, which chose
whose offer to fill, looks exactly the same. No simple rule tells the two apart. A cap per address was considered and
is not proposed: it would cut buyers for whom nothing suggests a link. The lever is the choice of the option.

### 3.4 Burns on the bridge: what the network upgrade settled and what stays open
After the attack 39 owners (the attacker excluded) burned 1,280,942 cheaply bought WGNK on the bridge to receive native GNK
(182,838 USD at the pre-hack price; the largest claim is 500,000 WGNK). 15 of these owners also
receive a money refund (26,353 USD): had the claims been executed, they would have got both the money and
the GNK. List: `model/critique/pending_burns_after_attack.csv` (burns of at least 1 WGNK).

**Settled.** Governance proposal 124 passed, and the network upgrade v0.2.17 was executed at Gonka height
7,585,000 (17 Dec 2026). It voided the 72 bridge records of WGNK burned during the incident
(1,280,942.81 GNK) and 9 records with invalid receipts (1,008 GNK);
a voided record pays nothing. The upgrade distributes nothing for the incident: “No incident token distribution is
included in this upgrade.”

**Paid by the bridge, and more than the formula gives.** The same upgrade completed the 8 records of
genuine WGNK burned before the hack: the bridge paid 6,048.59 GNK to 4 owners out of its
escrow. A right is paid once, so these burns left the register: 1,194.94 native GNK and 762.87
WGNK v2, 3 recipients. But the bridge paid 4,090.78 GNK more than the formula would have given
these owners: 4,001 GNK to an owner whose payout by the formula is zero, because his trading gain
after the hack is larger than his holdings, and the rest to a second owner who also made a gain. The register cannot
correct this — the GNK is delivered. Earlier drafts of this file said that those records had to be cancelled, not
executed; the network decided otherwise.

**What stays open.**

- *A rule, not a list.* The upgrade voids records by a list of epochs. The old WGNK contract has no pause, and the
  old token can be burned on the bridge on any day. The proposal therefore states a general rule: WGNK burned on the
  bridge after block 26,443,612 gives no right to GNK, whenever the burn is made. Until the bridge works by that rule,
  it is a statement on paper.
- *The unbacked tokens are still there.* 11,639,730 unbacked WGNK are in wallets, transferable and traded
  (1,661,423 USD at the pre-hack price). If WGNK v2 were issued by exchanging old tokens, they would be honoured
  as well. Hence the second rule: WGNK v2 is issued only to the addresses and in the amounts of the register, and the
  old token is not exchanged for the new one in any form.
- *“Stop the old contract” is not possible.* Earlier versions listed it as a precondition. The deployed contract is
  the bridge and the token at once and cannot be paused: the bridge can be moved to an administrative mode, the old
  token stays transferable and gives no rights. Void WGNK can still be offered to people as if it had value
  (section 3.7, “After the boundary”).
- Both rules are outside the reach of this repository: they are for the team that relaunches the bridge and for
  governance.

### 3.5 One address is one person
v0.1 treated addresses linked by a plain WGNK transfer after the attack (no money in the transaction) as one owner and
deducted one address's gain from another address's payout. A link of this kind is a guess: such a transfer also happens
between different people (a gift, a deal settled off chain, a deposit to a custodian). If the guess is wrong, an
innocent holder is paid less because of a stranger's trade — and he cannot disprove it. v0.2 therefore merges nothing:
a gain is deducted only from the address that made it. 46 groups of 102 addresses are no longer merged (59 of the 68
address pairs with such transfers would have been merged under the old rule). What looks like the one merge left is
not a merge of addresses on a guess: a private pool is looked through to the creator named in its creation event
(three pairs) — a record of the chain, the same step as looking through any other pool (section 3.8, weak point 11).

The price of the rule, computed by running the same data with the old rule (`model/critique.json` →
`one_address_principle`, `model/critique/plain_transfer_links_not_applied.csv`; both sides are taken before the
contract rule of section 3.8, the difference does not depend on it): payouts are higher by 888.68 USD in
option 1 (3 addresses change, 3 get more), 860.05 USD in option 2 and 669.46 USD in option 3 (6 addresses, 4 get more by
679.42 USD and 2 get less by 9.96 USD). Two addresses account for almost all of it: `0x34b9a31cd689bb73707f671b4cededad87afd99f`
(+668.46 USD) and `0x4fa15a23bc907a05980d024ad296c749756ed86e` (+219.22 USD) — each is a pre-hack holder linked by a transfer of
WGNK to an address that traded at a profit after the hack; the holder's own WGNK were not sold. If each pair is one
person, that person keeps the trading profit and is paid in full for the holdings.

**Links made before the hack are not in that price.** The comparison above looks at plain transfers made after the
start of the attack — the links that v0.1 used. By direct transfers of WGNK made before the hack, 3 more
addresses whose gain stays with them are linked to addresses that are paid in full: 19,004 WGNK v2
(2,712.60 USD at the pre-hack price) would not be paid if each such pair were one person. The rule is the same,
and so is its reason: a transfer between two addresses does not prove one owner.

What we checked for the old rule still stands as evidence: the USDT/USDC/DAI/ETH history of 106 of the 115 addresses
in these pairs (for six pairs — five through a hub address and one more — it was not collected), from two days before
the attack to the first data collection, shows money moving between the two addresses in 21 pairs, and against
the direction of the WGNK in 11 (7,245 USD in total); these counts take payments of at least 5 USD within 48 hours
of the transfer; with no threshold on the amount, money moved between the two addresses at some time in 36 pairs, and
against the WGNK within 48 hours in 15. By timing and amounts these look like top-ups of an owner's
own trading wallet, not sales. So many of the links probably are one person — but "probably" is not enough to reduce
somebody's payout. What cannot be seen at all: payment off chain; one person with two wallets that never touched each
other. The procedure does not soften this: a report that two addresses belong to one person, or that a deal was
settled by a separate transfer or off chain, does not change a payout (PROPOSAL section 7, step 2) — only one side of
such a deal would ever report it. The price is stated here instead. List: `model/critique/plain_transfer_pairs.csv`.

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
A return through a third wallet is not caught by this table, and the money history was collected only for 106 of
the 115 addresses linked by a plain transfer.

**The mirror case: a purchase with another address's money.** `0x0041949f5ada99c8e91b5080080e1ff72ff3a5c9` is paid
the 2.9 ETH it spent, although `0xbc134b3096d32a2e9617640579dff7fb5299948a` had sent it 3 ETH for the purchase and
received all the WGNK bought; the same pattern connects `0xb96e251ece7e8eb0d4903d8b486027d2a28a94e1` and
`0xf5b14661f696a6cc55083f2a1b9af8b06294a96f`. The amounts are right; whether the money goes back to the person who lost
it is not known. It is the same rule seen from the other side.

### 3.6 The ETH price — an open decision, not part of the register
The attacker converted everything he took into ETH (the bridge reserve at 1,769.43 USD per ETH) and returned ETH.
On the day of the return ETH was 1,806.08 USD and the return was worth 1,071,794 USD. As of 2026-12-16 10:11 UTC the
ETH has not been converted (the multisig has made 2 transactions in its whole life), ETH is 1,371.35 USD and
the return is worth 813,807 USD — 257,986 USD less (24.1%). Claims in ETH are paid in ETH and do not
depend on the price. Claims in stablecoins — 235,265 USD to people and the 884,799 USD bridge reserve
that backs bridged USDT/USDC of 18 holders on Gonka — have to be bought with ETH.

The register lists every stablecoin claim one for one and the top-up in this repository is computed at the ETH price of
the first data collection (1,729.15 USD): 152,884 USD in option 1. At the current price it would be 353,005 USD
(options 2 and 3: 356,053 and 369,054 USD). Measured from the attacker's conversion rate, the fall of
ETH adds 222,661 USD to a shortfall of 130,344 USD that existed anyway. Who bears the added part is
for the community to decide; three ways are on the table (option 1 figures):

| Way | Stablecoin claims are paid | Community pool pays in total | Share of the pool |
|---|---|---:|---:|
| 1. The community pool bears it | in full | 353,005 USD | 2.41% |
| 2. Holders of stablecoin claims bear it pro rata | cut by 19.9% (people lose 46,769 USD, reserve holders 175,892 USD) | 130,344 USD | 0.89% |
| 3. Half and half | cut by 9.9% | 241,674 USD | 1.65% |

Things that matter for the choice and are visible in the data: the ETH lay on the bridge administrator's multisig while
it fell, not with the claimants; three addresses hold about 90% of all stablecoin claims (one account with 607,254 USDT of
the reserve, the governance-controlled community-sale contract with 276,751 USDT, and one liquidity provider), so the
choice is mostly about them; the community-sale contract is the community's own money, so under way 2 the community still
bears that part (55,016 USD). Nothing is sent to the reserve holders — the reserve is restored in the bridge —
so a cut of the reserve needs a mechanism of its own (reduce balances on Gonka by governance, or leave the bridged
stablecoins partly unbacked). Every further 1% move of ETH changes the figures by about 8,000 USD until the ETH is
converted. The figures of this section at the current price leave out the network fees of sending the payouts (about
9 USD). The share of the pool is taken at the pre-hack GNK price, against the pool without the GNK the attacker
returned (those are owed to WGNK holders).

**The community's own part of the reserve — a separate line, for information only.** 276,751 USDT of the
reserve back wrapped USDT held by the community-sale contract. Its administrator is the governance module of the
network: nobody holds a key to it, and its funds move only by a governance vote. In that part the community pool
restores the backing of the community's own money, and the headline top-up includes it. For scale, without this
amount: at the ETH price of the first data collection the returned ETH and GNK covered the claims of all outside
holders with 123,867 / 120,738 / 107,326 USD to spare (options 1 / 2 / 3), and at the price
of 2026-12-16 10:11 UTC they do not — 76,254 / 79,302 / 92,303 USD are missing. The
line is for information: the top-up is not reduced by it, and no decision about the order of payouts is made or
proposed here.

**What the protocol holds besides the attacker's return** (read on 16 Dec 2026: Gonka height 7,564,763,
Ethereum block 26,641,343). No free stablecoins and no ETH. The bridge's USDT and USDC were all withdrawn — the
bridge contract holds none of either; the community pool and the accounts of the network's modules hold only GNK
(all 19 module accounts and 168 contracts of the network were read). The only USDT under
governance control that does not depend on the bridge is 1,425 USDT in the community-sale contract, which
came from Kava by IBC. So payouts can come only from the 593.435 ETH of the return and from the GNK of the
community pool.

**What the conversion itself will cost is not in the top-up either** (remark 4 of the second community review). The
top-up counts the network fees of sending the payouts (10.90 USD in option 1) and nothing for selling ETH for
1,120,064 USD of stablecoins: the fee of the pool, slippage, the overhead of the multisig, locking GNK in the
new bridge. These depend on how and when the conversion is done and belong to the same open decision.

### 3.7 Smaller assumptions
- **Whose trade.** For 64 owners the purchase (or sale) was paid by another address in the same transaction (relayers,
  CoW Swap, a purchase to another wallet, a trading contract paid by its operator). By the one rule the trade belongs
  to the address whose WGNK changed; the refund currency and the payee follow from that transaction (4,163 USD
  net in window A). The opposite rule — money back to the payer — would hand the refunds of many buyers to the
  services that settled for them. The price: where one person paid from one address for WGNK delivered to another,
  the refund goes to the receiving address (section 3.5, the mirror case).
- **Thresholds chosen from the data.** A no-money address with under 10% of the WGNK of its side is a fee recipient
  (the largest such share in the data is 8.4%); a single main buyer with at least 90% of a pool leg gets the whole leg;
  an outside receiver of at least 50% of a pool leg is the seller's payout address; attributed third-party money is
  replaced by a valuation only if four times smaller. Different thresholds within reason move a few payouts by cents to
  tens of USD; an independent reviewer who valued three cases differently differs by 0.03, 0.11 and 0.17 USD.
- **Tips.** A tip paid to a block builder is neither proceeds nor a purchase price. Where the payer of a sale also paid
  the tip out of the same wallet, his net flow is taken.
- **Window-B netting.** In options 1–2 a net loss after the warning is ignored (or scaled) as a whole, including proceeds of
  sales inside it; the red team measured 2,606 USD of such proceeds for 22 owners in v0.1.
- **The two windows are counted separately.** A gain of window A is deducted even where window B ends with a larger
  loss, and in option 1 that loss is not refunded. In the data this decides the payout of two holders: each took money
  out before the warning — one sold his pre-hack WGNK, the other made a gain on reselling — and after the official
  warning each bought the voided token. Their WGNK v2 is lower by 3,860.79 in option 1 and by 1,436.31
  in option 2 than in option 3; this is the whole difference of the GNK part between the three options. Netting both
  windows into one result would pay them 551.08 / 205.02 USD more in options 1 / 2. It was considered
  and rejected: it would refund a part of a purchase made after the warning to two of the 92 addresses
  with a loss after the warning and to none of the others, and a purchase after the warning could lift a deduction.
- **A liquidity position left in the pool after the warning.** Money washed out of a position by other people's sales
  after the warning is a result of its owner after the warning, although the owner may have done nothing: a position
  is a standing offer to buy WGNK for one's own money, and before the warning the same change is refunded as the
  owner's trade. 2 owners of positions made no transaction of their own after the snapshot; 48.14
  USDT of their loss after the warning is not refunded in option 1.
- **Deliverability.** Addresses that never sent a transaction, and the rule for contracts among the payees: section 3.8.
- **One base unit.** For one address (`0x5ec2ea4e…adaa7`) the USDC amount of option 3 is one base unit (0.000001 USDC) above
  options 1 and 2 — a trace of rounding where the options are compared; it does not affect a payout.
- **Payout threshold.** One threshold of 0.01 USD: a row is paid if its GNK part is worth at least 0.01 USD at the
  pre-hack price or its money together is more than 0.01 USD, and a paid row goes out whole. 113 addresses have
  a computed amount below it (0.50 GNK in total); amounts below the threshold are not paid and not reserved,
  and they are listed in `registers/below_payout_threshold.csv`. Up to v0.3 the GNK part had a threshold of its own,
  0.5 GNK — seven times higher in value; the 39 addresses that lay between the two are now paid
  (10.42 WGNK v2 in all), 6 of them contracts, each with a decision of its own, and 2
  more senders of bridge requests in flight get their GNK back. The top-up grows only by the network fees of the new
  transfers: the GNK itself is covered by what came back.
- **WGNK at service addresses.** At the snapshot 259.50 WGNK lay at the address of the WGNK contract itself: five mints
  that one user addressed to the bridge contract by mistake. The chain treated them as burns and has already released
  the GNK (`gonka-ai/gonka`, issue 2192), so nothing is owed on them and they are in no row. 706.90 WGNK lay in the
  settlement contract of an exchange protocol; since v0.4 it is paid at the contract's address as a holder of record
  (C-27). Liquidity positions add up to the pool balances with a gap of 1,126 WGNK: uncollected protocol fees of
  Uniswap (at the snapshot 892.89 and 4.20 WGNK in the two v3 pools and 228.33 WGNK in the v4 pool manager; 0.41 WGNK of
  the gap is not explained by them). A pool stores no recipient for them: only the controller of the protocol may
  collect them, it held no WGNK at the snapshot, and a transfer to a pool is credited to nobody. So they are not paid
  — the same as the protocol fee of the pool on Arbitrum. Since v0.4 they are rows of
  `registers/contract_amounts_not_issued.csv`, like that fee (1,125.83 WGNK in 3 rows): up to v0.3
  the list showed the fee on Arbitrum and not the same kind of balance on Ethereum.
- **Pre-hack price.** p0 is the 24-hour VWAP over all pools (0.142737). v0.1 and v0.2 had it without the Uniswap v4
  WGNK/ETH pool (0.142881); the correction changed the GNK part of option 1 by −49.81 GNK. With windows from 1 hour to
  7 days the deductions for sellers change by a few thousand GNK at most (these alternatives are computed as before, on
  the WGNK/USDT pools the database tracked, without the v4 WGNK/ETH pool).
- **Pools with a token outside the set of currencies.** Swaps of WGNK against AURS or UDS are not in the market weight of option 2,
  and what a liquidity position in such a pool earned in that token is not seen. AURS has no confirmed price; UDS has
  one in the package's own data and is left out by the choice of the set (METHODOLOGY section 11). The independent reviewer valued all 16
  swaps of the AURS/WGNK pool after the warning (4,276.611 WGNK, about 54.83 USD at the price of the nearest v3 swap):
  the weight would be 0.217074 instead of 0.2175681, and three payouts of option 2 would be lower by about 0.027 USDT
  in total. For one buyer (`0x9df59ccf737746743b6a1789a954982926d7d0c1`), who put the WGNK he bought into another
  address's position in the AURS pool, the proceeds of that position are not seen: up to about 42 USD in option 3. The price of AURS is not confirmed, so nothing of this is in the register.
- **Cost of sending the payouts.** The fee part of the top-up assumes one transfer per recipient and 60,000 gas per
  token transfer, at the gas price of the first data collection: 9.33 USD for 883 recipients of WGNK v2. A plain WGNK
  transfer in the data takes about 38,115 gas (median of 165 transfers), a mint by the bridge to one recipient about
  292,196 (the only mint in the two windows, the attacker's): a range of 5.93–45.46 USD. Batching and the gas price of
  the day will move it further.
- **Money that is nobody's row.** In 1,973 transactions an address had a money movement of at least 0.01 USD, no
  WGNK movement (of 1 WGNK or more) and no row of its own, and the rule “a third party paid” did not use it: 3,586 cases at 544
  addresses — fees of swap services, profit of robots, hops of a route (`model/critique/unattributed_money.csv`). They
  are not parties to a trade in WGNK. 15 of these addresses are payees for their own holdings or trades; what they
  received as a service in other people's transactions (the largest such amount is 143.40 USDT) is not deducted from
  them. No sender of a liquidity transaction and no recipient of a position NFT is among the cases.
- **Two branches of the code** that the formula does not show (METHODOLOGY section 5): money is refunded only when
  the net loss is above half a cent, and per currency a later option is never below an earlier one. Each changes the
  amounts of one or two addresses by cents.
- **Other networks.** Only trades on Ethereum are counted; what happened to wrapped WGNK on other networks after the
  hack is not computed (METHODOLOGY section 11).
- **After the boundary.** Trades after block 26,476,573 count in no option. The old token cannot be stopped and is still
  traded. From the first data collection (block 26,475,449) to 15 Dec 2026 (block 26,636,350) there were
  1,478 transfers of WGNK and 1,395 swaps in the pools; 46 addresses bought, 18
  of them not in the register, and paid 2,195 USD — 1,449, 296 and 449 USD in the
  three full weeks. These figures are counted from the first data collection and so include the one sale and the one
  transfer that are now in window B (below). The net losses of those buyers are about 1,430 USD at 31 addresses; none of
  it is refunded in any option. All the pools together held 934 USD at the end of that period. The money
  figures of this paragraph are partly estimates: 42.6% of the turnover was read exactly, the rest valued
  by the pool's side of the swap.
- **The price of the boundary.** Up to v0.3 window B ended at the first data collection. Moving its end to the first
  publication of the rules (block 26,476,573) added one sale of 264.27 WGNK (block 26,476,227), one transfer
  without money and no purchase. The seller's refund changes by −0.82 / −3.29 USD in options 2 / 3;
  the sale went through a pool, and the refund of the one liquidity provider whose position it crossed changes
  by +0.72 / +3.32 USDT, because his loss after the warning grew. So the provider is refunded more for a sale
  that another address made after the warning — the formula counts a change of a position as a trade of its owner, and
  the rule gives no exception; the smaller refund of the seller balances most of it. All payouts together change by 0.00 /
  −0.10 / +0.03 USD in options 1 / 2 / 3. A line without an end would by 15 Dec 2026 have added about 770 USD to option 3 — little,
  but without a ceiling: while purchases are refunded for the future, a seller and a buyer can produce a refund
  between them. With the line in the past and not later than the rules, they cannot. The weak side: the line rests on
  the publication of a draft by a community member, not on an official act; in practice the line is usually drawn
  earlier — at the hack or at an official warning — and a full refund of trades made after an explicit “do not trade”
  was not found in practice at all. Option 3 is itself more generous than practice; the boundary only limits it. And
  although no rule promised a refund before that block, the warning itself said that compensation of WGNK holders was
  for the community to decide: a buyer after it could hope for a favourable decision.

### 3.8 Payout in WGNK v2 to the Ethereum address; contracts among the payees
Pre-hack WGNK comes back as WGNK v2 to the same Ethereum address: 13,037,037 WGNK v2 to 883 addresses in option 1. The rule
was chosen because the Ethereum address of every payee is known, while only 61 of these keys have ever signed a transaction
on Gonka and for part of the payees no Gonka address can be derived at all. Some of these addresses are smart contracts.
The rule for them was replaced in v0.4 and comes first; the other weak points of this form of payout follow.

**Contracts among the payees: the rule** (METHODOLOGY section 5b). 33 contracts have an amount of their own:
5,453.43 WGNK v2 and a little money.

1. The debt is owed to the holder of record — the address where the asset lay at the snapshot block. The calculation
   does not look for an “end owner” inside a contract.
2. It is paid by one transfer to that same address — a key address, a wallet or any other contract. No verification,
   no confirmation: the transaction itself is the proof of performance.
3. The only exception: where the published code shows that a token sent to the address would reach nobody (it is
   credited to nobody and cannot be taken out), the amount goes by the contract's own books — a pool by the net
   position (liquidity-share tokens minus liquidity-debt tokens), a market to the makers of its offers, a fee vault by
   its accounts, a bridge of another network to the holders of its wrapped token at the snapshot time. A holder on
   another network is paid at the same address on Ethereum only if it is a key address.
4. What the exception cannot deliver to an Ethereum address is not issued. It stays a row of
   `registers/contract_amounts_not_issued.csv` with the amount and the reason. There is no reserve, and the holder's
   right does not lapse: if the holder comes forward, the payout is assigned by an ordinary governance vote.
5. Nothing is redirected by inference — not by `owner()`, not by a “treasury”, not by a chain of calls.

Money (USDT, USDC, ETH) in a contract's row follows the general rule “whose trade”: it belongs to the contract that
received the WGNK and is paid at its address, whether or not the contract held WGNK at the snapshot.

| Group | Contracts | WGNK v2 | Where the amount goes |
|---|---:|---:|---|
| Wallets (multisig, smart wallets) | 3 | 287.03 | their own address, as in v0.3 |
| Other contracts: task contracts, fee collectors, trading and settlement contracts | 25 | 1,234.90 | their own address — the token is returned to the address where it lay at the snapshot block; the code of 15 of them is not published |
| Both together: paid at their own address | 28 | 1,521.93 | |
| By the contract's own books: a pool (net positions), a market (offers), a fee vault (accounts) | 3 | 3,494.41 | the addresses the books name |
| Two bridges of other networks | 2 | 437.09 | 239.79 WGNK v2 credited to 6 key addresses that held the wrapped token (239.78 WGNK v2 paid to 4 of them, the totals of the others stay below the payout threshold); 197.30 WGNK v2 is not issued |
| **All** | **33** | **5,453.43** | |

No contract is left unpaid any more (v0.3: 17 contracts, 956.24 WGNK v2 and 40.00 USDT). Not issued in all:
1,323.13 WGNK v2 in 14 rows (about 189 USD), of which 193.00 WGNK v2 is the wrapped
WGNK on Solana; the rest is what two bridges cannot deliver and the balances of the Uniswap pools above their
positions. Two of the contracts paid at their own address are trading contracts that held no WGNK at the snapshot and
have only money in their rows (0.00 / 41.15 / 254.91 USDT in options 1 / 2 / 3 and
0.00157 ETH). Besides, 40.00 USDT and fractions of ETH of one bridge's row are not paid — the one
named exception to the rule “whose trade”: they are costs of traders who bought WGNK after the hack and sent it on through the bridge: the USDT left two addresses, each of which has a larger trading gain in its own row; the ETH left the wallet of a trading robot whose gain is in the row of its trading contract (as in v0.3). The decisions with their evidence
are in `registers/contract_payee_notes.csv`, the shares in `registers/contract_beneficiaries.csv`. The first file has
35 rows: the 33 contracts and 2 contracts that only receive another contract's
amount — a multisig wallet and a smart vault.

The common practice is to take contracts out of an automatic payout and verify them case by case. We do not: the
25 contracts that are not wallets get 1,234.90 WGNK v2, about 176 USD, a manual review of each
address would cost more than the amounts, and a payment to the address of record cannot reach a third party.

**What may be wrong with it.**

1. **A token returned to a contract may stay there unused.** The code of 15 of the 25 contracts is
   not published. The largest amount, 425.32 WGNK v2, sits in a task contract that passes a token on only under
   conditions: by its code a token leaves it only to the smart vault of its system, and only if the vault's oracle has
   a price for the token and the amount is worth at least 100 DAI — and this amount is worth about 61 USD. A new token
   may simply stay there. The account that the fee vault's books name is itself a contract, a smart vault of an
   automation system (2.01 WGNK v2). These are protocols and trading robots, not ordinary holders; nobody is worse off
   than at the snapshot, but the real owner may never use the token.
2. **“The token would reach nobody” is read, not tested.** The exception rests on reading the published code, not on a
   test run. It holds for the present code and without an action of the administrator: an upgrade could change it. The
   code behind the pool's proxy has already been replaced since the snapshot; what we read is the present code.
3. **The rule assumes that WGNK v2 is a token at a new address.** The public record of the development points that
   way: the deployed bridge is the token contract itself, it cannot be upgraded or paused, and the open work on the
   bridge in `gonka-ai/gonka` speaks of a new contract registered through governance (pull requests 1551 and 2302,
   read on 13 Dec 2026). The proposal states that WGNK v2 is issued only to the addresses and in the amounts of the
   register; neither the address of the new token nor the technical way of issuing it is announced. If the token were kept at the old address, a payment to a bridge
   would restore the backing of its wrapped token by itself, and the exception for the bridges would not be needed.
4. **The bridges' holders are read on other networks.** Arbitrum and HyperEVM are read through nodes that serve
   historic state; the Solana part is read from the present state (no transaction of those accounts after the snapshot
   time). The holder of 193.00 wrapped WGNK on Solana gets nothing unless he comes forward. On Arbitrum the calculation
   goes one step further than the bridge's own record: the wrapped token names a pool contract as its holder, and the
   whole amount of the pool (238.129269496 WGNK v2, the largest amount paid through a bridge) is given to the owner of
   its only liquidity position; the pool's protocol fees are not issued. On HyperEVM the same step was not made for
   four contracts, which together hold about one cent at the pre-hack price. A stricter reading would not issue the Arbitrum
   part either.
5. **“The same address on Ethereum” is safe only for key addresses.** A contract at the same address on another
   network is not the same owner, so contracts that held wrapped tokens there are not paid (0.09 WGNK v2).
6. **The pool is split by units that are not quite the same.** The amount of the pool — 2,892.40 WGNK v2 and
   113.81 / 122.19 / 161.31 USDT in options 1 / 2 / 3, the losses of both windows —
   is split by the net positions at the snapshot. The units of the share token and of the debt token differ by accrued
   interest (about 0.08%, which is 0.0016 WGNK between the two holders); no adjustment is made.
7. **Fees of protocols are paid like everything else.** 1,170.28 WGNK v2 — 706.90 in a settlement contract, 440.05 in
   4 task contracts, 16.10 in 3 fee collectors, 5.23 in a fee jar, 2.01 through the fee vault — are income of
   protocols, not a loss of a person.
   They are paid by the same rule: what lay at an address before the hack is returned there. One more contract, with
   no published code (21.16 WGNK v2), receives fees from a swap aggregator; whose they are is not known. The
   6 small contracts that the single payout threshold made payable (1.80 WGNK v2 together; two task
   contracts and two fee collectors among them are counted above) are of the same kinds — fee collectors, task
   contracts, a staking contract, a contract that swaps pass through.
8. **What is not issued stays unpaid in fact.** The 1,323.13 WGNK v2 are not a saving of the protocol by intent,
   but they stay unpaid until someone comes forward. There is no deadline and no reserve. A right to such an amount is
   proved by a signature with the key of the address recorded in the list — for the wrapped WGNK on Solana, by the key
   of the wallet there; without that, anyone could come forward in the holder's name.
9. **The classification is still made by hand** and dated 13 Dec 2026, for the contracts added by the single payout threshold 16 Dec 2026 (`registers/contract_payee_notes.csv`). No
   formula produces it. The kind of an address can change and has to be re-read before anything is sent; the column
   `payee_address_kind` is only a coarse label.
10. **The money of a contract's row goes to the contract.** The 23 purchases of
    `0x0faeb60e1b406c2f84454f169a2512a5792e1aa8` were paid by another contract; the code of neither is published, and
    `owner()` of both returns the same multisig wallet. By the rule “whose trade” the refund goes to the contract that
    received the WGNK; who can dispose of the money does not change. The purchases were started by eight different
    senders: if the contract traded for others, the money reaches them only through it. For a second trading contract
    the refund of 0.00157 ETH goes to the contract and not to the key address that paid and that its `owner()`
    names — there the destination became less convenient for the owner. It is the same risk the proposal accepts for
    WGNK v2 at the 25 contracts that are not wallets. The alternative — money back to the payer — could not
    stay an exception for two contracts: applied to every purchase paid by another address, it would hand the refunds
    of many buyers to the services that settled for them.
11. **Three ways to look through a pool, one of them without netting.** A Uniswap pool is looked through to its
    positions and a private pool to the creator its creation event names; in both the pool's result is part of the
    owner's own result and is netted with his trades in full. The pool of another protocol is looked through by its
    books at the snapshot, and what an address receives this way is added without netting. No address that receives a
    share has a gain to deduct, so no amount depends on the difference; the calculation stops if one appears. The
    money of the token bridge's row is the named exception to the rule “whose trade”: the trade is the bridge's, and
    the money is paid to nobody. The USDT left two addresses, each of which has a larger gain in its own row; the ETH
    (0.0002 to 0.0016 ETH by option) left a wallet that has no row — the gain is in the row of the trading contract of
    the same robot. Other readings are possible: to pay that money to the holders of the wrapped token, or back to
    the addresses it left.
12. **Service addresses are judged one by one.** Up to v0.3 three balances of the snapshot were in no row (section
    3.7). v0.4 returns one of them — 706.90 WGNK of the settlement contract of an exchange protocol — to the
    contract's address (C-27, our own finding D-22): these are fees and surplus of that protocol, like the fees of the
    other protocols. Only its balance at the snapshot entered the register; the trades that pass through it are still
    attributed to the traders, and the contract's own result after the hack is not computed — it is the only address
    that receives its balance of the snapshot without passing the calculation of trades (after the snapshot
    49 transactions with WGNK went through it, and by the estimate of the internal review it kept 17 to
    49 USD of fees; for any other address the formula would deduct such a gain). The other two stay out
    of the payouts, each for a stated reason: for the 259.50 WGNK at the address of
    the WGNK contract itself the chain has already released the GNK, and for the 1,125.42 WGNK of uncollected protocol
    fees in the Uniswap pools the pools store no recipient — only who may collect them, and that controller held no
    WGNK at the snapshot. The settlement contract is a common pot: by its code any one of the solvers admitted by the
    protocol can move the whole balance in a settlement, and that the balance belongs to the protocol follows from its
    off-chain rules, not from the code. A different reading is possible for each of the three.

**What you can do.**

- Check a contract: `model/critique/contract_payees.csv` lists every contract with its decision, the reason, the amount
  the formula gives it and where that amount goes; `registers/contract_amounts_not_issued.csv` lists every part that is
  not issued.
- If you control one of these contracts, or hold a wrapped token of one of the two bridges, and the result is wrong —
  for example, your contract cannot use a token sent to it by a plain transfer — say so in the
  [discussion](https://github.com/gonka-ai/gonka/discussions/2306). There is no separate procedure for contracts.
- If you are the holder of the wrapped WGNK on Solana, come forward: the amount is not written off, and its payout can
  be assigned by an ordinary governance vote.

**Other weak points of the payout in WGNK v2.**

- **A dependency.** Nothing of this part can be paid before the bridge is relaunched and its token exists; the register
  assumes 9 decimals, as in WGNK, and a token at a new address (weak point 3 above). The GNK that backs WGNK v2 one for one (13,038,547 GNK needed in option 1, native refunds
  included) has to be locked in the new bridge first.
- **The holder is not asked.** Someone who would rather hold native GNK has to bridge back himself. The only payouts in
  native GNK are the ones where the asset had never left Gonka: 1,509.90 GNK to 29 senders of requests that
  were never minted. (The burns made before the attack were paid by the bridge itself, section 3.4.)
- **Addresses that never sent a transaction.** 123 payees (766,052 WGNK v2) have never sent an Ethereum transaction; one more is new in v0.4 — the largest holder of a bridge's wrapped token on HyperEVM (1.631794404 WGNK v2). They
  no longer need a claim, but nothing shows that the key is still held: such an address may be a deposit address of a
  service or a lost wallet, and tokens sent there may never move.
- **Delegated key addresses.** 259 payees (7,011,405 WGNK v2 in option 1, 53.8% of this part, the largest recipients among them) are key
  addresses with an EIP-7702 delegation: the address runs the code of a wallet contract it points to, and its key can
  change or remove the delegation. They stay under their key and are paid like any key address. The kind of every address
  is a snapshot of 16 Dec 2026 and has to be re-read before anything is sent.
- **Sending ETH to delegated addresses.** On 16 Dec 2026 259 payee addresses carried such a delegation;
  26 of them are owed ETH (24.34 ETH in option 3). By a trial run on a node, with no transaction
  sent, a plain transfer of ETH with the usual gas limit of 21,000 does not go through to such an address: it needs
  15 to 118 units more, and about 4,900 more for one kind of wallet code. A payout
  made from a contract by a call that forwards only the fixed stipend of 2,300 gas would not reach 4
  of them. These four figures were measured on the register of the first build of v0.4 and were not run again for the
  recipients that the single payout threshold added. So ETH has to be sent with a gas allowance, in a batch that one failing recipient cannot revert, and the
  code of every address has to be re-read right before the sending: between 13 and 16 Dec 2026 three more addresses
  got a delegation. None of the wallet contracts these addresses point to forwards incoming ETH today.
- **Requests in flight are not netted.** Refunds of requests that were never minted are not reduced by a gain made elsewhere: a sender whose payout on Ethereum
  is reduced to zero by his trading gain still gets the GNK of his request back.
- **Old and new token.** WGNK v2 is distributed by the snapshot, not by exchanging old WGNK: an exchange would honour
  the unbacked tokens too. The old contract cannot be stopped, so void WGNK can still be offered to people as if it had
  value (section 3.4).
- **Order of payouts.** If WGNK v2 becomes tradable before the money of liquidity providers and buyers is returned, new
  pools open with tokens on one side and no money on the other. The order and timing of the payouts are left to a
  separate decision and are not part of the register.

### 3.9 Change of the delivery address when a key was stolen
The rule is new in v0.4 (PROPOSAL section 7, step 4; METHODOLOGY section 5c). Its cause: on 12 Dec 2026 the balances
of several thousand wallets were swept to one address by transactions signed with the wallets' own keys — by the
reports, a theft of keys. 7 payee addresses of the register are among them. For such an address a payout
sent to the address of the register can be taken by whoever else holds the key. A signature alone cannot help: the
owner and the thief sign with the same key. The rule therefore rests on something done before the theft and recorded
on chain — a direct transfer of WGNK from the payee address to the new address not later than the end of window B.
Its weak points:

1. **It helps few.** 139 of the 1,029 payees have an eligible second address; for the others nothing
   changes. Of the 7 payee addresses swept on 12 Dec 2026 the rule helps 1; the other
   6 are holders who had sent WGNK to no other address before the boundary, and they are paid like
   everyone else, at the address of the register. A payee who lost a key is not helped at all.
2. **A new risk for payees whose key is safe.** Without the rule such a payee risked nothing. With it, a person who
   is talked into signing the genuine text with both keys redirects his own payout. The damage is limited by the
   conditions — address 2 must have received WGNK from address 1 before the boundary and must sign itself, so a fresh
   address of a fraudster cannot be named — but it is not zero.
3. **Whoever emptied the wallet before the boundary passes the check.** If someone who held the key then sent the
   WGNK of address 1 to an address of his own, that pair is eligible and he holds both keys. The register has payees whose
   records fit this pattern. Without the rule he could take the payout anyway. The owner can answer only
   with a request of his own, which makes the payout “not issued”; an owner with no eligible address of his own
   cannot do even that.
4. **A redirect can be blocked.** Someone who holds the key of address 1 and controls another eligible address 2 can
   file a second, different request. He gains nothing — the payout is then not issued — but the owner does not get
   the redirect either; the payout stays listed until a governance vote.
5. **No cancel and no dates.** A request cannot be withdrawn, and the outcome is whatever the public list says when
   the payer reads it. The payer has to verify the list in `redirects/` again and compare it with its history
   (`python redirect_form/tools/verify_requests.py --online --history`, and the same file of the latest release): a row
   removed from it would turn “not issued” back into a redirect. GitHub cannot limit who writes to one folder of a
   public repository, so this check is made after the fact.
6. **It depends on outside services.** A request is filed through GitHub and checked against public Ethereum
   nodes (a pool of several operators; if too few of them answer, a request waits). A fake copy of the form cannot redirect a payout to a fresh address, but it can still talk a person into
   revealing a seed phrase; the genuine form never asks for a key, a seed phrase, a transaction or an approval.
7. **Not everything was tried with real wallets.** The checks of the form were made with test keys; signing with the
   common wallets was verified by their documentation.

## 4. Checked and not confirmed

- No WGNK mint after the attack other than the attacker's 22,000,000; every genuine mint is matched to a Gonka request by its request id.
- No pool with WGNK outside the calculation that had a trade: 25 Uniswap v4 pools by their `Initialize` events, all read; on
  the factories of Uniswap v2/v3, Sushi v2/v3 and Pancake v2/v3 (asked for pairs of WGNK with WETH, USDT, USDC, DAI, WBTC,
  AURS and UDS) two more Uniswap v3 pools exist, with no event and dust
  (METHODOLOGY section 11).
- WGNK supply at the snapshot is fully assigned (owners' wallets, the service contract of C-27 among them, + pools + the 259.50 WGNK at the address of the WGNK contract itself).
- No wrapped WGNK of the two bridges outside the three networks that were read: the first bridge's own counter,
  431.15999168 WGNK, equals the wrapped supply found (238.159991680 on Arbitrum and 193.00000000 on Solana), and the
  locked balance of the second, 3.83367249 WGNK, equals the wrapped supply on HyperEVM.
- No liquidity position changed hands between the snapshot and the warning; one v4 position NFT changed owner after it.
- Wrapped USDT/USDC balances of the 18 bridge-reserve holders on Gonka did not change after the attack (read again on 9 Dec 2026 from two nodes).
- In the first five minutes after the warning there were 4 purchases for 103 USD — the exact second of the line is not material.

## 5. Reviews

- **Internal review of an earlier, unpublished build of v0.4 against its own rules** (13 – 16 Dec 2026; the review
  itself is not published). A separate reviewer, an AI agent, compared that build with the rules it states, with common
  practice and with the data, and reran the calculation in alternative scenarios. Two of its points change amounts
  through facts that the data did not yet have (the returned GNK, the network upgrade); one removed an exception (the
  money of a contract's row); the others are gaps and contradictions of wording, a threshold and procedure. Two
  recommendations were withdrawn after a second look (section 2.1). What was done about each point is listed in
  `CHANGELOG.md`.
- **Third community review, of v0.3** (`reviews/community_review_2026-12c/`): one remark (3.1) — the 17 contracts that
  v0.3 left unpaid, with 20 addresses proposed for 15 of them. Confirmed in the main point: v0.4 leaves no contract
  unpaid. The reviewer's figures for the bridges, the fee vault and the two task contracts were confirmed on chain.
  Where he proposed an address other than the contract's own, it was taken over only for the holders of the bridges'
  wrapped tokens; see section 2.1. The folder holds our answer (in Russian) with the per-contract table, the comparison
  with the addresses he proposed, the rule as adopted on 13 Dec 2026 (with a note that brings it to the rules of this
  version) and the collected evidence.
- **Checks of v0.4** (`reviews/independent_recheck_v0.4/`). First our own: every contract was examined from the chain
  with our own code (the code at the snapshot and now, the published source, the addresses the contract names, the full
  history of its WGNK transfers, call traces of the transactions that moved WGNK out), except the 6 contracts that the single payout threshold made payable on 16 Dec 2026 (0.10 to 0.45 WGNK v2 each, 1.80 together): they were classified from the names of their published code, their function lists and the owners read on chain, without reading their source line by line, and were not re-checked independently. Then two independent reviewers,
  separate AI agents. The first classified the 26 contracts the register had then from the raw data, our two notes on the code and the wording of the rule, without seeing our decisions: the
  same result for all 17 contracts that v0.3 left unpaid, with the same sums to the last unit. It disagreed about two
  rows that v0.3 already paid. The market escrow it would have paid at the contract's own address, because it had no
  published source for it; this was settled by the source published on Sourcify and by the contract's own offers,
  which name the maker. For the money row of `0x0faeb60e…` it refused the route through `owner()`; the row was
  changed (D-21; in the published v0.4 the money goes to the contract that received the WGNK, section 2.1). The second reviewer received only the final table
  and confirmed from open nodes every number in it that can be read from the network: the WGNK balance of every address at the snapshot, the roles the
  contracts name, the counts of transfers, the arithmetic. It did not read the source code. It pointed at the pool's
  debt token, which our table did not mention (D-20), at the same `owner()` chain (D-21) and at the two contracts
  described as wallets of one key. The remarks of both also led to the wording of the rule. Both worked before the rule
  took its final form: at that time the two bridges were not paid, and the first reviewer noted that the holders of
  their wrapped tokens are known and add up to the supply. The shares of those holders were therefore not part of these
  two checks. `python verify/run.py` reproduces the register from `data/raw` (0 differences);
  `python tools/check_payee_addresses.py` now also checks every share of `registers/contract_beneficiaries.csv` against
  the raw data — the net positions of the pool, the offers of the market, the accounts of the fee vault, the key-address
  holders of the wrapped tokens — and that the parts not issued equal what the shares leave over.

- **Re-check of the register of an earlier build of v0.4, not published** (`reviews/independent_recheck_v0.4/round2_register/`). A third reviewer, a separate AI agent with its own code (the code of the model was not imported), rebuilt the register of v0.4 from the published v0.3 and the three decision tables in exact fractions: 20,370 of 20,370 cells match (1,358 addresses × 3 options × 5 currencies: the 1,357 addresses the register had at that time and one that had left it), the paid flags in 4,071 of 4,071 cells, the same 79 changed amounts at 25 addresses, and the 1,319 addresses that the rule does not touch keep every amount. For every contract the paid and the not issued parts add up to the balance of the snapshot (one base unit of the pool is lost to rounding down). All 12 shares were checked against the raw answers of the networks (24 checks of 24), and the state behind them was read again through public nodes of four networks (72 readings on Ethereum at the snapshot block, then Arbitrum, HyperEVM and Solana): no difference. The reviewer found no error in the amounts and questioned three decisions: the step from the bridge's record to the owner of the pool position on Arbitrum, which the text of the rule did not name; the two task contracts, where under the present settings the returned token stays; and the money of the token bridge's row, left unpaid with a reason of one phrase. No amount was changed. The rule now names the second step, the note of the bridge names the addresses the money left and their gains, and all three points are listed among the weak points (section 3.8). Smaller remarks were taken into the notes of `registers/contract_payee_notes.csv` (the fee vault, the pool) and into the code (a coefficient shown for one address). After this re-check one more contract entered the register (C-27). A fourth reviewer checked that change alone (`reviews/independent_recheck_v0.4/round3_service_contract/`): the register differs from the re-checked one by one row and nothing else; the balance and its history were read again from the chain (66 settlements, each called by a solver admitted by the protocol); the published code confirms that only such a solver can move a token sent to the contract. Its remarks went into the wording of the note and of the weak points. These re-checks describe the draft of v0.4 as it stood before the corrections C-28, C-29, C-31 and C-32 and before the money of two contracts' rows was moved to the contracts (C-30).

- **Re-check of the final build of v0.4** (`reviews/independent_recheck_v0.4/round4_final_build/`). A separate reviewer — an AI agent with its own code, without the code of the model — rebuilt the register of this version from the raw files of the package (16 Dec 2026), in exact fractions and with Uniswap's integer TickMath for the liquidity positions: 20,340 of 20,355 cells match (3 options × 5 currencies for each of 1,357 addresses), the paid flags in 4,071 of 4,071 cells, the number of recipients and the protocol top-up in every option, and the same 213 amounts changed against v0.3 at 71 addresses; each of the corrections C-28 … C-32 was checked against the raw data. It found no error in the amounts. The other 15 cells belong to 5 liquidity providers and differ in the last digits — at most 0.00000085 WGNK, and one base unit of USDT: the model computes the content of positions in floating-point arithmetic, the reviewer in exact integer arithmetic; the same values were already in v0.3, and no paid flag, recipient count or top-up changes. The reviewer questioned five decisions, none of which changes an amount by more than cents: the positions in floating point and the coefficient shown for the recipients of a pool's share (both are now described: `METHODOLOGY.md` section 3, `DATA_DICTIONARY.md`), the refund of the liquidity provider of the pool of the sale at the end of window B (named in section 3.7), the record of the upgrade v0.2.17, still provisional on the day of the check (it was replaced by the record read from the network after the upgrade, and no amount changed), and the two hand-made tables of decisions on contracts, which it applied as given and did not re-derive from the chain: the decisions of 13 Dec 2026 were checked by the earlier rounds, the 6 contracts that the single payout threshold made payable on 16 Dec 2026 were not re-checked independently. Its report also names the ETH price of the estimate as a parameter, not an error (section 3.6).

- **Second community review, of v0.2** (`reviews/community_review_2026-12b/`): four remarks, and later a fifth; three
  confirmed and corrected, one confirmed in fact and left to the rule, the fifth (contracts among the payees) confirmed
  and answered by one rule, which v0.4 replaces; see section 2.2. The folder holds our answers, the addendum on contracts and the
  specification of the corrections.
- **Independent re-check of v0.3** (`reviews/independent_recheck_v0.3/`): before the corrections a separate reviewer
  checked the four remarks on chain without our conclusions, confirmed them with the same figures and found the
  pre-hack price computed without the v4 WGNK/ETH pool. After the corrections another reviewer recomputed the register
  of v0.3, as it stood before the contract rule, from the raw data with its own engine: all 1,350 addresses × 3 options × 5 currencies match (20,250 of 20,250 cells), as do all 3,152 rows of the journal and all 3,674 non-zero amounts in base units; the 48 changed amounts are the same, and the cause of each was confirmed by recomputing with one correction at a time. The budget was
  recomputed as well (156 figures, no difference), and both new self-audit tables were reproduced row by row. Its six
  remarks change no payout; what was done about each is in the `README.md` of that folder. A third reviewer then checked
  the contract rule against the chain through other nodes: which payees are contracts (995 addresses read at two
  blocks), every decision, the two look-through cases there were then (the pool and the market escrow) and the arithmetic (90
  checks, all passed). It disputed four decisions and called the evidence for a fifth weak; all five were changed in
  v0.3: two contracts were paid to their owners; two small exchange contracts and one contract with a weak proof of
  control were not paid. Its report describes the state before these changes. v0.4 replaces the rule itself
  (section 2.1).
- **Community review of v0.1** (`reviews/community_review_2026-12/`): six rows of the register and the list of bridge
  requests; all confirmed, see section 2.3.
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
the state of the Gonka bridge module for each record; what happens after the end of window B, beyond counting it
(section 3.7); who stands behind a contract
and whether a token returned to it will ever be used; who holds the wrapped WGNK on Solana.

Two questions are open, and data does not answer them: how WGNK v2 will be issued — the proposal states the rule (only to
the addresses and in the amounts of the register, no exchange of the old token), and the public record of the development
points to a new contract at a new address, but neither the address nor the technical way of issuing is announced
(section 3.8, weak point 3); this is for the team that relaunches the bridge — and what becomes of the part
that is not issued (1,323.13 WGNK v2) if nobody comes forward — there is no deadline. The third, the ETH price, is
in section 3.6.
