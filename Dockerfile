FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: load the data, then run the five SQL queries.
CMD ["sh", "-c", "python pipeline.py && python run_queries.py"]
