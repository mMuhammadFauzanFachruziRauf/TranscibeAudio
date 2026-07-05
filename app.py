# -*- coding: utf-8 -*-
"""
app.py - Auto Transcribe Web App
Aplikasi Streamlit untuk transkripsi audio dari URL media sosial atau file lokal.
Mendukung Guest Mode (limitasi) dan Admin Mode (tanpa batas).
Tema: Google Stitch
"""

import os
import streamlit as st
from dotenv import load_dotenv
from transcriber import (
    download_audio,
    transcribe_audio,
    proofread_text,
    cleanup_temp_file,
    save_uploaded_file,
)

# ---------------------------------------------------------------------------
# Konfigurasi halaman
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Auto Transcribe",
    page_icon="🎙️",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Load environment variables
# ---------------------------------------------------------------------------
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
APP_PASSWORD = os.getenv("APP_PASSWORD", "")

# ---------------------------------------------------------------------------
# Konstanta limitasi Guest
# ---------------------------------------------------------------------------
GUEST_MAX_USAGE = 3
GUEST_MAX_FILE_MB = 25

# ---------------------------------------------------------------------------
# Session state: usage counter
# ---------------------------------------------------------------------------
if "usage_count" not in st.session_state:
    st.session_state["usage_count"] = 0

# ---------------------------------------------------------------------------
# Custom CSS — Google Stitch Theme
# Palet: Biru #4285F4, Merah #EA4335, Kuning #FBBC05, Hijau #34A853
# ---------------------------------------------------------------------------
st.markdown("""
<style>
/* ---------- Import Google Font ---------- */
@import url('https://fonts.googleapis.com/css2?family=Google+Sans:wght@400;500;700&family=Inter:wght@300;400;500;600;700&display=swap');

/* ---------- Global ---------- */
html, body, [class*="st-"] {
    font-family: 'Inter', 'Google Sans', sans-serif;
}

/* ---------- Hide Streamlit defaults (keep sidebar toggle visible) ---------- */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
[data-testid="stSidebarCollapseButton"] {display: none;}

/* ---------- Main container ---------- */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 820px;
}

/* ---------- Hero header — Google Stitch style ---------- */
.hero-header {
    text-align: center;
    padding: 2.8rem 1.5rem 1.8rem 1.5rem;
    margin-bottom: 1.5rem;
    background: linear-gradient(135deg,
        rgba(66,133,244,0.10) 0%,
        rgba(234,67,53,0.06) 30%,
        rgba(251,188,5,0.06) 60%,
        rgba(52,168,83,0.10) 100%);
    border: 1px solid rgba(66,133,244,0.15);
    border-radius: 24px;
    box-shadow: 0 4px 24px rgba(66,133,244,0.08);
}
.hero-header h1 {
    font-size: 2.5rem;
    font-weight: 700;
    background: linear-gradient(135deg, #4285F4 0%, #EA4335 33%, #FBBC05 66%, #34A853 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.4rem;
}
.hero-header p {
    color: #9AA0A6;
    font-size: 1rem;
    font-weight: 400;
    margin: 0;
}

/* ---------- Step badges — Google color cycle ---------- */
.step-badge {
    display: inline-block;
    font-weight: 600;
    font-size: 0.75rem;
    padding: 0.25rem 0.75rem;
    border-radius: 20px;
    margin-right: 0.4rem;
    color: #fff;
}
.step-blue   { background: #4285F4; }
.step-yellow { background: #FBBC05; color: #202124; }
.step-green  { background: #34A853; }

/* ---------- Info banner ---------- */
.info-banner {
    background: rgba(66,133,244,0.06);
    border-left: 3px solid #4285F4;
    border-radius: 0 16px 16px 0;
    padding: 0.9rem 1.2rem;
    margin-bottom: 1rem;
    font-size: 0.85rem;
    color: #9AA0A6;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

/* ---------- Result header ---------- */
.result-header {
    font-size: 0.8rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #4285F4;
    margin-bottom: 0.5rem;
}

/* ---------- Text input ---------- */
.stTextInput > div > div > input {
    background-color: #1E1E2E !important;
    border: 1.5px solid rgba(66,133,244,0.15) !important;
    border-radius: 14px !important;
    color: #E8EAED !important;
    padding: 0.75rem 1rem !important;
    font-size: 0.95rem !important;
    transition: all 0.3s ease !important;
}
.stTextInput > div > div > input:focus {
    border-color: #4285F4 !important;
    box-shadow: 0 0 0 3px rgba(66,133,244,0.15) !important;
}

/* ---------- Primary button — Google Blue pill ---------- */
.stButton > button {
    width: 100%;
    background: linear-gradient(135deg, #4285F4 0%, #5B9BF5 100%) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    padding: 0.8rem 2rem !important;
    border: none !important;
    border-radius: 24px !important;
    transition: all 0.3s cubic-bezier(0.4,0,0.2,1) !important;
    letter-spacing: 0.02em;
    box-shadow: 0 2px 12px rgba(66,133,244,0.25) !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(66,133,244,0.35) !important;
    background: linear-gradient(135deg, #5B9BF5 0%, #4285F4 100%) !important;
}

/* ---------- Tabs — Google style pills ---------- */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background: rgba(30,30,46,0.6);
    border-radius: 16px;
    padding: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 12px;
    padding: 8px 20px;
    font-weight: 500;
    color: #9AA0A6;
    transition: all 0.2s ease;
}
.stTabs [aria-selected="true"] {
    background: rgba(66,133,244,0.15);
    color: #8AB4F8;
}

/* ---------- Text area ---------- */
.stTextArea textarea {
    background-color: #1E1E2E !important;
    border: 1.5px solid rgba(255,255,255,0.06) !important;
    border-radius: 14px !important;
    color: #D2D4D8 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.9rem !important;
    line-height: 1.7 !important;
}

/* ---------- Status expander ---------- */
.stStatus {
    border: 1px solid rgba(66,133,244,0.1) !important;
    border-radius: 16px !important;
    box-shadow: 0 2px 12px rgba(0,0,0,0.1) !important;
}

/* ---------- Footer ---------- */
.app-footer {
    text-align: center;
    padding: 1.5rem 0 0.5rem 0;
    color: #5F6368;
    font-size: 0.75rem;
}
.app-footer a {
    color: #8AB4F8;
    text-decoration: none;
}
.app-footer a:hover { text-decoration: underline; }

/* ---------- Download button ---------- */
.stDownloadButton > button {
    background: transparent !important;
    border: 1.5px solid rgba(66,133,244,0.3) !important;
    color: #8AB4F8 !important;
    border-radius: 20px !important;
    font-weight: 500 !important;
    transition: all 0.3s ease !important;
    box-shadow: none !important;
}
.stDownloadButton > button:hover {
    background: rgba(66,133,244,0.1) !important;
    border-color: #4285F4 !important;
    box-shadow: 0 2px 8px rgba(66,133,244,0.15) !important;
}

/* ---------- Mode badge ---------- */
.mode-badge {
    display: inline-block;
    padding: 0.4rem 1rem;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    margin-bottom: 0.5rem;
}
.mode-admin {
    background: linear-gradient(135deg, #34A853 0%, #2E9C4E 100%);
    color: #FFFFFF;
    box-shadow: 0 2px 8px rgba(52,168,83,0.25);
}
.mode-guest {
    background: rgba(255,255,255,0.06);
    color: #9AA0A6;
    border: 1px solid rgba(255,255,255,0.1);
}

/* ---------- Limit warning card ---------- */
.limit-warning {
    background: linear-gradient(135deg, rgba(234,67,53,0.07) 0%, rgba(251,188,5,0.07) 100%);
    border: 1px solid rgba(234,67,53,0.2);
    border-radius: 20px;
    padding: 1.8rem;
    text-align: center;
    margin: 1rem 0;
    box-shadow: 0 4px 16px rgba(234,67,53,0.08);
}
.limit-warning h3 {
    color: #EA4335;
    margin-bottom: 0.5rem;
    font-size: 1.1rem;
}
.limit-warning p {
    color: #9AA0A6;
    font-size: 0.9rem;
    margin: 0;
}
.limit-warning .pin-hint {
    color: #8AB4F8;
    font-weight: 500;
    margin-top: 0.8rem;
    font-size: 0.85rem;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background-color: #141422 !important;
    border-right: 1px solid rgba(66,133,244,0.08) !important;
}
[data-testid="stSidebar"] .stTextInput > div > div > input {
    background-color: #1E1E2E !important;
    border-radius: 14px !important;
}

/* ---------- Quota bar ---------- */
.quota-bar-bg {
    background: rgba(255,255,255,0.06);
    border-radius: 8px;
    height: 8px;
    margin: 0.5rem 0;
    overflow: hidden;
}
.quota-bar-fill {
    height: 100%;
    border-radius: 8px;
    transition: width 0.5s ease;
}
.quota-ok   { background: linear-gradient(90deg, #34A853, #2E9C4E); }
.quota-warn { background: linear-gradient(90deg, #FBBC05, #F9A825); }
.quota-full { background: linear-gradient(90deg, #EA4335, #D93025); }

/* ---------- File uploader ---------- */
[data-testid="stFileUploader"] {
    border: 2px dashed rgba(66,133,244,0.2) !important;
    border-radius: 16px !important;
    padding: 0.5rem !important;
    transition: border-color 0.3s ease;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(66,133,244,0.4) !important;
}

/* ---------- Google dots separator ---------- */
.google-dots {
    text-align: center;
    margin: 0.5rem 0;
    font-size: 1.2rem;
    letter-spacing: 0.3rem;
}
.dot-blue   { color: #4285F4; }
.dot-red    { color: #EA4335; }
.dot-yellow { color: #FBBC05; }
.dot-green  { color: #34A853; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar — PIN Input & Mode Detection
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🔐 Akses")
    pin_input = st.text_input(
        "Masukkan PIN Admin",
        type="password",
        placeholder="••••••",
        key="pin_input",
        help="Masukkan PIN untuk membuka Admin Mode (tanpa batas penggunaan)",
    )

    # Determine mode
    is_admin = bool(APP_PASSWORD) and (pin_input == APP_PASSWORD)

    if is_admin:
        st.markdown('<span class="mode-badge mode-admin">👑 Admin Mode</span>', unsafe_allow_html=True)
        st.caption("Akses tanpa batas aktif.")
    else:
        st.markdown('<span class="mode-badge mode-guest">👤 Guest Mode</span>', unsafe_allow_html=True)
        used = st.session_state["usage_count"]
        remaining = max(0, GUEST_MAX_USAGE - used)

        # Quota bar
        pct = int((used / GUEST_MAX_USAGE) * 100)
        bar_class = "quota-ok" if remaining > 1 else ("quota-warn" if remaining == 1 else "quota-full")
        st.markdown(
            f'<div class="quota-bar-bg"><div class="quota-bar-fill {bar_class}" '
            f'style="width:{pct}%"></div></div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Sisa kuota: **{remaining}/{GUEST_MAX_USAGE}** transkripsi")
        st.caption(f"Maks upload: **{GUEST_MAX_FILE_MB} MB**")

    st.markdown("---")
    st.markdown(
        "**Tentang Aplikasi**\n\n"
        "Auto Transcribe menggunakan Groq AI (Whisper & Llama 3) untuk mentranskripsi "
        "audio dari URL video atau file lokal, lalu memperbaiki ejaan secara otomatis."
    )


# ---------------------------------------------------------------------------
# Hero Header
# ---------------------------------------------------------------------------
st.markdown("""
<div class="hero-header">
    <h1>🎙️ Auto Transcribe</h1>
    <p>Transkripsi otomatis audio dari Instagram, TikTok, YouTube, atau file lokal</p>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cek API Key
# ---------------------------------------------------------------------------
if not GROQ_API_KEY or GROQ_API_KEY == "your_api_key_here":
    st.markdown("""
    <div class="info-banner">
        ⚠️ <strong>API Key belum dikonfigurasi.</strong><br>
        Buat file <code>.env</code> di root project dan isi dengan:<br>
        <code>GROQ_API_KEY=your_actual_api_key</code><br><br>
        Dapatkan API key di
        <a href="https://console.groq.com/keys" target="_blank" style="color:#8AB4F8">Groq Console</a>.
    </div>
    """, unsafe_allow_html=True)
    st.stop()


# ---------------------------------------------------------------------------
# Pipeline info
# ---------------------------------------------------------------------------
st.markdown("""
<div class="info-banner">
    <strong>Pipeline:</strong>
    <span class="step-badge step-blue">1</span> Sumber Audio →
    <span class="step-badge step-yellow">2</span> Transkripsi (Groq Whisper) →
    <span class="step-badge step-green">3</span> Proofreading (Groq Llama 3)
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Input Tabs — URL vs File Upload
# ---------------------------------------------------------------------------
input_tab_url, input_tab_file = st.tabs(["🔗 URL Video", "📁 Upload File"])

url_input = None
uploaded_file = None

with input_tab_url:
    url_input = st.text_input(
        "Masukkan URL Video",
        placeholder="https://www.instagram.com/reel/... atau https://www.tiktok.com/@user/video/...",
        help="Mendukung: Instagram Reels, TikTok, YouTube, dan platform lain yang didukung yt-dlp",
        key="url_input",
    )
    st.caption(
        "💡 Tip: Tautan YouTube, TikTok, dan X (Twitter) didukung penuh untuk pengunduhan otomatis. "
        "Untuk Instagram atau video privat, silakan unduh manual dan gunakan menu Upload File."
    )

with input_tab_file:
    file_size_label = "" if is_admin else f" (maks {GUEST_MAX_FILE_MB} MB untuk Guest)"
    uploaded_file = st.file_uploader(
        f"Upload file audio/video{file_size_label}",
        type=["mp3", "wav", "m4a", "mp4", "mov"],
        help="Format yang didukung: MP3, WAV, M4A, MP4, MOV. File langsung ditranskripsi tanpa yt-dlp.",
        key="file_upload",
    )

# Determine which input is active
has_url = bool(url_input and url_input.strip())
has_file = uploaded_file is not None
has_input = has_url or has_file


# ---------------------------------------------------------------------------
# Tombol Mulai
# ---------------------------------------------------------------------------
start_button = st.button(
    "🚀 Mulai Transkripsi",
    use_container_width=True,
    disabled=not has_input,
    key="start_button",
)


# ---------------------------------------------------------------------------
# Guest Mode: Limitasi Check
# ---------------------------------------------------------------------------
def check_guest_limits():
    """Periksa dan tampilkan limitasi Guest Mode. Return True jika boleh lanjut."""
    if is_admin:
        return True

    # Cek kuota penggunaan
    if st.session_state["usage_count"] >= GUEST_MAX_USAGE:
        st.markdown("""
        <div class="limit-warning">
            <h3>⏳ Kuota Guest Tercapai</h3>
            <p>Anda telah menggunakan {used} dari {max} transkripsi gratis di sesi ini.</p>
            <p class="pin-hint">🔑 Masukkan PIN di sidebar untuk membuka Admin Mode (tanpa batas)</p>
        </div>
        """.format(used=GUEST_MAX_USAGE, max=GUEST_MAX_USAGE), unsafe_allow_html=True)
        return False

    # Cek ukuran file (hanya untuk upload)
    if has_file and uploaded_file is not None:
        file_size_mb = uploaded_file.size / (1024 * 1024)
        if file_size_mb > GUEST_MAX_FILE_MB:
            st.markdown("""
            <div class="limit-warning">
                <h3>📦 File Terlalu Besar</h3>
                <p>File Anda berukuran <strong>{size:.1f} MB</strong>
                (maks {max} MB untuk Guest Mode).</p>
                <p class="pin-hint">🔑 Masukkan PIN di sidebar untuk menghapus batas ukuran file</p>
            </div>
            """.format(size=file_size_mb, max=GUEST_MAX_FILE_MB), unsafe_allow_html=True)
            return False

    return True


# ---------------------------------------------------------------------------
# Proses Pipeline
# ---------------------------------------------------------------------------
if start_button and has_input:
    # Reset previous transcription state to avoid stale results
    for _k in ("teks_kasar", "teks_final", "output_kasar", "output_final", "file_audio_path"):
        if _k in st.session_state:
            del st.session_state[_k]

    # Cek limitasi Guest sebelum mulai
    if not check_guest_limits():
        st.stop()

    teks_kasar = None
    teks_final = None
    file_audio_path = None

    # Tentukan mode input
    using_url = has_url and not has_file
    source_label = "URL" if using_url else "File Upload"

    with st.status(f"🔄 Memproses transkripsi dari {source_label}...", expanded=True) as status:

        # ---- TAHAP 1: SUMBER AUDIO ----
        if using_url:
            # --- PATH A: Download dari URL via yt-dlp ---
            st.write("📥 **Tahap 1/3 — Mengekstrak Audio dari URL**")
            progress_placeholder_1 = st.empty()

            def log_extract(msg):
                progress_placeholder_1.caption(f"_{msg}_")

            file_audio_path, extract_error = download_audio(
                url_input.strip(), progress_callback=log_extract
            )

            if not file_audio_path:
                status.update(label="❌ Gagal mengekstrak audio", state="error", expanded=True)
                st.error(
                    extract_error
                    or (
                        "Tidak dapat mengekstrak audio dari URL tersebut. "
                        "Pastikan URL valid dan ffmpeg sudah terinstal."
                    )
                )
                st.stop()

            st.write("✅ Audio berhasil diekstrak")

        else:
            # --- PATH B: File upload langsung (bypass yt-dlp) ---
            st.write("📁 **Tahap 1/3 — Memproses File Upload**")
            file_audio_path = save_uploaded_file(uploaded_file)

            if not file_audio_path:
                status.update(label="❌ Gagal memproses file", state="error", expanded=True)
                st.error("Tidak dapat memproses file yang diunggah.")
                st.stop()

            st.write(f"✅ File `{uploaded_file.name}` siap diproses")

        # ---- TAHAP 2: TRANSCRIBE ----
        st.write("🤖 **Tahap 2/3 — AI Mentranskripsi Audio**")
        progress_placeholder_2 = st.empty()

        def log_transcribe(msg):
            progress_placeholder_2.caption(f"_{msg}_")

        teks_kasar = transcribe_audio(file_audio_path, GROQ_API_KEY, progress_callback=log_transcribe)

        if not teks_kasar:
            status.update(label="❌ Gagal mentranskripsi audio", state="error", expanded=True)
            st.error("Transkripsi gagal. Periksa API key dan koneksi internet Anda.")
            cleanup_temp_file(file_audio_path)
            st.stop()

        st.write("✅ Transkripsi kasar selesai")

        # ---- TAHAP 3: PROOFREAD ----
        st.write("✨ **Tahap 3/3 — Proofreading dengan Groq (Llama 3)**")
        progress_placeholder_3 = st.empty()

        def log_proofread(msg):
            progress_placeholder_3.caption(f"_{msg}_")

        teks_final = proofread_text(teks_kasar, GROQ_API_KEY, progress_callback=log_proofread)

        st.write("✅ Proofreading selesai")

        # Bersihkan file sementara
        cleanup_temp_file(file_audio_path)

        # Update status
        status.update(label="✅ Transkripsi selesai!", state="complete", expanded=False)

    # Simpan hasil & increment usage counter
    st.session_state["teks_kasar"] = teks_kasar
    st.session_state["teks_final"] = teks_final
    st.session_state["usage_count"] += 1


# ---------------------------------------------------------------------------
# Tampilkan Hasil (dari session_state)
# ---------------------------------------------------------------------------
if "teks_final" in st.session_state and st.session_state["teks_final"]:
    st.markdown("---")
    st.markdown('<p class="result-header">📝 Hasil Transkripsi</p>', unsafe_allow_html=True)

    tab_final, tab_kasar = st.tabs(["🌟 Teks Final", "📋 Teks Kasar"])

    with tab_final:
        teks_f = st.session_state["teks_final"]
        st.text_area(
            "Hasil proofreading oleh Groq",
            value=teks_f,
            height=350,
            key="output_final",
            label_visibility="collapsed",
        )

        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="💾 Unduh Teks Final (.txt)",
                data=teks_f,
                file_name="transkripsi_final.txt",
                mime="text/plain",
                use_container_width=True,
                key="dl_final",
            )
        with col2:
            st.download_button(
                label="📋 Unduh Teks Kasar (.txt)",
                data=st.session_state.get("teks_kasar", ""),
                file_name="transkripsi_kasar.txt",
                mime="text/plain",
                use_container_width=True,
                key="dl_kasar",
            )

    with tab_kasar:
        st.text_area(
            "Hasil transkripsi mentah sebelum proofreading",
            value=st.session_state.get("teks_kasar", ""),
            height=350,
            key="output_kasar",
            label_visibility="collapsed",
        )


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown("""
<div class="google-dots">
    <span class="dot-blue">●</span>
    <span class="dot-red">●</span>
    <span class="dot-yellow">●</span>
    <span class="dot-green">●</span>
</div>
<div class="app-footer">
    Dibuat dengan ❤️ oleh M Fauzan Fachruzi Rauf menggunakan
    <a href="https://streamlit.io" target="_blank">Streamlit</a>
    &amp; <a href="https://ai.google.dev" target="_blank">Groq API</a>
    &nbsp;·&nbsp; Model: whisper-large-v3 & Llama 3
</div>
""", unsafe_allow_html=True)
