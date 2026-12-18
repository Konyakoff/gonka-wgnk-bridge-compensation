# Independent re-check of the register of v0.4 — the final build

> **Note to the publication.** The reviewer is a separate AI agent (Claude) with its own code, working in an isolated
> session; it did not use the code of the model. It wrote its report in Russian; this is a faithful English translation,
> not edited for content. In the report and the scripts, "rc2" is this build and "rc1" an earlier build of v0.4 that
> was not published (rounds 1–3 of this folder). R1–R5 are the five changes of the second layer of v0.4:
> R1 = C-28, R2 = C-29, R3 = C-30, R4 = C-31, R5 = C-32 (`CHANGELOG.md`). Paths of the author's
> machine are replaced by placeholders (see "Files").

16 Dec 2026. Nothing was published; the package was not changed.

**Result.** No error in the amounts. The number of recipients (982 / 1,021 / 1,029) and the protocol top-up
(152,884.41 / 156,012.72 / 169,424.85 USD) match. All paid flags and all 646 total cells match. The 213 changes against
the published v0.3 at 71 addresses are the same as in the package's file.

67 cells of 141,917 differ, for two reasons, and neither is an error:

- **63 cells — rounding.** The package computes the content of liquidity positions in floating-point numbers, I in
  exact integers. The largest difference is 0.00000085 WGNK (about 0.0000001 USD). The same values stand in v0.3 and
  rc1.
- **4 cells — labels.** These are the category and the coefficient of option 2 of two recipients of a pool's share.
  The amounts of these addresses match, and the package's labels follow its own description of the columns.

## 0. What was checked

- **The package:** the working copy of this build in the author's repository, commit
  `30ecddda88073b5136234116fcd32be9732f3b49` there. The working tree was clean at the start and at the end of the check.
- **Code and data:** my own code (`lib4.py`, `engine4.py`, `s2`–`s7`, `x5`–`x10`). The package's code (`code/`,
  `tools/`, `verify/`) was not imported.
- **Arithmetic:** amounts are computed in exact fractions, liquidity positions by Uniswap's integer TickMath.
- **Input data:** only the raw files of the package, run in a container without network.
- **Taken from the package as given:** the two hand-made tables of decisions on contracts
  (`contract_payee_notes.csv`, `contract_beneficiaries.csv`).

## 1. What was compared

| Section | Cells | Match |
|---|---:|---:|
| `register_detailed.csv`: amounts and base units, flags, value | 65,136 | 65,109 |
| `register_detailed.csv`: reference columns | 20,355 | 20,351 |
| `register.csv`, short view (6 decimals) | 21,611 | 21,596 |
| `option_1/2/3_payouts.csv`, sums of the lists | 33,376 | 33,355 |
| `below_payout_threshold.csv` | 793 | 793 |
| Totals: parameters, budget, requests in flight, return of GNK, not issued, summary | 646 | 646 |
| **Total** | **141,917** | **141,850** |

Separately, the view "3 options × 5 currencies per address" was computed for `summary.json`:

- Cells: 20,340 of 20,355 match (1,357 addresses).
- Paid flags: 4,071 of 4,071 match.
- Changes against v0.3 (the payout if the row is paid, else 0): I have 228 cells at 76 addresses. 15 of them are the
  same rounding at five liquidity providers: v0.3 carries the same values as the package now. The other 213 at 71
  addresses equal `changes_vs_v0.3.csv` in composition and values.

## 2. Checks of R1–R5

**R1 — the return of 99,599 GNK.** Checked against the raw transactions.

- The file has 20 `MsgFundCommunityPool` contributions, 18 of them not from the attacker — exactly 99,599 GNK.
- In total 13,000,000.003716951 GNK were returned; 13,000,000 were taken from the escrow.
- GNK balance: +53,681.30 / +51,256.83 / +49,820.51 GNK. No GNK is missing; the top-up is only the shortage of ETH.

**R2 — the bridge records at the upgrade v0.2.17.**

- The bridge log has 8 `BRIDGE_PENDING` records before the mint block 26,443,613: 6,048.587858011 GNK, 4 owners on
  Gonka. They match the package's file and the section `rechecked_pre_incident` of the list of PR 2405 by epoch, block,
  recipient, owner and amount.
- A further 81 records (72 after the mint and 9 invalid) all stand in the voided sections of the PR.
- In blocks 26,443,607–26,443,612 there are no pending records.
- Escrow: 98,276.762424376 → 92,228.174566365 GNK.
- Term G of the four owners on Ethereum: 4,001; 6.028; 1,000; 1,041.559858011.

**R3 — point 6 of the rule on contracts removed.**

- There is no reason `money_payer`.
- `0x0faeb60e…` receives itself: 41.15 / 254.91 USD in options 2 / 3. Before, this money went to the multisig
  `0xffc41198…`.
- `0xead01808…` receives 2.715528 USD in all options. Before, it went to the address `0xa45a2e92…`.

**R4 — the end of window B at block 26,476,573.**

