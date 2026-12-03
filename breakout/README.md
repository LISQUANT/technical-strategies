# Breakout strategy: Donchian channel with ATR stop

Backtest of a breakout strategy on the S&P 500, compared with simply buying and holding the index, after trading costs. The backtest is written from scratch with pandas.

## What the script does

1. Downloads daily prices for `^GSPC` from Yahoo Finance with `yfinance` (2000-01-01 to 2026-11-14).
2. Builds a Donchian channel: the upper line is the highest High of the last N days and the lower line is the lowest Low of the last N days. Both lines are shifted by one day so today's price is never compared with a range that contains itself.
3. Creates the signal. It is 1 (invested) when the Close is above the upper line, 0 (cash) when the Close is below the lower line, and keeps the previous value in between.
4. Creates a second version with an ATR stop. The entry is the same. The exit happens when the Close falls below the lower line or below the highest Close since entry minus k times the ATR, whichever comes first.
5. Turns each signal into a position by delaying it one day, so the strategy never trades on the close that produced the signal.
6. Charges a fee of 5 bps every time the position changes.
7. Compares the two strategies with buy and hold and saves one image with the equity curves and a table of metrics.

## How to run

Install the packages once:

```
pip install yfinance pandas numpy matplotlib
```

Then run the script. It needs an internet connection, and it finds its own folder, so it does not matter where you run it from:

```
python Quant_technical_breakout_strategy.py
```

The script creates two folders next to itself:

- `data/` with the downloaded prices (`gspc.csv`)
- `results/` with one image per run, named `breakout_N<N>.png`

Both folders are listed in `.gitignore` and are not committed. A chart window opens at the end. The image is saved before it opens, so closing the window is enough.

## Parameters

They are all at the top of the relevant section of the script.

| Parameter | Value | Meaning |
|---|---|---|
| `N` | 20, 50, 100 (change it and run again) | Length of the Donchian channel in days |
| `atr_window` | 14 | Days averaged to get the ATR |
| `k` | 2 | Stop distance in ATRs below the highest close since entry |
| `fee` | 0.0005 | 5 bps charged on every change of position |
| `start_date`, `end_date` | 2000-01-01, 2026-11-14 | Period downloaded (the end date is not included) |

## Metrics

- Total return: final equity value divided by starting value, minus 1.
- Annualised return: (1 + total return) ^ (252 / number of trading days) - 1.
- Volatility: standard deviation of daily returns times the square root of 252.
- Sharpe ratio: annualised return divided by volatility. No risk-free rate is subtracted.
- Max drawdown: the lowest value of equity divided by its running peak, minus 1.
- Trades per year: number of position changes divided by years. A buy and a sell each count as one trade, so a full round trip counts as two.

## Results

S&P 500, 2000-01-03 to 2026-11-13, fee 5 bps, ATR window 14 and k = 2. The values are fractions (0.10 = 10%).

| Strategy | Annualised return | Volatility | Max drawdown | Sharpe | Trades per year |
|---|---|---|---|---|---|
| Buy and hold | 0.063 | 0.192 | -0.568 | 0.330 | |
| Donchian, N = 20 | 0.036 | 0.106 | -0.351 | 0.339 | 6.1 |
| Donchian + ATR, N = 20 | 0.012 | 0.083 | -0.374 | 0.140 | 11.0 |
| Donchian, N = 50 | 0.036 | 0.110 | -0.264 | 0.325 | 2.7 |
| Donchian + ATR, N = 50 | -0.006 | 0.063 | -0.315 | -0.092 | 8.7 |
| Donchian, N = 100 | 0.043 | 0.108 | -0.233 | 0.396 | 1.2 |
| Donchian + ATR, N = 100 | 0.000 | 0.054 | -0.224 | -0.009 | 7.1 |

## Assumptions and limits

- Long-only: the position is 1 or 0, never short.
- Cash earns nothing, so time out of the market costs more here than it would in practice.
- `^GSPC` is a price index, so dividends are not included. There is no slippage and no tax.
- Returns are close to close, and the position is the signal delayed by one day. That means a trade is assumed to happen at the close that produced the signal. Trading at the next open would be a stricter test, which I did not run.
- One index, one period, and fixed parameters. There is no separate period for testing.
- Market data is never committed. The script downloads it again on every run.
