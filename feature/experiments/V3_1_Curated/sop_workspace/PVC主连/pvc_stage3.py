"""Screen the predeclared PVC gates using only the two products' locked Dev prefixes."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[4]))
import research_engine as re
import sop_toolkit as st
from strategy import STRATEGY_REGISTRY
from strategy.base import atr_series
from strategy_diagnostics import diagnose_python_strategy
from pvc_stage2 import ACTIVITY, START, COST, max_flat_days
from strategy.custom_primitives import shock_signal, tsmom_signal

PVC, SISTER = "PVC主连", "烧碱主连"
BASES = {"1day": "SHOCK_CONT_2S_H5", "1h": "TSMOM40"}
GATES = ("state_gate", "event_gate", "hard_and", "dual_latch")
FILTERS = ("ER20_MA60", "NATR14_MA60", "OBV30")
RANDOM_RUNS = 499
SEED = 42


def load_dev(symbol, tf):
    profile = json.loads((st.SOP_WORKSPACE_DIR / symbol / "dev_dossier.json").read_text(
        encoding="utf-8"
    ))["timeframes"][tf]["stat_profile_dev"]
    end = int(profile["dev_bars"])
    dev = st._read_dev_csv_prefix(st.FEATURE_DIR / symbol / tf / "ts_features.csv", end)
    if dev.datetime.iloc[-1] != profile["as_of_date"]:
        raise ValueError(f"{symbol} {tf} Dev boundary changed")
    return dev


def base_positions(dev, tf):
    if tf == "1day":
        return shock_signal(dev, k_sigma=2, n_vol=20, hold_bars=5, mode="cont")
    event = pd.Series(tsmom_signal(dev, 40)).replace(0, np.nan)
    return event.ffill().fillna(0).to_numpy(dtype=np.int8)


def filter_conditions(dev):
    close = dev.close
    travel = close.diff().abs().rolling(20).sum()
    er = close.diff(20).abs() / travel.where(travel > 0)
    natr = atr_series(dev.high.to_numpy(), dev.low.to_numpy(), close.to_numpy(), 14) / close
    obv = STRATEGY_REGISTRY["OBV"].generate_positions(dev)
    for name, indicator in (("ER20_MA60", er), ("NATR14_MA60", natr)):
        condition = (indicator > indicator.rolling(60).mean().shift()).to_numpy(dtype=bool)
        yield name, condition, condition
    yield "OBV30", obv > 0, obv < 0


def forward_evidence(dev, base, bl, bs, timeframe):
    h = 5 if timeframe == "1day" else 10
    rf = (dev.close.shift(-h) / dev.open.shift(-1) - 1).to_numpy() * 1e4
    a_before = np.r_[0, base[:-1]]
    valid = (np.arange(len(base)) >= START) & np.isfinite(rf) & (base != 0) & (base != a_before)
    pass_b = ((base == 1) & bl) | ((base == -1) & bs)
    result = {}
    for label, selection in (("pass", valid & pass_b), ("blocked", valid & ~pass_b)):
        result[f"forward_{label}_n"] = int(selection.sum())
        result[f"forward_{label}_bps"] = float(np.mean((rf * base)[selection]))
    return result


def evaluate(dev, timeframe):
    end = len(dev)
    ann = re.estimate_train_ann_factor(dev, end, timeframe)
    pos_a = base_positions(dev, timeframe)
    dates = pd.to_datetime(dev.datetime)
    op, cl = dev.open.to_numpy(), dev.close.to_numpy()
    span = (dates.iloc[-1] - dates.iloc[START]).total_seconds() / (365.25 * 86400)
    mid = START + (end - START) // 2
    for b_name, bl, bs in filter_conditions(dev):
        lead = forward_evidence(dev, pos_a, bl, bs, timeframe)
        for mode in GATES:
            ev = st.evaluate_gate_with_exposure_control(
                pos_a, bl, dev, START, end, ann, cond_short_b=bs, gate_mode=mode,
                cost_per_side=COST, n_rand=RANDOM_RUNS, seed=SEED, random_method="exposure_shift",
            )
            pos_ab = st.apply_gate_structure(pos_a, bl, bs, mode)
            diag = diagnose_python_strategy(pos_ab, dev, START, end, ann, timeframe=timeframe,
                                           cost_per_side=COST, base_pos_a=pos_a)
            cf = diag["gate_counterfactual"]
            a, ab, rnd = ev["base_a"], ev["gated_ab"], ev["random_gate_control"]
            held = pd.DataFrame({"datetime": dates.iloc[START + 1:], "pos": pos_ab[START:-1]})
            halves = [re.eval_fast_1lot_metrics(pos_ab, op, cl, start, stop, ann, 1.0, COST)[1]
                      for start, stop in ((START, mid), (mid, end))]
            yield dict(
                b=b_name, gate=mode, start=str(dates.iloc[START + 1]), end=str(dates.iloc[-1]),
                a_sr=a["sharpe"], ab_sr=ab["sharpe"], uplift=ab["sharpe"] - a["sharpe"],
                ab_calmar=ab["calmar"], ab_pnl=ab["total_pnl"], a_pnl=a["total_pnl"],
                alpha=ev["benchmarks"]["timing_alpha_pnl_vs_exp_hold"],
                a_active_pct=100*a["active_ratio"], ab_active_pct=100*ab["active_ratio"],
                ab_dd_pct=100*ab["max_dd_pct"], a_dd_pct=100*a["max_dd_pct"],
                n_rand=rnd["n_rand"], rand_sr=rnd["rand_mean_sharpe"],
                p_beats_rand=rnd["ab_beats_rand_prob"], p_uplift=rnd["ab_uplift_beats_rand_prob"],
                trades=ab["n_trades"], trades_per_year=ab["n_trades"]/span,
                max_flat_days=max_flat_days(held), h1=halves[0], h2=halves[1],
                missed_gain=cf["missed_gain_pnl"], avoided_loss=-cf["avoided_loss_pnl"],
                base_trades_blocked=cf["blocked_filtered"],
                ab_outside_a=ev["gate_diagnostics"]["bars_held_after_a_flip"],
                failure_tags=" | ".join(diag["failure_tags"]), **lead,
            )


def screen():
    parts = []
    for tf, base in BASES.items():
        pvc = pd.DataFrame(evaluate(load_dev(PVC, tf), tf))
        sister = pd.DataFrame(evaluate(load_dev(SISTER, tf), tf))
        results = pvc.merge(sister, on=["b", "gate"], suffixes=("", "_sister"), validate="one_to_one")
        results.insert(0, "timeframe", tf)
        results.insert(1, "base", base)
        min_trades, max_gap = ACTIVITY[tf]
        results["activity_pass"] = ((results.trades_per_year >= min_trades) &
                                    (results.max_flat_days <= max_gap))
        results["pvc_pass"] = ((results.uplift > 0) & (results.ab_sr > 0) &
                               (results.p_beats_rand >= 0.65) & results.activity_pass &
                               (results.avoided_loss >= results.missed_gain))
        results["sister_pass"] = ((results.uplift_sister > 0) & (results.ab_sr_sister > 0) &
                                  (results.p_beats_rand_sister >= 0.65) &
                                  (results.avoided_loss_sister >= results.missed_gain_sister))
        parts.append(results)
    all_results = pd.concat(parts, ignore_index=True)
    cross_market = all_results.pvc_pass & all_results.sister_pass
    # Send the strongest local uplift among the candidates that pass both markets.
    # The joint-rotation uplift percentile is recorded as a robustness comparison.
    chosen = all_results[cross_market].sort_values("uplift", ascending=False).head(1).index
    all_results["status"] = np.select(
        [all_results.index.isin(chosen), cross_market], ["SELECTED", "RESERVE"], default="REJECTED",
    )
    all_results.to_csv(OUT / "stage3_dev_gate_screening.csv", index=False,
                       encoding="utf-8-sig", float_format="%.8g")
    return all_results


def record_trials(results):
    for row in results.itertuples():
        st.log_research_trial(
            PVC, row.timeframe, "Stage3_Gate", f"{row.base}+{row.b}", row.gate, "LS", row.status,
            dev_sharpe=row.ab_sr, dev_calmar=row.ab_calmar, alpha_vs_exp_hold=row.alpha,
            beats_rand_prob=row.p_beats_rand,
            reason=(f"PVC SR A/AB {row.a_sr:.3f}/{row.ab_sr:.3f}, activity={row.activity_pass}, "
                    f"missed/avoided {row.missed_gain:.2f}/{row.avoided_loss:.2f}; "
                    f"{SISTER} SR A/AB {row.a_sr_sister:.3f}/{row.ab_sr_sister:.3f}, "
                    f"random={row.p_beats_rand_sister:.3f}, "
                    f"missed/avoided {row.missed_gain_sister:.2f}/{row.avoided_loss_sister:.2f}; "
                    f"paired uplift rank PVC/sister {row.p_uplift:.3f}/{row.p_uplift_sister:.3f}"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-trials", action="store_true")
    args = parser.parse_args()
    screened = screen()
    if args.record_trials:
        record_trials(screened)
    columns = ["timeframe", "b", "gate", "a_sr", "ab_sr", "p_beats_rand", "activity_pass",
               "missed_gain", "avoided_loss", "a_sr_sister", "ab_sr_sister", "p_beats_rand_sister",
               "pvc_pass", "sister_pass", "status"]
    print(screened[columns].to_string(index=False))
