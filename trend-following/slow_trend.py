# Slow trend - LIS Quantitative Research, Classic Strategy Replication
# Moving-average crossover (50/200) and 12-month momentum vs buy & hold
# on the S&P 500, after transaction costs.

import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ---------------------------------------------------------------
# Settings
# ---------------------------------------------------------------
TICKER = "^GSPC"        # S&P 500 price index
START = "2000-01-01"
COST = 0.0005           # 5 bps per trade
SHORT_MA = 50
LONG_MA = 200
MOM_DAYS = 252          # about 12 months of trading days
DAYS_PER_YEAR = 252

# ---------------------------------------------------------------
# 1. Data (downloaded every run, never saved to the repository)
# ---------------------------------------------------------------
data = yf.download(TICKER, start=START, auto_adjust=True, progress=False)
price = data["Close"].squeeze().dropna()
returns = price.pct_change().fillna(0)

# ---------------------------------------------------------------
# 2. Signals: 1 = invested, 0 = cash
# ---------------------------------------------------------------
ma_short = price.rolling(SHORT_MA).mean()
ma_long = price.rolling(LONG_MA).mean()
signal_ma = (ma_short > ma_long).astype(int)

momentum = price / price.shift(MOM_DAYS) - 1
signal_mom = (momentum > 0).astype(int)

# ---------------------------------------------------------------
# 3. Backtest
# ---------------------------------------------------------------
def backtest(signal):
    """Signal from day t's close is applied to day t+1's return
    (shift by one day = no look-ahead bias). 5 bps charged per trade."""
    position = signal.shift(1).fillna(0)
    trades = position.diff().abs().fillna(0)
    strat_returns = position * returns - trades * COST
    return strat_returns, trades

ret_ma, trades_ma = backtest(signal_ma)
ret_mom, trades_mom = backtest(signal_mom)
ret_bh = returns.copy()
trades_bh = pd.Series(0.0, index=returns.index)
trades_bh.iloc[0] = 1                    # one purchase at the start

# Compare everything from the same start date: the first day both rules
# have a valid signal (200 days for the MA, 252 days for momentum)
first_day = max(ma_long.first_valid_index(), momentum.first_valid_index())
results = {
    "MA 50/200": (ret_ma.loc[first_day:], trades_ma.loc[first_day:]),
    "12m momentum": (ret_mom.loc[first_day:], trades_mom.loc[first_day:]),
    "Buy & hold": (ret_bh.loc[first_day:], trades_bh.loc[first_day:]),
}

# ---------------------------------------------------------------
# 4. Metrics
# ---------------------------------------------------------------
def metrics(r, trades):
    equity = (1 + r).cumprod()
    years = len(r) / DAYS_PER_YEAR
    annual_return = equity.iloc[-1] ** (1 / years) - 1
    volatility = r.std() * np.sqrt(DAYS_PER_YEAR)
    sharpe = r.mean() / r.std() * np.sqrt(DAYS_PER_YEAR)   # risk-free rate = 0
    max_drawdown = (equity / equity.cummax() - 1).min()
    return {
        "Final value of 1": round(equity.iloc[-1], 2),
        "Annual return": f"{annual_return:.1%}",
        "Volatility": f"{volatility:.1%}",
        "Sharpe ratio": round(sharpe, 2),
        "Max drawdown": f"{max_drawdown:.1%}",
        "Trades per year": round(trades.sum() / years, 1),
    }

table = pd.DataFrame({name: metrics(r, t) for name, (r, t) in results.items()})
print(f"\nResults from {first_day.date()} to {price.index[-1].date()}\n")
print(table)

# ---------------------------------------------------------------
# 5. Chart
# ---------------------------------------------------------------
plt.figure(figsize=(12, 5))
for name, (r, _) in results.items():
    plt.plot((1 + r).cumprod(), label=name)
plt.yscale("log")
plt.legend()
plt.title("S&P 500: growth of 1 unit invested (after costs, log scale)")
plt.tight_layout()
plt.savefig("equity_curves.png", dpi=150)
plt.show()