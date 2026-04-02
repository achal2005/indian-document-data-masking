"""
Custom CSS styling for the Streamlit UI.

WHY CUSTOM CSS?
Streamlit's default theme is functional but generic.  Our tool handles
sensitive government documents — it should feel professional, trustworthy,
and premium.  This module injects custom CSS to achieve that.
"""

CUSTOM_CSS = """
<style>
    /* ── Import Google Font ──────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* ── Global ──────────────────────────────────────────────── */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* ── Header ──────────────────────────────────────────────── */
    .main-header {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        border: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    }
    .main-header h1 {
        color: #ffffff;
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .main-header p {
        color: rgba(255, 255, 255, 0.7);
        font-size: 0.95rem;
        margin: 0.5rem 0 0 0;
        font-weight: 300;
    }

    /* ── Pipeline Badge ──────────────────────────────────────── */
    .pipeline-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        text-transform: uppercase;
    }
    .badge-ai {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
    }
    .badge-legacy {
        background: linear-gradient(135deg, #f093fb, #f5576c);
        color: white;
    }

    /* ── Stats Cards ─────────────────────────────────────────── */
    .stat-card {
        background: linear-gradient(135deg, #1a1a2e, #16213e);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .stat-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
    }
    .stat-value {
        font-size: 2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .stat-label {
        font-size: 0.8rem;
        color: rgba(255, 255, 255, 0.6);
        margin-top: 0.3rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* ── Image Comparison ────────────────────────────────────── */
    .image-container {
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
    }
    .image-label {
        background: rgba(0, 0, 0, 0.4);
        backdrop-filter: blur(10px);
        padding: 0.5rem 1rem;
        font-size: 0.8rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: rgba(255, 255, 255, 0.8);
    }

    /* ── Success/Warning Banners ─────────────────────────────── */
    .success-banner {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(5, 150, 105, 0.1));
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 10px;
        padding: 1rem 1.5rem;
        color: #6ee7b7;
    }
    .warning-banner {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.15), rgba(217, 119, 6, 0.1));
        border: 1px solid rgba(245, 158, 11, 0.3);
        border-radius: 10px;
        padding: 1rem 1.5rem;
        color: #fcd34d;
    }

    /* ── Download Buttons ────────────────────────────────────── */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #667eea, #764ba2) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.6rem 1.2rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.02em !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3) !important;
    }
    .stDownloadButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5) !important;
    }

    /* ── Sidebar ─────────────────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29, #1a1a2e) !important;
    }
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stCheckbox label {
        color: rgba(255, 255, 255, 0.85) !important;
    }

    /* ── File Uploader ───────────────────────────────────────── */
    .stFileUploader {
        border: 2px dashed rgba(102, 126, 234, 0.4) !important;
        border-radius: 12px !important;
        transition: border-color 0.3s ease !important;
    }
    .stFileUploader:hover {
        border-color: rgba(102, 126, 234, 0.8) !important;
    }

    /* ── Processing Spinner ──────────────────────────────────── */
    .processing-step {
        display: flex;
        align-items: center;
        gap: 0.8rem;
        padding: 0.6rem 0;
        font-size: 0.9rem;
    }
    .processing-step .icon {
        width: 24px;
        text-align: center;
    }

    /* ── Footer ──────────────────────────────────────────────── */
    .app-footer {
        text-align: center;
        padding: 1.5rem;
        color: rgba(255, 255, 255, 0.4);
        font-size: 0.8rem;
        border-top: 1px solid rgba(255, 255, 255, 0.06);
        margin-top: 3rem;
    }
</style>
"""


def inject_css():
    """Inject custom CSS into the Streamlit app."""
    import streamlit as st
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
