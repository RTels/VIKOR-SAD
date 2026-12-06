# Imagem única: compila o site (React) e serve site + API (FastAPI) na mesma porta.
FROM node:22-slim AS site
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=site /web/dist frontend/dist
ENV PYTHONPATH=/srv/backend/src:/srv/backend \
    VIKOR_FRONTEND_DIST=/srv/frontend/dist \
    PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
