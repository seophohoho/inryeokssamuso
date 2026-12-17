from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

DEFAULT_ARGS = {"retries": 2, "retry_delay": timedelta(minutes=1)}


@dag(
    schedule="* * * * *",
    start_date=pendulum.datetime(2026, 12, 15, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
)
def recruitment_post_index_sync():
    @task
    def sync():
        from collectors import repository
        from indexers import recruitment_posts

        conn = repository.connect()
        try:
            return recruitment_posts.sync(conn)
        finally:
            conn.close()

    sync()


recruitment_post_index_sync()
