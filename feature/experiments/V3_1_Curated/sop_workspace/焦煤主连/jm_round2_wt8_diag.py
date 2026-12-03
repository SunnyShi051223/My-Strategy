# -*- coding: utf-8 -*-
"""第二轮人机迭代诊断：严格在 reveal_holdout=False 下核算 WT8 Early(2013-2015) + Dev(2016-2025.02/03) 逐日盯市与年度分拆"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

import sop_toolkit as st

DAILY_OHLC = pd.read_csv(ROOT / "feature" / "焦煤主连" / "1day" / "ts_features.csv")

WT8_CASES = [
    ("1day", "OUTSIDEBAR_REV@LS", ROOT / "feature/焦煤主连/1day/wt8_test/OUTSIDEBAR_REV@LS.csv", "2025-03-07"),
    ("1day", "DMI(14,20)@LS", ROOT / "feature/焦煤主连/1day/wt8_test/DMI(14,20)@LS.csv", "2025-03-07"),
    ("1h", "ZSCORE_FIXED3+VOLREGIME@LongOnly", ROOT / "feature/焦煤主连/1h/wt8_test/ZSCORE_FIXED3(20,2) + VOLREGIME(14,120).csv", "2025-02-21"),
    ("1h", "DKX(20,10)@LS(Buggy_BK_Lock)", ROOT / "feature/焦煤主连/1h/wt8_test/DKX(20,10)@LS.csv", "2025-02-21"),
]


def main():
    mtm_dev_pnls = {}
    for tf, name, path, dev_end in WT8_CASES:
        res = st.evaluate_wt8_csv_by_eras(
            path, DAILY_OHLC, dev_end_date=dev_end, early_cutoff_date="2016-01-01",
            multiplier=60.0, init_capital=500_000.0, reveal_holdout=False,
        )
        print(f"\n=== WT8 MTM 诊断 (reveal_holdout=False) | {tf} | {name} ===")
        for era_k, stats in res["eras"].items():
            print(f"  {era_k:18s}: {stats}")

        # 核查分年度 (仅 Early+Dev <= dev_end) 与多空平仓盈亏归因
        sig = st._parse_wt8_signal_rows(path)
        sig_dev = sig[sig["datetime"] <= pd.to_datetime(dev_end)].copy()
        sig_dev["year"] = sig_dev["datetime"].dt.year
        closed = sig_dev[sig_dev["wt8_realized_pnl"].notna()].copy()
        roll_cnt = int(sig_dev["signal"].str.contains("全清").sum())
        roll_pnl = float(sig_dev.loc[sig_dev["signal"].str.contains("全清"), "wt8_realized_pnl"].sum())
        fee_sum = float(sig_dev["fee"].sum())
        print(f"  Dev内事件数={len(sig_dev)} | 平仓笔数={len(closed)} | 移仓全清={roll_cnt}笔(平仓盈亏={roll_pnl:.0f}) | 总手续费={fee_sum:.0f}")
        yr_tbl = closed.groupby("year")["wt8_realized_pnl"].agg(["count", "sum"]).reset_index()
        yr_str = " | ".join(f"{int(r.year)}:{r['sum']:.0f}({int(r['count'])})" for _, r in yr_tbl.iterrows())
        print(f"  分年已实现: {yr_str}")

        mtm_df = res["mtm_df"]
        # 只保留 >=2016-01-05 的同日历日度 MTM 以计算相关矩阵
        sub_2016 = mtm_df[mtm_df["trade_date"] >= "2016-01-05"].set_index("trade_date")["daily_mtm_pnl"]
        mtm_dev_pnls[f"{tf}:{name}"] = sub_2016

    corr = pd.DataFrame(mtm_dev_pnls).fillna(0.0).corr().round(3)
    print("\n=== WT8 2016~Dev 逐日盯市 PnL 相关矩阵 (60吨/手 真实换月) ===")
    print(corr.to_string())


if __name__ == "__main__":
    main()
