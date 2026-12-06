"""Rebuild PVC sleeve and portfolio Daily MTM for Stage 5."""
import argparse
import json

import numpy as np
import pandas as pd

import pvc_stage4 as stage4

OUT = stage4.OUT
st = stage4.st
ASSETS = {
    "A": ("1h", "TSMOM40_LS_R2"),
    "B": ("1h", "TSMOM40_OBV30_EVENT_GATE_LS_R3"),
    "C": ("1day", "SHOCK_CONT_2S_H5_LS"),
}
BOOKS = {
    "A": {"A": 1}, "2A": {"A": 2}, "A+B": {"A": 1, "B": 1}, "A+C": {"A": 1, "C": 1},
    "3A": {"A": 3}, "A+B+C": {"A": 1, "B": 1, "C": 1},
}
CAPITAL, MULT = stage4.INITIAL, stage4.MULT
MARGIN, STRESS_MARGIN = 0.12, 0.18
STRESS_PER_SIDE = 5.0
COMMON_END = pd.Timestamp("2025-03-07")


def load_sleeves(receipt, frozen, *, holdout=False):
    cache = pd.read_csv(stage4.MARKS)
    parsed = {}
    profiles = stage4.profiles()
    for label, (tf, stem) in ASSETS.items():
        if holdout and stem not in receipt["results"]:
            continue
        if holdout:
            end = receipt["results"][stem]["holdout"]["end"]
            bars = pd.read_csv(stage4.bars_path(tf))
        else:
            end = COMMON_END.strftime("%Y-%m-%d")
            bars = st._read_dev_csv_prefix(stage4.bars_path(tf), profiles[tf]["dev_bars"])
        main = stage4.market_close(bars, tf).loc[:end]
        path = stage4.model_path(tf, stem, "csv")
        if stage4.sha(path) != frozen[stem]["signal_export_sha256"]:
            raise ValueError(f"{path}: WT8 export changed since freeze")
        signals = st._parse_wt8_signal_rows(path, end_date=end)
        if holdout:
            signals["trade_day"] = stage4.trading_days(signals.datetime, tf)
            marks = stage4.fetch_marks(signals, end, cache)
        else:
            marks = cache
        marks = marks.loc[marks.datetime <= end]
        # Stage 5 reconstructs paths for reporting. It does not issue another Holdout verdict.
        _, mtm, ledger, _, _ = stage4.wt8_audit(tf, stem, signals, marks, main, end)
        mtm = mtm.set_index(pd.to_datetime(mtm.pop("trade_date"))).sort_index()
        mtm.index.name = "date"
        mtm["sides"] = ledger.open_long + ledger.open_short + ledger.close_long + ledger.close_short
        mtm["pnl"] = mtm.daily_mtm_pnl
        if holdout:
            start = receipt["results"][stem]["holdout"]["start"]
            np.testing.assert_allclose(mtm.loc[start:end, "pnl"].sum(),
                                       receipt["results"][stem]["holdout"]["net_pnl"], atol=0.01)
        parsed[label] = mtm
    return parsed


def matched_panel(sleeves):
    start = max(frame.index[0] for frame in sleeves.values())
    end = min(frame.index[-1] for frame in sleeves.values())
    calendar = pd.DatetimeIndex(sorted(set().union(*(frame.index for frame in sleeves.values()))))
    calendar = calendar[(calendar >= start) & (calendar <= end)]
    aligned = {}
    for label, frame in sleeves.items():
        path = frame.reindex(calendar)
        missing = ~calendar.isin(frame.index)
        path[["active_contract", "close", "eod_pos"]] = frame[
            ["active_contract", "close", "eod_pos"]
        ].reindex(calendar, method="ffill")
        # A sleeve with no event and no close for a date retains its last available mark.
        path.loc[missing, ["pnl", "sides"]] = 0.0
        path.loc[missing, "mark_source"] = "carry_no_quote"
        np.testing.assert_allclose(path.pnl.sum(), frame.loc[start:end, "pnl"].sum(), atol=0.01)
        aligned[label] = path
    panel = pd.concat(aligned, axis=1).sort_index()
    if panel.empty or panel.index.has_duplicates:
        raise ValueError("Missing or duplicate dates in matched sleeve panel")
    return panel


