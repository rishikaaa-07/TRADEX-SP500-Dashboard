

import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import plotly.graph_objects as go
import plotly.express as px
from io import StringIO

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="TradeX | S&P 500",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# CUSTOM CSS - BLACK & GREEN TRADING THEME
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #080C0A;
    color: #FFFFFF;
}

[data-testid="stSidebar"] {
    background-color: #101713;
    border-right: 1px solid #263B2D;
}

h1, h2, h3 {
    color: #39FF88 !important;
}

p, label {
    color: #D0DED4;
}

[data-testid="stMetric"] {
    background: linear-gradient(135deg, #14251B, #0D1711);
    border: 1px solid #245A38;
    padding: 18px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    color: #39FF88;
}

[data-testid="stMetricLabel"] {
    color: #A8BDAE;
}

.stButton > button {
    background-color: #39FF88;
    color: #071109;
    border-radius: 8px;
    border: none;
    font-weight: bold;
    width: 100%;
}

.stButton > button:hover {
    background-color: #20D96C;
    color: black;
}

div[data-baseweb="select"] {
    background-color: #14251B;
}

[data-testid="stDataFrame"] {
    border: 1px solid #245A38;
    border-radius: 10px;
}

hr {
    border-color: #263B2D;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# HEADER
# ==========================================

st.markdown("""
<h1 style='font-size:38px; margin-bottom:0;'>
    📈 TRADEX
</h1>
<p style='color:#39FF88; letter-spacing:3px;'>
    S&P 500 MARKET INTELLIGENCE
</p>
""", unsafe_allow_html=True)

st.markdown("---")


# ==========================================
# LOAD S&P 500 COMPANIES
# ==========================================

@st.cache_data(ttl=86400)
def load_data():

    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    tables = pd.read_html(StringIO(response.text))

    return tables[0]


try:
    df = load_data()

except Exception as e:
    st.error(f"Unable to load company data: {e}")
    st.stop()


# ==========================================
# SIDEBAR FILTERS
# ==========================================

st.sidebar.markdown(
    "<h2 style='color:#39FF88'>⚙️ CONTROL PANEL</h2>",
    unsafe_allow_html=True
)

st.sidebar.markdown("### Market Filters")

sectors = sorted(df["GICS Sector"].dropna().unique())

selected_sector = st.sidebar.selectbox(
    "Select Sector",
    ["All Sectors"] + sectors
)

if selected_sector == "All Sectors":
    filtered_df = df.copy()
else:
    filtered_df = df[
        df["GICS Sector"] == selected_sector
    ].copy()

company_search = st.sidebar.text_input(
    "Search Company",
    placeholder="Search company name..."
)

if company_search:
    filtered_df = filtered_df[
        filtered_df["Security"].str.contains(
            company_search,
            case=False,
            na=False
        )
    ]

if filtered_df.empty:
    st.warning("No companies found. Change your filters.")
    st.stop()


# ==========================================
# COMPANY SELECTION
# ==========================================

selected_company = st.sidebar.selectbox(
    "Choose Company",
    filtered_df["Security"].tolist()
)

company_row = filtered_df[
    filtered_df["Security"] == selected_company
].iloc[0]

symbol = company_row["Symbol"].replace(".", "-")


# ==========================================
# DASHBOARD OVERVIEW
# ==========================================

st.subheader("📊 Market Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "S&P 500 Companies",
    f"{len(df)}"
)

col2.metric(
    "Available Sectors",
    f"{df['GICS Sector'].nunique()}"
)

col3.metric(
    "Filtered Companies",
    f"{len(filtered_df)}"
)

st.markdown("---")


# ==========================================
# STOCK PERIOD SELECTION
# ==========================================

st.subheader(f"📈 {selected_company} ({symbol})")

period = st.selectbox(
    "Select Historical Period",
    ["1mo", "3mo", "6mo", "1y", "2y", "5y", "10y"],
    index=3
)

interval = "1d"

# ==========================================
# FETCH STOCK DATA
# ==========================================

@st.cache_data(ttl=300)
def get_stock_data(ticker, period, interval):

    stock = yf.download(
        ticker,
        period=period,
        interval=interval,
        auto_adjust=True,
        progress=False
    )

    if isinstance(stock.columns, pd.MultiIndex):
        stock.columns = stock.columns.get_level_values(0)

    return stock


if st.button("🔄 Load Stock Market Data"):

    st.session_state["load_stock"] = True

if st.session_state.get("load_stock", False):

    with st.spinner("Fetching stock market data..."):

        try:
            stock_data = get_stock_data(
                symbol,
                period,
                interval
            )

            if stock_data.empty:
                st.warning("No stock data available.")
                st.stop()

            stock_data = stock_data.dropna(
                subset=["Close"]
            )

            # ==================================
            # STOCK METRICS
            # ==================================

            latest_price = float(
                stock_data["Close"].iloc[-1]
            )

            previous_price = float(
                stock_data["Close"].iloc[-2]
            ) if len(stock_data) > 1 else latest_price

            price_change = latest_price - previous_price

            percentage_change = (
                price_change / previous_price
            ) * 100 if previous_price else 0

            highest = float(stock_data["High"].max())

            lowest = float(stock_data["Low"].min())

            total_volume = int(
                stock_data["Volume"].iloc[-1]
            )

            # ==================================
            # METRICS DISPLAY
            # ==================================

            st.markdown("### Market Statistics")

            m1, m2, m3, m4 = st.columns(4)

            m1.metric(
                "Latest Price",
                f"${latest_price:,.2f}"
            )

            m2.metric(
                "Daily Change",
                f"${price_change:,.2f}",
                f"{percentage_change:.2f}%"
            )

            m3.metric(
                "Period High",
                f"${highest:,.2f}"
            )

            m4.metric(
                "Period Low",
                f"${lowest:,.2f}"
            )

            st.markdown("---")

            # ==================================
            # GREEN INTERACTIVE LINE CHART
            # ==================================

            st.markdown("### 📈 Price Performance")

            fig = go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=stock_data.index,
                    y=stock_data["Close"],
                    mode="lines",
                    name="Closing Price",
                    line=dict(
                        color="#39FF88",
                        width=2.5
                    ),
                    fill="tozeroy",
                    fillcolor="rgba(57,255,136,0.08)",
                    hovertemplate=
                    "<b>Date:</b> %{x}<br>" +
                    "<b>Price:</b> $%{y:.2f}" +
                    "<extra></extra>"
                )
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#080C0A",
                plot_bgcolor="#101713",
                font=dict(color="#FFFFFF"),
                height=500,
                hovermode="x unified",
                xaxis_title="Date",
                yaxis_title="Stock Price (USD)",
                margin=dict(l=20, r=20, t=40, b=20),
                xaxis=dict(
                    showgrid=False,
                    rangeslider=dict(visible=False)
                ),
                yaxis=dict(
                    gridcolor="#263B2D"
                ),
                legend=dict(
                    orientation="h"
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            # ==================================
            # TRADING VOLUME
            # ==================================

            st.markdown("### 📊 Trading Volume")

            volume_fig = go.Figure()

            volume_fig.add_trace(
                go.Bar(
                    x=stock_data.index,
                    y=stock_data["Volume"],
                    marker_color="#39FF88",
                    name="Volume"
                )
            )

            volume_fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#080C0A",
                plot_bgcolor="#101713",
                height=300,
                xaxis_title="Date",
                yaxis_title="Volume",
                font=dict(color="white"),
                xaxis=dict(showgrid=False),
                yaxis=dict(gridcolor="#263B2D")
            )

            st.plotly_chart(
                volume_fig,
                use_container_width=True
            )

            # ==================================
            # HISTORICAL DATA
            # ==================================

            st.markdown("### 📋 Historical Stock Data")

            st.dataframe(
                stock_data.sort_index(
                    ascending=False
                ),
                use_container_width=True
            )

            # ==================================
            # DOWNLOAD DATA
            # ==================================

            csv = stock_data.to_csv()

            st.download_button(
                "⬇️ Download Stock Data",
                data=csv,
                file_name=f"{symbol}_stock_data.csv",
                mime="text/csv"
            )

        except Exception as e:
            st.error(f"Stock data error: {e}")


# ==========================================
# COMPANY DIRECTORY
# ==========================================

st.markdown("---")

st.subheader("🏢 S&P 500 Company Directory")

st.write(
    f"Showing {len(filtered_df)} companies"
)

st.dataframe(
    filtered_df[
        ["Symbol", "Security", "GICS Sector", "GICS Sub-Industry"]
    ],
    use_container_width=True,
    hide_index=True
)

st.download_button(
    "⬇️ Download Company List",
    data=filtered_df.to_csv(index=False),
    file_name="SP500_Companies.csv",
    mime="text/csv"
)


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown("""
<div style='text-align:center; padding:20px;'>
    <h3 style='color:#39FF88;'>TRADEX</h3>
    <p style='color:#83988A;'>
        S&P 500 MARKET ANALYTICS DASHBOARD
    </p>
    <p style='color:#596D60; font-size:12px;'>
        Powered by Streamlit, Python and Yahoo Finance
    </p>
</div>
""", unsafe_allow_html=True)
