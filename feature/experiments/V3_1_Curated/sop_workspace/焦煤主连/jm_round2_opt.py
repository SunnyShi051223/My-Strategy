# -*- coding: utf-8 -*-
"""Round 2 Dev-Only 优化实验：严格截断 [:dev_end]，解决 WT8 揭示的 1h 熊市回撤与 DKX 反手锁死问题"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from strategy import STRATEGY_REGISTRY
import research_engine as re_eng
import sop_toolkit as st

SYM = "焦煤主连"
SISTER = "焦炭主连"
COST_3BPS = 0.0003


def load_dev(sym: str, tf: str):
    df = pd.read_csv(ROOT / "feature" / sym / tf / "ts_features.csv")
    sp = re_eng.compute_dev_holdout_split(len(df), tf, allow_short_history=True)
    dev_end = int(sp["dev_end"])
    dev_df = df.iloc[:dev_end].copy().reset_index(drop=True)
    ann = re_eng.estimate_train_ann_factor(dev_df, dev_end, tf)
    return dev_df, dev_end, ann


def eval_dev(pos: np.ndarray, df: pd.DataFrame, dev_end: int, ann: float):
    dt_s = df["datetime"].astype(str).to_numpy()
    o = df["open"].to_numpy(float)
    c = df["close"].to_numpy(float)
    s0 = 60
    mid = s0 + (dev_end - s0) // 2
    nw = 5 if ann < 400 else 8
    eq, tr, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s0, dev_end, ann, re_eng.INIT_CAPITAL, 1.0, COST_3BPS, 0)
    full = re_eng.calc_bar_trade_stats(eq, tr, ann, nw)
    eq1, tr1, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s0, mid, ann, re_eng.INIT_CAPITAL, 1.0, COST_3BPS, 0)
    h1 = re_eng.calc_bar_trade_stats(eq1, tr1, ann, nw)
    eq2, tr2, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, mid, dev_end, ann, re_eng.INIT_CAPITAL, 1.0, COST_3BPS, 0)
    h2 = re_eng.calc_bar_trade_stats(eq2, tr2, ann, nw)
    eq0, _, _ = re_eng.simulate_1lot_ledger(pos, dt_s, o, c, s0, dev_end, ann, re_eng.INIT_CAPITAL, 1.0, 0.0, 0)
    turn = float(np.sum(np.abs(np.diff(np.concatenate(([0], pos[s0 : dev_end - 1])))) * o[s0 + 1 : dev_end]))
    be = (float(eq0["bar_pnl"].sum()) / max(turn, 1e-9)) * 10000.0 if turn > 0 else 0.0
    return {
        "sr3": round(float(full["sharpe"]), 3),
        "cal3": round(float(full["calmar"]), 3),
        "pnl3": round(float(full["total_pnl"]), 1),
        "dd3_pct": round(float(full["max_dd_pct"]) * 100, 2),
        "be_bps": round(be, 2),
        "trades": int(full["n_trades"]),
        "h1_sr3": round(float(h1["sharpe"]), 3),
        "h2_sr3": round(float(h2["sharpe"]), 3),
    }


def main():
    jm_d, jm_de, jm_da = load_dev(SYM, "1day")
    dmi_p = STRATEGY_REGISTRY["DMI"].generate_positions(jm_d)
    direct_flips = int(np.sum((dmi_p[1:] * dmi_p[:-1]) == -1))
    print(f"1day DMI direct +1<->-1 flips without 0 in Dev: {direct_flips}")

    ohlc = pd.read_csv(ROOT / "feature" / SYM / "1day" / "ts_features.csv")
    r_ob = st.evaluate_wt8_csv_by_eras(ROOT / "feature/焦煤主连/1day/wt8_test/OUTSIDEBAR_REV@LS.csv", ohlc, "2025-03-07", multiplier=60.0, reveal_holdout=False)["mtm_df"]
    r_dm = st.evaluate_wt8_csv_by_eras(ROOT / "feature/焦煤主连/1day/wt8_test/DMI(14,20)@LS.csv", ohlc, "2025-03-07", multiplier=60.0, reveal_holdout=False)["mtm_df"]
    m_ob = r_ob.set_index("trade_date")["daily_mtm_pnl"]
    m_dm = r_dm.set_index("trade_date")["daily_mtm_pnl"]
    comb = pd.concat([m_ob, m_dm], axis=1, keys=["ob", "dm"]).fillna(0.0)
    for lbl, ser in [("WT8_Dual_Sum(2lots/50w)", comb["ob"] + comb["dm"]), ("WT8_Dual_Half(0.5+0.5)", (comb["ob"] + comb["dm"]) * 0.5)]:
        eq = 500_000.0 + ser.cumsum().to_numpy()
        pk = np.maximum.accumulate(np.concatenate(([500_000.0], eq)))[1:]
        dd = float(np.max(pk - eq) / 500_000.0)
        sr = float((ser.mean() / ser.std(ddof=1)) * np.sqrt(252.0))
        ann_r = float((ser.sum() / 500_000.0) / (len(ser) / 252.0))
        print(f"  {lbl:24s}: days={len(ser)} net={ser.sum():.0f} SR={sr:.3f} Cal={ann_r/dd:.3f} MaxDD={dd*100:.2f}%")

    jm_h, jm_he, jm_ha = load_dev(SYM, "1h")
    j_h, j_he, j_ha = load_dev(SISTER, "1h")

    def make_1h_models(df: pd.DataFrame) -> dict:
        c_ser = pd.Series(df["close"].to_numpy(float))
        ma60 = c_ser.rolling(60, min_periods=60).mean().to_numpy(float)
        ma180 = c_ser.rolling(180, min_periods=180).mean().to_numpy(float)
        ma240 = c_ser.rolling(240, min_periods=240).mean().to_numpy(float)
        natr = df["natr_14"].to_numpy(float)
        med120 = pd.Series(natr).rolling(120, min_periods=20).median().to_numpy(float)
        vr = np.isfinite(natr) & np.isfinite(med120) & (natr >= med120)
        macro_up = np.isfinite(ma60) & np.isfinite(ma240) & (ma60 > ma240)

        zs_l = np.where(STRATEGY_REGISTRY["ZScore_Fixed3"].generate_positions(df) > 0, 1, 0).astype(np.int8)
        zs_vr_hard = st.apply_gate_structure(zs_l, vr, None, mode="hard_and")
        zs_vr_macro = st.apply_gate_structure(zs_l, vr & macro_up, None, mode="hard_and")

        dkx_20 = STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 20, "m": 10})
        dkx_60 = STRATEGY_REGISTRY["DKX"].generate_positions(df, {"w_len": 60, "m": 20})
        st_14_35 = STRATEGY_REGISTRY["Supertrend"].generate_positions(df, {"n": 14, "mult": 3.5})
        obv60 = STRATEGY_REGISTRY["OBV"].generate_positions(df, {"n": 60})
        st_obv_gate = st.apply_gate_structure(st_14_35, obv60 == 1, obv60 == -1, mode="state_gate")

        return {
            "ZScore_Fixed3+VolRegime@LongOnly": zs_vr_hard,
            "ZScore_Fixed3+VolRegime+MA60_240@LongOnly": zs_vr_macro,
            "DKX(20,10)@LS": dkx_20,
            "DKX(60,20)@LS": dkx_60,
            "Supertrend(14,3.5)@LS": st_14_35,
            "Supertrend(14,3.5)+OBV(60)_Gate@LS": st_obv_gate,
            "Supertrend(14,3.5)+MA60_180_Gate@LS": st.apply_gate_structure(st_14_35, ma60 > ma180, ma60 < ma180, mode="state_gate"),
        }

    jm_m = make_1h_models(jm_h)
    j_m = make_1h_models(j_h)
    out = []
    for k in jm_m:
        r_jm = eval_dev(jm_m[k], jm_h, jm_he, jm_ha)
        r_j = eval_dev(j_m[k], j_h, j_he, j_ha)
        out.append({"model": k, **{f"jm_{m}": v for m, v in r_jm.items()}, "sis_sr3": r_j["sr3"], "sis_h1": r_j["h1_sr3"]})
    print("\n=== 1h Round 2 Dev 对比 (严格截止 Dev, 含姊妹焦炭 Dev) ===")
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == "__main__":
    main()
