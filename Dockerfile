FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Jakarta

WORKDIR /app

RUN groupadd --gid 10001 maritimeiq \
    && useradd --uid 10001 --gid 10001 \
       --create-home maritimeiq

COPY requirements-lock.txt .

RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements-lock.txt

COPY --chown=10001:10001 app/ /app/app/
COPY --chown=10001:10001 dashboard/ /app/dashboard/
COPY --chown=10001:10001 contracts/ /app/contracts/
COPY --chown=10001:10001 dbt/ /app/dbt/
COPY --chown=10001:10001 scripts/ /app/scripts/

RUN mkdir -p /app/data/source /app/data/runtime \
    /app/dbt/logs \
    && chown -R 10001:10001 /app

USER 10001:10001

EXPOSE 8001 8002 8502

CMD ["python", "-m", "uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8002"]
