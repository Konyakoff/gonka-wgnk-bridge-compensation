# Community review of v0.1 (December 2026) — our answers

A member of the Gonka community checked the published register of v0.1 row by row and sent seven remarks: six rows of the
register (rows 251, 364, 452, 454, 581, 589 of the option-3 sheet) and the list of bridge requests never minted. **All
seven were confirmed.** The reviewer's own document is not reproduced here; this folder holds our side of it.

| Remark | Verdict | Cause in our calculation | Correction |
|---|---|---|---|
| Row 251: an intermediate conversion into DAI counted as a second payment | right | a converter on the route taken for a second payer | C-2 |
| Row 364 (Wormhole bridge): intermediate DAI/USDT counted twice; three tips to block builders counted as proceeds | right | the same, and a list of six builders instead of the block's fee recipient | C-2, C-3, C-8 |
| Rows 452, 454, 581, 589: sale proceeds in ETH missing | right | internal ETH transfers collected for 1,309 of 3,040 transactions | C-1 |
| Bridge requests: 16 listed requests had been minted, 14 unminted ones were missing | right | requests matched to mints by address and amount instead of the request id | C-4 |

Five of the six rows match the reviewer's figures to the last digit after correction. In the Wormhole row GNK, USDT and
the option-1 ETH match; ETH in options 2 and 3 is lower than his by 0.000076 and 0.000202 ETH, because two more
transactions in which the whole payment went to the block builder are treated as tips (C-8) — the reviewer's own logic,
applied to a mirrored case.

Files (in Russian — the working language of the exchange):

- `ANSWERS_AND_FINDINGS.ru.md` — our answer to every remark with the transactions and "how it works", the further
  findings of the same kind (D-1 … D-12) and the questions put up for discussion;
- `CORRECTIONS_SPEC.ru.md` — the specification of every correction (TZ-n there is C-n in `CHANGELOG.md`);
- `evidence/` — the bridge requests wrongly listed and missing in v0.1, the payments excluded by the third-party rule,
  and the two cross-checks of bridge request ids (an independent indexer; mint events on Ethereum).
