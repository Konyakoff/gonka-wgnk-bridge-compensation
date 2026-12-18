"""Три варианта компенсаций с отсечкой по официальному предупреждению Gonka (19.11.2026 00:24:07 UTC).

Окно А — от начала атаки до предупреждения (обязательство): формула без изменений.
Окно Б — после предупреждения до первой публикации правил, блок 26 476 573 (до v0.3 — до заморозки данных; право, не обязательство):
    net_Б = потрачено_Б − получено_Б (деньги за WGNK, включая операции LP и изменение позиций LP);
    net_Б ≤ 0 → вычитается целиком во всех вариантах (на взломе никто не зарабатывает);
    net_Б > 0 → в расчёт идёт φ · net_Б:  вариант 1 — φ = 0;  вариант 2 — φ = k (средний K(t) покупок владельца,
    взвешенный суммой покупки);  вариант 3 — φ = 1.
Дальше — как раньше: M = M_А + φ·M_Б по валютам; M > 0 → потерянные валюты возвращаются количеством,
GNK = честные WGNK; M ≤ 0 → GNK = max(0, честные + M / p₀).
"""

from __future__ import annotations

import json
import warnings
from collections import defaultdict

import pandas as pd

from .lite import Paths, save_json, save_parquet
from .exploit_const import (FREEZE_BLOCK, FREEZE_TS, GRADIENT, GRADIENT_ALT_0913, KEY_BLOCK, RESERVE_SNAP_BLOCK, RESERVE_SNAP_TS, SNAP_BLOCK, WARN_TS,
                            WINDOW_B_END_BLOCK, WINDOW_B_END_HASH, WINDOW_B_END_TS, ex_paths)
from .exploit_model import GAS, KIND_TOKENS, TOKEN_ALIAS, _eth_price, _load, balances, escrow_available, pool_legs

VARIANTS = ("v1", "v2", "v3")
ALL_V = list(VARIANTS) + ["v0_ignore_b", "v2_exp", "v2_ladder10", "v2_ladder0913"]
PAY = ("gnk", "usdt", "usdc", "dai", "eth")
DUST_USD = 0.01          # порог выплаты, USD


def gnk_listed(gnk, p0: float):
    """v0.4 (C-32): один порог выплаты для всего — 0,01 USD. GNK-часть (WGNK v2 или нативные GNK) идёт в выплату, если по цене до
    взлома p₀ она стоит не меньше 0,01 USD (до v0.3 порог GNK-части был 0,5 GNK — 0,07 USD, в семь раз выше порога для денег).
    Работает и для числа, и для столбца. Пороги «кто сторона сделки» (1 WGNK) и «получатель комиссии» (10 %) — другие правила."""
    return gnk * p0 >= DUST_USD


# ── Коэффициент K(t) ────────────────────────────────────────────────────────

def k_ladder(ts: float) -> float:
    """Основной градиент варианта 2: 1/2 → 1/4 → 1/8 → 0 (границы — в exploit.GRADIENT)."""
    if ts <= WARN_TS:
        return 1.0
    for until, k in GRADIENT:
        if ts <= until:
            return k
    return 0.0


def k_exp(ts: float) -> float:
    """Чувствительность: гладкая экспонента, полураспад 1 час, ноль через 24 часа."""
    if ts <= WARN_TS:
        return 1.0
    dt = ts - WARN_TS
    return 0.5 ** (dt / 3600) if dt <= 86400 else 0.0


def k_ladder_10(ts: float) -> float:
    """Чувствительность: лестница 50 / 25 / 10 % с теми же границами."""
    k = k_ladder(ts)
    return 0.10 if k == 0.125 else k


def k_ladder_0913(ts: float) -> float:
    """Чувствительность: границы «1 час / официальное „средства возвращены“ 09:13:37 / сутки»."""
    if ts <= WARN_TS:
        return 1.0
    for until, k in GRADIENT_ALT_0913:
        if ts <= until:
            return k
    return 0.0


SCHEMES = {"ladder": k_ladder, "exp": k_exp, "ladder10": k_ladder_10, "ladder0913": k_ladder_0913}


# ── Категории окна А ────────────────────────────────────────────────────────

def category_a(r: dict) -> str:
    if r["is_hacker"]:
        return "hacker"
    had = r["b0_wallet"] + r["b0_pending_burn"] > 1e-6
    lp = r["lp_w_before"] + r["lp_u_before"] > 1e-6 or r["a_lp_usd"] > 0.01
    bought, sold = r["a_w_in"] > 1e-9 and r["a_usd_out"] > 0.005, r["a_w_out"] > 1e-9 and r["a_usd_in"] > 0.005
    if lp:
        return "lp"
    if had:
        return "holder" if not bought and not sold else ("holder_sold" if sold and not bought else "holder_traded")
    if not bought and not sold:
        return "b_only" if r["b_usd_out"] + r["b_usd_in"] > 0.01 else "transfers"
    if bought and not sold:
        return "buyer"
    return "trader_loss" if r["net_a_usd"] > 0.005 else "trader_profit"


# ── Расчёт ──────────────────────────────────────────────────────────────────

CONTRACT_DECISIONS = ("pay_contract", "pay_beneficiaries", "not_paid")
POOL_REASONS = ("pool_shares", "ledger_pool_shares")          # причины, при которых получатель — поставщик ликвидности


