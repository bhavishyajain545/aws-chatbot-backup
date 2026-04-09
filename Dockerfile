# Multi-stage build for optimized image
FROM python:3.11-slim as builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final stage
FROM python:3.11-slim

# Add non-root user for security
RUN groupadd -r chatbot && useradd -r -g chatbot chatbot

WORKDIR /app

# Copy Python dependencies from builder
COPY --from=builder /root/.local /home/chatbot/.local

# Copy application code
COPY --chown=chatbot:chatbot app/ ./app/
COPY --chown=chatbot:chatbot scripts/ ./scripts/
COPY --chown=chatbot:chatbot config/ ./config/

# Create database directory
RUN mkdir -p /app/data && chown chatbot:chatbot /app/data

# Install system dependencies for AWS CLI (optional)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    netcat-traditional \
    && rm -rf /var/lib/apt/lists/*

# Health check script
COPY --chown=chatbot:chatbot scripts/healthcheck.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/healthcheck.sh

USER chatbot

# Update PATH
ENV PATH=/home/chatbot/.local/bin:$PATH

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD /usr/local/bin/healthcheck.sh

# Start application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]