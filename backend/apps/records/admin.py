from django.contrib import admin
from .models import ExtractedRecord


@admin.register(ExtractedRecord)
class ExtractedRecordAdmin(admin.ModelAdmin):
    list_display = [
        'card_serial_no', 'name_original', 'age', 'voter_id',
        'confidence', 'validation_status', 'page_number', 'job'
    ]
    list_filter  = ['validation_status', 'gender', 'created_at']
    search_fields = ['name_original', 'voter_id', 'card_serial_no']
    readonly_fields = [
        'id', 'job', 'page_number', 'row_index', 'col_index',
        'raw_text', 'ocr_confidence', 'field_score', 'confidence',
        'validation_errors', 'processing_time_ms', 'created_at', 'updated_at',
    ]
    list_per_page = 100

    fieldsets = (
        ('Position', {
            'fields': ('job', 'page_number', 'row_index', 'col_index', 'card_serial_no')
        }),
        ('Extracted Data', {
            'fields': ('name_original', 'father_name_original', 'husband_name_original',
                       'gender', 'age', 'voter_id', 'ward_no', 'house_no')
        }),
        ('Quality', {
            'fields': ('ocr_confidence', 'field_score', 'confidence',
                       'validation_errors', 'validation_status')
        }),
        ('Review', {
            'fields': ('review_notes', 'reviewed_by', 'reviewed_at')
        }),
        ('Raw Data', {
            'classes': ('collapse',),
            'fields': ('raw_text', 'card_image', 'processing_time_ms')
        }),
    )
