"""PVC direction attribution, freeze manifest, and single WT8 Holdout audit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[4]))
import research_engine as re
import sop_toolkit as st
from pvc_stage2 import ACTIVITY, START, COST, base_positions, max_flat_days
from pvc_stage3 import filter_conditions
from pvc_wt8_stage2 import MARKS, fetch_contract

SYM = "PVC主连"
MULT = 5
INITIAL = 500_000
EARLY_END = pd.Timestamp("2016-01-01")
FREEZE = OUT / "stage4_freeze.json"
RECEIPT = OUT / "stage4_holdout_receipt.json"
CASES = (
    ("1day", "SHOCK_CONT_2S_H5_LS", "SHOCK_CONT_2S_H5", "none"),
    ("1day", "TSMOM10_LS_R2", "TSMOM10", "none"),
    ("1h", "TSMOM40_LS_R2", "TSMOM40", "none"),
    ("1h", "TSMOM40_OBV30_EVENT_GATE_LS_R3", "TSMOM40", "event_gate"),
)


def bars_path(tf):
    return st.FEATURE_DIR / SYM / tf / "ts_features.csv"


def model_path(tf, stem, suffix):
    return bars_path(tf).parent / "wt8_test" / f"{stem}.{suffix}"


def profiles():
    dossier = json.loads((OUT / "dev_dossier.json").read_text(encoding="utf-8"))
    return {tf: part["stat_profile_dev"] for tf, part in dossier["timeframes"].items()}


def trading_days(times, tf):
    ts = pd.DatetimeIndex(pd.to_datetime(times)).tz_localize(None)
    return re.map_futures_trading_day(ts) if tf == "1h" else ts.normalize()


def market_close(bars, tf):
    return bars.groupby(trading_days(bars.datetime, tf)).close.last().sort_index()


def fixed_exposure_stats(pnl, dates):
    pnl = np.asarray(pnl, dtype=float)
    df = pd.DataFrame({"daily_mtm_pnl": pnl, "trade_date": dates.strftime("%Y-%m-%d")})
    return st._summarize_mtm_slice(df, INITIAL)


def leg_ledger(signals, mtm):
    """Assign realized PnL, fees, and daily marks to the opening side of each WT8 leg."""
    events = {date: list(rows.itertuples(index=False)) for date, rows in signals.groupby("trade_day")}
    balance = np.zeros(2)
    previous = np.zeros(2)
    pos, entry = 0, 0.0
    legs, rows = [], []
    for day in mtm.itertuples(index=False):
        closes, opens = np.zeros(2, dtype=int), np.zeros(2, dtype=int)
        for event in events.get(pd.Timestamp(day.trade_date), ()):
            rpnl = event.wt8_realized_pnl
            new_pos = st._target_pos_after_wt8_signal(pos, event.signal)
            if new_pos == pos:
                if event.fee or (np.isfinite(rpnl) and rpnl != 0):
                    raise ValueError(f"Unattributed WT8 event {event.datetime} {event.signal}")
                continue
            reversal = bool(pos and new_pos)
            fee_per_leg = event.fee / (2 if reversal else 1)
            if pos:
                side = int(pos < 0)
                gross = rpnl if np.isfinite(rpnl) else pos * MULT * (event.price - entry)
                balance[side] += gross - fee_per_leg
                closes[side] += 1
                legs.append({"exit_time": event.datetime, "trade_date": day.trade_date,
                             "direction": pos, "gross_pnl": gross})
            if new_pos:
                side = int(new_pos < 0)
                balance[side] -= fee_per_leg
                opens[side] += 1
                entry = event.price
            pos = new_pos
        current = balance.copy()
        if pos:
            current[int(pos < 0)] += day.unrealized_pnl
        pnl = current - previous
        rows.append((pd.Timestamp(day.trade_date), *pnl, *opens, *closes, pos))
        previous = current
    ledger = pd.DataFrame(rows, columns=["date", "LongOnly", "ShortOnly", "open_long", "open_short",
                                         "close_long", "close_short", "pos"]).set_index("date")
    ledger["LS"] = ledger.LongOnly + ledger.ShortOnly
    np.testing.assert_allclose(ledger.LS, mtm.daily_mtm_pnl, atol=0.02, rtol=0)
    return ledger, pd.DataFrame(legs)


def period_metrics(ledger, main, start, end):
    market = main.diff().mul(MULT).rename("buy_hold_pnl")
    in_period = ledger.loc[start:end].copy()
    aligned = pd.concat([in_period, market], axis=1, join="inner").loc[start:end].dropna(subset=["buy_hold_pnl"])
    if len(aligned) < 2:
        raise ValueError("Insufficient joint benchmark and equity days")
    pos_prev = ledger.pos.shift(fill_value=0).reindex(aligned.index)
    base_pnl = aligned.buy_hold_pnl
    output = {"start": str(aligned.index[0].date()), "end": str(aligned.index[-1].date()),
              "Buy&Hold": fixed_exposure_stats(base_pnl, aligned.index),
              "Sell&Hold": fixed_exposure_stats(-base_pnl, aligned.index),
              "unmatched_signal_days": int(len(in_period.index.difference(aligned.index)))}
    for direction, positions in (("LS", pos_prev), ("LongOnly", pos_prev.clip(lower=0)),
                                 ("ShortOnly", pos_prev.clip(upper=0))):
        exposure = float(positions.mean())
        period_pnl = aligned[direction]
        matched = base_pnl * exposure
        alpha = period_pnl - matched
        output[direction] = {
            **fixed_exposure_stats(period_pnl, aligned.index),
            "signed_exposure": exposure,
            "matched_hold_pnl": float(matched.sum()),
            "net_timing_alpha": float(alpha.sum()),
            "position_return_covariance_pnl": float(((positions - exposure) * base_pnl).sum()),
            "closed_trades": int(aligned.close_long.sum() if direction == "LongOnly" else
                                 aligned.close_short.sum() if direction == "ShortOnly" else
                                 (aligned.close_long + aligned.close_short).sum()),
        }
    gross = output["LS"]["net_pnl"]
    if not np.isclose(gross, output["LongOnly"]["net_pnl"] + output["ShortOnly"]["net_pnl"], atol=0.03):
        raise ValueError("Directional legs do not reconcile to LS")
    bear = aligned.buy_hold_pnl < 0
    full_month = base_pnl.groupby(base_pnl.index.to_period("M")).sum()
    bear_month = aligned.index.to_period("M").isin(full_month[full_month < 0].index)
    output["bear_protection"] = {
        "down_days": int(bear.sum()), "short_down_day_pnl": float(aligned.ShortOnly.loc[bear].sum()),
        "down_months": int((full_month < 0).sum()),
        "market_down_month_pnl": float(aligned.buy_hold_pnl.loc[bear_month].sum()),
        "long_down_month_pnl": float(aligned.LongOnly.loc[bear_month].sum()),
        "short_down_month_pnl": float(aligned.ShortOnly.loc[bear_month].sum()),
        "ls_down_month_pnl": float(aligned.LS.loc[bear_month].sum()),
    }
    for episode, first, last in (("2018_Q4", "2018-10-01", "2018-12-31"),
                                 ("2021_peak_unwind", "2021-10-15", "2022-10-31")):
        part = aligned.loc[first:last]
        if len(part):
            output["bear_protection"][episode] = part[["buy_hold_pnl", "LongOnly", "ShortOnly", "LS"]].sum().to_dict()
    return output


def activity(ledger, signals, start, end):
    part = ledger.loc[start:end]
    span = (part.index[-1] - part.index[0]).days / 365.25
    result = {}
    states = []
    current = 0
    for event in signals.itertuples(index=False):
        current = st._target_pos_after_wt8_signal(current, event.signal)
        states.append(current)
    window_start = max(pd.Timestamp(start), part.index[0])
    window_end = pd.Timestamp(end) + pd.Timedelta(hours=15)
    active_events = signals.datetime.between(window_start, window_end)
    prior = np.flatnonzero(signals.datetime < window_start)
    pos = np.r_[states[prior[-1]] if len(prior) else 0, np.array(states)[active_events], 0]
    dt = [window_start, *signals.loc[active_events, "datetime"], window_end]
    for mode in re.DIRECTION_MODES:
        target = re.apply_direction_mode(pos, mode)
        opens = part.open_long if mode == "LongOnly" else (
            part.open_short if mode == "ShortOnly" else part.open_long + part.open_short
        )
        gap = max_flat_days(pd.DataFrame({"datetime": dt, "pos": target}))
        result[mode] = {"opens": int(opens.sum()), "trades_per_year": float(opens.sum() / span),
                        "longest_flat_calendar_days": gap}
    return result


def python_comparison(dev, tf, base, gate):
    pos = dict(base_positions(dev, tf))[base]
    if gate != "none":
        _, bl, bs = next(row for row in filter_conditions(dev) if row[0] == "OBV30")
        pos = st.apply_gate_structure(pos, bl, bs, gate)
    ann = re.estimate_train_ann_factor(dev, len(dev), tf)
    dt = dev.datetime.astype(str).to_numpy()
    op, cl = dev.open.to_numpy(), dev.close.to_numpy()
    result = {}
    for mode in re.DIRECTION_MODES:
        target = re.apply_direction_mode(pos, mode)
        eq, trades, summary = re.simulate_1lot_ledger(
            target, dt, op, cl, START, len(dev), ann, multiplier=MULT, cost_per_side=COST,
        )
        pnl = re.calc_bar_trade_stats(eq, trades, ann, 5 if tf == "1day" else 8)
        exp = float(np.mean(target[START:-1]))
        beta = st._eval_weighted_exposure_series(
            np.full(len(dev), exp), op, cl, START, len(dev), ann,
        )["total_pnl"] * MULT
        result[mode] = {"net_pnl": summary["total_pnl"], "sharpe": pnl["daily_sharpe"],
                        "matched_hold_pnl": beta, "net_timing_alpha": summary["total_pnl"] - beta,
                        "trades": summary["n_trades"], "longest_flat_calendar_days": max_flat_days(eq)}
    return result


def wt8_audit(tf, stem, signals, marks, main, dev_end, *, holdout_start=None, final_end=None):
    signals["trade_day"] = trading_days(signals.datetime, tf)
    booked = INITIAL + (signals.wt8_realized_pnl.fillna(0) - signals.fee).cumsum()
    recon_error = float((booked - signals.wt8_equity).abs().max())
    if not np.isfinite(recon_error) or recon_error > 1:
        raise ValueError(f"{stem}: WT8 booked equity difference {recon_error}")
    mark_days = pd.to_datetime(marks.datetime)
    valid_day = (mark_days < main.index[0]) | mark_days.isin(main.index)
    clean_marks = marks.loc[valid_day & marks.close.gt(0)]
    daily = main.rename("close").rename_axis("datetime").reset_index()
    result = st.evaluate_wt8_csv_by_eras(
        signals, daily, dev_end, multiplier=MULT, init_capital=INITIAL,
        reveal_holdout=holdout_start is not None, holdout_start_date=holdout_start,
        evaluation_end_date=final_end, contract_ohlc=clean_marks,
    )
    mtm = result["mtm_df"]
    ledger, legs = leg_ledger(signals, mtm)
    return result["eras"], mtm, ledger, legs, recon_error


def dev_phase():
    static_marks = pd.read_csv(MARKS)
    reports = {}
    for tf, stem, base, gate in CASES:
        profile = profiles()[tf]
        cutoff = pd.Timestamp(profile["as_of_date"]).strftime("%Y-%m-%d")
        dev = st._read_dev_csv_prefix(bars_path(tf), profile["dev_bars"])
        if dev.datetime.iloc[-1] != profile["as_of_date"]:
            raise ValueError(f"{tf} Dev boundary drift")
        main = market_close(dev, tf).loc[:cutoff]
        sig = st._parse_wt8_signal_rows(model_path(tf, stem, "csv"), end_date=cutoff)
        marks = static_marks.loc[static_marks.datetime <= cutoff]
        eras, mtm, ledger, _, recon_error = wt8_audit(tf, stem, sig, marks, main, cutoff)
        reports[stem] = {"timeframe": tf, "wt8_eras": eras,
                         "direction_attribution": period_metrics(ledger, main, EARLY_END, cutoff),
                         "activity": activity(ledger, sig, EARLY_END, cutoff),
                         "full_dev_legs": {
                             mode: fixed_exposure_stats(ledger.loc[EARLY_END:cutoff, mode],
                                                        ledger.loc[EARLY_END:cutoff].index)
                             for mode in re.DIRECTION_MODES
                         },
                         "python_direction_comparison": python_comparison(dev, tf, base, gate),
                         "fallback_marks_dev": int(((mtm.trade_date >= "2016-01-01") & mtm.eod_pos.ne(0) &
                                                     mtm.mark_source.ne("contract_close")).sum()),
                         "cash_reconciliation_max_error": recon_error}
    (OUT / "stage4_dev_direction.json").write_text(json.dumps(reports, indent=2, allow_nan=False),
                                                   encoding="utf-8")
    for stem, data in reports.items():
        direction = data["direction_attribution"]
        print(stem, data["wt8_eras"]["dev_window"], data["activity"])
        print({m: (direction[m]["net_pnl"], direction[m]["daily_mtm_sharpe"],
                   round(direction[m]["net_timing_alpha"])) for m in re.DIRECTION_MODES},
              direction["bear_protection"])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, obj, mode="w"):
    with path.open(mode, encoding="utf-8") as file:
        json.dump(obj, file, indent=2, ensure_ascii=False, allow_nan=False)


def freeze_phase():
    if RECEIPT.exists():
        raise FileExistsError(RECEIPT)
    dev_path = OUT / "stage4_dev_direction.json"
    dev_result = json.loads(dev_path.read_text(encoding="utf-8"))
    candidates = []
    binding = profiles()
    dispositions = {
        "SHOCK_CONT_2S_H5_LS": ("FROZEN_LS", "Best daily WT8 Dev Sharpe; both single legs fail activity."),
        "TSMOM10_LS_R2": ("REJECTED_DEV", "Lower WT8 Dev Sharpe (0.503 vs 0.915) and larger drawdown (2.78% vs 1.48%)."),
        "TSMOM40_LS_R2": ("FROZEN_LS", "Positive corrected WT8 Dev net, meets activity, short side protects down months."),
        "TSMOM40_OBV30_EVENT_GATE_LS_R3": (
            "REJECTED_DEV_TYPE_G", "WT8 Dev flat for 50 days, below bare A on net and Sharpe."
        ),
    }
    for tf, stem, _, gate in CASES:
        status, reason = dispositions[stem]
        stats = dev_result[stem]
        if status == "FROZEN_LS":
            tpy, gap = ACTIVITY[tf]
            assert stats["activity"]["LS"]["trades_per_year"] >= tpy
            assert stats["activity"]["LS"]["longest_flat_calendar_days"] <= gap
            assert stats["wt8_eras"]["dev_window"]["net_pnl"] > 0
        candidates.append({
            "timeframe": tf, "candidate": stem, "direction": "LS", "gate": gate,
            "dev_end_date": binding[tf]["as_of_date"][:10],
            "holdout_start_idx": binding[tf]["holdout_start_idx"], "dev_disposition": status,
            "reason": reason, "source_sha256": sha(model_path(tf, stem, "txt")),
            "signal_export_sha256": sha(model_path(tf, stem, "csv")),
        })
    manifest = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "portfolio_assumption": "One lot, PVC 5 tonnes/lot, initial 500000 RMB, WT8 actual fees.",
        "end_policy": "Cap at complete joint OHLC session. Score from holdout_start_idx; omit "
                      "a partially held hourly start trading day. Carry positions across purge.",
        "criteria": {"min_holdout_sharpe_exclusive": 0.15, "require_positive_net": True,
                     "require_positive_exposure_adjusted_net_on_matched_days": True},
        "threshold_precedent": "jm_stage4_wt8_final_audit.py uses WT8 Sharpe > 0.15.",
        "dev_report_sha256": sha(dev_path), "candidates": candidates,
        "data_paths": {tf: str(bars_path(tf)) for tf in ACTIVITY},
        "audit_source_sha256": sha(Path(__file__)),
        "mtm_source_sha256": sha(Path(st.__file__)),
    }
    write_json(FREEZE, manifest, mode="x")
    for candidate in candidates:
        v = dev_result[candidate["candidate"]]["wt8_eras"]["dev_window"]
        st.log_research_trial(
            SYM, candidate["timeframe"], "Stage4_Dev_Freeze", candidate["candidate"], candidate["gate"],
            "LS", candidate["dev_disposition"], dev_sharpe=v["daily_mtm_sharpe"],
            dev_calmar=v["daily_mtm_calmar"], reason=candidate["reason"],
        )
    print("Freeze recorded", [(x["candidate"], x["dev_disposition"]) for x in candidates])


def holdout_dates(bars, tf, start_idx, shared_end):
    days = trading_days(bars.datetime, tf)
    start = days[start_idx]
    if days[start_idx - 1] == start:
        start = days[days > start][0]
    end = min(days[-1], shared_end)
    if start >= end:
        raise ValueError(f"{tf} Holdout is too short")
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def fetch_marks(sig, end, cache):
    contracts = sorted(sig.loc[sig.trade_day >= "2025-03-01", "contract"].unique())
    with ThreadPoolExecutor(max_workers=8) as pool:
        batches = list(pool.map(fetch_contract, contracts, [end] * len(contracts)))
    added = pd.DataFrame([row for batch in batches for row in batch], columns=cache.columns)
    return pd.concat([cache, added]).drop_duplicates(["datetime", "contract"], keep="last")


def final_phase():
    if RECEIPT.exists():
        raise FileExistsError("Stage 4 Holdout already evaluated; use the recorded results")
    manifest = json.loads(FREEZE.read_text(encoding="utf-8"))
    if manifest["audit_source_sha256"] != sha(Path(__file__)) or manifest["mtm_source_sha256"] != sha(Path(st.__file__)):
        raise ValueError("Frozen audit sources changed")
    dev_result = json.loads((OUT / "stage4_dev_direction.json").read_text(encoding="utf-8"))
    if sha(OUT / "stage4_dev_direction.json") != manifest["dev_report_sha256"]:
        raise ValueError("Frozen Dev report changed")
    frozen = [c for c in manifest["candidates"] if c["dev_disposition"] == "FROZEN_LS"]
    for c in frozen:
        tf, stem = c["timeframe"], c["candidate"]
        if sha(model_path(tf, stem, "txt")) != c["source_sha256"] or sha(model_path(tf, stem, "csv")) != c["signal_export_sha256"]:
            raise ValueError(f"{stem}: frozen model/export changed")
    daily_bars = pd.read_csv(bars_path("1day"))
    full_bars = {"1day": daily_bars, "1h": pd.read_csv(bars_path("1h"))}
    shared_end = trading_days(daily_bars.datetime, "1day")[-1]
    marks_cache = pd.read_csv(MARKS)
    results = {}
    summary_rows = []
    for c in frozen:
        tf, stem, cutoff = c["timeframe"], c["candidate"], c["dev_end_date"]
        bars = full_bars[tf]
        holdout_start, final_end = holdout_dates(bars, tf, c["holdout_start_idx"], shared_end)
        main = market_close(bars, tf).loc[:final_end]
        signals = st._parse_wt8_signal_rows(model_path(tf, stem, "csv"), end_date=final_end)
        signals["trade_day"] = trading_days(signals.datetime, tf)
        marks = fetch_marks(signals, final_end, marks_cache)
        marks = marks.loc[marks.datetime <= final_end]
        eras, mtm, ledger, _, recon_error = wt8_audit(
            tf, stem, signals, marks, main, cutoff, holdout_start=holdout_start, final_end=final_end,
        )
        holdout = eras["holdout_once"]
        directions = period_metrics(ledger, main, holdout_start, final_end)
        if holdout["n_days"] < 2:
            raise ValueError(f"{stem}: missing Holdout days")
        passed = (holdout["net_pnl"] > 0 and
                  holdout["daily_mtm_sharpe"] > manifest["criteria"]["min_holdout_sharpe_exclusive"] and
                  directions["LS"]["net_timing_alpha"] > 0)
        fallback = int((mtm.trade_date.between(holdout_start, final_end) &
                        mtm.eod_pos.ne(0) & mtm.mark_source.ne("contract_close")).sum())
        verdict = "HOLDOUT_PASS" if passed else "HOLDOUT_NO_GO"
        results[stem] = {"timeframe": tf, "direction": "LS", "verdict": verdict,
                         "holdout": holdout, "direction_attribution": directions,
                         "fallback_marks_holdout": fallback, "cash_reconciliation_max_error": recon_error}
        summary_rows.append({
            "timeframe": tf, "candidate": stem, "direction": "LS", "verdict": verdict,
            "holdout_start": holdout_start, "holdout_end": final_end, "holdout_days": holdout["n_days"],
            "holdout_pnl_rmb": holdout["net_pnl"], "holdout_sharpe": holdout["daily_mtm_sharpe"],
            "holdout_max_dd_pct": holdout["max_dd_pct"], "holdout_calmar": holdout["daily_mtm_calmar"],
            "buy_hold_pnl_rmb": directions["Buy&Hold"]["net_pnl"],
            "matched_hold_pnl_rmb": directions["LS"]["matched_hold_pnl"],
            "net_alpha_rmb": directions["LS"]["net_timing_alpha"],
            "wt8_long_leg_pnl_rmb": directions["LongOnly"]["net_pnl"],
            "wt8_short_leg_pnl_rmb": directions["ShortOnly"]["net_pnl"],
            "short_down_month_pnl_rmb": directions["bear_protection"]["short_down_month_pnl"],
            "contract_mark_fallback_days": fallback,
        })
    write_json(RECEIPT, {"revealed_at_utc": datetime.now(timezone.utc).isoformat(),
                         "freeze_sha256": sha(FREEZE), "results": results}, mode="x")
    pd.DataFrame(summary_rows).to_csv(OUT / "stage4_frozen_holdout_results.csv", index=False, encoding="utf-8-sig")
    for c in frozen:
        tf, stem = c["timeframe"], c["candidate"]
        r = results[stem]
        h = r["holdout"]
        d = dev_result[stem]["wt8_eras"]["dev_window"]
        alpha = r["direction_attribution"]["LS"]["net_timing_alpha"]
        st.log_research_trial(
            SYM, tf, "Stage4_WT8_Final", stem, c["gate"], "LS", r["verdict"],
            dev_sharpe=d["daily_mtm_sharpe"], dev_calmar=d["daily_mtm_calmar"],
            reason=(f"ONE_SHOT {h['start']} through {h['end']}, net={h['net_pnl']:.2f} RMB, "
                    f"Sharpe={h['daily_mtm_sharpe']:.4f}, DD={h['max_dd_pct']:.2f}%, "
                    f"matched net timing alpha={alpha:.2f} RMB"),
        )
    print(pd.DataFrame(summary_rows).to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("dev", "freeze", "final"))
    args = parser.parse_args()
    {"dev": dev_phase, "freeze": freeze_phase, "final": final_phase}[args.phase]()
