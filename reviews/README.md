# reviews/ — what the reviewers found

| Folder | Refers to | What it is |
|---|---|---|
| `community_review_2026-12c/` | v0.3 | our answer to the third community review — the 17 contracts that v0.3 left unpaid (remark 3.1) — in Russian, with the per-contract table, the comparison with the reviewer's 20 proposed addresses, the rule as adopted on 13 Dec 2026 (the answer and the rule carry a note at the top that brings three points to the rules of this version: the money of a contract's row, no window for objections, the single payout threshold), and the collected evidence |
| `independent_recheck_v0.4/` | v0.3 → v0.4 | `round4_final_build/`: the re-check of the register of this version by a separate reviewer with its own code — 20,340 of 20,355 cells match, the other 15 differ in the last digits (at most 0.00000085 WGNK, floating-point arithmetic of liquidity positions), the paid flags, the recipients and the top-up match, no error in the amounts; the report in an English translation, its scripts and results. Rounds 1–3, of an earlier build of v0.4 that was not published: the blind re-classification of the 26 contracts that had an amount of their own at that time (the 27th, a service contract, was added later and checked separately), from the raw data, by a reviewer who did not see our conclusions; the audit of the final table from open nodes by a second reviewer who received only that table; the re-check of that register by a third reviewer with its own code: 20,370 of 20,370 cells match, the shares were re-read through public nodes of four networks; three decisions were questioned, no amount was changed; and the check of the one contract added after it (C-27) by a fourth reviewer |
| `community_review_2026-12b/` | v0.2 | our answers to the second community review: four remarks — three confirmed and corrected, one confirmed in fact and left to the rule “one address is one person” — and a fifth, on contracts among the payees, confirmed and answered by one rule (C-21, `ADDENDUM_CONTRACTS.ru.md`); our own findings of the same re-check (D-13 … D-18), the specification of the corrections, and the tables and scripts behind them |
| `independent_recheck_v0.3/` | v0.2 → v0.3 | three rounds by separate reviewers. `round1_before_corrections/`: the four remarks checked on chain and against the raw data of v0.2 without our conclusions — all four confirmed with the same figures, and the pre-hack price found to be computed without the Uniswap v4 WGNK/ETH pool. `round2_after_corrections/`: the register of v0.3, as it stood before the rule for contracts among the payees, recomputed from the raw data by an engine that does not use the code of the model — 20,250 of 20,250 cells, all 3,152 rows of the journal and all 3,674 non-zero amounts in base units match; each of the 48 changed amounts explained by one correction; the budget and the two new self-audit tables reproduced; six remarks, none of which changes a payout. `round3_contract_rule/`: the rule for contracts among the payees (C-21) checked against the chain through other nodes — the set of contracts, every decision, the arithmetic (90 checks passed); four decisions disputed and the evidence for a fifth called weak — all five changed |
| `community_review_2026-12/` | v0.1 | our answers to a community member's review of the published register: six rows and the list of bridge requests (all confirmed), the further findings of the same kind, and the technical notes on each correction |
| `independent_recheck_v0.2/` | v0.2 | re-check of v0.2 by a separate reviewer with its own ledger of movements built from the raw data: round 1 (defects in our first corrections), round 2 (every changed amount confirmed), round 3 (all 1,350 addresses × 3 options × 5 currencies and every amount in base units), round 4 (the form of payout and every payee address); reports and scripts |
| `non_lp_recompute/` | v0.1 | recomputation of owners without liquidity positions from raw data by a separate reviewer who had no access to the model code |
| `lp_recheck/` | v0.1 | recomputation of every liquidity position directly from Ethereum contract state at the three blocks (the position table is numerically the same in v0.2) |
| `red_team/` | draft of v0.1 | adversarial review by a reviewer who received only the draft package and no hints: 14 findings, scripts and address lists |

The reviewers of `independent_recheck_v0.4/` (the re-check of the final build; the blind re-classification, the audit, the re-check of the register and the check of the contract added after it), `independent_recheck_v0.3/`,
`independent_recheck_v0.2/`, `non_lp_recompute/`, `lp_recheck/` and `red_team/` were separate AI agents (Claude) working
in isolated sessions; their reports were not edited for content.
The three community reviews were done by a person; the original documents are not reproduced here.

**Please read with these points in mind.**

- **Observations about specific addresses are facts read from the blockchain, nothing more.** Who controls an address was
  not established by anyone. Where a report notes, for example, that one address created a pool or withdrew liquidity
  before the warning, it describes on-chain events; the author draws no conclusion about any person, team or organisation
  and asks readers not to either. The reports themselves flag such passages as inference.
