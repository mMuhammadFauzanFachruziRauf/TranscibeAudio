# 🚀 Panduan Deploy Auto Transcribe ke Google Cloud Run

Panduan langkah demi langkah untuk men-deploy aplikasi ini ke Google Cloud Run
menggunakan `gcloud` CLI.

---

## Prasyarat

Sebelum memulai, pastikan Anda sudah memiliki:

1. **Google Cloud CLI (`gcloud`)** — [Install di sini](https://cloud.google.com/sdk/docs/install)
2. **Akun Google Cloud** yang sudah login:
   ```bash
   gcloud auth login
   ```
3. **Project sudah diatur**:
   ```bash
   gcloud config set project auto-transcribe-ai
   ```
4. **API yang diperlukan sudah diaktifkan**:
   ```bash
   gcloud services enable run.googleapis.com \
                          cloudbuild.googleapis.com \
                          secretmanager.googleapis.com \
                          artifactregistry.googleapis.com
   ```

---

## Langkah 1: Simpan Secrets ke Secret Manager

Secret Manager menyimpan credentials secara terenkripsi. Cloud Run akan membaca
secret ini saat container berjalan — **tidak pernah di-hardcode di image**.

```bash
# Simpan Gemini API Key
echo -n "YOUR_GEMINI_API_KEY" | gcloud secrets create GEMINI_API_KEY --data-file=-

# Simpan PIN Admin untuk Guest/Admin Mode
echo -n "YOUR_ADMIN_PIN" | gcloud secrets create APP_PASSWORD --data-file=-
```

Verifikasi secrets sudah tersimpan:
```bash
gcloud secrets list
```

> **Catatan:** Jika secret sudah ada dan Anda ingin mengupdate nilainya:
> ```bash
> echo -n "NEW_VALUE" | gcloud secrets versions add GEMINI_API_KEY --data-file=-
> echo -n "NEW_PIN" | gcloud secrets versions add APP_PASSWORD --data-file=-
> ```

---

## Langkah 2: Berikan Izin Akses Secret ke Cloud Run

Cloud Run membutuhkan izin untuk membaca secret. Berikan role
**Secret Manager Secret Accessor** ke service account Cloud Run:

```bash
# Dapatkan nomor project
PROJECT_NUMBER=$(gcloud projects describe auto-transcribe-ai --format='value(projectNumber)')

# Berikan izin ke Compute Engine default service account
gcloud secrets add-iam-policy-binding GEMINI_API_KEY \
    --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding APP_PASSWORD \
    --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
```

---

## Langkah 3: Build Docker Image via Cloud Build

Cloud Build akan mem-build Docker image **di cloud** — Anda tidak perlu
menginstal Docker secara lokal.

```bash
# Jalankan dari root directory project (tempat Dockerfile berada)
gcloud builds submit --tag gcr.io/auto-transcribe-ai/auto-transcribe
```

Proses ini akan:
- Mengunggah source code ke Cloud Build
- Menjalankan `docker build` di cloud
- Menyimpan image di Container Registry

> **Estimasi waktu:** 3-5 menit (tergantung koneksi internet untuk upload).

---

## Langkah 4: Deploy ke Cloud Run

```bash
gcloud run deploy auto-transcribe \
    --image gcr.io/auto-transcribe-ai/auto-transcribe \
    --region asia-southeast1 \
    --platform managed \
    --allow-unauthenticated \
    --port 8080 \
    --memory 1Gi \
    --cpu 1 \
    --min-instances 0 \
    --max-instances 3 \
    --set-secrets=GEMINI_API_KEY=GEMINI_API_KEY:latest,APP_PASSWORD=APP_PASSWORD:latest \
    --session-affinity
```

### Penjelasan parameter:

| Parameter | Nilai | Penjelasan |
|---|---|---|
| `--image` | `gcr.io/auto-transcribe-ai/auto-transcribe` | Image Docker yang di-build di Langkah 3 |
| `--region` | `asia-southeast1` | Singapura (terdekat dari Indonesia) |
| `--allow-unauthenticated` | — | Akses publik tanpa login Google |
| `--port` | `8080` | Port yang digunakan Streamlit di container |
| `--memory` | `1Gi` | Alokasi RAM (cukup untuk audio processing) |
| `--cpu` | `1` | Jumlah vCPU |
| `--min-instances` | `0` | Scale to zero saat tidak ada traffic (hemat biaya) |
| `--max-instances` | `3` | Batas maksimum instance |
| `--set-secrets` | `GEMINI_API_KEY=...,APP_PASSWORD=...` | Inject secrets sebagai env var |
| `--session-affinity` | — | Menjaga koneksi WebSocket Streamlit tetap stabil |

Setelah berhasil, `gcloud` akan menampilkan URL seperti:
```
Service URL: https://auto-transcribe-xxxxx-as.a.run.app
```

---

## Langkah 5: Verifikasi

Buka URL yang diberikan di browser. Anda seharusnya melihat:
- Header "Auto Transcribe" dengan tema gelap
- Input URL dan tombol "Mulai Transkripsi"
- **BUKAN** pesan "API Key belum dikonfigurasi" (karena sudah diinjeksi via Secret Manager)

---

## Manajemen & Pemeliharaan

### Update API Key
```bash
# Tambah versi baru ke secret
echo -n "API_KEY_BARU" | gcloud secrets versions add GEMINI_API_KEY --data-file=-

# Deploy ulang agar container mengambil secret terbaru
gcloud run deploy auto-transcribe \
    --image gcr.io/auto-transcribe-ai/auto-transcribe \
    --region asia-southeast1 \
    --set-secrets=GEMINI_API_KEY=GEMINI_API_KEY:latest,APP_PASSWORD=APP_PASSWORD:latest
```

### Update Kode Aplikasi (Redeploy)
```bash
# Build ulang image
gcloud builds submit --tag gcr.io/auto-transcribe-ai/auto-transcribe

# Deploy ulang
gcloud run deploy auto-transcribe \
    --image gcr.io/auto-transcribe-ai/auto-transcribe \
    --region asia-southeast1
```

### Lihat Logs
```bash
gcloud run services logs read auto-transcribe --region asia-southeast1 --limit 50
```

### Hapus Service (jika tidak diperlukan lagi)
```bash
gcloud run services delete auto-transcribe --region asia-southeast1
```

---

## Estimasi Biaya

Cloud Run menggunakan model **pay-per-use**:
- **`--min-instances 0`** berarti Anda **tidak membayar** saat tidak ada traffic
- Free tier Cloud Run: **2 juta request/bulan** dan **360.000 vCPU-seconds/bulan**
- Untuk penggunaan personal, kemungkinan besar **gratis sepenuhnya**

Detail: https://cloud.google.com/run/pricing
