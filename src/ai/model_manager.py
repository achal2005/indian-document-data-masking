"""
Model Manager — Centralized model loading, caching, and device management.

WHY THIS MODULE EXISTS:
Loading a 230M-parameter VLM takes 5-15 seconds and ~1 GB RAM.  If we
loaded it on every Streamlit re-run, the app would be unusable.  This
module implements a singleton pattern so models are loaded ONCE and
reused across all requests.

HOW IT WORKS:
1. On first call, detect the compute device (CPU or CUDA).
2. Load models lazily — only when first needed.
3. Cache loaded models in memory via Streamlit's @st.cache_resource
   or Python-level singletons for non-Streamlit contexts.
4. Provide a clean API: ModelManager.get_vlm(), ModelManager.get_inpainter()
"""

from __future__ import annotations

import logging
from typing import Optional

import torch

from src.config.settings import get_settings, DeviceType

logger = logging.getLogger(__name__)


class ModelManager:
    """
    Singleton that manages all AI model lifecycles.

    Usage:
        manager = ModelManager.instance()
        vlm = manager.get_vlm()
        inpainter = manager.get_inpainter()
    """

    _instance: Optional["ModelManager"] = None

    def __init__(self):
        self._settings = get_settings()
        self._device = self._resolve_device()
        self._vlm = None
        self._vlm_processor = None
        self._inpainter = None
        logger.info(f"ModelManager initialized — device: {self._device}")

    @classmethod
    def instance(cls) -> "ModelManager":
        """Return the singleton ModelManager (create on first call)."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def device(self) -> torch.device:
        return self._device

    def _resolve_device(self) -> torch.device:
        """
        Determine the compute device.

        Logic:
        - If user set DEVICE=cuda and CUDA is available → cuda
        - If user set DEVICE=auto → cuda if available, else cpu
        - Default (and this user's config) → cpu
        """
        cfg_device = self._settings.device

        if cfg_device == DeviceType.CUDA:
            if torch.cuda.is_available():
                logger.info(f"Using CUDA: {torch.cuda.get_device_name(0)}")
                return torch.device("cuda")
            else:
                logger.warning("CUDA requested but not available — falling back to CPU")
                return torch.device("cpu")

        if cfg_device == DeviceType.AUTO:
            if torch.cuda.is_available():
                logger.info(f"Auto-detected CUDA: {torch.cuda.get_device_name(0)}")
                return torch.device("cuda")
            return torch.device("cpu")

        # DeviceType.CPU
        return torch.device("cpu")

    @property
    def dtype(self) -> torch.dtype:
        """
        Return the optimal dtype for the current device.

        - GPU: float16 (halves memory usage, ~2x faster)
        - CPU: float32 (float16 is slower on CPU due to no hardware support)
        """
        if self._device.type == "cuda":
            return torch.float16
        return torch.float32

    # ── VLM (Florence-2) ───────────────────────────────────────

    def get_vlm(self):
        """
        Return the loaded Florence-2 model (lazy init).

        Returns:
            tuple: (model, processor)
        """
        if self._vlm is None:
            self._load_vlm()
        return self._vlm, self._vlm_processor

    def _load_vlm(self):
        """Load Florence-2 model and processor from HuggingFace."""
        from transformers import AutoProcessor, AutoModelForCausalLM

        model_id = self._settings.vlm_model_id
        cache_dir = self._settings.model_cache_dir

        logger.info(f"Loading VLM: {model_id} (this may take a minute on first run)...")

        self._vlm_processor = AutoProcessor.from_pretrained(
            model_id,
            trust_remote_code=True,
            cache_dir=cache_dir,
        )

        self._vlm = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=self.dtype,
            trust_remote_code=True,
            cache_dir=cache_dir,
        ).to(self._device)

        # Set to eval mode (disables dropout, etc.)
        self._vlm.eval()
        logger.info(f"VLM loaded successfully on {self._device}")

    # ── Inpainter (LaMa / OpenCV) ──────────────────────────────

    def get_inpainter(self):
        """Return the inpainting engine (lazy init)."""
        if self._inpainter is None:
            self._load_inpainter()
        return self._inpainter

    def _load_inpainter(self):
        """Load the inpainting model based on settings."""
        from src.ai.inpainter import DocumentInpainter

        self._inpainter = DocumentInpainter(
            method=self._settings.inpaint_method,
            device=self._device,
        )
        logger.info(f"Inpainter loaded: method={self._settings.inpaint_method}")

    # ── Utilities ──────────────────────────────────────────────

    def is_models_downloaded(self) -> bool:
        """Check if model weights are already cached locally."""
        try:
            from huggingface_hub import scan_cache_dir
            cache_info = scan_cache_dir(self._settings.model_cache_dir)
            model_repos = [r.repo_id for r in cache_info.repos]
            return self._settings.vlm_model_id in model_repos
        except Exception:
            return False

    def get_memory_usage(self) -> dict:
        """Return current memory usage stats."""
        import psutil
        process = psutil.Process()
        mem = process.memory_info()
        stats = {
            "ram_used_mb": round(mem.rss / 1024 / 1024, 1),
        }
        if self._device.type == "cuda":
            stats["vram_used_mb"] = round(
                torch.cuda.memory_allocated() / 1024 / 1024, 1
            )
            stats["vram_total_mb"] = round(
                torch.cuda.get_device_properties(0).total_mem / 1024 / 1024, 1
            )
        return stats

    def unload_all(self):
        """Free all model memory (useful for testing or shutdown)."""
        self._vlm = None
        self._vlm_processor = None
        self._inpainter = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        logger.info("All models unloaded")
