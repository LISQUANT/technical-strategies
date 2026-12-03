# Breakout strategy: Donchian channel with ATR stop

## Description

The script backtests a breakout strategy on the S&P 500 (`^GSPC`, daily data from 2000 to November 2026, downloaded with yfinance) and compares it with buying and holding the index, after a 5 bps fee on every trade. It compares three versions:

1. Buy and hold.
2. Donchian channel: buy when the close is above the highest high of the last N days, sell when it is below the lowest low.
3. The same strategy with an ATR stop: it also sells when the close falls k ATRs below the highest close since entry.

The strategies are long-only. Each signal is delayed by one day so the strategy never trades on the close that created it. The backtest is written from scratch with pandas.

## How to run

```
pip install yfinance pandas numpy matplotlib
python Quant_technical_breakout_strategy.py
```

It needs an internet connection. The script creates `data/` and `results/` next to itself, and both are ignored by Git. To test another channel length, change `N` at the top and run it again. Each run saves `results/breakout_N<N>.png` with the equity curves and a table of metrics. The other parameters are `atr_window = 14`, `k = 2` and `fee = 0.0005`, and the index chosen itself. I ran N = 20, 50 and 100.

## What went well

The whole code runs for all three values of N and produces one image per run. The buy and hold numbers match the index (total return of 4.2, worst fall of 57% in 2007 to 2009), so the data and the metrics look right. Breakout also behaves like a trend-following strategy should, with lower volatility and smaller drawdowns than the index.

## What was harder

Understanding the terminology and what the strategy does underneath, mainly the ATR and max drawdown. The code was the other difficulty: small details stopped it from working or gave wrong numbers, such as yfinance's two-level column names and a fee typed as 0.05 instead of 0.0005.

## Strategy Performance

Values are fractions (0.10 = 10%).

| Strategy | Annualised return | Volatility | Max drawdown | Sharpe | Trades per year |
|---|---|---|---|---|---|
| Buy and hold | 0.063 | 0.192 | -0.568 | 0.330 | |
| Donchian, N = 20 | 0.036 | 0.106 | -0.351 | 0.339 | 6.1 |
| Donchian + ATR, N = 20 | 0.012 | 0.083 | -0.374 | 0.140 | 11.0 |
| Donchian, N = 50 | 0.036 | 0.110 | -0.264 | 0.325 | 2.7 |
| Donchian + ATR, N = 50 | -0.006 | 0.063 | -0.315 | -0.092 | 8.7 |
| Donchian, N = 100 | 0.043 | 0.108 | -0.233 | 0.396 | 1.2 |
| Donchian + ATR, N = 100 | 0.000 | 0.054 | -0.224 | -0.009 | 7.1 |

Buy and hold earned more than every version of the strategy: 6.3% a year, against 3.6% to 4.3% for plain breakout and between -0.6% and 1.2% with the ATR stop. Breakout took about half the risk, with volatility around 11% against 19%, a worst fall of 23% to 35% against 57%, and a Sharpe ratio (0.32 to 0.40) close to the 0.33 of buy and hold. Longer channels traded less and had smaller drawdowns. The ATR stop made things worse: more trades (7 to 11 a year), a lower return and no clear gain in drawdown. With k = 2 the stop is probably too tight, but I did not test other values.

## Assumptions

Cash earns nothing, `^GSPC` is a price index without dividends, and there is no slippage or tax. Returns are close to close, so a trade is assumed to happen at the close that produced the signal. A buy and a sell each count as one trade. Annualised figures use 252 trading days.
