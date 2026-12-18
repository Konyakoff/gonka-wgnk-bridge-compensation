# data/

- `raw/` — the on-chain data exactly as the calculation reads it. Treat it as immutable input: `verify/run.py` recomputes
  the payouts, the totals and the self-audit figures from these files (what exactly is compared: `verify/README.md`). JSON files are gzip-compressed; tables are Parquet
  (`pandas.read_parquet`). What each file is and where it came from: [`DATA_DICTIONARY.md`](../DATA_DICTIONARY.md).
  Since v0.3 the calculation has one more input, outside this folder: the two hand-kept tables of decisions on
  contracts among the payees, `registers/contract_payee_notes.csv` and `registers/contract_beneficiaries.csv`.
  `raw/bridges/` (v0.4) and `raw/eth/contract_evidence.json.gz` are not read by the calculation: they are the evidence
  those two tables rest on, and `tools/check_payee_addresses.py` checks the tables against them.
- `sources/` — the timeline of publications about the hack (in Russian, with a machine-readable CSV copy) and the times of
  the key X posts derived from their ids; this is how the time of the official warning, 19 Nov 2026 00:24:07 UTC, was
  established.

Collected between 19 and 23 Nov 2026 (and, for the data sets added in v0.2 — full internal ETH transfers, block fee
recipients, mint events, bridge request ids — between 26 Nov and 7 Dec 2026) from public sources only: Ethereum (Etherscan API, an archive RPC node, Chainlink
price feed) and Gonka (public LCD nodes and the gonka.vip explorer). The data were first collected up to Ethereum
block 26,475,449 (23 Nov 2026 04:30 UTC) and extended in v0.4 to the end of window B, block 26,476,573 (below). Anyone can re-fetch any record from a block explorer by its transaction hash.

The data added in v0.3 was collected on 11 Dec 2026 from public Ethereum RPC nodes, without API keys: the reference
list of Uniswap v4 events of the pools with WGNK (`raw/eth/v4_swap_events.json.gz`), the three transactions it showed
to be missing (appended to `post_txs` and `post_receipts`; the one block that was new — to `block_ts` and
`block_miner`), and the Uniswap v4 swaps of the 24 hours before the attack with the Chainlink ETH/USD price of each
block (`raw/eth/v4_swaps_before_attack.json.gz`). The internal ETH transfers of the three transactions come from
Etherscan (`txlistinternal`, as for all the others). The code at the payee addresses (`raw/eth/payee_code.json.gz`) was
read again on the same day; since v0.3 it also covers every contract with a decision and every address that receives a
contract's amount.

Also added in v0.3: `raw/eth/contract_evidence.json.gz` — the evidence behind the
decisions on contracts among the payees. For every contract of `registers/contract_payee_notes.csv`: the size of the
code at the snapshot block and now, the EIP-1967 proxy slots, the answers of `owner()` and of a Safe's `getOwners()` /
`getThreshold()` (public Ethereum RPC nodes, no API key), and the name of the published source code (Sourcify); for
the pool, the holders of its liquidity-share token at the snapshot block, rebuilt from the token's
`Transfer` events; for every beneficiary, its code and the number of transactions it has sent. The calculation does
not read this file: it supports the decisions, which were made by hand.

For v0.4 the data on contracts was read again (last on 16 Dec 2026), and one data set was added:

- `raw/eth/payee_code.json.gz` — the code at the payee addresses, block 26,642,113;
- `raw/eth/contract_evidence.json.gz` — block 26,642,168 for the present state; new in it are the contracts' own
  books at the snapshot block: the holders of the pool's liquidity-debt token and the supply of its other accounting
  tokens, the offers of the order-book market, the accounts of the fee vault;
- `raw/bridges/bridged_wgnk.json.gz` (new, `tools/collect_bridged_wgnk.py`) — who held the WGNK that two token bridges
  of other networks kept on Ethereum at the snapshot: the bridges' own accounting on Ethereum, the supply and every
  holder of their wrapped WGNK on Arbitrum (block 525,393,119) and HyperEVM (block 51,614,095) at the snapshot time,
  the Uniswap v4 pool and its liquidity position on Arbitrum, and the wrapped WGNK on Solana. It was read through nodes
  that serve historic state; the Solana part is the present state (the file records that its accounts have no
  transaction after the snapshot time).

For the final build of v0.4 the raw data were extended and five files added (one in `raw/gonka/`, four in `sources/`):

- the end of window B moved from the block of the first data collection (26,475,449) to block 26,476,573, the first
  publication of the compensation rules; the transfers, swaps, transactions, receipts and the state of pools and
  positions between the two blocks were read on 16 Dec 2026 (`tools/collect_window_b_end.py`; reading the same state
  again at the old block reproduced the data set);
- `raw/return.json` holds the 18 contributions by which the GNK that the attacker had sent to
  other addresses came back to the community pool (`tools/collect_gnk_return.py`);
- `raw/gonka/bridge_upgrade_v0217.json` — the bridge records completed by the network upgrade v0.2.17
  (`tools/collect_bridge_upgrade.py`);
- `sources/time_anchors.csv` — the blocks the rules name, with time and hash; `sources/facts_v0.4.json` — the facts
  the texts quote, each with its source (`tools/build_facts.py`); `sources/research_facts_v0.4.json` and
  `sources/redirect_tx_facts.json` — inputs of that file.

All of this data describes blocks up to the end of window B (block 26,476,573), except the code at the payee addresses, the present-state
part of the contract evidence (code now, owners, published source code) and the Solana part of the bridge data, which
are the state of the day they were read: 16 Dec 2026 for the code and the contract evidence, 13 Dec 2026 for the
Solana part.
