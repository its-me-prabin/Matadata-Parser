from rest_framework import serializers
from .models import ExtractedRecord


class ExtractedRecordSerializer(serializers.ModelSerializer):
    card_image_url = serializers.SerializerMethodField()

    class Meta:
        model = ExtractedRecord
        fields = [
            'id', 'job', 'page_number', 'row_index', 'col_index',
            'name', 'gender', 'age', 'voter_id',
            'card_image_url', 'raw_text',
            'ocr_confidence', 'field_score', 'confidence',
            'validation_errors', 'validation_status',
            'review_notes', 'reviewed_at',
            'processing_time_ms', 'created_at',
        ]
        read_only_fields = ['id', 'job', 'created_at', 'card_image_url']

    def get_card_image_url(self, obj):
        if obj.card_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.card_image.url)
            return obj.card_image.url
        return None
