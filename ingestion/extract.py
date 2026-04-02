"""
Bronze Layer — Stock Data Extraction
Pulls live stock prices from Yahoo Finance API.
Uploads raw JSON to S3 Bronze layer, partitioned by date/time.

S3 path: bronze/stocks/YYYY/MM/DD/HHMMSS.json
"""

import os
import json
import logging
import boto3
import yfinance as yf
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

SYMBOLS    = os.getenv("STOCK_SYMBOLS", "AAPL,MSFT,GOOGL").split(",")
S3_BUCKET  = os.getenv("S3_BUCKET")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")


def get_s3_client():
    return boto3.client(
        "s3",
        region_name=AWS_REGION,
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    )


def extract_stock(symbol):
    """Pull latest OHLCV + metadata for a single stock ticker."""
    try:
        ticker = yf.Ticker(symbol)
        info   = ticker.info
        hist   = ticker.history(period="1d", interval="1m")

        if hist.empty:
            log.warning(f"  No intraday data for {symbol} — market may be closed")
            # Fall back to previous close from info
            return {
                "symbol":        symbol,
                "company_name":  info.get("longName", ""),
                "sector":        info.get("sector", ""),
                "industry":      info.get("industry", ""),
                "current_price": info.get("regularMarketPrice") or info.get("previousClose", 0),
                "open_price":    info.get("regularMarketOpen") or info.get("open", 0),
                "high_price":    info.get("dayHigh") or info.get("regularMarketDayHigh", 0),
                "low_price":     info.get("dayLow") or info.get("regularMarketDayLow", 0),
                "volume":        info.get("regularMarketVolume") or info.get("volume", 0),
                "market_cap":    info.get("marketCap", 0),
                "pe_ratio":      info.get("trailingPE", None),
                "52w_high":      info.get("fiftyTwoWeekHigh", None),
                "52w_low":       info.get("fiftyTwoWeekLow", None),
                "extracted_at":  datetime.now(timezone.utc).isoformat(),
            }

        latest = hist.iloc[-1]
        return {
            "symbol":        symbol,
            "company_name":  info.get("longName", ""),
            "sector":        info.get("sector", ""),
            "industry":      info.get("industry", ""),
            "current_price": round(float(latest["Close"]), 4),
            "open_price":    round(float(latest["Open"]), 4),
            "high_price":    round(float(latest["High"]), 4),
            "low_price":     round(float(latest["Low"]), 4),
            "volume":        int(latest["Volume"]),
            "market_cap":    info.get("marketCap", 0),
            "pe_ratio":      info.get("trailingPE", None),
            "52w_high":      info.get("fiftyTwoWeekHigh", None),
            "52w_low":       info.get("fiftyTwoWeekLow", None),
            "extracted_at":  datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        log.error(f"  Failed to extract {symbol}: {e}")
        return None


def upload_to_s3_bronze(records, s3_client):
    """Upload raw JSON to S3 Bronze, partitioned by date."""
    now          = datetime.now(timezone.utc)
    date_str     = now.strftime("%Y/%m/%d")
    time_str     = now.strftime("%H%M%S")
    key          = f"bronze/stocks/{date_str}/{time_str}.json"

    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=json.dumps(records, indent=2),
        ContentType="application/json",
    )
    log.info(f"  Uploaded {len(records)} records -> s3://{S3_BUCKET}/{key}")
    return key


def run():
    log.info("=== Bronze Extraction Started ===")
    s3      = get_s3_client()
    records = []

    for symbol in SYMBOLS:
        log.info(f"  Fetching {symbol}...")
        record = extract_stock(symbol)
        if record:
            records.append(record)

    if not records:
        raise ValueError("No data extracted — check API or symbols")

    s3_key = upload_to_s3_bronze(records, s3)
    log.info(f"=== Bronze Extraction Complete — {len(records)}/{len(SYMBOLS)} stocks ===")
    return s3_key


if __name__ == "__main__":
    run()