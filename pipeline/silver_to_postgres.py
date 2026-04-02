"""
Gold Loader — S3 Silver Parquet -> PostgreSQL
Reads today's clean Parquet file from S3 Silver and loads it
into PostgreSQL so dbt Gold models can run on top of it.

Works both locally (127.0.0.1:5433) and inside Docker (data-postgres:5432).
"""

import os
import logging
import boto3
import pandas as pd
from datetime import datetime, timezone
from io import BytesIO
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

S3_BUCKET  = os.getenv("S3_BUCKET")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")


def get_s3_client():
    return boto3.client(
        "s3",
        region_name=AWS_REGION,
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    )


def get_engine():
    # Detect whether running inside Docker or locally on Windows
    in_docker = os.path.exists("/.dockerenv")
    host      = "data-postgres" if in_docker else os.getenv("POSTGRES_HOST", "127.0.0.1")
    port      = "5432"          if in_docker else os.getenv("POSTGRES_PORT", "5433")
    db        = os.getenv("POSTGRES_DB",       "financial_dw")
    user      = os.getenv("POSTGRES_USER",     "financeuser")
    password  = os.getenv("POSTGRES_PASSWORD", "financepass")
    log.info(f"  Connecting to PostgreSQL at {host}:{port}")
    return create_engine(f"postgresql://{user}:{password}@{host}:{port}/{db}")


def read_silver_parquet(s3_client):
    """Read today's Silver Parquet from S3."""
    date_str = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    key      = f"silver/stocks/{date_str}/stocks.parquet"

    try:
        body = s3_client.get_object(Bucket=S3_BUCKET, Key=key)["Body"].read()
    except Exception:
        raise FileNotFoundError(
            f"Silver file not found: s3://{S3_BUCKET}/{key}\n"
            f"Run pipeline/bronze_to_silver.py first."
        )

    df = pd.read_parquet(BytesIO(body))
    log.info(f"  Read {len(df)} rows from s3://{S3_BUCKET}/{key}")
    return df


def run():
    log.info("=== Silver -> PostgreSQL Load Started ===")

    s3     = get_s3_client()
    engine = get_engine()
    df     = read_silver_parquet(s3)

    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS silver"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS gold"))
        conn.execute(text("DROP TABLE IF EXISTS silver.stocks CASCADE"))
    log.info("  Schemas ready: silver, gold")

    df.to_sql("stocks", engine, schema="silver", if_exists="append", index=False)
    log.info(f"  Written {len(df)} rows -> silver.stocks")
    log.info("=== Load Complete — ready for dbt Gold models ===")


if __name__ == "__main__":
    run()