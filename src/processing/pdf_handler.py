"""
PDF Handler — Conversion between PDF and Image formats.

This module encapsulates all PDF-related operations so the rest of
the codebase never needs to worry about PDF internals.
"""

from __future__ import annotations

import io
import logging
from typing import Optional

from PIL import Image

logger = logging.getLogger(__name__)

# Lazy imports — these libraries may not be installed
_REPORTLAB_AVAILABLE = None
_PDF2IMAGE_AVAILABLE = None
_PYMUPDF_AVAILABLE = None


def _check_reportlab():
    global _REPORTLAB_AVAILABLE
    if _REPORTLAB_AVAILABLE is None:
        try:
            from reportlab.pdfgen import canvas  # noqa: F401
            _REPORTLAB_AVAILABLE = True
        except ImportError:
            _REPORTLAB_AVAILABLE = False
    return _REPORTLAB_AVAILABLE


def _check_pdf2image():
    global _PDF2IMAGE_AVAILABLE
    if _PDF2IMAGE_AVAILABLE is None:
        try:
            from pdf2image import convert_from_bytes  # noqa: F401
            _PDF2IMAGE_AVAILABLE = True
        except ImportError:
            _PDF2IMAGE_AVAILABLE = False
    return _PDF2IMAGE_AVAILABLE


def _check_pymupdf():
    global _PYMUPDF_AVAILABLE
    if _PYMUPDF_AVAILABLE is None:
        try:
            import fitz  # noqa: F401
            _PYMUPDF_AVAILABLE = True
        except ImportError:
            _PYMUPDF_AVAILABLE = False
    return _PYMUPDF_AVAILABLE


class PDFHandler:
    """Static utility class for PDF operations."""

    @staticmethod
    def pdf_bytes_to_image(pdf_bytes: bytes, page_num: int = 0, dpi: int = 200) -> Optional[Image.Image]:
        """
        Convert a PDF page to a PIL Image.

        Tries PyMuPDF first (faster, no external binary needed),
        falls back to pdf2image (requires Poppler).

        Args:
            pdf_bytes: Raw PDF file bytes
            page_num: Which page to convert (0-indexed)
            dpi: Resolution for rendering

        Returns:
            PIL Image of the page, or None if conversion failed
        """
        # Strategy 1: PyMuPDF (preferred — pure Python, no Poppler needed)
        if _check_pymupdf():
            try:
                import fitz
                doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                if page_num < len(doc):
                    page = doc[page_num]
                    # Render page to pixmap at specified DPI
                    zoom = dpi / 72  # PDF default is 72 DPI
                    mat = fitz.Matrix(zoom, zoom)
                    pix = page.get_pixmap(matrix=mat)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    doc.close()
                    logger.info(f"PDF page {page_num} rendered via PyMuPDF ({img.size})")
                    return img
                doc.close()
            except Exception as e:
                logger.warning(f"PyMuPDF failed: {e}")

        # Strategy 2: pdf2image (requires Poppler binary)
        if _check_pdf2image():
            try:
                from pdf2image import convert_from_bytes
                pages = convert_from_bytes(pdf_bytes, dpi=dpi)
                if pages and page_num < len(pages):
                    logger.info(f"PDF page {page_num} rendered via pdf2image ({pages[page_num].size})")
                    return pages[page_num]
            except Exception as e:
                logger.warning(f"pdf2image failed: {e}")

        logger.error("No PDF rendering library available. Install PyMuPDF or pdf2image+Poppler.")
        return None

    @staticmethod
    def image_to_pdf(image: Image.Image, filename: str = "masked_document") -> Optional[bytes]:
        """
        Convert a PIL Image to a PDF document.

        Uses ReportLab to create a professional PDF with:
        - The image centered on an A4 page
        - A small watermark at the bottom

        Args:
            image: PIL Image to embed in PDF
            filename: Base filename for metadata

        Returns:
            PDF file as bytes, or None if ReportLab is not available
        """
        if not _check_reportlab():
            logger.error("ReportLab not installed. Cannot generate PDF.")
            return None

        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.utils import ImageReader

            pdf_buffer = io.BytesIO()
            img_width, img_height = image.size
            page_width, page_height = A4

            # Scale image to fit A4 page with margins
            margin = 20
            scale_x = (page_width - 2 * margin) / img_width
            scale_y = (page_height - 2 * margin) / img_height
            scale = min(scale_x, scale_y, 1.0)  # Don't upscale

            scaled_width = img_width * scale
            scaled_height = img_height * scale
            x_offset = (page_width - scaled_width) / 2
            y_offset = (page_height - scaled_height) / 2

            c = canvas.Canvas(pdf_buffer, pagesize=A4)

            # Draw the masked image
            img_buffer = io.BytesIO()
            if image.mode == "RGBA":
                image = image.convert("RGB")
            image.save(img_buffer, format="PNG")
            img_buffer.seek(0)
            c.drawImage(ImageReader(img_buffer), x_offset, y_offset, scaled_width, scaled_height)

            # Watermark
            c.setFont("Helvetica", 7)
            c.setFillGray(0.5)
            c.drawCentredString(page_width / 2, 10, "Masked by Indian Document Data Masking Tool v2.0")

            c.save()
            pdf_buffer.seek(0)
            return pdf_buffer.getvalue()

        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            return None

    @staticmethod
    def is_pdf_supported() -> bool:
        """Check if at least one PDF rendering backend is available."""
        return _check_pymupdf() or _check_pdf2image()

    @staticmethod
    def is_pdf_export_supported() -> bool:
        """Check if PDF export (image → PDF) is available."""
        return _check_reportlab()
