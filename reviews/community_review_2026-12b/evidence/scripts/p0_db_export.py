#!/usr/bin/env python3
"""Д-17: сделки, по которым v0.2 посчитала цену WGNK до взлома (таблица сделок базы, 24 часа до начала атаки).

Без сети; нужен pandas (образ <python-image>):
    python p0_db_export.py <00_baseline_v0.2> <папка evidence>
Пишет p0_db_swaps_24h.csv.
"""
import sys

import pandas as pd

base, out = sys.argv[1], sys.argv[2]
sw = pd.read_parquet(f"{base}/data/raw/db/swaps.parquet")
sw["ts"] = pd.to_datetime(sw["block_time"], utc=True)
t0 = pd.Timestamp("2026-11-18 18:00:59", tz="UTC")                      # время блока 26 443 607 — начало атаки
w = sw[(sw["ts"] >= t0 - pd.Timedelta(hours=24)) & (sw["block_number"] < 26_443_607)]
w[["tx_hash", "block_number", "pool_id", "pool_version", "usd_value", "amount_wgnk"]].to_csv(f"{out}/p0_db_swaps_24h.csv", index=False)
print("swaps", len(w), "VWAP", w["usd_value"].astype(float).sum() / w["amount_wgnk"].astype(float).abs().sum())
print(w.groupby(["pool_version", "pool_id"]).agg(n=("tx_hash", "count"), usd=("usd_value", "sum")).to_string())
