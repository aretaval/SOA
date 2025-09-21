FROM python:3.9-slim

WORKDIR /app

# RUN apt-get update && apt-get install -y \
    # gcc \
    # && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# COPY proto/ ./
COPY src/ ./
COPY src/grpc_generated ./grpc_generated

EXPOSE 50051

ENTRYPOINT ["python", "post_service_grpc_server.py"]
