# =============================================================================
# Dockerfile — Auto Transcribe Web App
# Base: Python 3.13 slim + ffmpeg (untuk yt-dlp)
# Target: Google Cloud Run (port 8080)
# =============================================================================

FROM python:3.13-slim

# Install ffmpeg di level OS — KRUSIAL untuk yt-dlp
# yt-dlp membutuhkan ffmpeg untuk mengekstrak dan mengkonversi audio
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install Python dependencies terlebih dahulu (memanfaatkan Docker layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy seluruh kode aplikasi
COPY . .

# Cloud Run mengharapkan container listen di port 8080
EXPOSE 8080

# Jalankan Streamlit pada port 8080 dan address 0.0.0.0
CMD ["streamlit", "run", "app.py", \
     "--server.port=8080", \
     "--server.address=0.0.0.0"]
