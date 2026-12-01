from __future__ import annotations

import numpy as np
import pandas as pd


def add_features(clean: pd.DataFrame, vol_windows: tuple[int, ...] = (21, 63)) -> pd.DataFrame:
    if clean.empty:
        return clean
    df = clean.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["ticker", "date"])
    g = df.groupby("ticker")["adj_close"]
    df["log_return"] = np.log(df["adj_close"] / g.shift(1))
    df["simple_return"] = g.pct_change()
    for w in vol_windows:
        df[f"vol_{w}d"] = df.groupby("ticker")["log_return"].transform(
            lambda s: s.rolling(w, min_periods=w // 2).std() * np.sqrt(252)
        )
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df
