FROM python:3.11-slim

WORKDIR /app/backend

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl build-essential libpq-dev \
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

# Expose port
EXPOSE 8000

# Run migrations, seed data, and start with uvicorn (no reload in prod)
CMD ["bash", "-c", "alembic upgrade head && python -m scripts.seed_users && python -m scripts.seed_demo && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
