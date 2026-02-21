import logging
from django.conf import settings
from django.http import StreamingHttpResponse, HttpResponse
from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Job, Document
from .serializers import JobSerializer, JobStatusSerializer, JobUploadSerializer
from apps.records.models import ExtractedRecord
from apps.records.serializers import ExtractedRecordSerializer
from apps.records.exports import export_csv, export_excel

logger = logging.getLogger(__name__)


class JobUploadView(APIView):
    """
    POST /api/jobs/upload/
    Accepts: file (PDF), batch_size (int or 'all', default=all)
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = JobUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uploaded_file = serializer.validated_data['file']
        batch_size_raw = request.data.get('batch_size', 'all')

        # Parse batch size
        batch_size = None  # None means process all
        if str(batch_size_raw).lower() not in ('all', '', '0'):
            try:
                batch_size = int(batch_size_raw)
                if batch_size <= 0:
                    batch_size = None
            except (ValueError, TypeError):
                batch_size = None

        # Create job
        job = Job.objects.create(
            created_by=request.user,
            batch_page_from=1,
            batch_page_to=batch_size,   # None = all pages
        )

        # Save document
        doc = Document.objects.create(
            job=job,
            original_filename=uploaded_file.name,
            file_size=uploaded_file.size,
            upload_ip=self._get_client_ip(request),
        )
        doc.file.save(uploaded_file.name, uploaded_file)

        # Enqueue Celery task
        from apps.processing.tasks import process_pdf_job
        task = process_pdf_job.delay(str(job.id))
        job.celery_task_id = task.id
        job.save(update_fields=['celery_task_id'])

        logger.info(f"Job {job.id} created, batch_size={batch_size}, task={task.id}")
        return Response(JobSerializer(job).data, status=status.HTTP_201_CREATED)

    @staticmethod
    def _get_client_ip(request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


class JobListView(generics.ListAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Job.objects.select_related('document', 'created_by')
        if not self.request.user.is_staff:
            qs = qs.filter(created_by=self.request.user)
        return qs.order_by('-created_at')


class JobStatusView(generics.RetrieveAPIView):
    serializer_class = JobStatusSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Job.objects.select_related('document')


class JobDetailView(generics.RetrieveAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Job.objects.select_related('document', 'created_by')


class JobRecordsView(generics.ListAPIView):
    serializer_class = ExtractedRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        job_id = self.kwargs['id']
        qs = ExtractedRecord.objects.filter(job_id=job_id)
        vs = self.request.query_params.get('validation_status')
        if vs:
            qs = qs.filter(validation_status=vs)
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(name_original__icontains=search) | qs.filter(voter_id__icontains=search)
        min_conf = self.request.query_params.get('min_confidence')
        if min_conf:
            try:
                qs = qs.filter(confidence__gte=float(min_conf))
            except ValueError:
                pass
        return qs.order_by('page_number', 'row_index', 'col_index')


class JobCancelView(APIView):
    """POST /api/jobs/{id}/cancel/ — signal the worker to stop."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id):
        try:
            job = Job.objects.get(id=id)
        except Job.DoesNotExist:
            return Response({'error': 'Not found'}, status=404)

        if job.status != Job.STATUS_PROCESSING:
            return Response({'error': f'Job is not processing (status: {job.status})'}, status=400)

        from apps.processing.tasks import cancel_job_task
        cancel_job_task.delay(str(id))
        return Response({'message': 'Stop signal sent.'})


class JobContinueView(APIView):
    """
    POST /api/jobs/{id}/continue/
    Body: { "batch_size": 100 }  or { "batch_size": "all" }
    Starts processing the next batch of pages from where this job left off.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id):
        try:
            job = Job.objects.select_related('document').get(id=id)
        except Job.DoesNotExist:
            return Response({'error': 'Not found'}, status=404)

        if job.status == Job.STATUS_PROCESSING:
            return Response({'error': 'Job is still processing'}, status=400)

        if not job.has_more_pages:
            return Response({'error': 'All pages have already been processed'}, status=400)

        next_from = job.next_page_from
        total = job.total_pages

        batch_size_raw = request.data.get('batch_size', 'all')
        batch_size = None
        if str(batch_size_raw).lower() not in ('all', '', '0'):
            try:
                batch_size = int(batch_size_raw)
            except (ValueError, TypeError):
                batch_size = None

        next_to = min(next_from + batch_size - 1, total) if batch_size else total

        # Update job for new batch
        job.status = Job.STATUS_PENDING
        job.batch_page_from = next_from
        job.batch_page_to = next_to
        job.finished_at = None
        job.save(update_fields=['status', 'batch_page_from', 'batch_page_to', 'finished_at'])

        from apps.processing.tasks import process_pdf_job
        task = process_pdf_job.delay(str(job.id), page_from=next_from, page_to=next_to)
        job.celery_task_id = task.id
        job.save(update_fields=['celery_task_id'])

        logger.info(f"Job {id} continued: pages {next_from}-{next_to}")
        return Response({
            'message': f'Processing pages {next_from}–{next_to} of {total}',
            'page_from': next_from,
            'page_to': next_to,
            'total_pages': total,
            'job': JobSerializer(job).data,
        })


class JobExportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, id):
        try:
            job = Job.objects.get(id=id)
        except Job.DoesNotExist:
            return Response({'error': 'Not found'}, status=404)

        fmt = request.query_params.get('format', 'csv').lower()
        records = ExtractedRecord.objects.filter(job=job).order_by('page_number', 'row_index', 'col_index')

        if fmt == 'excel':
            content, content_type, filename = export_excel(records, job)
            response = HttpResponse(content, content_type=content_type)
        else:
            content, content_type, filename = export_csv(records, job)
            response = HttpResponse(content, content_type=content_type)

        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
