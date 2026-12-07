# """Streamlit dashboard for the Nifty 50 Market Stress Monitor."""

# import tempfile
# from pathlib import Path

# import matplotlib.pyplot as plt
# import pandas as pd
# import streamlit as st
# from azure.storage.blob import BlobServiceClient

# from stress.common import config
# from stress.transform.reports import get_daily_stress, get_recent_anomalies

# st.set_page_config(page_title="Nifty 50 Market Stress Monitor", layout="wide")
# st.title("Nifty 50 Market Stress Monitor")
# st.caption("Medallion Pipeline: Upstox API -> Bronze JSON -> Silver Parquet -> DuckDB SQL Gold")


# def _get_azure_settings() -> tuple[str, str]:
   
#     conn_str = config.AZURE_STORAGE_CONNECTION_STRING
#     container_name = config.AZURE_CONTAINER_NAME
#     if not conn_str:
#         try:
#             conn_str = st.secrets.get("AZURE_STORAGE_CONNECTION_STRING", "")
#             container_name = st.secrets.get("AZURE_CONTAINER_NAME", container_name)
#         except Exception:
#             pass
#     return conn_str, container_name


# @st.cache_data(ttl=3600)
# def ensure_gold_files_from_adls(gold_dir: Path) -> None:
#     """Download Gold Parquet files from Azure Data Lake if not present locally."""
#     files = ("nifty50_stress.parquet", "stock_stress.parquet")
#     if all((gold_dir / f).exists() for f in files):
#         return

#     conn_str, container_name = _get_azure_settings()
#     if not conn_str:
#         return

#     gold_dir.mkdir(parents=True, exist_ok=True)
#     client = BlobServiceClient.from_connection_string(conn_str)
#     container = client.get_container_client(container_name)
#     for fname in files:
#         blob = container.get_blob_client(f"gold/{fname}")
#         (gold_dir / fname).write_bytes(blob.download_blob().readall())


# local_gold = config.GOLD_DIR
# if (local_gold / "nifty50_stress.parquet").exists():
#     active_gold_dir = local_gold
# else:
#     active_gold_dir = Path(tempfile.gettempdir()) / "nifty_gold"
#     try:
#         ensure_gold_files_from_adls(active_gold_dir)
#     except Exception as exc:
#         st.error(f"Failed to download Gold Parquet from Azure Data Lake: {exc}")
#         st.stop()

# index_path = active_gold_dir / "nifty50_stress.parquet"
# stock_path = active_gold_dir / "stock_stress.parquet"

# if not index_path.exists() or not stock_path.exists():
#     st.error("Gold tables not found. Run `uv run python pipelines/run_all.py` or set Azure secrets.")
#     st.stop()

# index_df = pd.read_parquet(index_path).sort_values("trade_date")
# stock_df = pd.read_parquet(stock_path).sort_values(["symbol", "trade_date"])

# # --- Top KPI Row ---
# latest = index_df.iloc[-1]
# latest_date = pd.to_datetime(latest["trade_date"]).date()

# col1, col2, col3, col4 = st.columns(4)
# col1.metric("Latest Trading Date", str(latest_date))
# col2.metric("Nifty 50 Stress Score", f"{latest['index_stress_score']:.1f} / 100")
# vix_val = f"{latest['india_vix_close']:.2f}" if pd.notna(latest["india_vix_close"]) else "N/A"
# col3.metric("India VIX", vix_val)
# col4.metric("Stocks in Anomaly", f"{int(latest['stocks_in_anomaly'])} / {int(latest['stock_count'])}")

# # --- 1. Nifty 50 Index Stress Over Time ---
# st.subheader("Nifty 50 Index Stress Score Over Time")
# fig_idx, ax_idx = plt.subplots(figsize=(12, 3.8))
# ax_idx.plot(
#     index_df["trade_date"],
#     index_df["index_stress_score"],
#     color="#1f77b4",
#     linewidth=1.3,
#     label="Index Stress Score (0-100)",
# )
# ax_idx.axhline(75, color="red", linestyle="--", linewidth=0.9, label="High Stress (75)")
# ax_idx.set_ylabel("Stress Score")
# ax_idx.set_ylim(0, 105)
# ax_idx.grid(alpha=0.3)
# ax_idx.legend(loc="upper left")
# fig_idx.tight_layout()
# st.pyplot(fig_idx)

# # --- 2. Top-10 Most Stressed Stocks for Any Date ---
# st.subheader("Top 10 Most Stressed Nifty 50 Stocks")
# available_dates = sorted(stock_df["trade_date"].dt.date.unique(), reverse=True)
# selected_date = st.selectbox("Select trading date", options=available_dates, index=0)

