FROM python:3.12-slim

ARG VERSION=0.1.0
LABEL org.opencontainers.image.title="docker-scope" \
    org.opencontainers.image.version="${VERSION}" \
    org.opencontainers.image.authors="Philip Ridder <phil@dc1rp.de>" \
    org.opencontainers.image.licenses="MIT" \
    org.opencontainers.image.source="https://github.com/dc1rp/docker-scope"

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY VERSION app.py shared.py ./
COPY routers/ ./routers/
RUN mkdir -p /app/data

VOLUME ["/app/data"]

EXPOSE 80

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "80"]
