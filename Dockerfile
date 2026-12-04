FROM node:22.18.0-bookworm-slim@sha256:752ea8a2f758c34002a0461bd9f1cee4f9a3c36d48494586f60ffce1fc708e0e AS assets
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03 AS frontend
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=assets /build/dist/ /usr/share/nginx/html/

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS backend
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATHFORWARD_PUBLIC_DEMO=1 PATHFORWARD_STATIC_DIR=/opt/ui
WORKDIR /opt/app
COPY backend/requirements.txt backend/requirements-runtime.txt backend/requirements-constraints.txt ./
RUN pip install --no-cache-dir -r requirements-runtime.txt -c requirements-constraints.txt
COPY backend/ .
COPY --from=assets /build/dist/ /opt/ui/
USER 10001:10001
EXPOSE 8000
CMD ["sh", "serve.sh"]
