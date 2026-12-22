from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

from alerts import jobs

DEFAULT_ARGS = {
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
    "on_failure_callback": jobs.record_error("교육생 검색 색인"),
}


@dag(
    schedule="* * * * *",
    start_date=pendulum.datetime(2026, 12, 15, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    on_failure_callback=jobs.send_alert("교육생 검색 색인"),
    default_args=DEFAULT_ARGS,
)
def student_index_sync():
    @task
    def sync():
        from collectors import repository
        from indexers import students

        conn = repository.connect()
        try:
            return students.sync(conn)
        finally:
            conn.close()

    sync()


student_index_sync()
