from celery import Celery
from src.config import settings

celery_app = Celery(
    "rental_bot",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["src.tasks.notifications", "src.tasks.broadcasts", "src.tasks.backups"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Tashkent",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_max_tasks_per_child=200,
    worker_prefetch_multiplier=1,
)
