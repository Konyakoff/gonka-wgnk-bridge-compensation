# tools/ — helpers around the calculation

| Script | What it does | Network |
|---|---|---|
| `run_model.py --work DIR` | recomputes the model from `data/raw` into `DIR` and prints every payee whose payout differs from a given baseline register | no |
| `build_outputs.py --work DIR --baseline V01_CHECKOUT` | rebuilds `model/` and `registers/` (CSV, XLSX, the three per-option lists, `changes_vs_v0.1.csv`) from a run | no |
| `payout_changes.py --baseline V01_CHECKOUT` | every payout that differs from v0.1 with its reason; fails on an unexplained change | no |
| `tx_dump.py --work DIR 0x…` | every tracked-token movement of one transaction and the net change per address — the quickest way to check a row by hand | no |
| `audit_third_party.py --work DIR` | lists every payment the third-party rule did not count, with the reason, and searches for converter pairs that are still counted (must be 0) | no |
| `check_payee_addresses.py` | re-checks every payee address and the form of payout: address format and checksum, the WGNK the address held at the snapshot (recomputed from the raw transfer log), WGNK v2 + native GNK = total, contracts among the payees; exit code 1 on a problem | no |
| `eip55.py 0x…` | the mixed-case checksum form of an address (pure Python) | no |
| `collect_block_miners.py`, `collect_mint_events.py`, `collect_bridge_request_ids.py`, `collect_payee_code.py` | how the data sets added in v0.2 were collected (public nodes; the mint events need an Etherscan key) | yes |

`V01_CHECKOUT` is a checkout of tag `v0.1-draft` of this repository. Comments are partly in Russian (the author's working
language).