# _, daily_df = get_daily_stress(target_date=str(selected_date), gold_path=stock_path)
# st.dataframe(daily_df.head(10), width='stretch', hide_index=True)

# # --- 3. Individual Stock Stress + Anomaly Markers ---
# st.subheader("Stock-Level Stress & Anomaly Markers")
# symbols = sorted(stock_df["symbol"].unique())
# default_idx = symbols.index("RELIANCE") if "RELIANCE" in symbols else 0
# selected_symbol = st.selectbox("Select stock", options=symbols, index=default_idx)

# sym_df = stock_df[stock_df["symbol"] == selected_symbol].dropna(subset=["stress_score"])
# fig_sym, ax_sym = plt.subplots(figsize=(12, 3.8))
# ax_sym.plot(sym_df["trade_date"], sym_df["stress_score"], linewidth=1.2, label=f"{selected_symbol} Stress")
# anoms = sym_df[sym_df["is_anomaly"]]
# ax_sym.scatter(
#     anoms["trade_date"],
#     anoms["stress_score"],
#     color="red",
#     s=20,
#     zorder=3,
#     label=f"Anomaly ({len(anoms)} days)",
# )
# ax_sym.set_ylabel("Stress Score")
# ax_sym.set_ylim(0, 105)
# ax_sym.grid(alpha=0.3)
# ax_sym.legend(loc="upper left")
# fig_sym.tight_layout()
# st.pyplot(fig_sym)

# # --- 4. Last 30 Days Sudden Changes (Date-wise) ---
# st.subheader("Sudden Changes (Anomalies) — Last 30 Days")
# recent_df = get_recent_anomalies(days=30, gold_path=stock_path)
# st.dataframe(recent_df, width='stretch', hide_index=True)

"""Streamlit dashboard for the Nifty 50 Market Stress Monitor."""

import tempfile
from contextlib import suppress
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from azure.core.exceptions import AzureError
from azure.storage.blob import BlobServiceClient

from stress.common import config
from stress.transform.reports import get_daily_stress, get_recent_anomalies

st.set_page_config(
    page_title="Nifty 50 Market Stress Monitor",
    page_icon="📈",
    layout="wide",
)

