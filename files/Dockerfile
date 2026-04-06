FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all source files
COPY environment.py .
COPY app.py .
COPY inference.py .
COPY openenv.yaml .
COPY patients.json .
COPY index.html .

# Create memory directory — required for MemorySystem persistence
RUN mkdir -p memory

EXPOSE 7860
ENV PYTHONUNBUFFERED=1
ENV PORT=7860

# Environment variables (override at runtime or in HF Space secrets)
ENV API_BASE_URL=https://api.x.ai/v1
ENV MODEL_NAME=grok-beta
ENV HF_TOKEN=""
ENV OPENAI_API_KEY=""

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]