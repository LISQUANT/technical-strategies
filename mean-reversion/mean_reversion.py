import yfinance
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# dates for the data and the cost of each trade (5 bps = 0.05%)
start_date = "2000-01-01"
end_date = "2026-10-31"
fee = 0.0005


# get the S&P 500 prices and save them so we only download once
def download_data():
    prices = yfinance.download(tickers="^GSPC", start=start_date, end=end_date)       # "^GSPC" is the S&P 500's ticker
    prices.columns = prices.columns.get_level_values(0)                               # deletes the extra ticker row in the header
    os.makedirs("data", exist_ok=True)                                                # makedirs is the command "make a folder", called "data" in this case, and exist_ok=True means "don't throw an error if the folder already exists"
    prices.to_csv("data/sp500_data.csv")                                              # saves the prices to a CSV file so we don't have to download them again (the columns are Close, High, Low, Open and Volume)


def get_prices():
    if not os.path.exists("data/sp500_data.csv"):                                     # if we don't have the file yet, download it first
        download_data()                                                               # calling the function we just defined above to download the data
    prices = pd.read_csv("data/sp500_data.csv", index_col=0, parse_dates=True)        # load the saved file, using the dates as the row labels (as real dates, not text)
    return prices                                                                     # here prices is a different variable than the one in download_data (a table)


# bollinger bands: a "normal zone" around the price, made of the 20-day average and two bands 2 standard deviations above and below it.
# a close below the lower band means the price is unusually low
def add_bollinger(prices):
    # the middle line is the average of the last 20 closing prices
    prices["middle"] = prices["Close"].rolling(20).mean()                             # rolling(20) means "look at the last 20 rows", and mean() means "take the average of those rows"

    wiggle = prices["Close"].rolling(20).std()                                        # the "wiggle" is the standard deviation of the last 20 closing prices

    # the bands: 2 standard deviations above / below the middle line
    prices["upper"] = prices["middle"] + 2 * wiggle                                   # we are creating new columns in the prices table, called "upper" and "lower", which are the upper and lower Bollinger bands
    prices["lower"] = prices["middle"] - 2 * wiggle                                   # the first 19 rows are "NaN" (empty) because we don't have enough data to calculate the average and standard deviation for those rows yet

    return prices


# relative strength index: a score from 0 to 100 showing if the price has mostly risen or fallen over the last 14 days.
# below 30 means it fell a lot (oversold), above 70 means it rose a lot (overbought)
def add_rsi(prices):
    change = prices["Close"].diff()                                                   # today's close minus yesterday's
    gains = change.clip(lower=0)                                                      # clip(lower=0) means nothing below zero is allowed and every negative value becomes zero (keeps only the rises)
    losses = -change.clip(upper=0)                                                    # does the opposite of gains (minus sign to make them a size instead of a negative number)
    avg_gain = gains.rolling(14).mean()                                               # the average rise over the last 14 days
    avg_loss = losses.rolling(14).mean()                                              # the average fall over the last 14 days
    rs = avg_gain / avg_loss                                                          # how big the rises are compared to the falls
    prices["rsi"] = 100 - 100 / (1 + rs)                                              # makes it a score from 0 to 100, creates a new column to the prices table
    return prices


# mean reversion: prices that move too far from normal tend to come back, so we buy below the lower band and sell when the price is back above the middle line
def add_signals(prices, use_rsi):
    # the price fell below the lower band, so it looks unusually low: buy
    if use_rsi:
        prices["buy"] = (prices["Close"] < prices["lower"]) & (prices["rsi"] < 30)    # version 2: we are creating a new column in the prices table called "buy", which is True if the closing price is below the lower band AND oversold
    else:
        prices["buy"] = prices["Close"] < prices["lower"]                             # version 1: below the lower band only

    # the price is back above its normal level: sell
    prices["sell"] = prices["Close"] > prices["middle"]                               # we are creating a new column in the prices table called "sell", which is True if the closing price is above the middle band (same for both versions)

    return prices


def add_positions(prices):
    holding = 0                                                                      # we use this variable to keep track of whether we are holding the index (1) or not (0)
    positions = []                                                                   # empty list, we will add one value to it every day (1 or 0)

    for i in range(len(prices)):
        if holding == 0 and prices["buy"].iloc[i]:                                   # if we are not holding the index and there is a buy signal
            holding = 1                                                              # we buy the index
        elif holding == 1 and prices["sell"].iloc[i]:                                # if we are holding the index and there is a sell signal
            holding = 0                                                              # we sell the index
        positions.append(holding)                                                    # we add the current holding status (1 or 0) to the positions list

    prices["position"] = positions                                                   # creates a new column in the prices table called "position"
    return prices


