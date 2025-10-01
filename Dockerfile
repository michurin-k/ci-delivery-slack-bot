# TeamCity Slack Reporter

## Пример использования с Docker (опционально)

FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY config/ ./config/

ENV PYTHONUNBUFFERED=1

CMD ["python", "src/main.py"]
