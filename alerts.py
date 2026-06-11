import json
import os

ALERTS_FILE = "alerts.json"
PORTFOLIO_FILE = "portfolio.json"


# ── Alerts ────────────────────────────────────────────────────────────────────

def load_alerts() -> list[dict]:
    if os.path.exists(ALERTS_FILE):
        with open(ALERTS_FILE, "r") as f:
            return json.load(f)
    return []


def save_alerts(alerts: list[dict]):
    with open(ALERTS_FILE, "w") as f:
        json.dump(alerts, f, indent=2)


def add_alert(commodity: str, condition: str, target: float):
    """Add a new price alert. condition: 'above' or 'below'"""
    alerts = load_alerts()
    alerts.append({
        "commodity": commodity,
        "condition": condition,
        "target": target,
        "triggered": False,
    })
    save_alerts(alerts)


def delete_alert(index: int):
    alerts = load_alerts()
    if 0 <= index < len(alerts):
        alerts.pop(index)
        save_alerts(alerts)


def check_alerts(prices: list[dict]) -> list[dict]:
    """Check which alerts have been triggered. Returns list of triggered alerts."""
    alerts = load_alerts()
    price_map = {p["name"]: p["price"] for p in prices if p["price"] is not None}
    triggered = []

    for alert in alerts:
        current = price_map.get(alert["commodity"])
        if current is None:
            continue
        if alert["condition"] == "above" and current >= alert["target"]:
            triggered.append(alert)
        elif alert["condition"] == "below" and current <= alert["target"]:
            triggered.append(alert)

    return triggered


# ── Portfolio ─────────────────────────────────────────────────────────────────

def load_portfolio() -> list[dict]:
    if os.path.exists(PORTFOLIO_FILE):
        with open(PORTFOLIO_FILE, "r") as f:
            return json.load(f)
    return []


def save_portfolio(portfolio: list[dict]):
    with open(PORTFOLIO_FILE, "w") as f:
        json.dump(portfolio, f, indent=2)


def add_holding(commodity: str, quantity: float, buy_price: float):
    """Add or update a holding."""
    portfolio = load_portfolio()
    # Update if exists
    for item in portfolio:
        if item["commodity"] == commodity:
            item["quantity"] = quantity
            item["buy_price"] = buy_price
            save_portfolio(portfolio)
            return
    portfolio.append({
        "commodity": commodity,
        "quantity": quantity,
        "buy_price": buy_price,
    })
    save_portfolio(portfolio)


def delete_holding(commodity: str):
    portfolio = load_portfolio()
    portfolio = [p for p in portfolio if p["commodity"] != commodity]
    save_portfolio(portfolio)


def calculate_portfolio(prices: list[dict], usd_inr: float) -> list[dict]:
    """Calculate current value, P&L for each holding."""
    price_map = {p["name"]: p["price"] for p in prices if p["price"] is not None}
    portfolio = load_portfolio()
    results = []

    for item in portfolio:
        name = item["commodity"]
        qty  = item["quantity"]
        buy  = item["buy_price"]
        curr = price_map.get(name)

        if curr is None:
            results.append({**item, "current_price": None, "value_usd": None,
                             "value_inr": None, "pnl_usd": None, "pnl_pct": None})
            continue

        value_usd = curr * qty
        cost_usd  = buy * qty
        pnl_usd   = value_usd - cost_usd
        pnl_pct   = ((curr - buy) / buy) * 100

        results.append({
            "commodity":     name,
            "quantity":      qty,
            "buy_price":     buy,
            "current_price": curr,
            "value_usd":     round(value_usd, 2),
            "value_inr":     round(value_usd * usd_inr, 0),
            "pnl_usd":       round(pnl_usd, 2),
            "pnl_pct":       round(pnl_pct, 2),
        })

    return results
