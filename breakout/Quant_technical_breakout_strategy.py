
#necessary packages
import yfinance as yf   #yahoo finance package
import pandas as pd      #package to work with tables
import os               #package to work with folders
import numpy as np    #package to work with arrays/maths
import matplotlib.pyplot as plt  #package to plot graphs



#create data folder
folder = os.path.dirname(os.path.abspath(__file__)) #find out where breakout folder is located
data_folder = os.path.join(folder, "data")   #define the path for the data folder as the same of breakout
os.makedirs(data_folder, exist_ok=True)   #create the data folder (whenever it is not created)

#download data
start_date = "2000-01-01"  #define the start date for the data
end_date = "2026-11-14"
index = "^GSPC"  
df= yf.download(index, start=start_date, end=end_date)  #download the data from yahoo finance
df.columns = df.columns.get_level_values(0)   #keep only the first level of the column names (Close, High...)


# check whether the data is correctly downloaded
print(df.head()) #print the first 5 rows of the dataframe
print(df.tail()) #shows the last 5 rows of the dataframe
print(df.columns) # shows the names for the collumns of the dataframe

 #put the data on the folder
df.to_csv(os.path.join(data_folder, "gspc.csv"))


#adding collumns for dayly returns, and Donchian Channel
df["Daily Return"] = df["Close"].pct_change().fillna(0) #calculate the daily return and add it to the dataframe
print(df.head()) #print the first 5 rows of the dataframe to check the daily return is correctly calculated

N = 20 
df["Up"] = df["High"].rolling(N).max()  #calculate the rolling high for the last N days and add it to the dataframe
df["Down"] = df["Low"].rolling(N).min()

df["Up"]= df["Up"].shift(1) #shifts the collumn down by one so we don't backtest with future data.
df["Down"]= df["Down"].shift(1)


#now the ATR, which is basically how much the price usually moves in a day, we need it for the stop
atr_window = 14   #how many days we average to get the ATR
k = 2     #the stop sits k ATRs below the highest close since we bought

df["TR1"] = df["High"] - df["Low"]           #how much the price moved inside today
df["TR2"] = (df["High"] - df["Close"].shift(1)).abs()  #distance from yesterday's close to today's high (gap up)
df["TR3"] = (df["Low"] - df["Close"].shift(1)).abs()  #distance from yesterday's close to today's low (gap down)
df["True Range"] = df[["TR1", "TR2", "TR3"]].max(axis=1) #the true range is just the biggest of those three
df["ATR"] = df["True Range"].rolling(atr_window).mean()  #ATR is the average of the last true ranges
#no shift on the ATR, the stop is checked with today's close and the position gets delayed a day later anyway



#defining the trading strategy
def strategy (df, date, current):
    if df.loc[date,"Close"] > df.loc[date,"Up"]:
        return 1
    if df.loc[date,"Close"] < df.loc[date,"Down"]:
        return 0
    else:
        return current


# it is the same as the strategy above, but this one also remembers the highest close since we bought, for the stop
def strategy_atr (df, date, current, highest):
    close = df.loc[date,"Close"]
    if current == 0:              #we are out, so we buy with the same rule as donchian
        if close > df.loc[date,"Up"]:
            return 1, close           #we buy and the highest close starts as today's close
        return 0, 0
    else:                                         #we are in, so update the highest close and check if we have to sell
        highest = max(highest, close)
        if close < df.loc[date,"Down"] or close < highest - k * df.loc[date,"ATR"]:   #sell if below the lower channel OR below the ATR stop
            return 0, 0
        return 1, highest


#constructing the signal collumn
signal=0
df["Signal"]=0
for i in df.index:   #loop that defines the signal for each day
    df.loc[i,"Signal"]=strategy(df, i, signal)
    signal=df.loc[i,"Signal"]


#same loop as the one above but now it also carries the highest close from day to day
signal_atr=0
highest=0
df["Signal ATR"]=0
for i in df.index:
    signal_atr, highest = strategy_atr(df, i, signal_atr, highest)
    df.loc[i,"Signal ATR"]=signal_atr

#constructing the position collumn:

df["Position"]=df["Signal"].shift(1).fillna(0) #gets the position to be the signal from the previous day
df["Position ATR"]=df["Signal ATR"].shift(1).fillna(0)   #same one day delay but for the atr version


#backtesting the strategy

