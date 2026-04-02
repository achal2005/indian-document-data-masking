"""
Document Inpainter — AI-powered and classical image inpainting.

WHAT IS INPAINTING?
Inpainting is the process of reconstructing lost or damaged regions of an
image.  In our case, we "damage" the PII region on purpose (by masking it),
then use inpainting to fill it with plausible background texture so the
document looks natural — no ugly black boxes.

THREE METHODS AVAILABLE:

1. LaMa (Large Mask Inpainting) — AI-Based
   - Samsung Research's state-of-the-art inpainting model
   - Uses Fourier convolutions to handle large masked areas
   - Produces the most natural results
   - ~100ms on GPU, ~1-3s on CPU

2. Telea — Classical (OpenCV)
   - Fast Marching Method by Alexandru Telea (2004)
   - Fills from the boundary inward using weighted averages
   - Very fast (~10ms) but lower quality for large areas
   - Uses cv2.INPAINT_TELEA

3. Navier-Stokes — Classical (OpenCV)
   - Based on fluid dynamics equations
   - Propagates color/gradient information into the masked area
   - Slightly better than Telea for smooth regions
   - Uses cv2.INPAINT_NS

For CPU-only users (this project), we default to LaMa with OpenCV Telea
as a fast fallback.
"""

from __future__ import annotations

import logging
from typing import Optional

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


class DocumentInpainter:
    """
    Inpaints (fills) masked regions of document images.

    Usage:
        inpainter = DocumentInpainter(method="telea")
        mask = inpainter.create_mask_from_boxes(image.size, bounding_boxes)
        result = inpainter.inpaint(image, mask)
    """

    SUPPORTED_METHODS = {"lama", "telea", "navier-stokes"}

    def __init__(
        self,
        method: str = "telea",
        device=None,
        inpaint_radius: int = 5,
    ):
        """
        Args:
            method: Inpainting method ("lama", "telea", "navier-stokes")
            device: torch.device (only used for LaMa)
            inpaint_radius: Radius for classical inpainting algorithms
        """
        if method not in self.SUPPORTED_METHODS:
            logger.warning(f"Unknown method '{method}', falling back to 'telea'")
            method = "telea"

        self.method = method
        self.device = device
        self.inpaint_radius = inpaint_radius
        self._lama_model = None

        if method == "lama":
            self._try_load_lama()

    def _try_load_lama(self):
        """
        Attempt to load the LaMa inpainting model.

        If loading fails (e.g., missing dependencies), fall back to Telea.
        """
        try:
            # Try to load LaMa from the simple-lama-inpainting package
            from simple_lama_inpainting import SimpleLama
            self._lama_model = SimpleLama()
            logger.info("LaMa inpainting model loaded successfully")
        except ImportError:
            logger.warning(
                "simple-lama-inpainting not installed. "
                "Install with: pip install simple-lama-inpainting. "
                "Falling back to OpenCV Telea method."
            )
            self.method = "telea"
        except Exception as e:
            logger.warning(f"Failed to load LaMa model: {e}. Falling back to Telea.")
            self.method = "telea"

    def create_mask_from_boxes(
        self,
        image_size: tuple[int, int],
        bounding_boxes: list[dict],
        padding: int = 4,
    ) -> np.ndarray:
        """
        Create a binary mask from PII bounding boxes.

        Args:
            image_size: (width, height) of the image
            bounding_boxes: List of dicts with x1, y1, x2, y2 keys
            padding: Extra pixels around each box to ensure full coverage

        Returns:
            Binary mask as numpy array (H, W) where 255 = mask, 0 = keep

        HOW THIS WORKS:
        We create a blank (all-zero) image the same size as the document.
        For each PII bounding box, we draw a white (255) filled rectangle.
        This mask tells the inpainter: "fill in the white areas."
        """
        width, height = image_size
        mask = np.zeros((height, width), dtype=np.uint8)

        for box in bounding_boxes:
            x1 = max(0, int(box["x1"]) - padding)
            y1 = max(0, int(box["y1"]) - padding)
            x2 = min(width, int(box["x2"]) + padding)
            y2 = min(height, int(box["y2"]) + padding)

            if x2 > x1 and y2 > y1:
                mask[y1:y2, x1:x2] = 255

        return mask

    def inpaint(self, image: Image.Image, mask: np.ndarray) -> Image.Image:
        """
        Inpaint the masked regions of the image.

        Args:
            image: Original PIL Image
            mask: Binary mask (H, W), 255 = regions to fill

        Returns:
            Inpainted PIL Image
        """
        if mask.max() == 0:
            logger.info("Empty mask — no regions to inpaint")
            return image.copy()

        if self.method == "lama":
            return self._inpaint_lama(image, mask)
        elif self.method == "navier-stokes":
            return self._inpaint_opencv(image, mask, cv2.INPAINT_NS)
        else:  # telea (default)
            return self._inpaint_opencv(image, mask, cv2.INPAINT_TELEA)

    def _inpaint_opencv(
        self,
        image: Image.Image,
        mask: np.ndarray,
        method: int,
    ) -> Image.Image:
        """
        Classical inpainting using OpenCV.

        OpenCV's inpainting algorithms work by:
        1. Starting from the boundary of the masked region
        2. Propagating color/gradient from known pixels inward
        3. Using weighted averages (Telea) or fluid dynamics (NS)

        These are fast but produce slightly blurry results for large areas.
        """
        img_array = np.array(image.convert("RGB"))
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        result_bgr = cv2.inpaint(
            img_bgr, mask, self.inpaint_radius, method
        )

        result_rgb = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
        return Image.fromarray(result_rgb)

    def _inpaint_lama(self, image: Image.Image, mask: np.ndarray) -> Image.Image:
        """
        AI-powered inpainting using LaMa.

        LaMa uses a deep neural network with Fourier convolutions that
        can "see" global patterns in the image.  This is why it produces
        much better results than classical methods — it understands the
        overall structure of the document (lines, columns, background
        texture) and generates coherent fill content.
        """
        if self._lama_model is None:
            logger.warning("LaMa model not loaded, falling back to Telea")
            return self._inpaint_opencv(image, mask, cv2.INPAINT_TELEA)

        try:
            # simple-lama-inpainting expects PIL Image and PIL mask
            mask_pil = Image.fromarray(mask)
            result = self._lama_model(image.convert("RGB"), mask_pil)
            return result
        except Exception as e:
            logger.error(f"LaMa inpainting failed: {e}. Falling back to Telea.")
            return self._inpaint_opencv(image, mask, cv2.INPAINT_TELEA)

    def inpaint_with_overlay(
        self,
        image: Image.Image,
        mask: np.ndarray,
        overlay_text: str = "REDACTED",
        font_scale: float = 0.5,
    ) -> Image.Image:
        """
        Hybrid approach: inpaint first, then overlay a label.

        This gives a clean background while clearly indicating
        that data has been redacted.
        """
        # Step 1: Inpaint to remove PII
        inpainted = self.inpaint(image, mask)

        # Step 2: Add semi-transparent overlay labels on masked regions
        result = np.array(inpainted)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            # Draw subtle red border
            cv2.rectangle(result, (x, y), (x + w, y + h), (220, 80, 80), 1)
            # Add small "REDACTED" label if box is large enough
            if w > 60 and h > 15:
                text_size = cv2.getTextSize(overlay_text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)[0]
                text_x = x + (w - text_size[0]) // 2
                text_y = y + (h + text_size[1]) // 2
                cv2.putText(
                    result, overlay_text, (text_x, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale, (220, 80, 80), 1,
                    cv2.LINE_AA,
                )

        return Image.fromarray(result)
