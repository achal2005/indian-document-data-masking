"""
Application settings using Pydantic for validation.

This module is the single source of truth for all configuration values.
Instead of scattering magic strings and paths throughout the codebase,
every configurable value lives here and can be overridden via environment
variables or a .env file.
"""

from __future__ import annotations

import os
from enum import Enum
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class DeviceType(str, Enum):
    """Compute device for model inference."""
    AUTO = "auto"
    CPU = "cpu"
    CUDA = "cuda"


class MaskingMode(str, Enum):
    """Which masking pipeline to use."""
    AI = "ai"           # Florence-2 + LaMa (recommended)
    LEGACY = "legacy"   # Tesseract + Regex + black boxes (fallback)


class Settings(BaseSettings):
    """
    Central configuration for the Data Masking Tool.

    All values can be overridden by setting environment variables
    with the same name (case-insensitive), or by placing them in
    a .env file at the project root.
    """

    # ── Application ────────────────────────────────────────────
    app_title: str = "🔐 Indian Document Data Masking Tool"
    app_version: str = "2.0.0"
    debug: bool = False

    # ── AI Models ──────────────────────────────────────────────
    vlm_model_id: str = "microsoft/Florence-2-base"
    # Use Florence-2-base (~0.23B params) for CPU; upgrade to
    # Florence-2-large (~0.77B) if user has a GPU.

    device: DeviceType = DeviceType.CPU
    # Hardcoded to CPU since user confirmed no NVIDIA GPU.
    # Set DEVICE=cuda in .env to override if GPU becomes available.

    model_cache_dir: Optional[str] = None
    # Defaults to ~/.cache/huggingface/ if not set.

    # ── Inpainting ─────────────────────────────────────────────
    inpaint_method: str = "lama"
    # Options: "lama" (AI-based), "telea" (OpenCV classical),
    #          "navier-stokes" (OpenCV classical)
    inpaint_pad_px: int = Field(default=4, ge=0, le=20)

    # ── Legacy / Tesseract ─────────────────────────────────────
    tesseract_cmd: Optional[str] = None
    # Auto-detected if not set.  Override with full path if needed.
    default_ocr_lang: str = "eng+hin"

    # ── Masking Pipeline ───────────────────────────────────────
    default_masking_mode: MaskingMode = MaskingMode.AI

    # ── Image Processing ───────────────────────────────────────
    auto_orientation: bool = True
    enhance_image: bool = True
    max_image_dimension: int = Field(default=2048, ge=512, le=8192)

    # ── Streamlit Server ───────────────────────────────────────
    streamlit_port: int = 8501

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached singleton of the application settings.

    Using lru_cache here means the .env file is read only once,
    and every module that calls get_settings() gets the same object.
    """
    return Settings()
