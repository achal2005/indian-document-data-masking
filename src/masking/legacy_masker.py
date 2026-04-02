"""
Legacy Masker — Tesseract OCR + Regex + Black Box masking.

This module is a REFACTORED version of the original app.py's masking logic.
It is kept as a fallback for:
  - Users without GPU (AI pipeline is too slow)
  - Users who prefer the classic approach
  - Situations where the AI models fail to download

The code here is functionally identical to the old app.py, but cleaned up
into a proper class with clear method boundaries.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

from src.config.settings import get_settings
from src.config.pii_categories import PII_CATEGORIES

logger = logging.getLogger(__name__)


class LegacyMasker:
    """
    Legacy masking pipeline using Tesseract OCR + Regex patterns.

    This is the refactored version of the original 615-line app.py.
    All the regex patterns now come from pii_categories.py instead
    of being hardcoded here.
    """

    def __init__(self):
        self._pytesseract = None
        self._tesseract_available = False
        self._init_tesseract()

    def _init_tesseract(self):
        """Find and initialize Tesseract OCR."""
        try:
            import pytesseract
            self._pytesseract = pytesseract

            settings = get_settings()

            if settings.tesseract_cmd:
                pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
                self._tesseract_available = True
                return

            # Auto-detect Tesseract location
            possible_paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                r"C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe".format(
                    os.getenv("USERNAME", "")
                ),
                "/usr/bin/tesseract",
                "/usr/local/bin/tesseract",
                "/opt/homebrew/bin/tesseract",
            ]

            for path in possible_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    self._tesseract_available = True
                    logger.info(f"Tesseract found at: {path}")
                    return

            logger.warning("Tesseract OCR not found on system")

        except ImportError:
            logger.warning("pytesseract package not installed")

    @property
    def is_available(self) -> bool:
        return self._tesseract_available

    def extract_text(
        self,
        image: Image.Image,
        lang: Optional[str] = None,
    ) -> tuple[str, dict]:
        """
        Extract text and word positions from an image using Tesseract.

        Args:
            image: PIL Image to OCR
            lang: OCR language (default from settings)

        Returns:
            Tuple of (full_text, ocr_data_dict)
        """
        if not self._tesseract_available:
            logger.error("Tesseract not available for legacy OCR")
            return "", {}

        settings = get_settings()
        lang = lang or settings.default_ocr_lang

        pytesseract = self._pytesseract

        # Try multiple PSM modes for best coverage
        configs = [
            r"--oem 3 --psm 1",
            r"--oem 3 --psm 3",
            r"--oem 3 --psm 6",
        ]

        full_text = ""
        for config in configs:
            try:
                full_text += pytesseract.image_to_string(
                    image, lang=lang, config=config
                ) + "\f"
            except Exception:
                continue

        # Get word-level bounding boxes
        try:
            ocr_data = pytesseract.image_to_data(
                image, lang=lang, config=r"--oem 3 --psm 3",
                output_type=pytesseract.Output.DICT,
            )
        except Exception:
            ocr_data = {}

        return full_text.strip(), ocr_data

    def mask_text(self, text: str, config: dict[str, bool]) -> str:
        """
        Apply regex-based masking to extracted text.

        Uses the centralized regex patterns from pii_categories.py.
        """
        if not text:
            return text

        masked = text

        for category in PII_CATEGORIES:
            if not config.get(category.key, False):
                continue

            for pattern in category.regex_patterns:
                try:
                    if category.key == "mask_aadhaar":
                        # Special Aadhaar handling: replace digits with X
                        masked = re.sub(
                            pattern,
                            lambda m: re.sub(r"\d", "X", m.group(0)),
                            masked,
                        )
                    elif category.key == "mask_address":
                        masked = re.sub(
                            pattern, "[ADDRESS MASKED]", masked,
                            flags=re.IGNORECASE,
                        )
                    elif category.key == "mask_cvv":
                        masked = re.sub(
                            pattern, "CVV: XXX", masked,
                            flags=re.IGNORECASE,
                        )
                    else:
                        # Generic: replace with X's matching length
                        masked = re.sub(
                            pattern,
                            lambda m: "X" * len(m.group(0)),
                            masked,
                        )
                except re.error as e:
                    logger.warning(f"Regex error in {category.key}: {e}")

        return masked

    def mask_image(
        self,
        image: Image.Image,
        original_text: str,
        ocr_data: dict,
        config: dict[str, bool],
    ) -> Image.Image:
        """
        Create a masked image with black rectangles over PII regions.

        This is the visual masking from the original app.py, refactored
        to use the centralized PII category registry.
        """
        masked_image = image.copy()

        try:
            font = ImageFont.truetype("arial.ttf", 14)
        except IOError:
            font = ImageFont.load_default()

        overlay = Image.new("RGBA", masked_image.size)
        overlay_draw = ImageDraw.Draw(overlay)

        # Build regex patterns from enabled categories
        sensitive_patterns = []
        for category in PII_CATEGORIES:
            if config.get(category.key, False):
                for pattern in category.regex_patterns:
                    sensitive_patterns.append((pattern, category.key))

        # Find all regex matches in text
        all_matches = []
        for pattern, p_type in sensitive_patterns:
            try:
                for match in re.finditer(pattern, original_text, re.MULTILINE | re.IGNORECASE):
                    all_matches.append((match.group(0), p_type))
            except re.error:
                continue

        if not ocr_data or not ocr_data.get("text"):
            return masked_image

        # Map words to their bounding boxes
        word_to_box: dict[str, list[tuple]] = {}
        for i, word in enumerate(ocr_data["text"]):
            if word.strip():
                x = ocr_data["left"][i]
                y = ocr_data["top"][i]
                w = ocr_data["width"][i]
                h = ocr_data["height"][i]
                word_to_box.setdefault(word.strip(), []).append((x, y, w, h))

        # Draw black boxes over matched words
        masked_words = set()
        for matched_text, data_type in all_matches:
            clean_matched = re.sub(r"[\s\-\./]", "", matched_text)

            for word in word_to_box:
                if word in masked_words:
                    continue
                clean_word = re.sub(r"[\s\-\./]", "", word)

                if clean_matched in clean_word or clean_word in clean_matched:
                    for (x, y, w, h) in word_to_box[word]:
                        if w > 0 and h > 0:
                            overlay_draw.rectangle(
                                [x - 2, y - 2, x + w + 2, y + h + 2],
                                fill=(0, 0, 0, 255),
                            )
                            try:
                                text_bbox = overlay_draw.textbbox(
                                    (x, y), "XXXXX", font=font
                                )
                                text_w = text_bbox[2] - text_bbox[0]
                                text_h = text_bbox[3] - text_bbox[1]
                                if text_w <= w and text_h <= h:
                                    text_x = x + (w - text_w) // 2
                                    text_y = y + (h - text_h) // 2
                                    overlay_draw.text(
                                        (text_x, text_y), "XXXXX",
                                        font=font, fill=(255, 255, 255),
                                    )
                            except Exception:
                                pass
                    masked_words.add(word)
                    break

        return Image.alpha_composite(masked_image.convert("RGBA"), overlay)
