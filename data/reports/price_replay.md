# Price-Only Historical Replay

> **DESCRIPTIVE ONLY — NOT A PROFITABILITY CLAIM. Price-based strategies only; no news overlay, no regime/portfolio gating, no costs. Point-in-time (no look-ahead). Survivorship bias: uses the CURRENT index membership. See docs/strategy_validation_principles.md.**

- As of: 2026-12-02T01:20:32+05:30
- Lookback: 2y  |  window: 22 bars  |  forward horizon: 20 bars  |  step: 5 bars
- Buy threshold: 70.0  |  strategies: breakout, mean_reversion, relative_strength, trend_following, volatility_risk
- Symbols scored: 499  |  skipped (insufficient data): 1  |  episodes: 41203

## Forward returns by score band

| Band | Episodes | Avg forward return | Hit rate | Best | Worst |
|---|---:|---:|---:|---:|---:|
| buy_grade | 8972 | +0.62% | 49% | +83.14% | -57.03% |
| watch_grade | 5784 | +0.88% | 50% | +94.10% | -54.15% |
| hold_grade | 4788 | +0.66% | 48% | +61.16% | -73.46% |
| low_grade | 21659 | +1.24% | 51% | +71.15% | -69.37% |

**Buy-grade vs rest edge:** -0.47%

_A positive edge means higher-scoring names tended to have higher forward returns over the horizon — descriptive of the price signals only._
