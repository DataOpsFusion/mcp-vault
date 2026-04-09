FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /home/devops/mcp/vault

COPY requirements.txt ./
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8893 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /home/devops/mcp/vault

COPY --from=builder /opt/venv /opt/venv
COPY *.py ./
COPY services ./services

EXPOSE 8893

CMD ["python", "server.py"]
