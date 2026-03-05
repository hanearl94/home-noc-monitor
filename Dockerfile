FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for network diagnostics
RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    dnsutils \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY collector/ ./collector/
COPY config/ ./config/

# Run the collector
CMD ["python", "-u", "collector/monitor.py"]
