"""
PII Filter — Post-processing of VLM detections to identify Indian PII.

WHY WE NEED THIS:
Florence-2's OCR_WITH_REGION gives us EVERY text region in the document.
But we don't want to mask everything — only the sensitive PII fields.

This module acts as the "brain" between the VLM detector and the inpainter.
It takes the raw VLM output and decides which regions are actually PII
by cross-referencing with our PII category definitions.

TWO-STAGE FILTERING:
1. GROUNDING RESULTS: Florence-2's phrase grounding already identifies
   PII by category.  These are high-confidence detections.
2. OCR TEXT ANALYSIS: For extra coverage, we also scan the OCR text
   using the legacy regex patterns.  Any OCR region whose text matches
   a regex pattern is also flagged.  This is a safety net.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from src.ai.vlm_detector import DetectedRegion, DetectionResult
from src.config.pii_categories import PII_CATEGORIES, PIICategory

logger = logging.getLogger(__name__)


class PIIFilter:
    """
    Filters VLM detection results to identify PII regions.

    This class applies two complementary strategies:
    1. Direct grounding results (from CAPTION_TO_PHRASE_GROUNDING)
    2. Regex validation on OCR text (safety net)
    """

    @staticmethod
    def filter_pii_regions(
        detection_result: DetectionResult,
        mask_config: dict[str, bool],
    ) -> list[DetectedRegion]:
        """
        Identify which detected regions contain PII.

        Args:
            detection_result: Output from FlorencePIIDetector.detect()
            mask_config: Dict of {category_key: enabled} from sidebar

        Returns:
            List of DetectedRegion objects that should be masked
        """
        pii_regions: list[DetectedRegion] = []
        seen_regions = set()  # Avoid duplicates via (x1,y1,x2,y2) tuples

        # Strategy 1: Grounding results (high confidence)
        for region in detection_result.pii_regions:
            key = (region.x1, region.y1, region.x2, region.y2)
            if key not in seen_regions and region.area > 0:
                region.confidence = 0.9
                pii_regions.append(region)
                seen_regions.add(key)

        # Strategy 2: Regex on OCR text regions (safety net)
        enabled_categories = [
            cat for cat in PII_CATEGORIES
            if mask_config.get(cat.key, False)
        ]

        for region in detection_result.all_text_regions:
            key = (region.x1, region.y1, region.x2, region.y2)
            if key in seen_regions:
                continue

            matched_category = PIIFilter._match_text_to_category(
                region.text, enabled_categories
            )
            if matched_category:
                region.category = matched_category.label
                region.confidence = 0.7
                pii_regions.append(region)
                seen_regions.add(key)

        logger.info(f"PII filter: {len(pii_regions)} regions identified as PII")
        return pii_regions

    @staticmethod
    def _match_text_to_category(
        text: str,
        categories: list[PIICategory],
    ) -> Optional[PIICategory]:
        """
        Check if a text string matches any enabled PII category's regex patterns.

        Args:
            text: The OCR text from a detected region
            categories: List of enabled PII categories

        Returns:
            The matching PIICategory, or None
        """
        text = text.strip()
        if not text:
            return None

        for category in categories:
            for pattern in category.regex_patterns:
                try:
                    if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
                        return category
                except re.error:
                    continue

        return None

    @staticmethod
    def merge_overlapping_regions(
        regions: list[DetectedRegion],
        overlap_threshold: float = 0.5,
    ) -> list[DetectedRegion]:
        """
        Merge bounding boxes that significantly overlap.

        WHY: Florence-2 sometimes returns overlapping boxes for the same
        PII field (e.g., one box for "1234" and another for "1234 5678").
        Merging prevents double-masking artifacts.

        Uses a simple greedy merge: for each pair of boxes, if their
        Intersection over Union (IoU) exceeds the threshold, merge them
        into one larger box.
        """
        if not regions:
            return []

        # Sort by area (largest first)
        sorted_regions = sorted(regions, key=lambda r: r.area, reverse=True)
        merged = []
        used = set()

        for i, r1 in enumerate(sorted_regions):
            if i in used:
                continue

            # Start with this region's bounds
            x1, y1, x2, y2 = r1.x1, r1.y1, r1.x2, r1.y2
            texts = [r1.text]
            categories = [r1.category] if r1.category else []

            for j, r2 in enumerate(sorted_regions):
                if j <= i or j in used:
                    continue

                iou = PIIFilter._compute_iou(
                    (x1, y1, x2, y2),
                    (r2.x1, r2.y1, r2.x2, r2.y2),
                )
                if iou > overlap_threshold:
                    # Merge: expand to union of both boxes
                    x1 = min(x1, r2.x1)
                    y1 = min(y1, r2.y1)
                    x2 = max(x2, r2.x2)
                    y2 = max(y2, r2.y2)
                    texts.append(r2.text)
                    if r2.category:
                        categories.append(r2.category)
                    used.add(j)

            merged.append(DetectedRegion(
                text=" ".join(texts),
                x1=x1, y1=y1, x2=x2, y2=y2,
                confidence=r1.confidence,
                category=categories[0] if categories else "",
            ))

        return merged

    @staticmethod
    def _compute_iou(box1: tuple, box2: tuple) -> float:
        """
        Compute Intersection over Union (IoU) of two bounding boxes.

        IoU = Area of Overlap / Area of Union

        This is a fundamental metric in computer vision for measuring
        how much two boxes overlap.  IoU = 1.0 means perfect overlap,
        IoU = 0.0 means no overlap.
        """
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])

        intersection = max(0, x2 - x1) * max(0, y2 - y1)

        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union = area1 + area2 - intersection

        if union == 0:
            return 0.0

        return intersection / union