#daily returns with no costs
df["daily returns_strategy_nocosts"]=df["Position"]*df["Daily Return"] 
df["daily returns_ATR_nocosts"]=df["Position ATR"]*df["Daily Return"]   #same thing for the atr version

#building column for strategy returns with costs
fee=0.0005
df["operation"]=df["Position"].diff().fillna(0) #column that shows when we buy or sell
df["daily returns_strategy_w_costs"]=(df["daily returns_strategy_nocosts"]-abs(df["operation"])*fee ).fillna(0)

df["operation ATR"]=df["Position ATR"].diff().fillna(0)   #buys and sells of the atr version
df["daily returns_ATR_w_costs"]=(df["daily returns_ATR_nocosts"]-abs(df["operation ATR"])*fee ).fillna(0)


#returns in strategy and buy hold
df["Equity Breakout"] = (df["daily returns_strategy_w_costs"] + 1).cumprod()
df["Equity Breakout ATR"] = (df["daily returns_ATR_w_costs"] + 1).cumprod()   #equity curve of the atr version
df["Equity BuyHold"] = (df["Daily Return"] + 1).cumprod()



def calculate_metrics(returns):
    equity = (returns + 1).cumprod()     #equity curve built from the returns
    total_return = equity.iloc[-1] - 1      #last value of the curve minus 1
    annualized_return = (1 + total_return) ** (252 / len(returns)) - 1  #return per year
    volatility = returns.std() * np.sqrt(252)    #annualized volatility
    sharpe_ratio = annualized_return / volatility        # returns per risk, the higher the better

    running_peak = equity.cummax()                #highest equity value reached so far
    drawdown = equity / running_peak - 1       #how far below the peak we are each day
    max_drawdown = drawdown.min()          #worst fall (a negative number)

    return {                                                           
        "Total return": total_return,
        "Annualised return": annualized_return,
        "Volatility": volatility,
        "Max drawdown": max_drawdown,
        "Sharpe ratio": sharpe_ratio,
    }

#calculate the metrics for the strategy (with costs) and for buy and hold
strategy_metrics = calculate_metrics(df["daily returns_strategy_w_costs"])
years = len(df) / 252
strategy_metrics["Trades per year"] = df["operation"].abs().sum() / years  #buys and sells per year

atr_metrics = calculate_metrics(df["daily returns_ATR_w_costs"])   #same metrics for the atr version
atr_metrics["Trades per year"] = df["operation ATR"].abs().sum() / years

buyhold_metrics = calculate_metrics(df["Daily Return"])


#table construction: one column per strategy, one row per metric
table = pd.DataFrame({"Breakout": strategy_metrics, "Breakout + ATR": atr_metrics, "Buy and hold": buyhold_metrics})   #atr version is the new middle column
table_display = table.round(3)     #round to 3 decimals (values are fractions: 0.10 = 10%)
print(table_display)    #show the table in the terminal

#folder for the results (charts and tables)
results_folder = os.path.join(folder, "results")
os.makedirs(results_folder, exist_ok=True)


#combined image: equity curves on top, metrics table below
fig, axes = plt.subplots(2, 1, figsize=(12, 11), gridspec_kw={"height_ratios": [3, 1.8]})   #a bit taller than before so the table doesn't get cut

df[["Equity Breakout", "Equity Breakout ATR", "Equity BuyHold"]].plot(ax=axes[0], title="Equity curves")   #top panel: the chart, now with the atr line too
axes[0].set_ylabel("value of 1$ invested")

axes[1].axis("off")   # the second part of the image is a table, so no axis 
 #sets numbers inside the image like they were in table done                                                               
metrics_table = axes[1].table(cellText=table_display.values,    
                              rowLabels=table_display.index,                       
                              colLabels=table_display.columns,                     
                              loc="center")
metrics_table.auto_set_font_size(False)
metrics_table.set_fontsize(12)
metrics_table.scale(1, 1.8)                                                         #make the cells taller

fig.suptitle(f"Donchian breakout (N={N}) with and without ATR stop (window={atr_window}, k={k}) vs buy and hold, {index}, {start_date} to {end_date}, fee {fee*10000:.0f} bps")   #title also shows the atr settings
plt.tight_layout()
plt.savefig(os.path.join(results_folder, f"breakout_N{N}.png"), dpi=150)            #save BEFORE show
plt.show()
