"""
Mask Engine — The central orchestrator of the masking pipeline.

This is the MOST IMPORTANT module in the entire application.  It is
the single function that the UI calls:

    result = MaskEngine.process_document(image, config)

Internally, it chains:
1. Image preprocessing
2. VLM detection (Florence-2) OR Legacy detection (Tesseract + Regex)
3. PII filtering
4. Bounding box merging
5. Inpainting (LaMa/OpenCV) OR Legacy masking (black boxes)

The UI never needs to know which pipeline is being used — it just gets
back a MaskedResult with the masked image and metadata.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Optional

from PIL import Image

from src.config.settings import get_settings, MaskingMode

logger = logging.getLogger(__name__)


@dataclass
class MaskedResult:
    """
    Output of the masking pipeline.

    This dataclass carries everything the UI needs to display results.
    """
    masked_image: Optional[Image.Image] = None
    original_image: Optional[Image.Image] = None
    extracted_text: str = ""
    masked_text: str = ""
    pii_regions_found: int = 0
    pii_categories_found: list[str] = field(default_factory=list)
    processing_time_seconds: float = 0.0
    pipeline_used: str = ""  # "ai" or "legacy"
    error: Optional[str] = None


class MaskEngine:
    """
    The main orchestrator that chains detection → filtering → masking.

    Usage:
        result = MaskEngine.process(image, mask_config, mode="ai")
    """

    @staticmethod
    def process(
        image: Image.Image,
        mask_config: dict[str, bool],
        mode: Optional[str] = None,
    ) -> MaskedResult:
        """
        Process a document image through the full masking pipeline.

        Args:
            image: Preprocessed PIL Image of the document
            mask_config: Dict of {category_key: enabled} from sidebar
            mode: "ai" or "legacy" (defaults to settings)

        Returns:
            MaskedResult with masked image and metadata
        """
        settings = get_settings()
        mode = mode or settings.default_masking_mode.value
        start_time = time.time()

        result = MaskedResult(
            original_image=image.copy(),
            pipeline_used=mode,
        )

        try:
            if mode == "ai":
                result = MaskEngine._process_ai(image, mask_config, result)
            else:
                result = MaskEngine._process_legacy(image, mask_config, result)

        except Exception as e:
            logger.error(f"Masking pipeline failed: {e}", exc_info=True)
            result.error = str(e)

            # If AI mode failed, try legacy as fallback
            if mode == "ai":
                logger.info("AI pipeline failed, attempting legacy fallback...")
                try:
                    result = MaskEngine._process_legacy(image, mask_config, result)
                    result.pipeline_used = "legacy (fallback)"
                except Exception as e2:
                    result.error = f"Both pipelines failed. AI: {e}. Legacy: {e2}"

        result.processing_time_seconds = round(time.time() - start_time, 2)
        logger.info(
            f"Pipeline '{result.pipeline_used}' completed in "
            f"{result.processing_time_seconds}s — "
            f"{result.pii_regions_found} PII regions masked"
        )
        return result

    @staticmethod
    def _process_ai(
        image: Image.Image,
        mask_config: dict[str, bool],
        result: MaskedResult,
    ) -> MaskedResult:
        """
        AI-powered pipeline: Florence-2 → PII Filter → LaMa Inpainting.
        """
        from src.ai.model_manager import ModelManager
        from src.ai.vlm_detector import FlorencePIIDetector
        from src.ai.inpainter import DocumentInpainter
        from src.processing.pii_filter import PIIFilter
        from src.config.pii_categories import get_vlm_prompts

        # Step 1: Initialize models
        manager = ModelManager.instance()
        model, processor = manager.get_vlm()
        detector = FlorencePIIDetector(
            model=model, processor=processor, device=manager.device
        )

        # Step 2: Run VLM detection
        pii_prompts = get_vlm_prompts(mask_config)
        detection = detector.detect(image, pii_prompts)

        result.extracted_text = detection.full_text

        # Step 3: Filter PII regions
        pii_regions = PIIFilter.filter_pii_regions(detection, mask_config)
        pii_regions = PIIFilter.merge_overlapping_regions(pii_regions)

        result.pii_regions_found = len(pii_regions)
        result.pii_categories_found = list(set(
            r.category for r in pii_regions if r.category
        ))

        if not pii_regions:
            result.masked_image = image.copy()
            result.masked_text = result.extracted_text
            return result

        # Step 4: Create mask and inpaint
        inpainter = manager.get_inpainter()
        bbox_dicts = [r.to_dict() for r in pii_regions]
        mask = inpainter.create_mask_from_boxes(image.size, bbox_dicts)
        result.masked_image = inpainter.inpaint(image, mask)

        # Step 5: Create masked text (replace PII text with XXXXX)
        result.masked_text = MaskEngine._redact_text(
            result.extracted_text, pii_regions
        )

        return result

    @staticmethod
    def _process_legacy(
        image: Image.Image,
        mask_config: dict[str, bool],
        result: MaskedResult,
    ) -> MaskedResult:
        """
        Legacy pipeline: Tesseract → Regex → Black box masking.
        """
        from src.masking.legacy_masker import LegacyMasker

        masker = LegacyMasker()

        # Step 1: OCR with Tesseract
        extracted_text, ocr_data = masker.extract_text(image)
        result.extracted_text = extracted_text

        # Step 2: Regex-based text masking
        result.masked_text = masker.mask_text(extracted_text, mask_config)

        # Step 3: Visual masking with black boxes
        result.masked_image = masker.mask_image(
            image, extracted_text, ocr_data, mask_config
        )

        # Count masked items
        import re
        result.pii_regions_found = len(re.findall(r"X{4,}", result.masked_text))

        return result

    @staticmethod
    def _redact_text(text: str, pii_regions: list) -> str:
        """
        Replace PII text in the extracted text with X's.

        This creates the "masked text" version for the text comparison view.
        """
        masked = text
        for region in pii_regions:
            if region.text and region.text in masked:
                replacement = "X" * len(region.text)
                masked = masked.replace(region.text, replacement, 1)
        return masked
