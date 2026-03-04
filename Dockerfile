FROM python:3.11-slim

WORKDIR /app

# Copy project files
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY src/ src/

# Default: run with 2 days lookback
ENV DAYS=2
ENV LANG_TARGET=zh-CN

CMD python3 main.py --days $DAYS --lang $LANG_TARGET
