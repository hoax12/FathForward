FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS assets
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03 AS frontend
USER root
# The static proxy does not use the optional Nginx modules bundled upstream.
RUN apk del --no-cache nginx-module-geoip nginx-module-image-filter nginx-module-njs nginx-module-xslt \
    && apk add --no-cache 'nginx>=1.30.8-r1' \
    && apk upgrade --no-cache
USER 101
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=assets /build/dist/ /usr/share/nginx/html/

FROM python:3.12-alpine@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89 AS backend
RUN apk upgrade --no-cache
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATHFORWARD_PUBLIC_DEMO=1 PATHFORWARD_STATIC_DIR=/opt/ui
WORKDIR /opt/app
COPY backend/requirements.txt backend/requirements-runtime.txt backend/requirements-constraints.txt ./
RUN pip install --no-cache-dir --only-binary=:all: -r requirements-runtime.txt -c requirements-constraints.txt
COPY backend/ .
COPY --from=assets /build/dist/ /opt/ui/
USER 10001:10001
EXPOSE 8000
CMD ["sh", "serve.sh"]
