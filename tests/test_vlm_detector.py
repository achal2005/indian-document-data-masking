"""
Tests for the VLM detector.

NOTE: These tests are marked @pytest.mark.slow because they require
downloading and loading the Florence-2 model (~500MB).

Run with:   pytest tests/test_vlm_detector.py -m slow
Skip with:  pytest tests/ -m "not slow"
"""

import pytest

from src.ai.vlm_detector import DetectedRegion, DetectionResult


class TestDetectedRegion:
    """Tests for the DetectedRegion dataclass."""

    def test_properties(self):
        """Width, height, and area should compute correctly."""
        region = DetectedRegion(text="test", x1=10, y1=20, x2=110, y2=70)
        assert region.width == 100
        assert region.height == 50
        assert region.area == 5000

    def test_to_dict(self):
        """to_dict should return a plain dictionary."""
        region = DetectedRegion(
            text="1234", x1=0, y1=0, x2=50, y2=20,
            confidence=0.9, category="aadhaar"
        )
        d = region.to_dict()
        assert d["text"] == "1234"
        assert d["x1"] == 0
        assert d["confidence"] == 0.9
        assert d["category"] == "aadhaar"

    def test_zero_area(self):
        """Zero-size box should have zero area."""
        region = DetectedRegion(text="", x1=10, y1=10, x2=10, y2=10)
        assert region.area == 0


class TestDetectionResult:
    """Tests for the DetectionResult dataclass."""

    def test_default_empty(self):
        """Default result should have empty lists and text."""
        result = DetectionResult()
        assert result.all_text_regions == []
        assert result.pii_regions == []
        assert result.full_text == ""

    def test_with_regions(self):
        """Should hold regions correctly."""
        regions = [
            DetectedRegion(text="hello", x1=0, y1=0, x2=50, y2=20),
            DetectedRegion(text="world", x1=60, y1=0, x2=110, y2=20),
        ]
        result = DetectionResult(all_text_regions=regions, full_text="hello world")
        assert len(result.all_text_regions) == 2
        assert result.full_text == "hello world"


@pytest.mark.slow
class TestFlorencePIIDetectorIntegration:
    """
    Integration tests that load the actual Florence-2 model.

    These are slow (~30s each on CPU) and download ~500MB on first run.
    Run selectively with: pytest -m slow
    """

    def test_model_loads(self):
        """Florence-2 model should load without errors."""
        from src.ai.vlm_detector import FlorencePIIDetector
        detector = FlorencePIIDetector.from_manager()
        assert detector.model is not None
        assert detector.processor is not None
