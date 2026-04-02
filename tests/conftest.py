"""
Pytest configuration and shared fixtures.
"""

import sys
import os
import pytest
from PIL import Image

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


@pytest.fixture
def sample_image():
    """Create a simple test image (white background with some text-like areas)."""
    img = Image.new("RGB", (800, 600), color=(255, 255, 255))
    return img


@pytest.fixture
def sample_mask_config():
    """Return a default mask configuration for testing."""
    from src.config.pii_categories import get_default_mask_config
    return get_default_mask_config()


@pytest.fixture
def sample_aadhaar_text():
    """Sample text containing an Aadhaar number."""
    return "Name: Rahul Kumar\nAadhaar No: 1234 5678 9012\nDOB: 15/08/1995"


@pytest.fixture
def sample_pan_text():
    """Sample text containing a PAN number."""
    return "PAN Card\nName: Priya Singh\nPAN: ABCDE1234F\nDate of Birth: 01/01/1990"
