#!/usr/bin/env python3
"""C-27 re-check, step 7: the XLSX register of 96e64ff vs b2ff076, sheet by sheet, as multisets of rows (rank / # column ignored).
Run in the container with the two files mounted at /xl/old.xlsx and /xl/new.xlsx."""
from collections import Counter
import openpyxl
ADDR = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
o = openpyxl.load_workbook("/xl/old.xlsx", read_only=True, data_only=True)
n = openpyxl.load_workbook("/xl/new.xlsx", read_only=True, data_only=True)
print("sheets old:", o.sheetnames); print("sheets new:", n.sheetnames)
for name in n.sheetnames:
    if name not in o.sheetnames:
        print(name, ": new sheet"); continue
    ro = [tuple(r) for r in o[name].iter_rows(values_only=True)]
    rn = [tuple(r) for r in n[name].iter_rows(values_only=True)]
    # find a rank-like first column: integers 1..N in column 0
    def strip(rows):
        if sum(1 for r in rows if r and isinstance(r[0], (int, float)) and not isinstance(r[0], bool)) > 0.8 * len(rows):
            return [r[1:] for r in rows], True
        return rows, False
    so, f1 = strip(ro); sn, f2 = strip(rn)
    co, cn = Counter(so), Counter(sn)
    add = list((cn - co).elements()); rem = list((co - cn).elements())
    has = lambda r: any(isinstance(v, str) and ADDR in v.lower() for v in r)
    print(f"{name}: rows {len(ro)} -> {len(rn)} | first column dropped as rank: {f2} | added {len(add)} (with the address: {sum(map(has, add))}) | removed {len(rem)}")
    for r in (add + rem)[:8]:
        if not has(r):
            print("     ", "+" if r in add else "-", [v for v in r if v is not None][:9])
