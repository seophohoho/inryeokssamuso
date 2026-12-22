from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

DEFAULT_ARGS = {"retries": 2, "retry_delay": timedelta(minutes=1)}


@dag(
    schedule="*/30 * * * *",
    start_date=pendulum.datetime(2026, 12, 22, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
)
def activity_log_load():
    @task
    def load():
        from collectors import activity_log, repository

        conn = repository.connect()
        try:
            return activity_log.load(conn)
        finally:
            conn.close()

    @task
    def purge():
        from collectors import activity_log, repository

        conn = repository.connect()
        try:
            return activity_log.purge(conn)
        finally:
            conn.close()

    load()
    purge()


activity_log_load()
