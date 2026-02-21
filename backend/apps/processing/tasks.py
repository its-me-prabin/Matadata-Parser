"""
Celery tasks — simplified 4-field extraction + header parsing.
"""
import io
import re
import time
import logging
import traceback

import numpy as np
from PIL import Image
from celery import shared_task
from django.conf import settings
from django.db import models as dj_models
from django.utils import timezone
from django.core.cache import cache

from apps.jobs.models import Job
from apps.records.models import ExtractedRecord
from .grid import detect_card_regions, crop_text_block, deskew
from .ocr import run_ocr
from .extractor import extract_fields, extract_header
from .validators import validate_record

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = getattr(settings, 'CONFIDENCE_THRESHOLD', 0.50)
GRID_COLS            = getattr(settings, 'GRID_COLS', 4)
CANCEL_KEY           = 'job_cancel_{}'

PAGE_TOP_SKIP  = getattr(settings, 'PAGE_TOP_SKIP', 0.12)
PAGE_BOT_SKIP  = getattr(settings, 'PAGE_BOTTOM_SKIP', 0.05)


def is_cancelled(job_id):
    return cache.get(CANCEL_KEY.format(job_id)) == 'cancel'


@shared_task(bind=True, max_retries=0, queue='default', name='processing.process_pdf_job')
def process_pdf_job(self, job_id, page_from=None, page_to=None):
    logger.info(f"[Job {job_id}] START pages={page_from}-{page_to}")
    try:
        job = Job.objects.select_related('document').get(id=job_id)
    except Job.DoesNotExist:
        logger.error(f"[Job {job_id}] Not found"); return

    job.status = Job.STATUS_PROCESSING
    job.started_at = timezone.now()
    job.save(update_fields=['status', 'started_at'])

    pdf_path = job.document.file.path
    try:
        from pdf2image import convert_from_path, pdfinfo_from_path

        info = pdfinfo_from_path(pdf_path)
        total_pages = info.get('Pages', 0)

        if job.total_pages == 0 or job.document.page_count == 0:
            job.document.page_count = total_pages
            job.total_pages = total_pages
            job.document.save(update_fields=['page_count'])
            job.save(update_fields=['total_pages'])

        p_from = page_from or job.batch_page_from or 1
        p_to   = min(page_to or job.batch_page_to or total_pages, total_pages)

        logger.info(f"[Job {job_id}] Pages {p_from}–{p_to} of {total_pages}")

        for page_num in range(p_from, p_to + 1):
            if is_cancelled(job_id):
                logger.info(f"[Job {job_id}] CANCELLED at page {page_num}")
                job = Job.objects.get(id=job_id)
                job.status = Job.STATUS_FAILED
                job.last_page_done = page_num - 1
                job.save(update_fields=['status', 'last_page_done'])
                cache.delete(CANCEL_KEY.format(job_id))
                return

            pages = None
            try:
                pages = convert_from_path(pdf_path, dpi=200,
                    first_page=page_num, last_page=page_num, fmt='jpeg', thread_count=1)
                if pages:
                    # Extract header from first page only
                    if page_num == p_from and not job.header_district:
                        _extract_and_save_header(job, pages[0])
                    _process_page(job, pages[0], page_num)
                Job.objects.filter(id=job_id).update(last_page_done=page_num)
            except Exception as e:
                logger.error(f"[Job {job_id}] Page {page_num} error: {e}")
            finally:
                if pages:
                    try: pages[0].close()
                    except: pass
                    del pages

        job = Job.objects.get(id=job_id)
        job.status = Job.STATUS_COMPLETED
        job.finished_at = timezone.now()
        job.last_page_done = p_to
        job.save(update_fields=['status', 'finished_at', 'last_page_done'])
        logger.info(f"[Job {job_id}] DONE processed={job.processed_cards} failed={job.failed_cards}")

    except Exception as exc:
        logger.error(f"[Job {job_id}] FATAL: {exc}\n{traceback.format_exc()}")
        job.status = Job.STATUS_FAILED
        job.save(update_fields=['status'])


def _extract_and_save_header(job, page_pil):
    """OCR the header strip and parse location info."""
    try:
        import pytesseract
        page_array = np.array(page_pil.convert('RGB'))
        h, w = page_array.shape[:2]

        # Header region: from top to PAGE_TOP_SKIP
        header_strip = page_array[0:int(h * PAGE_TOP_SKIP), :]
        text = pytesseract.image_to_string(
            Image.fromarray(header_strip),
            config='--psm 6 -l nep+eng'
        )
        logger.info(f"[Header OCR] {repr(text[:200])}")

        info = extract_header(text)
        update_fields = ['header_raw']
        job.header_raw = info.get('raw', '')

        if info.get('district'):
            job.header_district = info['district']; update_fields.append('header_district')
        if info.get('municipality'):
            job.header_municipality = info['municipality']; update_fields.append('header_municipality')
        if info.get('ward_no'):
            job.header_ward_no = info['ward_no']; update_fields.append('header_ward_no')
        if info.get('polling_center'):
            job.header_polling_center = info['polling_center']; update_fields.append('header_polling_center')
        if info.get('province'):
            job.header_province = info['province']; update_fields.append('header_province')
        if info.get('constituency'):
            job.header_constituency = info['constituency']; update_fields.append('header_constituency')

        job.save(update_fields=update_fields)
        logger.info(f"[Job {job.id}] Header saved: district={job.header_district} ward={job.header_ward_no}")
    except Exception as e:
        logger.error(f"Header extraction failed: {e}")


