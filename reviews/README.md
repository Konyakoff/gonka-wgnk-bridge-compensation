# reviews/ — what the reviewers found

| Folder | Refers to | What it is |
|---|---|---|
| `community_review_2026-12/` | v0.1 | our answers to a community member's review of the published register: six rows and the list of bridge requests (all confirmed), the further findings of the same kind, and the technical notes on each correction |
| `independent_recheck_v0.2/` | v0.2 | re-check of v0.2 by a separate reviewer with its own ledger of movements built from the raw data: round 1 (defects in our first corrections), round 2 (every changed amount confirmed), round 3 (all 1,350 addresses × 3 options × 5 currencies and every amount in base units), round 4 (the form of payout and every payee address); reports and scripts |
| `non_lp_recompute/` | v0.1 | recomputation of owners without liquidity positions from raw data by a separate reviewer who had no access to the model code |
| `lp_recheck/` | v0.1 | recomputation of every liquidity position directly from Ethereum contract state at the three blocks (the position table is numerically the same in v0.2) |
| `red_team/` | draft of v0.1 | adversarial review by a reviewer who received only the draft package and no hints: 14 findings, scripts and address lists |

The reviewers of `independent_recheck_v0.2/`, `non_lp_recompute/`, `lp_recheck/` and `red_team/` were separate AI agents
(Claude) working in isolated sessions; their reports were not edited for content. The community review was done by a
person; its original document is not reproduced here.

**Please read with these points in mind.**

- **Observations about specific addresses are facts read from the blockchain, nothing more.** Who controls an address was
  not established by anyone. Where a report notes, for example, that one address created a pool or withdrew liquidity
  before the warning, it describes on-chain events; the author draws no conclusion about any person, team or organisation
  and asks readers not to either. The reports themselves flag such passages as inference.
- **The three reviews of v0.1 describe v0.1 and its pre-publication draft.** Numbers quoted there differ from this
  version wherever a correction of v0.2 applies ([`CRITIQUE.md`](../CRITIQUE.md) section 2), and they describe the
  grouping of addresses, which v0.2 no longer uses.
- **File paths inside the reports refer to the author's working folders**, not to this repository. In the reviews of
  v0.1: `02_onchain_raw/` → `data/raw/`, `03_model/` → `model/`, `04_registers/` → `registers/`, `06_code/` → `code/`.
  In the re-check of v0.2: `/v/02_work_v0.2/` is the root of this repository, `/v/00_baseline_v0.1/` is a checkout of
  tag `v0.1-draft`, `/work/<name>/` is the output of `tools/run_model.py --work`.
- **The only edit:** absolute paths of the author's machine and the name of its container image in run commands were
  replaced by neutral placeholders (`<data-dir>`, `<work-dir>`, `<python-image>`).
