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



def add_bollinger(prices):
    # the middle line is the average of the last 20 closing prices
    prices["middle"] = prices["Close"].rolling(20).mean()                             # rolling(20) means "look at the last 20 rows", and mean() means "take the average of those rows"

    wiggle = prices["Close"].rolling(20).std()                                        # the "wiggle" is the standard deviation of the last 20 closing prices

    # the bands: 2 standard deviations above / below the middle line
    prices["upper"] = prices["middle"] + 2 * wiggle                                   # we are creating new columns in the prices table, called "upper" and "lower", which are the upper and lower Bollinger bands
    prices["lower"] = prices["middle"] - 2 * wiggle                                   # the first 19 rows are "NaN" (empty) because we don't have enough data to calculate the average and standard deviation for those rows yet

    return prices



def add_signals(prices):
    # the price fell below the lower band, so it looks unusually low: buy
    prices["buy"] = prices["Close"] < prices["lower"]                                 # we are creating a new column in the prices table called "buy", which is True if the closing price is below the lower band

    # the price is back above its normal level: sell
    prices["sell"] = prices["Close"] > prices["middle"]                               # we are creating a new column in the prices table called "sell", which is True if the closing price is above the middle band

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



if __name__ == "__main__":                                                            # this is where the program starts when the file is run
    prices = get_prices()
    prices = add_bollinger(prices)                                                    # add the bollinger bands: middle line, upper band and lower band (adds three new columns to the prices table)
    prices = add_signals(prices)     
    prices = add_positions(prices)                                                    # add the positions (adds one new column to the prices table)
    print(prices[["Close", "buy", "sell", "position"]].tail(20))                      # to check: print the last 20 rows of the prices table, showing the closing price, whether there is a buy signal, whether there is a sell signal, and whether we are holding the index

