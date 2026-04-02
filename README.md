# Real-Time Financial Data Platform

A production-grade, fully orchestrated data platform that ingests live stock market data from Yahoo Finance, processes it through a cloud-native Medallion Architecture pipeline, and serves analytical Gold tables — all running automatically on a schedule via Apache Airflow.

## Architecture

```
Yahoo Finance API (15 S&P 500 stocks)
        │
        ▼
┌─────────────────────────────────────────┐
│         Apache Airflow DAG              │
│   Scheduled hourly Mon-Fri 9am-5pm      │
│                                         │
│  extract_bronze → transform_silver      │
│      → load_postgres → dbt_run          │
│              → dbt_test                 │
└─────────────────────────────────────────┘
        │
        ▼
  AWS S3 Bronze          Raw JSON, partitioned by date
  AWS S3 Silver          Cleaned Parquet files
        │
        ▼
  PostgreSQL             silver.stocks (loaded each run)
        │
        ▼
  dbt Gold Models        daily_movers / sector_performance / price_analysis
```

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python | Extraction, transformation, orchestration |
| Yahoo Finance API (yfinance) | Live stock price data source |
| AWS S3 | Cloud data lake — Bronze and Silver layers |
| Apache Airflow | Pipeline orchestration, scheduling, monitoring |
| Docker | Containerised Airflow and PostgreSQL |
| Parquet + PyArrow | Columnar storage format for Silver layer |
| PostgreSQL | Analytical query engine for Gold layer |
| dbt | Gold layer modelling and data quality tests |

## Project Structure

```
financial-platform/
├── .env                              # AWS keys, DB credentials (not committed)
├── docker-compose.yml                # Airflow + PostgreSQL containers
├── requirements.txt                  # Python dependencies
├── dags/
│   └── financial_pipeline.py         # Airflow DAG — full pipeline definition
├── ingestion/
│   └── extract.py                    # Bronze: Yahoo Finance → S3 raw JSON
├── pipeline/
│   ├── bronze_to_silver.py           # Silver: clean JSON → S3 Parquet
│   └── silver_to_postgres.py         # Load Silver into PostgreSQL for dbt
└── dbt_project/
    ├── dbt_project.yml
    ├── profiles.yml
    └── models/
        ├── staging/
        │   └── stg_stocks.sql        # View over silver.stocks
        └── marts/
            ├── daily_movers.sql      # Stocks ranked by % change
            ├── sector_performance.sql # Aggregated by sector
            ├── price_analysis.sql    # Market cap + volume tiers
            └── schema.yml            # 12 automated data quality tests
```

## Medallion Architecture

### Bronze — Raw Landing Zone (AWS S3)
- Pulls OHLCV data + metadata for 15 S&P 500 stocks every hour
- Uploads raw JSON to S3 partitioned by `YYYY/MM/DD/HHMMSS.json`
- Zero transformation — exact API response preserved for reprocessability
- Falls back to previous close data when market is closed

### Silver — Cleaned Layer (AWS S3)
- Reads all Bronze JSON files for the current day
- Casts price columns to float, volume to int, coerces nulls
- Drops records with invalid or zero prices
- Adds derived columns: `price_change`, `pct_change`, `price_range`
- Deduplicates keeping the most recent snapshot per symbol
- Writes single clean Parquet file to S3 Silver layer

### Gold — Business Layer (dbt on PostgreSQL)
Three analytical tables built with dbt:

**daily_movers** — all stocks ranked by daily % change with movement category (strong gainer / gainer / flat / loser / strong loser)

**sector_performance** — aggregated metrics by sector including average % change, total market cap, average P/E ratio, and sentiment classification (bullish / bearish / neutral)

**price_analysis** — per-stock analysis with market cap tier (mega/large/mid/small cap) and volume category classifications

### Data Quality Tests (12 total)
- `not_null` on symbol, current_price, pct_change, sector
- `unique` on symbol across all three Gold tables
- `accepted_values` on all categorical classification columns
- All 12 tests run automatically as the final DAG task — pipeline fails if any test fails

## Airflow DAG

The `financial_data_pipeline` DAG runs on schedule `0 9-17 * * 1-5` (hourly, Monday-Friday, 9am-5pm UTC):

```
extract_bronze → transform_silver → load_postgres → dbt_run → dbt_test
```

Each task has:
- 2 automatic retries with 5-minute delay
- 30-minute execution timeout
- XCom to pass S3 keys between tasks
- Full task logs accessible in the Airflow UI

## Setup & Run

### Prerequisites
- Python 3.11+
- Docker Desktop
- AWS account with S3 bucket

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/financial-platform.git
cd financial-platform
pip install -r requirements.txt
```

### Configuration

Create a `.env` file:

```
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=us-east-1
S3_BUCKET=your-bucket-name

POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
POSTGRES_DB=financial_dw
POSTGRES_USER=financeuser
POSTGRES_PASSWORD=financepass

STOCK_SYMBOLS=AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA,JPM,V,UNH,JNJ,WMT,XOM,PG,MA
```

### Running Manually (testing)

```bash
# Bronze extraction
python ingestion/extract.py

# Silver transformation
python pipeline/bronze_to_silver.py

# Load to PostgreSQL
python pipeline/silver_to_postgres.py

# dbt Gold models
cd dbt_project
dbt run --profiles-dir .
dbt test --profiles-dir .
```

### Running via Airflow

```bash
# Start all containers
docker-compose run --rm airflow-init
docker-compose up -d

# Open Airflow UI
# http://localhost:8080  (admin / admin)
# Activate the financial_data_pipeline DAG
```

## Key Concepts Demonstrated

- **Apache Airflow** — DAG definition, PythonOperator, BashOperator, task dependencies, retries, XCom, scheduling
- **AWS S3** — cloud data lake, date-partitioned storage, Boto3, JSON and Parquet formats
- **Medallion Architecture** — Bronze/Silver/Gold separation on cloud infrastructure
- **Columnar storage** — Parquet format for efficient analytical queries
- **Docker orchestration** — multi-container setup with health checks and volume mounts
- **dbt** — staging views, mart tables, ref() lineage, automated quality tests
- **Production patterns** — retry logic, error handling, environment-aware connections, task monitoring