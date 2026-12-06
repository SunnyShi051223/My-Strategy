"""Freeze the aluminum WT8 candidates on Dev, then run the sealed audit once."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[4]))
import sop_toolkit as st
from research_engine import map_futures_trading_day
from al_stage3_dev import wt8_events_through

SYM = "沪铝主连"
INITIAL, MULT = 500_000, 5
START = pd.Timestamp("2016-01-01")
ACTIVITY = {"1day": (10, 120), "1h": (25, 45)}
CASES = (
    ("1day", "TSMOM(20)_LS_Stage1_Explore", "LS", True),
    ("1day", "BREAKOUT(10)_LS_Stage1_Explore", "LS", True),
    ("1h", "GAP_CONT(1.5S,5)_LS_Stage1_Explore", "LS", False),
    ("1h", "GAP_REVERT(1.5S,5)_LS_Stage1_Explore", "LS", False),
    ("1h", "GAP_CONT(1.5S,5)_ShortOnly_Stage2", "ShortOnly", True),
    ("1h", "GAP_REVERT(1.5S,5)_ShortOnly_Stage2", "ShortOnly", True),
)
FREEZE = OUT / "stage4_freeze.json"
RECEIPT = OUT / "stage4_holdout_receipt.json"
DEV_REPORT = OUT / "stage4_dev_direction.json"
SUMMARY = OUT / "stage4_frozen_holdout_results.csv"


def bars_path(tf):
    return st.FEATURE_DIR / SYM / tf / "ts_features.csv"


def model_path(tf, stem, ext):
    return bars_path(tf).parent / "wt8_test" / f"{stem}.{ext}"


def profiles():
    dossier = json.loads((OUT / "dev_dossier.json").read_text(encoding="utf-8"))
    return {tf: row["stat_profile_dev"] for tf, row in dossier["timeframes"].items()}


def timestamps(values):
    return pd.DatetimeIndex(pd.to_datetime(values)).tz_localize(None)


def trading_days(times, tf, calendar):
    times = timestamps(times)
    if tf == "1day":
        return times.normalize()
    # Next listed session for the evening bars, including holidays.
    dates = times.normalize()
    indices = calendar.searchsorted(dates, side="right")
    evening = times.hour >= 20
    rolled = np.full(len(times), np.datetime64("NaT"), dtype="datetime64[ns]")
    valid = evening & (indices < len(calendar))
    rolled[valid] = calendar.values[indices[valid]]
    before_market = evening & (dates < calendar[0])
    rolled[before_market] = map_futures_trading_day(times[before_market]).values
    return dates.where(~evening, pd.DatetimeIndex(rolled))


def read_dev():
    result = {}
    for tf, profile in profiles().items():
        bars = st._read_dev_csv_prefix(bars_path(tf), profile["dev_bars"])
        if bars.datetime.iloc[-1] != profile["as_of_date"]:
            raise ValueError(f"{tf} has moved from its sealed Dev boundary")
        result[tf] = bars
    return result


def summarize(pnl):
    return st._summarize_mtm_slice(pd.DataFrame({
        "trade_date": pnl.index.strftime("%Y-%m-%d"), "daily_mtm_pnl": pnl.to_numpy(),
    }), INITIAL)


def audit(tf, signals, bars, market, start, end, dev_cutoff, reveal):
    if signals.empty or signals.wt8_equity.isna().any():
        raise ValueError("Missing WT8 executions or booked equity")
    booked = INITIAL + (signals.wt8_realized_pnl.fillna(0) - signals.fee).cumsum()
    reconciliation = float((booked - signals.wt8_equity).abs().max())
    if reconciliation > 1:
        raise ValueError(f"WT8 booked equity mismatch: {reconciliation}")

    signals = signals.copy()
    # Feed actual exchange dates
    # at midnight so it does not apply its weekend-only night shift a second time.
    events = signals.assign(trade_day=trading_days(signals.datetime, tf, market.index))
    events = events.loc[events.trade_day.notna() & events.trade_day.le(end)]
    marks = market.rename("close").rename_axis("datetime").reset_index()
    result = st.evaluate_wt8_csv_by_eras(
        events.assign(datetime=events.trade_day), marks, str(dev_cutoff.date()),
        multiplier=MULT, init_capital=INITIAL, reveal_holdout=reveal,
        holdout_start_date=str(start.date()) if reveal else None,
        evaluation_end_date=str(end.date()) if reveal else None,
    )
    mtm = result["mtm_df"]
    grouped = {day: group.itertuples(index=False) for day, group in events.groupby("trade_day")}
    balance, previous = np.zeros(2), np.zeros(2)
    pos, entry = 0, 0.0
    rows, transitions = [], []
    for day in mtm.itertuples(index=False):
        date = pd.Timestamp(day.trade_date)
        closes = np.zeros(2, dtype=int)
        for event in grouped.get(date, ()):
            nxt = st._target_pos_after_wt8_signal(pos, event.signal)
            if nxt == pos:
                if event.fee or pd.notna(event.wt8_realized_pnl) and event.wt8_realized_pnl != 0:
                    raise ValueError(f"Unattributed execution {event.datetime} {event.signal}")
                continue
            fee = event.fee / (2 if pos and nxt else 1)
            if pos:
                side = int(pos < 0)
                pnl = event.wt8_realized_pnl
                if pd.isna(pnl):
                    pnl = pos * MULT * (event.price - entry)
                balance[side] += pnl - fee
                closes[side] += 1
            if nxt:
                balance[int(nxt < 0)] -= fee
                entry = event.price
            pos = nxt
            transitions.append((event.datetime, pos))
        equity = balance.copy()
        if pos:
            equity[int(pos < 0)] += day.unrealized_pnl
        rows.append((date, *(equity - previous), *closes, pos))
        previous = equity

    ledger = pd.DataFrame(rows, columns=["date", "LongOnly", "ShortOnly", "long_closes",
                                         "short_closes", "pos"]).set_index("date")
    ledger["LS"] = ledger.LongOnly + ledger.ShortOnly
    np.testing.assert_allclose(ledger.LS, mtm.daily_mtm_pnl, atol=0.02, rtol=0)
    market_pnl = market.diff().mul(MULT).rename("market_pnl")
    aligned = ledger.join(market_pnl, how="inner").loc[start:end].dropna(subset=["market_pnl"])
    if len(aligned) < 2:
        raise ValueError("Insufficient matched market/equity days")

    trade_clock = pd.DatetimeIndex([time for time, _ in transitions])
    states = np.asarray([side for _, side in transitions], dtype=int)
    bar_clock = timestamps(bars.datetime)
    bar_days = trading_days(bar_clock, tf, market.index)
    mask = (bar_days >= start) & (bar_days <= end)
    clock_index = trade_clock.searchsorted(bar_clock[mask], side="right")
    bar_pos = np.r_[0, states][clock_index]
    native_by_day = pd.Series(bar_pos, index=bar_days[mask])
    left, right = bar_clock[mask][0], bar_clock[mask][-1]
    changes = (trade_clock >= left) & (trade_clock <= right)
    activity_times = pd.DatetimeIndex([left, *trade_clock[changes], right])
    activity_states = np.r_[np.r_[0, states][trade_clock.searchsorted(left, side="left")], states[changes]]
    summary = {
        "Buy&Hold": summarize(aligned.market_pnl),
        "Sell&Hold": summarize(-aligned.market_pnl),
        "wt8_booked_equity_max_error": reconciliation,
        "position_days_using_main_close": int(aligned.pos.ne(0).sum()),
        "unmatched_event_days": int(len(ledger.loc[start:end].index.difference(aligned.index))),
        "last_wt8_signal_day": str(events.trade_day.max().date()),
    }
    for direction, position in (("LS", native_by_day), ("LongOnly", native_by_day.clip(lower=0)),
                                ("ShortOnly", native_by_day.clip(upper=0))):
        exposure = float(position.mean())
        daily_exposure = position.groupby(level=0).mean().reindex(aligned.index).fillna(0)
        beta = aligned.market_pnl * exposure
        net = aligned[direction]
        counts = aligned.long_closes if direction == "LongOnly" else (
            aligned.short_closes if direction == "ShortOnly" else aligned.long_closes + aligned.short_closes
        )
        active = activity_states != 0 if direction == "LS" else (
            activity_states > 0 if direction == "LongOnly" else activity_states < 0
        )
        flat = pd.Series(activity_times[1:] - activity_times[:-1]).where(~active)
        runs = flat.groupby(np.cumsum(active)).sum()
        longest = runs.max().total_seconds() / 86400 if len(runs) else 0.0
        years = max((right - left).days / 365.25, 0.25)
        summary[direction] = {
            **summarize(net), "signed_bar_exposure": exposure,
            "matched_hold_pnl": float(beta.sum()), "matched_hold_sharpe": summarize(beta)["daily_mtm_sharpe"],
            "net_exposure_adjusted_pnl": float((net - beta).sum()),
            "daily_position_return_covariance_pnl": float(((daily_exposure - exposure) * aligned.market_pnl).sum()),
            "n_closed_legs": int(counts.sum()), "closed_legs_per_year": float(counts.sum() / years),
            "longest_flat_days": longest,
        }
    months = aligned.market_pnl.groupby(aligned.index.to_period("M")).sum()
    # Partial first/last months excluded from the bear-market regime comparison.
    complete_months = months.iloc[1:-1]
    down = complete_months[complete_months < 0].index
    bear = aligned.loc[aligned.index.to_period("M").isin(down)]
    crisis = aligned.loc["2021-10-18":"2022-10-31"]
    cols = ["market_pnl", "LongOnly", "ShortOnly", "LS"]
    summary["bear_protection"] = {
        "down_complete_months": len(down), "down_month_pnl": bear[cols].sum().to_dict(),
        "2021-10-18_to_2022-10-31_pnl": crisis[cols].sum().to_dict() if len(crisis) else None,
    }
    if reveal:
        raw = result["eras"]["holdout_once"]
        summary["toolkit_holdout_net_pnl"] = raw["net_pnl"]
    return summary


def write_json(path, obj, mode="w"):
    with path.open(mode, encoding="utf-8") as file:
        json.dump(obj, file, indent=2, ensure_ascii=False, allow_nan=False)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dev_phase():
    if FREEZE.exists() or RECEIPT.exists():
        raise FileExistsError("Stage 4 freeze/receipt already exists")
    frames = read_dev()
    # Hourly Dev extends beyond the separate daily Dev. Map holiday/night
    # sessions using its own daytime dates, and mark using its own final bars.
    report = {}
    for tf, stem, direction, eligible in CASES:
        bars = frames[tf]
        clock = timestamps(bars.datetime)
        cutoff = clock[-1]
        calendar = clock[(clock.hour >= 8) & (clock.hour < 20)].normalize().unique() if tf == "1h" else clock.normalize()
        market = bars.groupby(trading_days(clock, tf, calendar)).close.last().sort_index()
        # Hourly timestamps label the start of the bar. The 14:00 bar is
        # the terminal daytime hour; its close is inside the sealed prefix.
        end = market.index[-1]
        sig = wt8_events_through(model_path(tf, stem, "csv"), str(cutoff))
        report[stem] = {"timeframe": tf, "direction": direction, "eligible": eligible,
                        "exact_dev_cutoff": str(cutoff),
                        **audit(tf, sig, bars, market, START, end, end, False)}
    write_json(DEV_REPORT, report)
    for name, row in report.items():
        stats = row[row["direction"]]
        print(name, {key: stats[key] for key in ("net_pnl", "daily_mtm_sharpe", "net_exposure_adjusted_pnl",
                                                "closed_legs_per_year", "longest_flat_days")})


def freeze_phase():
    if FREEZE.exists() or RECEIPT.exists():
        raise FileExistsError("Stage 4 freeze/receipt already exists")
    report = json.loads(DEV_REPORT.read_text(encoding="utf-8"))
    candidates = []
    for tf in ACTIVITY:
        eligible = []
        for name, row in report.items():
            if row["timeframe"] != tf:
                continue
            mode = row["direction"]
            d = row[mode]
            min_trades, max_gap = ACTIVITY[tf]
            if not row["eligible"]:
                status, reason = "REJECTED_PRIOR_STAGE", "Prior Stage 2 rejection of hourly LS."
            elif d["closed_legs_per_year"] < min_trades or d["longest_flat_days"] > max_gap:
                status, reason = "REJECTED_DEV_TYPE_G", "Dev activity threshold failed."
            elif min(d["net_pnl"], d["net_exposure_adjusted_pnl"], d["daily_mtm_sharpe"]) <= 0:
                status, reason = "REJECTED_DEV", "Dev net, exposure-adjusted net and Sharpe must all be positive."
            else:
                status, reason = "REJECTED_DEV_RANK", "Lower Dev WT8 daily MTM Sharpe than the admitted base."
                eligible.append((d["daily_mtm_sharpe"], name))
            candidates.append({"timeframe": tf, "candidate": name, "direction": mode,
                               "disposition": status, "reason": reason})
        if eligible:
            name = max(eligible)[1]
            frozen = next(row for row in candidates if row["candidate"] == name)
            frozen.update(disposition="FROZEN", reason="Top WT8 Dev daily MTM Sharpe among eligible bases.",
                          formula_sha=sha(model_path(tf, name, "txt")), export_sha=sha(model_path(tf, name, "csv")))
    manifest = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "dev_report_sha": sha(DEV_REPORT), "audit_sha": sha(Path(__file__)), "toolkit_sha": sha(Path(st.__file__)),
        "dossier_sha": sha(OUT / "dev_dossier.json"), "criteria": {
            "net_pnl_gt": 0, "daily_mtm_sharpe_gt": 0.15, "net_exposure_adjusted_pnl_gt": 0,
        },
        "basis": "PVC/focal-coal Stage 4 precedent; WT8 one lot, 5 tonnes, actual reported fees, RMB 500000.",
        "period_policy": "Start at sealed bar index, omit incomplete hourly opening trade day. "
                         "Carry positions through purge. End at last complete joint market day. "
                         "WT8 exports were supplied as full-history runs; carry the last target "
                         "through days without an execution. Mark with main-continuous closes.",
        "candidates": candidates,
    }
    write_json(FREEZE, manifest, "x")
    for row in candidates:
        name, tf, mode = row["candidate"], row["timeframe"], row["direction"]
        s = report[name][mode]
        st.log_research_trial(SYM, tf, "Stage4_Dev_Freeze", name, "none", mode, row["disposition"],
                              dev_sharpe=s["daily_mtm_sharpe"], dev_calmar=s["daily_mtm_calmar"],
                              alpha_vs_exp_hold=s["net_exposure_adjusted_pnl"], reason=row["reason"])
    print([(row["candidate"], row["disposition"]) for row in candidates])


def publish(receipt):
    report = json.loads(DEV_REPORT.read_text(encoding="utf-8"))
    results = []
    for row in receipt["results"]:
        name, mode, tf = row["candidate"], row["direction"], row["timeframe"]
        s = row["metrics"][mode]
        results.append({
            "timeframe": tf, "candidate": name, "direction": mode, "verdict": row["verdict"],
            **s, "buy_hold_pnl": row["metrics"]["Buy&Hold"]["net_pnl"],
            "long_leg_pnl": row["metrics"]["LongOnly"]["net_pnl"],
            "short_leg_pnl": row["metrics"]["ShortOnly"]["net_pnl"],
            "short_down_month_pnl": row["metrics"]["bear_protection"]["down_month_pnl"]["ShortOnly"],
        })
        dev = report[name][mode]
        trials = pd.read_csv(OUT / "research_trials.csv")
        recorded = trials.stage.eq("Stage4_WT8_Final") & trials.candidate_name.eq(name)
        if not recorded.any():
            st.log_research_trial(
                SYM, tf, "Stage4_WT8_Final", name, "none", mode, row["verdict"],
                dev_sharpe=dev["daily_mtm_sharpe"], dev_calmar=dev["daily_mtm_calmar"],
                alpha_vs_exp_hold=s["net_exposure_adjusted_pnl"],
                reason=f"ONE_SHOT {s['start']} to {s['end']}; net={s['net_pnl']}, Sharpe={s['daily_mtm_sharpe']}, "
                       f"MaxDD={s['max_dd_pct']}%; Holdout exposure-adjusted net={s['net_exposure_adjusted_pnl']:.2f}.",
            )
    pd.DataFrame(results).to_csv(SUMMARY, index=False, encoding="utf-8-sig")
    print(pd.DataFrame(results).to_string(index=False))


def final_phase():
    if RECEIPT.exists():
        receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
        if receipt["status"] != "complete":
            raise RuntimeError("Holdout receipt is already reserved; inspect the recorded audit state.")
        publish(receipt)
        return
    manifest = json.loads(FREEZE.read_text(encoding="utf-8"))
    for field, path in (("dev_report_sha", DEV_REPORT), ("audit_sha", Path(__file__)),
                        ("toolkit_sha", Path(st.__file__)), ("dossier_sha", OUT / "dev_dossier.json")):
        if manifest[field] != sha(path):
            raise ValueError(f"Frozen input changed: {path}")
    frozen = [c for c in manifest["candidates"] if c["disposition"] == "FROZEN"]
    if not frozen:
        raise ValueError("No admissible frozen candidates")
    for c in frozen:
        tf, name = c["timeframe"], c["candidate"]
        if c["formula_sha"] != sha(model_path(tf, name, "txt")) or c["export_sha"] != sha(model_path(tf, name, "csv")):
            raise ValueError(f"Frozen candidate changed: {name}")
    receipt = {"status": "running", "freeze_sha": sha(FREEZE),
               "started_at_utc": datetime.now(timezone.utc).isoformat(), "results": []}
    write_json(RECEIPT, receipt, "x")
    profile = profiles()
    daily = pd.read_csv(bars_path("1day"))
    calendar = timestamps(daily.datetime).normalize()
    market = pd.Series(daily.close.to_numpy(), index=calendar)
    for c in frozen:
        tf, name, mode = c["timeframe"], c["candidate"], c["direction"]
        bars = daily if tf == "1day" else pd.read_csv(bars_path(tf))
        dates = trading_days(bars.datetime, tf, calendar)
        index = profile[tf]["holdout_start_idx"]
        start = dates[index]
        if dates[index - 1] == start:
            start = dates[dates > start][0]
        market_end = dates.dropna()[-1]
        if tf == "1h" and timestamps(bars.datetime)[-1].hour < 14:
            market_end = dates.dropna().unique()[-2]
        end = min(market.index[-1], market_end)
        signals = wt8_events_through(model_path(tf, name, "csv"), str(end + pd.Timedelta(hours=15)))
        metrics = audit(tf, signals, bars, market, start, end,
                        pd.Timestamp(profile[tf]["as_of_date"]).tz_localize(None).normalize(), True)
        s, criteria = metrics[mode], manifest["criteria"]
        passed = (s["net_pnl"] > criteria["net_pnl_gt"]
                  and s["daily_mtm_sharpe"] > criteria["daily_mtm_sharpe_gt"]
                  and s["net_exposure_adjusted_pnl"] > criteria["net_exposure_adjusted_pnl_gt"])
        receipt["results"].append({**c, "metrics": metrics, "verdict": "HOLDOUT_PASS" if passed else "HOLDOUT_NO_GO"})
        write_json(RECEIPT, receipt)
    receipt["status"] = "complete"
    write_json(RECEIPT, receipt)
    publish(receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["dev", "freeze", "final"])
    {"dev": dev_phase, "freeze": freeze_phase, "final": final_phase}[parser.parse_args().phase]()
