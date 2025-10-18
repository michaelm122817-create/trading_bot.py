import pandas as pd
import yfinance as yf
import ccxt
import time
from datetime import datetime

# Configuration (customize these)
SYMBOL = 'NVDA'  # High-yield stock (or crypto pair, e.g., 'BTC/USD' for ccxt)
INTERVAL = '1d'  # Data interval (1d for daily, 1h for hourly)
MOMENTUM_WINDOW = 5  # Lookback for momentum (days)
VOLATILITY_WINDOW = 20  # Lookback for volatility
MOMENTUM_THRESHOLD = 0.07  # 7% price change to trigger trade
VOLATILITY_THRESHOLD = 0.03  # Daily std dev > 3% for high-yield
INITIAL_CASH = 10000  # Starting capital in USD
POSITION_SIZE = 0.3  # Fraction of cash per trade (aggressive for high-yield)
PROFIT_TARGET = 1000  # Profit threshold to trigger withdrawal
WITHDRAWAL_AMOUNT = 500  # Cash to withdraw per $1,000 profit

# Simulated portfolio
portfolio = {
    'cash': INITIAL_CASH,
    'holdings': 0,
    'value': INITIAL_CASH,
    'realized_profits': 0,  # Tracks profits from closed trades
    'withdrawn_cash': 0  # Tracks cash taken out
}

# Fetch data (stocks via yfinance, crypto via ccxt)
def fetch_data(symbol, interval, source='yfinance'):
    if source == 'yfinance':
        stock = yf.Ticker(symbol)
        df = stock.history(period='1d', interval=interval)  # Incremental fetch
        df = df[['Close']].copy()
    elif source == 'ccxt':
        exchange = ccxt.binance()
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe='1D')
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'Close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
    df['momentum'] = df['Close'].pct_change(MOMENTUM_WINDOW)
    df['volatility'] = df['Close'].pct_change().rolling(VOLATILITY_WINDOW).std()
    return df

# Trading logic (momentum + volatility for high-yield)
def trade_signal(df):
    if len(df) < max(MOMENTUM_WINDOW, VOLATILITY_WINDOW):
        return 'hold'
    latest = df.iloc[-1]
    if (latest['momentum'] > MOMENTUM_THRESHOLD and 
        latest['volatility'] > VOLATILITY_THRESHOLD):
        return 'buy'
    elif latest['momentum'] < -MOMENTUM_THRESHOLD and portfolio['holdings'] > 0:
        return 'sell'
    return 'hold'

# Manage profit withdrawal
def manage_profits(portfolio):
    if portfolio['realized_profits'] >= PROFIT_TARGET:
        withdrawals = int(portfolio['realized_profits'] // PROFIT_TARGET)
        total_withdrawal = withdrawals * WITHDRAWAL_AMOUNT
        portfolio['cash'] -= total_withdrawal
        portfolio['withdrawn_cash'] += total_withdrawal
        portfolio['realized_profits'] -= withdrawals * PROFIT_TARGET
        print(f"{datetime.now()}: Withdrew ${total_withdrawal:.2f} cash")
    return portfolio

# Execute trade
def execute_trade(signal, price, portfolio):
    global INITIAL_CASH
    if signal == 'buy' and portfolio['cash'] > 0:
        shares = (portfolio['cash'] * POSITION_SIZE) / price
        portfolio['holdings'] += shares
        portfolio['cash'] -= shares * price
        print(f"{datetime.now()}: Bought {shares:.2f} shares at ${price:.2f}")
    elif signal == 'sell' and portfolio['holdings'] > 0:
        cash_earned = portfolio['holdings'] * price
        profit = cash_earned - (portfolio['holdings'] * portfolio.get('buy_price', price))
        portfolio['realized_profits'] += profit
        portfolio['cash'] += cash_earned
        print(f"{datetime.now()}: Sold {portfolio['holdings']:.2f} shares at ${price:.2f}, "
              f"Profit: ${profit:.2f}")
        portfolio['holdings'] = 0
        portfolio = manage_profits(portfolio)
    portfolio['value'] = portfolio['cash'] + portfolio['holdings'] * price
    if signal == 'buy':
        portfolio['buy_price'] = price
    return portfolio

# Main trading loop (simulated)
def run_bot(symbol, interval, source='yfinance'):
    print(f"Starting trading bot for {symbol}...")
    attempt = 0
    while True:
        try:
            df = fetch_data(symbol, interval, source)
            signal = trade_signal(df)
            latest_price = df['Close'].iloc[-1]
            print(f"Price: ${latest_price:.2f}, Signal: {signal}, "
                  f"Portfolio Value: ${portfolio['value']:.2f}, "
                  f"Realized Profits: ${portfolio['realized_profits']:.2f}, "
                  f"Withdrawn: ${portfolio['withdrawn_cash']:.2f}")
            portfolio.update(execute_trade(signal, latest_price, portfolio))
            time.sleep(5)  # 5 seconds for faster testing
            attempt = 0
        except Exception as e:
            attempt += 1
            print(f"Error: {e}, retrying in {2**attempt}s")
            time.sleep(2**attempt)

# Run the bot
if __name__ == "__main__":
    run_bot(SYMBOL, INTERVAL, source='yfinance')  # Switch to 'ccxt' for crypto