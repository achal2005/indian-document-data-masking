"""
Sidebar — Configuration panel for the Streamlit UI.

This module renders the sidebar with:
- Masking mode selector (AI vs Legacy)
- PII category checkboxes (from centralized registry)
- Quick presets
- Model/OCR settings
"""

from __future__ import annotations

import streamlit as st

from src.config.pii_categories import (
    PII_CATEGORIES,
    PIIGroup,
    get_categories_by_group,
    get_default_mask_config,
)
from src.config.settings import MaskingMode


def render_sidebar() -> dict:
    """
    Render the sidebar and return the user's configuration.

    Returns:
        dict with keys:
        - mask_config: {category_key: bool}
        - masking_mode: "ai" or "legacy"
        - ocr_language: str (for legacy mode)
        - auto_orientation: bool
        - enhance_image: bool
    """
    with st.sidebar:
        st.markdown(
            '<h2 style="color: white; margin-bottom: 0.5rem;">⚙️ Configuration</h2>',
            unsafe_allow_html=True,
        )

        # ── Masking Pipeline Selector ──────────────────────────
        st.markdown("---")
        st.subheader("🧠 Masking Pipeline")
        masking_mode = st.radio(
            "Select pipeline",
            ["🤖 AI Mode (Florence-2 + Inpainting)", "📐 Legacy Mode (Tesseract + Regex)"],
            index=0,
            help=(
                "**AI Mode**: Uses Florence-2 VLM for contextual PII detection "
                "and LaMa inpainting for clean removal. Slower but much smarter.\n\n"
                "**Legacy Mode**: Uses Tesseract OCR + regex patterns + black boxes. "
                "Faster but less accurate. Requires Tesseract installed."
            ),
        )
        mode = "ai" if "AI" in masking_mode else "legacy"

        if mode == "ai":
            st.markdown(
                '<span class="pipeline-badge badge-ai">🤖 AI Pipeline Active</span>',
                unsafe_allow_html=True,
            )
            st.caption("⏱️ First run downloads ~500MB of model weights.")
            st.caption("🖥️ Running on CPU — expect ~5-10s per image.")
        else:
            st.markdown(
                '<span class="pipeline-badge badge-legacy">📐 Legacy Pipeline Active</span>',
                unsafe_allow_html=True,
            )

        # ── Legacy-specific settings ───────────────────────────
        ocr_language = "eng+hin"
        if mode == "legacy":
            st.markdown("---")
            st.subheader("🔍 OCR Settings")
            ocr_language = st.selectbox(
                "OCR Language",
                ["eng+hin", "eng", "hin", "eng+tel", "eng+tam", "eng+kan", "eng+mal"],
                help="Select language for better OCR accuracy.",
            )

        # ── Image Processing ───────────────────────────────────
        st.markdown("---")
        st.subheader("🖼️ Image Processing")
        auto_orientation = st.checkbox(
            "Auto-detect orientation", value=True,
            help="Fix rotated images using EXIF metadata",
        )
        enhance_image = st.checkbox(
            "Enhance image quality", value=True,
            help="Increase contrast and sharpness before processing",
        )

        # ── PII Category Selection ─────────────────────────────
        st.markdown("---")
        st.subheader("🎯 Data to Mask")

        # Quick presets
        preset = st.selectbox(
            "Quick Preset",
            ["Custom Selection", "Mask All", "Financial Only", "Identity Only", "Contact Only"],
            help="Apply a preset configuration",
        )

        mask_config = _apply_preset(preset)

        # Render category checkboxes grouped by PIIGroup
        for group in PIIGroup:
            categories = get_categories_by_group(group)
            with st.expander(group.value, expanded=(group == PIIGroup.GOVERNMENT_ID)):
                for cat in categories:
                    default = mask_config.get(cat.key, cat.default_on)
                    mask_config[cat.key] = st.checkbox(
                        cat.label,
                        value=default,
                        help=cat.description or None,
                        key=f"cb_{cat.key}",
                    )

        # ── System Info (collapsed) ────────────────────────────
        st.markdown("---")
        with st.expander("🔧 System Info"):
            import torch
            st.text(f"PyTorch: {torch.__version__}")
            st.text(f"CUDA: {'Available' if torch.cuda.is_available() else 'Not available (CPU mode)'}")
            st.text(f"Pipeline: {mode}")

    return {
        "mask_config": mask_config,
        "masking_mode": mode,
        "ocr_language": ocr_language,
        "auto_orientation": auto_orientation,
        "enhance_image": enhance_image,
    }


def _apply_preset(preset: str) -> dict[str, bool]:
    """Apply a quick preset and return the mask config."""
    config = get_default_mask_config()

    if preset == "Mask All":
        return {key: True for key in config}
    elif preset == "Financial Only":
        config = {key: False for key in config}
        for cat in PII_CATEGORIES:
            if cat.group == PIIGroup.FINANCIAL:
                config[cat.key] = True
        return config
    elif preset == "Identity Only":
        config = {key: False for key in config}
        for cat in PII_CATEGORIES:
            if cat.group == PIIGroup.GOVERNMENT_ID:
                config[cat.key] = True
        return config
    elif preset == "Contact Only":
        config = {key: False for key in config}
        for cat in PII_CATEGORIES:
            if cat.group == PIIGroup.CONTACT:
                config[cat.key] = True
        return config

    return config  # Custom Selection — use defaults
