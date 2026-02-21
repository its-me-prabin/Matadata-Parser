import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Job(models.Model):
    STATUS_PENDING    = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED  = 'completed'
    STATUS_FAILED     = 'failed'

    STATUS_CHOICES = [
        (STATUS_PENDING,    'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_COMPLETED,  'Completed'),
        (STATUS_FAILED,     'Failed'),
    ]

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status       = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    created_by   = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='jobs')
    created_at   = models.DateTimeField(auto_now_add=True, db_index=True)
    started_at   = models.DateTimeField(null=True, blank=True)
    finished_at  = models.DateTimeField(null=True, blank=True)

    # Progress counters
    total_pages     = models.IntegerField(default=0)
    total_cards     = models.IntegerField(default=0)
    processed_cards = models.IntegerField(default=0)
    failed_cards    = models.IntegerField(default=0)

    # Batch processing
    batch_page_from = models.IntegerField(default=1)
    batch_page_to   = models.IntegerField(null=True, blank=True)
    last_page_done  = models.IntegerField(default=0)

    # Header info extracted from PDF (same for all pages in the file)
    header_district       = models.CharField(max_length=200, blank=True)
    header_municipality   = models.CharField(max_length=200, blank=True)
    header_ward_no        = models.CharField(max_length=50, blank=True)
    header_polling_center = models.CharField(max_length=300, blank=True)
    header_province       = models.CharField(max_length=200, blank=True)
    header_constituency   = models.CharField(max_length=200, blank=True)
    header_raw            = models.TextField(blank=True)

    celery_task_id = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'jobs'
        ordering = ['-created_at']

    def __str__(self):
        return f"Job {self.id} [{self.status}]"

    @property
    def progress_pct(self):
        if self.total_cards == 0:
            return 0
        return round((self.processed_cards + self.failed_cards) / self.total_cards * 100, 1)

    @property
    def duration_seconds(self):
        if self.started_at and self.finished_at:
            return (self.finished_at - self.started_at).total_seconds()
        return None

    @property
    def has_more_pages(self):
        if self.total_pages == 0:
            return False
        effective_to = self.batch_page_to or self.total_pages
        return effective_to < self.total_pages

    @property
    def next_page_from(self):
        effective_to = self.batch_page_to or self.total_pages
        return effective_to + 1


def upload_to(instance, filename):
    return f"uploads/{instance.job.id}/{filename}"


class Document(models.Model):
    job               = models.OneToOneField(Job, on_delete=models.CASCADE, related_name='document')
    file              = models.FileField(upload_to=upload_to)
    original_filename = models.CharField(max_length=500)
    file_size         = models.BigIntegerField(help_text='Bytes')
    page_count        = models.IntegerField(default=0)
    uploaded_at       = models.DateTimeField(auto_now_add=True)
    upload_ip         = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = 'documents'

    def __str__(self):
        return f"{self.original_filename} ({self.file_size} bytes)"

    @property
    def file_size_mb(self):
        return round(self.file_size / (1024 * 1024), 2)
