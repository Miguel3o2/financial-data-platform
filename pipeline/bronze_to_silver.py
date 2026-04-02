"""
Silver Layer — S3 Bronze JSON -> S3 Silver Parquet
Reads all raw JSON files from today's Bronze partition,
cleans and types the data, writes a single Parquet file to Silver.

S3 path: silver/stocks/YYYY/MM/DD/stocks.parquet
"""

import os
import json
import logging
import boto3
import pandas as pd
from datetime import datetime, timezone
from io import BytesIO
from dotenv import load_dotenv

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


def read_bronze_files(s3_client):
    """List and read all JSON files from today's Bronze partition."""
    date_str = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    prefix   = f"bronze/stocks/{date_str}/"

    response = s3_client.list_objects_v2(Bucket=S3_BUCKET, Prefix=prefix)
    if "Contents" not in response:
        raise FileNotFoundError(
            f"No Bronze files found at s3://{S3_BUCKET}/{prefix}\n"
            f"Run ingestion/extract.py first."
        )

    all_records = []
    for obj in response["Contents"]:
        body    = s3_client.get_object(Bucket=S3_BUCKET, Key=obj["Key"])["Body"].read()
        records = json.loads(body)
        all_records.extend(records)
        log.info(f"  Read {len(records)} records from {obj['Key']}")

    log.info(f"  Total raw records: {len(all_records)}")
    return all_records


def clean(df):
    """Clean, type-cast, and enrich the raw records."""

    # Strip whitespace from strings
    for col in ["symbol", "company_name", "sector", "industry"]:
        df[col] = df[col].astype(str).str.strip()

    # Coerce price columns — bad values become NaN
    for col in ["current_price", "open_price", "high_price", "low_price"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["volume"]     = pd.to_numeric(df["volume"],     errors="coerce").fillna(0).astype(int)
    df["market_cap"] = pd.to_numeric(df["market_cap"], errors="coerce").fillna(0).astype(int)
    df["pe_ratio"]   = pd.to_numeric(df["pe_ratio"],   errors="coerce")

    # Drop rows with no valid price
    before = len(df)
    df = df.dropna(subset=["current_price"])
    df = df[df["current_price"] > 0]
    if len(df) < before:
        log.warning(f"  Dropped {before - len(df)} rows with invalid prices")

    # Derived columns
    df["price_change"] = (df["current_price"] - df["open_price"]).round(4)
    df["pct_change"]   = ((df["price_change"] / df["open_price"]) * 100).round(4)
    df["price_range"]  = (df["high_price"] - df["low_price"]).round(4)

    # Deduplicate — keep most recent snapshot per symbol
    df = df.sort_values("extracted_at", ascending=False)
    df = df.drop_duplicates(subset=["symbol"], keep="first")

    df["processed_at"] = datetime.now(timezone.utc).isoformat()

    return df.reset_index(drop=True)


def write_to_s3_silver(df, s3_client):
    """Write cleaned Parquet file to S3 Silver layer."""
    date_str = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    key      = f"silver/stocks/{date_str}/stocks.parquet"

    buffer = BytesIO()
    df.to_parquet(buffer, index=False, engine="pyarrow")
    buffer.seek(0)

    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=buffer.getvalue(),
        ContentType="application/octet-stream",
    )
    log.info(f"  Written {len(df)} rows -> s3://{S3_BUCKET}/{key}")
    return key


def run():
    log.info("=== Silver Transformation Started ===")
    s3       = get_s3_client()
    records  = read_bronze_files(s3)
    df_raw   = pd.DataFrame(records)
    df_clean = clean(df_raw)
    s3_key   = write_to_s3_silver(df_clean, s3)
    log.info(f"=== Silver Transformation Complete — {len(df_clean)} stocks ===")

    print("\n── Silver Summary ──────────────────────────────")
    print(df_clean[["symbol", "company_name", "sector", "current_price", "pct_change"]].to_string(index=False))
    return s3_key


if __name__ == "__main__":
    run()