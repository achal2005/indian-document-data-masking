"""
Main Streamlit Application — Entry Point.

This is the slim, clean entry point for the entire application.
Compare this ~120 lines to the original 615-line monolith:
- All AI logic lives in src/ai/
- All processing lives in src/processing/
- All masking logic lives in src/masking/
- All UI components live in src/ui/sidebar.py and src/ui/results_view.py

To run:
    streamlit run src/ui/app.py
"""

import sys
import os
import logging

# ── Path Setup ─────────────────────────────────────────────────
# Add project root to path so 'src' package is importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Page Config (must be first Streamlit call) ─────────────────
st.set_page_config(
    page_title="Indian Document Data Masking Tool",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Imports (after path setup) ─────────────────────────────────
from src.ui.styles import inject_css
from src.ui.sidebar import render_sidebar
from src.ui.results_view import render_results
from src.processing.image_processor import ImageProcessor
from src.masking.mask_engine import MaskEngine


def main():
    """Main application entry point."""

    # Inject custom CSS
    inject_css()

    # ── Header ─────────────────────────────────────────────────
    st.markdown(
        '<div class="main-header">'
        '<h1>🔐 Indian Document Data Masking Tool</h1>'
        '<p>AI-powered sensitive data detection and removal. '
        'All processing happens locally on your machine.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Sidebar ────────────────────────────────────────────────
    sidebar_config = render_sidebar()

    # ── File Upload ────────────────────────────────────────────
    st.subheader("📄 Upload Your Document")

    uploaded_file = st.file_uploader(
        "Drag and drop a file here, or click to browse.",
        type=["pdf", "png", "jpg", "jpeg"],
        help="Supported formats: PDF, PNG, JPG, JPEG. Max recommended size: 10MB.",
        key="doc_uploader",
    )

    if not uploaded_file:
        st.info("👆 Upload a document to begin masking sensitive information.")

        # Show feature highlights when no file is uploaded
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(
                '<div class="stat-card">'
                '<div class="stat-value">🤖</div>'
                '<div class="stat-label">AI-Powered Detection</div>'
                '</div>',
                unsafe_allow_html=True,
            )
        with col2:
            st.markdown(
                '<div class="stat-card">'
                '<div class="stat-value">🎨</div>'
                '<div class="stat-label">Smart Inpainting</div>'
                '</div>',
                unsafe_allow_html=True,
            )
        with col3:
            st.markdown(
                '<div class="stat-card">'
                '<div class="stat-value">🔒</div>'
                '<div class="stat-label">100% Local Processing</div>'
                '</div>',
                unsafe_allow_html=True,
            )

        # Footer
        st.markdown(
            '<div class="app-footer">'
            '🔐 Privacy First: All processing is done locally. No data leaves your machine.<br>'
            '💡 For best results, use clear, high-resolution document images.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    # ── Process Document ───────────────────────────────────────
    # Clear cache on new file upload
    if "last_file" not in st.session_state or st.session_state.last_file != uploaded_file.name:
        st.session_state.last_file = uploaded_file.name
        if "result" in st.session_state:
            del st.session_state["result"]

    # Check if we already processed this file with same settings
    config_hash = str(hash(str(sidebar_config)))
    cache_key = f"{uploaded_file.name}_{config_hash}"

    if "result" not in st.session_state or st.session_state.get("cache_key") != cache_key:
        with st.status("🔄 Processing document...", expanded=True) as status:
            # Step 1: Load image
            st.write("📄 Loading document...")
            image = ImageProcessor.load_from_upload(uploaded_file)

            if image is None:
                st.error("❌ Failed to load the document. Please try a different file.")
                return

            # Step 2: Preprocess
            st.write("🖼️ Preprocessing image...")
            image = ImageProcessor.preprocess(
                image,
                auto_orientation=sidebar_config["auto_orientation"],
                enhance=sidebar_config["enhance_image"],
            )

            # Step 3: Run masking pipeline
            pipeline_name = "AI (Florence-2)" if sidebar_config["masking_mode"] == "ai" else "Legacy (Tesseract)"
            st.write(f"🧠 Running {pipeline_name} pipeline...")

            result = MaskEngine.process(
                image=image,
                mask_config=sidebar_config["mask_config"],
                mode=sidebar_config["masking_mode"],
            )

            st.session_state.result = result
            st.session_state.cache_key = cache_key

            status.update(
                label=f"✅ Processing complete in {result.processing_time_seconds}s!",
                state="complete",
                expanded=False,
            )

    # ── Display Results ────────────────────────────────────────
    result = st.session_state.result
    render_results(result, uploaded_file.name)

    # ── Footer ─────────────────────────────────────────────────
    st.markdown(
        '<div class="app-footer">'
        '🔐 Privacy First: All processing is done locally. No data leaves your machine.<br>'
        'Built with Florence-2, LaMa, and Streamlit | v2.0.0'
        '</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
