#!/usr/bin/env python3
"""Пробный пересчёт для разбора второго ревью: копия опубликованной v0.2 с правками по тезисам.

Это НЕ версия 0.3 — только способ получить цифры «что изменится» тем же кодом, что считал реестр.

    python3 trial_prepare.py <00_baseline_v0.2> <новая папка-копия> [--t2] [--t3]

  --t2  добавить в сырые данные три транзакции с обменами Uniswap v4 без перевода WGNK (из ../t2_missing_txs.json.gz).
        Внутренние переводы ETH по ним записываются пустым списком: строк журнала у этих транзакций нет, на выплаты
        внутренние переводы не влияют; в v0.3 их нужно собрать так же, как остальные (ТЗ-15).
  --t3  правило «вход в позицию ликвидности через сервис-посредник»: отправитель транзакции платит деньги, WGNK у него не
        движется, NFT позиции в итоге у него — расход записывается ему; первый получатель его денег (сервис) стороной
        сделки не считается.
  --p0=ЧИСЛО  заменить цену WGNK до взлома в data/raw/meta.json (находка Д-17: цена с учётом пула Uniswap v4 WGNK/ETH).
Тезис 2.4 кодом не правится: цифры считает t4_budget.py по результату пересчёта.
После подготовки (в образе с pandas, без сети):
    python <копия>/tools/run_model.py --work <run> --baseline <00_baseline_v0.2>
"""
from __future__ import annotations

import gzip
import json
import shutil
import sys
from pathlib import Path

BASE, DST = Path(sys.argv[1]), Path(sys.argv[2])
FLAGS = set(sys.argv[3:])
EVID = Path(__file__).resolve().parents[1]

if DST.exists():
    shutil.rmtree(DST)
shutil.copytree(BASE, DST, ignore=shutil.ignore_patterns("presentations", "reviews"))
for p in DST.rglob("*"):
    p.chmod(0o755 if p.is_dir() else 0o644)


def jz(p: Path):
    return json.loads(gzip.decompress(p.read_bytes()))


def wz(p: Path, obj) -> None:
    p.write_bytes(gzip.compress(json.dumps(obj).encode(), mtime=0))


if "--t2" in FLAGS:
    eth = DST / "data/raw/eth"
    miss = jz(EVID / "t2_missing_txs.json.gz")
    txs, rcs, ints = jz(eth / "post_txs.json.gz"), jz(eth / "post_receipts.json.gz"), jz(eth / "post_internal.json.gz")
    bts, bmn = jz(eth / "block_ts.json.gz"), jz(eth / "block_miner.json.gz")
    for h, v in miss.items():
        t, r, b = v["tx"], v["receipt"], v["block"]
        txs[h] = {"from": t["from"].lower(), "to": (t["to"] or "").lower(), "value": t["value"], "blockNumber": t["blockNumber"],
                  "transactionIndex": t["transactionIndex"], "input": t["input"][:10], "nonce": t["nonce"]}
        rcs[h] = {"status": r["status"], "from": r["from"].lower(), "to": (r["to"] or "").lower(), "gasUsed": r["gasUsed"],
                  "effectiveGasPrice": r["effectiveGasPrice"],
                  "logs": [{"address": lg["address"].lower(), "topics": lg["topics"], "data": lg["data"], "logIndex": lg["logIndex"]} for lg in r["logs"]]}
        ints.setdefault(h, [])
        bts.setdefault(str(b["number"]), b["timestamp"])
        bmn.setdefault(str(b["number"]), b["miner"].lower())
    for name, obj in (("post_txs", txs), ("post_receipts", rcs), ("post_internal", ints), ("block_ts", bts), ("block_miner", bmn)):
        wz(eth / f"{name}.json.gz", obj)
    print(f"--t2: added {len(miss)} transactions → {len(txs)} in the raw set")

if "--t3" in FLAGS:
    p = DST / "code/gonka_research/exploit_model.py"
    s = p.read_text()
    anchor = "        cand = sorted(a for a in cand if a not in INFRA and a not in pool_addrs)   # v0.2: фиксированный порядок — пересчёт воспроизводим побитно\n"
    assert s.count(anchor) == 1
    patch = '''        # v0.3, проба (ТЗ-16): вход в позицию ликвидности через сервис-посредник. Отправитель транзакции платит деньги сервису,
        # WGNK у него не движется, с пулом он напрямую не рассчитывается, а NFT позиции в итоге у него: расход — его,
        # а первый получатель его денег (сервис) стороной сделки не является.
        if h in lp_tx:
            f0_ = (tx.get("from") or "").lower()
            nft_owner_, first_hops_ = {}, set()
            for lg in rc["logs"]:
                tp_ = lg["topics"]
                if tp_ and tp_[0] == TOPIC_TRANSFER and len(tp_) == 4 and lg["address"] in (NPM_V3, POSM_V4):
                    nft_owner_[(lg["address"], tp_[3])] = "0x" + tp_[2][-40:]
                if tp_ and tp_[0] == TOPIC_TRANSFER and len(tp_) == 3 and lg["address"] in MONEY and "0x" + tp_[1][-40:] == f0_:
                    first_hops_.add("0x" + tp_[2][-40:])
            if val:
                first_hops_.add((tx.get("to") or "").lower())
            vals_ = [v for v in tok[f0_].values() if abs(v) > 1e-9]
            if (f0_ not in cand and f0_ not in INFRA and f0_ not in pool_addrs and abs(dw.get(f0_, 0.0)) < DUST_WGNK
                    and abs(dm.get(f0_, 0.0)) >= 0.01 and vals_ and all(v < 0 for v in vals_) and f0_ in nft_owner_.values()):
                cand = sorted((set(cand) - first_hops_) | {f0_})
'''
    p.write_text(s.replace(anchor, anchor + patch))
    print("--t3: exploit_model.tx_deltas patched")
for fl in FLAGS:
    if fl.startswith("--p0="):
        mp = DST / "data/raw/meta.json"
        meta = json.loads(mp.read_text())
        old = meta["p0_vwap24h"]
        meta["p0_vwap24h"] = float(fl.split("=", 1)[1])
        mp.write_text(json.dumps(meta))
        print(f"--p0: {old} → {meta['p0_vwap24h']}")
print("trial copy:", DST)