- Exactly 2 WGNK transfers and 1 swap were added; all earlier data rows are unchanged. Both sources of the author's
  study of the boundary give the same 2 transfers; the first transfer after the boundary is in block 26,476,589.
- The pool of the sale `0xdbc0edbc…`: the price after the swap equals `slot0` at the boundary, and the change of the
  pool's balances equals the Swap event. One position is in the price range (`0xd9a22cd1…`). It received +263.829 WGNK
  and gave −3.315875 USDT. The difference of 0.440 WGNK is the protocol's share, 1/6 of the 1% fee.
- The effect in options 1 / 2 / 3:
  - the seller: 0 / −0.82 / −3.29 USD;
  - this provider: 0 / +0.72 / +3.32 USDT;
  - two more providers: −0.0002 and −0.0004 USDT in option 2, because the coefficient of the pools became 0.217568
    instead of 0.217602;
  - in total: 0 / −0.10 / +0.03 USD — as in the package.
- The recipient of a plain transfer of 5 WGNK is a new row without a payout.

**R5 — the threshold of 0.01 USD.**

- The rule: a row is paid if the GNK part at p0 is ≥ 0.01 USD or the money is > 0.01 USD.
- Recipients 982 / 1,021 / 1,029.
- Below the threshold: 113 rows, 0.50 GNK, the largest 0.0072 USD, no money in any of them.
- Requests in flight: 29 senders of 33 are paid, 1,509.90 GNK.
- Two branches of the code (money only when M > 0.005 USD; option 1 ≤ 2 ≤ 3 in each currency) are now described in
  METHODOLOGY. My calculation with them gives the same 1 raised cell and the same 6 cases.

**Other.**

- The only WGNK mint event without a successful request is the mint of 22,000,000 WGNK to the attacker in block
  26,443,613.
- The return of ETH — 593.435019683 ETH, agrees across three sources.

## 3. Differences (`mismatches.csv`, 67 rows)

| Class | Cells | Where | Size |
|---|---:|---|---|
| Content of liquidity positions in floating-point numbers | 63 | `0x24418629…` (10 v3 positions), `0x6c07e00c…` (2 v4 positions), `0x17202376…`, `0x20e63816…` — GNK, 3 options each; `0x94f54486…` — USDT; sums of the lists and the short view | from 2 to 847 base units of WGNK (≤ 8.5e-7 WGNK ≈ 1.2e-7 USD); USDT — 1 unit; the sum per option — −7.7e-7 USD |
| Labels of two recipients of a pool's share | 4 | `0x57fb0547…`, `0x74eb970c…`: `category`, `phi_option2` | the amounts are equal |

**Why the rounding differs.** The package computes the square root of the price as `math.sqrt(1.0001 ** tick)` in
double-precision numbers (`exploit_model.py`: `_sqrt_tick`, `position_amounts`, `raw_amounts`). I compute with integer
TickMath and exact fractions.

- For the 27 positions with WGNK at the snapshot my values differ from the recomputation from chain state
  (`reviews/lp_recheck`) by at most 9.9e-10 WGNK. The package's differ by up to 4.9e-7 WGNK per position.
- The package's values at these five addresses are byte for byte the same in v0.3 and rc1. The earlier re-checks of
  v0.3 and v0.4 did not notice them: they took the package's `model/lp_positions.csv` as given, and the check of v0.1
  compared with a tolerance of 1 WGNK.
- Money in positions: the chain rounds down in every position, so even my values are above what can be withdrawn by
  1 unit of USDT per position.
- This is not an error: the difference is less than one display unit, and the flags and the totals in dollars do not
  change.

**Who is right about the two labels.** Both addresses receive shares of the Ammalgam pool `0xd0162a98…`
(`pay_beneficiaries`, share "all").

- **The category.** `DATA_DICTIONARY.md` says to show a recipient of a pool's share as `lp`, both when it has no row of
  its own (`0x74eb…`) and when its own category is `transfers` (`0x57fb…`). The package does exactly that. My code does
  not implement this rule of display.
- **The coefficient.** The package shows 0.17646975 — the coefficient with which the pool's own loss in window B
  entered their money. It is the pool's own k from its trades after the warning; the category of the pool is
  `holder_traded`. My calculation gave the same k for the pool's row: 0.17646975346042382. It is not the market k for
  liquidity providers (0.217568) and not a consequence of R4: the value is the same in v0.3, rc1 and rc2.
- The package is right. The amounts of both addresses are equal in all options.

## 4. Decisions I would challenge (the amounts do not depend on them or change by cents)

1. **Positions in floating-point numbers.** It is simpler to move to integer TickMath than to explain the noise in the
   last digits every time. Now METHODOLOGY speaks only of the "binary noise" of sums, not of how positions are
   computed.
2. **The label `lp` with the coefficient 0.1765 for the recipients of the pool.** It is right by the dictionary, but a
   reader will expect the market k 0.2176. One sentence in the dictionary would help: that a recipient of a share shows
   the coefficient of the contract's row.
