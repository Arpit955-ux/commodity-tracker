import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
from fetcher import (
    fetch_all_prices, fetch_historical, fetch_crypto_historical,
    fetch_period_stats, fetch_usd_to_inr,
    YFINANCE_SYMBOLS, COINGECKO_IDS, ALL_COMMODITIES,
)
from alerts import (
    load_alerts, add_alert, delete_alert, check_alerts,
    load_portfolio, add_holding, delete_holding, calculate_portfolio,
)

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="Commodity Tracker", page_icon="📈", layout="wide")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0d1117; color: #e6edf3; }
    .metric-card { background:#161b22; border:1px solid #30363d; border-radius:12px; padding:20px 24px; margin-bottom:12px; }
    .metric-card:hover { border-color:#58a6ff; transition:border-color 0.2s; }
    .commodity-name { font-size:12px; color:#8b949e; font-weight:700; letter-spacing:0.1em; text-transform:uppercase; }
    .commodity-price { font-size:26px; font-weight:700; color:#e6edf3; margin:4px 0; font-family:'Courier New',monospace; }
    .inr-price { font-size:13px; color:#8b949e; margin-bottom:4px; font-family:'Courier New',monospace; }
    .change-positive { color:#3fb950; font-size:13px; font-weight:600; }
    .change-negative { color:#f85149; font-size:13px; font-weight:600; }
    .badge-positive { background:#1a3a1f; color:#3fb950; border-radius:6px; padding:2px 8px; font-size:12px; font-weight:600; margin-right:4px; }
    .badge-negative { background:#3a1a1a; color:#f85149; border-radius:6px; padding:2px 8px; font-size:12px; font-weight:600; margin-right:4px; }
    .stat-box { background:#0d1117; border-radius:8px; padding:10px 14px; margin-top:8px; font-size:13px; color:#8b949e; }
    .stat-val { color:#e6edf3; font-weight:600; font-family:'Courier New',monospace; }
    .section-label { font-size:11px; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:#58a6ff; border-left:3px solid #58a6ff; padding-left:10px; margin:24px 0 12px 0; }
    .alert-triggered { background:#2a1a0a; border:1px solid #f0883e; border-radius:8px; padding:12px 16px; margin-bottom:8px; }
    .pnl-positive { color:#3fb950; font-weight:700; }
    .pnl-negative { color:#f85149; font-weight:700; }
    .last-updated { font-size:12px; color:#8b949e; text-align:right; }
    #MainMenu{visibility:hidden;} footer{visibility:hidden;} header{visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.markdown("## 📈 Commodity Price Tracker")
    st.markdown("<div style='color:#8b949e;font-size:14px;margin-top:-10px'>Live prices · Gold · Silver · Crude Oil · Bitcoin · Ethereum</div>", unsafe_allow_html=True)
with col_refresh:
    st.markdown("<br>", unsafe_allow_html=True)
    st.button("🔄 Refresh", use_container_width=True)

st.markdown("---")

# ── Fetch data ────────────────────────────────────────────────────────────────
with st.spinner("Fetching latest prices..."):
    prices  = fetch_all_prices()
    usd_inr = fetch_usd_to_inr()

now = datetime.now().strftime("%d %b %Y, %I:%M %p")
st.markdown(f"<div class='last-updated'>USD/INR: ₹{usd_inr} &nbsp;·&nbsp; Last updated: {now}</div>", unsafe_allow_html=True)

# ── Triggered alerts banner ───────────────────────────────────────────────────
triggered = check_alerts(prices)
if triggered:
    st.markdown("<div class='section-label'>🔔 Alerts Triggered</div>", unsafe_allow_html=True)
    for t in triggered:
        sign = "risen above" if t["condition"] == "above" else "fallen below"
        st.markdown(f"<div class='alert-triggered'>⚡ <b>{t['commodity']}</b> has {sign} <b>${t['target']:,.2f}</b></div>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "🔔 Alerts", "💼 Portfolio"])


# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — DASHBOARD
# ════════════════════════════════════════════════════════════════════════════
with tab1:
    period_map   = {"7 Days": ("7d", 7), "1 Month": ("1mo", 30), "3 Months": ("3mo", 90)}
    period_label = st.radio("Period", list(period_map.keys()), horizontal=True, index=1)
    period_yf, period_days = period_map[period_label]

    def render_card(item, stats):
        if item["error"]:
            st.markdown(f"<div class='metric-card'><div class='commodity-name'>{item['name']}</div><div style='color:#f85149'>⚠ No data</div></div>", unsafe_allow_html=True)
            return
        p   = item["price"]
        chg = item["change"]
        pct = item["change_pct"]
        inr_str   = f"₹{p * usd_inr:,.0f}" if p else ""
        if chg is None:
            change_html = "<span style='color:#8b949e'>— N/A</span>"
        elif chg >= 0:
            change_html = f"<span class='change-positive'>▲ +${chg:,.2f} (+{pct:.2f}%)</span>"
        else:
            change_html = f"<span class='change-negative'>▼ ${chg:,.2f} ({pct:.2f}%)</span>"
        pc = stats.get("period_change_pct")
        badge = ""
        if pc is not None:
            bc  = "badge-positive" if pc >= 0 else "badge-negative"
            sgn = "+" if pc >= 0 else ""
            badge = f"<span class='{bc}'>{sgn}{pc:.1f}% {period_label}</span>"
        h, l, a = stats.get("high"), stats.get("low"), stats.get("avg")
        stats_html = f"<div class='stat-box'>H <span class='stat-val'>${h:,.2f}</span> &nbsp; L <span class='stat-val'>${l:,.2f}</span> &nbsp; Avg <span class='stat-val'>${a:,.2f}</span></div>" if h and l and a else ""
        st.markdown(f"""<div class='metric-card'>
            <div class='commodity-name'>{item['name']}</div>
            <div class='commodity-price'>${p:,.2f}</div>
            <div class='inr-price'>{inr_str}</div>
            {change_html} &nbsp; {badge}
            {stats_html}
        </div>""", unsafe_allow_html=True)

    st.markdown("<div class='section-label'>Commodities</div>", unsafe_allow_html=True)
    comm_items = [p for p in prices if p["name"] in YFINANCE_SYMBOLS]
    for col, item in zip(st.columns(len(comm_items)), comm_items):
        with col:
            render_card(item, fetch_period_stats(item["name"], period_yf))

    st.markdown("<div class='section-label'>Cryptocurrency</div>", unsafe_allow_html=True)
    crypto_items = [p for p in prices if p["name"] in COINGECKO_IDS]
    for col, item in zip(st.columns(len(crypto_items)), crypto_items):
        with col:
            render_card(item, fetch_period_stats(item["name"], period_yf))

    # Chart
    st.markdown("<div class='section-label'>Price History</div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
    with c1: sel1 = st.selectbox("Commodity 1", ALL_COMMODITIES, index=0)
    with c2:
        compare_on = st.checkbox("Compare", value=False)
        sel2 = st.selectbox("Commodity 2", ALL_COMMODITIES, index=1, disabled=not compare_on)
    with c3: ctype = st.selectbox("Style", ["Line", "Candlestick"])
    with c4: show_inr = st.checkbox("₹ INR", value=False)

    def get_df(name):
        if name in YFINANCE_SYMBOLS:
            return fetch_historical(YFINANCE_SYMBOLS[name], period=period_yf)
        return fetch_crypto_historical(COINGECKO_IDS[name], days=period_days)

    df1 = get_df(sel1)
    df2 = get_df(sel2) if compare_on else pd.DataFrame()
    fig = go.Figure()
    prefix = "₹" if show_inr else "$"
    mul    = usd_inr if show_inr else 1

    if not df1.empty:
        if compare_on and not df2.empty:
            norm = lambda s: (s / s.iloc[0]) * 100
            fig.add_trace(go.Scatter(x=df1.index, y=norm(df1["Close"]), name=sel1, line=dict(color="#58a6ff", width=2)))
            fig.add_trace(go.Scatter(x=df2.index, y=norm(df2["Close"]), name=sel2, line=dict(color="#f0883e", width=2)))
            ytitle = "Normalized (base 100)"
        elif ctype == "Candlestick" and "Open" in df1.columns:
            fig.add_trace(go.Candlestick(x=df1.index,
                open=df1["Open"]*mul, high=df1["High"]*mul,
                low=df1["Low"]*mul,  close=df1["Close"]*mul,
                name=sel1, increasing_line_color="#3fb950", decreasing_line_color="#f85149"))
            ytitle = f"Price ({prefix})"
        else:
            y = df1["Close"] * mul
            fig.add_trace(go.Scatter(x=df1.index, y=y, name=sel1,
                line=dict(color="#58a6ff", width=2), fill="tozeroy", fillcolor="rgba(88,166,255,0.07)"))
            ytitle = f"Price ({prefix})"

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#161b22",
            font=dict(color="#8b949e", size=12), height=380,
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis=dict(gridcolor="#21262d"),
            yaxis=dict(gridcolor="#21262d", tickprefix=prefix, title=ytitle),
            title=dict(text=f"{sel1}{' vs '+sel2 if compare_on else ''} — {period_label}", font=dict(color="#e6edf3", size=14)),
            hovermode="x unified", legend=dict(bgcolor="#161b22"),
        )
        st.plotly_chart(fig, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — ALERTS
# ════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### 🔔 Price Alerts")
    st.markdown("Get notified when a commodity crosses your target price.")

    with st.expander("➕ Add New Alert", expanded=True):
        ac1, ac2, ac3, ac4 = st.columns([2, 1, 2, 1])
        with ac1: alert_commodity = st.selectbox("Commodity", ALL_COMMODITIES, key="al_com")
        with ac2: alert_condition = st.selectbox("Condition", ["above", "below"], key="al_cond")
        with ac3: alert_target    = st.number_input("Target Price (USD)", min_value=0.0, value=100.0, step=1.0, key="al_tgt")
        with ac4:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Add Alert", use_container_width=True):
                add_alert(alert_commodity, alert_condition, alert_target)
                st.success(f"✅ Alert added: {alert_commodity} {alert_condition} ${alert_target:,.2f}")
                st.rerun()

    st.markdown("#### Your Alerts")
    alerts = load_alerts()
    price_map = {p["name"]: p["price"] for p in prices if p["price"] is not None}

    if not alerts:
        st.info("No alerts set yet. Add one above!")
    else:
        for i, alert in enumerate(alerts):
            curr = price_map.get(alert["commodity"])
            curr_str = f"${curr:,.2f}" if curr else "—"
            is_triggered = False
            if curr:
                is_triggered = (alert["condition"] == "above" and curr >= alert["target"]) or \
                               (alert["condition"] == "below" and curr <= alert["target"])

            status = "🔴 TRIGGERED" if is_triggered else "🟡 Watching"
            col_a, col_b, col_c, col_d, col_e = st.columns([2, 1, 2, 2, 1])
            with col_a: st.write(f"**{alert['commodity']}**")
            with col_b: st.write(alert["condition"])
            with col_c: st.write(f"${alert['target']:,.2f}")
            with col_d: st.write(f"Now: {curr_str} · {status}")
            with col_e:
                if st.button("🗑", key=f"del_alert_{i}"):
                    delete_alert(i)
                    st.rerun()


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — PORTFOLIO
# ════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### 💼 Portfolio Tracker")
    st.markdown("Track your holdings and see real-time value in USD and INR.")

    with st.expander("➕ Add / Update Holding", expanded=True):
        pc1, pc2, pc3, pc4 = st.columns([2, 2, 2, 1])
        with pc1: port_commodity = st.selectbox("Commodity", ALL_COMMODITIES, key="pt_com")
        with pc2: port_qty       = st.number_input("Quantity", min_value=0.0001, value=1.0, step=0.01, format="%.4f", key="pt_qty")
        with pc3: port_buy       = st.number_input("Buy Price (USD)", min_value=0.0, value=100.0, step=1.0, key="pt_buy")
        with pc4:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Save", use_container_width=True):
                add_holding(port_commodity, port_qty, port_buy)
                st.success(f"✅ {port_commodity} holding saved!")
                st.rerun()

    holdings = calculate_portfolio(prices, usd_inr)

    if not holdings:
        st.info("No holdings yet. Add one above!")
    else:
        total_usd  = sum(h["value_usd"] for h in holdings if h["value_usd"])
        total_inr  = sum(h["value_inr"] for h in holdings if h["value_inr"])
        total_cost = sum(h["buy_price"] * h["quantity"] for h in holdings if h["buy_price"])
        total_pnl  = total_usd - total_cost

        # Summary row
        s1, s2, s3 = st.columns(3)
        with s1:
            st.metric("Total Value (USD)", f"${total_usd:,.2f}")
        with s2:
            st.metric("Total Value (INR)", f"₹{total_inr:,.0f}")
        with s3:
            pnl_color = "normal" if total_pnl >= 0 else "inverse"
            st.metric("Total P&L", f"${total_pnl:,.2f}", delta=f"{((total_pnl/total_cost)*100):.2f}%" if total_cost else None)

        st.markdown("---")

        # Holdings table
        for h in holdings:
            hc1, hc2, hc3, hc4, hc5, hc6 = st.columns([2, 1, 2, 2, 2, 1])
            pnl_class = "pnl-positive" if (h["pnl_usd"] or 0) >= 0 else "pnl-negative"
            pnl_sign  = "+" if (h["pnl_usd"] or 0) >= 0 else ""

            with hc1: st.write(f"**{h['commodity']}**")
            with hc2: st.write(f"×{h['quantity']}")
            with hc3: st.write(f"Buy: ${h['buy_price']:,.2f}")
            with hc4:
                if h["value_usd"]:
                    st.write(f"${h['value_usd']:,.2f} / ₹{h['value_inr']:,.0f}")
            with hc5:
                if h["pnl_usd"] is not None:
                    st.markdown(f"<span class='{pnl_class}'>{pnl_sign}${h['pnl_usd']:,.2f} ({pnl_sign}{h['pnl_pct']:.2f}%)</span>", unsafe_allow_html=True)
            with hc6:
                if st.button("🗑", key=f"del_hold_{h['commodity']}"):
                    delete_holding(h["commodity"])
                    st.rerun()

        # Pie chart
        st.markdown("<br>", unsafe_allow_html=True)
        pie_data = [(h["commodity"], h["value_usd"]) for h in holdings if h["value_usd"]]
        if pie_data:
            fig_pie = go.Figure(go.Pie(
                labels=[p[0] for p in pie_data],
                values=[p[1] for p in pie_data],
                hole=0.5,
                marker=dict(colors=["#58a6ff", "#3fb950", "#f0883e", "#bc8cff", "#f85149"]),
                textfont=dict(color="#e6edf3"),
            ))
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#8b949e"), height=320,
                margin=dict(l=10, r=10, t=30, b=10),
                legend=dict(bgcolor="#161b22"),
                title=dict(text="Portfolio Allocation", font=dict(color="#e6edf3", size=14)),
            )
            st.plotly_chart(fig_pie, use_container_width=True)

st.markdown("<br><div style='text-align:center;color:#8b949e;font-size:12px'>Phase 3 complete ✅ · Press 🔄 Refresh to update prices</div>", unsafe_allow_html=True)
