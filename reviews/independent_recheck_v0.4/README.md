# Independent re-checks of v0.4 (December 2026)

Four rounds by separate reviewers — AI agents (Claude) working in isolated sessions with their own code. Round 4 is the
re-check of the register of this version, the one that is published. Rounds 1–3 checked an earlier build of v0.4 that
was never published: it did not yet have the corrections C-28, C-29, C-31 and C-32, and the money of two
contracts' rows had not yet been moved to the contracts (C-30); their figures are those of that build. Only paths
of the author's machine and names were replaced by placeholders.

## Round 4 — the register of this version (`round4_final_build/`)

A separate reviewer — an AI agent with its own code, without the code of the model — rebuilt the register of this
build from the raw files of the package (16 Dec 2026). [`round4_final_build/README.md`](round4_final_build/README.md)
is its report in an English translation; `summary.json`, `mismatches.csv`, the scripts and their outputs are next to it.

- 20,340 of 20,355 cells match (3 options × 5 currencies for each of 1,357 addresses), the paid
  flags in 4,071 of 4,071 cells, and the same 213 amounts changed against v0.3 at
  71 addresses. The number of recipients (982 / 1,021 / 1,029) and the protocol top-up match.
  No error in the amounts.
- The 15 other cells belong to 5 liquidity providers and differ in the last digits
  (12 cells of WGNK by at most 0.00000085 WGNK, 3 cells of USDT by one base unit): the model
  computes the content of liquidity positions in floating-point arithmetic, the reviewer in exact integer arithmetic.
  The same values were already in v0.3; no paid flag, recipient count or top-up changes.
- Of all 141,917 cells compared (amounts, base units, flags, the short register, the payout lists, the totals),
  141,850 match; of the 67 others, 63 are the same rounding and 4 are labels of two
  recipients of a pool's share (category and coefficient), shown as `DATA_DICTIONARY.md` describes.
- The changes C-28 … C-32 were each checked against the raw data; the effect of the end of window B on the seller
  and on the liquidity provider of the pool of that sale was recomputed and equals the package's.

What was done about its remarks is at the end of its report. The reviewer applied the two hand-made tables of
decisions on contracts as given. The decisions made on 13 Dec 2026 were checked in rounds 1–3; the 6 contracts that
the single payout threshold made payable on 16 Dec 2026 (0.10 to 0.45 WGNK v2 each, 1.80 together) were classified
from the names of their published code, their function lists and the owners read on chain, and were not re-checked
independently.

## Rounds 1–3 — an earlier build of v0.4, not published

Their reports are given as written (in Russian — the working language).

### Round 1 — the facts about the contracts (`round1_contract_facts/`)

Made on 13 Dec 2026, before the rule of v0.4 took its final form: the reports speak of a "ladder" of four steps, the
trial wording of the rule. At that time the two bridges were not paid, so the shares of the holders of their wrapped
tokens were not part of this round. The facts checked here are used by v0.4; the decisions are in
`registers/contract_payee_notes.csv`.