3. **R4: the provider of the pool of the sale receives +3.32 USDT in option 3** for a sale made after the warning but
   before the boundary. This follows from the formula and is almost wholly balanced by the seller's loss. It is a
   decision by the rule, but the text should name it directly.
4. **R2 rests on a provisional file** (`status: provisional`). It matches the bridge log and the list of PR 2405, but
   the eight records are still `BRIDGE_PENDING` on the network. Before publication the check that proposal 124 was
   executed and a new build are needed.
5. **The decisions on contracts are hand-made tables** (`contract_payee_notes.csv`, `contract_beneficiaries.csv`).
   This re-check applied them and checked R3 (no `money_payer`) and the addition of the shares; it did not re-derive
   them from the chain (section 5).

*Translator's note:* the list above follows `summary.json` → `challenged_decisions`. The fifth point of the report
itself is the ETH price: **the ETH price of the top-up is 1,729.1468 USD** (the first data collection). This is a
parameter of the estimate, not an error. But at today's price of about 1,371 USD the top-up in dollars would be
different.

## 5. What could not be re-checked independently

| What | Why |
|---|---|
| The decisions on 35 contracts and the shares of their recipients | Hand-made tables of the package; they have to be read from the chain. No network: applied as given; only the absence of `money_payer` and the addition of the shares were checked. |
| The execution of proposal 124 on the network | The vote and the height 7,585,000 are still ahead. Compared only with the bridge log and PR 2405. |
| The state at block 26,476,573 (balances and prices of the pools, fees of positions) | Taken from the raw files of the package. Their internal consistency with the Swap event and the earlier data was checked; not read again from the network. |
| The raw transactions | Not re-read from the network. The journal is built from the receipts recorded in the package. |
| The texts, `.xlsx`, the slides | Not checked. |

## Files

`summary.json`, `mismatches.csv`, the outputs `out_*.txt` and the scripts `*.py` in this folder (run: `./run.sh
<script>`; `x7_numbers.json` is an intermediate result that `x10_write_outputs.py` reads). The large intermediate
tables the scripts write (`cells_register.csv`, `cells_totals.csv`, `my_*.csv`, `*.pkl`) are not included: the scripts
produce them again. In the scripts `<package-dir>` (mounted as `/repo`) is the root of this version of the repository,
`<v0.3-dir>` a checkout of tag `v0.3-draft`, `<earlier-build-dir>` the earlier build rc1, `<decisions-dir>` the
author's working folder with the sources of R1, R2 and R4 (the transactions of the return of GNK, the list of PR 2405,
the study of the boundary — the same facts are in `data/raw/` and `data/sources/` of this repository), `<recheck-dir>`
(mounted as `/out`) this folder, `<python-image>` a Python image with pandas.

## What was done about the remarks (added by the author; no amount changed)

1. *Positions in floating-point numbers.* The calculation is not changed: moving to integer arithmetic would change
   the last digits of 5 rows, below one display unit, against the values already published in v0.3.
   `METHODOLOGY.md` section 3 now says that the content of positions is computed in double-precision floating point,
   which leaves differences of up to about 1e-6 WGNK against exact integer arithmetic.
2. *The coefficient shown for a recipient of a pool's share.* `DATA_DICTIONARY.md` now says that such a payee shows
   the coefficient of the contract's own row.
3. *R4 and the liquidity provider of the pool of the sale.* `CRITIQUE.md` section 3.7 ("The price of the boundary") and the row of C-31 in
   `CHANGELOG.md` name it: the refund of the one provider whose position the sale crossed changes by
   +0.72 / +3.32 USDT in options 2 / 3.
4. *R2 on a provisional file.* The upgrade v0.2.17 was executed after this re-check; the record of the upgrade was then
   read from the network and replaced the provisional file, and this version is published only because no amount of the
   register changed with it.
5. *The hand-made tables of decisions on contracts.* The decisions made on 13 Dec 2026 were checked by rounds 1–3
   (on an earlier build). The 6 contracts that the single payout threshold made payable on 16 Dec 2026
   (1.80 WGNK v2 together, 0.10 to 0.45 WGNK v2 each) were classified from the names of their published code,
   their function lists and the owners read on chain; they were not re-checked independently (`CRITIQUE.md` section 5).
   *The ETH price* stays a parameter of the estimate; what a lower price does to the top-up is in `CRITIQUE.md`
   section 3.6.

`package_commit` in `summary.json` names the commit of the author's working repository that the reviewer checked; it
is not part of the public history. After it the calculation code (`code/`), the registers and the amounts did not change,
and the raw data only by the record of the upgrade (point 4). What changed: the facts file of the texts and its builder
(`data/sources/facts_v0.4.json`, `tools/build_facts.py` — the counts of the form for a change of the delivery address),
the form itself (`docs/`, `redirects/`, `redirect_form/`, `.github/`), the texts, the presentations,
this folder, and the record of the upgrade v0.2.17 (point 4).
