"""
Results View — Display masking results and download options.

This module renders:
- Before/after image comparison
- Processing summary stats
- Text comparison (original vs masked)
- Download buttons (image, text, PDF)
"""

from __future__ import annotations

import io
import re

import streamlit as st

from src.masking.mask_engine import MaskedResult
from src.processing.pdf_handler import PDFHandler


def render_results(result: MaskedResult, uploaded_filename: str):
    """
    Render the full results section.

    Args:
        result: Output from MaskEngine.process()
        uploaded_filename: Original filename for download naming
    """
    if result.error and not result.masked_image:
        st.error(f"❌ Processing failed: {result.error}")
        return

    if result.error and result.masked_image:
        st.warning(f"⚠️ AI pipeline failed, used legacy fallback: {result.error}")

    # ── Section: Image Comparison ──────────────────────────────
    st.markdown("---")
    st.subheader("🔍 Before & After")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            '<div class="image-container">'
            '<div class="image-label">📄 Original Document</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        if result.original_image:
            st.image(result.original_image, use_container_width=True)

    with col2:
        st.markdown(
            '<div class="image-container">'
            '<div class="image-label">🔐 Masked Document</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        if result.masked_image:
            st.image(result.masked_image, use_container_width=True)

    # ── Section: Stats & Details ───────────────────────────────
    st.markdown("---")
    st.subheader("📊 Processing Summary")

    _render_stats(result)

    # ── Section: Tabs ──────────────────────────────────────────
    tab1, tab2, tab3 = st.tabs(["📝 Text Comparison", "🏷️ Detected PII", "💾 Downloads"])

    with tab1:
        _render_text_comparison(result)

    with tab2:
        _render_pii_details(result)

    with tab3:
        _render_downloads(result, uploaded_filename)


def _render_stats(result: MaskedResult):
    """Render stats cards."""
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(
            f'<div class="stat-card">'
            f'<div class="stat-value">{result.pii_regions_found}</div>'
            f'<div class="stat-label">PII Regions Found</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with col2:
        word_count = len(result.extracted_text.split()) if result.extracted_text else 0
        st.markdown(
            f'<div class="stat-card">'
            f'<div class="stat-value">{word_count}</div>'
            f'<div class="stat-label">Words Extracted</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            f'<div class="stat-card">'
            f'<div class="stat-value">{result.processing_time_seconds}s</div>'
            f'<div class="stat-label">Processing Time</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with col4:
        pipeline_label = "🤖 AI" if "ai" in result.pipeline_used else "📐 Legacy"
        st.markdown(
            f'<div class="stat-card">'
            f'<div class="stat-value">{pipeline_label}</div>'
            f'<div class="stat-label">Pipeline Used</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Status message
    st.markdown("<br>", unsafe_allow_html=True)
    if result.pii_regions_found > 0:
        st.markdown(
            f'<div class="success-banner">'
            f'✅ <strong>{result.pii_regions_found}</strong> sensitive data regions '
            f'were detected and masked successfully!'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="warning-banner">'
            'ℹ️ No sensitive data was detected based on the current settings. '
            'Try enabling more PII categories in the sidebar.'
            '</div>',
            unsafe_allow_html=True,
        )


def _render_text_comparison(result: MaskedResult):
    """Render original vs masked text."""
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("##### 📄 Extracted Text")
        st.code(result.extracted_text or "(No text extracted)", language=None)

    with col2:
        st.markdown("##### 🔐 Masked Text")
        st.code(result.masked_text or "(No text to display)", language=None)


def _render_pii_details(result: MaskedResult):
    """Render details about detected PII categories."""
    if result.pii_categories_found:
        st.markdown("##### Detected PII Categories")
        for cat in result.pii_categories_found:
            st.markdown(f"- 🏷️ **{cat}**")
    else:
        if result.pii_regions_found > 0:
            st.info("PII regions were detected but category labels are not available in legacy mode.")
        else:
            st.info("No PII detected. Adjust sidebar settings to scan for more categories.")


def _render_downloads(result: MaskedResult, uploaded_filename: str):
    """Render download buttons."""
    st.markdown("##### 📥 Download Masked Documents")

    base_name = uploaded_filename.rsplit(".", 1)[0] if "." in uploaded_filename else uploaded_filename

    col1, col2, col3 = st.columns(3)

    # Download masked image
    with col1:
        if result.masked_image:
            img_buffer = io.BytesIO()
            # Convert RGBA to RGB for saving
            save_img = result.masked_image
            if save_img.mode == "RGBA":
                save_img = save_img.convert("RGB")
            save_img.save(img_buffer, format="PNG")
            st.download_button(
                "🖼️ Download Image",
                data=img_buffer.getvalue(),
                file_name=f"masked_{base_name}.png",
                mime="image/png",
                use_container_width=True,
            )

    # Download masked text
    with col2:
        if result.masked_text:
            st.download_button(
                "📝 Download Text",
                data=result.masked_text,
                file_name=f"masked_{base_name}.txt",
                mime="text/plain",
                use_container_width=True,
            )

    # Download masked PDF
    with col3:
        if result.masked_image and PDFHandler.is_pdf_export_supported():
            with st.spinner("Generating PDF..."):
                pdf_bytes = PDFHandler.image_to_pdf(result.masked_image, base_name)
            if pdf_bytes:
                st.download_button(
                    "📄 Download PDF",
                    data=pdf_bytes,
                    file_name=f"masked_{base_name}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
        elif not PDFHandler.is_pdf_export_supported():
            st.caption("📄 PDF export requires `reportlab`. Install with: `pip install reportlab`")
