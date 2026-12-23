FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 DJANGO_DEBUG=0 FRONTEND_DIST=/app/dist
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist ./dist
# The app runs without root privileges, and can only write its database.
RUN useradd --system app && mkdir data && chown app data
ENV SQLITE_PATH=/app/data/db.sqlite3
USER app
# One process, so that every request shares the in-memory cache.
CMD ["sh", "-c", "python manage.py migrate && exec gunicorn config.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 8 --timeout 120"]
