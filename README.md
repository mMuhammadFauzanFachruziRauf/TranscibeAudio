# Auto Transcribe AI 🎙️

A robust web application built with Python and Streamlit to automatically transcribe and proofread audio and video files. Powered by Groq's high-speed AI inference engine, this application provides fast, accurate speech-to-text conversion and automated grammar corrections.

## Features

- **URL Auto-Extraction** — Automatically downloads and extracts audio from public YouTube, TikTok, and X (Twitter) URLs using `yt-dlp`.
- **Direct File Upload** — Supports direct uploads for local audio and video files (MP3, WAV, M4A, MP4, MOV) up to 25 MB. This serves as an excellent fallback for platform restrictions like Instagram anti-bot shields.
- **High-Speed Transcription** — Utilizes Groq's `whisper-large-v3` model for rapid speech-to-text processing.
- **AI Proofreading** — Refines raw transcripts using Groq's latest `llama-3.3-70b-versatile` model to ensure proper punctuation, readability, and structured layout.
- **Smart State Management** — Automatically clears previous session data upon new submissions to prevent file collisions or stale data display.
- **Defensive Design** — Implements secure runtime environment cleanup to safely strip whitespaces or hidden characters from configuration tokens.

## Tech Stack

- **Frontend Framework:** Streamlit
- **AI Inference Provider:** Groq API (`whisper-large-v3` & `llama-3.3-70b-versatile`)
- **Media Handling:** `yt-dlp` & FFmpeg
- **Containerization:** Docker
- **Cloud Infrastructure:** Google Cloud Run & Google Secret Manager

## Local Setup & Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/mMuhammadFauzanFachruziRauf/TranscribeAudio.git
   cd TranscribeAudio
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   # On Windows PowerShell:
   .\venv\Scripts\activate
   ```

3. Install the required packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables. Create a `.env` file in the root directory:

   ```env
   GROQ_API_KEY=your_actual_groq_api_key_here
   APP_PASSWORD=your_desired_admin_password_here
   ```

   (Note: Ensure FFmpeg is installed on your local operating system and added to your system path.)

5. Launch the web application:

   ```bash
   streamlit run app.py
   ```

## Cloud Deployment

This application is fully containerized and optimized for Google Cloud Run.

To build the container image:

```bash
gcloud builds submit --tag gcr.io/your-project-id/auto-transcribe
```

To deploy the service, reference the step-by-step production parameters inside `deploy_instructions.md`.
