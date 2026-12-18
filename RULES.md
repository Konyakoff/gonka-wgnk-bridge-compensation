**English** | [Русский](RULES.ru.md)

> [!IMPORTANT]
> **Draft for community discussion — not an official position of Gonka or its Core Team.** Published by Sergey Konyakov
> ([@Konyakoff](https://github.com/Konyakoff)), a community member. The research was done with Claude Code (Fable 5.2 and Opus 5.5); the
> author has not yet independently verified every address and amount. Community members and the Core Team are asked to
> re-check the logic of the calculation and the listed addresses and amounts. A shared position on compensation is to be
> reached through discussion.

# The compensation rules — the complete list

This is every rule of the compensation proposal after the WGNK bridge hack, version 0.4 of 17 Dec 2026, in one
place: 23 rules in five sections. The proposal in words is in [`PROPOSAL.md`](PROPOSAL.md), the calculation in
[`METHODOLOGY.md`](METHODOLOGY.md), the weak points in [`CRITIQUE.md`](CRITIQUE.md). This list adds no rule of its own:
each one is written out in full in the section it links to.

**How this list is used.** Every change of the package — the calculation, the texts, the tables, the slides — is
checked against this list. A change that contradicts a rule is not made quietly: either the change is corrected, or the
rule itself is changed openly, in a new version with an entry in [`CHANGELOG.md`](CHANGELOG.md). Each rule below is
given as one sentence, then how it is applied, why, the details, and where it is written out in full. The
numbers are taken from the data of this version.

## 1. What was yours is yours

> What was recorded for an address before the hack comes back — in the same form, and once.

The number that holds it: **26,443,612** — the snapshot block: WGNK is taken at its end; it is the last block before the unbacked mint.

### 1.1. The snapshot before the hack

**Everything the bridge and the contracts that keep their own books recorded for an address before the attacker's first action on that asset is returned.**

- *How it is applied:* WGNK is taken at the end of block 26,443,612, wrapped USDT and USDC at the end of block 26,443,609.
- *Why:* It is a record of the chain, not an estimate.
- *Details:* Counted: WGNK in a wallet, in a liquidity position, and burned towards Gonka and not delivered. Other tokens in the bridge's books (SEND, dust WETH, imitations of USDT and USDC) are outside this proposal: their backing is still on the old contract.
- *Where in full:* [PROPOSAL §2](PROPOSAL.md#2-four-rules-the-same-for-everyone) · [METHODOLOGY §1](METHODOLOGY.md#1-principles) · [METHODOLOGY §2](METHODOLOGY.md#2-moments-and-windows) · [METHODOLOGY §8](METHODOLOGY.md#8-bridge-reserve)

### 1.2. In the same form

**WGNK in a wallet or a position comes back as WGNK v2 one for one to the same Ethereum address; GNK of a request for which no WGNK was minted goes back to the sender as native GNK, whatever the date of the request.**

- *How it is applied:* The form is the one the asset had at the snapshot; nobody is asked to choose.
- *Why:* Everyone gets their own, not a substitute.
- *Details:* Bridge requests in flight: 1,509.90 GNK to 29 senders.
- *Where in full:* [METHODOLOGY §5a](METHODOLOGY.md#5a-payout-form) · [METHODOLOGY §8a](METHODOLOGY.md#8a-bridge-requests-in-flight-gnk--wgnk-never-minted)

### 1.3. The bridge reserve is restored

**The backing of wrapped USDT and USDC on Gonka is restored in the new bridge in every option; nothing is sent to the addresses.**

- *How it is applied:* The reserve has its own snapshot moment — the end of block 26,443,609, the last before the reserve was withdrawn.
- *Why:* Holders of wrapped tokens get their backing back.
- *Details:* 884,150.87 USDT and 647.74 USDC, 18 holders ($884,799).
- *Where in full:* [METHODOLOGY §8](METHODOLOGY.md#8-bridge-reserve) · [PROPOSAL §4](PROPOSAL.md#4-three-options-for-trades-after-the-warning)

### 1.4. Once

**What the bridge has already delivered itself is deducted: the burns left pending before the hack were completed by the bridge at the upgrade v0.2.17 and are not paid twice.**

- *How it is applied:* In the formula this is the term G — GNK already delivered by the bridge.
- *Why:* One right, one payout.
- *Details:* 8 records, 6,048.59 GNK, 4 owners; governance proposal 124, Gonka height 7,585,000.
- *Where in full:* [METHODOLOGY §5](METHODOLOGY.md#5-formula) · [METHODOLOGY §5a](METHODOLOGY.md#5a-payout-form) · [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

## 2. Money after the hack

> A loss on trades after the hack comes back in its own currency: in full before the official warning, after it as the vote decides.

The number that holds it: **26,476,573** — the last block of window B: the first publication of the compensation rules.

### 2.1. Two windows

**An address's WGNK trades after the hack are counted in two windows — before the official warning and after it; inside a window purchases and sales are netted into one result.**

- *How it is applied:* The line is a block, the time explains it: window A is blocks 26,443,607–26,445,519, window B is blocks 26,445,520–26,476,573; the warning is the post “Do not trade WGNK”, 19 Nov 2026 00:24:07 UTC.
- *Why:* While the project was silent, people traded unwarned; after the warning they knew or could have known the risk.
- *Details:* A change in the content of a liquidity position is a trade of its owner in the window where it happened.
- *Where in full:* [METHODOLOGY §1](METHODOLOGY.md#1-principles) · [METHODOLOGY §2](METHODOLOGY.md#2-moments-and-windows) · [PROPOSAL §3](PROPOSAL.md#3-one-dividing-line)

### 2.2. Before the warning — in full

**A loss of the window before the warning is refunded in full, in the currency of the loss: USDT for USDT, USDC for USDC, ETH for ETH.**

- *How it is applied:* Money spent minus money received for WGNK in window A.
- *Why:* It is a commitment the project takes on.
- *Details:* `M_A` in the formula.
- *Where in full:* [PROPOSAL §2](PROPOSAL.md#2-four-rules-the-same-for-everyone) · [METHODOLOGY §5](METHODOLOGY.md#5-formula)

### 2.3. After the warning — as the vote decides

**A loss of the window after the warning is refunded in the share of one of three options, chosen by the network's governance vote: none, by the ladder ½ · ¼ · ⅛, or in full.**

- *How it is applied:* The option is the same for everyone.
- *Why:* After the warning, compensation is the community's goodwill, and the community decides how much.
- *Details:* `M = M_A + phi · M_B`, `phi` = 0 / k / 1; the steps of the ladder end at blocks 26,445,876, 26,449,000 and 26,452,697.
- *Where in full:* [PROPOSAL §4](PROPOSAL.md#4-three-options-for-trades-after-the-warning) · [METHODOLOGY §5](METHODOLOGY.md#5-formula) · [METHODOLOGY §6](METHODOLOGY.md#6-option-2--the-ladder-kt)

### 2.4. The end of window B — the first publication of the rules

**Window B ends at block 26,476,573 — the last block not later than the first publication of the compensation rules; trades after it count in no option, neither as a loss nor as a gain.**

- *How it is applied:* The line is the moment the rules became public: 23 Nov 2026 08:15:11 UTC.
- *Why:* Before the rules were published, no trade could have been made in reliance on their text.
- *Details:* Block 26,475,449 of the first data collection is a date of collection, not a rule.
- *Where in full:* [PROPOSAL §3](PROPOSAL.md#3-one-dividing-line) · [METHODOLOGY §2](METHODOLOGY.md#2-moments-and-windows)

## 3. Nobody gains

> A payout closes a loss — and lets nobody profit.

The number that holds it: **13,000,000** GNK returned to the community pool — all the GNK the attacker took out of the bridge escrow.

### 3.1. A gain is always deducted

**A gain of a window is always deducted from the payout in full, whichever window it was made in; a loss after the warning reduces this deduction only in the share in which it is refunded under the chosen option.**

- *How it is applied:* The gain is converted to WGNK at the pre-hack price and reduces the snapshot refund, down to zero.
- *Why:* A payout must leave no profit from the hack.
- *Details:* `GNK = max(0, H + M / p0 − G)` when `M ≤ 0`; p0 = 0.142737 USD per WGNK (185 swaps in the 24 hours before the attack).
- *Where in full:* [METHODOLOGY §1](METHODOLOGY.md#1-principles) · [METHODOLOGY §5](METHODOLOGY.md#5-formula)

### 3.2. WGNK bought after the hack gives no rights

**WGNK bought after the hack gives no rights; only the money paid and received for it enters the calculation.**

- *How it is applied:* What is returned is the money spent minus the money received, not the token.
- *Why:* The supply minted after the hack had no backing.
- *Details:* `H` holds pre-hack WGNK only.
- *Where in full:* [PROPOSAL §2](PROPOSAL.md#2-four-rules-the-same-for-everyone) · [METHODOLOGY §5](METHODOLOGY.md#5-formula)

### 3.3. One address is one person

**Addresses are not merged on a guess: a gain is deducted only from the address that made it; addresses are not linked to people or organisations.**

- *How it is applied:* The unit of the calculation is the address.
- *Why:* A wrong link would reduce an innocent person's payout by someone else's gain.
- *Details:* A private pool and its creator count as one owner by the pool's own record (three pairs) — a look-through of the pool, not a merge of addresses. The price of the rule is disclosed in CRITIQUE section 3.5.
- *Where in full:* [METHODOLOGY §1](METHODOLOGY.md#1-principles) · [METHODOLOGY §3](METHODOLOGY.md#3-who-is-an-owner) · [CRITIQUE §3.5](CRITIQUE.md#35-one-address-is-one-person)

### 3.4. A trade belongs to the address whose WGNK changed

**A trade belongs to the address that received or gave WGNK in the transaction — at its own address or into its own liquidity position; money paid or received for that WGNK by another address in the same transaction counts as its money.**

- *How it is applied:* The refund goes to that address, and the gain is deducted from it.
- *Why:* Who holds the WGNK after a transaction is a record of the chain; whose money “really” passed through a service is a guess.
- *Details:* A party is an address whose WGNK changed by at least 1 WGNK; in a liquidity operation a party is also the address that settled with the pool itself, and, through a service, the sender who paid and received the position NFT. Routers, pools and the bridge are intermediaries, kept as lists by hand. An intermediary that itself held WGNK at the snapshot (one settlement contract) receives that balance, but its own result after the hack is not computed. The named exception is the row of a bridge of another network: its money is paid to nobody.
- *Where in full:* [METHODOLOGY §3](METHODOLOGY.md#3-who-is-an-owner) · [METHODOLOGY §5b](METHODOLOGY.md#5b-contracts-among-the-payees)

### 3.5. The attacker gets nothing

**The attacker's addresses of the published list get nothing.**

- *How it is applied:* The list is kept by hand, with evidence, and published (`registers/attacker_addresses.csv`).
- *Why:* Anyone can check to whom a payout is closed.
- *Details:* 4 addresses: 2 on Ethereum, 2 on Gonka. All 13,000,000 GNK are back in the community pool: 12,900,401 from the attacker, 99,599 in 18 contributions by recipients of the GNK he had sent on.
- *Where in full:* [PROPOSAL §1](PROPOSAL.md#1-what-happened) · [METHODOLOGY §5](METHODOLOGY.md#5-formula)

## 4. Whom and how we pay

> We pay the holder of record on the chain by one transfer; the address changes only by a rule.

The number that holds it: **0.01** USD — one payout threshold for every part of a row.

### 4.1. The holder of record

**The debt is owed to the address where the asset lay at the snapshot block; it is paid by one transfer to that same address — a key address, a wallet or any other contract.**

- *How it is applied:* No “end owner” is sought inside a contract.
- *Why:* The address and the balance at the snapshot are on chain; who stands behind a contract is not.
- *Details:* 28 contracts receive 1,521.93 WGNK v2 at their own address.
- *Where in full:* [METHODOLOGY §5b](METHODOLOGY.md#5b-contracts-among-the-payees) · [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

### 4.2. Look-through only by a contract's code and books

**Where the published code shows that a token sent to the contract would be lost there, the amount goes by the contract's own books; nothing is redirected by inference — not by `owner()`, not by a “treasury”, not by a chain of calls.**

- *How it is applied:* A pool by its net positions, a market to the makers of the offers, a fee vault by its accounts, a bridge of another network to the holders of its wrapped token.
- *Why:* The one exception can be checked by anyone against the code and the books.
- *Details:* 3 contracts with books (3,494.41 WGNK v2) and 2 bridges (437.09 WGNK v2).
- *Where in full:* [METHODOLOGY §5b](METHODOLOGY.md#5b-contracts-among-the-payees) · [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

### 4.3. One threshold — 0.01 USD

**A row is paid if its GNK part is worth at least 0.01 USD at the pre-hack price or if the money of the row together is worth more than 0.01 USD; a row below the threshold is not paid, and nothing is reserved for it.**

- *How it is applied:* A row that is paid goes out whole; no single currency of it is tested again.
- *Why:* Amounts worth the same are treated the same.
- *Details:* GNK part × p0 ≥ 0.01, or money (USDT + USDC + DAI + ETH at the price of the calculation) > 0.01. Below the threshold: 113 addresses, 0.50 GNK in all.
- *Where in full:* [METHODOLOGY §5](METHODOLOGY.md#5-formula) · [PROPOSAL §5](PROPOSAL.md#5-who-gets-what-option-1)

### 4.4. What cannot be delivered is not issued — the right is kept

**A part that cannot be delivered to an Ethereum address is not issued and stays listed; the payout is assigned by an ordinary governance vote, and the right to it is proved by a signature with the key of the recorded address, where the list records an address that can sign.**

- *How it is applied:* There is no reserve and nothing to administer.
- *Why:* Nothing is written off, and nothing goes to a stranger.
- *Details:* 1,323.13 WGNK v2 in 14 rows (about $189), of which 1,125.83 are balances of the Uniswap pools above their positions (`registers/contract_amounts_not_issued.csv`).
- *Where in full:* [METHODOLOGY §5b](METHODOLOGY.md#5b-contracts-among-the-payees) · [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

### 4.5. A new delivery address — by the rule: a WGNK transfer before the line and the signatures of both addresses

**A payee (“address 1”) may name another delivery address (“address 2”) if address 1 itself sent at least 1 WGNK to address 2 by a direct transfer not later than block 26,476,573, the request is signed with the keys of both addresses, and address 2 is an ordinary key address.**

- *How it is applied:* Requests are public and verified automatically by this one rule; two different requests for one address 1 — its payout is not issued and stays listed; an identical repeat changes nothing.
- *Why:* It is needed if the key was stolen: a signature with a stolen key cannot tell the owner from the thief; only a transfer made before the theft and recorded on chain can.
- *Details:* A direct `transfer` call of the WGNK contract sent by address 1 itself; EIP-191 signatures off chain; no deadlines and no waiting periods; only payouts on Ethereum are redirected. 139 payees have an eligible address 2 (195 pairs). The form: https://konyakoff.github.io/gonka-wgnk-bridge-compensation/
- *Where in full:* [METHODOLOGY §5c](METHODOLOGY.md#5c-change-of-the-delivery-address-when-the-key-of-a-payee-address-was-stolen) · [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

## 5. What we do not do

> No claims, no deadlines, no case-by-case decisions.

The number that holds it: **13,037,037** WGNK v2 of the register (option 1) — issued only to the addresses and in the amounts of the register.

### 5.1. Nothing to register, nothing to confirm

**WGNK v2, USDT, USDC and ETH go to the Ethereum address of the register row; no Gonka address, no signature, no consent of the recipient and no waiver of claims is needed.**

- *How it is applied:* The register is built from chain data and already holds the Ethereum address of every payee.
- *Why:* Getting what is yours should cost neither effort nor concessions.
- *Details:* Payees under the three options: 982 / 1,021 / 1,029.
- *Where in full:* [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout) · [METHODOLOGY §5a](METHODOLOGY.md#5a-payout-form)

### 5.2. No per-address review, no window with a term

**There is no separate review of individual addresses and no objection window with a term; anyone may report a calculation error at any time, and a report is accepted if it names a transaction of the calculation set that was misread or missed.**

- *How it is applied:* Whether a trader could have seen the warning is settled by the choice of one option for everyone; a payment by a separate transaction, a second wallet or an off-chain arrangement does not change a payout.
- *Why:* One rule for everyone, and anyone can check it.
- *Details:* A report is an issue in the repository (template “My address is missing or my amount is wrong”); a confirmed error is corrected in a new version of the register, with an entry in the changelog.
- *Where in full:* [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

### 5.3. A burn after the snapshot gives no right

**WGNK burned on the bridge after block 26,443,612 gives no right to GNK, whenever the burn is made; WGNK burned before that block is paid once — by the bridge.**

- *How it is applied:* A general rule, not a list of records.
- *Why:* Otherwise an unbacked token could be exchanged for real GNK.
- *Details:* The upgrade v0.2.17 voided 72 records of WGNK burned during the incident and 9 invalid records.
- *Where in full:* [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout) · [METHODOLOGY §5a](METHODOLOGY.md#5a-payout-form)

### 5.4. WGNK v2 only by the register

**WGNK v2 is issued only to the addresses and in the amounts of the register; the old token is not exchanged for the new one in any form.**

- *How it is applied:* The old WGNK contract has no pause: the bridge is moved to an administrative mode, and the old token stays transferable and gives no rights.
- *Why:* An exchange would honour the unbacked tokens too.
- *Details:* WGNK v2 of the register: 13,037,037 / 13,039,461 / 13,040,898 under the three options.
- *Where in full:* [METHODOLOGY §5a](METHODOLOGY.md#5a-payout-form) · [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

### 5.5. Only the network's vote decides

**Payouts from the community pool are decided only by on-chain governance; the author takes no decisions — he prepares the calculation and puts it up for discussion.**

- *How it is applied:* Every version of the proposal is published in an open repository.
- *Why:* The decision belongs to the network, not to one person.
- *Details:* The order and timing of the payouts are not part of the proposal.
- *Where in full:* [PROPOSAL §7](PROPOSAL.md#7-steps-to-payout)

## What is not a rule

**The ETH price.** The amounts are valued at the ETH price of the first data collection ($1,729.15) — a valuation parameter, not a boundary and not a rule. Who bears the fall of the price on the stablecoin claims is an open question for the community; the register assumes nothing and lists every stablecoin claim one for one. **The community-sale contract.** For information only: 276,751 USDT of the bridge reserve back the wrapped USDT of the community-sale contract, which the network's governance controls; the reserve is restored in full, and the proposal makes no decision about the order of payouts. ([PROPOSAL §4](PROPOSAL.md#4-three-options-for-trades-after-the-warning), [PROPOSAL §6](PROPOSAL.md#6-where-the-money-comes-from-option-1), [METHODOLOGY §8](METHODOLOGY.md#8-bridge-reserve), [CRITIQUE §3.6](CRITIQUE.md#36-the-eth-price--an-open-decision-not-part-of-the-register))
