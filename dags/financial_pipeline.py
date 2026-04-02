"""
Financial Data Pipeline — Airflow DAG
Scheduled hourly on weekdays during market hours (9am-5pm UTC).

Pipeline:
  extract_bronze  -> Pull stock data from Yahoo Finance, upload raw JSON to S3
  transform_silver -> Clean Bronze JSON, write Parquet to S3 Silver
  load_postgres   -> Load Silver Parquet into PostgreSQL for dbt
  dbt_run         -> Build Gold analytical tables
  dbt_test        -> Run 20+ automated data quality tests
"""

import sys
import logging
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

sys.path.insert(0, "/opt/airflow")

log = logging.getLogger(__name__)

default_args = {
    "owner":             "data-engineer",
    "depends_on_past":   False,
    "email_on_failure":  False,
    "email_on_retry":    False,
    "retries":           2,
    "retry_delay":       timedelta(minutes=5),
    "execution_timeout": timedelta(minutes=30),
}

with DAG(
    dag_id="financial_data_pipeline",
    default_args=default_args,
    description="Hourly stock pipeline: Yahoo Finance -> S3 -> PostgreSQL -> dbt",
    schedule_interval="0 9-17 * * 1-5",
    start_date=days_ago(1),
    catchup=False,
    tags=["finance", "stocks", "medallion", "s3", "dbt"],
) as dag:

    def run_extract(**context):
        from ingestion.extract import run
        s3_key = run()
        context["ti"].xcom_push(key="bronze_key", value=s3_key)
        log.info(f"Bronze key pushed to XCom: {s3_key}")

    def run_transform(**context):
        from pipeline.bronze_to_silver import run
        s3_key = run()
        context["ti"].xcom_push(key="silver_key", value=s3_key)
        log.info(f"Silver key pushed to XCom: {s3_key}")

    def run_load(**context):
        from pipeline.silver_to_postgres import run
        run()

    t_extract = PythonOperator(
        task_id="extract_bronze",
        python_callable=run_extract,
        provide_context=True,
        doc_md="""
        ### Extract Bronze
        Fetches live OHLCV data for 15 S&P 500 stocks from Yahoo Finance.
        Uploads raw JSON to S3 Bronze, partitioned by date.
        Retries 2x on failure with 5-minute delay.
        """,
    )

    t_transform = PythonOperator(
        task_id="transform_silver",
        python_callable=run_transform,
        provide_context=True,
        doc_md="""
        ### Transform Silver
        Reads today's Bronze JSON files from S3.
        Cleans nulls, casts types, deduplicates by symbol.
        Adds derived columns: pct_change, price_range, price_change.
        Writes clean Parquet to S3 Silver layer.
        """,
    )

    t_load = PythonOperator(
        task_id="load_postgres",
        python_callable=run_load,
        provide_context=True,
        doc_md="""
        ### Load PostgreSQL
        Reads Silver Parquet from S3.
        Loads into silver.stocks table in PostgreSQL.
        Replaces data on every run (current snapshot).
        """,
    )

    t_dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            "pip install dbt-postgres --quiet && "
            "cd /opt/airflow/dbt_project && "
            "dbt run --profiles-dir . --target dev"
        ),
    )

    t_dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            "cd /opt/airflow/dbt_project && "
            "dbt test --profiles-dir . --target dev"
        ),
    )

    t_extract >> t_transform >> t_load >> t_dbt_run >> t_dbt_test