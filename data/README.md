# data/

- `raw/` — the on-chain data exactly as the calculation reads it. Treat it as immutable input: `verify/run.py` recomputes
  the payouts, the totals and the self-audit figures from these files (what exactly is compared: `verify/README.md`). JSON files are gzip-compressed; tables are Parquet
  (`pandas.read_parquet`). What each file is and where it came from: [`DATA_DICTIONARY.md`](../DATA_DICTIONARY.md).
  Since v0.3 the calculation has one more input, outside this folder: the two hand-kept tables of decisions on
  contracts among the payees, `registers/contract_payee_notes.csv` and `registers/contract_beneficiaries.csv`.
- `sources/` — the timeline of publications about the hack (in Russian, with a machine-readable CSV copy) and the times of
  the key X posts derived from their ids; this is how the time of the official warning, 19 Nov 2026 00:24:07 UTC, was
  established.

Collected between 19 and 23 Nov 2026 (and, for the data sets added in v0.2 — full internal ETH transfers, block fee
recipients, mint events, bridge request ids — between 26 Nov and 7 Dec 2026) from public sources only: Ethereum (Etherscan API, an archive RPC node, Chainlink
price feed) and Gonka (public LCD nodes and the gonka.vip explorer). Data is frozen at Ethereum block 26,475,449
(23 Nov 2026 04:30 UTC). Anyone can re-fetch any record from a block explorer by its transaction hash.

The data added in v0.3 was collected on 11 Dec 2026 from public Ethereum RPC nodes, without API keys: the reference
list of Uniswap v4 events of the pools with WGNK (`raw/eth/v4_swap_events.json.gz`), the three transactions it showed
to be missing (appended to `post_txs` and `post_receipts`; the one block that was new — to `block_ts` and
`block_miner`), and the Uniswap v4 swaps of the 24 hours before the attack with the Chainlink ETH/USD price of each
block (`raw/eth/v4_swaps_before_attack.json.gz`). The internal ETH transfers of the three transactions come from
Etherscan (`txlistinternal`, as for all the others). The code at the payee addresses (`raw/eth/payee_code.json.gz`) was
read again on the same day; it now also covers every contract with a decision, paid or not, and every beneficiary of
a contract.

Also added in v0.3 and collected on 11 Dec 2026: `raw/eth/contract_evidence.json.gz` — the evidence behind the
decisions on contracts among the payees. For every contract of `registers/contract_payee_notes.csv`: the size of the
code at the snapshot block and now, the EIP-1967 proxy slots, the answers of `owner()` and of a Safe's `getOwners()` /
`getThreshold()` (public Ethereum RPC nodes, no API key), and the name of the published source code (Sourcify); for a
pool paid by shares, the holders of its liquidity-share token at the snapshot block, rebuilt from the token's
`Transfer` events; for every beneficiary, its code and the number of transactions it has sent. The calculation does
not read this file: it supports the decisions, which were made by hand.

All of this data describes blocks up to the freeze block, except the code at the payee addresses and the present-state
part of the contract evidence (code now, owners, published source code), which are the state of 11 Dec 2026.
