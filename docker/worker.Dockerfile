FROM python:3.11-slim

WORKDIR /app/backend

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY backend/pyproject.toml ./
RUN pip install --no-cache-dir -e .

# Create non-root user
RUN groupadd -r vantar && useradd -r -g vantar vantar

# Copy application code
COPY backend/ ./
RUN chown -R vantar:vantar /app

# Switch to non-root user
USER vantar

# Run the consumer
CMD ["python", "-m", "app.workers.event_consumer"]
