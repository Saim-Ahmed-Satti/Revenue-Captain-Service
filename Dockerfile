# Stage 1: Build virtualenv
FROM python:3.11-slim AS builder

WORKDIR /app

# Install system build dependencies if any are needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install virtualenv
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Final minimal runtime image
FROM python:3.11-slim AS runner

WORKDIR /app

# Create a non-privileged system user for runtime security
RUN groupadd -g 999 appuser && \
    useradd -r -u 999 -g appuser appuser

# Copy virtualenv from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY src/ /app/src/
COPY data/ /app/data/

# Ensure the app user has write permissions to /app (required for SQLite DB creation)
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Set standard Python environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Expose standard port
EXPOSE 8000

# Run FastAPI via uvicorn
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
