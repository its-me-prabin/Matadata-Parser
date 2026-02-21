import logging
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ExtractedRecord
from .serializers import ExtractedRecordSerializer, RecordUpdateSerializer

logger = logging.getLogger(__name__)


class RecordDetailView(generics.RetrieveUpdateAPIView):
    """
    GET  /api/records/{id}/    — fetch record details
    PATCH /api/records/{id}/   — edit extracted values (reviewer only)
    """
    queryset             = ExtractedRecord.objects.all()
    permission_classes   = [permissions.IsAuthenticated]
    lookup_field         = 'id'

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return RecordUpdateSerializer
        return ExtractedRecordSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx


class RecordApproveView(APIView):
    """POST /api/records/{id}/approve/"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id):
        try:
            record = ExtractedRecord.objects.get(id=id)
        except ExtractedRecord.DoesNotExist:
            return Response({'error': 'Record not found'}, status=404)

        record.validation_status = ExtractedRecord.VALIDATION_APPROVED
        record.reviewed_by = request.user
        record.reviewed_at = timezone.now()
        review_notes = request.data.get('review_notes', '')
        if review_notes:
            record.review_notes = review_notes
        record.save(update_fields=['validation_status', 'reviewed_by', 'reviewed_at', 'review_notes'])

        logger.info(f"Record {id} approved by {request.user.username}")
        return Response(ExtractedRecordSerializer(record, context={'request': request}).data)


class RecordRejectView(APIView):
    """POST /api/records/{id}/reject/"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id):
        try:
            record = ExtractedRecord.objects.get(id=id)
        except ExtractedRecord.DoesNotExist:
            return Response({'error': 'Record not found'}, status=404)

        record.validation_status = ExtractedRecord.VALIDATION_REJECTED
        record.reviewed_by = request.user
        record.reviewed_at = timezone.now()
        record.review_notes = request.data.get('review_notes', '')
        record.save(update_fields=['validation_status', 'reviewed_by', 'reviewed_at', 'review_notes'])

        logger.info(f"Record {id} rejected by {request.user.username}")
        return Response(ExtractedRecordSerializer(record, context={'request': request}).data)


class RecordReprocessView(APIView):
    """POST /api/records/{id}/reprocess/"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id):
        try:
            record = ExtractedRecord.objects.get(id=id)
        except ExtractedRecord.DoesNotExist:
            return Response({'error': 'Record not found'}, status=404)

        from apps.processing.tasks import reprocess_card
        task = reprocess_card.delay(str(record.id))

        logger.info(f"Record {id} requeued for reprocessing (task={task.id})")
        return Response({
            'message': 'Card queued for reprocessing',
            'task_id': task.id,
        })
