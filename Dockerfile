FROM docker.io/library/python:3.13-slim
WORKDIR /app
COPY app.py .
RUN useradd --uid 10001 --create-home smoke && mkdir -p /data && chown smoke /data
USER 10001
CMD ["python", "/app/app.py"]