- `blind/REPORT.ru.md` — a reviewer that saw the raw data, our two notes on the code and the wording of the rule,
  and none of our decisions, classified the 26 contracts. It divided the 17 contracts that v0.3 left unpaid the same way as we did: 14 where
  nothing shows that a token sent there is lost, and the fee vault and the two bridges, where the code shows that it
  reaches nobody; the sums matched to the last unit. It disagreed about the market escrow (it had no published source
  for it; settled by the source on Sourcify and the contract's own offers) and refused the route through `owner()` for
  the money row of one contract (finding D-21).
- `auditor/REPORT.ru.md` — a second reviewer received only the final table and confirmed from open nodes every number in it that can be read from the network: balances at the snapshot, the roles the contracts name, counts of transfers, the arithmetic. It pointed at the
  pool's debt token (finding D-20) and at the same `owner()` chain. `a*.py` — its scripts; the log of WGNK transfers it
  downloaded is not included (it repeats `data/raw`).

### Round 2 — the register of the earlier build (`round2_register/`)

A third reviewer rebuilt the register of the earlier build from the published v0.3 and the three decision tables in exact fractions,
with its own code (the code of the model was not imported). `REPORT.ru.md` — the report; `check_*.py` and `out_*.txt` —
scripts and outputs; `/v4/…` in the scripts is the work root as the reviewer's container saw it.

- The register: 20,370 of 20,370 cells match (1,358 addresses × 3 options × 5 currencies — the 1,357 addresses of that build
  and one that left the register; largest difference 5.2e-13);
  the paid flags match in 4,071 of 4,071 cells; the same 79 changed amounts at 25 addresses, each with its reason; the
  1,319 addresses that the rule does not touch keep every amount; the payout lists have 945 / 984 / 992 rows.
- Units: for every contract the paid and the not issued parts add up to the balance at the snapshot (one base unit of
  the pool is lost to rounding down of two shares).
- Shares: all 12 shares checked against the raw answers of the networks (24 of 24 checks).
- The chain, through public nodes: 72 readings on Ethereum at the snapshot block and the state of Arbitrum, HyperEVM
  and Solana — no difference. Not re-read: the Solana state at the snapshot time (public nodes give only the present
  state; the three accounts have no transaction after the snapshot) and the transfer histories quoted in the notes of
  the contracts without published code.

#### What was done about its remarks (no amount changed)

1. *On Arbitrum the amount of the bridge goes one step further than the bridge's own record* — through a pool contract
   to the owner of its only liquidity position (238.129269496 WGNK v2), while on HyperEVM four contracts that held the
   wrapped token were not opened. The decision is kept. The rule now names the second step (`METHODOLOGY.md` section
   5b); the four contracts on HyperEVM hold 0.087536143 WGNK together, less than the payout threshold, so their books
   were not read; the point is listed among the weak points (`CRITIQUE.md` section 3.8) with the stricter reading that
   would not issue the Arbitrum part.
2. *The two task contracts (425.32 and 14.15 WGNK v2) are paid by the letter of the rule, but under the present
   settings the token stays there* — named in `CRITIQUE.md` section 3.8.
3. *The money of the token bridge's row (40 USDT and a fraction of ETH) is neither paid nor listed as not issued, and
   the reason was one phrase* — the note of the bridge in `registers/contract_payee_notes.csv` now names the
   addresses the money left: the USDT left two addresses with larger gains in their own rows (74.61 and 38.42 USD);
   the ETH left the wallet of a trading robot whose gain (27.03 USD) is in the row of its trading contract. The
   decision is kept and named among the weak points (`CRITIQUE.md` section 3.8). `registers/contract_amounts_not_issued.csv` lists WGNK only; the money is in
   `model/summary_three_options.json` → `contract_rule` → `unassigned`.
4. *Shares credited to three holders on HyperEVM stay below the payout threshold (0.024179268 WGNK v2) and are in
   neither the payout lists nor the file of amounts not issued* — they are in the rows of those addresses and in
   `registers/below_payout_threshold.csv`, like any address below the threshold; the texts now say so.
5. *The pool is split by units of two different tokens* (about 0.0016 WGNK between the two holders) — stated in
   `CRITIQUE.md` section 3.8; the note of the pool now says that the implementation behind its beacon was replaced
   after the snapshot.
6. *The reason of one base unit on Arbitrum* was "the address has a gain" — corrected to "below the payout threshold".
7. *Columns outside the amounts*: the coefficient `phi_option2` of one holder of a bridge's wrapped token had been
   copied from the bridge's row although the holder carries no money of that row — corrected in the code, no amount
   changed. The kind of one address not touched by the rule changed because the kinds were re-read on 13 Dec 2026.
8. *The wording of the note of the fee vault* said that an unallocated token is booked to the next accounts — by the
   code it stays unallocated; corrected.

Because of points 3, 5, 6, 7 and 8 the hashes in the report describe the state the reviewer checked: after it the notes
of four contracts, the reason of one row and one coefficient changed, and no amount.

### Round 3 — the service contract added after round 2 (`round3_service_contract/`)

After round 2 one more contract entered the register: the settlement contract of an exchange protocol, which held
706.899066161 WGNK at the snapshot and which the calculation had treated as infrastructure (correction C-27, finding
D-22). A fourth reviewer checked this change alone, with its own code and through public nodes. `REPORT.ru.md` — the
report; `check*.py`, `out*` — scripts and outputs; the source of the contract it downloaded is not included.

- The register after the change differs from the one of round 2 by exactly one row (706.899066161 WGNK v2 in each
  option) and by nothing else: 1,357 → 1,358 rows of the detailed register, 945 / 984 / 992 → 946 / 985 / 993 rows of
  the payout lists, 79 → 82 changed amounts; only rows with equal values changed places.
- The balance and its history: 66 settlements with WGNK before the snapshot, one trade each (30 order owners, 14
  solvers, every caller on the protocol's list of admitted solvers at the time), 47 left a remainder, the balance never
  decreased before the snapshot; the transfer log of the package equals the chain (66 + 66 events).
- The code (Sourcify, exact match; not a proxy): the contract has no owner and no withdrawal function; a token leaves
  its balance only inside `settle()`, open to admitted solvers.
- The two service balances left out of the register were re-read: 259.5 WGNK at the token contract's own address (five
  mints) and 1,125.421785625 WGNK of protocol fees in the Uniswap pools.

#### What was done about its remarks (no amount changed)

1. *The contract is a common pot*: any one admitted solver can take the whole balance, and that the balance belongs
   to the protocol follows from its off-chain rules, not from the code — said in `CRITIQUE.md` section 3.8, weak
   point 12, and in the note of the contract.
2. *"The pools' books name no address" for the Uniswap protocol fees is true only literally*: the code names who may
   collect them — the texts now say exactly this: a pool stores no recipient, only the controller of the protocol may
   collect, and it held no WGNK at the snapshot.
3. *"22 senders" read as 22 traders* — the evidence now gives 30 order owners and 14 solvers.
4. *"Never drawn" holds only before the snapshot* (after it a solver paid 412.946181162 WGNK out of the balance in
   three settlements) — the wording now says "before the snapshot".
5. *The gap between the pools' balances and the positions exceeds the protocol fees by 0.41 WGNK* — said in
   `CRITIQUE.md` section 3.7.
6. The reviewer saw the commit of the data before the texts were rebuilt; the texts, the presentations and
   `SHA256SUMS` of the published version are those of the final commit.

It could not check the Gonka side of the 259.5 WGNK (that the native GNK was released): the statement rests on the
public issue 2192 of `gonka-ai/gonka`.
