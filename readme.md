# Nifty 50 Market Stress Monitor

An end-to-end **Medallion data engineering pipeline** that ingests daily NSE Nifty 50 and India VIX market data from the Upstox API, validates data quality, computes multi-factor market stress scores (0–100) and anomaly flags using **Python + DuckDB SQL**, syncs Bronze/Silver/Gold layers to **Azure Data Lake Storage Gen2**, orchestrates daily runs with **Apache Airflow**, and visualizes results in **Streamlit**.

## Problem Statement

Traders and risk analysts track dozens of separate volatility and volume indicators across 50 stocks. This pipeline consolidates five daily volatility, liquidity, and volume-spike signals into a single **0–100 Market Stress Score** per stock and for the Nifty 50 index—with zero look-ahead bias.

## Architecture

```mermaid
flowchart LR
    A[Upstox V3 API] --> B[Bronze Layer<br/>Raw JSON]
    B --> C[Quality Gate<br/>5 OHLCV Checks]
    C --> D[Silver Layer<br/>Clean Parquet]
    D --> E[Gold Layer<br/>Python + DuckDB SQL]
    E --> F[Azure Data Lake<br/>ADLS Gen2]
    E --> G[Streamlit Dashboard]
    H[Apache Airflow<br/>Mon-Fri 16:30 IST] --> A
```

## Getting Started

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure credentials

```bash
cp .env.example .env
```

Configure the following credentials in your `.env` file:

```env
UPSTOX_API_KEY=
UPSTOX_API_SECRET=
AZURE_STORAGE_CONNECTION_STRING=
```

### 3. Run unit tests and linting

These commands do not require API credentials.

```bash
uv run pytest -v
uv run ruff check .
```

### 4. Run the full Bronze → Silver → Gold pipeline

```bash
uv run python pipelines/run_all.py
```

### 5. Sync Medallion layers to Azure Data Lake Gen2

```bash
uv run python pipelines/run_upload_adls.py
```

### 6. Launch the Streamlit dashboard

```bash
uv run streamlit run app/dashboard.py
```