def contract_rule(vt: pd.DataFrame, notes: pd.DataFrame, bens: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Контракты среди получателей (v0.3: C-21; v0.4: C-22 — правило «держатель по реестру»). Сумма владельца-контракта
    считается как у всех; правило меняет только адресата.

    registers/contract_payee_notes.csv (ведётся руками, с доказательствами) даёт каждому контракту решение:
      pay_contract      — токен возвращается на адрес, где лежал на снимке: кошелёк (wallet) или любой другой контракт
                          (holder_of_record). Это правило по умолчанию;
      pay_beneficiaries — исключение: опубликованный код показывает, что токен, присланный на адрес, не достанется никому,
                          и сумма делится по собственному учёту контракта — доли из registers/contract_beneficiaries.csv:
                          чистая позиция в пуле (ledger_pool_shares), заявки (ledger_offers), счета (ledger_accounts),
                          держатели обёрнутого токена моста в другой сети (wrapped_token_holders). Столбец scope: all —
                          получатель несёт свою долю во всех валютах строки; wgnk — только в GNK-части (деньги строки моста
                          ему не идут).
                          v0.4 (C-30): причины money_payer («деньги возвращаются на адрес, с которого ушли», пункт 6 правила)
                          больше нет. Сделка принадлежит адресу, получившему WGNK, — контракту, как любому другому адресу;
                          контракт без WGNK на снимке получает свою сумму на свой адрес (pay_contract);
                          Неразделённый остаток (держатель без адреса в Ethereum, контракт в другой сети, служебные доли)
                          не выпускается; он перечислен в registers/contract_amounts_not_issued.csv;
      not_paid          — в v0.4 не используется (в v0.3 — 17 контрактов); оставлено для совместимости.
    Возвращает таблицу владельцев после правила и таблицу «что стало с суммой каждого контракта». Результат получателя
    по его собственным сделкам с суммой контракта не сальдируется; если у получателя есть прибыль, которую пришлось бы
    вычесть, расчёт останавливается — такое решение нужно принять явно."""
    vt = vt.copy()
    vt["contract_decision"], vt["via_contract_wgnk"] = "", 0.0
    if notes is None or not len(notes):
        return vt, pd.DataFrame()
    if not set(notes["decision"]) <= set(CONTRACT_DECISIONS) or notes["payee_eth_address"].duplicated().any():
        raise ValueError("contract_payee_notes.csv: unknown decision or an address listed twice")
    if (notes["reason"] == "money_payer").any():
        raise ValueError("contract_payee_notes.csv: the reason money_payer is not used since v0.4 - a trade belongs to the address that received the WGNK")
    pay_cols = [f"{v}_pay_{k}" for v in ALL_V for k in PAY]
    idx = {e: i for i, e in zip(vt.index, vt["entity"])}
    grp = {c: g for c, g in bens.groupby("contract_eth_address")} if bens is not None and len(bens) else {}
    log, new_rows = [], []
    for n in notes.itertuples(index=False):
        c, dec = n.payee_eth_address, n.decision
        if (dec == "pay_beneficiaries") != (c in grp):
            raise ValueError(f"{c}: contract_beneficiaries.csv must list beneficiaries exactly for the decision pay_beneficiaries")
        if c not in idx:                                   # контракт стоит в таблице только как получатель доли другого контракта
            continue
        i = idx[c]
        if vt.at[i, "addresses"] != c or vt.at[i, "is_hacker"]:
            raise ValueError(f"{c}: a contract with a decision must be a single-address owner")
        own = {col: float(vt.at[i, col]) for col in pay_cols}
        rec = {"contract": c, "decision": dec, "reason": n.reason, "honest_wgnk": float(vt.at[i, "honest_wgnk"]),
               **{f"{v}_{k}": own[f"{v}_pay_{k}"] for v in VARIANTS for k in PAY}, "paid_to": c if dec == "pay_contract" else ""}
        vt.at[i, "contract_decision"] = dec
        if dec != "pay_contract":
            for col in pay_cols:
                vt.at[i, col] = 0.0
        if dec == "pay_beneficiaries":
            to = []
            for b in grp[c].itertuples(index=False):
                share = int(b.share_numerator) / int(b.share_denominator)
                a = b.beneficiary_eth_address
                wgnk_only = str(getattr(b, "scope", "all")) == "wgnk"            # v0.4: получатель несёт долю только в GNK-части
                cols_b = [col for col in pay_cols if not wgnk_only or col.endswith("_pay_gnk")]
                if a in idx:
                    j = idx[a]
                    if vt.at[j, "addresses"] != a or vt.at[j, "is_hacker"] or min(float(vt.at[j, f"{v}_m_usd"]) for v in VARIANTS) < -0.005:
                        raise ValueError(f"{a}: a beneficiary of {c} is an owner of several addresses, the attacker, or has a gain to deduct")
                    for col in cols_b:
                        vt.at[j, col] += own[col] * share
                    vt.at[j, "via_contract_wgnk"] += rec["honest_wgnk"] * share
                    if not bool(vt.at[j, "has_b"]) and not wgnk_only:   # своих сделок после предупреждения нет: доля φ — та, что у контракта (если получатель несёт и деньги строки)
                        for v in ALL_V:
                            vt.at[j, f"{v}_phi"] = float(vt.at[i, f"{v}_phi"])
                    if vt.at[j, "category"] == "transfers":
                        vt.at[j, "category"] = "lp" if n.reason in POOL_REASONS else "holder"
                else:                                      # адреса ещё нет среди владельцев: строка только с долей контракта
                    r = {k_: (0.0 if isinstance(v_, float) else v_) for k_, v_ in vt.loc[i].to_dict().items()}
                    r.update({"entity": a, "addresses": a, "category": "lp" if n.reason in POOL_REASONS else vt.at[i, "category"], "has_b": False,
                              "contract_decision": "", "via_contract_wgnk": rec["honest_wgnk"] * share,
                              "b_first_ts": None, "b_last_ts": None, **{f"{v}_phi": 1.0 if wgnk_only else float(vt.at[i, f"{v}_phi"]) for v in ALL_V},
                              **{col: own[col] * share for col in cols_b}})
                    new_rows.append(r)
                to.append(a)
            rec["paid_to"] = ";".join(to)
            total = sum(int(b.share_numerator) / int(b.share_denominator) for b in grp[c].itertuples(index=False))
            total_money = sum(int(b.share_numerator) / int(b.share_denominator) for b in grp[c].itertuples(index=False) if str(getattr(b, "scope", "all")) != "wgnk")
            if total > 1 + 1e-12:
                raise ValueError(f"{c}: the shares of the beneficiaries add up to more than one")
            rec.update({f"{v}_unassigned_{k}": own[f"{v}_pay_{k}"] * (1 - (total if k == "gnk" else total_money)) for v in VARIANTS for k in PAY})
        log.append(rec)
    if new_rows:
        with warnings.catch_warnings():                        # pandas предупреждает о пустых (None) полях новой строки — это ожидаемо
            warnings.simplefilter("ignore", FutureWarning)
            vt = pd.concat([vt, pd.DataFrame(new_rows)], ignore_index=True)
    # контракт-кошелёк, который стоит в таблице только как получатель суммы другого контракта, тоже несёт своё решение
    own_dec = dict(zip(notes["payee_eth_address"], notes["decision"]))
    blank = (vt["contract_decision"] == "") & vt["entity"].isin([a for a, d_ in own_dec.items() if d_ == "pay_contract"])
    vt.loc[blank, "contract_decision"] = "pay_contract"
    return vt, pd.DataFrame(log)


def _finalize(t: pd.DataFrame, p0: float, eth_usd: float) -> pd.DataFrame:
    """Деньги в USD, признак «выплачивается» и стоимость выплаты по каждому варианту."""
    t = t.copy()                                               # таблица собрана построчно: копия убирает фрагментацию
    for v in ALL_V:
        t[f"{v}_money_usd"] = t[f"{v}_pay_usdt"] + t[f"{v}_pay_usdc"] + t[f"{v}_pay_dai"] + t[f"{v}_pay_eth"] * eth_usd
        t[f"{v}_paid"] = (~t["is_hacker"]) & (gnk_listed(t[f"{v}_pay_gnk"], p0) | (t[f"{v}_money_usd"] > DUST_USD))
        t[f"{v}_value_usd"] = t[f"{v}_pay_gnk"] * p0 + t[f"{v}_money_usd"]
    t["differs"] = ((t["v1_value_usd"] - t["v3_value_usd"]).abs() > 0.01) | ((t["v1_value_usd"] - t["v2_value_usd"]).abs() > 0.01)
    return t


def compute(paths: Paths, apply_contract_rule: bool = True) -> dict:
    ex = ex_paths(paths)
    d = _load(ex)
    meta, p0 = d["meta"], d["p0"]
    t1_block = int(meta["t1_block"])
    if int(meta["s_end_block"]) != WINDOW_B_END_BLOCK:
        raise ValueError(f"the data set ends at block {meta['s_end_block']}, window B ends at block {WINDOW_B_END_BLOCK}: run tools/collect_window_b_end.py")
    part = pd.read_parquet(ex.model / "parquet" / "participants.parquet")
    deltas = pd.read_parquet(ex.model / "parquet" / "tx_deltas.parquet")
    pos = pd.read_parquet(ex.model / "parquet" / "lp_positions.parquet")
    ret = json.loads((ex.raw / "return.json").read_text())
    px_snap = _eth_price(d, SNAP_BLOCK)

    # Время блока: точное (ex_blocks); запасной вариант — 12 с на блок от границы T₁.
    deltas["ts"] = deltas.apply(lambda r: r["ts"] if pd.notna(r.get("ts")) else WARN_TS + (r["block"] - t1_block) * 12, axis=1).astype(float)
    deltas["win"] = deltas["block"].map(lambda b: "A" if b <= t1_block else "B")
    ts_mismatch = int(((deltas["win"] == "A") & (deltas["ts"] > WARN_TS)).sum() + ((deltas["win"] == "B") & (deltas["ts"] <= WARN_TS)).sum())
    for name, fn in SCHEMES.items():
        deltas[f"k_{name}"] = deltas["ts"].map(fn)

    # Коэффициент для потерь позиций LP в окне Б: K, взвешенный объёмом сделок пулов во времени.
    sw = d["swaps"]
    sw = sw[sw["block_number"] > t1_block].copy()
    sw["ts"] = pd.to_datetime(sw["block_time"], utc=True).astype("int64") // 10 ** 9
    sw["usd"] = sw["usd_value"].astype(float)
    # v0.2: вес считается по сделкам всех пулов WGNK после предупреждения — v3 и v4 (в таблице из базы был один пул v4 из 25).
    bts_ = d.get("block_ts") or {}
    lr = pd.DataFrame([r for r in pool_legs(d)["_rows"] if r["block"] > t1_block])
    if len(lr):
        lr["ts"] = lr["block"].map(lambda b_: float(bts_.get(str(b_)) or WARN_TS + (b_ - t1_block) * 12))
        k_pool = {name: float((lr["ts"].map(fn) * lr["usd"]).sum() / lr["usd"].sum()) if lr["usd"].sum() else 0.0 for name, fn in SCHEMES.items()}
    else:
        k_pool = {name: 0.0 for name in SCHEMES}

    qty = {w: defaultdict(lambda: defaultdict(float)) for w in "AB"}
    usd = {w: defaultdict(lambda: defaultdict(float)) for w in "AB"}
    ausd = {w: defaultdict(lambda: defaultdict(float)) for w in "AB"}     # то же по отдельным адресам — для раздела выплаты в группе
    wk = {name: defaultdict(float) for name in SCHEMES}
    wsum = defaultdict(float)
    st = defaultdict(lambda: defaultdict(float))
    for r in deltas.itertuples(index=False):
        e, w = r.entity, r.win
        out_i = 0.0
        for t, v in json.loads(r.tokens or "{}").items():
            k = TOKEN_ALIAS.get(t)
            if not k:
                continue
            u = -v * (r.eth_usd if k == "ETH" else 1.0)
            qty[w][e][k] += -v
            usd[w][e][k] += u
            ausd[w][r.address][k] += u
            if u > 0:
                out_i += u
        if w == "B" and out_i > 0:
            wsum[e] += out_i
            for name in SCHEMES:
                wk[name][e] += getattr(r, f"k_{name}") * out_i
        pre = w.lower()
        if r.is_lp_tx:
            st[e][f"{pre}_lp_usd"] += abs(r.d_usd)
        elif abs(r.d_usd) >= 0.01:
            if r.d_wgnk > 0:
                st[e][f"{pre}_w_in"] += r.d_wgnk
            elif r.d_wgnk < 0:
                st[e][f"{pre}_w_out"] += -r.d_wgnk
            if r.d_usd < 0:
                st[e][f"{pre}_usd_out"] += -r.d_usd
            else:
                st[e][f"{pre}_usd_in"] += r.d_usd
        st[e][f"{pre}_n_tx"] += 1
        if getattr(r, "via_third_party", None):
            st[e][f"{pre}_via_usd"] += -r.d_usd
        if w == "B":
            st[e]["b_first_ts"] = min(st[e].get("b_first_ts") or r.ts, r.ts)
            st[e]["b_last_ts"] = max(st[e].get("b_last_ts") or r.ts, r.ts)

    # Позиции LP: до взлома → T₁ — окно А; T₁ → конец окна Б (T₂) — окно Б.
    lp_state = defaultdict(lambda: defaultdict(float))
    for r in pos.itertuples(index=False):
        k = TOKEN_ALIAS.get(r.money_token)
        if not r.entity or not k:
            continue
        amt, u = float(r.money_amount), float(r.money_amount) * (px_snap if k == "ETH" else 1.0)
        lp_state[r.entity][f"u_{r.state}"] += u
        lp_state[r.entity][f"w_{r.state}"] += float(r.wgnk)
        for w, sgn in {"snap": (("A", 1),), "t1": (("A", -1), ("B", 1)), "end": (("B", -1),)}[r.state]:
            qty[w][r.entity][k] += sgn * amt
            usd[w][r.entity][k] += sgn * u
            ausd[w][(r.owner or "").lower()][k] += sgn * u
    for e, s_ in lp_state.items():
        drain = s_["u_t1"] - s_["u_end"]
        if drain > 0:
            wsum[e] += drain
            for name in SCHEMES:
                wk[name][e] += k_pool[name] * drain

    def payout(row, phi: float) -> dict:
        e = row["entity"]
        out = {f"pay_{t}": 0.0 for t in PAY}
        out["m_usd"] = 0.0
        if row["is_hacker"]:
            return out
        q = {t: qty["A"][e][t] + phi * qty["B"][e][t] for t in KIND_TOKENS}
        u = {t: usd["A"][e][t] + phi * usd["B"][e][t] for t in KIND_TOKENS}
        m = sum(u.values())
        out["m_usd"] = m
        honest = row["honest_wgnk"] - row["g_credited"]
        if m > 0.005:
            pos_usd = sum(v for v in u.values() if v > 0)
            f = m / pos_usd if pos_usd > 0 else 0.0
            for t in KIND_TOKENS:
                if u[t] > 0:
                    out[f"pay_{t.lower()}"] = q[t] * f
            out["pay_gnk"] = max(0.0, honest)
        else:
            out["pay_gnk"] = max(0.0, honest + m / p0)
        return out

    rows = []
    known = set(part["entity"])
    for _, row in part.iterrows():
        e = row["entity"]
        net_a, net_b = sum(usd["A"][e].values()), sum(usd["B"][e].values())
        keff = {name: (wk[name][e] / wsum[e] if wsum[e] > 0 else 0.0) for name in SCHEMES}
        phi = {"v1": 0.0 if net_b > 0 else 1.0, "v2": keff["ladder"] if net_b > 0 else 1.0, "v3": 1.0,
               "v0_ignore_b": 0.0, "v2_exp": keff["exp"] if net_b > 0 else 1.0, "v2_ladder10": keff["ladder10"] if net_b > 0 else 1.0,
               "v2_ladder0913": keff["ladder0913"] if net_b > 0 else 1.0}
        r = {"entity": e, "addresses": row["addresses"], "is_hacker": bool(row["is_hacker"]),
             "b0_wallet": row["b0_wallet"], "b0_pending_burn": row["b0_pending_burn"], "lp_w_before": row["lp_w_before"],
             "lp_u_before": lp_state[e]["u_snap"], "lp_u_t1": lp_state[e]["u_t1"], "lp_u_end": lp_state[e]["u_end"],
             "honest_wgnk": row["honest_wgnk"], "g_credited": row["g_credited"], "g_upgrade": float(row.get("g_upgrade", 0.0) or 0.0),
             "wgnk_end_wallet": row["wgnk_end_wallet"],
             "burn_pending_post": row["burn_pending_post"],
             "net_a_usd": net_a, "net_b_usd": net_b, "k_eff": keff["ladder"], "k_eff_exp": keff["exp"], "k_eff_ladder10": keff["ladder10"],
             **{k: float(st[e].get(k, 0.0)) for k in ("a_w_in", "a_usd_out", "a_w_out", "a_usd_in", "a_lp_usd", "a_n_tx",
                                                      "b_w_in", "b_usd_out", "b_w_out", "b_usd_in", "b_lp_usd", "b_n_tx", "a_via_usd", "b_via_usd")},
             "b_first_ts": st[e].get("b_first_ts"), "b_last_ts": st[e].get("b_last_ts")}
        r["has_b"] = bool(r["b_n_tx"] > 0 or abs(lp_state[e]["u_t1"] - lp_state[e]["u_end"]) > DUST_USD)
        r["category"] = category_a(r)
        for v, ph in phi.items():
            po = payout(row, ph)
            r[f"{v}_phi"] = ph
            for k, val in po.items():
                r[f"{v}_{k}"] = val
        # Вариант 1 ≤ 2 ≤ 3 по каждой валюте: зачёт валют «в плюсе» идёт по курсу ETH на день сделки, и без этого у владельца
        # с мелкой выручкой в ETH после предупреждения вариант 3 мог дать на доли цента меньше ETH, чем вариант 1.
        for lo, hi in (("v1", "v2"), ("v2", "v3")):
            for k in PAY:
                r[f"{hi}_pay_{k}"] = max(r[f"{hi}_pay_{k}"], r[f"{lo}_pay_{k}"])
        rows.append(r)
    missing = sorted(set(deltas["entity"]) - known)
    vt = pd.DataFrame(rows)

    eth_usd = ret["eth_usd_now"]
    # v0.3 (C-21): контракты среди получателей. vt0 — владельцы, как их посчитала формула (по ней идут сверки формулы);
    # дальше в расчёт идёт таблица после правила: выплата контракта остаётся ему, уходит адресам за ним или не производится.
    vt0 = _finalize(vt.copy(), p0, eth_usd)
    dec_dir = ex.raw / "decisions"
    use = apply_contract_rule and (dec_dir / "contract_payee_notes.csv").exists()
    notes = pd.read_csv(dec_dir / "contract_payee_notes.csv") if use else None
    bens = pd.read_csv(dec_dir / "contract_beneficiaries.csv", dtype=str) if use and (dec_dir / "contract_beneficiaries.csv").exists() else None
    vt, crule = contract_rule(vt, notes, bens)
    save_parquet(crule if len(crule) else pd.DataFrame({"contract": []}), ex.model / "parquet" / "contract_rule.parquet")
    vt = _finalize(vt, p0, eth_usd)
    vt = vt.sort_values(["v3_value_usd", "entity"], ascending=[False, True]).reset_index(drop=True)   # equal values: by address, so the order of rows does not depend on the run
    save_parquet(vt, ex.model / "parquet" / "variants.parquet")
    save_parquet(deltas, ex.model / "parquet" / "tx_deltas_windows.parquet")

    # Получатели по адресам. У владельца из нескольких адресов выплата делится по тому, где возникло право: GNK — адресу,
    # который держал WGNK до взлома; деньги — адресу, который их платил. Раньше вся выплата группы шла на «первый по алфавиту»
    # адрес (в 7 группах это был не тот адрес, что держал WGNK). Итог по владельцу не меняется.
    b0 = balances(d["tr"], SNAP_BLOCK)
    base = json.loads((ex.model / "ex_model.json").read_text())
    pend_by = defaultdict(float)
    for x in base.get("pending_pre") or []:
        if x.get("eth_owner"):
            pend_by[x["eth_owner"].lower()] += float(x["amount_gnk"])
    lpw_by = defaultdict(float)
    for r in pos[pos["state"] == "snap"].itertuples(index=False):
        lpw_by[(r.owner or "").lower()] += float(r.wgnk)
    def payees_of(owners: pd.DataFrame) -> pd.DataFrame:
        pay_rows = []
        for _, r in owners.iterrows():
            ad = r["addresses"].split(";")
            if len(ad) == 1 or r["is_hacker"]:
                pay_rows.append({**r.to_dict(), "owner": r["entity"], "group_size": len(ad)})
                continue
            hon = {a: float(b0.get(a, 0.0)) + pend_by[a] + lpw_by[a] for a in ad}
            parts = {a: {"owner": r["entity"], "group_size": len(ad), "entity": a, "b0_wallet": float(b0.get(a, 0.0)), "b0_pending_burn": pend_by[a],
                         "lp_w_before": lpw_by[a], "honest_wgnk": hon[a]} for a in ad}
            for v in ALL_V:
                ph = r[f"{v}_phi"]
                out = {a: {t: ausd["A"][a][t] + ph * ausd["B"][a][t] for t in KIND_TOKENS} for a in ad}
                for k in PAY:
                    amount = float(r[f"{v}_pay_{k}"])
                    if k == "gnk":
                        w = {a: max(0.0, hon[a]) for a in ad}
                    else:
                        w = {a: max(0.0, out[a][k.upper()]) for a in ad}
                        if sum(w.values()) <= 0:
                            w = {a: max(0.0, sum(out[a].values())) for a in ad}
                    if sum(w.values()) <= 0:
                        w = {a: 1.0 if a == r["entity"] else 0.0 for a in ad}
                    tw_ = sum(w.values())
                    for a in ad:
                        parts[a][f"{v}_pay_{k}"] = amount * w[a] / tw_
                # Мелкие остатки (меньше порога выплаты) переносятся на главный адрес группы, чтобы итог сошёлся.
                val = {a: parts[a][f"{v}_pay_gnk"] * p0 + sum(parts[a][f"{v}_pay_{k}"] * (eth_usd if k == "eth" else 1.0) for k in PAY if k != "gnk") for a in ad}
                top = max(val, key=val.get)
                for a in ad:
                    money = sum(parts[a][f"{v}_pay_{k}"] * (eth_usd if k == "eth" else 1.0) for k in PAY if k != "gnk")
                    if a != top and not gnk_listed(parts[a][f"{v}_pay_gnk"], p0) and money <= DUST_USD:
                        for k in PAY:
                            parts[top][f"{v}_pay_{k}"] += parts[a][f"{v}_pay_{k}"]
                            parts[a][f"{v}_pay_{k}"] = 0.0
            keep = {k: r[k] for k in r.index if k not in parts[ad[0]] and not any(k.startswith(f"{v}_pay_") or k in (f"{v}_money_usd", f"{v}_paid", f"{v}_value_usd") for v in ALL_V)}
            pay_rows += [{**keep, **x} for x in parts.values()]
        return _finalize(pd.DataFrame(pay_rows), p0, eth_usd)

    pt = payees_of(vt).sort_values(["v3_value_usd", "entity"], ascending=[False, True]).reset_index(drop=True)
    save_parquet(pt, ex.model / "parquet" / "payees.parquet")
    # получатели до правила о контрактах: по ним считается цена правила «один адрес — один человек» (самопроверка)
    pt0 = payees_of(vt0).sort_values(["v3_value_usd", "entity"], ascending=[False, True]).reset_index(drop=True)
    save_parquet(pt0, ex.model / "parquet" / "payees_before_contract_rule.parquet")

    # Заявки GNK → WGNK «в пути»: GNK заперты в мосте, WGNK не выпущены. Возвращаются отправителю в сети Gonka во всех вариантах.
    flight = bridge_in_flight(ex, d)
    save_parquet(flight, ex.model / "parquet" / "bridge_in_flight.parquet")
    fl = flight.groupby("gonka_sender")["gnk"].sum() if len(flight) else pd.Series(dtype=float)
    fl = fl[gnk_listed(fl, p0)]              # v0.4 (C-32): тот же порог 0,01 USD по цене до взлома, на отправителя
    in_flight = {"requests": int(len(flight)), "senders": int(flight["gonka_sender"].nunique()) if len(flight) else 0,
                 "gnk_all": float(flight["gnk"].sum()) if len(flight) else 0.0, "recipients": int(len(fl)), "gnk": float(fl.sum()),
                 "after_attack_gnk": float(flight.loc[flight["after_attack"], "gnk"].sum()) if len(flight) else 0.0}
    escrow_gnk = escrow_available(d)        # v0.4 (C-29): за вычетом выплаченного мостом по записям, завершённым при обновлении v0.2.17

    # v0.4: снимок резерва моста — конец блока RESERVE_SNAP_BLOCK; в сырых данных он обязан совпасть с резервом, который берёт бюджет
    res_ = d["forensics"]["reserves"]
    res_snap, res_used = res_.get(str(RESERVE_SNAP_BLOCK)), (res_.get(str(KEY_BLOCK - 1)) or res_.get(str(KEY_BLOCK)))
    if res_snap is None or (res_snap["usdt"], res_snap["usdc"]) != (res_used["usdt"], res_used["usdc"]):
        raise ValueError(f"the bridge reserve at the snapshot block {RESERVE_SNAP_BLOCK} is missing from forensics.json or differs from the reserve of the budget")
    summ = {"p0": p0, "p0_detail": d["p0_detail"], "eth_usd_now": eth_usd, "t0_block": KEY_BLOCK, "snap_block": SNAP_BLOCK, "t1_block": t1_block, "t1_ts": WARN_TS,
            "reserve_snap_block": RESERVE_SNAP_BLOCK, "reserve_snap_ts": RESERVE_SNAP_TS,
            "t2_block": meta["s_end_block"], "t2_ts": WINDOW_B_END_TS, "t2_hash": WINDOW_B_END_HASH,
            "first_collection_block": FREEZE_BLOCK, "first_collection_ts": FREEZE_TS,      # заморозка данных 23.11.2026 04:30:00 UTC: до v0.3 — конец окна Б
            "k_pool": k_pool, "ts_mismatch_rows": ts_mismatch,
            "entities_missing_in_base": missing,
            "gradient": [{"until_ts": int(min(u, WINDOW_B_END_TS)), "k": k} for u, k in GRADIENT],
            "windows": windows_stats(deltas, sw, d["swaps"], t1_block),
            "variants": {v: settle(pt, v, ret, d["forensics"], p0, escrow_gnk, in_flight["gnk"], in_flight["recipients"]) for v in ALL_V},
            "payout_threshold_usd": DUST_USD, "bridge_in_flight": in_flight, "escrow_gnk_now": escrow_gnk, "bridge_upgrade": base.get("bridge_upgrade"),
            "categories": cat_table(pt, p0), "checks": {**checks(vt0, p0, d, ret), **split_checks(vt, pt)},
            "contract_rule": contract_summary(crule, vt0, vt),
            "before_contract_rule": {v: {k_: x_[k_] for k_ in ("recipients", "cost_usd")}
                                     for v in VARIANTS for x_ in [settle(pt0, v, ret, d["forensics"], p0, escrow_gnk, in_flight["gnk"], in_flight["recipients"])]},
            "counts": {"owners": int(len(vt)), "owners_paid_v3": int(vt["v3_paid"].sum()), "payees": int((pt["v1_paid"] | pt["v2_paid"] | pt["v3_paid"]).sum()),
                       "groups": int((vt["addresses"].str.contains(";") & ~vt["is_hacker"]).sum()),
                       "differs": int((pt["differs"] & pt["v3_paid"]).sum()),
                       "same": int((pt["v3_paid"] & ~pt["differs"]).sum()), "has_b": int(vt["has_b"].sum())}}
    save_json(summ, ex.model / "comp3.json")
    return summ


def windows_stats(deltas: pd.DataFrame, sw_b: pd.DataFrame, swaps: pd.DataFrame, t1_block: int) -> dict:
    sa = swaps[(swaps["block_number"] >= KEY_BLOCK) & (swaps["block_number"] <= t1_block)]
    out = {"A": {"swaps": int(len(sa)), "usd": float(sa["usd_value"].astype(float).sum()), "txs": int(deltas.loc[deltas["win"] == "A", "tx_hash"].nunique()),
                 "entities": int(deltas.loc[deltas["win"] == "A", "entity"].nunique())},
           "B": {"swaps": int(len(sw_b)), "usd": float(sw_b["usd"].sum()), "txs": int(deltas.loc[deltas["win"] == "B", "tx_hash"].nunique()),
                 "entities": int(deltas.loc[deltas["win"] == "B", "entity"].nunique())}}
    steps, lo = [], WARN_TS
    for until, k in GRADIENT:
        hi = min(until, WINDOW_B_END_TS)
        x = sw_b[(sw_b["ts"] > lo) & (sw_b["ts"] <= hi)]
        dd = deltas[(deltas["ts"] > lo) & (deltas["ts"] <= hi) & (deltas["win"] == "B")]
        steps.append({"from_ts": int(lo), "to_ts": int(hi), "k": k, "swaps": int(len(x)), "usd": float(x["usd"].sum()),
                      "entities": int(dd["entity"].nunique())})
        lo = hi
    out["B_steps"] = steps
    return out


def split_checks(vt: pd.DataFrame, pt: pd.DataFrame) -> dict:
    """Раздел выплаты по адресам не меняет итогов владельца: суммы по адресам группы = сумме владельца."""
    out = {}
    for v in VARIANTS:
        for k in PAY:
            a = vt.loc[~vt["is_hacker"]].set_index("entity")[f"{v}_pay_{k}"]
            b = pt.loc[~pt["is_hacker"]].groupby("owner")[f"{v}_pay_{k}"].sum().reindex(a.index).fillna(0.0)
            out[f"split_{v}_{k}_max_diff"] = float((a - b).abs().max())
    return {"payee_split_max_diff": max(out.values()), "payee_rows": int(len(pt))}


def bridge_in_flight(ex: Paths, d: dict) -> pd.DataFrame:
    """Успешные заявки MsgRequestBridgeMint, по которым WGNK так и не выпущен: GNK отправителя заперты в залоге моста.

    v0.2 (ТЗ-4): заявка сопоставляется с выпуском WGNK по идентификатору заявки моста (он есть и в событии заявки в сети
    Gonka, и в событии выпуска в Ethereum), а не по паре «адрес + сумма». Прежний способ давал верные суммы по отправителям,
    но при нескольких одинаковых заявках одного отправителя мог назвать «зависшей» не ту (замечание сообщества, п. 1.7).
    Если файла идентификаторов нет — прежний способ (столбец match показывает, каким способом получена строка).
    """
    cols = ["gonka_sender", "eth_destination", "gnk", "gonka_height", "time_utc", "gonka_tx", "after_attack", "request_id", "match"]
    p = ex.raw / "db" / "bridge_requests_status.parquet"
    if not p.exists():
        return pd.DataFrame(columns=cols)
    rq = pd.read_parquet(p)
    rq = rq[rq["success"]].sort_values("height")
    m = d["bridge"][d["bridge"]["kind"] == "mint"]
    ids_p = ex.raw / "gonka" / "bridge_request_ids.json"
    ids = json.loads(ids_p.read_text()) if ids_p.exists() else {}
    row = lambda q, rid, how: {"gonka_sender": q.signer, "eth_destination": (q.dest or "").lower(), "gnk": float(q.gnk), "gonka_height": int(q.height),
                               "time_utc": str(q.block_time), "gonka_tx": q.tx_hash, "after_attack": pd.Timestamp(q.block_time).timestamp() >= 1_795_024_859,
                               "request_id": rid, "match": how}
    rid_of = {h.lower(): (v or {}).get("request_id") for h, v in ids.items()}
    if ids and all(rid_of.get(str(q.tx_hash).lower()) for q in rq.itertuples()):
        minted = set(m["request_id"].dropna().str.lower())
        # Полный список событий выпуска с момента развёртывания контракта (в таблице из базы нет двух первых выпусков 28.05.2026).
        mp = ex.raw / "eth" / "wgnk_mint_events.json"
        if mp.exists():
            minted |= {x["topics"][2].lower() for x in json.loads(mp.read_text())["logs"] if len(x.get("topics") or []) > 2}
        rows = [row(q, rid_of[str(q.tx_hash).lower()], "request_id") for q in rq.itertuples() if rid_of[str(q.tx_hash).lower()].lower() not in minted]
        return pd.DataFrame(rows, columns=cols)
    free = defaultdict(list)
    for i, r in m.iterrows():
        free[r["recipient"].lower()].append([i, float(r["amount_wgnk"])])
    rows = []
    for q in rq.itertuples():
        dest = (q.dest or "").lower()
        hit = next((x for x in free[dest] if abs(x[1] - float(q.gnk)) < 1e-6), None)
        if hit:
            free[dest].remove(hit)
        else:
            rows.append(row(q, rid_of.get(str(q.tx_hash).lower()), "address+amount"))
    return pd.DataFrame(rows, columns=cols)


def open_pending(pend: pd.Series, delivered: pd.Series | float = 0.0) -> pd.Series:
    """v0.4 (C-29): сжигания до взлома, по которым мост GNK так и не выдал, — то, что реестр возвращает нативными GNK.
    Сжигания, завершённые мостом при обновлении v0.2.17, сюда не входят: эти GNK владелец уже получил от моста."""
    return (pend.astype(float) - delivered).clip(lower=0.0)


def payout_form(pend: pd.Series, held: pd.Series, gnk: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Форма выплаты GNK-эквивалента (v0.2, правило P-2): (WGNK v2 на адрес Ethereum, нативные GNK в сети Gonka).

    held — WGNK в кошельке и в позициях ликвидности на снимке, pend — WGNK, сожжённые до взлома и не выданные мостом
    (с v0.4 — без записей, завершённых мостом при обновлении v0.2.17: open_pending). Есть
    только held — всё в WGNK v2; только pend — всё нативными GNK; есть оба — сумма делится по составу. Одна функция для
    реестра (tools/build_outputs.py) и для бюджета (settle): раньше бюджет о форме выплаты не знал."""
    share = (pend / (pend + held)).where(pend > 0, 0.0).where(held > 0, (pend > 0).astype(float))
    native = (gnk * share).where(held > 0, gnk.where(pend > 0, 0.0))
    return (gnk - native).where(held > 0, 0.0).where(pend > 0, gnk), native


def settle(vt: pd.DataFrame, v: str, ret: dict, fz: dict, p0: float, escrow_gnk: float = 0.0, in_flight_gnk: float = 0.0,
           in_flight_recipients: int = 0) -> dict:
    """Свод варианта: получатели, выплаты по валютам, потребность в ETH, доплата протокола сверх возврата хакера."""
    x = vt[vt[f"{v}_paid"]]
    eth_usd = ret["eth_usd_now"]
    tot = {k: float(x[f"{v}_pay_{k}"].sum()) for k in PAY}
    res = fz["reserves"]
    pre = res.get(str(KEY_BLOCK - 1)) or res.get(str(KEY_BLOCK))
    reserve = {"usdt": pre["usdt"], "usdc": pre["usdc"]}
    n_eth = int((x[f"{v}_pay_eth"] > 1e-9).sum())
    n_tok = int(sum((x[f"{v}_pay_{k}"] > 0.005).sum() for k in ("usdt", "usdc", "dai")))
    n_gnk = int(gnk_listed(x[f"{v}_pay_gnk"], p0).sum())
    # v0.3 (C-17): стоимость рассылки считается по формам выплаты. WGNK v2 — перевод токена каждому получателю; нативные GNK
    # (сжигания до взлома и заявки без выпуска) — комиссия сети Gonka за перевод; обменов ETH на стейблкоины столько, сколько
    # стейблкоинов с ненулевой потребностью (в v0.1–v0.2: только ETH и стейблкоины получателям, 2 перевода резерва и 3 обмена).
    held = x["b0_wallet"].astype(float) + x["lp_w_before"].astype(float) + (x["via_contract_wgnk"].astype(float) if "via_contract_wgnk" in x.columns else 0.0)
    pend_open = open_pending(x["b0_pending_burn"], x["g_upgrade"].astype(float) if "g_upgrade" in x.columns else 0.0)
    w2, nat = payout_form(pend_open, held, x[f"{v}_pay_gnk"].astype(float))
    n_w2, n_nat = int((w2 > 0).sum()), int((nat > 0).sum()) + int(in_flight_recipients)
    n_swaps = sum(1 for k in ("usdt", "usdc", "dai") if tot[k] + reserve.get(k, 0.0) > 0.005)
    gonka_fee_total = max((int((dd or {}).get("fee_ngonka") or 0) for dd in ret["gnk_txs"].values()), default=0) / 1e9 * n_nat
    gas_eth = (n_eth * GAS["eth"] + (n_tok + 2 + n_w2) * GAS["erc20"] + n_swaps * GAS["swap"]) * ret["gas_price_gwei"] * 1e-9
    eth_returned = ret["admin_eth"]["after_return"] - ret["admin_eth"]["before_return"]
    gnk_returned = sum(int(po["amount"]) / 1e9 for dd in ret["gnk_txs"].values() for msg in ((dd or {}).get("messages") or [])
                       for po in ((msg.get("fields") or {}).get("payouts") or []) if po.get("denom") == "ngonka")
    stables_people = tot["usdt"] + tot["usdc"] + tot["dai"]
    stables_all = stables_people + reserve["usdt"] + reserve["usdc"]

    def cost(px: float) -> dict:
        eth_need = tot["eth"] + stables_all / px + gas_eth
        gap_eth = max(0.0, eth_need - eth_returned)
        # GNK: нужно держателям и по заявкам «в пути»; есть — возврат хакера и остаток залога моста (не украденная часть).
        gnk_gap = max(0.0, tot["gnk"] + in_flight_gnk + gonka_fee_total - gnk_returned - escrow_gnk)
        c = gnk_gap * p0 + gap_eth * px
        return {"eth_usd": px, "eth_need": eth_need, "eth_gap": gap_eth, "eth_surplus": max(0.0, eth_returned - eth_need), "gnk_gap": gnk_gap,
                "cost_usd": c, "cost_gnk_eq": c / p0}
    base = cost(eth_usd)
    cp = ret["community_pool"]["now"]["gnk"]
    return {"recipients": int(len(x)), "recipients_gnk": n_gnk, "recipients_money": int((x[f"{v}_money_usd"] > DUST_USD).sum()),
            "recipients_ge_1usd": int((x[f"{v}_value_usd"] >= 1).sum()),
            "totals": tot, "reserve": reserve, "stables_people_usd": stables_people, "money_people_usd": float(x[f"{v}_money_usd"].sum()),
            "value_people_usd": float(x[f"{v}_value_usd"].sum()),
            "n_eth": n_eth, "n_token_transfers": n_tok, "n_wgnk_v2_transfers": n_w2, "n_native_gnk_transfers": n_nat, "n_swaps": n_swaps,
            "gonka_fee_total_gnk": gonka_fee_total, "gas_eth": gas_eth, "gas_usd": gas_eth * eth_usd,
            "eth_returned": eth_returned, "gnk_returned": gnk_returned, "gnk_in_escrow": escrow_gnk, "gnk_in_flight": in_flight_gnk,
            "gnk_need": tot["gnk"] + in_flight_gnk + gonka_fee_total, **base,
            "community_pool_now": cp, "cost_share_pool": base["cost_gnk_eq"] / cp if cp else None,
            "sensitivity_eth": {"-10%": cost(eth_usd * 0.9), "+10%": cost(eth_usd * 1.1)}}


def contract_summary(crule: pd.DataFrame, vt0: pd.DataFrame, vt: pd.DataFrame) -> dict:
    """Итоги правила о контрактах: сколько контрактов в каждом решении и какие суммы; сверка «до правила = после + не выплачено»."""
    out = {"contracts": int(len(crule)), "by_decision": {}, "conservation_max_diff": 0.0}
    if not len(crule):
        return out
    for dec, g in crule.groupby("decision"):
        out["by_decision"][dec] = {"contracts": int(len(g)), **{f"{v}_{k}": float(g[f"{v}_{k}"].sum()) for v in VARIANTS for k in PAY if k != "dai"}}
    out["by_reason"] = {reason: {"contracts": int(len(g)), "decision": str(g["decision"].iloc[0]), **{f"{v}_{k}": float(g[f"{v}_{k}"].sum()) for v in VARIANTS for k in PAY if k != "dai"}}
                        for reason, g in crule.groupby("reason")}
    for reason, g in crule[crule["decision"] == "not_paid"].groupby("reason"):
        out.setdefault("not_paid_by_reason", {})[reason] = {"contracts": int(len(g)), **{f"{v}_{k}": float(g[f"{v}_{k}"].sum()) for v in VARIANTS for k in PAY if k != "dai"}}
    un = [c for c in crule.columns if "_unassigned_" in c]
    out["unassigned"] = {c: float(crule[c].fillna(0.0).sum()) for c in un if abs(float(crule[c].fillna(0.0).sum())) > 0}
    out["beneficiaries"] = sorted({a for s_ in crule.loc[crule["decision"] == "pay_beneficiaries", "paid_to"] for a in s_.split(";") if a})
    not_paid = crule[crule["decision"] == "not_paid"]
    for v in VARIANTS:
        for k in PAY:
            before = float(vt0.loc[~vt0["is_hacker"], f"{v}_pay_{k}"].sum())
            after = float(vt.loc[~vt["is_hacker"], f"{v}_pay_{k}"].sum())
            gone = float(not_paid[f"{v}_{k}"].sum()) + float(crule.get(f"{v}_unassigned_{k}", pd.Series(dtype=float)).fillna(0.0).sum())
            out["conservation_max_diff"] = max(out["conservation_max_diff"], abs(before - after - gone))
    return out


def cat_table(vt: pd.DataFrame, p0: float) -> dict:
    out = {}
    for v in VARIANTS:
        t = {}
        for c, g in vt.groupby("category"):
            x = g[g[f"{v}_paid"]]
            t[c] = {"owners": int(len(g)), "paid": int(len(x)), **{k: float(x[f"{v}_pay_{k}"].sum()) for k in PAY},
                    "value_usd": float(x[f"{v}_value_usd"].sum()), "honest_wgnk": float(g["honest_wgnk"].sum()),
                    "net_a_usd": float(g["net_a_usd"].sum()), "net_b_usd": float(g["net_b_usd"].sum())}
        out[v] = t
    return out


def checks(vt: pd.DataFrame, p0: float, d: dict, ret: dict) -> dict:
    x = vt[~vt["is_hacker"]]
    out = {}
    # 1. Стоимость выплаты = формуле: GNK·p₀ + деньги (по курсу сделок) = max(0, честные − выдано)·p₀ + M, если M > 0; иначе max(0, …).
    for v in VARIANTS:
        m = x[f"{v}_m_usd"]
        honest = (x["honest_wgnk"] - x["g_credited"])
        formula_gnk = (honest + m.where(m <= 0.005, 0) / p0).clip(lower=0)
        out[f"{v}_gnk_formula_max_diff"] = float((x[f"{v}_pay_gnk"] - formula_gnk).abs().max())
        out[f"{v}_money_only_when_m_positive"] = bool(((x[f"{v}_money_usd"] > DUST_USD) <= (m > 0.005)).all())
    # 2. Монотонность: вариант 1 ≤ вариант 2 ≤ вариант 3 по стоимости у каждого владельца (допуск — курс ETH на выплату).
    tol = 0.02
    out["monotonic_v1_le_v2"] = int(((x["v1_m_usd"].clip(lower=0) - x["v2_m_usd"].clip(lower=0)) > tol).sum())
    out["monotonic_v2_le_v3"] = int(((x["v2_m_usd"].clip(lower=0) - x["v3_m_usd"].clip(lower=0)) > tol).sum())
    out["gnk_monotonic_violations"] = int(((x["v1_pay_gnk"] - x["v2_pay_gnk"]) > 1e-6).sum() + ((x["v2_pay_gnk"] - x["v3_pay_gnk"]) > 1e-6).sum())
    out["payout_monotonic_violations"] = int(sum(((x[f"{lo}_pay_{k}"] - x[f"{hi}_pay_{k}"]) > 1e-9).sum() for lo, hi in (("v1", "v2"), ("v2", "v3")) for k in PAY))
    out["phi_in_0_1"] = bool(((x["v2_phi"] >= 0) & (x["v2_phi"] <= 1)).all())
    # 3. Владельцы без сделок в окне Б получают одинаково во всех вариантах.
    nb = x[~x["has_b"]]
    out["no_b_identical"] = int(((nb["v1_value_usd"] - nb["v3_value_usd"]).abs() > 0.01).sum())
    # 4. Никто не зарабатывает: выплата деньгами не больше чистых потерь владельца в деньгах.
    out["third_party_attributed"] = {"owners": int(((x["a_via_usd"].abs() + x["b_via_usd"].abs()) > 0.01).sum()),
                                     "window_a_net_usd": float(x["a_via_usd"].sum()), "window_b_net_usd": float(x["b_via_usd"].sum())}
    out["hacker_paid"] = float(vt.loc[vt["is_hacker"], [f"{v}_value_usd" for v in VARIANTS]].sum().sum())
    out["honest_total_wgnk_incl_pending_burns"] = float(x["honest_wgnk"].sum())
    out["pending_pre_hack_burns_wgnk"] = float(x["b0_pending_burn"].sum())
    out["supply_snap_contract"] = d["forensics"]["reserves"][str(SNAP_BLOCK)]["wgnk_supply"]
    return out
