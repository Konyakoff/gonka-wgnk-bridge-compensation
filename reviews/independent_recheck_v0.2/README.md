# Independent re-check of v0.2

A separate reviewer (an AI agent, Claude, in an isolated session) was given the raw data and the corrected code, not our
conclusions, and was asked to break the calculation. It built its own ledger of movements from the raw receipts
(`scripts_and_outputs/lib.py`) and its own implementation of the formula. Four rounds:

| Round | Date | What was checked | Result |
|---|---|---|---|
| 1 | 7 Dec 2026 | our first corrections after the community review | ten defects: one new wrong payout, an unvalued purchase of 134 USDC, private pools not merged with their creators, tips counted in purchase prices, fee wallets valued as buyers, a kept service fee in proceeds, a gas refund, the direction of pool legs, the option-2 weight without v4 pools, rounding of base units — all fixed afterwards |
| 2 | 7 Dec 2026 | the corrected state | every changed amount (139 cells, 55 payees) equals its ledger and formula; no regression; six base-unit cells one unit too high (fixed) |
| 3 | 9 Dec 2026 | the final v0.2 after the rule "one address is one person" | all 1,350 addresses × 3 options × 5 currencies recomputed: 20,250 of 20,250 cells equal the register; all 3,676 non-zero amounts in base units equal the exact floor in rational arithmetic; the per-option lists equal the totals; the former address groups audited address by address; three small inconsistencies without effect on payouts (fixed) |
| 4 | 9 Dec 2026 | the form of payout (WGNK v2 to the Ethereum address, native GNK for pre-attack burns) and every payee address, by a new reviewer | nothing but the form changed (71,550 cells of the detailed register identical to the previous state); wallet balances, pre-attack burns and the split recomputed from the raw data for 1,350 addresses × 3 options: 16,200 cells, 0 differences; the kind of all 994 paid addresses re-read from two public nodes: 0 differences; each of the 27 contracts assessed — two must not be paid to the listed address; defects in labels and in two helper scripts (fixed), three judgement points of the rule (disclosed in `CRITIQUE.md` 3.4 and 3.8) |

The reports are in Russian and are published as written (`REPORT_round1.ru.md` … `REPORT_round4.ru.md`).
`scripts_and_outputs/` holds the reviewer's scripts (`s*.py` — round 1, `r2_*.py`, `r3_*.py`, `r4_*.py`) and
their smaller outputs; `r3_my_register.csv` is the register as the reviewer computed it. Paths inside: `/v/02_work_v0.2`
is the root of this repository, `/v/00_baseline_v0.1` a checkout of tag `v0.1-draft`, `/work/<name>` the output of
`tools/run_model.py --work`.
