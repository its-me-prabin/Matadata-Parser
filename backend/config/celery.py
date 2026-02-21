import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')

app = Celery('pdfextract')

# Load config from Django settings, namespace CELERY_
app.config_from_object('django.conf:settings', namespace='CELERY')

# Autodiscover tasks in all INSTALLED_APPS
app.autodiscover_tasks()

# ── Worker behaviour ──────────────────────────────────────────
# One worker processes one job at a time — prevents memory spikes
app.conf.update(
    worker_concurrency=1,
    task_acks_late=True,               # ack only after task completes
    task_reject_on_worker_lost=True,   # requeue if worker crashes mid-task
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    timezone='Asia/Kathmandu',
    enable_utc=True,
    # Retry policy for transient failures
    task_max_retries=3,
    task_default_retry_delay=60,
)


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
