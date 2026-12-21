FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////data/horimetro.db

WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock

RUN useradd --system --uid 10001 --no-create-home app && mkdir /data && chown app /data
COPY app ./app
USER app

VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
