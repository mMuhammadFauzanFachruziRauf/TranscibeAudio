# -*- coding: utf-8 -*-
"""
transcriber.py - Modul Pipeline ETL untuk Auto Transcribe Web App

Berisi 3 fungsi utama:
  1. download_audio()    - Extract: Mengunduh audio dari URL sosmed
  2. transcribe_audio()  - Transform 1: Transkripsi audio via Gemini API
  3. proofread_text()    - Transform 2: Proofreading teks via Gemini API
"""

import os
from dotenv import load_dotenv

# Load environment variables before initializing any clients
load_dotenv()

import tempfile
import uuid
import yt_dlp
import groq
import traceback

PLATFORM_ACCESS_DENIED_MSG = (
    "⚠️ Akses Ditolak oleh Platform. Instagram/TikTok saat ini memblokir akses "
    "pengunduhan otomatis untuk tautan ini. Silakan unduh video tersebut secara manual, "
    "lalu gunakan menu 'Upload File' di atas untuk melakukan transkripsi."
)


def _is_platform_access_denied(exc: Exception) -> bool:
    """Deteksi blokir anti-bot platform (Instagram/TikTok) dari pesan yt-dlp."""
    msg = str(exc).lower()
    blocked_signals = (
        "cookie",
        "empty media response",
        "login required",
        "rate-limit",
        "sign in",
        "blocked",
        "unable to extract",
        "no video formats",
    )
    return any(signal in msg for signal in blocked_signals)


def download_audio(url: str, progress_callback=None) -> tuple[str | None, str | None]:
    """
    Mengunduh audio dari URL sosmed dan mengkonversinya ke MP3.

    Returns:
        Tuple (path_mp3, pesan_error_ui).
        - Sukses: (path, None)
        - Gagal: (None, pesan_error) atau (None, None) untuk kegagalan umum
    """
    def _log(msg: str):
        if progress_callback:
            progress_callback(msg)

    _log("Memulai proses ekstraksi audio dari URL...")

    temp_dir = tempfile.mkdtemp()
    unique_name = f"audio_{uuid.uuid4().hex}"
    output_path = os.path.join(temp_dir, unique_name)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": f"{output_path}.%(ext)s",
        "noplaylist": True,
        "overwrites": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        final_path = f"{output_path}.mp3"
        if os.path.exists(final_path):
            _log("Audio berhasil diekstrak dan dikonversi ke MP3!")
            return final_path, None
        else:
            _log("File MP3 tidak ditemukan setelah proses ekstraksi.")
            return None, None
    except Exception as e:
        try:
            print(f"RAW YT-DLP ERROR: {repr(e)}")
            traceback.print_exc()
        except Exception:
            pass

        if _is_platform_access_denied(e):
            _log(PLATFORM_ACCESS_DENIED_MSG)
            return None, PLATFORM_ACCESS_DENIED_MSG

        _log("Terjadi kesalahan saat mengunduh audio dari URL.")
        return None, None


groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
transcriber_groq_client = groq.Groq(api_key=groq_api_key, timeout=120.0, max_retries=3)


def transcribe_audio(file_path: str, api_key: str, progress_callback=None) -> str | None:
    """
    Mentranskripsi file audio menjadi teks menggunakan Gemini API.
    File audio di-upload via Gemini Files API lalu ditranskripsi.

    Returns:
        Teks transkripsi mentah, atau None jika gagal.
    """
    def _log(msg: str):
        if progress_callback:
            progress_callback(msg)

    if not file_path or not os.path.exists(file_path):
        _log("File audio tidak ditemukan. Transkripsi dibatalkan.")
        return None

    try:
        _log("Menghubungkan ke Groq API untuk transkripsi audio...")

        # Gunakan client Groq yang terinisialisasi di modul
        client = transcriber_groq_client

        _log("Membaca file audio dan mengirim ke endpoint transkripsi (whisper-large-v3)...")

        # Baca konten audio dan tentukan filename agar API mengenali tipe file
        audio_bytes = None
        filename = "audio.mp3"

        # Jika diberikan bytes secara langsung
        if isinstance(file_path, (bytes, bytearray)):
            audio_bytes = bytes(file_path)

        # Jika file-like object (mis. UploadedFile), baca dari objek
        elif hasattr(file_path, "read"):
            try:
                filename = getattr(file_path, "name", filename)
            except Exception:
                filename = filename
            audio_bytes = file_path.read()

        # Jika path file, buka dan baca
        else:
            filename = os.path.basename(str(file_path)) or filename
            with open(file_path, "rb") as f:
                audio_bytes = f.read()

        # Pastikan kita punya bytes
        if not audio_bytes:
            raise Exception("Transcription failed: could not read audio bytes")

        file_param = (filename, audio_bytes)

        # Panggilan API transkripsi audio (kirim tuple filename+bytes)
        response = client.audio.transcriptions.create(file=file_param, model="whisper-large-v3")

        # Robust parsing: tergantung pada format respons, ambil teks transkripsi
        teks_transkripsi = None
        if isinstance(response, dict):
            teks_transkripsi = (
                response.get("text")
                or response.get("transcript")
                or (response.get("data") or {}).get("text")
            )
        else:
            teks_transkripsi = getattr(response, "text", None) or getattr(response, "transcript", None)

        if not teks_transkripsi:
            raise Exception("Transcription failed: no text returned from Groq")

        teks_transkripsi = teks_transkripsi.strip()
        _log("Transkripsi kasar selesai!")
        return teks_transkripsi

    except Exception as e:
        # Log raw exception and traceback to stdout for GCP logging visibility
        try:
            print(f"RAW GROQ ERROR: {repr(e)}")
            traceback.print_exc()
        except Exception:
            pass

        _log(f"Gagal melakukan transkripsi: {e}")
        return None


