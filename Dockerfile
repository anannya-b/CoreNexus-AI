# Corenexus AI — Multi-stage Docker Build
# Builds both backend and frontend in a single container for easy deployment

# ── Stage 1: Frontend Build ───────────────────────────────────────
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --production=false
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Final Image ──────────────────────────────────────────
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend
COPY backend/ ./backend/
COPY data/ ./data/ 2>/dev/null || true

# Copy built frontend
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Create data directory
RUN mkdir -p data

# Expose port
EXPOSE 8000

# Environment
ENV APP_ENV=production
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Run with uvicorn serving both API and static frontend
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
