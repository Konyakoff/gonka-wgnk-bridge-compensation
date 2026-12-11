# reviews/ — what the reviewers found

| Folder | Refers to | What it is |
|---|---|---|
| `community_review_2026-12b/` | v0.2 | our answers to the second community review: four remarks — three confirmed and corrected, one confirmed in fact and left to the rule “one address is one person” — and a fifth, on contracts among the payees, confirmed and answered by one rule (C-21, `ADDENDUM_CONTRACTS.ru.md`); our own findings of the same re-check (D-13 … D-18), the specification of the corrections, and the tables and scripts behind them |
| `independent_recheck_v0.3/` | v0.2 → v0.3 | three rounds by separate reviewers. `round1_before_corrections/`: the four remarks checked on chain and against the raw data of v0.2 without our conclusions — all four confirmed with the same figures, and the pre-hack price found to be computed without the Uniswap v4 WGNK/ETH pool. `round2_after_corrections/`: the register of v0.3, as it stood before the rule for contracts among the payees, recomputed from the raw data by an engine that does not use the code of the model — 20,250 of 20,250 cells, all 3,152 rows of the journal and all 3,674 non-zero amounts in base units match; each of the 48 changed amounts explained by one correction; the budget and the two new self-audit tables reproduced; six remarks, none of which changes a payout. `round3_contract_rule/`: the rule for contracts among the payees (C-21) checked against the chain through other nodes — the set of contracts, every decision, the arithmetic (90 checks passed); four decisions disputed and the evidence for a fifth called weak — all five changed |
| `community_review_2026-12/` | v0.1 | our answers to a community member's review of the published register: six rows and the list of bridge requests (all confirmed), the further findings of the same kind, and the technical notes on each correction |
| `independent_recheck_v0.2/` | v0.2 | re-check of v0.2 by a separate reviewer with its own ledger of movements built from the raw data: round 1 (defects in our first corrections), round 2 (every changed amount confirmed), round 3 (all 1,350 addresses × 3 options × 5 currencies and every amount in base units), round 4 (the form of payout and every payee address); reports and scripts |
| `non_lp_recompute/` | v0.1 | recomputation of owners without liquidity positions from raw data by a separate reviewer who had no access to the model code |
| `lp_recheck/` | v0.1 | recomputation of every liquidity position directly from Ethereum contract state at the three blocks (the position table is numerically the same in v0.2) |
| `red_team/` | draft of v0.1 | adversarial review by a reviewer who received only the draft package and no hints: 14 findings, scripts and address lists |

The reviewers of `independent_recheck_v0.3/`, `independent_recheck_v0.2/`, `non_lp_recompute/`, `lp_recheck/` and
`red_team/` were separate AI agents (Claude) working in isolated sessions; their reports were not edited for content.
The two community reviews were done by a person; the original documents are not reproduced here.

**Please read with these points in mind.**

- **Observations about specific addresses are facts read from the blockchain, nothing more.** Who controls an address was
  not established by anyone. Where a report notes, for example, that one address created a pool or withdrew liquidity
  before the warning, it describes on-chain events; the author draws no conclusion about any person, team or organisation
  and asks readers not to either. The reports themselves flag such passages as inference.
- **The three reviews of v0.1 describe v0.1 and its pre-publication draft.** Numbers quoted there differ from this
  version wherever a correction of v0.2 or v0.3 applies ([`CRITIQUE.md`](../CRITIQUE.md) section 2), and they describe the
  grouping of addresses, which is no longer used since v0.2.
- **The folders about v0.2 describe v0.2.** `community_review_2026-12/` and `independent_recheck_v0.2/` are kept exactly
  as published with v0.2; their totals are those of v0.2 (for example the pre-hack price 0.142881 and 986 / 994
  recipients in options 2 / 3).
- **The answers to the second review were written before the corrections were made** and speak of v0.3 in the future
  tense; the figures they expected are the figures of this version.
- **File paths inside the reports refer to the author's working folders**, not to this repository. In the reviews of
  v0.1: `02_onchain_raw/` → `data/raw/`, `03_model/` → `model/`, `04_registers/` → `registers/`, `06_code/` → `code/`.
  In the re-check of v0.2: `/v/02_work_v0.2/` is the root of that version of this repository, `/v/00_baseline_v0.1/` is a checkout of
  tag `v0.1-draft`, `/work/<name>/` is the output of `tools/run_model.py --work`. In the re-check of v0.3:
  `02_work_v0.3/` (also mounted as `/repo` or `/v3/02_work_v0.3`) is the root of this repository, `00_baseline_v0.2/`
  (`/base`) is a checkout of tag `v0.2-draft`; the scripts of round 1 worked on a copy of v0.2.
- **The only edit:** absolute paths of the author's machine and the name of its container image in run commands were
  replaced by neutral placeholders (`<data-dir>`, `<work-dir>`, `<python-image>`, `<review-dir>`, `<work-root>`); in the
  two documents of the second community review the author's first name in phrases like “decided by …” was replaced by
  “the author”.
