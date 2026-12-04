# mean reversion on the s&p 500

this tests a mean reversion strategy on the s&p 500 from 2000 to october 2026 and compares it to just buying and holding the index. i wrote everything in one file, mean_reversion.py.


## the idea

mean reversion means that when a price moves too far away from normal, it tends to come back. so we buy when the price looks unusually low and sell when it is back to normal.

i tested two versions:

- **bollinger:** buy when the close is below the lower bollinger band (20 day average minus 2 standard deviations), sell when the close is back above the middle line (the 20 day average).
- **bollinger & rsi:** same thing, but we only buy if the rsi (14 days) is also below 30, so the price has to look low in two ways.

things i did so the backtest is fair:

- the positions are shifted by 2 days. we see the signal at the close, we can only trade at the next close, and we earn the return from the day after that. this way there is no look-ahead.
- the handover says to shift by one day. i shift by 2 on close-to-close returns, which is the same as a one day delay after trading at the next close (so i never trade on the close that gave the signal).
- every buy and every sell costs 5 bps (0.05%).


## how to run

```
pip install yfinance pandas numpy matplotlib
python mean_reversion.py
```

the first time it downloads the data and saves it in a data folder (this folder is not on github). if you want to change the dates, delete data/sp500_data.csv first so it downloads again.

it prints a table, saves the chart as equity_curves.png and opens it.

the dates and the fee are at the top of the file. the window sizes (20 and 14) and the thresholds (2 standard deviations, rsi below 30) are inside the functions.


## results

s&p 500, 2000-01-03 to 2026-10-30, with the 5 bps fee:

| | bollinger | bollinger & rsi | buy & hold |
|---|---|---|---|
| total return | 0.8221 | 0.4996 | 4.2089 |
| annual return | 0.0227 | 0.0152 | 0.0636 |
| volatility | 0.1301 | 0.1143 | 0.1920 |
| max drawdown | -0.4295 | -0.3664 | -0.5678 |
| sharpe ratio | 0.1742 | 0.1334 | 0.3311 |
| trades per year | 8.8 | 4.9 | - |

<img src="equity_curves.png" width="700" alt="equity curves">

both versions lose to buy and hold. the strategy has smaller drops (the max drawdown is -43% and -37% against -57%) and lower volatility, but it misses most of the long rise of the market, especially after 2012, so the return is much lower and the sharpe ratio is worse. adding the rsi made it trade less and take less risk, but it also made the return and the sharpe lower.


## what went well

- the whole backtest is in one file, split into small functions that each do one thing (add_bollinger, add_rsi, add_signals, add_positions, add_returns, add_equity), so every step can be checked on its own.
- run_strategy runs those steps for each version, so the bollinger version and the bollinger & rsi version use exactly the same code and only the buy signal changes.
- the baseline checks out: buy and hold ends at about 4.2 and the 2008 drawdown is around -57%, which are the known values for the s&p 500.
- the data is downloaded once and saved, so the rest of the code works from the saved file.


## what was harder

- python syntax coming from c++, especially pandas columns and things like rolling and shift.
- python does not declare types, so it was hard to keep track of what each variable was.
- the position is the only part that needs a loop, because today's position depends on yesterday's, while everything else is done on whole columns without a loop.
- working out the shift: with close-to-close returns, shifting by 1 day still trades at the close that gave the signal, so it needs 2.


## what i learned

- how to build a backtest step by step, from the signals to the final stats.
- how look-ahead bias and trading fees change the results, and why a backtest needs a baseline like buy and hold.
- how bollinger bands and the rsi are calculated with pandas (rolling, diff, clip) and how to turn them into buy and sell signals.
- how the stats work: annual return, volatility, max drawdown and the sharpe ratio, and how to count trades per year.


## notes

- the sharpe ratio here is annual return divided by volatility, without subtracting the risk-free rate, so it is a simplified version.
- the rsi is a plain 14 day average, not the smoothed version that some platforms use.
- a "trade" is one buy or one sell, so buying and then selling counts as 2 trades.
- cash earns nothing when we are out of the market.
- ^gspc only follows prices, not dividends, and there are no costs other than the 5 bps fee (no slippage or tax).
- the annual numbers use 252 trading days a year.
- this is one backtest with the standard settings (20 days, 2 standard deviations, rsi below 30). i did not try to tune anything, so the results could change with other settings.
- the data ends on 2026-10-31.