# Subtle styling for cleaner spacing and KPI cards
st.markdown(
    """
    <style>
    .intro-box {
        padding: 1rem 1.25rem;
        border-radius: 12px;
        border: 1px solid rgba(128, 128, 128, 0.25);
        background-color: rgba(49, 134, 255, 0.06);
        margin-bottom: 1rem;
    }
    .regime-pill {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _get_azure_settings() -> tuple[str, str]:
    """Read Azure credentials from .env locally or st.secrets on Streamlit Cloud."""
    conn_str = config.AZURE_STORAGE_CONNECTION_STRING
    container_name = config.AZURE_CONTAINER_NAME
    if not conn_str:
        with suppress(Exception):
            conn_str = st.secrets.get("AZURE_STORAGE_CONNECTION_STRING", "")
            container_name = st.secrets.get("AZURE_CONTAINER_NAME", container_name)
    return conn_str, container_name


@st.cache_data(ttl=3600)
def ensure_gold_files_from_adls(gold_dir: Path) -> None:
    """Download Gold Parquet files from Azure Data Lake if not present locally."""
    files = ("nifty50_stress.parquet", "stock_stress.parquet")
    if all((gold_dir / f).exists() for f in files):
        return

    conn_str, container_name = _get_azure_settings()
    if not conn_str:
        return

    gold_dir.mkdir(parents=True, exist_ok=True)
    client = BlobServiceClient.from_connection_string(conn_str)
    container = client.get_container_client(container_name)
    for fname in files:
        blob = container.get_blob_client(f"gold/{fname}")
        (gold_dir / fname).write_bytes(blob.download_blob().readall())


def _regime_badge(score: float) -> tuple[str, str, str]:
    """Return (label, background_color, text_color) for a 0-100 stress score."""
    if score >= 70:
        return "High Stress Regime", "rgba(220, 38, 38, 0.18)", "#ef4444"
    if score >= 40:
        return "Elevated Stress Regime", "rgba(245, 158, 11, 0.18)", "#f59e0b"
    return "Calm Market Regime", "rgba(22, 163, 74, 0.18)", "#22c55e"


def _style_axis(ax: plt.Axes, ylabel: str) -> None:
    """Apply clean, modern matplotlib styling to an axis."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.25, linestyle="--")


# --- Load Gold Data (Local or Azure Data Lake) ---
local_gold = config.GOLD_DIR
if (local_gold / "nifty50_stress.parquet").exists():
    active_gold_dir = local_gold
    data_source = "Local Gold Parquet"
else:
    active_gold_dir = Path(tempfile.gettempdir()) / "nifty_gold"
    data_source = "Azure Data Lake Gen2"
    try:
        ensure_gold_files_from_adls(active_gold_dir)
    except (AzureError, OSError, ValueError) as exc:
        st.error(f"Failed to download Gold Parquet from Azure Data Lake: {exc}")
        st.stop()

index_path = active_gold_dir / "nifty50_stress.parquet"
stock_path = active_gold_dir / "stock_stress.parquet"

if not index_path.exists() or not stock_path.exists():
    st.error(
        "Gold tables not found. Run `uv run python pipelines/run_all.py` "
        "locally or configure Azure secrets."
    )
    st.stop()

index_df = pd.read_parquet(index_path).sort_values("trade_date")
stock_df = pd.read_parquet(stock_path).sort_values(["symbol", "trade_date"])

latest = index_df.iloc[-1]
latest_date = pd.to_datetime(latest["trade_date"]).date()
latest_score = float(latest["index_stress_score"])
regime_label, regime_bg, regime_fg = _regime_badge(latest_score)

# --- Sidebar Overview ---
with st.sidebar:
    st.header("About This Pipeline")
    st.write(
        "Automated daily data engineering pipeline tracking volatility, "
        "volume spikes, and market stress across all **50 Nifty 50 stocks** "
        "and **India VIX**."
    )
    st.markdown(
        "**Architecture:**\n"
        "- Upstox V3 API (Ingestion)\n"
        "- Bronze Raw JSON -> 5 Quality Checks\n"
        "- Silver Parquet -> DuckDB SQL Gold\n"
        "- Azure Data Lake Gen2 + Daily Sync"
    )
    st.caption(f"Data source: {data_source}")
    st.caption(f"Latest trading date: {latest_date}")

# --- Header & Simple Introduction ---
st.title("Nifty 50 Market Stress Monitor")
st.markdown(
    f'<span class="regime-pill" style="background:{regime_bg}; color:{regime_fg};">'
    f"{regime_label}</span>",
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="intro-box">
        <b>What is this project?</b><br>
        Instead of checking dozens of separate charts, this monitor combines
        <b>five daily risk signals</b> (Realized, Parkinson, and Garman-Klass
        volatility, 1-day-shifted volume spikes, and intraday price range) into
        a single <b>0–100 Market Stress Score</b> for every Nifty 50 company.
        Scores above <b>70</b> signal high market turbulence, while red markers
        highlight sudden price or volume anomalies.
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Top KPI Strip ---
k1, k2, k3, k4 = st.columns(4)
k1.metric("Latest Trading Date", str(latest_date))
k2.metric("Nifty 50 Stress Score", f"{latest_score:.1f} / 100")
vix_val = (
    f"{latest['india_vix_close']:.2f}"
    if pd.notna(latest["india_vix_close"])
    else "N/A"
)
k3.metric("India VIX", vix_val)
k4.metric(
    "Stocks in Anomaly",
    f"{int(latest['stocks_in_anomaly'])} / {int(latest['stock_count'])}",
)

st.divider()

# --- Section 1: Today's Top 10 Most Stressed Stocks ---
st.header("1. Today's Top 10 Most Stressed Nifty 50 Stocks")
st.caption(
    "Pick any trading date to see which Nifty 50 companies experienced the "
    "highest market stress."
)

available_dates = sorted(stock_df["trade_date"].dt.date.unique(), reverse=True)
date_col, dl_col = st.columns([2, 1])
with date_col:
    selected_date = st.selectbox(
        "Select trading date",
        options=available_dates,
        index=0,
    )

_, daily_df = get_daily_stress(target_date=str(selected_date), gold_path=stock_path)
top10_df = daily_df.head(10)

with dl_col:
    st.write("")
    st.write("")
    st.download_button(
        label="Download full 50-stock CSV",
        data=daily_df.to_csv(index=False).encode("utf-8"),
        file_name=f"nifty50_stress_{selected_date}.csv",
        mime="text/csv",
    )

st.dataframe(
    top10_df,
    width="stretch",
    hide_index=True,
    column_config={
        "stress_score": st.column_config.ProgressColumn(
            "Stress Score (0-100)",
            min_value=0,
            max_value=100,
            format="%.1f",
        ),
        "return_pct": st.column_config.NumberColumn("Return (%)", format="%.2f%%"),
        "volume_spike": st.column_config.NumberColumn("Vol Spike", format="%.2fx"),
    },
)

st.divider()

# --- Section 2: Explore Any Nifty 50 Stock ---
st.header("2. Explore Any Nifty 50 Stock")
st.caption(
    "Select a company to inspect its historical stress score and sudden-move "
    "anomaly days."
)

symbols = sorted(stock_df["symbol"].unique())
default_idx = symbols.index("RELIANCE") if "RELIANCE" in symbols else 0
selected_symbol = st.selectbox("Choose a Nifty 50 stock", options=symbols, index=default_idx)

sym_df = stock_df[stock_df["symbol"] == selected_symbol].dropna(subset=["stress_score"])
sym_latest = sym_df.iloc[-1]
sym_anoms = sym_df[sym_df["is_anomaly"]]

s1, s2, s3 = st.columns(3)
s1.metric(f"{selected_symbol} Latest Close", f"INR {sym_latest['close']:,.2f}")
s2.metric("Latest Stress Score", f"{sym_latest['stress_score']:.1f} / 100")
s3.metric("Total Anomaly Days", str(len(sym_anoms)))

fig_sym, ax_sym = plt.subplots(figsize=(12, 3.8))
ax_sym.axhspan(70, 105, color="#ef4444", alpha=0.07, label="High Stress Zone (70+)")
ax_sym.plot(
    sym_df["trade_date"],
    sym_df["stress_score"],
    color="#2563eb",
    linewidth=1.3,
    label=f"{selected_symbol} Stress Score",
)
ax_sym.scatter(
    sym_anoms["trade_date"],
    sym_anoms["stress_score"],
    color="#dc2626",
    s=22,
    zorder=3,
    label=f"Anomaly ({len(sym_anoms)} days)",
)
_style_axis(ax_sym, "Stress Score (0-100)")
ax_sym.legend(loc="upper left", frameon=False)
fig_sym.tight_layout()
st.pyplot(fig_sym)
plt.close(fig_sym)

st.divider()

# --- Section 3: Nifty 50 Index Stress Over Time ---
st.header("3. Nifty 50 Index Stress Over Time")
st.caption(
    "Average daily stress across all 50 constituents—peaks highlight broad "
    "market shocks like March 2020 and June 2024."
)

fig_idx, ax_idx = plt.subplots(figsize=(12, 3.8))
ax_idx.axhspan(70, 105, color="#ef4444", alpha=0.07, label="High Stress Zone (70+)")
ax_idx.plot(
    index_df["trade_date"],
    index_df["index_stress_score"],
    color="#0ea5e9",
    linewidth=1.4,
    label="Nifty 50 Index Stress (0-100)",
)
ax_idx.fill_between(
    index_df["trade_date"],
    index_df["index_stress_score"],
    color="#0ea5e9",
    alpha=0.12,
)
ax_idx.axhline(70, color="#dc2626", linestyle="--", linewidth=0.9)
_style_axis(ax_idx, "Index Stress Score")
ax_idx.legend(loc="upper left", frameon=False)
fig_idx.tight_layout()
st.pyplot(fig_idx)
plt.close(fig_idx)

st.divider()

# --- Section 4: Last 30 Days Sudden Changes (Anomalies) ---
st.header("4. Sudden Changes (Anomalies) — Last 30 Days")
st.caption(
    "Stocks triggered by extreme returns (>3 sigma) or volume spikes (>2.5x "
    "trailing 20-day average), ordered date-wise."
)

recent_df = get_recent_anomalies(days=30, gold_path=stock_path)
if recent_df.empty:
    st.info("No sudden-change anomalies detected in the last 30 days.")
else:
    trigger_options = ["All", "Return + Volume", "Return Shock", "Volume Spike"]
    selected_trigger = st.segmented_control(
        "Filter by trigger reason",
        options=trigger_options,
        default="All",
    )
    filtered_df = (
        recent_df
        if not selected_trigger or selected_trigger == "All"
        else recent_df[recent_df["trigger_reason"] == selected_trigger]
    )
    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True,
        column_config={
            "stress_score": st.column_config.ProgressColumn(
                "Stress Score (0-100)",
                min_value=0,
                max_value=100,
                format="%.1f",
            ),
            "return_pct": st.column_config.NumberColumn("Return (%)", format="%.2f%%"),
            "volume_spike": st.column_config.NumberColumn("Vol Spike", format="%.2fx"),
        },
    )