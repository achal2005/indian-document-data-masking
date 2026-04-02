# ══════════════════════════════════════════════════════════════
# Indian Document Data Masking Tool — Multi-Stage Dockerfile
# ══════════════════════════════════════════════════════════════
#
# This Dockerfile uses a multi-stage build to minimize the final
# image size:
#   Stage 1 (builder): Install all Python packages
#   Stage 2 (runtime): Copy only the installed packages + app code
#
# This reduces the final image from ~3GB to ~1.5GB by excluding
# build tools, compilers, and pip cache.
#
# Usage:
#   docker build -t data-masker .
#   docker run -p 8501:8501 data-masker
# ══════════════════════════════════════════════════════════════

# ── Stage 1: Builder ─────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build dependencies for packages that need compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Stage 2: Runtime ─────────────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL maintainer="Indian Document Data Masking Tool"
LABEL org.opencontainers.image.source="https://github.com/yourusername/indian-document-data-masking"
LABEL org.opencontainers.image.description="AI-powered sensitive data detection and masking for Indian documents"

WORKDIR /app

# Install runtime system dependencies
# - libgl1-mesa-glx: OpenCV display backend
# - libglib2.0-0: OpenCV dependency
# - poppler-utils: PDF rendering (fallback for pdf2image)
# - tesseract-ocr: Legacy OCR pipeline
# - tesseract-ocr-hin: Hindi language data
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libglib2.0-0 \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-hin \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder stage
COPY --from=builder /install /usr/local

# Copy application source code
COPY src/ ./src/
COPY README.md .
COPY .env.example .env

# ── Security Hardening ───────────────────────────────────────
# Create a non-root user (principle of least privilege)
# The app doesn't need root to serve Streamlit
RUN useradd -m -r -s /bin/false appuser \
    && chown -R appuser:appuser /app

USER appuser

# ── Expose & Healthcheck ─────────────────────────────────────
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

# ── Entry Point ──────────────────────────────────────────────
ENTRYPOINT ["streamlit", "run", "src/ui/app.py", \
    "--server.port=8501", \
    "--server.address=0.0.0.0", \
    "--server.headless=true", \
    "--browser.gatherUsageStats=false"]
