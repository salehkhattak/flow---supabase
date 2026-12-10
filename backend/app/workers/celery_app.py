from celery import Celery
from celery.schedules import crontab
from app.config import settings

# Create Celery app with explicit Redis configuration
celery_app = Celery(
    "knowledge_platform",
    broker=f"redis://redis:6379/0",
    backend=f"redis://redis:6379/0",
)

# Celery configuration
celery_app.conf.update(
    broker_url=settings.REDIS_URL,
    result_backend=settings.REDIS_URL,
    broker_transport='redis',  # Explicitly set Redis transport
    broker_transport_options={
        'visibility_timeout': 3600,
        'ssl_cert_reqs': 'CERT_NONE',
        'ssl_check_hostname': False,
    },
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    imports=['app.workers.sync_tasks'],  # Add this line
)

# Periodic tasks (Celery Beat schedule)
celery_app.conf.beat_schedule = {
    "sync-all-brydges": {
        "task": "app.workers.sync_tasks.sync_all_brydges",
        "schedule": crontab(hour=f"*/{settings.SYNC_INTERVAL_HOURS}"),
    },
}