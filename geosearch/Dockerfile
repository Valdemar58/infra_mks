FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir osmium==4.3.1
WORKDIR /app
COPY index.py server.py ./
CMD ["python", "server.py"]
