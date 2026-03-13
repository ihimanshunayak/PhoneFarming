# PhoneFarming — Docker Deployment (T078)
#
# Multi-stage build: slim Python image + production deps
#
# Usage:
#   docker build -t phonefarming .
#   docker run -p 8000:8000 --name pf phonefarming

FROM python:3.11-slim AS base

# System deps for OpenCV / Tesseract
RUN apt-get update && apt-get install -y --no-install-recommends \
    android-tools-adb \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY . .

# Non-root user
RUN useradd -m pfuser
USER pfuser

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["python", "main.py", "--host", "0.0.0.0", "--port", "8000"]
