# -*- coding: utf-8 -*-
"""
隔离分支 WT8 跨合约信号明细全量审计脚本：
  1. 严格区分 Pre-Holdout (Early / Dev) 与 One-Shot Holdout (参数由 Python Dev 预冻结，无二次调参)
  2. 直接从 WT8 原始导出的 CSV `成交额 / (价格 * 手数)` 核验合约乘数，并补充 10万元等名义本金组合 (权重按 Dev 期中位数冻结)
  3. 对照单品种无门控 WT8 基线及 1h GAP_CONT(1.5S, H10) 互补性
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import sop_toolkit as st
import strategy_diagnostics as sd

WT8_DIR = Path(__file__).resolve().parent / "wt8_templates"

CSV_NAME_TO_SYM = {
    "焦炭主连": "焦炭主连",
    "焦煤主连": "焦煤主连",
    "铁矿石主连": "铁矿主连",
    "螺纹钢主连": "螺纹主连",
    "热卷主连": "热卷主连",
}

TRUE_MULT = {
    "焦炭主连": 100.0,
    "焦煤主连": 60.0,
    "铁矿主连": 100.0,
    "螺纹主连": 10.0,
    "热卷主连": 10.0,
}


def detect_multiplier(csv_path: Path, sym: str) -> float:
    for enc in ("gb18030", "gbk", "utf-8-sig", "utf-8"):
        try:
            with open(csv_path, "r", encoding=enc, errors="strict") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    px_s = str(r.get("价格", "")).replace(",", "").strip()
                    amt_s = str(r.get("成交额", "")).replace(",", "").strip()
                    lot_s = str(r.get("平仓手数", "")).strip()
                    if not lot_s or lot_s == "0":
                        lot_s = str(r.get("开仓手数", "")).strip()
                    try:
                        px = float(px_s)
                        amt = float(amt_s)
                        lots = int(float(lot_s))
                    except Exception:
                        continue
                    if px > 0 and amt > 0 and lots > 0:
                        mult = float(round(amt / (px * lots)))
                        expected = TRUE_MULT.get(sym)
                        if expected and abs(mult - expected) > 1e-6:
                            raise ValueError(f"Multiplier mismatch for {sym}: csv={mult}, expected={expected}")
                        return mult
            break
        except UnicodeDecodeError:
            continue
    return float(TRUE_MULT[sym])


def inspect_csv(csv_path: Path, sym: str, tf: str, reveal_holdout: bool = True):
    daily_df = pd.read_csv(ROOT / "feature" / sym / "1day" / "ts_features.csv")
    mult = detect_multiplier(csv_path, sym)
    dev_end = "2025-02-21" if tf == "1h" else "2025-03-07"
    er = st.evaluate_wt8_csv_by_eras(
        csv_path, daily_df, dev_end_date=dev_end,
        multiplier=mult, init_capital=500000.0, reveal_holdout=reveal_holdout,
    )
    end_dt = None if reveal_holdout else dev_end
    dg = sd.diagnose_wt8_csv(csv_path, daily_df, multiplier=mult, init_capital=500000.0, end_date=end_dt)
    dg_pre = sd.diagnose_wt8_csv(csv_path, daily_df, multiplier=mult, init_capital=500000.0, end_date=dev_end)
    sig_df = st._parse_wt8_signal_rows(csv_path)
    sig_counts = sig_df["signal"].value_counts().to_dict()

    # Dev median contract notional (strictly pre-holdout)
    d_dt = pd.to_datetime(daily_df["datetime"]).dt.tz_localize(None).dt.normalize()
    dev_mask = (d_dt >= "2016-01-05") & (d_dt <= dev_end)
    dev_med_close = float(daily_df.loc[dev_mask, "close"].median())
    dev_notional_1lot = dev_med_close * mult
    scale_100k = 100000.0 / dev_notional_1lot

    mtm_df = er["mtm_df"].copy()
    mtm_td = pd.to_datetime(mtm_df["trade_date"])
    hold_mask = mtm_td > dev_end
    hold_range = (
        f"{mtm_td[hold_mask].min().date()} -> {mtm_td[hold_mask].max().date()}"
        if hold_mask.any() else "N/A"
    )

    # Also summarize WT8 raw closed-trade NetProfit after dev_end
    raw_hold = sig_df[sig_df["datetime"] > pd.Timestamp(dev_end) + pd.Timedelta(days=1)]
    raw_hold_pnl = float(raw_hold["net_pnl"].fillna(0.0).sum()) if "net_pnl" in raw_hold.columns else np.nan
    raw_hold_closed = int((raw_hold["net_pnl"].notna() & (raw_hold["net_pnl"] != 0)).sum()) if "net_pnl" in raw_hold.columns else 0

    return {
        "file": csv_path.name,
        "sym": sym,
        "tf": tf,
        "mult": mult,
        "dev_notional_1lot": round(dev_notional_1lot, 1),
        "scale_100k": round(scale_100k, 4),
        "sig_rows": int(len(sig_df)),
        "sig_range": f"{sig_df['datetime'].min().date()} -> {sig_df['datetime'].max().date()}",
        "hold_mtm_range": hold_range,
        "sig_counts": sig_counts,
        "eras": er["eras"],
        "overall_pre": dg_pre["overall"],
        "tags_pre": dg_pre["failure_tags"],
        "overall_full": dg["overall"],
        "tags_full": dg["failure_tags"],
        "raw_hold_closed_cnt": raw_hold_closed,
        "raw_hold_pnl": round(raw_hold_pnl, 1) if np.isfinite(raw_hold_pnl) else None,
        "mtm_df": mtm_df,
    }


def _eval_port(merged: pd.DataFrame, sub_cols: list[str], start_date: str | None, end_date: str | None, scales: dict[str, float] | None = None) -> dict:
    td = pd.to_datetime(merged["trade_date"])
    mask = pd.Series(True, index=merged.index)
    if start_date is not None:
        mask &= td >= start_date
    if end_date is not None:
        mask &= td <= end_date
    sub = merged.loc[mask].copy()
    if len(sub) == 0:
        return {}
    if scales is None:
        daily = sub[sub_cols].mean(axis=1)
    else:
        daily = sum(sub[c] * scales[c] for c in sub_cols) / len(sub_cols)
    p_df = pd.DataFrame({"trade_date": sub["trade_date"], "daily_mtm_pnl": daily})
    p_df["equity"] = 500000.0 + p_df["daily_mtm_pnl"].cumsum()
    return st._summarize_mtm_slice(p_df, 500000.0)


def main():
    csvs = sorted(WT8_DIR.glob("*.csv"))
    print(f"Found {len(csvs)} WT8 CSVs in {WT8_DIR}")

    groups = {
        "1h_DKX_Breadth4of5": [],
        "1day_TSMOM_Chand_Breadth3of5_LS": [],
        "1day_TSMOM_Chand_Breadth3of5_LongOnly": [],
    }
    for p in csvs:
        stem = p.stem
        prefix = stem.split("_")[0]
        sym = CSV_NAME_TO_SYM[prefix]
        if "_1小时_" in stem:
            gkey, tf = "1h_DKX_Breadth4of5", "1h"
        elif "双焦日频多头模" in stem:
            gkey, tf = "1day_TSMOM_Chand_Breadth3of5_LongOnly", "1day"
        else:
            gkey, tf = "1day_TSMOM_Chand_Breadth3of5_LS", "1day"

        info = inspect_csv(p, sym, tf, reveal_holdout=True)
        groups[gkey].append(info)

    summary_rows = []
    port_records = []
    item_lookup = {}

    for gkey, items in groups.items():
        print(f"\n================ {gkey} (PRE-HOLDOUT & ONE-SHOT HOLDOUT) ================")
        port_dfs = []
        scales_100k = {}
        dev_end = "2025-02-21" if items[0]["tf"] == "1h" else "2025-03-07"
        for it in items:
            item_lookup[(gkey, it["sym"])] = it
            ed = it["eras"].get("early_plus_dev", {})
            dv = it["eras"].get("dev_window", {})
            ea = it["eras"].get("early_pre_cutoff", {})
            ho = it["eras"].get("holdout_once", {})
            ov_p = it["overall_pre"]
            ov_f = it["overall_full"]
            scales_100k[it["sym"]] = it["scale_100k"]
            print(
                f"  {it['sym']} (mult={it['mult']:.0f}, dev_1lot_val={it['dev_notional_1lot']:,.0f}, scale100k={it['scale_100k']:.3f}, sig={it['sig_range']}, hold_mtm={it['hold_mtm_range']}):"
                f"\n    Early      : pnl={ea.get('net_pnl')}, SR={ea.get('daily_mtm_sharpe')}, DD={ea.get('max_dd_pct')}%"
                f"\n    Dev        : pnl={dv.get('net_pnl')}, SR={dv.get('daily_mtm_sharpe')}, DD={dv.get('max_dd_pct')}%, Cal={dv.get('daily_mtm_calmar')} | tags_pre={it['tags_pre']} (tr/yr={ov_p.get('trades_per_year')}, gap={ov_p.get('max_flat_gap_days')}d, WR={ov_p.get('win_rate')})"
                f"\n    Early+Dev  : pnl={ed.get('net_pnl')}, SR={ed.get('daily_mtm_sharpe')}, DD={ed.get('max_dd_pct')}%"
                f"\n    HOLDOUT    : pnl={ho.get('net_pnl')}, SR={ho.get('daily_mtm_sharpe')}, DD={ho.get('max_dd_pct')}%, Cal={ho.get('daily_mtm_calmar')} | raw_wt8_closed={it['raw_hold_closed_cnt']} (raw_pnl={it['raw_hold_pnl']}) | tr/yr_full={ov_f.get('trades_per_year')}, tags_full={it['tags_full']}"
            )
            m = it["mtm_df"][["trade_date", "daily_mtm_pnl"]].rename(columns={"daily_mtm_pnl": it["sym"]})
            port_dfs.append(m)
            summary_rows.append({
                "group": gkey, "sym": it["sym"], "tf": it["tf"], "mult": it["mult"],
                "dev_notional_1lot": it["dev_notional_1lot"], "scale_100k": it["scale_100k"],
                "early_pnl": ea.get("net_pnl"), "early_sr": ea.get("daily_mtm_sharpe"),
                "dev_pnl": dv.get("net_pnl"), "dev_sr": dv.get("daily_mtm_sharpe"), "dev_dd_pct": dv.get("max_dd_pct"), "dev_calmar": dv.get("daily_mtm_calmar"),
                "ed_pnl": ed.get("net_pnl"), "ed_sr": ed.get("daily_mtm_sharpe"), "ed_dd_pct": ed.get("max_dd_pct"),
                "hold_pnl": ho.get("net_pnl"), "hold_sr": ho.get("daily_mtm_sharpe"), "hold_dd_pct": ho.get("max_dd_pct"), "hold_calmar": ho.get("daily_mtm_calmar"),
                "raw_hold_closed": it["raw_hold_closed_cnt"], "raw_hold_pnl": it["raw_hold_pnl"],
                "tr_yr_pre": ov_p.get("trades_per_year"), "max_gap_pre": ov_p.get("max_flat_gap_days"), "wr_pre": ov_p.get("win_rate"),
                "tags_pre": ",".join(it["tags_pre"]), "tags_full": ",".join(it["tags_full"]),
            })

        if len(port_dfs) >= 2:
            merged = port_dfs[0]
            for nxt in port_dfs[1:]:
                merged = merged.merge(nxt, on="trade_date", how="outer")
            merged = merged.fillna(0.0).sort_values("trade_date").reset_index(drop=True)
            cols = [c for c in merged.columns if c != "trade_date"]
            subsets = [("ALL_VARIETIES", cols)]
            ex_io = [c for c in cols if c != "铁矿主连"]
            if 1 <= len(ex_io) < len(cols):
                subsets.append(("EX_IRON_ORE", ex_io))
            for subset_name, sub_cols in subsets:
                for w_mode, sc in [("1lot_eq", None), ("100k_notional_eq", scales_100k)]:
                    p_dev = _eval_port(merged, sub_cols, "2016-01-05", dev_end, sc)
                    p_hold = _eval_port(merged, sub_cols, (pd.Timestamp(dev_end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), None, sc)
                    p_full = _eval_port(merged, sub_cols, "2016-01-05", None, sc)
                    print(
                        f"  >> PORTFOLIO [{subset_name} | {w_mode}, n={len(sub_cols)}]:"
                        f" Dev SR={p_dev.get('daily_mtm_sharpe')}, DD={p_dev.get('max_dd_pct')}%, pnl={p_dev.get('net_pnl')}"
                        f" || HOLDOUT SR={p_hold.get('daily_mtm_sharpe')}, DD={p_hold.get('max_dd_pct')}%, pnl={p_hold.get('net_pnl')}"
                        f" || 2016-End SR={p_full.get('daily_mtm_sharpe')}, DD={p_full.get('max_dd_pct')}%"
                    )
                    port_records.append({
                        "group": gkey, "subset": subset_name, "weight_mode": w_mode, "n": len(sub_cols),
                        "dev": p_dev, "holdout": p_hold, "full_2016_end": p_full,
                    })

    print("\n================ UNFILTERED WT8 BASELINES vs CROSS-CONTRACT GATED ================")
    baselines = [
        ("焦炭主连", "1h", "1h_DKX_Breadth4of5", ROOT / "feature/焦炭主连/1h/wt8_test/DKX(20,10)@LS.csv"),
        ("焦煤主连", "1h", "1h_DKX_Breadth4of5", ROOT / "feature/焦煤主连/1h/wt8_test/DKX(20,10)@LS.csv"),
        ("焦炭主连", "1h", "1h_DKX_Breadth4of5", ROOT / "feature/焦炭主连/1h/wt8_test/GAP_CONT(1.5S, H10)@LS.csv"),
        ("焦炭主连", "1day", "1day_TSMOM_Chand_Breadth3of5_LongOnly", ROOT / "feature/焦炭主连/1day/wt8_test/TSMOM(10) + CHANDELIER(14,3.0)@LONGONLY.csv"),
        ("焦炭主连", "1day", "1day_TSMOM_Chand_Breadth3of5_LS", ROOT / "feature/焦炭主连/1day/wt8_test/TSMOM(10)@LS.csv"),
    ]
    baseline_records = []
    for sym, tf, pair_gkey, bpath in baselines:
        if bpath.exists():
            bi = inspect_csv(bpath, sym, tf, reveal_holdout=True)
            dv = bi["eras"].get("dev_window", {})
            ed = bi["eras"].get("early_plus_dev", {})
            ho = bi["eras"].get("holdout_once", {})
            ov_p = bi["overall_pre"]
            print(
                f"  BASE {sym} | {bpath.name} (mult={bi['mult']:.0f}, sig={bi['sig_range']}, hold_mtm={bi['hold_mtm_range']}):"
                f"\n    Dev={dv.get('net_pnl')} (SR={dv.get('daily_mtm_sharpe')}, DD={dv.get('max_dd_pct')}%, Cal={dv.get('daily_mtm_calmar')}) | Early+Dev SR={ed.get('daily_mtm_sharpe')} | tr/yr={ov_p.get('trades_per_year')}, gap={ov_p.get('max_flat_gap_days')}d"
                f"\n    HOLDOUT={ho.get('net_pnl')} (SR={ho.get('daily_mtm_sharpe')}, DD={ho.get('max_dd_pct')}%, Cal={ho.get('daily_mtm_calmar')})"
            )
            baseline_records.append({
                "sym": sym, "tf": tf, "file": bpath.name,
                "dev": dv, "early_plus_dev": ed, "holdout": ho,
                "sig_range": bi["sig_range"],
            })

            if "GAP_CONT" in bpath.name and (pair_gkey, sym) in item_lookup:
                gi = item_lookup[(pair_gkey, sym)]
                g_m = gi["mtm_df"][["trade_date", "daily_mtm_pnl"]].rename(columns={"daily_mtm_pnl": "breadth_dkx"})
                b_m = bi["mtm_df"][["trade_date", "daily_mtm_pnl"]].rename(columns={"daily_mtm_pnl": "gap_cont"})
                comb = g_m.merge(b_m, on="trade_date", how="inner").sort_values("trade_date")
                ctd = pd.to_datetime(comb["trade_date"])
                for label, mask in [
                    ("Dev (2016~2025-02-21)", (ctd >= "2016-01-05") & (ctd <= "2025-02-21")),
                    ("Holdout (2025-02-22~End)", ctd > "2025-02-21"),
                    ("Full_2016_End", ctd >= "2016-01-05"),
                ]:
                    sub = comb.loc[mask].copy()
                    corr = float(sub["breadth_dkx"].corr(sub["gap_cont"]))
                    blend_df = pd.DataFrame({
                        "trade_date": sub["trade_date"],
                        "daily_mtm_pnl": 0.5 * sub["breadth_dkx"] + 0.5 * sub["gap_cont"],
                    })
                    blend_df["equity"] = 500000.0 + blend_df["daily_mtm_pnl"].cumsum()
                    bsum = st._summarize_mtm_slice(blend_df, 500000.0)
                    print(f"    >> COMPLEMENTARITY [焦炭 1h GAP_CONT + 50% Breadth_DKX] {label}: corr={corr:.3f}, 50/50 SR={bsum.get('daily_mtm_sharpe')}, DD={bsum.get('max_dd_pct')}%, Cal={bsum.get('daily_mtm_calmar')}, pnl={bsum.get('net_pnl')}")

    out_csv = Path(__file__).resolve().parent / "wt8_cross_contract_full_audit.csv"
    pd.DataFrame(summary_rows).to_csv(out_csv, index=False, encoding="utf-8-sig")
    out_json = Path(__file__).resolve().parent / "wt8_cross_contract_full_audit.json"
    out_json.write_text(
        json.dumps({"rows": summary_rows, "portfolios": port_records, "baselines": baseline_records}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("\nSAVED:", out_csv)
    print("SAVED:", out_json)


if __name__ == "__main__":
    main()