FROM python:3.13.7-slim AS base

WORKDIR /app

ENV PYTHONUNBUFFERED=1 PYTHONPATH=/

COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

HEALTHCHECK --start-period=20s --start-interval=2s --interval=60s --retries=5 --timeout=3s \
    CMD python -c "import socket; socket.create_connection(('localhost', 8000), timeout=2)" || exit 1



FROM base AS dev

CMD [ "uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000" ]



FROM base AS prod

ENV PRODUCTION=1

COPY ./app/ ./
CMD [ "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000" ]