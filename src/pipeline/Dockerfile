FROM apache/airflow:3.4.1-python3.12
ENV AIRFLOW__CORE__DAGS_FOLDER=/app/pipeline/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=false \
    PYTHONPATH=/app/pipeline
COPY pipeline/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /tmp/requirements.txt
COPY pipeline/ /app/pipeline/
COPY shared/ /app/shared/
USER root
RUN mkdir -m 775 /app/activity-log /app/error-log
USER airflow
