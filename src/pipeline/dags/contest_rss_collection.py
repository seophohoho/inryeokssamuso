from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

from alerts import jobs

DEFAULT_ARGS = {
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": jobs.record_error("공모전 수집"),
}


@dag(
    schedule="0 */6 * * *",
    start_date=pendulum.datetime(2026, 12, 15, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    on_failure_callback=jobs.send_alert("공모전 수집"),
    default_args=DEFAULT_ARGS,
)
def contest_rss_collection():
    @task
    def collect():
        from collectors import contest_rss, repository

        conn = repository.connect()
        try:
            return contest_rss.collect(conn)
        finally:
            conn.close()

    @task
    def process():
        from collectors import repository
        from processors import contests

        conn = repository.connect()
        try:
            return contests.process(conn)
        finally:
            conn.close()

    @task
    def classify():
        from collectors import repository
        from processors import classification

        conn = repository.connect()
        try:
            return classification.classify(conn)
        finally:
            conn.close()

    @task
    def enrich():
        from collectors import repository
        from processors import enrichment

        conn = repository.connect()
        try:
            return enrichment.enrich(conn)
        finally:
            conn.close()

    collect() >> process() >> classify() >> enrich()


contest_rss_collection()
