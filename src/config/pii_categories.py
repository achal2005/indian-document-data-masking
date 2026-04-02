"""
Indian PII category definitions.

This module defines every type of Personally Identifiable Information (PII)
that the tool can detect and mask on Indian government documents.  Each
category carries:
  - A human-readable label (for the sidebar UI)
  - A VLM grounding prompt (what to tell Florence-2 to look for)
  - A regex pattern (for the legacy Tesseract pipeline)
  - A group (for the sidebar expander sections)

WHY A CENTRAL REGISTRY?
Instead of scattering regex patterns across 200 lines of if/else
(like the old app.py), we keep one authoritative list.  Both the AI
pipeline and the legacy pipeline read from this list, so adding a new
PII type means adding ONE entry here — not editing 4 different files.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class PIIGroup(str, Enum):
    """Sidebar grouping for PII categories."""
    GOVERNMENT_ID = "🆔 Government Identity Documents"
    FINANCIAL = "💰 Financial Information"
    CONTACT = "📞 Contact Information"


@dataclass(frozen=True)
class PIICategory:
    """
    Definition of a single PII type.

    Attributes:
        key:            Internal identifier (e.g. "mask_aadhaar").
        label:          Human-readable name for the sidebar checkbox.
        group:          Which sidebar expander section this belongs to.
        vlm_prompt:     Natural language phrase sent to Florence-2 for
                        grounded detection (e.g. "aadhaar number").
        regex_patterns: List of regex patterns for legacy detection.
        default_on:     Whether the checkbox is enabled by default.
        description:    Optional tooltip for the sidebar checkbox.
    """
    key: str
    label: str
    group: PIIGroup
    vlm_prompt: str
    regex_patterns: list[str] = field(default_factory=list)
    default_on: bool = True
    description: str = ""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# THE REGISTRY — Add new PII types here and they auto-appear
# everywhere (sidebar, VLM pipeline, legacy pipeline, tests).
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PII_CATEGORIES: list[PIICategory] = [
    # ── Government IDs ─────────────────────────────────────────
    PIICategory(
        key="mask_aadhaar",
        label="Aadhaar Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="aadhaar number, UID number, 12 digit identity number",
        regex_patterns=[
            r'((\d{4}[\s\-\./]?){2,}\d{4})',
            r'(?i)(VID|UID|Aadhaar)[^\d]*(\d{4})',
        ],
        description="12-digit Aadhaar / UID / VID numbers",
    ),
    PIICategory(
        key="mask_pan",
        label="PAN Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="PAN card number, permanent account number",
        regex_patterns=[r'\b[A-Z]{5}[0-9]{4}[A-Z]\b'],
        description="10-character Permanent Account Number",
    ),
    PIICategory(
        key="mask_voter_id",
        label="Voter ID Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="voter ID number, EPIC number",
        regex_patterns=[r'\b[A-Z]{3}[0-9]{7}\b'],
        description="Electoral Photo Identity Card number",
    ),
    PIICategory(
        key="mask_driving_license",
        label="Driving License Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="driving licence number, DL number",
        regex_patterns=[
            r'\b[A-Z]{2}[0-9]{2}[0-9]{4}[0-9]{7}\b',
            r'\bDL-[0-9]{10}\b',
        ],
        description="State-issued driving licence number",
    ),
    PIICategory(
        key="mask_passport",
        label="Passport Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="passport number",
        regex_patterns=[r'\b[A-Z][0-9]{7}\b'],
        description="Indian passport number (1 letter + 7 digits)",
    ),
    PIICategory(
        key="mask_ration_card",
        label="Ration Card Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="ration card number",
        regex_patterns=[
            r'\b\d{12}\b',
            r'\b[A-Z]{2}[0-9]{10}\b',
        ],
    ),
    PIICategory(
        key="mask_uidai",
        label="UIDAI Numbers",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="UIDAI number",
        regex_patterns=[r'\bUIDAI\s*\d{12}\b'],
    ),
    PIICategory(
        key="mask_dob",
        label="Date of Birth (DOB)",
        group=PIIGroup.GOVERNMENT_ID,
        vlm_prompt="date of birth, DOB",
        regex_patterns=[
            r'\b\d{2}[/\-\.]\d{2}[/\-\.]\d{4}\b',
            r'(?i)\bDOB\s*[:]\s*\d{2}[/\-\.]\d{2}[/\-\.]\d{4}\b',
        ],
    ),

    # ── Financial ──────────────────────────────────────────────
    PIICategory(
        key="mask_bank_account",
        label="Bank Account Numbers",
        group=PIIGroup.FINANCIAL,
        vlm_prompt="bank account number, IFSC code",
        regex_patterns=[
            r'\b\d{10,18}\b',
            r'\b[A-Z]{4}[0-9A-Z]{7}\b',
        ],
    ),
    PIICategory(
        key="mask_credit_card",
        label="Credit/Debit Card Numbers",
        group=PIIGroup.FINANCIAL,
        vlm_prompt="credit card number, debit card number",
        regex_patterns=[
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
        ],
    ),
    PIICategory(
        key="mask_cvv",
        label="CVV Numbers",
        group=PIIGroup.FINANCIAL,
        vlm_prompt="CVV number, security code",
        regex_patterns=[r'\bCVV[\s:]*\d{3,4}\b'],
    ),
    PIICategory(
        key="mask_expiry_date",
        label="Expiry Dates",
        group=PIIGroup.FINANCIAL,
        vlm_prompt="card expiry date",
        regex_patterns=[
            r'\b(0[1-9]|1[0-2])/([0-9]{2}|[0-9]{4})\b',
        ],
    ),

    # ── Contact ────────────────────────────────────────────────
    PIICategory(
        key="mask_phone",
        label="Phone Numbers",
        group=PIIGroup.CONTACT,
        vlm_prompt="phone number, mobile number",
        regex_patterns=[
            r'\b\d{10}\b',
            r'\+91\s*\d{10}',
            r'\b\d{5}[\s-]?\d{5}\b',
            r'\b[6-9]\d{9}\b',
            r'\+91\s*[6-9]\d{9}',
        ],
    ),
    PIICategory(
        key="mask_email",
        label="Email Addresses",
        group=PIIGroup.CONTACT,
        vlm_prompt="email address",
        regex_patterns=[
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        ],
    ),
    PIICategory(
        key="mask_address",
        label="Addresses",
        group=PIIGroup.CONTACT,
        vlm_prompt="postal address, street address, residential address",
        regex_patterns=[
            r'\b\d+\s+[A-Za-z\s]+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)\b',
            r'\b[A-Za-z\s]+(?:Colony|Nagar|Village|Town|City|State|PIN|Pincode)\b',
        ],
        default_on=False,
        description="Physical addresses (disabled by default to reduce false positives)",
    ),
]


def get_default_mask_config() -> dict[str, bool]:
    """Return the default mask configuration dict for all categories."""
    return {cat.key: cat.default_on for cat in PII_CATEGORIES}


def get_categories_by_group(group: PIIGroup) -> list[PIICategory]:
    """Return all categories belonging to a sidebar group."""
    return [cat for cat in PII_CATEGORIES if cat.group == group]


def get_vlm_prompts(config: dict[str, bool]) -> list[str]:
    """
    Build the list of VLM grounding prompts for enabled categories.

    This is what gets sent to Florence-2 as the caption for
    CAPTION_TO_PHRASE_GROUNDING.
    """
    prompts = []
    for cat in PII_CATEGORIES:
        if config.get(cat.key, False):
            prompts.append(cat.vlm_prompt)
    return prompts
