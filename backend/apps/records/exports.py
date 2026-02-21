"""
Export extracted records to CSV or Excel.
Simplified: name, gender, age, voter_id + header info from job.
"""
import csv
import io
from django.utils import timezone


def export_csv(records, job):
    output = io.StringIO()
    output.write('\ufeff')  # UTF-8 BOM for Excel

    writer = csv.writer(output)

    # Header info row
    writer.writerow(['# District', 'Municipality', 'Ward No', 'Polling Center', 'Province'])
    writer.writerow([
        job.header_district or '',
        job.header_municipality or '',
        job.header_ward_no or '',
        job.header_polling_center or '',
        job.header_province or '',
    ])
    writer.writerow([])  # blank separator

    # Column headers
    writer.writerow(['Page', 'Name', 'Gender', 'Age', 'Voter ID', 'Confidence', 'Status'])

    for r in records:
        writer.writerow([
            r.page_number,
            r.name,
            r.gender,
            r.age or '',
            r.voter_id,
            f"{r.confidence:.2f}",
            r.validation_status,
        ])

    filename = f"voters_{job.header_district or 'export'}_{job.header_ward_no or ''}.csv"
    return output.getvalue().encode('utf-8'), 'text/csv; charset=utf-8', filename


def export_excel(records, job):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        return export_csv(records, job)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Voter Data'

    # ── Header info block ──
    ws.append(['District:', job.header_district or ''])
    ws.append(['Municipality:', job.header_municipality or ''])
    ws.append(['Ward No:', job.header_ward_no or ''])
    ws.append(['Polling Center:', job.header_polling_center or ''])
    ws.append(['Province:', job.header_province or ''])
    ws.append([])

    # ── Column headers ──
    col_headers = ['Page', 'Name (नाम)', 'Gender (लिङ्ग)', 'Age (उमेर)', 'Voter ID (मतदाता नं)', 'Confidence', 'Status']
    ws.append(col_headers)
    header_row = ws.max_row
    for cell in ws[header_row]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='1E3A5F')
        cell.alignment = Alignment(horizontal='center')

    ws.freeze_panes = f'A{header_row + 1}'

    # Status colors
    COLOR_MAP = {
        'valid':    'D1FAE5',
        'approved': 'A7F3D0',
        'flagged':  'FEF3C7',
        'rejected': 'FEE2E2',
    }

    for r in records:
        ws.append([
            r.page_number,
            r.name,
            r.gender,
            r.age or '',
            r.voter_id,
            round(r.confidence, 2),
            r.validation_status,
        ])
        color = COLOR_MAP.get(r.validation_status, 'FFFFFF')
        fill = PatternFill('solid', fgColor=color)
        for cell in ws[ws.max_row]:
            cell.fill = fill

    # Auto column width
    for col in ws.columns:
        max_len = max((len(str(cell.value or '')) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    dist = job.header_district or 'export'
    ward = job.header_ward_no or ''
    filename = f"voters_{dist}_{ward}.xlsx"
    return output.getvalue(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', filename