def book_path(panel, allocations):
    if any(not isinstance(lots, int) or lots < 1 for lots in allocations.values()):
        raise ValueError("Each participating sleeve must use positive integer lots")
    path = pd.DataFrame(index=panel.index)
    path["pnl"] = sum(panel[x, "pnl"] * lots for x, lots in allocations.items())
    path["fill_sides"] = sum(panel[x, "sides"] * lots for x, lots in allocations.items())
    path["pnl_after_slippage"] = path.pnl - STRESS_PER_SIDE * path.fill_sides
    path["equity"] = CAPITAL + path.pnl.cumsum()
    path["gross_notional"] = sum(
        panel[x, "eod_pos"].abs() * lots * panel[x, "close"] * MULT for x, lots in allocations.items()
    )
    leg_rows = [
        pd.DataFrame({
            "date": panel.index, "contract": panel[x, "active_contract"].to_numpy(),
            "position": panel[x, "eod_pos"].to_numpy() * lots,
            "price": panel[x, "close"].to_numpy(),
        }) for x, lots in allocations.items()
    ]
    legs = pd.concat(leg_rows, ignore_index=True)
    active = legs.loc[legs.position.ne(0)].groupby(["date", "contract"]).agg(
        position=("position", "sum"), conservative_mark=("price", "min"),
    )
    # Infer a conservative margin credit using the lower of marks only for the cancelled lots.
    by_contract = legs.loc[legs.position.ne(0)].assign(gross_lots=lambda x: x.position.abs()).groupby(
        ["date", "contract"]
    ).gross_lots.sum()
    offset = ((by_contract - active.position.abs()) * active.conservative_mark * MULT).groupby("date").sum()
    path["net_notional"] = path.gross_notional - offset.reindex(path.index, fill_value=0)
    path["gross_margin_12pct"] = MARGIN * path.gross_notional
    path["net_margin_12pct"] = MARGIN * path.net_notional
    path["gross_margin_18pct"] = STRESS_MARGIN * path.gross_notional
    path["net_margin_18pct"] = STRESS_MARGIN * path.net_notional
    path["unallocated_equity_stress"] = CAPITAL + path.pnl_after_slippage.cumsum() - path.gross_margin_18pct
    assert (path.net_notional <= path.gross_notional + 0.01).all()
    assert (path.net_notional >= -0.01).all()
    return path


def statistics(path, book, window):
    pnl = path.pnl
    stressed = path.pnl_after_slippage
    result = stage4.fixed_exposure_stats(pnl, path.index)
    stress = stage4.fixed_exposure_stats(stressed, path.index)
    return {
        "window": window, "book": book, **result,
        "slippage_1_tick_net": stress["net_pnl"], "slippage_1_tick_sharpe": stress["daily_mtm_sharpe"],
        "slippage_1_tick_drawdown_pct": stress["max_dd_pct"],
        "peak_gross_margin_12pct": float(path.gross_margin_12pct.max()),
        "peak_net_margin_12pct": float(path.net_margin_12pct.max()),
        "peak_gross_margin_18pct": float(path.gross_margin_18pct.max()),
        "peak_net_margin_18pct": float(path.net_margin_18pct.max()),
        "min_free_equity_stress": float((CAPITAL + stressed.cumsum() - path.gross_margin_18pct).min()),
        "days_with_netting": int((path.gross_notional > path.net_notional + 0.01).sum()),
    }


def rolling_corr(pnls):
    pair = {"A_B": ("A", "B"), "A_C": ("A", "C"), "B_C": ("B", "C")}
    rows = []
    for date in pnls.groupby(pnls.index.to_period("M")).tail(1).index:
        start = date - pd.DateOffset(months=24)
        if start < pnls.index[0]:
            continue
        days = pnls.loc[(pnls.index > start) & (pnls.index <= date)]
        if len(days) < 400:
            continue
        corr = days.corr()
        rows.append({"date": date, "n_days": len(days),
                     **{name: float(corr.loc[left, right]) for name, (left, right) in pair.items()}})
    return pd.DataFrame(rows).set_index("date")


