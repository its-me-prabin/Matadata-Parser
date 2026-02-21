from django.contrib import admin
from .models import Job, Document


class DocumentInline(admin.StackedInline):
    model = Document
    extra = 0
    readonly_fields = ['file_size', 'page_count', 'uploaded_at', 'upload_ip']


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['id', 'status', 'created_by', 'total_cards', 'processed_cards',
                    'failed_cards', 'progress_pct', 'created_at']
    list_filter  = ['status', 'created_at']
    search_fields = ['id', 'created_by__username']
    readonly_fields = ['id', 'created_at', 'celery_task_id', 'progress_pct', 'duration_seconds']
    inlines = [DocumentInline]
