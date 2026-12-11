# code/

## gonka_research/ — the calculation (runs with pandas only)

| File | Role |
|---|---|
| `exploit_const.py` | constants: contract addresses, key blocks, the time of the attack-start block (`KEY_TS`; the 24 hours before it are the window of p0), the warning time, the option-2 ladder |
| `lite.py` | paths and file writing |
| `exploit_model.py` | the pre-hack price p0, computed since v0.3 from the raw trades of every Uniswap v3 and v4 pool (`p0_vwap`; v0.1 and v0.2 read a ready value from `data/raw/meta.json`); balances at the snapshot; per-transaction changes of WGNK and money (third-party settlement, valuation of trades in untracked tokens and, since v0.3, liquidity added or removed through a service — journal column `lp_via_service`); owners; liquidity positions; per-owner base table |
| `comp_variants.py` | windows A and B, the three options, payout split by address, the form of payout (`payout_form` — since v0.3 one function for the register and for the budget), protocol top-up including the delivery operations of each form of payout, checks; since v0.3 the rule on contracts among the payees (`contract_rule`: the amount of a contract is paid to the contract, to the addresses behind it, or not paid) |
| `critique.py` | the self-audit checks behind `CRITIQUE.md`, including the price of the rule “one address is one person” (a second run with the old grouping) and, since v0.3, proceeds returned to the buyer and the money of each transaction that is attributed to nobody |

Since v0.3 the calculation has an input outside `data/raw/`: the two tables of decisions on contracts,
`registers/contract_payee_notes.csv` and `registers/contract_beneficiaries.csv`, are kept by hand, and
`verify/run.py` and `tools/run_model.py` copy them into the work directory (`raw/decisions/`), where `comp_variants.py`
reads them.

Run it through [`verify/run.py`](../verify/run.py). Comments and docstrings are in Russian (the author's working
language); the method is described in English in [`METHODOLOGY.md`](../METHODOLOGY.md).

## collector/ — how the raw data was obtained (reference only)

`exploit.py` is the collector that produced `data/raw/`; `bridge.py` derives the Gonka address from an Ethereum public
key. They are published so that the provenance of every file can be read, but they do not run from this repository: they
depend on the author's private tooling (an Etherscan client, an archive-RPC client and a database sync of Uniswap and
bridge logs) and need API keys. In v0.3 the collector's list of transactions (`_post_txs`) also takes every transaction
of the Uniswap v4 swap list, and its pre-hack price is no longer used by the model.

The data added after v0.1 was collected by stand-alone scripts in [`tools/`](../tools/), which need no private tooling:
four data sets of v0.2 by four scripts (`collect_block_miners.py`, `collect_mint_events.py`,
`collect_bridge_request_ids.py`, `collect_payee_code.py`) and the data of v0.3 by four more (`collect_v4_swaps.py` —
the reference list of Uniswap v4 events and the three missing transactions; `collect_p0_v4_swaps.py` — the Uniswap v4
swaps of the 24 hours before the attack; `collect_internal.py` — the internal ETH transfers of the added transactions;
`collect_contract_evidence.py` — the evidence behind the decisions on contracts among the payees).
To check the data, re-fetch any transaction from a public block explorer instead.

The code that renders the PDF slides is not included: it needs brand fonts and images and adds nothing to the audit.
