import uuid
from django.db import models
from apps.jobs.models import Job


class ExtractedRecord(models.Model):
    VALIDATION_VALID   = 'valid'
    VALIDATION_FLAGGED = 'flagged'
    VALIDATION_APPROVED = 'approved'
    VALIDATION_REJECTED = 'rejected'

    VALIDATION_CHOICES = [
        (VALIDATION_VALID,    'Valid'),
        (VALIDATION_FLAGGED,  'Flagged'),
        (VALIDATION_APPROVED, 'Approved'),
        (VALIDATION_REJECTED, 'Rejected'),
    ]

    GENDER_CHOICES = [
        ('male',   'Male'),
        ('female', 'Female'),
        ('other',  'Other'),
        ('',       'Unknown'),
    ]

    id  = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='records', db_index=True)

    # Position on page
    page_number = models.IntegerField(db_index=True)
    row_index   = models.IntegerField()
    col_index   = models.IntegerField()

    # ── Core extracted fields (simplified) ───────────────────
    name      = models.CharField(max_length=300, blank=True)
    gender    = models.CharField(max_length=20, blank=True)
    age       = models.IntegerField(null=True, blank=True)
    voter_id  = models.CharField(max_length=50, blank=True, db_index=True)

    # ── Card image ───────────────────────────────────────────
    card_image = models.ImageField(upload_to='card_images/', null=True, blank=True)

    # ── OCR quality ──────────────────────────────────────────
    raw_text        = models.TextField(blank=True)
    ocr_confidence  = models.FloatField(default=0.0)
    field_score     = models.FloatField(default=0.0)
    confidence      = models.FloatField(default=0.0, db_index=True)
    validation_errors = models.JSONField(default=list)

    # ── Review ───────────────────────────────────────────────
    validation_status = models.CharField(max_length=20, choices=VALIDATION_CHOICES,
                                         default=VALIDATION_FLAGGED, db_index=True)
    review_notes  = models.TextField(blank=True)
    reviewed_by   = models.ForeignKey('users.User', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='reviewed_records')
    reviewed_at   = models.DateTimeField(null=True, blank=True)

    # ── Meta ─────────────────────────────────────────────────
    processing_time_ms = models.IntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'extracted_records'
        ordering = ['page_number', 'row_index', 'col_index']
        indexes = [
            models.Index(fields=['job', 'page_number']),
            models.Index(fields=['job', 'validation_status']),
        ]

    def __str__(self):
        return f"{self.name or 'Unknown'} | {self.voter_id} | p{self.page_number}"
