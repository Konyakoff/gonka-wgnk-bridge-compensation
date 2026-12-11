# Independent re-check of v0.3 (December 2026)

Three rounds by separate reviewers — AI agents (Claude) working in isolated sessions with their own code. Their reports
are given as written (in Russian — the working language); only paths of the author's machine were replaced by
placeholders.

## Round 1 — before the corrections (`round1_before_corrections/`)

The reviewer received the four remarks of the second community review and the published v0.2, and no conclusions of
ours. It checked every remark on chain and against the raw data and looked for errors of the same kind.

- All four remarks confirmed, with the same figures as the community reviewer and as our own check.
- Its own finding: the pre-hack price was computed without the Uniswap v4 WGNK/ETH pool (D-17, corrected by C-20). It
  also found the protocol-fee collections of the Uniswap v3 pools that are not in the transaction set (D-18, no effect on
  payouts), and independently the service that stood in the register (D-13).
- `REPORT_round1.ru.md` — the report; `s*.py` with their outputs — the scripts, numbered in the order they were run;
  `followup_mismatch/` — the follow-up on 63 transactions where the money of a pool and the money attributed to
  addresses differ: every one explained, no finding.
- The scripts ran on a copy of v0.2; the copy, the working folders of the trial recomputations and the cache of network
  answers are not included.

## Round 2 — after the corrections (`round2_after_corrections/`)

Another reviewer recomputed the register of v0.3 from `data/raw` with its own engine (`lib3.py`, `engine3.py`), which
builds its own ledger of movements from the receipts and does not import the code of the model. The rule for liquidity
added through a service was written from the text of the specification, not from our code.

- Payouts: 1,350 addresses × 3 options × 5 currencies — 20,250 of 20,250 cells match (largest difference 1.5e-11); the
  paid flags match in 4,050 of 4,050; all 3,152 rows of the journal match; all 3,674 non-zero amounts in base units
  equal the exact floor in rational arithmetic. With the corrections switched off the same engine reproduces the
  published v0.2 in 20,250 of 20,250 cells.
- Changes against v0.2: the same 48 amounts at 19 addresses; the cause of each confirmed by recomputing with one
  correction at a time (C-15: 3 amounts, C-16: 2, C-20: 43).
- The budget (156 figures), the new raw data (445 swap events in 375 transactions, the 67 swaps before the attack,
  the pre-hack price to the last digit) and the two new self-audit tables (3,585 and 2 rows) — reproduced.
- `REPORT_round2.ru.md` — the report; `e*.py` — the checks; `out_*.txt` — their outputs; `my_register_v03.csv` — the
  reviewer's own register; `mismatches_*.csv` — empty for v0.3 and v0.2; `changes_explained.csv` — the 19 addresses.

Round 2 checked the register as it stood before the rule for contracts among the payees (C-21); that rule moves or
withholds the amounts of contracts and leaves every other payee unchanged — round 3 checks it.

### What was done about the six remarks of round 2 (none changes a payout)

1. *One more cell differs from v0.2 in the twelfth decimal* (the same market coefficient, C-15; the amount in base
   units is the same) and is below the threshold of `registers/changes_vs_v0.2.csv` — stated in `CHANGELOG.md`.
2. *“WGNK did not change” means “by less than 1 WGNK” in the code, and the NFT condition is “the position NFT was
   transferred to the sender in the transaction”* — the wording of `METHODOLOGY.md` section 3 and of `CHANGELOG.md` now
   says exactly this. On the present data the strict and the coded reading give the same three rows.
3. *The reasons of v0.3 are in a file of their own* (`registers/change_reasons_v0.3.csv`), not appended to
   `change_reasons.csv` as the specification said — intended: the files of the previous comparison stay as published;
   noted at the top of the specification.
4. *The sensitivity of the pre-hack price to the window is computed on the old set of pools* — said in `CRITIQUE.md`
   section 3.7 and in `model/critique.json` (`alternatives_basis`).
5. *`model/critique.json` was not byte-reproducible* (the order of keys of one dictionary) — fixed in
   `code/gonka_research/critique.py` after the re-check; the file and `SHA256SUMS` were regenerated. Because of this
   and of the later text builds, the hashes in `checked_state_sha256.txt` describe the state the reviewer checked, not
   the published one: the registers, the model tables and the raw data are the same, the texts and that one file differ.
6. *The service of remark 3 keeps small remainders without a row* (8.82 WGNK and the two cents it added) — a consequence
   of the rule: it is not a party to those transactions.

## Round 3 — the rule for contracts among the payees (`round3_contract_rule/`)

A third reviewer re-checked correction C-21 against the chain, through nodes other than the author's where they could
answer, and against the raw data. `REPORT_round3.ru.md` — the report; `k*.py` and `out_*.txt` — scripts and outputs.

- Which payees are contracts: the code of 995 addresses read at the snapshot block and at a recent block from two
  nodes; the set of contracts is exactly the one in `registers/contract_payee_notes.csv`.
- Every decision re-derived from the chain; the two cases of payment to the addresses behind a contract that existed
  then (the Ammalgam pool and the market escrow) confirmed, including the holders of the pool's share token at the snapshot.
- Arithmetic of the rule: 90 checks against the register before the rule, all passed; `verify/run.py` — 0 differences.
- It disputed four decisions and called the evidence for a fifth weak; all five were changed: a trading robot and a
  contract owned by a multisig are paid to their owners (the owner paid for their trades); two exchange contracts used
  by many senders and the contract with the weak proof of control are not paid. Its other remarks were taken into the notes of
  `registers/contract_payee_notes.csv` (the debt of the pool's larger share holder, what the remainders of the bridge
  gates are, exact counts) and into the evidence collector (state read at the snapshot as well; "not published" kept
  apart from "no answer").
- The report describes the state it checked (commit and file hashes in `out_checked_state.txt`), with 931 / 969 / 977
  recipients; after the changed decisions the register has 929 / 968 / 976.
