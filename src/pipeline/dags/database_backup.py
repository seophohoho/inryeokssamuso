from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

DEFAULT_ARGS = {"retries": 2, "retry_delay": timedelta(minutes=5)}


@dag(
    schedule="0 */6 * * *",
    start_date=pendulum.datetime(2026, 12, 21, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
)
def database_backup():
    @task
    def backup():
        from backups import database

        return database.run()

    backup()


database_backup()
