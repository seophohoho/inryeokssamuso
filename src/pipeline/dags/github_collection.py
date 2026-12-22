from datetime import timedelta

import pendulum
from airflow.sdk import dag, get_current_context, task

from alerts import jobs

DEFAULT_ARGS = {
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": jobs.record_error("GitHub 정보 수집"),
}


@dag(
    schedule="0 3 * * *",
    start_date=pendulum.datetime(2026, 12, 15, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    on_failure_callback=jobs.send_alert("GitHub 정보 수집"),
    default_args=DEFAULT_ARGS,
)
def github_collection():
    @task
    def collect():
        from airflow.sdk.exceptions import AirflowFailException

        from collectors import github_collection as collection
        from collectors import repository

        dag_run = get_current_context()["dag_run"]
        account_id = (dag_run.conf or {}).get("github_account_id")
        conn = repository.connect()
        try:
            return collection.collect(conn, account_id=account_id, since=dag_run.start_date)
        except collection.CollectionStopped as error:
            raise AirflowFailException(str(error)) from error
        finally:
            conn.close()

    collect()


github_collection()
