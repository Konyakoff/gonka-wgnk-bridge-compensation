# Second community review, of v0.2 (December 2026) — our answers

A member of the Gonka community reviewed the published v0.2 and sent four remarks, and later a fifth. The reviewer's own
document is not reproduced here; this folder holds our side of it.

| Remark | Verdict | Cause in our calculation | Correction |
|---|---|---|---|
| 1. An address is paid 1 USDC although the proceeds of its WGNK came back to it from a second address | facts confirmed, payout not changed | not an error: a consequence of the rule “one address is one person”, which has no exceptions | C-18 (the case is named in `CRITIQUE.md` section 3.5 and listed by the self-audit) |
| 2. Uniswap v4 swaps missing from the calculation | right | transactions were collected by WGNK transfers; a v4 swap between two WGNK pools moves no WGNK | C-15 |
| 3. Payments for liquidity added through a service not counted | right | a party to a transaction was an address whose WGNK changed or which settled with the pool itself | C-16 |
| 4. The cost of sending the payouts not fully counted | right for the network fees | the budget formula did not follow the change of the form of payout made in v0.2 | C-17; the cost of converting ETH is left as an open question |
| 5. A pool of another protocol and six more contracts are paid at an address where the token may not reach the people it is owed to | right for the pool and for a fee vault; the other five have no published code | a contract was a payee like any address; the notes on whether a token sent there can be moved were set without reading the code | C-21: one rule for every contract among the payees, three outcomes |

The figures the reviewer gave for remarks 2, 3 and 4 match ours. While checking the same causes we found six more
things ourselves (D-13 … D-18); one of them changes payouts — the pre-hack price had been computed without the Uniswap
v4 WGNK/ETH pool (C-20). Answering the fifth remark, we applied the same rule to every other contract among the payees
(D-19).

Files (in Russian — the working language of the exchange):

- `ANSWERS_AND_FINDINGS.ru.md` — our answer to every remark with the transactions and “how it works”, our own findings
  D-13 … D-18 and the question put up for discussion;
- `ADDENDUM_CONTRACTS.ru.md` — the answer to the fifth remark: what counts as a contract, the rule, the decision for
  every contract with the amounts, and the weak points of the rule;
- `CORRECTIONS_SPEC.ru.md` — the specification of every correction, written before the corrections were made (TZ-n there
  is C-n in `CHANGELOG.md`), with a short list of what was done differently;
- `evidence/` — the tables and scripts the two documents refer to: the pairs of addresses with money between them, the
  Uniswap v4 swaps and pool lists, the money not attributed to anyone, the budget of delivery operations, the pre-hack
  price over all pools, and the trial recomputation whose figures the final version had to reproduce. The scripts ran
  in the author's working folders and are published for reading; the same checks are part of the repository now
  (`tools/`, `verify/run.py`, `model/critique/`).
