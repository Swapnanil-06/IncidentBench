FROM python:3.12-slim
WORKDIR /app
COPY incidentbench /app/incidentbench
ENV PYTHONUNBUFFERED=1
