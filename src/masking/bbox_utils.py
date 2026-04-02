"""
Bounding Box Utilities.

Helper functions for manipulating bounding boxes — padding, merging,
coordinate transforms, and visualization.
"""

from __future__ import annotations

from typing import Optional

import numpy as np


class BBoxUtils:
    """Static utility methods for bounding box operations."""

    @staticmethod
    def pad_box(
        box: dict, padding: int, image_size: tuple[int, int]
    ) -> dict:
        """
        Add padding around a bounding box, clamped to image bounds.

        Args:
            box: Dict with x1, y1, x2, y2
            padding: Pixels to add on each side
            image_size: (width, height) to clamp against
        """
        w, h = image_size
        return {
            "x1": max(0, box["x1"] - padding),
            "y1": max(0, box["y1"] - padding),
            "x2": min(w, box["x2"] + padding),
            "y2": min(h, box["y2"] + padding),
        }

    @staticmethod
    def box_area(box: dict) -> int:
        """Compute area of a bounding box."""
        return max(0, box["x2"] - box["x1"]) * max(0, box["y2"] - box["y1"])

    @staticmethod
    def boxes_to_mask(
        boxes: list[dict],
        image_size: tuple[int, int],
        padding: int = 0,
    ) -> np.ndarray:
        """
        Convert a list of bounding boxes to a binary mask.

        Args:
            boxes: List of dicts with x1, y1, x2, y2
            image_size: (width, height)
            padding: Extra pixels around each box

        Returns:
            Binary mask (H, W) as uint8 ndarray
        """
        w, h = image_size
        mask = np.zeros((h, w), dtype=np.uint8)

        for box in boxes:
            padded = BBoxUtils.pad_box(box, padding, image_size)
            x1, y1 = int(padded["x1"]), int(padded["y1"])
            x2, y2 = int(padded["x2"]), int(padded["y2"])
            mask[y1:y2, x1:x2] = 255

        return mask

    @staticmethod
    def normalize_box(
        box: dict, image_size: tuple[int, int]
    ) -> dict:
        """
        Normalize box coordinates to [0, 1] range.

        Useful when comparing boxes across different image resolutions.
        """
        w, h = image_size
        return {
            "x1": box["x1"] / w,
            "y1": box["y1"] / h,
            "x2": box["x2"] / w,
            "y2": box["y2"] / h,
        }

    @staticmethod
    def denormalize_box(
        box: dict, image_size: tuple[int, int]
    ) -> dict:
        """Convert normalized [0,1] coordinates back to pixel coordinates."""
        w, h = image_size
        return {
            "x1": int(box["x1"] * w),
            "y1": int(box["y1"] * h),
            "x2": int(box["x2"] * w),
            "y2": int(box["y2"] * h),
        }

    @staticmethod
    def draw_boxes_on_image(
        image,
        boxes: list[dict],
        color: tuple = (255, 0, 0),
        thickness: int = 2,
        labels: Optional[list[str]] = None,
    ):
        """
        Draw bounding boxes on an image for debugging/visualization.

        Returns a new image with boxes drawn (doesn't modify original).
        """
        import cv2

        img = np.array(image.copy())
        if img.shape[2] == 4:  # RGBA
            img = img[:, :, :3]

        for i, box in enumerate(boxes):
            x1, y1, x2, y2 = int(box["x1"]), int(box["y1"]), int(box["x2"]), int(box["y2"])
            cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

            if labels and i < len(labels):
                cv2.putText(
                    img, labels[i], (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1,
                )

        from PIL import Image as PILImage
        return PILImage.fromarray(img)