def bootstrap_sharpe_difference(daily_pnls, repetitions=2000):
    rng = np.random.default_rng(42)
    n = len(daily_pnls)
    block = 20
    starts = rng.integers(0, n, size=(repetitions, int(np.ceil(n / block))))
    indices = ((starts[..., None] + np.arange(block)) % n).reshape(repetitions, -1)[:, :n]
    samples = daily_pnls[indices]
    sharpes = np.sqrt(252) * samples.mean(axis=1) / samples.std(axis=1, ddof=1)
    diff = sharpes[:, 0] - sharpes[:, 1]
    return {"draws": repetitions, "block": block, "seed": 42,
            "ci95": np.quantile(diff, [0.025, 0.975]).tolist(), "fraction_positive": float(np.mean(diff > 0))}


def plot(rolled, paths):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter

    fig, axes = plt.subplots(2, 1, figsize=(10, 7), layout="constrained")
    colors = {"A": "#163f6c", "A+B": "#ac582a", "A+C": "#137f71", "A+B+C": "#7f548c"}
    for book, color in colors.items():
        axes[0].plot(paths[book].index, paths[book].equity - CAPITAL, label=book, color=color, lw=1.4)
    axes[0].set(title="PVC portfolios · common Early + Dev period", ylabel="Daily MTM cumulative P&L (CNY)")
    axes[0].yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    axes[0].legend(loc="upper left", ncols=4, frameon=False)
    for pair, color in (("A_B", colors["A+B"]), ("A_C", colors["A+C"]), ("B_C", colors["A+B+C"])):
        axes[1].plot(rolled.index, rolled[pair], color=color, lw=1.4, label=pair.replace("_", " vs "))
    axes[1].set(title="24-calendar-month rolling correlation of daily P&L", ylabel="Pearson correlation", ylim=(-0.4, 1))
    axes[1].axhline(0, color="grey", lw=0.7)
    axes[1].legend(loc="upper left", ncols=3, frameon=False)
    for ax in axes:
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "stage5_mtm_and_correlation.png", dpi=160)
    plt.close(fig)


