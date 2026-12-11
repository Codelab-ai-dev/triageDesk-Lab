FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

EXPOSE 8000

# Placeholder until TD-002 scaffolds Django: serves /app/public from the bind mount
# so the port, health check and hot reload can be verified.
CMD ["python", "-m", "http.server", "8000", "--bind", "0.0.0.0", "--directory", "/app/public"]
