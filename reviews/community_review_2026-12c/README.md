# Third community review, of v0.3 (December 2026) — our answer

A member of the Gonka community re-checked the 17 contracts that v0.3 left without a payout (956.239696376 WGNK v2) and
proposed to consider paying 755.778702409 WGNK v2 to 20 addresses. The reviewer's own document is not reproduced here;
this folder holds our side of it.

| Remark | Verdict | Cause in our calculation | Correction |
|---|---|---|---|
| 3.1. Seventeen contracts are not paid although the addresses behind most of them can be named | the facts are confirmed; the rule for contracts is replaced as a whole | v0.3 asked of every contract "will a token sent there reach the people it is owed to" and withheld the amount when the answer was not shown; the question cannot be answered without checking each address by hand | C-22: a contract is paid at its own address as the holder of record; C-23: a fee vault is paid by its own accounts; C-24: the two bridges are paid to the holders of the wrapped token at the snapshot time |

Of the 20 proposed addresses 10 are paid the proposed amount (276.644 WGNK v2). For 9 addresses of 6 contracts the
amount goes to the contract itself and not to the proposed address (474.950 WGNK v2): a payout is not redirected by
`owner()`, by a "treasury" or by a chain of calls. One row (4.184 WGNK v2, the fees of a bridge gate) is not issued.

While applying the same rule to every other contract among the payees we found two more things ourselves: a liquidity
pool was split by its share token alone although the larger holder had borrowed from the pool (D-20, corrected by C-25),
and the money of one contract went to the owner named by `owner()` (D-21, corrected by C-30: the money of a contract's
row belongs to the contract that received the WGNK and is paid at its address).

The answer and the rule were written on 13 Dec 2026. Both are published with a note at the top that brings three points
to the rules of the final v0.4: the money of a contract's row goes to that contract; there is no separate window for
objections (an error of the calculation can be reported at any time); the payout threshold is 0.01 USD for everything
(the GNK part at the pre-hack price). Their counts of contracts and amounts are those of 13 Dec 2026; the rules in force
are in `METHODOLOGY.md` section 5b and `PROPOSAL.md` section 7, the decision for every contract in
`registers/contract_payee_notes.csv`.

Files (in Russian — the working language of the exchange):

- `ANSWER.ru.md` — the answer (13 Dec 2026, updated for the final v0.4): what was confirmed, the rule, the decision for each of the 17 contracts, the
  comparison with the 20 proposed addresses, where we differ and why, what is not issued, the weak points of the rule;
- `vs_reviewer.csv` — the comparison row by row: the proposed address and amount, what v0.4 sends to that address from
  that contract, the verdict and what was checked;
- `RULES.ru.md` — the rule (13 Dec 2026, updated for the final v0.4) with the practice and the legal analogies it rests on, what was considered and rejected;
- `PRECEDENTS.ru.md` — how 26 similar cases were handled, with sources; working material, marked where a source is
  second-hand or a fact is not confirmed;
- `code_notes/` — notes on the published code of the contracts: what happens to a token sent to the address;
- `evidence/01_raw/` — the answers of the networks for every contract (code, state at the snapshot block, transfers,
  senders, the bridges on the other networks); `evidence/tools/` — the collectors. The scripts ran in the author's
  working folders and are published for reading; the checks that the package itself repeats are in `tools/`
  (`collect_contract_evidence.py`, `collect_bridged_wgnk.py`, `check_payee_addresses.py`) and their data in `data/raw/`.
