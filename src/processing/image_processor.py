"""
Image Processor — Loading, preprocessing, and orientation correction.

This module handles everything between "user uploads a file" and
"AI model receives a clean image."  It replaces the inline preprocessing
code that was scattered across the old app.py.
"""

from __future__ import annotations

import logging
from io import BytesIO
from typing import Optional

from PIL import Image, ImageEnhance, ImageFilter

from src.config.settings import get_settings

logger = logging.getLogger(__name__)


class ImageProcessor:
    """
    Stateless image processing utilities.

    All methods are static / class methods because image processing
    doesn't need persistent state — every operation is a pure function
    from Image → Image.
    """

    @staticmethod
    def load_from_upload(uploaded_file) -> Optional[Image.Image]:
        """
        Load an image from a Streamlit uploaded file object.

        Handles both image files (PNG, JPG, JPEG) and PDFs.
        For PDFs, extracts the first page as an image.

        Args:
            uploaded_file: Streamlit UploadedFile object

        Returns:
            PIL Image or None if loading failed
        """
        try:
            filename = uploaded_file.name.lower()

            if filename.endswith(".pdf"):
                from src.processing.pdf_handler import PDFHandler
                return PDFHandler.pdf_bytes_to_image(uploaded_file.read())

            # Standard image file
            image = Image.open(uploaded_file)
            # Ensure we have a full copy in memory (not lazy-loaded)
            image.load()
            return image

        except Exception as e:
            logger.error(f"Failed to load image: {e}")
            return None

    @staticmethod
    def preprocess(
        image: Image.Image,
        auto_orientation: bool = True,
        enhance: bool = True,
        max_dimension: Optional[int] = None,
    ) -> Image.Image:
        """
        Preprocess an image for optimal AI model input.

        Steps:
        1. Convert to RGB (models expect 3-channel input)
        2. Fix EXIF orientation (rotated phone photos)
        3. Enhance contrast and sharpness (better detection)
        4. Resize if too large (memory management)

        Args:
            image: Input PIL Image
            auto_orientation: Fix rotation from EXIF metadata
            enhance: Apply contrast/sharpness enhancement
            max_dimension: Cap the largest dimension (default from settings)

        Returns:
            Preprocessed PIL Image
        """
        settings = get_settings()
        max_dim = max_dimension or settings.max_image_dimension
        img = image.copy()

        # Step 1: Ensure RGB
        if img.mode != "RGB":
            img = img.convert("RGB")
            logger.debug("Converted image to RGB")

        # Step 2: EXIF orientation correction
        if auto_orientation:
            img = ImageProcessor._fix_orientation(img)

        # Step 3: Enhancement
        if enhance:
            img = ImageProcessor._enhance(img)

        # Step 4: Resize if too large
        if max(img.size) > max_dim:
            img = ImageProcessor._resize_to_max(img, max_dim)
            logger.debug(f"Resized image to {img.size}")

        return img

    @staticmethod
    def _fix_orientation(image: Image.Image) -> Image.Image:
        """
        Correct image orientation using EXIF metadata.

        WHY THIS MATTERS:
        When you take a photo with a phone in landscape/portrait mode,
        the image data itself isn't rotated — instead, the phone stores
        a rotation tag in the EXIF metadata.  If we don't read this tag,
        the document appears sideways to the AI model, ruining detection.

        EXIF Orientation values:
        1 = Normal
        3 = Rotated 180°
        6 = Rotated 270° (phone held in portrait, home button right)
        8 = Rotated 90°  (phone held in portrait, home button left)
        """
        try:
            exif = image.getexif()
            orientation = exif.get(274)  # 274 = Orientation tag ID

            rotation_map = {
                3: 180,
                6: 270,
                8: 90,
            }

            if orientation in rotation_map:
                degrees = rotation_map[orientation]
                image = image.rotate(degrees, expand=True)
                logger.debug(f"Fixed EXIF orientation: rotated {degrees}°")

        except (AttributeError, KeyError, IndexError, TypeError):
            pass  # No EXIF data — image is fine as-is

        return image

    @staticmethod
    def _enhance(image: Image.Image) -> Image.Image:
        """
        Enhance image quality for better OCR/detection.

        We apply:
        - +50% contrast (makes text stand out from background)
        - +20% sharpness (crisper character edges)
        - Light Gaussian blur (reduces noise without losing text)
        """
        img = ImageEnhance.Contrast(image).enhance(1.5)
        img = ImageEnhance.Sharpness(img).enhance(1.2)
        img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
        return img

    @staticmethod
    def _resize_to_max(image: Image.Image, max_dim: int) -> Image.Image:
        """Resize image so its largest dimension equals max_dim."""
        w, h = image.size
        if max(w, h) <= max_dim:
            return image
        scale = max_dim / max(w, h)
        new_size = (int(w * scale), int(h * scale))
        return image.resize(new_size, Image.Resampling.LANCZOS)

    @staticmethod
    def image_to_bytes(image: Image.Image, format: str = "PNG") -> bytes:
        """Convert a PIL Image to bytes."""
        buffer = BytesIO()
        image.save(buffer, format=format)
        return buffer.getvalue()
