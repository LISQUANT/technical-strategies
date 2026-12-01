import os
import pandas as pd
import numpy as np
import yfinance
import matplotlib.pyplot as plt

# dates for the data and the cost of each trade (5 bps = 0.05%)
start_date = "2000-01-01"
end_date = "2026-10-31"
fee = 0.0005

# get the S&P 500 prices and save them so we only download once
def download_data():
    prices = yfinance.download(tickers="^GSPC", start=start_date, end=end_date)
    prices.columns = prices.columns.get_level_values(0)  # drops the extra ticker row in the header
    os.makedirs("data", exist_ok=True)
    prices.to_csv("data/sp500_data.csv")


# if we don't have the file yet, download it first
def get_prices():
    if not os.path.exists("data/sp500_data.csv"):
        download_data()
    prices = pd.read_csv("data/sp500_data.csv", index_col=0, parse_dates=True)
    return prices


def add_bollinger(prices):
    # the middle line is the average of the last 20 closing prices
    prices["middle"] = prices["Close"].rolling(20).mean()

    # the "wiggle" is the standard deviation of the last 20 closing prices
    wiggle = prices["Close"].rolling(20).std()

    # the bands: 2 standard deviations above / below the middle line
    prices["upper"] = prices["middle"] + 2 * wiggle
    prices["lower"] = prices["middle"] - 2 * wiggle

    return prices


# bollinger bands, signals, positions, returns, stats and the plot go here, one function each


if __name__ == "__main__":
    prices = get_prices()
    prices = add_bollinger(prices)
    print(prices.head())