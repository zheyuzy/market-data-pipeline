import numpy as np
import pandas as pd

from market_data.microstructure import (
    add_microstructure_features,
    amihud_illiquidity,
    corwin_schultz_spread,
    kyle_lambda,
    roll_spread,
)


def test_corwin_schultz_positive_and_scales_with_range():
    rng = np.random.default_rng(0)
    base = 100 + np.cumsum(rng.normal(0, 0.5, 200))
    narrow = corwin_schultz_spread(base * 1.001, base * 0.999)
    wide = corwin_schultz_spread(base * 1.02, base * 0.98)
    assert (narrow.dropna() >= 0).all()
    assert wide.dropna().mean() > narrow.dropna().mean()


def test_roll_spread_recovers_known_spread():
    rng = np.random.default_rng(1)
    true_spread = 0.10
    fundamental = 100 + np.cumsum(rng.normal(0, 0.3, 5000))
    observed = fundamental + rng.choice([-1, 1], 5000) * true_spread / 2
    est = roll_spread(observed)
    assert abs(est - true_spread) < 0.03


def test_amihud_higher_for_thin_volume():
    rets = pd.Series(np.full(50, 0.01))
    liquid = amihud_illiquidity(rets, pd.Series(np.full(50, 1e8)))
    thin = amihud_illiquidity(rets, pd.Series(np.full(50, 1e5)))
    assert thin.iloc[-1] > liquid.iloc[-1]


def test_kyle_lambda_recovers_price_impact():
    rng = np.random.default_rng(2)
    n = 400
    signed = rng.normal(0, 1000, n)
    dp = 0.001 * signed + rng.normal(0, 0.05, n)
    close = 100 + np.cumsum(dp)
    volume = np.abs(signed)
    lam = kyle_lambda(pd.Series(close), pd.Series(volume), window=200)
    assert lam.dropna().iloc[-1] > 0


def test_add_microstructure_features_columns():
    dates = pd.bdate_range("2024-01-02", periods=80)
    close = 100 * np.exp(np.cumsum(np.random.default_rng(3).normal(0, 0.01, 80)))
    df = pd.DataFrame({
        "ticker": "TEST",
        "date": dates.strftime("%Y-%m-%d"),
        "adj_close": close,
        "adj_high": close * 1.01,
        "adj_low": close * 0.99,
        "adj_volume": 1_000_000.0,
        "simple_return": pd.Series(close).pct_change().values,
    })
    out = add_microstructure_features(df)
    assert {"cs_spread", "amihud", "kyle_lambda"} <= set(out.columns)
    assert out["cs_spread"].dropna().ge(0).all()