def proofread_text(raw_text: str, api_key: str, progress_callback=None) -> str | None:
    """
    Memperbaiki teks transkripsi mentah menggunakan Gemini API.
    Mengoreksi ejaan, tanda baca, dan halusinasi fonetik.

    Returns:
        Teks yang sudah diperbaiki, atau teks mentah jika gagal.
    """
    def _log(msg: str):
        if progress_callback:
            progress_callback(msg)

    _log("Menghubungkan ke Groq API untuk proofreading (chat completion)...")

    try:
        client = transcriber_groq_client

        instruksi = (
            "Kamu adalah seorang editor profesional. Tugasmu HANYA memperbaiki "
            "kesalahan ejaan (typo), tanda baca, dan halusinasi fonetik pada teks "
            "transkripsi Speech-to-Text di bawah ini.\n\n"
            "ATURAN KETAT:\n"
            "1. Perbaiki kata yang jelas salah dengar menjadi masuk akal sesuai konteks "
            '(contoh: "WPJS" jadi "BPJS", "ibian" jadi "impian").\n'
            "2. JANGAN meringkas teks atau menghilangkan substansi informasi aslinya.\n"
            "3. JANGAN mengubah struktur atau gaya bahasa asli pembicara.\n"
            "4. JANGAN menambahkan kalimat sapaan, pengantar, atau penutup.\n"
            "5. Langsung berikan teks akhir yang sudah rapi dan dibagi menjadi "
            "beberapa paragraf agar nyaman dibaca.\n\n"
            f"Teks Mentah:\n{raw_text}"
        )

        _log("Mengirim permintaan chat completion ke model llama-3.3-70b-versatile untuk proofreading...")

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": instruksi}],
        )

        # Parsing respons chat
        teks_bersih = None
        if isinstance(response, dict):
            # Common locations
            choices = response.get("choices") or response.get("data")
            if isinstance(choices, list) and choices:
                teks_bersih = (
                    choices[0].get("message", {}).get("content")
                    or choices[0].get("text")
                )
            else:
                teks_bersih = response.get("text")
        else:
            teks_bersih = getattr(response, "text", None) or getattr(response, "content", None)

        if not teks_bersih:
            raise Exception("Proofreading failed: no content returned from Groq chat completion")

        teks_bersih = teks_bersih.strip()
        _log("Proofreading selesai!")
        return teks_bersih

    except Exception as e:
        # Log raw exception and traceback to stdout for GCP logging visibility
        try:
            print(f"RAW GROQ ERROR: {repr(e)}")
            traceback.print_exc()
        except Exception:
            pass

        _log(f"Gagal melakukan proofreading: {e}")
        _log("Mengembalikan teks mentah sebagai cadangan...")
        return raw_text


def save_uploaded_file(uploaded_file) -> str | None:
    """
    Menyimpan Streamlit UploadedFile ke file sementara di disk.
    Diperlukan karena Gemini Files API membutuhkan file path.

    Args:
        uploaded_file: objek UploadedFile dari st.file_uploader.

    Returns:
        Path ke file sementara, atau None jika gagal.
    """
    try:
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, uploaded_file.name)
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return temp_path
    except Exception:
        return None


def cleanup_temp_file(file_path: str | None):
    """Menghapus file sementara beserta direktorinya."""
    if file_path and os.path.exists(file_path):
        try:
            temp_dir = os.path.dirname(file_path)
            os.remove(file_path)
            os.rmdir(temp_dir)
        except Exception:
            pass
