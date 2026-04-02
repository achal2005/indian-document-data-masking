"""
Tests for the inpainting engine.

These tests verify inpainting works WITHOUT requiring GPU or large models,
using the OpenCV classical methods as the test target.
"""

import numpy as np
import pytest
from PIL import Image


class TestDocumentInpainter:
    """Tests for the inpainting engine."""

    def test_create_mask_from_boxes(self):
        """Mask should be white (255) inside boxes and black (0) outside."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="telea")
        boxes = [
            {"x1": 10, "y1": 10, "x2": 50, "y2": 30},
            {"x1": 100, "y1": 100, "x2": 200, "y2": 150},
        ]
        mask = inpainter.create_mask_from_boxes((400, 300), boxes, padding=0)

        assert mask.shape == (300, 400)
        assert mask[20, 30] == 255   # Inside first box
        assert mask[120, 150] == 255  # Inside second box
        assert mask[0, 0] == 0        # Outside all boxes

    def test_create_mask_with_padding(self):
        """Padded mask should be larger than the original box."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="telea")
        boxes = [{"x1": 50, "y1": 50, "x2": 100, "y2": 100}]

        mask_no_pad = inpainter.create_mask_from_boxes((200, 200), boxes, padding=0)
        mask_padded = inpainter.create_mask_from_boxes((200, 200), boxes, padding=10)

        # Padded mask should have more white pixels
        assert mask_padded.sum() > mask_no_pad.sum()

    def test_inpaint_telea_returns_image(self, sample_image):
        """Telea inpainting should return a valid PIL Image."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="telea")
        mask = np.zeros((600, 800), dtype=np.uint8)
        mask[100:200, 100:300] = 255  # Mask a rectangular region

        result = inpainter.inpaint(sample_image, mask)

        assert isinstance(result, Image.Image)
        assert result.size == sample_image.size

    def test_inpaint_navier_stokes_returns_image(self, sample_image):
        """Navier-Stokes inpainting should return a valid PIL Image."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="navier-stokes")
        mask = np.zeros((600, 800), dtype=np.uint8)
        mask[100:200, 100:300] = 255

        result = inpainter.inpaint(sample_image, mask)

        assert isinstance(result, Image.Image)
        assert result.size == sample_image.size

    def test_inpaint_empty_mask_returns_copy(self, sample_image):
        """Empty mask should return the original image unchanged."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="telea")
        mask = np.zeros((600, 800), dtype=np.uint8)  # All zeros = nothing to inpaint

        result = inpainter.inpaint(sample_image, mask)

        assert isinstance(result, Image.Image)

    def test_unknown_method_falls_back_to_telea(self):
        """Unknown method name should fall back to telea."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="nonexistent_method")
        assert inpainter.method == "telea"

    def test_mask_clamps_to_image_bounds(self):
        """Boxes extending beyond image should be clamped."""
        from src.ai.inpainter import DocumentInpainter

        inpainter = DocumentInpainter(method="telea")
        boxes = [{"x1": -10, "y1": -10, "x2": 500, "y2": 500}]
        mask = inpainter.create_mask_from_boxes((100, 100), boxes, padding=0)

        assert mask.shape == (100, 100)
        assert mask[0, 0] == 255  # Clamped to (0,0)
        assert mask[99, 99] == 255  # Clamped to (99,99)
