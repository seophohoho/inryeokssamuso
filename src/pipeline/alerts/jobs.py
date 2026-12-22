from datetime import datetime
from zoneinfo import ZoneInfo

from alerts import error_log, telegram

SEOUL = ZoneInfo("Asia/Seoul")


def failure_message(name, dag_id, task_id, now):
    return "\n".join(
        [
            f"🔴 예약 작업 실패: {name}",
            f"작업 {dag_id}.{task_id}" if task_id else f"작업 {dag_id}",
            f"시각 {now.astimezone(SEOUL):%m/%d %H:%M}",
            "원인은 모니터링 화면의 오류 기록에서 확인하세요.",
            "기록이 없으면 메모리 부족 등으로 작업이 강제 종료된 것입니다.",
        ]
    )


def record_error(name):
    def record(context):
        ti = context["ti"]
        error_log.write(f"예약 작업 실패: {name} ({ti.dag_id}.{ti.task_id})", context.get("exception"))

    return record


def send_alert(name):
    def send(context):
        ti = context.get("ti")
        telegram.send(failure_message(name, context["dag"].dag_id, ti.task_id if ti else None, datetime.now(SEOUL)))

    return send
