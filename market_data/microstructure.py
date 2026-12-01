from __future__ import annotations

import numpy as np
import pandas as pd


def corwin_schultz_spread(high, low):
    h = np.asarray(high, dtype=float)
    l = np.asarray(low, dtype=float)
    hl = np.log(h / l)
    beta = hl[:-1] ** 2 + hl[1:] ** 2
    gamma = np.log(np.maximum(h[:-1], h[1:]) / np.minimum(l[:-1], l[1:])) ** 2
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
    spread = np.where(spread < 0, 0.0, spread)
    return pd.Series(np.concatenate([[np.nan], spread]))


def roll_spread(close):
    dp = np.diff(np.asarray(close, dtype=float))
    if len(dp) < 3:
        return np.nan
    cov = np.cov(dp[:-1], dp[1:])[0, 1]
    return float(2 * np.sqrt(-cov)) if cov < 0 else 0.0


def amihud_illiquidity(returns, dollar_volume, window=21):
    ratio = pd.Series(np.asarray(returns, dtype=float)).abs() / pd.Series(np.asarray(dollar_volume, dtype=float)).replace(0, np.nan)
    return ratio.rolling(window, min_periods=1).mean()


def kyle_lambda(close, volume, window=63):
    close = pd.Series(np.asarray(close, dtype=float))
    volume = pd.Series(np.asarray(volume, dtype=float))
    sign = np.sign(close.diff()).replace(0, np.nan).ffill().fillna(0)
    signed_volume = sign * volume
    dp = close.diff()
    out = pd.Series(np.nan, index=close.index, dtype=float)
    for end in range(window, len(close) + 1):
        x = signed_volume.iloc[end - window:end]
        y = dp.iloc[end - window:end]
        mask = x.notna() & y.notna()
        if mask.sum() < 10 or x[mask].std() == 0:
            continue
        out.iloc[end - 1] = float(np.polyfit(x[mask], y[mask], 1)[0])
    return out


def add_microstructure_features(clean: pd.DataFrame) -> pd.DataFrame:
    if clean.empty:
        return clean
    df = clean.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["ticker", "date"])
    parts = []
    for ticker, g in df.groupby("ticker"):
        g = g.copy()
        g["cs_spread"] = corwin_schultz_spread(g["adj_high"], g["adj_low"]).values
        g["amihud"] = amihud_illiquidity(g["simple_return"], g["adj_close"] * g["adj_volume"]).values
        g["kyle_lambda"] = kyle_lambda(g["adj_close"], g["adj_volume"]).values
        parts.append(g)
    out = pd.concat(parts, ignore_index=True).sort_values(["ticker", "date"])
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return out