def main(record_trials):
    receipt = json.loads(stage4.RECEIPT.read_text(encoding="utf-8"))
    frozen = {x["candidate"]: x for x in json.loads(
        stage4.FREEZE.read_text(encoding="utf-8")
    )["candidates"]}
    assert receipt["freeze_sha256"] == stage4.sha(stage4.FREEZE)
    sleeves = load_sleeves(receipt, frozen)
    panel = matched_panel(sleeves)
    paths = {book: book_path(panel, lots) for book, lots in BOOKS.items()}
    pnls = pd.DataFrame({x: panel[x, "pnl"] for x in sleeves})
    rolled = rolling_corr(pnls)
    rolled.to_csv(OUT / "stage5_rolling_corr_24m.csv", encoding="utf-8-sig")
    plot(rolled, paths)
    comparison = {
        "common_start": str(panel.index[0].date()), "common_end": str(panel.index[-1].date()),
        "raw_pnl_corr": pnls.corr().to_dict(),
        "dev_pnl_corr": pnls.loc["2016":].corr().to_dict(),
        "rolling": rolled.drop(columns="n_days").agg(["min", "median", "max"]).to_dict(),
        "rolling_latest": rolled.iloc[-1].to_dict(), "rolling_count": len(rolled),
        "holdout_scope": "A and C previously revealed Stage 4 windows only. B remains unread past Dev.",
        "mark_fallback_common": {
            x: int((panel[x, "eod_pos"].ne(0) & panel[x, "mark_source"].ne("contract_close")).sum())
            for x in sleeves
        },
        "calendar_carries": {
            x: int(panel[x, "mark_source"].eq("carry_no_quote").sum()) for x in sleeves
        },
        "bootstrap_all": bootstrap_sharpe_difference(np.column_stack([paths["A+C"].pnl, paths["A+B"].pnl])),
        "bootstrap_dev": bootstrap_sharpe_difference(
            np.column_stack([paths["A+C"].loc["2016":, "pnl"], paths["A+B"].loc["2016":, "pnl"]])
        ),
    }
    phase_dates = {
        "Early": (None, "2015-12-31"), "Dev_common": ("2016-01-01", None),
        "2016_to_2018Q3": ("2016-01-05", "2018-09-30"), "2018Q4": ("2018-10-01", "2018-12-31"),
        "2019_to_2020Q1": ("2019-01-01", "2020-03-31"),
        "2020_rebound_to_2021_peak": ("2020-04-01", "2021-10-14"),
        "2021_peak_unwind": ("2021-10-15", "2022-10-31"),
        "2022Nov_to_DevEnd": ("2022-11-01", None),
    }
    daily = st._read_dev_csv_prefix(stage4.bars_path("1day"), stage4.profiles()["1day"]["dev_bars"])
    close = stage4.market_close(daily, "1day")
    phase_market = {}
    rows = []
    for book, path in paths.items():
        rows.append(statistics(path, book, "Early_Dev_common"))
        for label, (start, end) in phase_dates.items():
            path_phase = path.loc[start:end]
            row = statistics(path_phase, book, label)
            if label != "Early":
                days = close.loc[start:end]
                previous = close.loc[:days.index[0]].iloc[:-1]
                start_price = previous.iloc[-1] if len(previous) else days.iloc[0]
                phase_market[label] = float((days.iloc[-1] / start_price - 1) * 100)
                row["benchmark_move_pct"] = phase_market[label]
            rows.append(row)
    comparison["phase_market_move_pct"] = phase_market
    holdout_sleeves = load_sleeves(receipt, frozen, holdout=True)
    holdout_panel = matched_panel(holdout_sleeves)
    hold_start = max(x["holdout"]["start"] for x in receipt["results"].values())
    hold_end = min(x["holdout"]["end"] for x in receipt["results"].values())
    holdout_panel = holdout_panel.loc[hold_start:hold_end]
    for book in ("A", "2A", "A+C"):
        rows.append(statistics(book_path(holdout_panel, BOOKS[book]), book, "Revealed_Holdout_overlap"))
    compiled = pd.DataFrame(rows)
    compiled.to_csv(OUT / "stage5_portfolio_metrics.csv", index=False, encoding="utf-8-sig")
    pd.concat(paths, axis=1).to_csv(OUT / "stage5_portfolio_daily_mtm.csv", encoding="utf-8-sig")
    budget = float(holdout_sleeves["A"].loc[hold_start:hold_end, "close"].max())
    comparison["A_max_observed_holdout_mark"] = budget
    stage4.write_json(OUT / "stage5_complementarity.json", comparison)
    if record_trials:
        dev = compiled.loc[compiled.window.eq("Dev_common")]
        for r in dev.itertuples():
            st.log_research_trial(
                stage4.SYM, "Portfolio", "Stage5_Daily_MTM", r.book, "integer_lots", "LS",
                "PAPER_FORWARD_CANDIDATE" if r.book == "A" else "RESEARCH_ONLY",
                dev_sharpe=r.daily_mtm_sharpe, dev_calmar=r.daily_mtm_calmar,
                reason=(f"Matched Dev Daily MTM; net={r.net_pnl:.0f}, max DD={r.max_dd_pct:.2f}%, "
                        f"peak gross margin at 18%={r.peak_gross_margin_18pct:.0f}; 500k account."),
            )
    print(compiled.loc[compiled.window.isin(["Early_Dev_common", "Dev_common", "Revealed_Holdout_overlap"])].to_string(index=False))
    print(comparison)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-trials", action="store_true")
    main(parser.parse_args().record_trials)
