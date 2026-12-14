from airflow.sdk import dag, task


@dag(schedule=None, catchup=False)
def healthcheck():
    @task
    def ping():
        return "ok"

    ping()


healthcheck()
