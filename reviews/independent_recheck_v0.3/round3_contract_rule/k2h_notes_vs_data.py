#!/usr/bin/env python3
"""k2h: the numbers quoted in the 'evidence' column of contract_payee_notes.csv against my own counts
(k2_transfers.csv = package transfer log filtered by k2b; k2c_evidence.json = chain reads). Host python, no network."""
import csv, json, os, re, sys, collections
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
SNAP = 26_443_612
notes = list(csv.DictReader(open(f"{PKG}/registers/contract_payee_notes.csv")))
ev = json.load(open(f"{HERE}/k2c_evidence.json"))["contracts"]
rows = list(csv.DictReader(open(f"{HERE}/k2_transfers.csv")))
for n in notes:
    a = n["payee_eth_address"]
    i = [r for r in rows if r["to_addr"] == a]; o = [r for r in rows if r["from_addr"] == a]
    ib = [r for r in i if int(r["block_number"]) <= SNAP]; ob = [r for r in o if int(r["block_number"]) <= SNAP]
    s = lambda rs: sum(int(r["value_raw"]) for r in rs) / 1e9
    e = ev[a]
    print(f"\n{a} {n['decision']}/{n['reason']}\n   notes: {n['evidence']}")
    print(f"   mine : in {len(i)} ({len(ib)} to the snapshot, {s(ib):.2f} WGNK from {len({r['from_addr'] for r in ib})} addresses; all: {s(i):.2f} from {len({r['from_addr'] for r in i})}); "
          f"out {len(o)} ({len(ob)} to the snapshot, {s(ob):.2f} WGNK) to {len({r['to_addr'] for r in o})} addresses ({len({r['to_addr'] for r in ob})} to the snapshot); owner() {e.get('owner_now')} "
          f"{(e.get('owner_desc') or {}).get('kind', '')}; " + (f"Safe {len(e['safe']['owners'])} owners threshold {e['safe']['threshold']} v{e['safe']['version']}; " if e.get('safe') else "")
          + f"Sourcify {e['sourcify'].get('name')} -> {(e.get('implementation_sourcify') or {}).get('name')}")
