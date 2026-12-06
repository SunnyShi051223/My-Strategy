"""Reproduce the sealed PVC WT8 Stage 2 audit. Use --fetch to refresh contract marks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
import requests

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[4]))
import sop_toolkit as st
import strategy_diagnostics as sd
from research_engine import map_futures_trading_day

SYM = "PVC主连"
EARLY = pd.Timestamp("2016-01-01")
MARKS = OUT / "wt8_v_contract_ohlc_early_dev.csv"
SINA = "https://stock2.finance.sina.com.cn/futures/api/json.php/IndexService.getInnerFuturesDailyKLine"


def fetch_contract(contract, cutoff):
    """Fetch public OHLC only. Keep the date prefix before decoding price fields."""
    for attempt in range(3):
        try:
            response = requests.get(SINA, params={"symbol": contract.upper()}, timeout=15)
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise
    pattern = rb'\[\s*"(\d{4}-\d{2}-\d{2})"([^\]]*)\]'
    kept = []
    for match in re.finditer(pattern, response.content):
        day = match[1].decode("ascii")
        if day > cutoff:
            break
        row = next(csv.reader(io.StringIO(day + match[2].decode("ascii"))))
        if len(row) >= 5:
            kept.append((day, contract, *map(float, row[1:5])))
    if not kept or (kept[-1][0] < cutoff and kept[-1][0][:4] >= "2024"):
        day_key = cutoff.replace("-", "_")
        symbol = contract.upper()
        url = (f"https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_{symbol}{day_key}="
               "/InnerFuturesNewService.getDailyKLine")
        response = requests.get(url, params={"symbol": symbol, "_": day_key}, timeout=15)
        response.raise_for_status()
        for match in re.finditer(rb'\{\s*"d"\s*:\s*"(\d{4}-\d{2}-\d{2})"[^}]*\}', response.content):
            day = match[1].decode("ascii")
            if day > cutoff:
                break
            row = json.loads(match[0])
            kept.append((day, contract, *(float(row[key]) for key in ("o", "h", "l", "c"))))
    if not kept:
        raise ValueError(f"No public OHLC for {contract} through {cutoff}")
    by_day = {row[0]: row for row in kept}
    return [by_day[key] for key in sorted(by_day)]


def cases(dossier):
    for tf, info in dossier["timeframes"].items():
        cutoff = pd.Timestamp(info["stat_profile_dev"]["as_of_date"]).strftime("%Y-%m-%d")
        folder = st.FEATURE_DIR / SYM / tf / "wt8_test"
        paths = {path.name: path for path in folder.glob("*.csv")}
        archived = folder / "archived" / "GAP_CONT_1P5S_H10_LONGONLY.csv"
        if tf == "1h" and archived.is_file():
            paths[archived.name] = archived
        for path in sorted(paths.values()):
            sig = st._parse_wt8_signal_rows(path, end_date=cutoff)
            sig["trade_date"] = map_futures_trading_day(sig.datetime)
            yield tf, cutoff, path, sig


def refresh_marks(inputs):
    cutoffs = {}
    for _, cutoff, _, sig in inputs:
        for contract in sig.contract.unique():
            cutoffs[contract] = max(cutoff, cutoffs.get(contract, cutoff))
    with ThreadPoolExecutor(max_workers=8) as pool:
        chunks = list(pool.map(fetch_contract, cutoffs, cutoffs.values()))
    marks = pd.DataFrame(
        [row for chunk in chunks for row in chunk],
        columns=["datetime", "contract", "open", "high", "low", "close"],
    ).sort_values(["datetime", "contract"])
    marks.to_csv(MARKS, index=False)
    return marks


def main(fetch):
    dossier = json.loads((OUT / "dev_dossier.json").read_text(encoding="utf-8"))
    inputs = list(cases(dossier))
    marks = refresh_marks(inputs) if fetch else pd.read_csv(MARKS)
    for tf, cutoff, path, sig in inputs:
        day_count = dossier["timeframes"]["1day"]["stat_profile_dev"]["dev_bars"]
        # The hourly Dev ends later. Use contract marks to cover the extra dates.
        daily = st._read_dev_csv_prefix(st.FEATURE_DIR / SYM / "1day" / "ts_features.csv", day_count)
        contract_marks = marks.loc[marks.datetime <= cutoff].copy()
        result = st.evaluate_wt8_csv_by_eras(path, daily, cutoff, reveal_holdout=False,
                                            contract_ohlc=contract_marks)
        diag = sd.diagnose_wt8_csv(path, daily, multiplier=5, end_date=cutoff,
                                   contract_ohlc=contract_marks)
        trades = diag.pop("_trades_df")
        mtm = result["mtm_df"]
        # Compare WT8 booked equity with a cash-only reconstruction on its event days.
        mtm["realized_equity"] = mtm.total_equity - mtm.unrealized_pnl
        sig["ledger_equity"] = st.INIT_CAPITAL + (sig.wt8_realized_pnl.fillna(0) - sig.fee).cumsum()
        assert (sig.wt8_equity - sig.ledger_equity).abs().max() < 1.01
        summary = {"eras": result["eras"], "diagnosis": diag, "periods": {}}
        for key, start, end in (("early", None, EARLY), ("dev", EARLY, None)):
            days = mtm.loc[(pd.to_datetime(mtm.trade_date) >= start) if start else
                           (pd.to_datetime(mtm.trade_date) < end)].copy()
            events = sig.loc[(sig.trade_date >= start) if start else (sig.trade_date < end)]
            closed = trades.loc[(trades.exit_date >= start) if start else (trades.exit_date < end)].copy()
            roll = events.loc[events.signal.str.contains("全清")].copy()
            # The next fill into another contract near the roll is an observed reopen proxy.
            reopens = []
            for idx, row in roll.iterrows():
                next_rows = sig.iloc[idx + 1:idx + 2]
                if len(next_rows):
                    nxt = next_rows.iloc[0]
                    gap = (nxt.trade_date - row.trade_date).days
                    if 0 <= gap <= 3 and nxt.contract != row.contract and "开" in nxt.signal:
                        reopens.append(nxt)
            eq = days.total_equity.to_numpy()
            start_eq = float(eq[0] - days.daily_mtm_pnl.iloc[0])
            with_start = np.r_[start_eq, eq]
            dd = np.maximum.accumulate(with_start) - with_start
            trough = int(dd.argmax())
            peak = int(with_start[:trough + 1].argmax())
            day_names = [str(days.trade_date.iloc[0])] + days.trade_date.tolist()
            cash = days.realized_equity.to_numpy()
            prior_cash = float(mtm.loc[days.index[0] - 1, "realized_equity"]) if days.index[0] else st.INIT_CAPITAL
            cash_path = np.r_[prior_cash, cash]
            cash_dd = (np.maximum.accumulate(cash_path) - cash_path).max()
            selected = days.loc[(days.trade_date >= day_names[peak]) & (days.trade_date <= day_names[trough])]
            rolls_down = roll.loc[roll.trade_date.between(day_names[peak], day_names[trough])]
            span = max((pd.Timestamp(days.trade_date.iloc[-1]) - pd.Timestamp(days.trade_date.iloc[0])).days / 365.25, 0.25)
            directions = {}
            for direction, name in ((1, "long"), (-1, "short")):
                leg = closed.loc[closed.dir == direction]
                directions[name] = {"trades": len(leg), "pnl": round(float(leg.pnl.sum()), 2)}
            openings = sig.loc[sig.signal.str.contains(r"\b(?:BK|SK)\b", regex=True)]
            exits = sig.loc[sig.signal.str.contains(r"\b(?:BP|SP)\b|全清", regex=True)]
            gaps = []
            era_start = pd.Timestamp(days.trade_date.iloc[0])
            era_end = pd.Timestamp(days.trade_date.iloc[-1])
            flat_from = era_start
            for row in sig.loc[sig.trade_date <= era_end].itertuples():
                if row.Index in openings.index:
                    if flat_from is not None and row.trade_date >= flat_from:
                        gaps.append((row.trade_date - flat_from).days)
                    flat_from = None
                elif row.Index in exits.index:
                    flat_from = max(row.trade_date, era_start)
            if flat_from is not None:
                gaps.append((era_end - flat_from).days)
            summary["periods"][key] = {
                "min_equity": float(eq.min()), "realized_only_drawdown_rmb": round(float(cash_dd), 2),
                "drawdown_peak": day_names[peak], "drawdown_trough": day_names[trough],
                "trough_open_pnl": float(days.unrealized_pnl.iloc[max(0, trough - 1)]),
                "drawdown_roll_exits": len(rolls_down), "drawdown_fees": float(selected.day_fee.sum()),
                "worst_day": str(days.loc[days.daily_mtm_pnl.idxmin(), "trade_date"]),
                "worst_day_pnl": float(days.daily_mtm_pnl.min()),
                "round_trips": len(closed), "trades_per_year": len(closed) / span,
                "max_flat_gap_days": max(gaps, default=0), "directions": directions,
                "signal_rows": len(events), "fees": float(events.fee.sum()),
                "roll_exits": len(roll), "roll_exit_pnl": float(roll.wt8_realized_pnl.sum()),
                "roll_exit_fees": float(roll.fee.sum()), "nearby_switch_reopens": len(reopens),
                "nearby_reopen_fees": sum(float(r.fee) for r in reopens),
                "roll_min_calendar_gap": roll.trade_date.diff().dt.days.min() if len(roll) > 1 else None,
                "reconciled_equity_error": float((events.wt8_equity - events.ledger_equity).abs().max()),
                "year_net_pnl": {
                    k: float(v) for k, v in days.groupby(days.trade_date.str[:4]).daily_mtm_pnl.sum().items()
                },
                "drawdown_booked_pnl_by_direction": {
                    name: float(closed.loc[
                        closed.exit_date.between(day_names[peak], day_names[trough]) &
                        (closed.dir == direction), "pnl"
                    ].sum())
                    for direction, name in ((1, "long"), (-1, "short"))
                },
                "open_days_without_contract_close": int(((days.eod_pos != 0) &
                                                           days.mark_source.ne("contract_close")).sum()),
            }
        min_trades, max_gap = {"1day": (10, 120), "1h": (25, 45)}[tf]
        dev_metrics = summary["periods"]["dev"]
        dev_passes = dev_metrics["trades_per_year"] >= min_trades and dev_metrics["max_flat_gap_days"] <= max_gap
        summary["dev_activity"] = {"passes": dev_passes, "min_trades_per_year": min_trades,
                                   "max_flat_gap_days_allowed": max_gap,
                                   "failure_tag": None if dev_passes else "Type_G_Sparse_Signals"}
        diagnostic_path = OUT / f"wt8_r1_{tf}_{path.stem}.json"
        diagnostic_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        mtm.to_csv(OUT / f"wt8_r1_{tf}_{path.stem}_daily_mtm.csv", index=False, encoding="utf-8-sig")
        trades.to_csv(OUT / f"wt8_r1_{tf}_{path.stem}_trades.csv", index=False, encoding="utf-8-sig")
        print(tf, path.name, result["eras"], summary["dev_activity"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    main(args.fetch)
