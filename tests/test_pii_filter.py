"""
Tests for the PII category registry and filtering logic.
"""

import pytest
from src.config.pii_categories import (
    PII_CATEGORIES,
    PIIGroup,
    get_default_mask_config,
    get_categories_by_group,
    get_vlm_prompts,
)


class TestPIICategories:
    """Tests for the PII category registry."""

    def test_categories_not_empty(self):
        """Registry should contain at least 10 PII categories."""
        assert len(PII_CATEGORIES) >= 10

    def test_all_categories_have_key(self):
        """Every category must have a unique key starting with 'mask_'."""
        keys = [cat.key for cat in PII_CATEGORIES]
        assert all(k.startswith("mask_") for k in keys)
        assert len(keys) == len(set(keys)), "Duplicate category keys found"

    def test_all_categories_have_vlm_prompt(self):
        """Every category must have a VLM grounding prompt."""
        for cat in PII_CATEGORIES:
            assert cat.vlm_prompt, f"{cat.key} missing VLM prompt"

    def test_all_categories_have_regex(self):
        """Every category should have at least one regex pattern."""
        for cat in PII_CATEGORIES:
            assert len(cat.regex_patterns) >= 1, f"{cat.key} has no regex patterns"

    def test_get_default_mask_config(self):
        """Default config should have all categories with correct defaults."""
        config = get_default_mask_config()
        assert isinstance(config, dict)
        assert "mask_aadhaar" in config
        assert config["mask_aadhaar"] is True
        assert config["mask_address"] is False  # Address is off by default

    def test_get_categories_by_group(self):
        """Should return categories filtered by group."""
        govt_cats = get_categories_by_group(PIIGroup.GOVERNMENT_ID)
        assert len(govt_cats) >= 5
        assert all(cat.group == PIIGroup.GOVERNMENT_ID for cat in govt_cats)

    def test_get_vlm_prompts_enabled_only(self):
        """Should only return prompts for enabled categories."""
        config = {"mask_aadhaar": True, "mask_pan": True, "mask_phone": False}
        prompts = get_vlm_prompts(config)
        assert len(prompts) == 2
        assert any("aadhaar" in p.lower() for p in prompts)
        assert any("pan" in p.lower() for p in prompts)

    def test_get_vlm_prompts_none_enabled(self):
        """Should return empty list when nothing is enabled."""
        config = {cat.key: False for cat in PII_CATEGORIES}
        prompts = get_vlm_prompts(config)
        assert prompts == []


class TestPIIFilter:
    """Tests for the PII filter module."""

    def test_regex_matches_aadhaar(self, sample_aadhaar_text):
        """Aadhaar regex should match 12-digit groups."""
        import re
        aadhaar_cat = next(c for c in PII_CATEGORIES if c.key == "mask_aadhaar")
        pattern = aadhaar_cat.regex_patterns[0]
        matches = re.findall(pattern, sample_aadhaar_text)
        assert len(matches) > 0

    def test_regex_matches_pan(self, sample_pan_text):
        """PAN regex should match 10-char alphanumeric code."""
        import re
        pan_cat = next(c for c in PII_CATEGORIES if c.key == "mask_pan")
        pattern = pan_cat.regex_patterns[0]
        matches = re.findall(pattern, sample_pan_text)
        assert len(matches) > 0
        assert "ABCDE1234F" in matches[0] if isinstance(matches[0], str) else True

    def test_iou_computation(self):
        """IoU should be correct for known box overlaps."""
        from src.processing.pii_filter import PIIFilter

        # Perfect overlap
        assert PIIFilter._compute_iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0

        # No overlap
        assert PIIFilter._compute_iou((0, 0, 5, 5), (10, 10, 20, 20)) == 0.0

        # Partial overlap (50% intersection of smaller box)
        iou = PIIFilter._compute_iou((0, 0, 10, 10), (5, 0, 15, 10))
        assert 0.3 < iou < 0.4  # Should be ~0.333

    def test_merge_empty_regions(self):
        """Merging empty list should return empty list."""
        from src.processing.pii_filter import PIIFilter
        assert PIIFilter.merge_overlapping_regions([]) == []
