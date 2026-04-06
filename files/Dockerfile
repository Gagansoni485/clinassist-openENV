FROM python:3.11-slim

WORKDIR /app

# Install Node.js for building React app
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Copy Python requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all source files
COPY environment.py .
COPY app.py .
COPY inference.py .
COPY openenv.yaml .
COPY patients.json .
COPY index.html .

# Copy React frontend
COPY clinassist/clinassist ./frontend

# Build React app
WORKDIR /app/frontend
RUN npm install && npm run build

# Move back to app directory
WORKDIR /app

# Copy built React files to static folder
RUN mkdir -p static && cp -r frontend/dist/* static/

# Create memory directory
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