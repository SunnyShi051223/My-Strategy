# -*- coding: utf-8 -*-
"""Stage 4 & 5 终审脚本：冻结双周期 4 核候选后一次性揭盲 WT8 Holdout + 多空腿归因 + 13 年逐日盯市组合校验"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

import sop_toolkit as st

SYM = "焦煤主连"
OHLC = pd.read_csv(ROOT / "feature" / SYM / "1day" / "ts_features.csv")

FROZEN = [
    ("1day", "OUTSIDEBAR_REV@LS", ROOT / "feature/焦煤主连/1day/wt8_test/OUTSIDEBAR_REV@LS.csv", "2025-03-07"),
    ("1day", "DMI(14,20)@LS", ROOT / "feature/焦煤主连/1day/wt8_test/DMI(14,20)@LS.csv", "2025-03-07"),
    ("1h", "DKX(20,10)@LS", ROOT / "feature/焦煤主连/1h/wt8_test/DKX(20,10)@LS.csv", "2025-02-21"),
    ("1h", "ZSCORE+VR+MA(60,240)@LongOnly", ROOT / "feature/焦煤主连/1h/wt8_test/ZSCORE_FIXED3(20,2) + VOLREGIME(14,120) + MA(60,240)@LONGONLY.csv", "2025-02-21"),
]

ELIMINATED_REF = [
    ("1h", "DKX(60,20)@LS[Rejected_R2]", ROOT / "feature/焦煤主连/1h/wt8_test/DKX(60,20)@LS.csv", "2025-02-21"),
    ("1h", "ZSCORE+VR(No_MA)[Rejected_R1]", ROOT / "feature/焦煤主连/1h/wt8_test/ZSCORE_FIXED3(20,2) + VOLREGIME(14,120).csv", "2025-02-21"),
]


def split_long_short_realized(csv_path: Path, dev_end_date: str):
    """基于 WT8 真实开平状态逐笔归因多头腿 vs 空头腿平仓盈亏 (含全清移仓归因到当时持仓方向)。"""
    sig = st._parse_wt8_signal_rows(csv_path)
    cur_pos = 0
    legs = []
    dev_dt = pd.to_datetime(dev_end_date)
    for _, r in sig.iterrows():
        new_pos = st._target_pos_after_wt8_signal(cur_pos, r["signal"])
        rpnl = r.get("wt8_realized_pnl", np.nan)
        if cur_pos != 0 and np.isfinite(rpnl):
            legs.append({
                "period": "Holdout" if r["datetime"] > dev_dt else "Early+Dev",
                "leg": "Long" if cur_pos > 0 else "Short",
                "pnl": float(rpnl) - float(r["fee"]),
            })
        cur_pos = new_pos
    df_l = pd.DataFrame(legs)
    if len(df_l) == 0:
        return {}
    out = {}
    for per in ("Early+Dev", "Holdout"):
        sub = df_l[df_l["period"] == per]
        for lg in ("Long", "Short"):
            s2 = sub[sub["leg"] == lg]
            out[f"{per}_{lg}_cnt"] = int(len(s2))
            out[f"{per}_{lg}_pnl"] = round(float(s2["pnl"].sum()), 0)
    return out


def portfolio_stats(pnl_ser: pd.Series, init_cap: float = 500_000.0):
    if len(pnl_ser) < 2:
        return {}
    arr = pnl_ser.to_numpy(float)
    sd = float(np.std(arr, ddof=1))
    sr = float((np.mean(arr) / sd) * np.sqrt(252.0)) if sd > 1e-12 else 0.0
    eq = init_cap + np.cumsum(arr)
    pk = np.maximum.accumulate(np.concatenate(([init_cap], eq)))[1:]
    dd = float(np.max(pk - eq) / init_cap)
    ann_ret = float((np.sum(arr) / init_cap) / max(len(arr) / 252.0, 1e-6))
    cal = float(ann_ret / dd) if dd > 1e-12 else np.nan
    return {
        "days": int(len(arr)),
        "net": round(float(np.sum(arr)), 0),
        "ann_ret_pct": round(ann_ret * 100, 2),
        "max_dd_pct": round(dd * 100, 2),
        "sharpe": round(sr, 3),
        "calmar": round(cal, 3) if np.isfinite(cal) else None,
    }


def main():
    # 清除旧 Stage4_WT8 记录保证重跑幂等
    tpath = st.SOP_WORKSPACE_DIR / SYM / "research_trials.csv"
    if tpath.exists():
        old = pd.read_csv(tpath)
        old = old[~old["stage"].astype(str).str.contains("Stage4_WT8", case=False)]
        old.to_csv(tpath, index=False, encoding="utf-8-sig")

    rows = []
    mtm_all = {}
    for is_frozen, pool in ((True, FROZEN), (False, ELIMINATED_REF)):
        for tf, name, path, dev_end in pool:
            res = st.evaluate_wt8_csv_by_eras(
                path, OHLC, dev_end_date=dev_end, early_cutoff_date="2016-01-01",
                multiplier=60.0, init_capital=500_000.0, reveal_holdout=True,
            )
            e = res["eras"]
            legs = split_long_short_realized(path, dev_end)
            rec = {
                "frozen": is_frozen, "tf": tf, "strategy": name,
                "early_net": e["early_pre_cutoff"].get("net_pnl"), "early_sr": e["early_pre_cutoff"].get("daily_mtm_sharpe"),
                "dev_net": e["dev_window"].get("net_pnl"), "dev_sr": e["dev_window"].get("daily_mtm_sharpe"), "dev_dd%": e["dev_window"].get("max_dd_pct"),
                "hold_net": e["holdout_once"].get("net_pnl"), "hold_sr": e["holdout_once"].get("daily_mtm_sharpe"),
                "hold_cal": e["holdout_once"].get("daily_mtm_calmar"), "hold_dd%": e["holdout_once"].get("max_dd_pct"),
                "full_net": e["full_history"].get("net_pnl"), "full_sr": e["full_history"].get("daily_mtm_sharpe"),
                "full_cal": e["full_history"].get("daily_mtm_calmar"), "full_dd%": e["full_history"].get("max_dd_pct"),
                **legs,
            }
            rows.append(rec)
            if is_frozen:
                mtm_all[f"{tf}:{name}"] = res["mtm_df"].set_index("trade_date")["daily_mtm_pnl"]
                verdict = "wt8_holdout_pass" if (rec["hold_sr"] or -9) > 0.15 else "wt8_holdout_weak_or_fail"
                st.log_research_trial(
                    SYM, tf, "Stage4_WT8_Final", name,
                    "VR+MA" if "ZSCORE" in name else "none",
                    "LongOnly" if "LongOnly" in name else "LS",
                    verdict,
                    dev_sharpe=rec["dev_sr"],
                    reason=f"WT8_13Y full_net={rec['full_net']} full_sr={rec['full_sr']} full_dd={rec['full_dd%']}% | ONE_SHOT_HOLDOUT net={rec['hold_net']} sr={rec['hold_sr']} cal={rec['hold_cal']}",
                )

    out_df = pd.DataFrame(rows)
    out_df.to_csv(st.SOP_WORKSPACE_DIR / SYM / "stage4_wt8_final_audit.csv", index=False, encoding="utf-8-sig")
    print("=== WT8 ONE-SHOT HOLDOUT + FULL 13Y AUDIT (60吨/手, 50万基准) ===")
    cols_main = ["frozen", "tf", "strategy", "early_sr", "dev_sr", "hold_net", "hold_sr", "hold_dd%", "full_net", "full_sr", "full_cal", "full_dd%"]
    print(out_df[cols_main].to_string(index=False))
    print("\n=== 多空腿实盘拆解 (WT8 已实现净盈亏) ===")
    cols_leg = ["tf", "strategy", "Early+Dev_Long_pnl", "Early+Dev_Short_pnl", "Holdout_Long_pnl", "Holdout_Short_pnl"]
    print(out_df[cols_leg].to_string(index=False))

    # 组合检验 (统一截到 2016-01-05~2026-10-29 主连日历 + Early+Dev + Holdout 分段)
    mat = pd.DataFrame(mtm_all).fillna(0.0).sort_index()
    td = pd.to_datetime(mat.index)
    print("\n=== WT8 13Y 全历史逐日盯市收益相关矩阵 ===")
    print(mat.corr().round(3).to_string())

    combos = {
        "1.Dual_1day_Equal(0.5*OB + 0.5*DMI)": (0.5 * mat["1day:OUTSIDEBAR_REV@LS"] + 0.5 * mat["1day:DMI(14,20)@LS"]),
        "2.Dual_1day_Sum(1*OB + 1*DMI)": (mat["1day:OUTSIDEBAR_REV@LS"] + mat["1day:DMI(14,20)@LS"]),
        "3.Tri_Equal(OB+DMI+1h_DKX)": (mat["1day:OUTSIDEBAR_REV@LS"] + mat["1day:DMI(14,20)@LS"] + mat["1h:DKX(20,10)@LS"]) / 3.0,
        "4.Tri_Sum(OB+DMI+1h_DKX)": (mat["1day:OUTSIDEBAR_REV@LS"] + mat["1day:DMI(14,20)@LS"] + mat["1h:DKX(20,10)@LS"]),
        "5.Tri_ZScore_Sum(OB+DMI+1h_ZS)": (mat["1day:OUTSIDEBAR_REV@LS"] + mat["1day:DMI(14,20)@LS"] + mat["1h:ZSCORE+VR+MA(60,240)@LongOnly"]),
        "6.Quad_Sum(OB+DMI+DKX+ZS)": mat.sum(axis=1),
        "7.Quad_Equal(25% each on 50w)": mat.mean(axis=1),
    }
    print("\n=== WT8 组合分段表现 (Early+Dev <=2025-03-07 | Holdout >2025-03-07 | Full 13Y) ===")
    for cname, ser in combos.items():
        s_ed = portfolio_stats(ser[td <= pd.to_datetime("2025-03-07")])
        s_ho = portfolio_stats(ser[td > pd.to_datetime("2025-03-07")])
        s_fu = portfolio_stats(ser)
        print(f"{cname:34s} | ED: SR={s_ed['sharpe']:.3f} Cal={s_ed['calmar']:.3f} DD={s_ed['max_dd_pct']:.2f}% Net={s_ed['net']:.0f} | HO: SR={s_ho['sharpe']:.3f} DD={s_ho['max_dd_pct']:.2f}% Net={s_ho['net']:.0f} | FULL: SR={s_fu['sharpe']:.3f} Cal={s_fu['calmar']:.3f} DD={s_fu['max_dd_pct']:.2f}% Net={s_fu['net']:.0f}")


if __name__ == "__main__":
    main()
