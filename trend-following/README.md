# Slow trend (Gonçalo)

Two slow trend-following rules on the S&P 500 (^GSPC), compared with buy & hold after costs.

- **MA crossover:** invested when the 50-day moving average is above the 200-day, otherwise in cash.
- **12-month momentum:** invested when the index is up over the last 252 trading days, otherwise in cash.

## How to run

```
pip install yfinance pandas numpy matplotlib
python slow_trend.py
```

The script downloads daily prices from 2000 with yfinance (no data is stored in the repository), prints a table of results and saves the chart as `equity_curves.png`.

## Results (January 2001 to November 2026)

| | MA 50/200 | 12m momentum | Buy & hold |
|---|---|---|---|
| Final value of 1 | 5.46 | 4.99 | 5.61 |
| Annual return | 6.8% | 6.4% | 6.9% |
| Volatility | 12.9% | 12.5% | 19.1% |
| Sharpe ratio | 0.57 | 0.56 | 0.44 |
| Max drawdown | -33.9% | -25.5% | -56.8% |
| Trades per year | 0.9 | 3.4 | 0.0 |

Both rules earn about the same as buy & hold, but with lower volatility, a higher Sharpe ratio and roughly half the maximum drawdown.

![Growth of 1 invested](equity_curves.png)

## Method

- Positions are shifted by one day, so the signal from one day's close is only applied to the next day's return (no look-ahead bias).
- Each trade costs 5 bps.
- All three strategies are compared from the same start date, once both signals are available.
- Trading the index itself avoids survivorship bias.

## Limitations

- ^GSPC is a price index, so buy & hold excludes dividends, which flatters the strategies.
- Cash earns nothing while the strategies are out of the market.
- Results are sensitive to the start date and the parameters. Starting in 2000 instead of 2001, the MA crossover ends ahead of buy & hold, and 20/100-day averages do much worse than 50/200.

## What went well and what was harder

**What went well:** getting a full backtest working from scratch, with the one-day shift and trading costs, and seeing a clear result: both rules cut the maximum drawdown roughly in half compared with buy & hold.

**What was harder:** this was my first project in Python, so setting things up took time. Windows' Smart App Control was blocking pandas from loading, which took a while to diagnose. On the analysis side, the hardest part was interpreting the results, since they change a lot with the start date and the parameters, so it's easy to over-read a single backtest.