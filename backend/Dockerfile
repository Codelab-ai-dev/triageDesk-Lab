FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /app

# Hash-pinned dependencies: pip refuses any package that doesn't match.
COPY requirements.txt requirements-dev.txt ./
RUN pip install --require-hashes -r requirements.txt -r requirements-dev.txt

RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
