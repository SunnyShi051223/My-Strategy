"""Reproduce the PVC Stage 1 dossier and statistical cross-checks from locked Dev rows."""
import json
import sys
from pathlib import Path

import numpy as np
from statsmodels.tsa.stattools import adfuller

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[4]))

import sop_toolkit as st
from research_engine import _hurst_dfa

SYMBOL = "PVC主连"
DEV_ENDS = {"1day": 2227, "1h": 14087}
DEV_DATES = {"1day": "2025-03-07 00:00:00+0800", "1h": "2025-05-08 21:00:00+0800"}
NULL_RUNS = 99
SEED = 20261204


def hurst_rs(returns):
    """Unadjusted R/S slope, using the scales of the repository's DFA and notebook."""
    n = len(returns)
    sizes = np.unique(np.geomspace(8, n // 4, num=16).astype(int))
    scales, ratios = [], []
    for size in sizes:
        chunks = returns[: (n // size) * size].reshape(-1, size)
        paths = np.cumsum(chunks - chunks.mean(axis=1, keepdims=True), axis=1)
        std = chunks.std(axis=1, ddof=1)
        valid = std > 1e-12
        if valid.any():
            scales.append(size)
            ratios.append(np.mean(np.ptp(paths[valid], axis=1) / std[valid]))
    return float(np.polyfit(np.log(scales), np.log(ratios), 1)[0])


def adf_check(series):
    stat, pval, lag, nobs, *_ = adfuller(series.dropna().to_numpy(), regression="c", autolag="AIC")
    return {"statistic": float(stat), "p_value": float(pval), "lag": int(lag), "nobs": int(nobs)}


def statistical_checks(dev, rng):
    returns = dev.log_ret.dropna().to_numpy()
    rs, dfa = hurst_rs(returns), _hurst_dfa(returns)
    null_pairs = []
    for _ in range(NULL_RUNS):
        shuffled = rng.permutation(returns)
        null_pairs.append([hurst_rs(shuffled), _hurst_dfa(shuffled)])
    rs_null, dfa_null = np.asarray(null_pairs).T
    log_price = np.log(dev.close)
    # Independently generated increments produce a unit-root log-price control.
    random_walk = log_price.copy()
    random_walk.iloc[:] = np.cumsum(rng.standard_normal(len(log_price)))
    return {
        "hurst_rs_dev": rs,
        "hurst_dfa_dev": dfa,
        "hurst_rs_minus_dfa_dev": rs - dfa,
        "permutation_runs": NULL_RUNS,
        "seed": SEED,
        "quantiles": [0.025, 0.5, 0.975],
        "shuffled_rs_quantiles": np.quantile(rs_null, [0.025, 0.5, 0.975]).tolist(),
        "shuffled_dfa_quantiles": np.quantile(dfa_null, [0.025, 0.5, 0.975]).tolist(),
        "adf_log_close": adf_check(log_price),
        "adf_log_close_minus_ma20": adf_check(log_price - log_price.rolling(20).mean()),
        "adf_random_walk": adf_check(random_walk),
        "adf_random_walk_minus_ma20": adf_check(random_walk - random_walk.rolling(20).mean()),
    }


def main():
    rng = np.random.default_rng(SEED)
    checks = {}
    for tf, dev_end in DEV_ENDS.items():
        path = st.FEATURE_DIR / SYMBOL / tf / "ts_features.csv"
        dev = st._read_dev_csv_prefix(path, dev_end)
        if dev.datetime.iloc[-1] != DEV_DATES[tf]:
            raise ValueError(f"{tf} Dev boundary changed")
        checks[tf] = statistical_checks(dev, rng)

    dossier = st.build_dev_stage1_dossier(SYMBOL, sealed_dev_ends=DEV_ENDS)
    for tf, profile in dossier["timeframes"].items():
        profile["stat_robustness_dev"] = checks[tf]
    (OUT / "dev_dossier.json").write_text(
        json.dumps(dossier, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