- **The three reviews of v0.1 describe v0.1 and its pre-publication draft.** Numbers quoted there differ from this
  version wherever a correction of v0.2, v0.3 or v0.4 applies ([`CRITIQUE.md`](../CRITIQUE.md) section 2), and they describe the
  grouping of addresses, which is no longer used since v0.2.
- **The folders about v0.2 describe v0.2.** `community_review_2026-12/` and `independent_recheck_v0.2/` are kept exactly
  as published with v0.2; their totals are those of v0.2 (for example the pre-hack price 0.142881 and 986 / 994
  recipients in options 2 / 3).
- **The folders about v0.3 describe v0.3.** `community_review_2026-12b/` and `independent_recheck_v0.3/` are kept exactly
  as published with v0.3; their totals are those of v0.3 (929 / 968 / 976 recipients in options 1 / 2 / 3). The rule
  for contracts among the payees that they describe and check — one rule with three outcomes, 17 contracts not paid —
  is replaced in v0.4 ([`CRITIQUE.md`](../CRITIQUE.md) section 2.1).
- **The answers to the second review were written before the corrections were made** and speak of v0.3 in the future
  tense; the figures they expected are the figures of v0.3.
- **Rounds 1–3 of `independent_recheck_v0.4/` describe an earlier build of v0.4 that was not published**, before the
  corrections C-28, C-29, C-31 and C-32 and before the money of two contracts' rows was moved to the
  contracts (C-30); their figures are those of that build (for example 945 / 984 / 992 rows of the payout lists in round 2,
  and 946 / 985 / 993 after the service contract of C-27 was added, round 3).
  `round4_final_build/` re-checks the register of this version; its report is given in an English translation (the
  reviewer wrote it in Russian), and in its scripts "rc2" is this build and "rc1" the earlier one.
- **The blind re-classification and the audit of v0.4 were made before the rule for contracts took its final form.**
  At that time the two bridges of other networks were not paid; the rule adopted after the remarks of both reviewers
  pays the holders of the bridges' wrapped tokens, and the shares of those holders were not part of these two checks
  ([`CRITIQUE.md`](../CRITIQUE.md) section 5).
- **File paths inside the reports refer to the author's working folders**, not to this repository. In the reviews of
  v0.1: `02_onchain_raw/` → `data/raw/`, `03_model/` → `model/`, `04_registers/` → `registers/`, `06_code/` → `code/`.
  In the re-check of v0.2: `/v/02_work_v0.2/` is the root of that version of this repository, `/v/00_baseline_v0.1/` is a checkout of
  tag `v0.1-draft`, `/work/<name>/` is the output of `tools/run_model.py --work`. In the re-check of v0.3:
  `02_work_v0.3/` (also mounted as `/repo` or `/v3/02_work_v0.3`) is the root of that version of this repository, `00_baseline_v0.2/`
  (`/base`) is a checkout of tag `v0.2-draft`; the scripts of round 1 worked on a copy of v0.2. In the answer to the
  third review and in the re-check of v0.4 the author's working folders are replaced by neutral placeholders, as
  before; `/v4/02_work_v0.4` and `/v4/00_baseline_v0.3` in the scripts of the re-check are the root of v0.4 and a
  checkout of tag `v0.3-draft` as the reviewer's container saw them. In `round4_final_build/`: `<package-dir>` (`/repo`) is the root of this version of the repository, `<v0.3-dir>` a checkout of tag `v0.3-draft`, `<earlier-build-dir>` the earlier build, `<decisions-dir>` the author's working folder with the sources of three corrections, `<recheck-dir>` (`/out`) the folder of the re-check.
- **The only edit:** absolute paths of the author's machine and the name of its container image in run commands were
  replaced by neutral placeholders (`<data-dir>`, `<work-dir>`, `<python-image>`, `<review-dir>`, `<work-root>`, and in the folders of v0.4 also `<analysis-dir>`, `<recheck-dir>`, `<author-dir>`, `<package-dir>`, `<v0.3-dir>`, `<earlier-build-dir>`, `<decisions-dir>`); in the
  two documents of the second community review the author's first name in phrases like “decided by …” was replaced by
  “the author”; the report of `independent_recheck_v0.4/round4_final_build/` is given in an English translation; the
  answer to the third community review and its rule (`community_review_2026-12c/ANSWER.ru.md`, `RULES.ru.md`) carry a
  note at the top and are brought to the rules of this version in the three points that note names.
