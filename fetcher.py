import yfinance as yf
import requests
import pandas as pd
from datetime import datetime

# --- Commodity symbols for yfinance ---
YFINANCE_SYMBOLS = {
    "Gold":      "GC=F",
    "Silver":    "SI=F",
    "Crude Oil": "CL=F",
}

# --- Crypto IDs for CoinGecko ---
COINGECKO_IDS = {
    "Bitcoin":  "bitcoin",
    "Ethereum": "ethereum",
}

ALL_COMMODITIES = list(YFINANCE_SYMBOLS.keys()) + list(COINGECKO_IDS.keys())


def fetch_usd_to_inr() -> float:
    """Fetch live USD to INR exchange rate."""
    try:
        ticker = yf.Ticker("INR=X")
        hist = ticker.history(period="2d", interval="1d")
        if not hist.empty:
            return round(hist["Close"].iloc[-1], 2)
    except Exception:
        pass
    return 83.5  # fallback


def fetch_yfinance_price(name: str, symbol: str) -> dict:
    """Fetch current price and 24h change for a yfinance commodity."""
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d", interval="1d")

        if hist.empty or len(hist) < 2:
            return {"name": name, "symbol": symbol, "price": None, "change": None, "change_pct": None, "currency": "USD", "error": "No data"}

        current = hist["Close"].iloc[-1]
        previous = hist["Close"].iloc[-2]
        change = current - previous
        change_pct = (change / previous) * 100

        return {
            "name": name,
            "symbol": symbol,
            "price": round(current, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "currency": "USD",
            "error": None,
        }
    except Exception as e:
        return {"name": name, "symbol": symbol, "price": None, "change": None, "change_pct": None, "currency": "USD", "error": str(e)}


def fetch_crypto_prices() -> list[dict]:
    """Fetch current prices and 24h change for crypto via CoinGecko."""
    ids = ",".join(COINGECKO_IDS.values())
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={ids}&vs_currencies=usd&include_24hr_change=true"
    results = []
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        for name, coin_id in COINGECKO_IDS.items():
            coin_data = data.get(coin_id, {})
            price = coin_data.get("usd")
            change_pct = coin_data.get("usd_24h_change")
            change = round((change_pct / 100) * price, 2) if price and change_pct else None

            results.append({
                "name": name,
                "symbol": coin_id.upper(),
                "price": round(price, 2) if price else None,
                "change": change,
                "change_pct": round(change_pct, 2) if change_pct else None,
                "currency": "USD",
                "error": None,
            })
    except Exception as e:
        for name in COINGECKO_IDS:
            results.append({"name": name, "symbol": name.upper(), "price": None, "change": None, "change_pct": None, "currency": "USD", "error": str(e)})
    return results


def fetch_all_prices() -> list[dict]:
    """Fetch all commodity and crypto prices."""
    results = []
    for name, symbol in YFINANCE_SYMBOLS.items():
        results.append(fetch_yfinance_price(name, symbol))
    results.extend(fetch_crypto_prices())
    return results


def fetch_historical(symbol: str, period: str = "1mo") -> pd.DataFrame:
    """Fetch OHLCV history for a yfinance symbol."""
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=period, interval="1d")
        hist.index = pd.to_datetime(hist.index)
        return hist[["Open", "High", "Low", "Close", "Volume"]].dropna()
    except Exception:
        return pd.DataFrame()


def fetch_crypto_historical(coin_id: str, days: int = 30) -> pd.DataFrame:
    """Fetch historical prices for a crypto coin via CoinGecko."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart?vs_currency=usd&days={days}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        prices = data.get("prices", [])
        df = pd.DataFrame(prices, columns=["timestamp", "Close"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df
    except Exception:
        return pd.DataFrame()


def fetch_period_stats(name: str, period: str = "1mo") -> dict:
    """Return High, Low, Average, and period % change for a commodity."""
    if name in YFINANCE_SYMBOLS:
        df = fetch_historical(YFINANCE_SYMBOLS[name], period=period)
    else:
        days_map = {"7d": 7, "1mo": 30, "3mo": 90}
        df = fetch_crypto_historical(COINGECKO_IDS[name], days=days_map.get(period, 30))

    if df.empty:
        return {"high": None, "low": None, "avg": None, "period_change_pct": None}

    high = df["Close"].max()
    low  = df["Close"].min()
    avg  = df["Close"].mean()
    start = df["Close"].iloc[0]
    end   = df["Close"].iloc[-1]
    period_change_pct = ((end - start) / start) * 100

    return {
        "high": round(high, 2),
        "low":  round(low, 2),
        "avg":  round(avg, 2),
        "period_change_pct": round(period_change_pct, 2),
    }
