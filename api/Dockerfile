FROM python:3.14.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY api/requirements.txt .
RUN apt-get update \
    && apt-get install -y --no-install-recommends libexpat1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements.txt

COPY api/app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .
COPY data/cogs/ /data/cogs/
COPY data/phase2/ /data/phase2/
COPY data/chirps_climateserv_windows.csv /data/chirps_climateserv_windows.csv

RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
