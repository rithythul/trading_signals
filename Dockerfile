FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY trading_signals/ ./trading_signals/
COPY config/ ./config/
COPY scripts/ ./scripts/

# Create data and logs directories
RUN mkdir -p /app/data /app/data/logs

# Set environment variables
ENV PYTHONPATH=/app
ENV DATA_PATH=/app/data

# Make directories writable for any user
RUN chmod -R 777 /app/data

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -m trading_signals --config-test || exit 1

# Default command
CMD ["python", "-m", "trading_signals"]