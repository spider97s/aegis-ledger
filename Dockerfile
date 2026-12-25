FROM python:3.14-slim-bookworm

LABEL org.opencontainers.image.title="Aegis Ledger" \
      org.opencontainers.image.licenses="Apache-2.0"

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV PATH="/root/.local/bin:$PATH"

WORKDIR /app

COPY poetry.lock pyproject.toml LICENSE NOTICE THIRD_PARTY_NOTICES.md ./

RUN apt-get update && apt-get install -y curl \
    && curl -sSL https://install.python-poetry.org | python3 - \
    && poetry config virtualenvs.create false \
    && poetry install --no-root \
    && apt-get purge -y curl \
    && apt-get autoremove -y \
    && apt-get clean

COPY . .

CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]