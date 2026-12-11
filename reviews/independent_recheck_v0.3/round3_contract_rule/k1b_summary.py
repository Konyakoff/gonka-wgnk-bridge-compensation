#!/usr/bin/env python3
"""k1b: summary of k1_codes.json against registers/contract_payee_notes.csv and the register. Host python, no network."""
import csv, json, os, collections, gzip
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
j = json.load(open(f"{HERE}/k1_codes.json")); A = j["addr"]
notes = {r["payee_eth_address"]: r for r in csv.DictReader(open(f"{PKG}/registers/contract_payee_notes.csv"))}
bens = {r["beneficiary_eth_address"] for r in csv.DictReader(open(f"{PKG}/registers/contract_beneficiaries.csv"))}
reg = {r["payee_eth_address"]: r for r in csv.DictReader(open(f"{PKG}/registers/register_detailed.csv"))}
print("addresses read:", len(A), "| paid before the rule:", sum(v["paid_before"] for v in A.values()), "| recent block:", j["now_block"], "| snapshot block 26443612")
print("kind at the snapshot:", dict(collections.Counter(v["kind_snap"] for v in A.values())))
print("kind at the recent block:", dict(collections.Counter(v["kind_now"] for v in A.values())))
print("snapshot code identical on Tenderly and Blast:", sum(v["same_snap_two_nodes"] for v in A.values()), "of", len(A), "| recent code identical on both:", sum(v["same_now_two_nodes"] for v in A.values()))
cs = {a for a, v in A.items() if v["kind_snap"] == "contract"}; cn = {a for a, v in A.items() if v["kind_now"] == "contract"}
print("contracts at the snapshot:", len(cs), "| at the recent block:", len(cn), "| contract at one block only:", sorted(cs ^ cn))
print("contracts (either block) = addresses of the notes:", (cs | cn) == set(notes), "| in the notes but not a contract:", sorted(set(notes) - (cs | cn)), "| contract but not in the notes:", sorted((cs | cn) - set(notes)))
print("contracts among those paid before the rule:", len([a for a in cs | cn if A[a]["paid_before"]]), "| contract only as a beneficiary:", [a for a in cs | cn if not A[a]["paid_before"]])
ch = [(a, v["kind_snap"], v["kind_now"]) for a, v in A.items() if v["kind_snap"] != v["kind_now"]]
print("addresses whose kind differs between the two blocks:", len(ch), dict(collections.Counter((s, n) for _, s, n in ch)))
for a, s, n in ch:
    print("   ", a, s, "->", n, "| code now", A[a]["code_now"], "| nonce", A[a]["nonce_now"])
k7 = [a for a, v in A.items() if v["kind_now"] == "key7702"]
print("EIP-7702 delegated key addresses: at the snapshot", sum(v["kind_snap"] == "key7702" for v in A.values()), "| at the recent block", len(k7), "| delegates:", dict(collections.Counter(A[a]["code_now"][8:] for a in k7).most_common(8)))
keys0 = [a for a, v in A.items() if v["kind_now"] == "key" and v["nonce_now"] == 0]
print("plain key addresses:", sum(v["kind_now"] == "key" for v in A.values()), "| of them with no transaction sent (nonce 0):", len(keys0))
for a in sorted(bens):
    print("beneficiary", a, A[a]["kind_snap"], "->", A[a]["kind_now"], "nonce", A[a]["nonce_now"], "code now", A[a]["code_now"])
# register column payee_address_kind against my reads (recent block)
m = {"key": "key address", "key7702": "key address with EIP-7702 delegation"}
dif = []
for a, v in A.items():
    k = reg[a]["payee_address_kind"]
    if not k:
        continue
    exp_contract = v["kind_now"] == "contract"
    if exp_contract != k.startswith("contract") or (not exp_contract and m[v["kind_now"]] != k):
        dif.append((a, k, v["kind_now"]))
print("register payee_address_kind vs my read at the recent block: rows compared", sum(1 for a in A if reg[a]["payee_address_kind"]), "| differences:", len(dif), dif[:10])
pc = json.loads(gzip.decompress(open(f"{PKG}/data/raw/eth/payee_code.json.gz", "rb").read()))
pa = pc["addresses"]
d2 = [(a, pa[a]["code_bytes"], A[a]["len_now"]) for a in A if a in pa and pa[a]["code_bytes"] != A[a]["len_now"]]
print("author's payee_code.json.gz (block", pc["read_at_block"], "): addresses", len(pa), "| my addresses missing there:", [a for a in A if a not in pa], "| code size differs from mine:", d2)
kinds = collections.Counter(reg[a]["payee_address_kind"] for a in A if any(reg[a][f"{v}_paid"] == "True" for v in ("v1", "v2", "v3")))
print("kinds among rows paid now:", dict(kinds))
