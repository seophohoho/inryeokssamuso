from datetime import datetime
from zoneinfo import ZoneInfo

from alerts import telegram

SEOUL = ZoneInfo("Asia/Seoul")


def failure_message(name, dag_id, task_id, now):
    return "\n".join(
        [
            f"🔴 예약 작업 실패: {name}",
            f"작업 {dag_id}.{task_id}",
            f"시각 {now.astimezone(SEOUL):%m/%d %H:%M}",
            "원인은 Airflow 화면에서 확인하세요.",
        ]
    )


def on_failure(name):
    def notify(context):
        ti = context["ti"]
        telegram.send(failure_message(name, ti.dag_id, ti.task_id, datetime.now(SEOUL)))

    return notify
