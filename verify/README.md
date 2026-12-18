# verify/ — recompute the register yourself

```bash
pip install -r verify/requirements.txt      # pandas, pyarrow, openpyxl
python verify/run.py                        # a few minutes; no network, no API keys
```

The script copies `data/raw/` into a temporary directory (since v0.3 also the two hand-kept tables of decisions on
contracts, `registers/contract_payee_notes.csv` and `registers/contract_beneficiaries.csv`, as `raw/decisions/` — they
are an input of the calculation), runs the model and the three options from `code/`, and compares
the result with `registers/register_detailed.csv`, `registers/register.csv`, `model/summary_three_options.json` and
`model/critique.json`. Expected last line:

```
OK — the published register, summary and self-audit figures are reproduced from data/raw: 0 differences.
```

`--work DIR --keep` leaves the recomputed tables in `DIR/model/` for inspection.

Before computing, the script checks that the raw data is complete:

- internal ETH transfers for every transaction, the fee recipient of every block, the request id of every successful
  bridge request, the full list of WGNK mint events;
- since v0.3: the reference list of Uniswap v4 events (`data/raw/eth/v4_swap_events.json.gz`) is present; every
  transaction with a `Swap`, `Donate` or `ModifyLiquidity` event of a Uniswap v4 pool that holds WGNK is in the data
  set, whether WGNK moved in it or not; the `Swap` events found in the receipts are exactly those of the list; the list
  of pools is the one the model uses.

After computing, it compares:

- every payee address, option and currency with `registers/register_detailed.csv`, and the number of recipients;
  `registers/register.csv` must hold exactly the paid rows with the same amounts;
- the form of payout: WGNK v2 + native GNK equals the GNK-equivalent total in every row (exactly, in base units), native
  GNK only where WGNK was burned before the attack, and the code at the address (the source of the kind of address) is
  recorded for every paid payee;
- the totals, the protocol top-up and the delivery operations of each option, p0 and the market coefficient of option 2
  with `model/summary_three_options.json`; p0 also with `registers/parameters_and_totals.csv`;
- since v0.3, the pre-hack price: the model computes p0 from the raw trades, and its Uniswap v3 part must equal the
  value recorded in `data/raw/meta.json` when the data was collected (the price of v0.1 and v0.2); every Uniswap v4
  swap in an ETH pool must carry the ETH price of its block;
- since v0.3, the delivery operations of the budget (WGNK v2 transfers, native GNK transfers) with the numbers of
  recipients in `registers/payout_form_summary.csv`;
- the internal checks of the model (formula of option 1, split by address, option 1 ≤ option 2 ≤ option 3);
- since v0.3, contracts among the payees: the rule only moves amounts or leaves a part of them unissued, so for every
  option and currency what the formula gave before the rule must equal what is paid after it plus what goes to nobody
  (difference at most 1e-6); the script fails if this does not hold or if no contract has a decision, and otherwise
  prints the number of contracts per decision. In v0.4 no contract has the decision `not_paid`, and the line is:

  ```
        contracts among the payees: 33 with a decision — pay_beneficiaries 5, pay_contract 28
  ```

  The numbers of contracts and the amounts per decision and per reason are compared with the published ones as the
  self-audit check `contract_payees` of `model/critique.json` (last item of this list). The decisions themselves and
  the shares of `registers/contract_beneficiaries.csv` are made by hand and are not something a recomputation can
  confirm. `python tools/check_payee_addresses.py` (no network) checks their consistency with the register and, since
  v0.4, every share against the raw data — the net positions of the pool, the offers of the market and the accounts of
  the fee vault in `data/raw/eth/contract_evidence.json.gz`, the key-address holders of the wrapped tokens in
  `data/raw/bridges/bridged_wgnk.json.gz` — and that the parts listed in `registers/contract_amounts_not_issued.csv`
  equal what the shares leave over. What a contract's code does with a token is read by hand: check it against the
  published source code and the WGNK transfer history;
- the self-audit figures with `model/critique.json`; since v0.3 with the strict condition that no liquidity operation
  leaves the money of its sender or of the receiver of the position NFT attributed to nobody.

The self-audit includes a second run of the model with the address grouping of v0.1 (the price of “one address is one
person”; since v0.3 both sides of that comparison are taken before the rule on contracts), so the whole check takes a
few minutes.

What this proves: the register follows from the raw data and the published code. What it does not prove: that the raw data
is complete and correct (re-fetch transactions from a block explorer to check) and that the method is fair (see
`CRITIQUE.md`).
