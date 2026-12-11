#!/usr/bin/env python3
"""k2j: the author's evidence file (data/raw/eth/contract_evidence.json.gz) against my chain reads (k2c_evidence.json)
and the 'published_code' column of the notes against my Sourcify answers. Host python, no network."""
import csv, gzip, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
au = json.loads(gzip.decompress(open(f"{PKG}/data/raw/eth/contract_evidence.json.gz", "rb").read()))
me = json.load(open(f"{HERE}/k2c_evidence.json"))["contracts"]
notes = {r["payee_eth_address"]: r for r in csv.DictReader(open(f"{PKG}/registers/contract_payee_notes.csv"))}
print("author: read at block", au["read_at_block"], "nodes", au["nodes"], "| contracts", len(au["contracts"]), "| mine", len(me))
bad = 0
for a, x in au["contracts"].items():
    m = me[a]
    d = []
    if x["code_bytes_at_snapshot"] != m["code_bytes_snap"] or x["code_bytes_now"] != m["code_bytes_now"]: d.append("code size")
    if x["owner"] != m["owner_now"]: d.append(f"owner {x['owner']} vs {m['owner_now']}")
    if x["implementation"] != m["implementation"]: d.append(f"implementation {x['implementation']} vs {m['implementation']}")
    if x["eip1967"]["admin"] != m["eip1967_now"]["admin"] or x["eip1967"]["beacon"] != m["eip1967_now"]["beacon"]: d.append("admin/beacon slot")
    if (x.get("safe_owners") or None) != ((m.get("safe") or {}).get("owners")): d.append("safe owners")
    if x.get("safe_threshold") != (m.get("safe") or {}).get("threshold"): d.append("safe threshold")
    an, ai = (x["published_source"] or {}).get("name"), (x.get("implementation_source") or {}).get("name")
    mn, mi = m["sourcify"].get("name"), (m.get("implementation_sourcify") or {}).get("name")
    if an != mn or ai != mi: d.append(f"Sourcify names: author {an} -> {ai}; mine {mn} -> {mi}")
    err = [(k, v.get("error")) for k, v in (("address", x["published_source"] or {}), ("implementation", x.get("implementation_source") or {})) if v.get("error")]
    my404 = [(k, v.get("http")) for k, v in (("address", m["sourcify"]), ("implementation", m.get("implementation_sourcify") or {})) if v.get("http")]
    bad += bool(d)
    print(("DIFF" if d else "OK  "), a, "| notes published_code:", notes[a]["published_code"], "| mine:", mn, "->", mi, "| author's Sourcify errors:", err, "| my HTTP:", my404, "|", "; ".join(d))
print("rows with a difference:", bad)
print("author's share token:", {k: {kk: vv for kk, vv in v.items()} for k, v in au["share_tokens"].items()})
print("author's beneficiaries:", au["beneficiaries"])
