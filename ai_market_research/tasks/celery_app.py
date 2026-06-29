from __future__ import annotations
import json, time
import redis as redis_lib
from celery import Celery
from loguru import logger
from config.settings import get_settings

cfg = get_settings()

celery_app = Celery(
    "market_research",
    broker=cfg.redis_url,
    backend=cfg.redis_url,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    result_expires=3600,
    task_track_started=True,
    worker_prefetch_multiplier=1,
)

_redis = redis_lib.from_url(cfg.redis_url, decode_responses=True)
_LOG_PREFIX = "mrlog:"
_LOG_TTL = 3600


def push_log(task_id: str, msg: str) -> None:
    _redis.rpush(f"{_LOG_PREFIX}{task_id}", json.dumps({"ts": time.time(), "msg": msg}))
    _redis.expire(f"{_LOG_PREFIX}{task_id}", _LOG_TTL)


def get_logs(task_id: str) -> list[dict]:
    raw = _redis.lrange(f"{_LOG_PREFIX}{task_id}", 0, -1)
    return [json.loads(r) for r in raw]


@celery_app.task(
    bind=True,
    name="tasks.research",
    max_retries=1,
    soft_time_limit=300,
    time_limit=360,
)
def run_research_task(self, topic: str, session_id: str, recipient_email: str) -> dict:
    task_id = self.request.id

    def log(msg: str) -> None:
        push_log(task_id, msg)
        self.update_state(state="PROGRESS", meta={"log": msg})

    try:
        from agents.crew import run_crew
        result = run_crew(topic=topic, session_id=session_id,
                          recipient_email=recipient_email, log_cb=log)

        if result.get("success") and recipient_email:
            log("📧 Sending email report…")
            try:
                from utils.email_sender import send_email
                send_email(recipient_email, topic, result["report_markdown"])
                log(f"✅ Report emailed to {recipient_email}")
            except Exception as e:
                log(f"⚠️ Email failed: {e}")

        return result
    except Exception as exc:
        log(f"💥 Task error: {exc}")
        raise self.retry(exc=exc)
