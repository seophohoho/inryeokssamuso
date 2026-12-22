from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

from alerts import jobs

DEFAULT_ARGS = {
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": jobs.record_error("DB 백업"),
}


@dag(
    schedule="0 */6 * * *",
    start_date=pendulum.datetime(2026, 12, 21, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    on_failure_callback=jobs.send_alert("DB 백업"),
    default_args=DEFAULT_ARGS,
)
def database_backup():
    @task
    def backup():
        from backups import database

        return database.run()

    backup()


database_backup()
