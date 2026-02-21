# Nepal Voter Registry PDF Extractor

A web application that extracts voter data from Nepal's official voter registry PDFs. Upload a PDF, and the system automatically reads each voter card and pulls out the name, gender, age, and voter ID — all in Nepali (Devanagari) — into a searchable table you can export to CSV or Excel.

It also reads the page header automatically to capture the district, ward number, municipality, and polling center for the whole file.

---

## How it works

```
┌─────────────┐     ┌──────────────┐     ┌────────────┐     ┌──────────┐
│  React UI   │────▶│  Nginx Proxy │────▶│   Django   │────▶│ Postgres │
│  (port 80)  │     │              │     │  REST API  │     │   DB     │
└─────────────┘     └──────────────┘     └─────┬──────┘     └──────────┘
                                               │
                                         ┌─────▼──────┐     ┌──────────┐
                                         │   Redis    │────▶│  Celery  │
                                         │  (broker)  │     │  Worker  │
                                         └────────────┘     └──────────┘
                                                                  │
                                                       Tesseract OCR (nep+eng)
                                                       OpenCV · pdf2image
```

Each page of the PDF is converted to an image, the card grid is detected, each card is cropped, the photo region is discarded, and Tesseract reads the remaining text. Results are saved in real time as cards are processed.

---

## Requirements

| Tool | Version | Download |
|------|---------|---------|
| Docker Desktop | ≥ 24 | https://docs.docker.com/get-docker/ |
| Docker Compose | ≥ 2.0 | Included with Docker Desktop |

That is all. Python, PostgreSQL, Redis, Tesseract, and OpenCV all run inside Docker — nothing else to install.

**Verify Docker is working:**
```bash
docker --version        # Docker version 24.x or higher
docker compose version  # Docker Compose version v2.x or higher
```

---

## Setup (first time)

### 1. Get the code

If you cloned from Git:
```bash
git clone <your-repo-url> pdf-extractor
cd pdf-extractor
```

If you downloaded a ZIP, extract it and open a terminal inside the `pdf-extractor/` folder.

---

### 2. Create your config file

```bash
cp .env.example .env
```

Open `.env` in any text editor and set a secret key. Generate one with:

```bash
# Mac / Linux
python3 -c "import secrets; print(secrets.token_urlsafe(50))"

# Windows PowerShell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Paste the output into `.env`:
```env
DJANGO_SECRET_KEY=paste-your-generated-key-here
```

For local use, all other defaults work fine. See the **Configuration** section below if your PDFs have a different layout.

---

### 3. Build Docker images

Downloads and builds everything. Takes 5–15 minutes on first run.

```bash
docker compose build
```

---

### 4. Start all services

```bash
docker compose up -d
```

This starts 6 containers: PostgreSQL, Redis, Django API, Celery worker, Flower monitor, and Nginx. Wait about 30 seconds, then check everything is running:

```bash
docker compose ps
```

All services should show `Up` or `healthy`.

---

### 5. Create your login account

```bash
docker compose exec backend python manage.py createsuperuser
```

Follow the prompts to set a username and password.

---

### 6. Open the app

| URL | What it is |
|-----|-----------|
| http://localhost | Main web app |
| http://localhost/api/ | REST API |
| http://localhost/api/admin/ | Django admin panel |
| http://localhost:5555 | Celery task monitor (admin / admin123) |

---

## Using the app

### Upload a PDF

1. Log in at http://localhost
2. Drag and drop your voter registry PDF onto the upload zone, or click to browse
3. A dialog appears — choose how many pages to process:
   - **First 100 pages** is a good default for large files
   - **All pages at once** is fine for smaller PDFs (under ~200 pages)
4. Click **Start Processing** — you are taken to the job page immediately
5. Cards appear in the table in real time as they are extracted

### Batch processing (large PDFs)

Large PDFs can be processed in chunks so you can start reviewing results immediately:

1. Upload and choose a batch size (e.g. 100 pages)
2. When that batch finishes, a **▶ Continue Next Batch** button appears
3. Click it, choose the next batch size, and processing resumes from where it left off
4. Repeat until all pages are done
5. Export at any point — the export always includes everything extracted so far

### Review records

- Filter by status: All / Valid / Flagged / Approved / Rejected
- Search by name or voter ID
- Click **Review** on any record to see the cropped card image and raw OCR text
- Edit any fields OCR got wrong, add notes, then Approve or Reject

### Export

Use the **⬇ CSV** or **⬇ Excel** buttons on the job page. Each export includes:
- Location metadata in the first rows (district, ward, municipality, polling center, province)
- One row per voter with: Page · Name · Gender · Age · Voter ID · Confidence · Status

Excel files are colour-coded by status and UTF-8 encoded for correct Nepali display.

---

## Configuration

All settings live in `.env`. Change any of these and restart to apply:

```bash
docker compose restart backend worker
```

| Variable | Default | Description |
|----------|---------|-------------|
| `GRID_COLS` | `4` | Number of card columns per page |
| `GRID_ROWS` | `10` | Number of card rows per page |
| `PAGE_TOP_SKIP` | `0.12` | Fraction of page height to skip (header) |
| `PAGE_BOTTOM_SKIP` | `0.05` | Fraction to skip at bottom (footer) |
| `PHOTO_WIDTH_RATIO` | `0.38` | Right-side fraction of each card that is the photo (discarded) |
| `CONFIDENCE_THRESHOLD` | `0.50` | Cards below this score are flagged for manual review |
| `MAX_UPLOAD_SIZE_MB` | `500` | Maximum PDF file size |

**Tuning tip:** If the grid is being detected incorrectly, generate an annotated page image to visualise the grid (see Troubleshooting below), then adjust `GRID_COLS`, `GRID_ROWS`, and the skip percentages to match your specific PDF format.

---

## API Reference

All endpoints require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login/` | Get JWT tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| GET | `/api/auth/me/` | Current user |
| GET | `/api/jobs/` | List all jobs |
| POST | `/api/jobs/upload/` | Upload PDF (`file` + optional `batch_size`) |
| GET | `/api/jobs/{id}/` | Job details + header info |
| GET | `/api/jobs/{id}/status/` | Lightweight status for polling |
| GET | `/api/jobs/{id}/records/` | Extracted records (filterable) |
| POST | `/api/jobs/{id}/cancel/` | Stop a running job |
| POST | `/api/jobs/{id}/continue/` | Start next batch (`batch_size` in body) |
| GET | `/api/jobs/{id}/export/?format=csv` | Export CSV |
| GET | `/api/jobs/{id}/export/?format=excel` | Export Excel |
| GET | `/api/records/{id}/` | Single record |
| PATCH | `/api/records/{id}/` | Edit record fields |
| POST | `/api/records/{id}/approve/` | Approve |
| POST | `/api/records/{id}/reject/` | Reject |
| POST | `/api/records/{id}/reprocess/` | Re-run OCR on this card |

