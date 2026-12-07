# Nifty 50 Market Stress Monitor

An end-to-end **Medallion data engineering pipeline** that ingests daily NSE Nifty 50 and India VIX market data from the Upstox API, validates data quality, computes multi-factor market stress scores (0–100) and anomaly flags using **Python + DuckDB SQL**, syncs Bronze/Silver/Gold layers to **Azure Data Lake Storage Gen2**, orchestrates daily runs with **Apache Airflow**, and visualizes results in **Streamlit**.

## Problem Statement
Traders and risk analysts track dozens of separate volatility and volume indicators across 50 stocks. This pipeline consolidates five daily volatility, liquidity, and volume-spike signals into a single **0–100 Market Stress Score** per stock and for the Nifty 50 index—with zero look-ahead bias.

## Architecture

```mermaid
flowchart LR
    A[Upstox V3 API] --> B[Bronze Layer\nRaw JSON]
    B --> C[Quality Gate\n5 OHLCV Checks]
    C --> D[Silver Layer\nClean Parquet]
    D --> E[Gold Layer\nPython + DuckDB SQL]
    E --> F[Azure Data Lake\nADLS Gen2]
    E --> G[Streamlit Dashboard]
    H[Apache Airflow\nMon-Fri 16:30 IST] --> A







# 1. Install dependencies and package
uv sync

# 2. Configure credentials
cp .env.example .env
# Fill in UPSTOX_API_KEY, UPSTOX_API_SECRET, AZURE_STORAGE_CONNECTION_STRING

# 3. Run unit tests and linter (offline, no credentials needed)
uv run pytest -v
uv run ruff check .

# 4. Run full Bronze -> Silver -> Gold pipeline (50 stocks + India VIX)
uv run python pipelines/run_all.py

# 5. Sync Medallion layers to Azure Data Lake Gen2
uv run python pipelines/run_upload_adls.py

# 6. Launch the Streamlit dashboard
uv run streamlit run app/dashboard.py