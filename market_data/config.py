from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    db_path: Path = Path("data/market_data.db")
    tickers: tuple[str, ...] = ("AAPL", "MSFT", "SPY")
    lookback_days: int = 365 * 5
    update_lookback_days: int = 10
    ffill_limit: int = 5
    vol_windows: tuple[int, ...] = (21, 63)
    batch_size: int = 50


DEFAULT_CONFIG = Config()


def config_from_overrides(
    *,
    db_path: str | Path | None = None,
    tickers: list[str] | tuple[str, ...] | None = None,
) -> Config:
    cfg = DEFAULT_CONFIG
    return Config(
        db_path=Path(db_path) if db_path else cfg.db_path,
        tickers=tuple(t.upper() for t in tickers) if tickers else cfg.tickers,
        lookback_days=cfg.lookback_days,
        update_lookback_days=cfg.update_lookback_days,
        ffill_limit=cfg.ffill_limit,
        vol_windows=cfg.vol_windows,
        batch_size=cfg.batch_size,
    )