---

## File structure

```
pdf-extractor/
├── .env.example               ← Copy to .env and configure
├── docker-compose.yml
├── Makefile                   ← Shortcut commands
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── config/
│   │   ├── settings/base.py   ← All Django settings
│   │   ├── settings/dev.py
│   │   ├── settings/prod.py
│   │   ├── celery.py
│   │   └── urls.py
│   └── apps/
│       ├── users/             ← Auth + JWT
│       ├── jobs/              ← Upload, job tracking, batch control
│       ├── records/           ← Extracted records + export
│       └── processing/
│           ├── grid.py        ← Card region detection (OpenCV)
│           ├── ocr.py         ← Tesseract wrapper
│           ├── extractor.py   ← OCR text → structured fields
│           ├── validators.py  ← Field validation
│           └── tasks.py       ← Celery pipeline (main logic)
│
├── frontend/
│   └── src/
│       ├── api/client.js
│       ├── pages/
│       │   ├── LoginPage.js
│       │   ├── DashboardPage.js      ← Upload + batch picker + job list
│       │   ├── JobDetailPage.js      ← Records table + continue batch
│       │   └── RecordReviewPage.js   ← Card image + approve/reject
│       └── App.js
│
└── nginx/
    └── nginx.conf
```

---

## Everyday commands

```bash
# Start the app
docker compose up -d

# Stop the app (data is preserved)
docker compose down

# See what's running
docker compose ps

# Watch worker logs (OCR progress)
docker compose logs -f worker

# Watch all logs
docker compose logs -f

# Apply database changes after an update
docker compose exec backend python manage.py migrate

# Full reset — DELETES ALL DATA
docker compose down -v && docker compose up -d
docker compose exec backend python manage.py createsuperuser
```

---

## Troubleshooting

**All records are flagged / nothing extracted**

Check that Tesseract has the Nepali language pack:
```bash
docker compose exec worker tesseract --list-langs
# Must include: nep
```
If `nep` is missing, rebuild the worker image:
```bash
docker compose build --no-cache worker
docker compose up -d worker
```

**Wrong number of cards per page**

Adjust `GRID_COLS` and `GRID_ROWS` in `.env` to match your PDF layout, then restart. To visualise the grid on a page, run:
```bash
docker compose exec worker python3 -c "
from pdf2image import convert_from_path
from PIL import ImageDraw
import glob
pdf = glob.glob('/app/media/uploads/**/*.pdf', recursive=True)[0]
page = convert_from_path(pdf, dpi=200, first_page=2, last_page=2)[0]
draw = ImageDraw.Draw(page)
h, w = page.size[1], page.size[0]
for pct in [0.08, 0.12, 0.15, 0.20]:
    draw.line([(0,int(h*pct)),(w,int(h*pct))], fill='red', width=8)
for col in range(1, 5):
    draw.line([(col*w//4,0),(col*w//4,h)], fill='blue', width=6)
page.save('/app/media/annotated.jpg')
print('Saved to http://localhost/media/annotated.jpg')
"
```

**Database connection errors**
```bash
docker compose restart db
sleep 15
docker compose restart backend worker
```

**Port 80 already in use**

Edit `docker-compose.yml`, change `"80:80"` to `"8080:80"`, then access the app at `http://localhost:8080`.

**Slow processing**

Each page takes 10–30 seconds depending on CPU. Scale up workers to process more pages in parallel:
```bash
docker compose up -d --scale worker=3
```
Monitor the task queue at http://localhost:5555.

---

## Production notes

For a public-facing deployment:

1. Set `DEBUG=False` and `ALLOWED_HOSTS=yourdomain.com` in `.env`
2. Use a strong randomly-generated `DJANGO_SECRET_KEY`
3. Put Nginx behind a reverse proxy with SSL (e.g. Caddy or Certbot)
4. Scale workers based on expected load: `--scale worker=4`
5. Consider S3 for PDF/image storage if disk space is a concern (see `.env.example` for S3 settings)