def add_returns(prices):                                                             # calculates the returns of the market and the strategy, taking into account the trading fees
    prices["market_return"] = prices["Close"].pct_change().fillna(0)                 # daily percentage change in the closing price, which is the market return
                                                                                     # we created a new column in the prices table called "market_return"
    prices["held"] = prices["position"].shift(2).fillna(0)                           # we shift the position by 2 days: we see the signal at the close of day t, we can only trade at the close of day t+1, so we only earn the return from day t+2
                                                                                     # held is a new column in the prices table that tells us whether we are holding the index (1) or not (0) on each day, based on our position two days ago
    trades = prices["held"].diff().abs().fillna(0)                                   # trades is a variable, diff() is today minus yesterday, so it is 1 when we buy and -1 when we sell, abs() makes both count as a trade

    prices["strategy_return"] = prices["held"] * prices["market_return"] - trades * fee
    return prices                                                                    # new column in the prices table called "strategy_return", which is the return of our strategy (the return of the market when we are holding the index, minus the trading fees when we trade)


def add_equity(prices):                                                              # equity curves are the cumulative returns of the strategy and the market, which show how much money we would have made if we invested 1$
    prices["equity_strategy"] = (1 + prices["strategy_return"]).cumprod()            # cumprod() is the cumulative product, which means we multiply the returns together to get the total return
    prices["equity_buyhold"] = (1 + prices["market_return"]).cumprod()               # we are creating two new columns in the prices table called equity_strategy and equity_buyhold
    return prices


# this runs the four steps above
def run_strategy(prices, use_rsi):
    prices = add_signals(prices.copy(), use_rsi)                                     # copy() makes a separate copy of the table, so version 1 and version 2 don't overwrite each other's columns
    prices = add_positions(prices)
    prices = add_returns(prices)
    prices = add_equity(prices)
    return prices                                                                    # gives back the table with all the new columns for this version


def get_stats(returns):                                                              # calculates summary statistics of the returns
    equity = (1 + returns).cumprod()                                                 # growth of 1$ invested in the strategy or the market, which is the cumulative product of the returns
    total_return = equity.iloc[-1] - 1                                               # iloc[-1] is the last value of the equity curve, which is the total return
    years = len(returns) / 252                                                       # there are about 252 trading days in a year
    annual_return = (1 + total_return) ** (1 / years) - 1                            # yearly rate that gives the same total over the years, which is the annualized return
    volatility = returns.std() * np.sqrt(252)                                        # standard deviation of the returns, multiplied by the square root of 252 to annualize it
    drawdown = (equity / equity.cummax() - 1)                                        # cummax is the highest value the equity curve has reached so far, so eq / cummax - 1 is the percentage drop from the peak (the drawdown)
    max_drawdown = drawdown.min()                                                    # the maximum drawdown is the largest drop from a peak to a trough (the most negative value of the drawdown)
    sharpe = annual_return / volatility                                              # return per unit of risk, higher is better
    return {"total return": total_return, "annual return": annual_return,            # gives a dictionary with all the summary statistics
            "volatility": volatility, "max drawdown": max_drawdown, "sharpe ratio": sharpe}


def print_table(v1, v2):                                                             # prints the table of statistics for both strategies and the market, plus trades per year
    years = len(v1) / 252
    table = pd.DataFrame({"Bollinger": get_stats(v1["strategy_return"]),             # creates a new table with three dictionaries
                          "Bollinger & RSI": get_stats(v2["strategy_return"]),
                          "Buy & Hold": get_stats(v1["market_return"])})             # the market return is the same in v1 and v2, so we can use either one
    print(table.round(4))                                                            # round the numbers to 4 decimal places
    print("trades per year (Bollinger):", round(v1["held"].diff().abs().sum() / years, 1))   # diff abs sum counts the number of trades
    print("trades per year (Bollinger & RSI):", round(v2["held"].diff().abs().sum() / years, 1))


def chart(v1, v2):                                                                   # plots the equity curves of both strategies and the market
    plt.figure(figsize=(10, 5))                                                      # creates a blank chart size 10x5
    plt.plot(v1["equity_strategy"], label="Bollinger")                               # plots the equity curve of version 1 (bollinger only)
    plt.plot(v2["equity_strategy"], label="Bollinger & RSI")                         # plots the equity curve of version 2 (bollinger and rsi)
    plt.plot(v1["equity_buyhold"], label="Buy & Hold")                               # plots the equity curve of the market
    plt.title("Equity curves")                                                       # adds a title to the plot
    plt.ylabel("Equity")                                                             # adds a label to the y-axis
    plt.legend()                                                                     # adds a legend to the plot
    plt.grid(True)                                                                   # adds grid lines to the plot
    plt.savefig("equity_curves.png")                                                 # saves the plot as a PNG file
    plt.show()                                                                       # shows the plot


if __name__ == "__main__":                                                           # this is where the program starts when the file is run
    prices = get_prices()
    prices = add_bollinger(prices)                                                   # add the bollinger bands: middle line, upper band and lower band (adds three new columns to the prices table)
    prices = add_rsi(prices)                                                         # add the rsi (adds one new column to the prices table)
    v1 = run_strategy(prices, False)                                                 # version 1: runs everything with the bollinger bands only (False = don't use the rsi)
    v2 = run_strategy(prices, True)                                                  # version 2: runs everything with the bollinger bands and the rsi (True = use the rsi)

    print_table(v1, v2)                                                              # print the summary statistics of both strategies and the market, and the number of trades per year
    chart(v1, v2)                                                                    # plot the chart with all three equity curves