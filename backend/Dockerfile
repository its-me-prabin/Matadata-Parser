FROM python:3.11-slim

# ── System dependencies ────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Tesseract OCR + language packs
    tesseract-ocr \
    tesseract-ocr-nep \
    tesseract-ocr-eng \
    # PDF rendering (poppler)
    poppler-utils \
    # OpenCV dependencies
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    # Pillow dependencies
    libjpeg-dev \
    libpng-dev \
    libtiff-dev \
    # General utils
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/*

# ── Python environment ─────────────────────────────────────────
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

# ── Entrypoint ────────────────────────────────────────────────
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create media directories
RUN mkdir -p /app/media/uploads /app/media/cards /app/media/static

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
