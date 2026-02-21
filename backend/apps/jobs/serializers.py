from rest_framework import serializers
from .models import Job, Document


class DocumentSerializer(serializers.ModelSerializer):
    file_size_mb = serializers.ReadOnlyField()

    class Meta:
        model  = Document
        fields = ['id', 'original_filename', 'file_size', 'file_size_mb',
                  'page_count', 'uploaded_at']


class JobSerializer(serializers.ModelSerializer):
    document     = DocumentSerializer(read_only=True)
    progress_pct = serializers.ReadOnlyField()
    duration_seconds = serializers.ReadOnlyField()
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    has_more_pages = serializers.ReadOnlyField()
    next_page_from = serializers.ReadOnlyField()

    class Meta:
        model  = Job
        fields = [
            'id', 'status', 'created_by_username',
            'created_at', 'started_at', 'finished_at',
            'total_pages', 'total_cards', 'processed_cards', 'failed_cards',
            'batch_page_from', 'batch_page_to', 'last_page_done',
            'has_more_pages', 'next_page_from',
            'header_district', 'header_municipality', 'header_ward_no',
            'header_polling_center', 'header_province', 'header_constituency',
            'progress_pct', 'duration_seconds', 'document',
        ]


class JobStatusSerializer(serializers.ModelSerializer):
    progress_pct = serializers.ReadOnlyField()
    has_more_pages = serializers.ReadOnlyField()
    next_page_from = serializers.ReadOnlyField()

    class Meta:
        model  = Job
        fields = [
            'id', 'status',
            'total_pages', 'total_cards', 'processed_cards', 'failed_cards',
            'batch_page_from', 'batch_page_to', 'last_page_done',
            'has_more_pages', 'next_page_from',
            'progress_pct', 'started_at', 'finished_at',
        ]
