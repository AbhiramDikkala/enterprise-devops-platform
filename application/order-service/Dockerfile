
FROM python:3.12-slim

# Prevent Python from writing bytecode files
ENV PYTHONDONTWRITEBYTECODE=1

# Ensure Python logs are sent directly to the terminal
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install application dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir --upgrade pip setuptools && \
    python -m pip install --no-cache-dir -r requirements.txt


# Create a non-root application user
RUN useradd --create-home appuser

# Copy application source
COPY app/ ./app/

# Copy database migration configuration and scripts
COPY alembic.ini .
COPY alembic/ ./alembic/

# Application listens on port 8001
EXPOSE 8001

# Docker health check using the liveness endpoint
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health/live', timeout=3)" || exit 1

# Run application as non-root
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