def _process_page(job, page_pil, page_num):
    try:
        page_array = np.array(page_pil.convert('RGB'))
        card_regions = detect_card_regions(page_array)
        logger.info(f"  Page {page_num}: {len(card_regions)} cards")
        Job.objects.filter(id=job.id).update(
            total_cards=dj_models.F('total_cards') + len(card_regions)
        )
        for idx, (x, y, w, h) in enumerate(card_regions):
            _process_card(job, page_array, x, y, w, h, page_num, idx // GRID_COLS, idx % GRID_COLS)
    except Exception as e:
        logger.error(f"  Page {page_num} error: {e}\n{traceback.format_exc()}")


def _process_card(job, page_array, x, y, w, h, page_num, row_idx, col_idx):
    t_start = time.time()
    label = f"p{page_num}r{row_idx}c{col_idx}"
    try:
        ph, pw = page_array.shape[:2]
        card_array = page_array[max(0,y):min(y+h,ph), max(0,x):min(x+w,pw)].astype(np.uint8)

        if card_array.shape[0] < 10 or card_array.shape[1] < 10:
            raise ValueError(f"Card too small: {card_array.shape}")

        try: card_array = deskew(card_array)
        except: pass

        text_block = crop_text_block(card_array)
        if text_block.shape[1] < 20:
            text_block = card_array

        raw_text, ocr_confidence = run_ocr(text_block)
        extracted = extract_fields(raw_text)
        extracted, errors, field_score = validate_record(extracted)
        confidence = ocr_confidence * 0.40 + field_score * 0.60
        v_status = ExtractedRecord.VALIDATION_VALID if confidence >= CONFIDENCE_THRESHOLD else ExtractedRecord.VALIDATION_FLAGGED

        img_io = None
        try:
            img_io = io.BytesIO()
            Image.fromarray(card_array).save(img_io, format='JPEG', quality=75)
            img_io.seek(0)
        except: img_io = None

        record = ExtractedRecord(
            job=job, page_number=page_num, row_index=row_idx, col_index=col_idx,
            name=extracted.get('name', ''),
            gender=extracted.get('gender', ''),
            age=extracted.get('age'),
            voter_id=extracted.get('voter_id', ''),
            raw_text=raw_text,
            ocr_confidence=round(ocr_confidence, 4),
            field_score=round(field_score, 4),
            confidence=round(confidence, 4),
            validation_errors=errors,
            validation_status=v_status,
            processing_time_ms=int((time.time()-t_start)*1000),
        )
        if img_io:
            record.card_image.save(f"{label}_{str(job.id)[:8]}.jpg", img_io, save=False)
        record.save()
        Job.objects.filter(id=job.id).update(processed_cards=dj_models.F('processed_cards') + 1)
        logger.debug(f"  [{label}] saved name={extracted.get('name','')} voter={extracted.get('voter_id','')} conf={confidence:.2f}")

    except Exception as e:
        logger.error(f"  [{label}] FAILED: {type(e).__name__}: {e}")
        Job.objects.filter(id=job.id).update(failed_cards=dj_models.F('failed_cards') + 1)


@shared_task(queue='default', name='processing.cancel_job_task')
def cancel_job_task(job_id):
    cache.set(CANCEL_KEY.format(job_id), 'cancel', timeout=3600)
    logger.info(f"[Job {job_id}] Cancel signal sent")


@shared_task(queue='default', name='processing.reprocess_card')
def reprocess_card(record_id):
    try:
        record = ExtractedRecord.objects.select_related('job__document').get(id=record_id)
    except ExtractedRecord.DoesNotExist:
        return

    from pdf2image import convert_from_path
    pdf_path = record.job.document.file.path
    try:
        pages = convert_from_path(pdf_path, dpi=200,
            first_page=record.page_number, last_page=record.page_number, fmt='jpeg', thread_count=1)
        if not pages: raise ValueError("No page")

        page_array = np.array(pages[0].convert('RGB'))
        pages[0].close(); del pages

        card_regions = detect_card_regions(page_array)
        target = record.row_index * GRID_COLS + record.col_index
        if target >= len(card_regions): raise ValueError(f"Index {target} OOB")

        x,y,w,h = card_regions[target]
        card_array = deskew(page_array[y:y+h, x:x+w])
        text_block = crop_text_block(card_array)
        raw_text, ocr_conf = run_ocr(text_block)
        extracted = extract_fields(raw_text)
        extracted, errors, field_score = validate_record(extracted)
        confidence = ocr_conf * 0.4 + field_score * 0.6

        record.name = extracted.get('name', '')
        record.gender = extracted.get('gender', '')
        record.age = extracted.get('age')
        record.voter_id = extracted.get('voter_id', '')
        record.raw_text = raw_text
        record.ocr_confidence = round(ocr_conf, 4)
        record.field_score = round(field_score, 4)
        record.confidence = round(confidence, 4)
        record.validation_errors = errors
        record.validation_status = (ExtractedRecord.VALIDATION_VALID
            if confidence >= CONFIDENCE_THRESHOLD else ExtractedRecord.VALIDATION_FLAGGED)
        record.save()
        logger.info(f"[Reprocess] Done {record_id} conf={confidence:.2f}")
    except Exception as e:
        logger.error(f"[Reprocess] Failed {record_id}: {e}")
        raise
